"""hosts.wild_groups covers every wild carnivore group the host table produces (stdlib only).

batyanight/home#407. `config/host_groups.tsv` produces 12 host groups. Four of
them are not wild carnivores: `domestic_dog` (a carnivore, not wild), `primate`,
`other` and `unknown`. Every other produced group has to be named in
`hosts.wild_groups`, in every config, or a sequence quietly drops out of every
"wild" count. wildphylo's `config validate` only warns the other way round,
about a group named in the config that the table never produces, so this repo
checks this direction itself.

The published composition in METHODS §5 is the second check: the wild total
there (823 of 1761) has to equal the sum of the per-group counts for the groups
`wild_groups` names, or the config and the paper are counting different things.
"""
import re
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CONFIG_DIR = REPO / "config"
HOST_TABLE = CONFIG_DIR / "host_groups.tsv"
METHODS = REPO / "METHODS.md"

# Groups the host table produces that are deliberately not wild carnivores.
NOT_WILD = {"domestic_dog", "primate", "other", "unknown"}

PUBLISHED_WILD_TOTAL = 823
PUBLISHED_TIPS = 1761


def produced_groups(path=HOST_TABLE):
    """Every host_group value in the pattern table."""
    groups = set()
    for line in path.read_text().splitlines():
        if line.startswith("#") or not line.strip():
            continue
        fields = line.split("\t")
        if len(fields) >= 3 and fields[2].strip():
            groups.add(fields[2].strip())
    return groups


def wild_groups(path):
    """hosts.wild_groups from a config, written either as a flow list or a block list."""
    lines = path.read_text().splitlines()
    for n, line in enumerate(lines):
        m = re.match(r"\s*wild_groups:\s*(.*)", line)
        if not m:
            continue
        rest = m.group(1).split("#")[0].strip()
        if rest.startswith("["):
            return [v.strip() for v in rest.strip("[]").split(",") if v.strip()]
        items = []
        for later in lines[n + 1:]:
            item = re.match(r"\s*-\s*([^\s#]+)", later)
            if not item:
                break
            items.append(item.group(1))
        return items
    raise AssertionError(f"{path.name} has no hosts.wild_groups")


def published_composition(path=METHODS):
    """The ML tree's host composition table in METHODS section 5, as {group: n}.

    Only that table: later sections give the composition of the clade-3 subsample,
    whose rows look the same.
    """
    counts = {}
    seen_marker = False
    for line in path.read_text().splitlines():
        if "host composition" in line:
            seen_marker = True
            continue
        if not seen_marker:
            continue
        m = re.match(r"\|\s*([a-z_]+)\s*\|\s*(\d+)\s*\|\s*[\d.]+\s*\|", line)
        if m:
            counts[m.group(1)] = int(m.group(2))
        elif counts:
            break
    return counts


class WildGroupsCoverTheHostTable(unittest.TestCase):
    def test_every_produced_wild_group_is_named_in_every_config(self):
        expected = produced_groups() - NOT_WILD
        self.assertIn("pinniped", expected, "host table no longer produces pinniped")
        for path in sorted(CONFIG_DIR.glob("*.yaml")):
            with self.subTest(config=path.name):
                named = set(wild_groups(path))
                self.assertEqual(
                    expected - named,
                    set(),
                    f"{path.name}: produced wild groups missing from wild_groups",
                )
                self.assertEqual(
                    named - expected,
                    set(),
                    f"{path.name}: wild_groups names groups the table never produces",
                )

    def test_config_wild_total_matches_the_published_total(self):
        counts = published_composition()
        self.assertEqual(sum(counts.values()), PUBLISHED_TIPS, counts)
        named = wild_groups(CONFIG_DIR / "cdv.yaml")
        self.assertEqual(sum(counts[g] for g in named), PUBLISHED_WILD_TOTAL, counts)


if __name__ == "__main__":
    unittest.main()
