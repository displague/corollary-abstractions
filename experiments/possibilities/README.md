# Independent labels for two views

The [first freeze](../../docs/adr/0092-two-views.md) at `6c3df43`
committed [sources](sources.json) and the protocol before labelling.
A separate agent received only the manifest, source digest and record
schema as study material. It reasoned through each sentence by hand.
There was no model under test, label generator or live human panel.

[Labels](labels.json) have SHA-256
`54bf0c9aaca809c652c794d6c1e3af12c32e2555a7c71bd8db11269b30040ca4`.
Both files use UTF-8 and canonical LF including the final newline.
Keep this key separate from evaluator inputs. The ten signed proposition
masks precede the 32 rows. Each row contains the case, view, accepted
IDs, deferred ID and reason pairs, compatibility mask, red result and
blue result. A result consists of status, answer and ordered witnesses.
Take source IDs and verbatim spans directly from the frozen roster.
Every view keeps its own result even where the answers coincide.

These labels express what follows under supplied readings. A shared
misreading by two authors could pass. No interpretation of free text
is scored by this comparison.

## Before building the evaluator

An independent review compared the sentences, masks and all 64 answers
with their witnesses. Run `python -m experiments.possibilities.controls`
for the complete list of missed keys and both input digests.

| Construction controls | Endorsed /32 | Assumed /32 | Both /64 |
|---|---:|---:|---:|
| Always open | 18 | 11 | 29 |
| Last mention | 17 | 22 | 39 |
| Treat Jo as the user | 23 | 32 | 55 |

The last control is **perfect in the assumed view**. A score on that
view alone tells us nothing about source handling. In the endorsed
view, accepting the report too soon changes nine answers. Both views
are required. Endorsed has nine forced positives, three negatives,
18 open and two inconsistent. Assumed has 14 positives, three
negatives, 11 open and four inconsistent. The same-word contrast,
single-source change and removal predictions in ADR 0092 held.
Construction permits the independent comparison. No reasoning or
language score follows from these checks.
