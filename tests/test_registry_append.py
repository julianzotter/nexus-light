import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from delivery_errors import DeliveryError
from registry_append import append_events, cas_write, patch_ledger, run
from drive_conditional import ConditionalDrive, Snapshot

LEDGER = b'ID,TITLE,DRIVE_ID,SHA256\r\n0210,r,,SEE_REPORT_LOG\r\n0211,l,,\r\n'


class FakeDrive(ConditionalDrive):
    def __init__(self, files):
        self.files = dict(files); self.writes = 0
        self.client = self
        self.probe_receipt = {'status': 'CAS_PROBE_PASS'}
        self.probe_journal = None

    def snapshot(self, file_id):
        return Snapshot(self.read(file_id), '"' + sha(self.read(file_id)) + '"')

    def replace_conditional(self, file_id, before, data, mime_type):
        if before.etag != self.snapshot(file_id).etag:
            raise DeliveryError('REGISTRY_SOURCE_CONFLICT')
        self.replace(file_id, data, mime_type)
        return sha(data)

    def read(self, file_id):
        return self.files[file_id]

    def replace(self, file_id, data, mime_type):
        self.files[file_id] = data; self.writes += 1


def sha(b):
    return hashlib.sha256(b).hexdigest()


class RegistryAppendTests(unittest.TestCase):
    def test_changed_write_requires_derivation_preimage(self):
        drive = FakeDrive({'f': b'concurrent'})
        with self.assertRaisesRegex(DeliveryError, 'EXPECTED_PREIMAGE_REQUIRED'):
            cas_write(drive, 'f', None, b'derived-from-old-state', 'text/plain')
        self.assertEqual(drive.writes, 0)

    def test_unconditional_writer_is_rejected(self):
        class UnsafeDrive:
            def read(self, file_id):
                return b'old'
            def replace(self, *args):
                raise AssertionError('Must not write without conditional support')
        with self.assertRaisesRegex(DeliveryError, 'CONDITIONAL_CLIENT_REQUIRED'):
            cas_write(UnsafeDrive(), 'f', sha(b'old'), b'new', 'text/plain')

    def test_ledger_fill_only_keeps_crlf(self):
        out = patch_ledger(LEDGER, {'0210': {'DRIVE_ID': 'X', 'SHA256': 'abc'}})
        self.assertIn(b'0210,r,X,abc\r\n', out)
        self.assertIn(b'0211,l,,\r\n', out)

    def test_ledger_refuses_overwrite(self):
        data = b'ID,TITLE,DRIVE_ID,SHA256\n0210,r,OLD,\n'
        with self.assertRaises(DeliveryError):
            patch_ledger(data, {'0210': {'DRIVE_ID': 'NEW'}})

    def test_ledger_unknown_id(self):
        with self.assertRaises(DeliveryError):
            patch_ledger(LEDGER, {'9999': {'DRIVE_ID': 'X'}})

    def test_append_is_idempotent(self):
        base = json.dumps({'artifact_id': 'gdrive:a', 'content_sha256': 'h'}).encode() + b'\n'
        events = [{'artifact_id': 'gdrive:a', 'content_sha256': 'h'}, {'artifact_id': 'gdrive:b', 'content_sha256': 'h2'}]
        out, added = append_events(base, events, 'T')
        self.assertEqual(added, ['gdrive:b'])
        self.assertTrue(out.startswith(base))
        again, added2 = append_events(out, events, 'T')
        self.assertEqual((again, added2), (out, []))

    def test_cas_conflict_blocks_write(self):
        drive = FakeDrive({'f': b'live'})
        with self.assertRaises(DeliveryError):
            cas_write(drive, 'f', sha(b'stale'), b'new', 'text/plain')
        self.assertEqual(drive.writes, 0)

    def test_run_resolves_live_hash_after_ledger_patch(self):
        drive = FakeDrive({'L': LEDGER, 'R': b''})
        plan = {'ledger': {'file_id': 'L', 'expected_sha256': sha(LEDGER),
                           'fills': {'0211': {'DRIVE_ID': 'L', 'SHA256': 'SELF'}}},
                'registry': {'file_id': 'R', 'expected_sha256': sha(b''),
                             'events': [{'artifact_id': 'gdrive:L', 'content_sha256': '@SHA_OF:L'}]}}
        result = run(drive, plan, 'T')
        event = json.loads(drive.files['R'])
        self.assertEqual(event['content_sha256'], sha(drive.files['L']))
        self.assertEqual(event['registered_at'], 'T')
        self.assertEqual(result['status'], 'REGISTERED_VERIFIED')

    def test_pending_plan_is_well_formed(self):
        plan = json.loads((Path(__file__).resolve().parents[1] / 'registry/pending/2026-11-16_ID06_registry-append.json').read_text())
        ids = [e['artifact_id'] for e in plan['registry']['events']]
        self.assertEqual(len(ids), len(set(ids)))
        for e in plan['registry']['events']:
            self.assertTrue(e['content_sha256'].startswith('@SHA_OF:') or len(e['content_sha256']) == 64)


if __name__ == '__main__':
    unittest.main()


def test_conditional_5xx_logs_stage_without_secrets(capsys):
    import io, urllib.error
    from unittest.mock import patch
    from delivery_errors import DeliveryError

    class Client:
        token = "SECRET-TOKEN"
    cd = ConditionalDrive(Client())
    cd.probe_stage = "reject_stale_synthetic_etag"
    err = urllib.error.HTTPError("u", 500, "boom", {}, None)
    with patch("drive_conditional.urllib.request.urlopen", side_effect=err):
        try:
            cd.request("https://www.googleapis.com/upload/drive/v2/files/1AbCdEfGhIjKlMnOp?uploadType=media", "PUT", b"x", '"e"')
        except DeliveryError as exc:
            assert str(exc) == "HTTP_500"
    out = capsys.readouterr().err
    line = json.loads(out)
    assert line == {"drive_v2_call_failed": "PUT", "endpoint": "https://www.googleapis.com/upload/drive/v2/files/<id>",
                    "if_match": True, "reason": "HTTP_500", "probe_stage": "reject_stale_synthetic_etag"}
    assert "SECRET" not in out


class _V2Like(ConditionalDrive):
    """In-memory Drive v2: 500 for a foreign If-Match, 412 for a real but stale ETag."""

    def __init__(self):
        import threading
        self.files, self.issued, self.lock, self.n = {}, set(), threading.Lock(), 0
        self.probe_receipt, self.probe_journal = None, None

    def _tag(self):
        self.n += 1
        tag = f'"v{self.n}"'
        self.issued.add(tag)
        return tag

    def generate_id(self):
        return "1ProbeFileId0001"

    def create(self, file_id, folder, key, name, data):
        self.files[file_id] = [data, self._tag()]

    def etag(self, file_id):
        return self.files[file_id][1]

    def read(self, file_id):
        return self.files[file_id][0]

    def put(self, file_id, data, mime, etag):
        from delivery_errors import DeliveryError
        with self.lock:
            if etag not in self.issued:
                raise DeliveryError("HTTP_500")
            if etag != self.files[file_id][1]:
                raise DeliveryError("HTTP_412")
            self.files[file_id] = [data, self._tag()]


def test_cas_probe_passes_with_real_stale_etags_only():
    cd = _V2Like()
    receipt = cd.probe_run("FOLDER")
    assert receipt["status"] == "CAS_PROBE_PASS"
    assert sorted(receipt["outcomes"]) == ["COMMITTED", "HTTP_412"]
    assert cd.read("1ProbeFileId0001") in (b"conditional-probe-A", b"conditional-probe-B")
