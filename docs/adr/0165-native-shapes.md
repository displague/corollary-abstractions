# 0165. Compare a bounded native search for the same shape

## Preregistration at 591f721 before implementation

[The first shape study](../SHAPE-PROBE.md) preserved 12,777
ordered winners and the exact text for 4,186,860 candidates.
[The two reuse studies](../SHAPE-REUSE.md) each saved less than
6% on the load. An ordinary load still takes about 56 seconds.
Compare the expensive enumeration itself, leaving parsing, algebra
declarations, ties, grouping, number formatting and overflow policy
with the Python reference. Opt-in experiment only. No edits to
the matcher, the production ABI, the full gate or its inputs.

Use a streaming child process in the existing Rust crate to choose
the first least rendered string. Derive the permutable runs from
the reference tree. Rebuild just the winning tree by ordinal in
Python. Check its rendering independently before accepting it.
Preserve literal types and slot spelling via indices into the
original tree. Never compare numeric placeholder indices in lieu
of rendered text. Above the 4,096 budget return the very same
input object. Measure startup separately. Repeated calls in each
run perform the whole search. No answer or verdict cache.

First test a small fixed pilot using the first eight rows in each
of the four [original groups](../../experiments/shape_probe.py).
Then compare every canonical row, alternating the three arms cyclically
by row, with the original as authority. Include a pure Python control
that uses the same grouping and skips single-candidate work. Compare
the exact selected tree representation, rendered string and corpus
digest. A control always returning the input must miss at least
one real tree. Include adversarial ties, repeated placeholders,
two-digit lexical order, nested symmetry, explicit empty settings,
different numeric types, Unicode heads, over-budget cases and
malformed protocols. Refuse mismatches or incomplete coverage.
Record any refusal before changing the design.

Predict at least 50% lower summed search time than the ordinary
reference and at least 25% lower than the Python control, including
per-call encoding, pipe and reconstruction. Require no fallback
on any eligible corpus input. If exact parity holds, compare a
real full matcher load plus report for each arm in fresh processes.
Use ordinary, native then Python, without flushing host caches.
Predict at least 30% lower combined time than ordinary. Compare
full ordered node/problem and full report fingerprints, counts,
peak resident memory and subprocess costs. Report the pilot and
any failures separately. One shared-host run does not measure
publication speed. Preserve class fixtures and independent
regeneration. A later integration would need invalidation controls,
trusted binary qualification, ordinary rollback and a complete
suite comparison. No promotion or shortening the gate here.

## Observations on shape selection

The [record](../../experiments/results/native_shape_trial.json)
retains the pilot, full comparison and complete matcher observations.
The 32-row pilot had 23,660 candidates and six changed trees.
All three methods agreed. Across all 12,777 trees and 4,186,860
candidates the first minimizing trees and rendered skeletons matched
exactly. Returning input trees would miss 3,031. The digest matched
the [prior census](../SHAPE-PROBE.md). Python handled the 2,436
single-candidate cases and the 2,712 above budget without a request.
The native worker returned 7,629 decisions.

| Seconds on this host | Ordinary | Python control | Rust via Python |
|---|---:|---:|---:|
| Sum across untyped searches | 59.782 | 48.412 | 4.360 |
| Complete load and report, including native worker | 60.646 | 47.929 | 9.313 |
| Fresh Python process through JSON output | 61.031 | 48.265 | 9.637 |

All three predictions held. The complete report digest matched
the historical guarded run. The ordered node and problem hashes
matched across arms. Parent peak working sets were 224.6, 224.9
and 225.4 MiB respectively before fingerprinting. The native process
peaked separately at 4.62 MiB and used 1.719 CPU seconds through
its last reply during the complete load. These are different
process peaks. The isolated comparison's 4.360 s includes the Python
work on all rows and streaming overhead. Its worker creation took
another 0.005 s. Other work shared the host throughout.

## Staging follow-up registered before execution

The separate guarded forward replay on a clean checkout of
591f721 took 894.436 s. Only 88.853 s was in 117 loader calls,
58.503 s of that in the longest call. Try the same guarded parser
with the new shape function in place from worker creation.
Keep the identical forward test order, repository path, unmodified
fixtures and existing checks. Reread all inputs. Measure the
fixture copies, real cleanup, digests, scratch copies, subprocess
validation, matcher load, report construction and remainder in
one thread. Use exclusive clocks where an instrumented call
encloses another. Expect validation to cost more than loading
and the new load total below 60 seconds. Do not predict a whole
module speedup based on a single sequential process on a shared host.

