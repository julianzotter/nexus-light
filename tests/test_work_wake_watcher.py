"""Tests fuer tools/work_wake_watcher.py (Weck-Waechter auf Basis work_ack_status)."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import work_wake_watcher as ww  # noqa: E402

T0 = "2026-12-07T00:00:00Z"
T1 = "2026-12-07T00:01:00Z"
T2 = "2026-12-07T00:02:00Z"
ORDER_07 = "26_12_07_0001_ID06_WO_REGISTRY_TO-ID07_LEDGER-PENDING.md"
ORDER_03 = "26_12_07_0001_ID06_WO_REVIEW_TO-ID03_LEDGER-PENDING.md"


def put(d: Path, name: str, text: str = "Auftrag.", when: str = T0) -> None:
    path = d / name
    path.write_text(text, encoding="utf-8")
    timestamp = ww.was.parse_time(when).timestamp()
    os.utime(path, (timestamp, timestamp))


def call(tmp: Path, now: str, *extra: str) -> str:
    args = ["--dir", str(tmp / "WORK"), "--state", str(tmp / "s.json"),
            "--wake-log", str(tmp / "wake.jsonl"), "--now", now, *extra]
    return ww.run(ww.build_parser().parse_args(args), ww.was.parse_time(now))


def log_lines(tmp: Path) -> list[dict]:
    p = tmp / "wake.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def setup(tmp: Path) -> Path:
    work = tmp / "WORK"
    work.mkdir()
    put(work, "26_12_01_1200_ID03_WO_ALT_TO-ID07_LEDGER-PENDING.md")  # Rueckstau
    return work


def test_first_run_is_baseline_without_wake(tmp_path: Path) -> None:
    setup(tmp_path)
    assert call(tmp_path, T0).startswith("BASELINE files=1 open_known=1")
    assert log_lines(tmp_path) == []


def test_new_order_wakes_once_then_idle(tmp_path: Path) -> None:
    work = setup(tmp_path)
    call(tmp_path, T0)
    put(work, ORDER_07)
    assert call(tmp_path, T1) == "SCAN files=2 wake_events=1"
    assert call(tmp_path, T2) == "IDLE"
    rows = log_lines(tmp_path)
    assert [(r["recipient"], r["order_id"], r["event"]) for r in rows] == [("ID07", ORDER_07, "WAKE")]


def test_acked_order_is_not_woken(tmp_path: Path) -> None:
    work = setup(tmp_path)
    call(tmp_path, T0)
    put(work, ORDER_07)
    put(work, "26_12_07_0002_ID07_ACK_REGISTRY_LEDGER-PENDING.md", f"Empfang: {ORDER_07}")
    assert call(tmp_path, T1) == "SCAN files=3 wake_events=0"


def test_recipient_filter(tmp_path: Path) -> None:
    work = setup(tmp_path)
    call(tmp_path, T0, "--recipient", "ID07")
    put(work, ORDER_03)
    assert call(tmp_path, T1, "--recipient", "ID07") == "SCAN files=2 wake_events=0"


def test_script_never_writes_into_work(tmp_path: Path) -> None:
    work = setup(tmp_path)
    call(tmp_path, T0)
    put(work, ORDER_07)
    before = sorted(os.listdir(work))
    call(tmp_path, T1)
    assert sorted(os.listdir(work)) == before
    assert not any("ACK" in n and "ID07" in n for n in before)


def test_on_wake_command_gets_order_path(tmp_path: Path) -> None:
    work = setup(tmp_path)
    call(tmp_path, T0)
    put(work, ORDER_07)
    marker = tmp_path / "marker.txt"
    cmd = f'"{sys.executable}" -c "import sys,pathlib; pathlib.Path(r\'{marker}\').write_text(sys.argv[1])"'
    assert call(tmp_path, T1, "--on-wake", cmd) == "SCAN files=2 wake_events=1"
    assert marker.read_text() == str(work / ORDER_07)
    assert log_lines(tmp_path)[0]["result"] == "ON_WAKE_RC=0"

def test_future_ack_is_ignored(tmp_path: Path) -> None:
    work = setup(tmp_path)
    call(tmp_path, T0)
    put(work, ORDER_07)
    put(work, "26_12_07_0002_ID07_ACK_REGISTRY.md", ORDER_07, when=T2)
    assert call(tmp_path, T1) == "SCAN files=3 wake_events=1"


def test_failed_wake_retries_and_stops_after_success(tmp_path: Path) -> None:
    work = setup(tmp_path)
    call(tmp_path, T0)
    put(work, ORDER_07)
    for code in (1, 0):
        cmd = f'"{sys.executable}" -c "import sys; sys.exit({code})"'
        assert call(tmp_path, T1, "--on-wake", cmd).endswith("wake_events=1")
    assert call(tmp_path, T2) == "IDLE"
    assert [r["result"] for r in log_lines(tmp_path)] == ["ON_WAKE_RC=1", "ON_WAKE_RC=0"]


def test_repeated_launch_failure_is_bounded(tmp_path: Path) -> None:
    work = setup(tmp_path)
    call(tmp_path, T0)
    put(work, ORDER_07)
    for _ in range(ww.MAX_WAKE_ATTEMPTS):
        assert call(tmp_path, T1, "--on-wake", "nonexistent-nexus-test-command").endswith("wake_events=1")
    assert call(tmp_path, T2) == "IDLE"
    assert len(log_lines(tmp_path)) == ww.MAX_WAKE_ATTEMPTS
