"""config/cdv.yaml matches the published BEAST run (stdlib only).

batyanight/home#404 and #405. The config is the reference implementation of the
published run, so where the two differ the config is wrong. The published XML
has the host-trait rate indicators fixed (no BSSVS) and fixed tip dates (no
MRCAPrior or TipDatesRandomWalker, which is what the 'midpoint' policy gives).
"""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CONFIG = REPO / "config" / "cdv.yaml"
XML = REPO / "beast/clade3/run100M_fixed/seed12345/clade3_5state_fixed.xml"


def key_values(path, key):
    """Every uncommented 'key: value' line in a YAML file, as (line number, value)."""
    out = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        m = re.match(rf"\s*{key}:\s*([^\s#]+)", line)
        if m:
            out.append((n, m.group(1)))
    return out


class PublishedRunMatchesConfig(unittest.TestCase):
    def test_bssvs_matches_published_rate_indicators(self):
        xml = XML.read_text()
        fixed = re.search(r"<rateIndicator\b[^>]*estimate=\"false\"", xml) is not None
        self.assertTrue(fixed, "published XML no longer has fixed rate indicators")
        self.assertNotIn("BitFlipOperator", xml)
        self.assertEqual([v for _, v in key_values(CONFIG, "bssvs")], ["false"])

    def test_tip_date_policy_matches_published_xml(self):
        xml = XML.read_text()
        self.assertNotIn("MRCAPrior", xml)
        self.assertNotIn("TipDatesRandomWalker", xml)
        self.assertEqual([v for _, v in key_values(CONFIG, "imprecise_date_policy")], ["midpoint"])


if __name__ == "__main__":
    unittest.main()