Require all 103 passes, the same 117 report fingerprints, 58 deltas,
3,222 file visits, the same ordered traces, 134 receipt readbacks
and one injected failure. Expect the six path-dependent receipt
positions from [the order comparison](../WRITE-BATCH.md) to differ
in names and contents. Require the original status, injection and
readback contract for every event. Any unexplained difference stops
progression. Compare ordinary test outcomes when full discovery
finishes. No staging, promotion or release authority follows.


## Staging result

Both timing predictions held. The [staging record](../../experiments/results/native_write_trial.json)
covers the same 103 passing tests and all 117 report fingerprints.
The two forward runs agreed on test outcomes, 3,222 file visits,
58 deltas, 134 readbacks and one injected failure. Six names and
corresponding payload and readback hashes differed in the expected
path-dependent positions. The child handled 7,690 calls.

| Guarded staging | Prior Python | Rust search |
|---|---:|---:|
| Test loop, seconds | 894.436 | 817.951 |
| Loader, seconds | 88.853 | 39.188 |
| Report construction, seconds | 12.991 | 13.274 |
| Parent CPU seconds | 355.500 | 295.484 |
| Parent peak MiB | 590.6 | 590.1 |

One pair on a shared machine gave an 8.6% drop in test-loop time.
The reference had fewer clocks. The staging loop excludes setup of
the worker and final evidence checks. Parent CPU excludes child work.
Exclusive seconds inside the second run included 283.515 in validation,
186.858 hashing the working tree in the writer and 42.952 in the fixture.
196.142 seconds fall outside the measured functions. Repeated validation
and digest reads deserve the next comparison. Protect deliberate edits,
deletions, changes between reads, same-size replacements and rollback.
A matcher improvement alone cannot deliver a 15-minute release.

## Reproduction

Run these from this revision with the existing Python environment and
a Rust toolchain. Keep the ordinary test checkout separate.

```powershell
cargo test --manifest-path experiments/rust_executor/Cargo.toml --release --locked --offline
cargo build --manifest-path experiments/rust_executor/Cargo.toml --release --locked --offline --bin shape_search
python -B -m unittest tests.test_native_shapes tests.test_write_order_shadow tests.test_shape_reuse tests.test_shape_probe
python -B -m experiments.native_shape_trial pilot
python -B -m experiments.native_shape_trial full
python -B -m experiments.native_shape_trial load
```

For the longer comparison use a separate local checkout at `591f721`
with complete history. Set `$driver` to the absolute path of this
revision's `experiments/native_write_trial.py` and `$logs` to a new
absolute directory outside both checkouts. Use the same checkout
for both commands. Redirect using UTF-8 without a BOM.

```powershell
python -B -c "from experiments import write_order_shadow as w; w.prior.SETTINGS_TIP='591f721e043893a0d9cc7a7b31165debcfd13954'; raise SystemExit(w.main())" forward > "$logs/orderwrite-forward.json"
if ($LASTEXITCODE) { throw 'forward check failed' }
python -B -X utf8 $driver $logs > "$logs/native-write-forward.json"
```

The first command recreates the comparison input. The reference timing
split above also wrapped `Observations.parser.load` and `Observations.report`
with wall clocks. Compare common fields and outcomes. Timings,
private run hashes, temporary paths and binary hashes can vary.
The focused Python suite passed 34 tests and the Rust suite passed 81.


### Replay guards after review

`6a3fabc` preserves the exact measured sources. Review found that
all three searches could agree on different input and two staging
logs could omit the same ordinary event. Enforce the historical
digest, candidate counts, moved trees and route counts, plus exactly
135 receipt calls with the original rollback checks. Both stored
forward logs passed the strengthened comparison. Refuse a changed
winner digest at fixed coverage and identical omissions on both
sides. All 35 focused tests passed. Fresh pilot and full search
matched both digests again. The repeat measured about 52.49,
42.21 and 3.50 seconds in ordinary, cheaper Python and Rust
searches respectively. No claim about the full gate follows.
