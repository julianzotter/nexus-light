"""Tests fuer tools/work_ack_status.py (Empfaenger-ACK sichtbar machen)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import work_ack_status as was  # noqa: E402

NOW = datetime(2026, 12, 5, 18, 0, tzinfo=timezone.utc)
ORDER = {"id": "D1", "title": "26_12_05_1700_ID03_WO_PANEL-FEED_TO-ID06_LEDGER-PENDING.md",
         "createdTime": "2026-12-05T16:00:00Z", "text": "Feed bauen.", "text_complete": True}


def ack(id_: str, role: str, ref: str, t: str = "2026-12-05T16:20:00Z", complete: bool = True) -> dict:
    return {"id": id_, "title": f"26_12_05_1720_{role}_ACK_PANEL-FEED_LEDGER-PENDING.md",
            "createdTime": t, "text": f"EMPFANG BESTAETIGT: {ref}", "text_complete": complete}


def ev(items: list[dict], max_age: int = 60, complete: bool = True) -> dict:
    return was.evaluate(items, NOW, max_age, listing_complete=complete)


def test_missing_ack_is_overdue_and_red() -> None:
    res = ev([ORDER])
    assert res["overall"] == "RED"
    assert res["orders"][0]["status"] == "OVERDUE"
    assert res["orders"][0]["minutes"] == 120.0


def test_young_order_is_missing_and_yellow() -> None:
    res = ev([ORDER], max_age=180)
    assert (res["overall"], res["orders"][0]["status"]) == ("YELLOW", "MISSING")


def test_ack_by_recipient_with_literal_id_is_green() -> None:
    res = ev([ORDER, ack("A1", "ID06", "D1")])
    row = res["orders"][0]
    assert (res["overall"], res["coverage"]["status"]) == ("GREEN", "FULL")
    assert (row["status"], row["minutes"], row["ack_id"]) == ("ACKED", 20.0, "A1")


def test_ack_by_other_role_does_not_count() -> None:
    res = ev([ORDER, ack("A1", "ID04", "D1")])
    assert res["orders"][0]["status"] == "OVERDUE"


def test_ack_without_literal_reference_is_only_a_candidate() -> None:
    res = ev([ORDER, ack("A1", "ID06", "irgendein Auftrag")])
    row = res["orders"][0]
    assert (res["overall"], row["status"], row["ack_id"]) == ("YELLOW", "ACK_CANDIDATE", "A1")


def test_unreferenced_ack_older_than_order_is_no_candidate() -> None:
    res = ev([ORDER, ack("A1", "ID06", "frueherer Auftrag", t="2026-12-05T15:00:00Z")])
    assert res["orders"][0]["status"] == "OVERDUE"


def test_recipient_from_body_and_per_recipient_rows() -> None:
    order = {"id": "D2", "title": "26_12_05_1700_ID01_AUFTRAG_SCHREIBTEST.md", "text_complete": True,
             "createdTime": "2026-12-05T17:30:00Z", "text": "An: ID04, ID06\nBitte Testdatei schreiben."}
    res = ev([order, ack("A2", "ID06", order["title"], "2026-12-05T17:40:00Z")])
    by_role = {r["recipient"]: r["status"] for r in res["orders"]}
    assert by_role == {"ID04": "MISSING", "ID06": "ACKED"}


def test_no_orders_is_never_green() -> None:
    report = {"id": "R1", "title": "26_12_05_1858_ID06_STATUS_CONNECTIVITY.md", "text_complete": True,
              "createdTime": "2026-12-05T17:51:00Z", "text": "an: ID01"}
    for items in ([], [report]):
        res = ev(items)
        assert (res["overall"], res["orders"]) == ("NO_ORDERS", [])


def test_listing_not_declared_complete_is_unknown_coverage() -> None:
    res = ev([ORDER, ack("A1", "ID06", "D1")], complete=False)
    assert (res["overall"], res["coverage"]["status"]) == ("UNKNOWN_COVERAGE", "PARTIAL")
    assert res["counts"]["ACKED"] == 1  # Zaehlung bleibt sichtbar


def test_truncated_ack_text_of_open_recipient_is_unknown_coverage() -> None:
    res = ev([ORDER, ack("A1", "ID06", "abgeschnitt", complete=False)])
    assert res["overall"] == "UNKNOWN_COVERAGE"
    assert res["coverage"]["unreadable_relevant"] == ["A1"]


def test_order_word_without_readable_recipient_is_unknown_coverage() -> None:
    order = {"id": "D3", "title": "26_12_05_1700_ID01_AUFTRAG_OHNE-TEXT.md",
             "createdTime": "2026-12-05T17:30:00Z", "text": ""}
    assert ev([order])["coverage"]["unreadable_relevant"] == ["D3"]


def test_unrelated_unreadable_file_keeps_full_coverage() -> None:
    binary = {"id": "Z1", "title": "26_12_05_1700_ID03_EXTRACTION-STAGING_001.zip",
              "createdTime": "2026-12-05T17:00:00Z"}
    res = ev([ORDER, ack("A1", "ID06", "D1"), binary])
    assert (res["overall"], res["coverage"]["status"]) == ("GREEN", "FULL")


def test_cli_dir_mode_exit_codes(tmp_path: Path) -> None:
    out = tmp_path / "ack.json"
    args = ["--dir", str(tmp_path), "--now", "2099-01-01T00:00:00Z", "--out", str(out)]
    assert was.main(args) == 3  # leerer Ordner: kein Auftrag, kein GREEN
    (tmp_path / ORDER["title"]).write_text("Feed bauen.", encoding="utf-8")
    assert was.main(args) == 1
    assert json.loads(out.read_text(encoding="utf-8"))["counts"]["OVERDUE"] == 1
    receipt = tmp_path / "26_12_05_1720_ID06_ACK_PANEL-FEED.md"
    receipt.write_text(f"EMPFANG BESTAETIGT: {ORDER['title']}", encoding="utf-8")
    assert was.main(args) == 0
    receipt.write_text("x" * (was.MAX_TEXT_BYTES + 1), encoding="utf-8")  # Bezug nicht mehr lesbar
    assert was.main(args) == 3
    assert json.loads(out.read_text(encoding="utf-8"))["overall"] == "UNKNOWN_COVERAGE"


def test_cli_listing_formats(tmp_path: Path) -> None:
    items = [ORDER, ack("A1", "ID06", "D1")]
    legacy, declared = tmp_path / "legacy.json", tmp_path / "declared.json"
    legacy.write_text(json.dumps(items), encoding="utf-8")
    declared.write_text(json.dumps({"complete": True, "items": items}), encoding="utf-8")
    now = ["--now", "2026-12-05T18:00:00Z"]
    assert was.main(["--listing", str(legacy), *now]) == 3  # Vollstaendigkeit nicht erklaert
    assert was.main(["--listing", str(declared), *now]) == 0


def test_cli_bad_input_returns_2(tmp_path: Path) -> None:
    assert was.main(["--listing", str(tmp_path / "fehlt.json")]) == 2
    bad = tmp_path / "bad.json"
    bad.write_text('{"complete": true, "items": "keine Liste"}', encoding="utf-8")
    assert was.main(["--listing", str(bad)]) == 2


# Gegenproben F-PR2-01 (ID03, 06.12.2026): alle drei ergaben vorher GREEN.
def test_ack_older_than_the_order_never_counts() -> None:
    res = ev([ORDER, ack("A1", "ID06", "D1", t="2026-12-04T16:00:00Z")])
    assert (res["overall"], res["orders"][0]["status"], res["orders"][0]["ack_id"]) == ("RED", "OVERDUE", None)


def test_reference_must_be_a_whole_token() -> None:
    res = ev([ORDER, ack("A1", "ID06", "D10")])
    assert (res["overall"], res["orders"][0]["status"]) == ("YELLOW", "ACK_CANDIDATE")
    assert was.refers_to("EMPFANG: D1.", "D1") and not was.refers_to("D10", "D1") and not was.refers_to("XD1", "D1")


def test_reference_in_truncated_text_is_only_a_candidate() -> None:
    res = ev([ORDER, ack("A1", "ID06", "D1", complete=False)])
    assert (res["overall"], res["orders"][0]["status"]) == ("UNKNOWN_COVERAGE", "ACK_CANDIDATE")
    assert res["coverage"]["unreadable_relevant"] == ["A1"]


def test_ack_dated_after_the_check_time_never_counts() -> None:
    res = ev([ORDER, ack("A1", "ID06", "D1", t="2026-12-05T19:00:00Z")])
    assert (res["overall"], res["orders"][0]["status"]) == ("RED", "OVERDUE")


def test_ack_at_order_time_and_at_check_time_counts() -> None:
    for t in ("2026-12-05T16:00:00Z", "2026-12-05T18:00:00Z"):
        assert ev([ORDER, ack("A1", "ID06", "D1", t=t)])["overall"] == "GREEN"
