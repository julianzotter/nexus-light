"""Tests for local_stack/nexus_local/panel_sync.py and the /panel routes (no network, faked GitHub/Sites)."""
from __future__ import annotations

import json
import sys
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "local_stack"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from nexus_local import panel_sync as ps  # noqa: E402
from test_local_stack import FakeSup, free_port, req, serve  # noqa: E402

RUN_LOG = b'2026 {"status": "BLOCKED", "reason": "OAUTH_HTTP_400_INVALID_GRANT", "x": 1}\n{"evidence_gate": "BLOCKED", "reason": "DRIVE_POLL_NOT_OPERATIONAL"}'


def iso_ago(hours: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()


def control_file(tmp: Path, hours: float = 1) -> Path:
    p = tmp / "control.json"
    p.write_text(json.dumps({"schemaVersion": "4.1.0", "asOf": iso_ago(hours), "projects": [{"id": "p205", "title": "P205", "state": "RED"}],
                             "orders": [["P205-R02", "P0", "p205", "Excel", "ID02", "ID06", "RED", "NO_ACK", "x"]]}), encoding="utf-8")
    return p


class FakeGet:
    """Routes URLs to canned responses and counts calls."""

    def __init__(self, routes: dict[str, tuple[int, bytes]]):
        self.routes, self.calls = routes, []

    def __call__(self, url, headers, timeout=15, max_bytes=0):
        self.calls.append((url, headers))
        for key, (code, body) in self.routes.items():
            if key in url:
                return code, {"ETag": '"e1"'}, body
        return 404, {}, b""


def gh_routes(fail: bool = True) -> dict:
    run = {"name": "NEXUS Drive to GitHub", "status": "completed", "conclusion": "failure" if fail else "success",
           "html_url": "u", "created_at": iso_ago(1), "id": 7}
    return {"pulls?state": (200, json.dumps([{"number": 162, "title": "t", "head": {"sha": "s1", "ref": "b"}, "draft": False,
                                              "html_url": "p", "updated_at": iso_ago(1)}]).encode()),
            "commits/s1/check-runs": (200, json.dumps({"check_runs": [{"conclusion": "success"}]}).encode()),
            "actions/runs?branch=main": (200, json.dumps({"workflow_runs": [run]}).encode()),
            "actions/runs/7/jobs": (200, json.dumps({"jobs": [{"id": 70, "conclusion": "failure"}]}).encode()),
            "actions/jobs/70/logs": (200, RUN_LOG)}


def test_control_fresh_stale_missing(tmp_path):
    assert ps.collect_control(control_file(tmp_path, 1), 86400)["status"] == "OK"
    stale = ps.collect_control(control_file(tmp_path, 72), 86400)
    assert stale["status"] == "STALE" and stale["light"] == "YELLOW"
    assert ps.collect_control(tmp_path / "nope.json", 86400)["light"] == "GREY"
    assert stale["data"]["orders"][0]["state"] == "RED"


def test_github_reasons_from_log_and_cached():
    get = FakeGet(gh_routes())
    gh = ps.GitHub("o/r", "", get)
    src = ps.collect_github(gh)
    assert src["status"] == "OK" and src["data"]["failing"] == 1
    assert src["data"]["workflows"][0]["reasons"] == ["OAUTH_HTTP_400_INVALID_GRANT", "DRIVE_POLL_NOT_OPERATIONAL"]
    n = len(get.calls)
    ps.collect_github(gh)
    assert not any("logs" in u for u, _ in get.calls[n:])  # finished run: log read once


def test_github_reason_falls_back_to_failed_step_without_log():
    routes = gh_routes()
    routes["actions/runs/7/jobs"] = (200, json.dumps({"jobs": [{"id": 70, "conclusion": "failure", "steps": [
        {"name": "Run python -m pytest -q tests", "conclusion": "failure"}, {"name": "ok", "conclusion": "success"}]}]}).encode())
    routes["actions/jobs/70/logs"] = (403, b"")
    flows = ps.GitHub("o/r", "", FakeGet(routes)).workflows()
    assert flows[0]["reasons"] == ["STEP: Run python -m pytest -q tests"]


def test_github_http_error_is_blocked():
    src = ps.collect_github(ps.GitHub("o/r", "", FakeGet({"pulls": (403, b"")})))
    assert src["status"] == "BLOCKED" and "403" in src["reason"]


def test_datapoint_token_etag_304():
    assert ps.DataPoint("https://x", "").collect()["light"] == "GREY"  # no token -> unknown, never green
    get = FakeGet({"/api/v1/work-orders": (200, b'{"version":2,"orders":[{"order":"WO-1"}]}')})
    dp = ps.DataPoint("https://x", "tok", get)
    assert dp.collect()["data"]["orders"][0]["order"] == "WO-1"
    assert get.calls[0][1]["OAI-Sites-Authorization"] == "Bearer tok"
    get.routes = {"/api/v1/work-orders": (304, b"")}
    second = dp.collect()
    assert get.calls[1][1]["If-None-Match"] == '"e1"' and second["not_modified"] and second["data"]["orders"]


def test_ledger_pending(tmp_path):
    (tmp_path / "reports" / "a").mkdir(parents=True)
    (tmp_path / "reports" / "a" / "26_11_25_X_LEDGER-PENDING.md").write_text("x")
    src = ps.collect_ledger(tmp_path)
    assert src["data"]["count"] == 1 and src["light"] == "YELLOW"


def test_blockers_and_overall_worst_and_stable_hash(tmp_path):
    src = {"control": ps.collect_control(control_file(tmp_path), 86400), "github": ps.collect_github(ps.GitHub("o/r", "", FakeGet(gh_routes()))),
           "datapoint": ps.DataPoint("https://x", "").collect(), "ledger": ps.collect_ledger(tmp_path)}
    st = ps.build_state(src, {"generated_at": "t1"})
    assert st["overall"] == "RED"
    first = st["blockers"][0]
    assert first["light"] == "RED" and "configure_drive_oauth" in first["fix"]
    assert any(b["area"] == "PR #162" for b in st["blockers"])
    time.sleep(1.1)
    src["datapoint"] = ps.DataPoint("https://x", "").collect()  # new checked_at only
    assert ps.build_state(src, {"generated_at": "t2"})["content_sha256"] == st["content_sha256"]


def make_sync(tmp_path, export=True):
    cfg = {"_runtime": str(tmp_path / "rt"), "paths": {"repo": str(tmp_path)},
           "panel": {"control_data": str(control_file(tmp_path)), "export_dir": str(tmp_path / "G" / "CONTROL-PANEL") if export else None}}
    sync = ps.PanelSync(cfg, lambda p: Path(p) if p else None)
    sync.gh = ps.GitHub("o/r", "", FakeGet(gh_routes()))
    return sync


def test_tick_exports_only_on_change(tmp_path):
    sync = make_sync(tmp_path)
    r1 = sync.tick()
    out = tmp_path / "G" / "CONTROL-PANEL"
    assert r1["changed"] and (out / "NEXUS-CONTROL-PANEL.html").is_file() and (out / "panel.js").is_file()
    snap = (out / "panel_snapshot.js").read_text(encoding="utf-8")
    assert snap.startswith("window.NEXUS_PANEL_SNAPSHOT = ") and "Bearer" not in snap
    digest = (out / "panel_state.json.sha256").read_text().split()[0]
    assert digest == ps.sha256_bytes((out / "panel_state.json").read_bytes())
    mtime = (out / "panel_state.json").stat().st_mtime_ns
    assert not sync.tick()["changed"]
    assert (out / "panel_state.json").stat().st_mtime_ns == mtime  # no Drive churn
    assert len((tmp_path / "rt" / "logs" / "panel_changes.ndjson").read_text().splitlines()) == 1


def test_routes_etag_and_stream(tmp_path):
    from nexus_local import control_tower
    sup = FakeSup(tmp_path)
    sup.panel = make_sync(tmp_path, export=False)
    sup.panel.tick()
    port = free_port()
    srv = serve(control_tower.build_server(sup, port))
    base, auth = f"http://127.0.0.1:{port}", {"Authorization": "Bearer " + sup.token}
    try:
        assert req(base + "/api/panel")[0] == 401
        code, hdr, body = req(base + "/api/panel", headers=auth)
        assert code == 200 and body["overall"] == "RED"
        assert req(base + "/api/panel", headers={**auth, "If-None-Match": hdr["ETag"]})[0] == 304
        with urllib.request.urlopen(urllib.request.Request(base + "/panel")) as r:
            assert b"panel.js" in r.read()
        r = urllib.request.urlopen(urllib.request.Request(base + "/api/panel/stream", headers=auth), timeout=5)
        assert r.headers["Content-Type"].startswith("text/event-stream")
        assert r.readline().startswith(b"event: state")
        r.close()
    finally:
        srv.shutdown(); srv.server_close()


def test_stream_wakes_on_change(tmp_path):
    sync = make_sync(tmp_path, export=False)
    sync.tick()
    known = sync.state["content_sha256"]
    got = {}
    t = threading.Thread(target=lambda: got.update(s=sync.wait_change(known, 5)))
    t.start()
    sync.gh = ps.GitHub("o/r", "", FakeGet(gh_routes(fail=False)))
    sync._gh_cache = None
    sync.tick()
    t.join(3)
    assert got["s"]["content_sha256"] != known


def test_mcp_panel_state_tool(tmp_path):
    from nexus_local import mcp_gateway
    sup = FakeSup(tmp_path)
    sup.panel = make_sync(tmp_path, export=False)
    sup.panel.tick()
    tools = mcp_gateway.Tools({"paths": {}, "ollama": {}, "search": {}}, sup)
    assert "panel_state" in [t["name"] for t in tools.list()]
    res = tools.call("panel_state", {})
    assert res["overall"] == "RED" and res["blockers"]


def test_ledger_scans_work_reports(tmp_path):
    base = tmp_path / "WORK" / "REPORTS"
    base.mkdir(parents=True)
    (base / "x_LEDGER-PENDING.md").write_text("x")
    assert ps.collect_ledger(tmp_path)["data"]["pending"] == ["WORK/REPORTS/x_LEDGER-PENDING.md"]


def test_control_prefers_generated_when_no_explicit_path(tmp_path):
    sync = make_sync(tmp_path)
    sync.control_path = None
    base = tmp_path / "apps/control-panel"
    assert sync.resolved_control_path() == base / "data/control-data.base.json"
    generated = base / "dist/control-data.json"
    generated.parent.mkdir(parents=True)
    generated.write_text("{}")
    assert sync.resolved_control_path() == generated
    sync.control_path = tmp_path / "explicit.json"
    assert sync.resolved_control_path() == tmp_path / "explicit.json"


def test_github_reason_cache_distinguishes_rerun_attempt():
    get = FakeGet(gh_routes())
    gh = ps.GitHub("o/r", "", get)
    assert gh.reasons(7, 1)[0] == "OAUTH_HTTP_400_INVALID_GRANT"
    get.routes["actions/jobs/70/logs"] = (200, b'{"reason":"TARGET_VERSION_CONFLICT"}')
    assert gh.reasons(7, 2) == ["TARGET_VERSION_CONFLICT"]
