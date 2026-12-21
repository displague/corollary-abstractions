# Measuring one complete WRITE stage

## Predictions recorded before timing

Use the unmodified
[ordered sixteen-check test](../tests/test_write_stage.py) and a fresh
disposable MiniRepo per execution at 8b65686. Keep both class digests,
all three sandbox digests, scratch regeneration, validator subprocess,
proof and correspondence checks, both matcher reports and atomic
receipt. Time the real method first. Measure each copy, digest, corpus
snapshot, matcher load and report, correspondence, validation and receipt
write. Expect matcher loading plus reporting to exceed copy, snapshot,
digest and write time combined. The slowest individual phase may instead
be subprocess validation. I expect both matcher loads together to take
more than half the time spent measuring the matcher delta.

A shadow implementation may reuse the parsed results of an unchanged
corpus across the two matcher loads in a single delta. Re-read the actual
input and compare the relative path and entire parser input. Keep no
cross-call cache. Run the real report twice. Expect at least a 25% drop
in matcher delta wall time, smaller for the entire test. Require the same
receipt bytes, test outcome and checks. Changed content, a new path,
a deletion and malformed content must still be seen. Compare to the
unmodified matcher on small counterexamples. One timing pair is a probe,
with no release policy change or claim about whole-suite speed.

## Follow-up prediction recorded before the census

Given the observed matcher loads of roughly 90 seconds each, check
how many orderings the current shape matcher enumerates. Expect at least
half of in-budget orderings in the Lean workbook and at least half in
statements requiring 1,024 or more orderings. Count the candidates with
the existing budget guard. Counts alone cannot identify the time spent
rendering them.

## What changed in the disposable fixture

**The real positive test passed twice.** The matcher delta took 50.7%
less wall time with reuse. The full test took 49.5% less in this pair.
All sixteen ordered checks passed. Both runs staged a candidate requiring
review and granted no approval. Their on-disk receipts matched byte for
byte, SHA-256
`2b420ea2901db29c2d13ceb76589573d259ac9899bcb2e51456e94e19570e94a`.
Both measured 12,777 → 12,778 nodes, no new typed partner and zero
change in every other counter. The candidate's typed skeleton was
`?0:P = MEET⟨?0:P, ?1:V⟩`.

| Wall seconds, sums of calls | Ordinary | Shadow |
|---|---:|---:|
| Class digest ×2 | 5.949902 | 0.374354 |
| Fixture tree copy ×4 | 0.151223 | 0.150359 |
| Sandbox digest ×3 | 1.749082 | 1.744752 |
| Theorem ownership | 0.299491 | 0.242254 |
| Scratch tree copy ×4 | 0.177407 | 0.138780 |
| Corpus snapshot ×2 | 0.330237 | 0.661112 |
| Atomic corpus write | 0.002981 | 0.004942 |
| Correspondence | 3.074297 | 2.848537 |
| Validator subprocess | 4.124505 | 3.982623 |
| Matcher delta | 182.094931 | 89.731856 |
| Atomic receipt write and readback | 0.020607 | 0.028219 |
| Other work, cleanup and instrumentation | 0.116711 | 0.104643 |
| **Test including setup and teardown** | **198.091374** | **100.012431** |

The matcher dominated as predicted. Validation took about four seconds.
Within the matcher delta, the two loads accounted for over 99% of its
duration in both runs. The rows below are already in the table above.

| Matcher internals | Ordinary | Shadow |
|---|---:|---:|
| Load before | 91.096002 | 89.453571 |
| Build report before | 0.101249 | 0.102381 |
| Load after | 90.785379 | 0.073779 |
| Build report after | 0.086366 | 0.083575 |

The [standalone driver](../experiments/writer_profile.py) times
`AcceptedCandidateTests.test_every_pipeline_stage_is_recorded_in_order`
with the original setup and teardown, comparing both recorded payloads
after checking the files written by the real receipt writer. The shadow
changes only how the two calls to the matcher load nodes. It parses the
27 original files individually with the original parser. For the second
load it enumerates the actual scratch paths in sorted order and reads
each again. Equal relative path and full UTF-8 text, including the
reader's normal newline translation, allow reuse of parsed nodes and
diagnostics. All 27 qualified. The new file was parsed from the exact
text just read. Both full reports run over their own ordered node lists.

This relies on [load_nodes](../scripts/match_signatures.py) processing
files independently, the parent name supplying the fallback discipline,
unchanged parser rules within a delta, and the report leaving parsed
nodes untouched. The per-delta table stores text and parsed objects
until the second report completes. Its memory cost is unmeasured. There
is no global cache, timestamp shortcut or reuse of validation results.
The independent byte checks over the repository and scratch inputs
remain in place. The standalone timing hooks temporarily replace module
bindings and require an isolated process.

The [small tests](../tests/test_writer_profile.py) compare nodes, parser
problems and full reports after a same-length change, deletion, addition,
unchanged missing template and rename with identical bytes. They require
invalid JSON to raise and a second delta to start cold. A path-only
lookup would miss the edit. Reusing identical text across paths would
give the wrong fallback discipline.

## What still costs time

