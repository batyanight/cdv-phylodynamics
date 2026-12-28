"""The tracked host species names are the ones config/host_groups.tsv gives.

batyanight/home#403. data/processed/metadata_clean.tsv is tracked as the
record of host assignments, and the Auspice `species` attribute is read from
its `host_canonical` column (METHODS 12.1). Both were written on 2026-08-30;
the table's species-name fix (9e3754a) came on 2026-09-18, so the tracked file
still carries names the old table gave. Every host_canonical value, and every
Auspice tip's species, must be the one the committed table gives the same
row's host_raw, unless the (host_raw, stored name) pair is listed in
DOCUMENTED_DIFFERENCES with the reason it stands.

The replay uses wildphylo's own matcher (word-boundary, first match wins), not
a re-implementation, so it agrees with what `wildphylo curate metadata` does.
"""
import csv
import json
import unittest
from pathlib import Path

from wildphylo.hosts import load_host_table, normalize_host

REPO = Path(__file__).resolve().parents[1]
TABLE = REPO / "config" / "host_groups.tsv"
METADATA = REPO / "data" / "processed" / "metadata_clean.tsv"
AUSPICE = REPO / "auspice" / "cdv-phylodynamics.json"

PENDING = ("pending home#403: written before the 9e3754a table fix; "
           "regenerate the file or give the reason the stored name stands")

# (host_raw, stored host_canonical) -> reason the stored name stands.
# The comment gives the name the table gives today.
DOCUMENTED_DIFFERENCES = {
    ("Arctocephalus forsteri (Fur seal)", "Phoca sp."): PENDING,  # Arctocephalus sp.
    ("Baikal seal", "Phoca sp."): PENDING,  # Pusa sibirica
    ("Brown Hyena", "Crocuta crocuta"): PENDING,  # Parahyaena brunnea
    ("Caspian seal", "Phoca sp."): PENDING,  # Pusa caspica
    ("Cerdocyon thous (crab-eating fox)", "Vulpes sp."): PENDING,  # Cerdocyon thous
    ("Ethiopian wolf", "Canis lupus"): PENDING,  # Canis simensis
    ("Eurasian Lynx (Lynx lynx)", "Lynx sp."): PENDING,  # Lynx lynx
    ("Eurasian lynx (Lynx lynx)", "Lynx sp."): PENDING,  # Lynx lynx
    ("Golden jackal", "Canis sp."): PENDING,  # Canis aureus
    ("golden jackal", "Canis sp."): PENDING,  # Canis aureus
    ("Lynx lynx", "Lynx sp."): PENDING,  # Lynx lynx
    ("Lynx pardinus", "Lynx sp."): PENDING,  # Lynx pardinus
    ("Martes pennanti (fisher)", "Martes sp."): PENDING,  # Pekania pennanti
    ("Martes zibellina", "Martes sp."): PENDING,  # Martes zibellina
    ("Mustela putorius", "Mustela sp."): PENDING,  # Mustela putorius furo
    ("Mustela putorius furo", "Mustela sp."): PENDING,  # Mustela putorius furo
    ("Neovison vison", "Neovison vison"): PENDING,  # Neogale vison
    ("Neovison vison (mink)", "Neovison vison"): PENDING,  # Neogale vison
    ("Neovison vison; female", "Neovison vison"): PENDING,  # Neogale vison
    ("Vulpes lagopus", "Vulpes sp."): PENDING,  # Vulpes lagopus
    ("Vulpes lagopus (fox)", "Vulpes sp."): PENDING,  # Vulpes lagopus
    ("Vulpes vulpes", "Vulpes sp."): PENDING,  # Vulpes vulpes
    ("Vulpes_vulpes", "Vulpes sp."): PENDING,  # Vulpes vulpes
    ("Vulpes zerda", "Vulpes sp."): PENDING,  # Vulpes zerda
    ("bat-eared fox", "Vulpes vulpes"): PENDING,  # Otocyon megalotis
}


def metadata_rows():
    with METADATA.open(newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def species_by_accession(rows, rules):
    """Accession without version -> (host_raw, stored host_canonical, table canonical)."""
    out = {}
    for row in rows:
        match = normalize_host(row["host_raw"], rules)
        out[row["accession"].split(".")[0]] = (row["host_raw"], row["host_canonical"],
                                               match.canonical)
    return out


def undocumented(triples, documented):
    """The (host_raw, shown, table) triples that differ and are not documented."""
    return sorted({(raw, shown, table) for raw, shown, table in triples
                   if shown != table and (raw, shown) not in documented})


def tips(node):
    """Every leaf of an Auspice v2 tree."""
    children = node.get("children")
    if not children:
        yield node
        return
    for child in children:
        yield from tips(child)


class HostNamesMatchTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = load_host_table(TABLE)
        cls.rows = metadata_rows()
        cls.species = species_by_accession(cls.rows, cls.rules)

    def test_host_group_matches_table(self):
        # The field the trait analysis uses: no difference is allowed here.
        wrong = [(r["accession"], r["host_raw"], r["host_group"])
                 for r in self.rows
                 if normalize_host(r["host_raw"], self.rules).group != r["host_group"]]
        self.assertEqual(wrong, [])

    def test_metadata_host_canonical_matches_table(self):
        diffs = undocumented(self.species.values(), DOCUMENTED_DIFFERENCES)
        self.assertEqual(diffs, [], "host_raw/host_canonical pairs the table does not "
                                    "give; regenerate the file or document them")

    def test_every_documented_difference_still_occurs(self):
        # A regenerated file or a changed table leaves stale entries behind.
        occurring = {(raw, stored) for raw, stored, table in self.species.values()
                     if stored != table}
        self.assertEqual(sorted(set(DOCUMENTED_DIFFERENCES) - occurring), [])

    def test_auspice_species_matches_table(self):
        tree = json.loads(AUSPICE.read_text())["tree"]
        triples, missing = [], []
        for tip in tips(tree):
            acc = tip["node_attrs"]["accession"]["value"]
            shown = tip["node_attrs"].get("species", {}).get("value", "")
            if acc not in self.species:
                missing.append(acc)
                continue
            raw, _, table = self.species[acc]
            triples.append((raw, shown, table))
        self.assertEqual(missing, [], "Auspice tips with no metadata_clean.tsv row")
        self.assertEqual(undocumented(triples, DOCUMENTED_DIFFERENCES), [])


class Undocumented(unittest.TestCase):
    def test_documented_pair_is_not_reported(self):
        documented = {("Neovison vison", "Neovison vison"): "reason"}
        triples = [("Neovison vison", "Neovison vison", "Neogale vison")]
        self.assertEqual(undocumented(triples, documented), [])

    def test_undocumented_difference_is_reported_and_matches_are_not(self):
        triples = [("Lynx lynx", "Lynx sp.", "Lynx lynx"),
                   ("Procyon lotor", "Procyon lotor", "Procyon lotor")]
        self.assertEqual(undocumented(triples, {}), [("Lynx lynx", "Lynx sp.", "Lynx lynx")])


if __name__ == "__main__":
    unittest.main()
