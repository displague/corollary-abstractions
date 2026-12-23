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

## Result with supplied readings

After the [control commit](../../docs/adr/0092-two-views.md)
`85cd384`, a dependency-free [Rust evaluator](../rust_executor/src/bin/possibility.rs)
enumerated all four assignments. It received signed formulas and
who asserted, doubted or reported each. The [checker](checker.py)
intersects independently authored masks. It checks each source
before any combination can conceal a mistake. The [trial](trial.py)
exchanges a line per view with a local executable. No answer key,
source text or chat state goes to that process.

From the repository root, build the trusted checkout before running
the trial. The checker tests need no binary.

```powershell
cargo build --release --locked --offline --manifest-path experiments/rust_executor/Cargo.toml --bin possibility
cargo test --locked --offline --manifest-path experiments/rust_executor/Cargo.toml --bin possibility
python -m unittest tests.test_possibility_checker
python -m experiments.possibilities.trial
```

Both executions matched all 10 masks and 64 complete records. SHA-256
of the key-sorted compact JSON record array without trailing newline
was `35a65e7f4bd6e19eb07527baab6eb815f70921c5a6b83f47d9adf82b1f1b3558`.
All nine corruptions failed at the registered stages. All four absent
readings were refused in each view. The reason tags were withheld.
Serialization of an offline chat containing a running rate stayed
byte-identical across every view. The evaluator has no session access.
Local Windows release binary SHA-256 was
`1f9f721601699a37b1c358ffacaed98ca940553dc00b5af6a1dcda7ca2ec3005`.
Builds can differ. Compare the record digest across machines.
Seven warm calls of `trial()` after one warm-up took a median 39.011 ms
here, including two process launches, state checks, controls and
corruptions, excluding initial imports and compilation.

In `c13` the user says at least one box is full and the red one is
not. The blue one must be full. Also assuming Jo's claim about red
makes the premises inconsistent. No answer can follow in that view
under this policy. The exercise covers **zero inferred readings**.
No new chat behavior, human evaluation, benchmark advantage or
authorization to act follows from this result.
