# ADR 0156 — Complete matcher loads across private WRITE fixtures

## Prediction registered before measurement, 2026-12-23

At `1a3eed7`, the fixture input trees and WRITE test source match the
retained v0.28 full and guarded WRITE runs at `af95758`. Earlier per-load
shape experiments missed their speed goals. The guarded per-corpus worker
already reuses unchanged individual corpora across tests. Can it avoid
reassembling a complete parsed result when the entire ordered input repeats?

Use these original test methods, in this fixed order, with their existing
MiniRepo setup, staging paths, assertions, cleanup and class integrity checks.

1. `ValidationAndDeltaTests.test_every_matcher_summary_key_is_gated`
2. `ValidationAndDeltaTests.test_wrong_matcher_delta_is_refused_though_everything_else_passes`
3. `RegenerationConfinementTests.test_seed_writing_malformed_json_is_refused_with_a_receipt`
4. `AcceptedWriteApplicationTests.test_receipt_failure_rolls_the_application_back`

Compare the existing `GuardedWorker` to a two-entry complete-load cache with
that same worker on misses. Use exactly the ordered relative corpus names and
UTF-8 text as the key, take a fresh snapshot on every lookup, and deep-copy
both parsed nodes and problem strings before returning a cached value. Reuse
only under the existing fixed matcher binding/runtime guard and copied
settings. No cached report or verdict. Discard caches on read or parse failure.
Use the captured inputs on misses. Preserve the ordinary matcher error path
when snapshot reads fail or the matcher binding/runtime changes. The scope is
a private, fixed, single-threaded worker over quiescent fixture data.

Predict seven complete loads and reports in each arm, five whole-load hits
from just two distinct inputs, at least two hits from earlier test methods,
identical ordered parsed-node/problem fingerprints, full report fingerprints,
receipt hashes and matcher call traces. Require all four outcomes in the
pinned full v0.28 stream and corresponding projections in both pinned WRITE
order logs. Predict at least 10% lower total loader time and 5% lower complete
selected-suite time against the guarded baseline. Single forward-order trials,
with no filesystem cache eviction, are diagnostic timing only. If time allows,
run a separate ordinary-matcher arm using the same original methods as a
fresh control, without any parser reuse. Retain every attempted arm.

Focused controls cover different private roots, changed settings (including
a semantically effective alias change), binding/runtime changes, changed
content with preserved metadata, relative path changes, missing/added files,
caller mutation, malformed JSON, invalid UTF-8, and parser problem strings.
An input-oblivious whole-load key must demonstrably return a stale answer.
The original gate and release clock are unaffected. No full-suite speed or
publication claim follows from this selected subset.

## Execution correction

The first guarded attempt ran all four methods and seven loads (55.834,
0.208, 0.174, 0.204, 0.173, 0.532, 0.177 s). Their method assertions,
report and receipt projections agreed with both references, but the first
class teardown raised a working-tree integrity failure because the probe's
own test sources were being edited during that run. It is an invalid timing
arm, retained here and outside the worktree. Repeat with a quiet source tree.
A small control initially expected recreation under `b` to hit, but the
fixture helper also changes `statement_id` to `b`, so the text differs.
Correct that expectation to a miss and verify a subsequent hit.

## Results

Both fresh quiet runs passed all four tests with six successful real class
integrity checks each. There were seven complete loads, seven full reports,
three matcher deltas and four receipt calls per arm. Each report and receipt
matched both pinned WRITE logs exactly, including the injected `OSError`
and absent acceptance receipt. The original malformed seed refusal reached
no matcher call in either arm. All four test IDs occurred exactly once with
`ok` in the pinned full v0.28 discovery stream. The selected input trees
and original test source were checked against `af95758` before and after
each execution. The [raw comparison](../../experiments/results/fixture_reuse.json)
preserves all seven ordered parsed-node/problem hashes, timings and receipts.
Both arms agreed on each hash, including 12,777 nodes before and 12,778 after
with zero parser problems.

| Measurement | Guarded per-corpus | Whole-load cache |
|---|---:|---:|
| Complete loader calls | 7 | 7 |
| Total loader seconds | 58.491335 | 58.535925 |
| Selected suite wall seconds | 92.241396 | 91.965118 |
| Process CPU seconds | 68.218750 | 69.687500 |
| Peak MiB | 532.7 | 634.3 |
| Individual corpora parsed | 30 | 28 |
| Individual corpora reused | 162 | 27 |
| Complete-load misses / hits | — | 2 / 5 |

All five predicted hits occurred across earlier genuine test methods. Two
complete inputs sufficed, and whole-load hits avoided 137 per-corpus visits.
However, load time rose 0.08%, and the complete suite fell just 0.30%.
Both timing predictions missed. Peak process memory grew by 101.6 MiB. The
warm guarded load was already cheap (0.18–0.67 s); capturing every corpus
and making a private result copy remain necessary even for a hit. With only
seven calls in a selected suite, most loader time was spent on the first
full load. The timing comparison has no independent repetition and the
observed wall difference is too small to establish a meaningful speedup.

All five small differential controls pass. In particular, same-length
edited input with restored mtime defeats content-blind reuse, and changing
`BEFORE`'s alias changes the parsed result even when no input file changes.
A runtime limit or parser binding change bypasses both caches. Malformed
JSON and invalid UTF-8 raise the ordinary errors even with a warm entry,
and a later unreadable corpus cannot mask an earlier malformed JSON error.
Caller mutation stays private. Relative names matter for fallback discipline.
The controls use small generated fixtures, not production corpora.

The retained WRITE order runs at `af95758` had 103 tests, 117 reports,
3,222 corpus visits and about 861–862 s wall each. The complete historical
v0.28 discovery had 4,357 passes and five skips in 11,777.6 s. The retained
ordinary outcome stream confirms the selected test results, but does not
supply per-method ordinary matcher load timings.

## Ordinary replay after the two cache arms

Before running a fresh ordinary control, we predicted seven matching
loads and more than 300 seconds overall against under 100 seconds for
the guarded worker. The ordinary control took 433.639 s, of which
399.915 s was loader time, with 419.4 MiB peak working set. All seven
ordered node fingerprints, traces, reports, receipts and outcomes
matched both comparison arms. The guarded worker saved 78.7% of
the elapsed time on these four tests, at 113.3 MiB more peak memory.
The additional whole-load cache made little difference. The arms ran
once in sequence with other work on the host, including CPU training
and a partial overlap with the chat evaluation. A three-way match on
selected fixtures cannot establish release-wide savings. Compare
guarded execution on the full test population with ordinary execution
at the same revision before considering a gate change.

## Reproduction

From a quiet project checkout whose fixture trees match `af95758`, point
`RECEIPTS` to the retained full stream and forward/reverse order JSONs. Send
all generated timing output outside the checkout until both arms finish.
Use separate Python processes and the project environment. The full discovery
and retained logs are pinned by SHA-256 in the driver.

```powershell
python -B -X utf8 -m unittest tests.test_fixture_reuse -v
python -B -X utf8 -m experiments.fixture_reuse "$RECEIPTS" guarded
python -B -X utf8 -m experiments.fixture_reuse "$RECEIPTS" whole
python -B -X utf8 -m experiments.fixture_reuse "$RECEIPTS" ordinary
```

`compare(guarded, whole)` in the probe checks all selected projections and
computes the timings from the two output objects. This probe assumes the
single-threaded matcher and quiescent fixture files, with its enumerated
binding, settings and runtime guards. It does not model arbitrary concurrent
mutation or dynamic code changes within a load.
