"""Each config holds imprecise_date_policy once, under dates:, with a valid value (stdlib only).

batyanight/home#405 and #406. wildphylo's `config validate` accepts a duplicated
key and any policy string, so this repo checks it itself.
"""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
POLICIES = {"midpoint", "interval", "exclude"}


def policy_lines(path):
    """(line number, enclosing top-level section, value) for each uncommented key."""
    section = None
    out = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        top = re.match(r"([A-Za-z_][\w-]*):", line)
        if top:
            section = top.group(1)
        m = re.match(r"\s*imprecise_date_policy:\s*([^\s#]+)", line)
        if m:
            out.append((n, section, m.group(1)))
    return out


class ConfigKeys(unittest.TestCase):
    def test_policy_once_under_dates_with_valid_value(self):
        for path in sorted((REPO / "config").glob("*.yaml")):
            with self.subTest(config=path.name):
                found = policy_lines(path)
                self.assertEqual(len(found), 1, f"{path.name}: {found}")
                _, section, value = found[0]
                self.assertEqual(section, "dates")
                self.assertIn(value, POLICIES)


if __name__ == "__main__":
    unittest.main()
