import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

from coverage_stats import calculate_coverage, hash_counts, hash_metrics  # noqa: E402
from validate_registry import _check_hash_entry  # noqa: E402

SRC = "fixture"


def found(sha: str | None = "a" * 64, **extra) -> dict:
    return {"root": SRC, "status": "FOUND", "sha256": sha, **extra}


class HashGateTests(unittest.TestCase):
    """F01: SHA-256 quote is hashed / hash_eligible, separate from indexed / accessible."""

    def _stats(self, records: list[dict]) -> dict:
        with patch("coverage_stats.SOURCE_NAMES", (SRC,)):
            return calculate_coverage(records, {})

    def test_hash_quote_is_separate_from_inventory_coverage(self):
        records = [found(), found(), found(None, hash_skipped="size limit"), {"root": SRC, "status": "SKIPPED", "sha256": None}]
        entry = self._stats(records)["sources"][SRC]
        self.assertAlmostEqual(entry["coverage_percent"], 75.0)
        self.assertEqual((entry["hash_eligible"], entry["hashed"], entry["hash_skipped"]), (3, 2, 1))
        self.assertAlmostEqual(entry["hash_coverage_percent"], 2 / 3 * 100)
        self.assertEqual(entry["atlas_gate"]["status"], "FAIL")
        self.assertEqual(_check_hash_entry(SRC, entry), [])

    def test_gate_passes_above_threshold_and_total_sums(self):
        stats = self._stats([found() for _ in range(9)] + [found(None)])
        self.assertEqual(stats["sources"][SRC]["atlas_gate"]["status"], "PASS")
        self.assertEqual(stats["total"]["hashed"], 9)
        self.assertEqual(stats["total"]["atlas_gate"]["status"], "PASS")

    def test_missing_sha_field_makes_gate_unknown(self):
        entry = self._stats([found(), {"root": SRC, "status": "FOUND"}])["sources"][SRC]
        self.assertIsNone(entry["hashed"])
        self.assertIsNone(entry["hash_coverage_percent"])
        self.assertEqual(entry["atlas_gate"]["status"], "UNKNOWN")
        self.assertEqual(_check_hash_entry(SRC, entry), [])

    def test_incomplete_source_has_unknown_gate(self):
        with patch("coverage_stats.SOURCE_NAMES", (SRC,)):
            stats = calculate_coverage([found()], {SRC: "scan interrupted"})
        self.assertEqual(stats["total"]["atlas_gate"]["status"], "UNKNOWN")

    def test_validator_rejects_wrong_gate(self):
        counts = hash_counts([found(), found(None)])
        entry = {**counts, **hash_metrics(counts)}
        entry["atlas_gate"] = {**entry["atlas_gate"], "status": "PASS"}
        self.assertTrue(any("atlas_gate" in e for e in _check_hash_entry("x", entry)))


if __name__ == "__main__":
    unittest.main()
