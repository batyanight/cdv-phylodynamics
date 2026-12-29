# Lineage reference accessions checked against GenBank

batyanight/home#402. Run 2026-12-28, 7:54 PM EST (from `date`), by
`scripts/check_lineage_references.py`. The per-row table is
[lineage-reference-check.tsv](lineage-reference-check.tsv). No assignment in
`config/lineage_references.tsv` was changed.

## Query

One E-utilities request per row, 0.4 s apart (under NCBI's 3 per second without a key):

    https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=<nuccore|protein>&id=<accession>&rettype=gb&retmode=xml&tool=cdv-phylodynamics-lineage-reference-check

`db` is `nuccore` for `nuc` rows and `protein` for `prot` rows. No email or API key
was sent. A second run gave a byte-identical table.

## What a verdict means

- `agrees`: the record's own text (definition line, strain, isolate, note, genotype,
  serotype qualifiers) names the table's lineage, and organism and strain fit.
- `disagrees`: the record exists but organism, strain or a named lineage conflicts with
  the table.
- `unresolved`: nothing conflicts, but the record names no lineage. GenBank does not
  state lineages for these entries, so it cannot confirm one. The titles of cited
  papers are reported but not searched: a paper that names a lineage in its title has
  not thereby assigned it to this record.

## Result

23 rows (AF259552 is excluded in the table and not checked). All 23 records exist.
0 agree, 4 disagree, 19 are unresolved. Identity is confirmed for the 19 unresolved
rows only in the sense that the record is CDV and, where the table gives a strain, the
record's strain matches it. That the lineage is right needs the depositing papers, which
is the second half of the README item and is yours to read.

## The four disagreements, for Batya

| Accession | Table says | Record says | Reading |
|---|---|---|---|
| AAQ49703 | Europe, strain 5804 ("Bui et al. 2017 reference panel") | Organism "Unknown.", definition "Sequence 2858 from patent US 6588746", title "Device for generating an offset of transported flexible sheet material" (NexPress Solutions) | Not a CDV sequence. The accession is wrong. Do not use as a Europe anchor. Finding the intended accession for strain 5804 needs the Bui et al. 2017 supplement. |
| CAA59358 | Europe-wildlife, "German ferret" | Organism "Morbillivirus", strain 1493/Han89, from the paper on morbilliviruses of Lake Baikal seals (Vet. Microbiol. 1995); CDS of X84999.1 | The strain label does not match the table's text, and the cited paper is a seal paper. The record may still be the German ferret isolate; confirm from the paper. |
| CAA90879 | America-2, "Black panther A-92" | Strain A92-6, title "Canine distemper virus from diseased large felids" (J. Gen. Virol. 1996); CDS of Z54166.1 | Probably the same isolate under a different label (the paper is about large felids). A naming difference, not a lineage conflict. |
| CAA87691 | America-2, "America dog" | Strain "American dog"; CDS of Z47762.1 | A typo in the table's strain text. The protein is coded by Z47762.1, which is also a row of the table. |

Duplicates among the anchors: CAA87691 is the protein of Z47762, so the table lists that
gene twice. AF112189 (H gene) and AF164967 (complete genome) are both strain A75/17.

## Other things the check shows

- `expected_lineages` in `config/cdv.yaml` with no row in the table: Asia-1, Asia-2,
  Asia-3, Europe-Wildlife, Africa-1, South-America-1. `Europe-Wildlife` (config) and
  `Europe-wildlife` (table) differ only in case, so the match is exact-string and
  fails; the others have no reference at all.
- Table lineages not in `expected_lineages`: America-1/vaccine, Europe-wildlife,
  Rockborn-like. The first is covered by `America-1`; the other two are not.
- 8 of the 19 unresolved rows cite a submission whose journal field is "Unpublished",
  so there is no depositing paper to read for them: AF164967, ACD92997, AHM26181,
  AAT94553, CAB01252, AHN52227, AHN52229 and AHN52230. The paper-reading half of the
  README item cannot be completed for these from GenBank alone.
