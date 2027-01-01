"""The lineage reference check reads the table and judges each row against its GenBank record."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_lineage_references as chk  # noqa: E402

REPO = Path(__file__).resolve().parents[1]


def genbank_xml(definition, organism="Canine distemper virus", quals=(),
                title="A study", journal="J Gen Virol 99 (2020)", cds_quals=()):
    def qual_block(pairs):
        return "".join(
            f"<GBQualifier><GBQualifier_name>{name}</GBQualifier_name>"
            f"<GBQualifier_value>{value}</GBQualifier_value></GBQualifier>"
            for name, value in pairs)

    features = (
        "<GBFeature><GBFeature_key>source</GBFeature_key>"
        f"<GBFeature_quals>{qual_block(quals)}</GBFeature_quals></GBFeature>")
    if cds_quals:
        features += (
            "<GBFeature><GBFeature_key>CDS</GBFeature_key>"
            f"<GBFeature_quals>{qual_block(cds_quals)}</GBFeature_quals></GBFeature>")
    return (
        "<GBSet><GBSeq>"
        f"<GBSeq_definition>{definition}</GBSeq_definition>"
        f"<GBSeq_organism>{organism}</GBSeq_organism>"
        "<GBSeq_references><GBReference>"
        f"<GBReference_title>{title}</GBReference_title>"
        f"<GBReference_journal>{journal}</GBReference_journal>"
        "</GBReference></GBSeq_references>"
        f"<GBSeq_feature-table>{features}</GBSeq_feature-table>"
        "</GBSeq></GBSet>")


KNOWN = ["America-1", "America-2", "Arctic-like", "Europe", "Europe-Wildlife"]


class ReadTable(unittest.TestCase):
    def test_skips_comments_and_blank_lines(self):
        rows = chk.read_table(REPO / "config" / "lineage_references.tsv")
        self.assertTrue(rows)
        self.assertTrue(all(row.accession and not row.accession.startswith("#")
                            for row in rows))
        self.assertTrue(all(row.type in ("nuc", "prot") for row in rows))
        first = rows[0]
        self.assertEqual(
            (first.accession, first.lineage, first.strain, first.type),
            ("AF164967", "America-2", "A75/17", "nuc"))


class Verdicts(unittest.TestCase):
    def check_one(self, row, xml):
        fetched = {}

        def fake_fetch(accession, db):
            fetched[accession] = db
            return xml

        results = chk.check_table([row], fake_fetch, KNOWN)
        self.assertEqual(len(results), 1)
        return results[0], fetched

    def test_matching_organism_strain_and_lineage_agrees(self):
        row = chk.Row("AF164967", "America-2", "A75/17", "nuc", "src")
        xml = genbank_xml(
            "Canine distemper virus strain A75/17 lineage America-2 H gene, complete cds",
            quals=[("strain", "A75/17")])
        result, fetched = self.check_one(row, xml)
        self.assertEqual(result["verdict"], "agrees")
        self.assertEqual(result["organism"], "Canine distemper virus")
        self.assertEqual(result["record_strain"], "A75/17")
        self.assertEqual(result["record_lineages"], "America-2")
        self.assertEqual(fetched, {"AF164967": "nuccore"})

    def test_strain_agreement_is_by_whole_token_not_substring(self):
        self.assertFalse(chk._strain_agrees("1", "A75/17"))
        self.assertTrue(chk._strain_agrees("A75/17", "A75/17"))
        self.assertTrue(chk._strain_agrees("1493/Han89", "1493"))
        self.assertTrue(chk._strain_agrees("Black panther A-92", "Black panther A92"))
        self.assertTrue(chk._strain_agrees("2", "Snyder Hill 2"))
        self.assertFalse(chk._strain_agrees("5", "Onderstepoort"))
        self.assertIsNone(chk._strain_agrees("", "A75/17"))

    def test_mismatching_strain_disagrees(self):
        row = chk.Row("AF164967", "America-2", "A75/17", "nuc", "src")
        xml = genbank_xml(
            "Canine distemper virus strain Onderstepoort lineage America-2 H gene",
            quals=[("strain", "Onderstepoort")])
        result, _ = self.check_one(row, xml)
        self.assertEqual(result["verdict"], "disagrees")
        self.assertIn("strain", result["notes"])

    def test_mismatching_lineage_disagrees(self):
        row = chk.Row("AF164967", "America-2", "A75/17", "nuc", "src")
        xml = genbank_xml(
            "Canine distemper virus strain A75/17 Arctic-like lineage H gene",
            quals=[("strain", "A75/17")])
        result, _ = self.check_one(row, xml)
        self.assertEqual(result["verdict"], "disagrees")
        self.assertIn("lineage", result["notes"])

    def test_record_naming_no_lineage_is_unresolved(self):
        row = chk.Row("AF112189", "America-2", "(reference)", "nuc", "src")
        xml = genbank_xml("Canine distemper virus hemagglutinin gene, partial cds")
        result, _ = self.check_one(row, xml)
        self.assertEqual(result["verdict"], "unresolved")
        self.assertEqual(result["record_lineages"], "")
        self.assertIn("names no lineage", result["notes"])

    def test_placeholder_strain_is_not_compared(self):
        row = chk.Row("AF112189", "America-2", "(reference)", "nuc", "src")
        xml = genbank_xml("Canine distemper virus strain 5804 America-2 lineage H gene",
                          quals=[("strain", "5804")])
        result, _ = self.check_one(row, xml)
        self.assertEqual(result["verdict"], "agrees")
        self.assertIn("no strain", result["notes"])

    def test_protein_row_reports_the_coding_nucleotide_record(self):
        row = chk.Row("ACD92997", "America-2", "16407", "prot", "src")
        xml = genbank_xml("hemagglutinin [Canine distemper virus]",
                          quals=[("strain", "16407")],
                          cds_quals=[("coded_by", "EU behaviour")])
        xml = xml.replace("EU behaviour", "EU716337.1:&lt;1..1824")
        result, fetched = self.check_one(row, xml)
        self.assertEqual(fetched, {"ACD92997": "protein"})
        self.assertEqual(result["nucleotide_record"], "EU716337.1")

    def test_missing_accession_is_reported_and_the_run_goes_on(self):
        rows = [chk.Row("NOSUCH1", "America-2", "A75/17", "nuc", "src"),
                chk.Row("AF164967", "America-2", "A75/17", "nuc", "src")]
        good = genbank_xml(
            "Canine distemper virus strain A75/17 America-2 lineage H gene",
            quals=[("strain", "A75/17")])

        def fake_fetch(accession, db):
            return None if accession == "NOSUCH1" else good

        results = chk.check_table(rows, fake_fetch, KNOWN)
        self.assertEqual([r["verdict"] for r in results], ["unresolved", "agrees"])
        self.assertEqual(results[0]["record_exists"], "no")
        self.assertIn("no record", results[0]["notes"])
        self.assertEqual(results[1]["record_exists"], "yes")

    def test_a_fetch_error_does_not_stop_the_run(self):
        rows = [chk.Row("AF112189", "America-2", "(reference)", "nuc", "src"),
                chk.Row("AF164967", "America-2", "A75/17", "nuc", "src")]
        good = genbank_xml(
            "Canine distemper virus strain A75/17 America-2 lineage H gene",
            quals=[("strain", "A75/17")])

        def fake_fetch(accession, db):
            if accession == "AF112189":
                raise OSError("network down")
            return good

        results = chk.check_table(rows, fake_fetch, KNOWN)
        self.assertEqual([r["verdict"] for r in results], ["unresolved", "agrees"])
        self.assertIn("network down", results[0]["notes"])

    def test_an_unknown_type_is_unresolved_and_fetches_nothing(self):
        row = chk.Row("AF164967", "America-2", "A75/17", "", "src")

        def fake_fetch(accession, db):
            raise AssertionError("must not fetch a row whose type is unreadable")

        results = chk.check_table([row], fake_fetch, KNOWN)
        self.assertEqual(results[0]["verdict"], "unresolved")
        self.assertIn("type column", results[0]["notes"])

    def test_title_and_publication_are_carried_through(self):
        row = chk.Row("AF164967", "America-2", "A75/17", "nuc", "src")
        xml = genbank_xml("Canine distemper virus strain A75/17 H gene",
                          quals=[("strain", "A75/17")],
                          title="Phylogeny of CDV", journal="Virology 1 (1999)")
        result, _ = self.check_one(row, xml)
        self.assertEqual(result["title"], "Phylogeny of CDV")
        self.assertEqual(result["publication"], "Virology 1 (1999)")

    def test_a_record_of_another_organism_disagrees(self):
        row = chk.Row("AAQ49703", "Europe", "5804", "prot", "src")
        xml = genbank_xml("Sequence 2858 from patent US 6588746", organism="Unknown.",
                          title="Device for generating an offset")
        result, _ = self.check_one(row, xml)
        self.assertEqual(result["verdict"], "disagrees")
        self.assertIn("organism is Unknown.", result["notes"])
        self.assertEqual(result["definition"], "Sequence 2858 from patent US 6588746")

    def test_a_genus_level_organism_is_a_note_not_a_disagreement(self):
        row = chk.Row("CAA59358", "Europe-Wildlife", "1493/Han89", "prot", "src")
        xml = genbank_xml("hemagglutinin Europe-Wildlife lineage",
                          organism="Morbillivirus", quals=[("strain", "1493/Han89")])
        result, _ = self.check_one(row, xml)
        self.assertEqual(result["verdict"], "agrees")
        self.assertIn("genus level", result["notes"])

    def test_longest_lineage_name_wins(self):
        row = chk.Row("ABK35780", "Europe-Wildlife", "H06Ny11", "prot", "src")
        xml = genbank_xml("Canine distemper virus Europe-Wildlife lineage hemagglutinin",
                          quals=[("strain", "H06Ny11")])
        result, _ = self.check_one(row, xml)
        self.assertEqual(result["record_lineages"], "Europe-Wildlife")
        self.assertEqual(result["verdict"], "agrees")


class ExpectedLineages(unittest.TestCase):
    def test_lists_names_in_the_config_and_in_the_table_that_the_other_lacks(self):
        rows = [chk.Row("A1", "America-2", "s", "nuc", "src"),
                chk.Row("A2", "Rockborn-like", "s", "nuc", "src")]
        only_config, only_table = chk.lineage_crosscheck(
            rows, ["America-2", "Asia-1", "Europe"])
        self.assertEqual(only_config, ["Asia-1", "Europe"])
        self.assertEqual(only_table, ["Rockborn-like"])

    def test_the_comparison_is_exact_so_a_case_difference_shows_up(self):
        rows = [chk.Row("A1", "Europe-wildlife", "s", "nuc", "src")]
        only_config, only_table = chk.lineage_crosscheck(rows, ["Europe-Wildlife"])
        self.assertEqual(only_config, ["Europe-Wildlife"])
        self.assertEqual(only_table, ["Europe-wildlife"])

    def test_report_prints_both_lists_and_the_counts(self):
        results = [{"accession": "A1", "verdict": "agrees"},
                   {"accession": "A2", "verdict": "disagrees"},
                   {"accession": "A3", "verdict": "unresolved"}]
        text = chk.format_report(results, ["Asia-1"], ["Rockborn-like"])
        self.assertIn("agrees: 1", text)
        self.assertIn("disagrees: 1", text)
        self.assertIn("unresolved: 1", text)
        self.assertIn("rows checked: 3", text)
        self.assertIn("Asia-1", text)
        self.assertIn("Rockborn-like", text)


class CommittedTable(unittest.TestCase):
    def test_has_one_row_per_row_of_the_reference_table(self):
        checked = REPO / "docs" / "lineage-reference-check.tsv"
        self.assertTrue(checked.exists(), f"{checked} has not been generated")
        rows = chk.read_table(REPO / "config" / "lineage_references.tsv")
        body = [line for line in checked.read_text().splitlines()
                if line and not line.startswith("#")]
        self.assertEqual(len(body) - 1, len(rows))  # minus the column header
        self.assertEqual([line.split("\t")[0] for line in body[1:]],
                         [row.accession for row in rows])


if __name__ == "__main__":
    unittest.main()
