"""Check every row of config/lineage_references.tsv against its GenBank record.

The reference table was compiled from published literature and patent filings, some
of it read from secondary sources rather than the primary record. This script fetches
each accession from NCBI and writes one row per reference to docs/lineage-reference-check.tsv
saying whether the record agrees with the table.

What "names a lineage" means here: the lineage name appears in the record's own
DEFINITION line or in a qualifier of its source or CDS features (strain, isolate,
note, genotype, serotype). The titles of the papers a record cites are reported in
their own column but are not searched, because a paper that names a lineage in its
title has not thereby assigned that lineage to this record. Most records therefore
come out `unresolved`: that is the point. The output is the worklist for reading the
depositing publications, which is Batya's call and not this script's.

The script changes no config. A disagreement is reported; whether to edit
config/lineage_references.tsv is Batya's.

Usage:
    python3 scripts/check_lineage_references.py                  # fetch and write
    python3 scripts/check_lineage_references.py --dry-run        # read the table only
"""
import argparse
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

REPO = Path(__file__).resolve().parents[1]
TABLE = REPO / "config" / "lineage_references.tsv"
CONFIG = REPO / "config" / "cdv.yaml"
OUT = REPO / "docs" / "lineage-reference-check.tsv"

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
# NCBI asks automated clients to identify the tool. No contact address is sent;
# set NCBI_EMAIL in the environment if you want one included.
TOOL = "cdv-phylodynamics-lineage-reference-check"
DB = {"nuc": "nuccore", "prot": "protein"}
ORGANISM_CONTAINS = "distemper"
# Older records annotate the organism at genus level ("Morbillivirus"). That is a
# note, not a disagreement: it leaves the record consistent with CDV.
GENUS_CONTAINS = "morbillivirus"
PLACEHOLDER_STRAINS = {"", "-", "n/a", "na", "unknown", "(reference)"}
LINEAGE_QUALIFIERS = ("strain", "isolate", "note", "genotype", "serotype", "clone")

COLUMNS = ["accession", "type", "table_lineage", "table_strain", "verdict",
           "record_exists", "organism", "definition", "record_strain",
           "record_lineages", "nucleotide_record", "title", "publication", "notes"]


@dataclass
class Row:
    accession: str
    lineage: str
    strain: str
    type: str
    source: str


def read_table(path):
    """The data rows of the reference table, comments and blank lines dropped."""
    rows = []
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        fields = [field.strip() for field in line.split("\t")]
        while len(fields) < 5:
            fields.append("")
        rows.append(Row(*fields[:5]))
    return rows


def read_expected_lineages(path=CONFIG):
    """references.expected_lineages of the pathogen config, in file order.

    Read with a small parser rather than PyYAML so the check runs in a bare
    interpreter; the block is a flat list of scalars.
    """
    names, in_references, in_list = [], False, False
    for raw in Path(path).read_text().splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line:
            continue
        if not line.startswith((" ", "\t")):
            in_references = line.strip() == "references:"
            in_list = False
            continue
        if not in_references:
            continue
        stripped = line.strip()
        if stripped.startswith("- "):
            if in_list:
                names.append(stripped[2:].strip().strip("'\""))
            continue
        in_list = stripped == "expected_lineages:"
    return names


def known_lineage_names(rows, expected):
    """Every lineage name worth looking for in a record, longest first."""
    names = set(expected)
    for row in rows:
        for alias in row.lineage.split("/"):
            if alias.strip():
                names.add(alias.strip())
    return sorted(names, key=lambda name: (-len(name), name))


def fetch(accession, db):
    """The GenBank XML of one accession, or None when NCBI has no such record."""
    params = {"db": db, "id": accession, "rettype": "gb", "retmode": "xml",
              "tool": TOOL}
    email = os.environ.get("NCBI_EMAIL")
    if email:
        params["email"] = email
    url = f"{EUTILS}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(url, headers={"User-Agent": TOOL})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        if error.code in (400, 404):
            return None
        raise
    if "<GBSeq" not in body:
        return None
    return body


