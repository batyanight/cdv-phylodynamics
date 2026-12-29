"""Replaying the host table over metadata_clean.tsv (batyanight/home#403)."""
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

from wildphylo.hosts import load_host_table  # noqa: E402

import replay_host_table as rht  # noqa: E402

TABLE = REPO / "config" / "host_groups.tsv"


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = load_host_table(TABLE)

    def row(self, host_raw, canonical="x", group="other"):
        return {"accession": "A1.1", "host_raw": host_raw, "host_canonical": canonical,
                "host_group": group, "host_ambiguous": "False", "strain": "s"}

    def test_mink_has_one_name_whatever_the_spelling(self):
        names = {rht.replay_row(self.row(raw), self.rules)["host_canonical"]
                 for raw in ("mink", "Mustela vison", "Neovison vison", "Neogale vison",
                             "Neovison vison (mink)")}
        self.assertEqual(names, {"Neogale vison"})

    def test_polecat_is_not_filed_as_ferret(self):
        polecat = rht.replay_row(self.row("Mustela putorius"), self.rules)
        ferret = rht.replay_row(self.row("ferret"), self.rules)
        furo = rht.replay_row(self.row("Mustela putorius furo"), self.rules)
        self.assertEqual(polecat["host_canonical"], "Mustela putorius")
        self.assertEqual(ferret["host_canonical"], "Mustela putorius furo")
        self.assertEqual(furo["host_canonical"], "Mustela putorius furo")
        self.assertEqual(polecat["host_group"], "mustelid")

    def test_only_the_host_columns_change(self):
        before = self.row("Vulpes vulpes", canonical="Vulpes sp.", group="wild_canid")
        after = rht.replay_row(before, self.rules)
        self.assertEqual(after["host_canonical"], "Vulpes vulpes")
        for key in before:
            if key not in rht.HOST_COLUMNS:
                self.assertEqual(after[key], before[key])
        self.assertIsNot(after, before)

    def test_ambiguous_is_written_as_a_python_bool_string(self):
        after = rht.replay_row(self.row("zzz unknown host"), self.rules)
        self.assertIn(after["host_ambiguous"], ("True", "False"))


if __name__ == "__main__":
    unittest.main()
