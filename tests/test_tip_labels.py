"""The combined MCC's tips match a per-seed MCC's, bar one documented relabel.

batyanight/home#357, item 4. The published combined tree names MK487378 by its
GenBank host (ailurid); the chain, and so every per-seed tree, named it by the
model state it sampled (wild_felid). That one substitution is the only
difference allowed between the two tip sets. Anything else means a tree was
rebuilt from different data.
"""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
COMBINED = REPO / "beast/clade3/run100M_fixed/clade3_mcc_fixed.tree"
PER_SEED = REPO / "beast/clade3/run100M_fixed/seed12345/clade3_mcc_seed12345.tree"

# The one relabel recorded in METHODS 9.2 and 9.3: per-seed name -> combined name.
DOCUMENTED_RELABELS = {"MK487378|wild_felid|2016.500": "MK487378|ailurid|2016.500"}

TAXLABELS = re.compile(r"Taxlabels(.*?);", re.DOTALL | re.IGNORECASE)
LABEL = re.compile(r"[A-Za-z0-9_.]+\|[a-z_]+\|[0-9.]+")


def tip_labels(path):
    """The taxon labels of a BEAST NEXUS tree, as a set."""
    block = TAXLABELS.search(path.read_text())
    if block is None:
        raise AssertionError(f"no Taxlabels block in {path}")
    labels = LABEL.findall(block.group(1))
    if not labels:
        raise AssertionError(f"no taxon labels parsed from {path}")
    return set(labels)


class CombinedMatchesPerSeed(unittest.TestCase):
    def test_only_the_documented_relabel_differs(self):
        combined = tip_labels(COMBINED)
        expected = {DOCUMENTED_RELABELS.get(label, label) for label in tip_labels(PER_SEED)}
        self.assertEqual(combined, expected)

    def test_the_relabel_is_actually_present(self):
        """Guard against the map going stale if a tree is ever regenerated."""
        combined = tip_labels(COMBINED)
        per_seed = tip_labels(PER_SEED)
        for old, new in DOCUMENTED_RELABELS.items():
            self.assertIn(old, per_seed, f"{old} is no longer a per-seed tip")
            self.assertIn(new, combined, f"{new} is no longer a combined tip")


if __name__ == "__main__":
    unittest.main()
