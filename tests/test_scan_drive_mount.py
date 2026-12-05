"""scan_drive_mount: shortcuts are SKIPPED, other roots survive a rescan, duplicate ids are dropped."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import scan_drive_mount as sdm  # noqa: E402


def test_google_shortcut_is_skipped_not_error(tmp_path: Path) -> None:
    root = tmp_path / "Meine Ablage"
    (root / "_dev").mkdir(parents=True)
    (root / "_dev" / "plan.gdoc").write_text('{"url": "x"}', encoding="utf-8")
    (root / "_dev" / "a.md").write_text("x", encoding="utf-8")
    recs = {r["name"]: r for r in (sdm.make_record(p, root, 1 << 20, False) for p in sdm.iter_files(root / "_dev"))}
    assert recs["plan.gdoc"]["status"] == "SKIPPED" and recs["plan.gdoc"]["sha256"] is None
    assert recs["a.md"]["status"] == "FOUND" and recs["a.md"]["sha256"]


def test_merge_keeps_other_roots_and_drops_duplicates() -> None:
    github = {"id": "g1", "root": "julianzotter", "path": "nexus-platform/x.yml"}
    old_drive = {"id": "d0", "root": "Google Drive", "path": "_dev/old.md"}
    new = [{"id": "d1", "root": "Google Drive", "path": "_dev/desktop.ini"},
           {"id": "d1", "root": "Google Drive", "path": "_dev/desktop.ini"}]
    out = sdm.merge_records([github, old_drive], new)
    assert [r["id"] for r in out] == ["g1", "d1"]  # old Drive scan replaced, GitHub record kept, duplicate dropped


def test_main_preserves_existing_foreign_root(tmp_path: Path, monkeypatch) -> None:
    root = tmp_path / "Meine Ablage"
    (root / "_dev").mkdir(parents=True)
    (root / "_dev" / "a.md").write_text("x", encoding="utf-8")
    out = tmp_path / "file-registry.jsonl"
    out.write_text(json.dumps({"id": "g1", "root": "julianzotter", "path": "p", "status": "FOUND", "sha256": "0" * 64}) + "\n", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["scan", "--drive-root", str(root), "--folder", "_dev", "--output", str(out)])
    assert sdm.main() == 0
    roots = [json.loads(line)["root"] for line in out.read_text(encoding="utf-8").splitlines()]
    assert roots == ["julianzotter", "Google Drive"]