Both census predictions held. At the current budget of 4,096 orderings,
2,712 of 12,777 original nodes use the existing fallback. Of 4,186,860
enumerated candidates for the rest, 4,186,268 came from the Lean
workbook and 3,271,600 (78.1%) came from 1,288 nodes with 1,024 to 4,096
candidates. These categories overlap. The [shape probe](SHAPE-PROBE.md)
then compared the exact trees, checking slot recurrence, the first
minimum on ties and the fallback above budget.

## Reproduce and interpret

Run in a quiet checkout. Send the JSON output to the terminal or outside
the checkout so the log does not move the recursive digest.

```sh
python -B -X utf8 -m unittest tests.test_writer_profile -v
python -B -X utf8 experiments/writer_profile.py --census
python -B -X utf8 experiments/writer_profile.py
```

Windows, Python 3.13.12, writer, tests and inputs at `8b65686`.
One pair ran in one process, ordinary first. The first class digest alone
took 5.730129 s and the shadow's first took 0.186127 s. File caches,
machine load and measurement overhead were uncontrolled. Seed text
writing and other small tasks are included in the remainder. The result
covers this positive path only. Refusals, application, rollback,
concurrent changes and the rest of the suite still need independent
comparisons. The [full release gate](RELEASE-SHADOW.md) stays in force.

## Combined shadow prediction recorded before timing at 6d1615c

Run the positive WRITE test once with per-delta parser reuse and the
[single-pass shape search](SHAPE-PROBE.md) in the same process.
Temporarily replace only the untyped shape search alongside the existing
probe hooks. Expect the saved receipt to match the earlier ordinary
SHA-256 above, 28 corpus parses including the new corpus, 27 reuses,
12,778 shape searches and every original check. Expect the matcher delta
under 65 seconds and the entire test under 80 seconds. Verify that an
exception restores the original search. Do not run another ordinary
baseline or change any production files.

## Combined shadow result

**The one complete positive test passed in 63.960274 seconds.** All
sixteen checks passed. The on-disk receipt matched the original Windows
SHA-256 exactly. The experiment counted 12,778 shape searches and 28
corpora parsed, with all 27 unchanged corpora reused on the second
load. Both time predictions held.

| Wall seconds | Original run | Reuse only | Combined, separate run |
|---|---:|---:|---:|
| Full test | 198.091374 | 100.012431 | 63.960274 |
| Matcher delta | 182.094931 | 89.731856 | 52.451501 |
| First load | 91.096002 | 89.453571 | 52.147150 |
| Second load | 90.785379 | 0.073779 | 0.075926 |
| First report | 0.101249 | 0.102381 | 0.093971 |
| Second report | 0.086366 | 0.083575 | 0.111509 |

Run this opt-in command alone in a quiet checkout.

```sh
python -B -X utf8 experiments/writer_profile.py --combined
```

The command runs just the combined test and checks its saved receipt
against the earlier ordinary digest. The four fixture trees and the
test source were unchanged between `8b65686` and `6d1615c`. The digest
includes the disposable repository's byte identity. Different line
endings or changed fixture inputs can cause a mismatch, which fails
the comparison. The driver restores the original shape search even
if measurement raises. Two small tests check restoration on failure
and rejection of a different receipt with no ordinary rerun.

The measurements come from separate processes for the original pair
and the combined test. Machine load and cache state can differ. This
is one successful staging path on Windows with Python 3.13.12.
The measurement at `c693aa9` uses the original matcher and fixtures.
Default discovery of the WRITE methods and release requirements are unchanged.

## Prediction for the revised matcher

The [production candidate](SHAPE-PROBE.md) changes two files copied
into MiniRepo, so expect a new digest for the entire receipt. Before
using it, measure a fresh ordinary run on those exact sources. Expect
the same matcher delta, all sixteen checks, an ordinary time under
150 seconds, and a combined run under 80 seconds with a byte-identical
receipt to the new ordinary run. Preserve the historical result above.

## Result with the revised matcher

An initial run was invalidated by the teardown check during concurrent
test editing. No time or pass from it is counted. We repeated it in
an isolated clean worktree at `bfb12c3`. The combined run used identical
`scripts`, `data`, `prover` and `schema` inputs. All sixteen checks
passed and the SHA-256 of both receipts was
`ba222cb016c4c23ff67cda5a0530012121dc341320995df968f95a451d147071`.
The before and after counters and the candidate skeleton were unchanged.

| Wall seconds | Ordinary | Combined experiment |
|---|---:|---:|
| Full positive test | 124.401682 | 63.079209 |
| Matcher delta | 114.546926 | 51.818055 |
| First load | 56.839948 | 51.524890 |
| Second load | 57.483808 | 0.073474 |

The combined time was 49.3% lower on this revision. The driver retains
the experimental untyped ordering key and reuses 27 unchanged parses.
Regular WRITE still runs both loads with the revised production renderer.
Separate processes, concurrent tests in other worktrees and cache
state limit timing precision. Each time is one observation. Neither
the medians nor the tails for a routine release have been established.

To reproduce just the ordinary measurement on these sources, run
`python -B -X utf8 -c "from experiments.writer_profile import measure; print(measure(False)[0])"`.
Then run `python -B -X utf8 experiments/writer_profile.py --combined`.
For the old comparison, use `c693aa9` for the driver and fixtures.