def _qualifiers(seq):
    pairs = []
    for feature in seq.iter("GBFeature"):
        key = (feature.findtext("GBFeature_key") or "").strip()
        for qual in feature.iter("GBQualifier"):
            name = (qual.findtext("GBQualifier_name") or "").strip()
            value = (qual.findtext("GBQualifier_value") or "").strip()
            pairs.append((key, name, value))
    return pairs


def parse_record(xml_text):
    """organism, strain, title, publication and coded_by of a GenBank XML record."""
    root = ElementTree.fromstring(xml_text)
    seq = root.find(".//GBSeq")
    if seq is None:
        return None
    quals = _qualifiers(seq)
    strain = ""
    for wanted in ("strain", "isolate"):
        for key, name, value in quals:
            if key == "source" and name == wanted and not strain:
                strain = value
    reference = seq.find(".//GBReference")
    coded_by = next((value for key, name, value in quals
                     if key == "CDS" and name == "coded_by"), "")
    searchable = [seq.findtext("GBSeq_definition") or ""]
    searchable += [value for _key, name, value in quals
                   if name in LINEAGE_QUALIFIERS]
    return {
        "definition": (seq.findtext("GBSeq_definition") or "").strip(),
        "organism": (seq.findtext("GBSeq_organism") or "").strip(),
        "strain": strain,
        "title": (reference.findtext("GBReference_title") or "").strip()
        if reference is not None else "",
        "publication": (reference.findtext("GBReference_journal") or "").strip()
        if reference is not None else "",
        "coded_by": coded_by,
        "searchable": " | ".join(part for part in searchable if part),
    }


def coding_nucleotide(coded_by):
    """The nucleotide accession a protein's CDS is coded by, without its span."""
    if not coded_by:
        return ""
    first = coded_by.replace("join(", "").replace("complement(", "").split(",")[0]
    return first.split(":")[0].strip()


def _normalise(text):
    return re.sub(r"[^a-z0-9]", "", text.lower())


def lineages_named(text, known):
    """The known lineage names the record's own text carries, longest match first."""
    found, consumed = [], []
    for name in known:
        pattern = re.escape(name).replace(r"\ ", r"[\s\-_]")
        if re.search(rf"(?<![A-Za-z0-9]){pattern}(?![A-Za-z0-9\-])", text, re.IGNORECASE):
            if any(_normalise(name) in _normalise(seen) for seen in consumed):
                continue
            consumed.append(name)
            found.append(name)
    return found


