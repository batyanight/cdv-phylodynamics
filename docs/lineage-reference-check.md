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

## Depositing papers read for the 11 rows that cite one

batyanight/home#602. Read 2027-01-01, 3:18 PM EST (from `date`; full text from PubMed Central, fetched by
`curl`; text quoted word for word, figure call-outs written without the extra space).
No assignment in `config/lineage_references.tsv` is changed. Verdicts: `agrees` or
`disagrees` with the table's lineage, or `no lineage named`. Seven rows have a readable
paper and all seven are `no lineage named`: none of the five papers uses the table's
lineage label, so none agrees or disagrees in those words. Four rows are not read.

| Accession | Table lineage | Paper (PMID, DOI) | Verdict | Sentence quoted from the paper |
|---|---|---|---|---|
| AF112189 | America-2 | Sequence analysis and expression of the attachment and fusion proteins of canine distemper virus wild-type strain A75/17 (PMID 9971809, 10.1128/jvi.73.3.2263-2269.1999) | no lineage named | "To avoid introducing mutations by cell culture adaptation of the virus, the protein-coding sequences of the two envelope glycoproteins of CDV strain A75/17 were isolated directly from infected dog lymphoid tissue and sequenced." |
| AF378705 | America-1/vaccine | The hemagglutinin of canine distemper virus determines tropism and cytopathogenicity (PMID 11413309, 10.1128/JVI.75.14.6418-6427.2001) | no lineage named | "The vaccine strain CDV OS was the third passage of an Onderstepoort vaccine obtained by B. Liess in 1965." |
| JN896987 | America-1/vaccine | Recombinant canine distemper virus strain Snyder Hill expressing green or red fluorescent proteins causes meningoencephalitis in the ferret (PMID 22553334, 10.1128/JVI.06725-11) | no lineage named | "Infection of dogs with wild-type strains such as Ohio R252 (CDV R252) and A75/17 results in a long-term progressive and focal demyelinating encephalitis, while the neuroadapted Snyder Hill (SH) strain (CDV SH) produces a rapid, acute, and fatal encephalitis." |
| AY964112 | Arctic-like | Phylogenetic characterization of canine distemper viruses detected in naturally infected dogs in North America (PMID 16207955, 10.1128/JCM.43.10.5009-5017.2005) | no lineage named | "Phylogenetic analysis of the H gene nucleotide sequences plus others from the databases using distance matrix methods (Fig. 2) demonstrated that cases 18133 and 21261 were placed into a distinct clade with phocine distemper virus 2 (PDV-2) and CDVs detected in dogs from China and Greenland." (AY964112 is case 21261.) |
| AY964108 | Arctic-like | same paper as AY964112 | no lineage named | same sentence (AY964108 is case 18133; the paper says cases 18133 and 21261 have identical H gene nucleotide sequences). |
| ABK35780 | Europe-wildlife | Genetic diversity of Hungarian canine distemper virus strains (PMID 17350769, 10.1016/j.vetmic.2007.02.001) | no lineage named | "Three viruses (Group III) from samples collected in Eastern Hungary (H06Ny11, H06Ny12 and H06Ny13) seem to join a different cluster which presently includes only three other strains isolated from a Danish mink (96.82-96.92%), from a ferret in Germany (96.27-96.38%) and from a dog in North America (94.62-94.73%)." |
| ABK35782 | Europe-wildlife | same paper as ABK35780 | no lineage named | same sentence (H06Ny13). |
| Z47762 | America-2 | Genetic diversity of the attachment (H) protein gene of current field isolates of canine distemper virus (PMID 9018059, 10.1099/0022-1317-78-2-367) | not read | Paper could not be read: no full text in PubMed Central or Europe PMC, and Unpaywall lists no open copy. Keeps `unresolved`. |
| CAA87688 | Europe-wildlife | same paper as Z47762 | not read | Same reason. Keeps `unresolved`. |
| AAQ05829 | Europe | Changes in the receptor-binding haemagglutinin protein of wild-type morbilliviruses are not required for adaptation to Vero cells (PMID 14501193, 10.1023/a:1025724526378) | not read | Paper could not be read: Virus Genes, no full text in PubMed Central or Europe PMC, no open copy in Unpaywall. Keeps `unresolved`. |
| ADN96002 | Rockborn-like | Lights and shades on an historical vaccine canine distemper virus, the Rockborn strain (PMID 21167117, 10.1016/j.vaccine.2010.12.001) | not read | Paper could not be read: Vaccine, no full text in PubMed Central or Europe PMC, no open copy in Unpaywall. Keeps `unresolved`. |

What the readable papers say that bears on the table, for Batya (no row is changed):

- The Hungarian paper puts H06Ny11, H06Ny12 and H06Ny13 in its own "Group III", not in the
  Arctic group, and names the Danish mink strain (the table's CAA87688) and a German ferret
  (the table's CAA59358, one of the four disagreements) as its only close relatives. The
  paper gives no lineage name for that group, so it neither supports nor contradicts the
  table's `Europe-wildlife` label for these rows.
- The same paper places other Hungarian strains in "the so-called Arctic group", citing
  Martella et al., 2006. The North American 2005 paper places cases 18133 and 21261 in a
  clade with PDV-2 and dogs from China and Greenland but does not use the word Arctic.
  Whether that clade is the table's `Arctic-like` is a reading of the tree, not a sentence
  in either paper.
- The Onderstepoort paper (AF378705) uses a wild-type isolate, 5804Han89, as its comparator.
  The table has AAQ49703 ("5804", Europe), which is a patent sequence and one of the four disagreements. The
  paper is a lead for the intended accession for strain 5804; it is not searched further here.

Not read, as the ticket names them: the 8 accessions whose submission says "Unpublished" have
no paper: AF164967, ACD92997, AHM26181, AAT94553, CAB01252, AHN52227, AHN52229 and AHN52230.
7 rows with a verdict + 4 rows not read + 8 unpublished = 19.

Copies in Zotero: none saved from this session. PubMed Central's PDF and Europe PMC's PDF
render both refuse non-browser requests (a proof-of-work page and a 403), so the five
readable papers are read from their PMC full text and their PDFs still need saving by hand.
