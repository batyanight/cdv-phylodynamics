#!/usr/bin/env python3
"""Replay config/host_groups.tsv over data/processed/metadata_clean.tsv.

batyanight/home#403. The tracked metadata file is the record of host
assignments as used (README, "Data"). When the host table is corrected, the
three columns the table fills (host_canonical, host_group, host_ambiguous) are
recomputed from host_raw with wildphylo's own matcher, the one `wildphylo
curate metadata` uses. Every other column is left as it is; GenBank is not
queried, so the file stays the record of what the raw records said.

    python scripts/replay_host_table.py            # rewrite the file
    python scripts/replay_host_table.py --check    # exit 1 if it would change
"""
import argparse
import csv
import sys
from pathlib import Path

from wildphylo.hosts import load_host_table, normalize_host

REPO = Path(__file__).resolve().parents[1]
TABLE = REPO / "config" / "host_groups.tsv"
METADATA = REPO / "data" / "processed" / "metadata_clean.tsv"

HOST_COLUMNS = ("host_canonical", "host_group", "host_ambiguous")


def replay_row(row, rules):
    """A copy of one metadata row with the host columns the table gives."""
    match = normalize_host(row["host_raw"], rules)
    out = dict(row)
    out["host_canonical"] = match.canonical
    out["host_group"] = match.group
    out["host_ambiguous"] = str(bool(match.ambiguous))
    return out


def replay_file(path, rules):
    """Read `path`; return (fieldnames, replayed rows, [(accession, column, old, new)]). Writes nothing."""
    with path.open(newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        fieldnames = reader.fieldnames
        rows = list(reader)
    changes, new_rows = [], []
    for row in rows:
        new = replay_row(row, rules)
        for col in HOST_COLUMNS:
            if new[col] != row[col]:
                changes.append((row["accession"], col, row[col], new[col]))
        new_rows.append(new)
    return fieldnames, new_rows, changes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true",
                        help="write nothing; exit 1 if the file would change")
    args = parser.parse_args(argv)
    fieldnames, rows, changes = replay_file(METADATA, load_host_table(TABLE))
    rows_changed = len({acc for acc, *_ in changes})
    print(f"{rows_changed} of {len(rows)} rows change ({len(changes)} cells)")
    if args.check:
        return 1 if changes else 0
    if changes:
        with METADATA.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t",
                                    lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    return 0


if __name__ == "__main__":
    sys.exit(main())