def _strain_tokens(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def _strain_agrees(table_strain, record_strain):
    left, right = _normalise(table_strain), _normalise(record_strain)
    if not left or not right:
        return None
    if left == right:
        return True
    # Otherwise one strain must sit inside the other on whole-token boundaries,
    # so a table strain "1" does not agree with "A75/17" (normalised "a7517").
    a, b = _strain_tokens(table_strain), _strain_tokens(record_strain)
    return f" {a} " in f" {b} " or f" {b} " in f" {a} "


def check_row(row, record, known, error=""):
    """One output row: the verdict on this reference and why."""
    result = dict.fromkeys(COLUMNS, "")
    result.update(accession=row.accession, type=row.type,
                  table_lineage=row.lineage, table_strain=row.strain,
                  record_exists="no")
    notes = []
    if error:
        result["verdict"] = "unresolved"
        result["notes"] = f"fetch failed: {error}"
        return result
    if record is None:
        result["verdict"] = "unresolved"
        result["notes"] = "no record for this accession in NCBI"
        return result

    found = lineages_named(record["searchable"], known)
    result.update(record_exists="yes", organism=record["organism"],
                  definition=record["definition"], record_strain=record["strain"],
                  record_lineages=";".join(found),
                  nucleotide_record=coding_nucleotide(record["coded_by"]),
                  title=record["title"], publication=record["publication"])

    problems = []
    organism = record["organism"].lower()
    if ORGANISM_CONTAINS not in organism:
        if GENUS_CONTAINS in organism:
            notes.append(f"organism is annotated at genus level: {record['organism']}")
        else:
            problems.append(f"organism is {record['organism'] or 'absent'}")

    if row.strain.strip().lower() in PLACEHOLDER_STRAINS:
        notes.append("the table names no strain for this row")
    else:
        agrees = _strain_agrees(row.strain, record["strain"])
        if agrees is None:
            notes.append("the record names no strain or isolate")
        elif not agrees:
            problems.append(
                f"record strain {record['strain']} is not the table's {row.strain}")

    aliases = [_normalise(alias) for alias in row.lineage.split("/") if alias.strip()]
    if found and not any(_normalise(name) in aliases for name in found):
        problems.append(
            f"the record names lineage {';'.join(found)}, the table says {row.lineage}")
    if not found:
        notes.append("the record names no lineage")

    if row.type == "prot" and not result["nucleotide_record"]:
        notes.append("no coded_by qualifier, so the nucleotide record is unresolved")

    if problems:
        result["verdict"] = "disagrees"
        notes = problems + notes
    elif not found:
        result["verdict"] = "unresolved"
    else:
        result["verdict"] = "agrees"
    result["notes"] = "; ".join(notes)
    return result


def check_table(rows, fetcher, known, pause=0.0):
    """Check every row. A missing record or a failed fetch does not stop the run."""
    results = []
    for row in rows:
        error, record = "", None
        if row.type not in DB:
            results.append(check_row(
                row, None, known,
                error=f"the table's type column says {row.type or 'nothing'}, "
                      f"not one of {'/'.join(DB)}"))
            continue
        try:
            xml_text = fetcher(row.accession, DB[row.type])
            record = parse_record(xml_text) if xml_text else None
        except Exception as problem:  # noqa: BLE001  - one bad record must not lose the rest
            error = f"{type(problem).__name__}: {problem}"
        results.append(check_row(row, record, known, error))
        if pause:
            time.sleep(pause)
    return results


def lineage_crosscheck(rows, expected):
    """(names only in expected_lineages, names only in the table), compared exactly."""
    in_table = {row.lineage for row in rows}
    in_table |= {alias.strip() for row in rows for alias in row.lineage.split("/")
                 if alias.strip()}
    only_config = [name for name in expected if name not in in_table]
    only_table = sorted({row.lineage for row in rows} - set(expected))
    return only_config, only_table


def format_table(results):
    lines = ["# Generated by scripts/check_lineage_references.py. Do not edit by hand.",
             "# verdict: agrees / disagrees / unresolved, against the lineage and strain",
             "# columns of config/lineage_references.tsv. A record that names no lineage",
             "# is unresolved, never agrees. No config change is made here.",
             "\t".join(COLUMNS)]
    for result in results:
        lines.append("\t".join(str(result.get(column, "")).replace("\t", " ")
                               for column in COLUMNS))
    return "\n".join(lines) + "\n"


def format_report(results, only_config, only_table):
    counts = {verdict: sum(1 for r in results if r["verdict"] == verdict)
              for verdict in ("agrees", "disagrees", "unresolved")}
    lines = [f"rows checked: {len(results)}"]
    lines += [f"  {verdict}: {count}" for verdict, count in counts.items()]
    disagreeing = [r["accession"] for r in results if r["verdict"] == "disagrees"]
    if disagreeing:
        lines.append("disagrees: " + ", ".join(disagreeing))
    lines.append("")
    lines.append("expected_lineages with no row in the table: "
                 + (", ".join(only_config) or "none"))
    lines.append("table lineages not in expected_lineages: "
                 + (", ".join(only_table) or "none"))
    lines.append("(the two lists are compared exactly: case and punctuation count)")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table", type=Path, default=TABLE)
    parser.add_argument("--config", type=Path, default=CONFIG)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--pause", type=float, default=0.4,
                        help="seconds between NCBI requests (3/s without an API key)")
    parser.add_argument("--dry-run", action="store_true",
                        help="read the table and the config, fetch nothing")
    args = parser.parse_args(argv)

    rows = read_table(args.table)
    expected = read_expected_lineages(args.config)
    only_config, only_table = lineage_crosscheck(rows, expected)
    if args.dry_run:
        print(f"rows in the table: {len(rows)}")
        print(format_report([], only_config, only_table))
        return 0

    results = check_table(rows, fetch, known_lineage_names(rows, expected),
                          pause=args.pause)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(format_table(results))
    print(format_report(results, only_config, only_table))
    print(f"\nwritten to {args.out.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
