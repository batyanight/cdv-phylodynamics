"""AF259552 is not an active reference anchor (stdlib only). batyanight/home#408."""
import unittest
from pathlib import Path

TABLE = Path(__file__).resolve().parents[1] / "config" / "lineage_references.tsv"


class ExcludedAnchor(unittest.TestCase):
    def test_af259552_excluded_and_seven_nucleotide_anchors(self):
        rows = [l.split("\t") for l in TABLE.read_text().splitlines() if l and not l.startswith("#")]
        self.assertNotIn("AF259552", [r[0] for r in rows])
        self.assertEqual(sum(1 for r in rows if r[3] == "nuc"), 7)
        self.assertIn("# EXCLUDED: AF259552", TABLE.read_text())


if __name__ == "__main__":
    unittest.main()
