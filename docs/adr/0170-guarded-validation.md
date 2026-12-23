# 0170. Reuse only the local schema work in a private validator

## Prediction before measurement

ADR 0165 measured 283.515 seconds in 69 validator invocations
during its native-shape WRITE replay. Keep the validator's public
CLI as the reference. Compare three arms over one disposable copy
of every corpus and its trusted proof and schema inputs. The arms
are the ordinary subprocess, the original validator in a persistent
single-threaded interpreter with no local reuse, and the same
persistent validator with guarded per-corpus schema results.

Capture full ordered stdout, stderr and exit status. Re-read and
parse the current corpus and schema on each invocation. Reuse only
the local schema diagnostics for identical corpus bytes, identical
relative names and schema bytes under a fixed trusted implementation.
Run all five global check functions afresh against the whole merged
graph and current proof files. Compare ordinary error diagnostics on
invalid data, dangling links and changed proof pins. Check same-size
edits with restored timestamps, deleting and restoring a corpus,
changing and restoring the schema, and a malformed JSON fallback.
A content-blind local cache must miss an invalid edit. A changed
validator source must stop reuse and delegate to the ordinary CLI.

Expect every arm to agree on its full result, including negative
controls. Predict one substantial cold schema pass and all corpus
hits on an identical warm request. A single-corpus edit must miss
exactly that file, while a schema change must miss every corpus.
Predict at least 50% lower local schema time on unchanged warm input
and 30% lower end-to-end warm time than the ordinary subprocess.
The cold timings, environment and all attempted cases are retained.
Do not infer a full WRITE or release speedup from these observations.

Keep production code, fresh fixture copying, the independent global
checks, WRITE receipts and all release gates untouched. This is a
diagnostic fixed-process experiment over quiescent fixture input.

## Implementation and controls

The [driver](../../experiments/validation_trial.py) calls the original
`validate_nodes.main()` in both persistent arms. It preserves the
original validator's error production and ordering. Only two local
functions are reusable. Their results are immutable diagnostic tuples
keyed by relative corpus path and the complete input bytes under the
current schema. JSON is still parsed on every call, so the merged graph
contains freshly constructed nodes. The memo holds one preceding
generation and drops deleted paths. It preserves local refusals too.

The five global checks are called in their original order, including
the external verifier's fresh artifact and verdict pin reads. There
is no cache of a verdict, graph, parsed node or final output. The
worker compares all Python source files under `scripts/` against its
fixed import checkout and guards the runtime limits, schema validator
registry and relevant function bindings. It clears the table and
runs the ordinary CLI after an implementation change or exception.
The independent CLI supplies its own traceback on malformed JSON.
The schema scope is local references, and the worker assumes fixed
dependencies, no concurrent changes during a call and a single
thread. These checks do not establish general dynamic isolation.

The [focused controls](../../tests/test_validation_trial.py) include
an actual broken-cache simulation. Planting the preceding valid local
diagnostics as if they applied to new same-size invalid bytes made a
warm worker accept the edit, while the ordinary CLI refused. The
correct worker invalidated the file. Other controls cover renaming,
deletion, schema changes, changed proof bytes, interpreter limits,
schema-validator registry mutation and changed trusted source. The
writer adapter is exercised on data in a separate scratch tree and
preserves both the successful detail and the real `Refusal` check
and detail on invalid data. Five focused tests passed in both runs.

## Initial measurement

On CPython 3.13.12, all three arms agreed on the full stdout, stderr
and exit status on all seventeen requests. The unmodified reference
validated 12,777 statement nodes across 27 corpora. The first guarded
load took 4.942 seconds and all 27 local checks missed. One identical
request took 0.552 seconds, with 27 hits, compared with 5.106 for the
ordinary process and 5.038 for persistent uncached. The guarded
milliseconds include rereading, fresh JSON parsing, source checking
and the five global checks. The uncached arm spent 4.611 seconds in
JSON Schema on that request. The warm speed prediction held.
The seventeen request clocks summed to 84.744 seconds for ordinary,
82.417 for persistent uncached and 37.469 for guarded. The first
run also made a separate ordinary query to discover the deletion
status. That query is outside those totals and omitted in the rerun.

The first run lacked an explicit sequence assertion for the five
global checks and did not independently recheck the import checkout
before reuse. The final revision adds those guards, a runtime registry
control, a scratch-tree adapter test and an explicit prediction for
the deletion case. The initial observations remain diagnostic and the
updated driver is compared afresh below.

## Final replay

All seventeen requests again agreed on full ordered diagnostics and
status. Each completed persistent invocation executed all five global
checks once in sequence. The two exceptional cases delegated to the
original CLI. Both timing targets held, with the unchanged warm
request 89.9% faster than the ordinary process. Persistent uncached
alone saved little. The interpreter containing both persistent arms
peaked at 333.6 MiB, including instrumentation and retained input bytes.
The ordinary subprocess peaks are separate and unmeasured here.
Python was 3.13.12 with jsonschema 4.26.0 and 196 matched script files.

Timings below are seconds in ordinary / persistent uncached / guarded
order. Both trials had the same statuses and local hit and miss counts.

| Request | Exit | Initial times | Final times | Guarded hits / misses |
|---|---:|---:|---:|---|
| Cold | 0 | 5.761 / 5.851 / 4.942 | 6.072 / 6.407 / 5.454 | 0 / 27 |
| Unchanged | 0 | 5.106 / 5.038 / 0.552 | 5.418 / 5.366 / 0.549 | 27 / 0 |
| Same-size invalid edit | 1 | 4.899 / 4.832 / 0.542 | 5.260 / 5.491 / 0.629 | 26 / 1 |
| Unchanged invalid | 1 | 5.174 / 5.038 / 0.611 | 5.540 / 5.662 / 0.722 | 27 / 0 |
| Restore corpus | 0 | 5.404 / 5.270 / 0.560 | 5.437 / 5.617 / 0.512 | 26 / 1 |
| Dangling link | 1 | 5.366 / 5.019 / 0.539 | 5.921 / 5.608 / 0.652 | 26 / 1 |
| Restore link | 0 | 5.126 / 5.072 / 0.494 | 5.533 / 5.644 / 0.551 | 26 / 1 |
| Changed proof pin | 1 | 5.197 / 5.013 / 0.501 | 5.778 / 5.455 / 0.664 | 27 / 0 |
| Restored proof pin | 0 | 5.735 / 5.416 / 0.504 | 5.706 / 5.666 / 0.720 | 27 / 0 |
| Deleted corpus | 0 | 5.281 / 5.142 / 0.450 | 5.864 / 6.296 / 0.776 | 26 / 0 |
| Restored corpus path | 0 | 5.158 / 5.084 / 0.475 | 5.350 / 5.238 / 0.665 | 26 / 1 |
| Changed schema | 1 | 5.246 / 5.004 / 5.627 | 5.532 / 5.357 / 5.260 | 0 / 27 |
| Restored schema | 0 | 5.206 / 5.032 / 5.026 | 4.731 / 5.123 / 5.072 | 0 / 27 |
| Malformed corpus | 1 | 0.098 / 0.102 / 0.099 | 0.094 / 0.111 / 0.098 | JSONDecodeError fallback |
| Restored malformed corpus | 0 | 5.184 / 4.913 / 5.077 | 5.230 / 5.280 / 5.594 | 0 / 27 |
| Changed implementation | 0 | 5.300 / 5.120 / 5.509 | 5.370 / 5.361 / 4.664 | source guard fallback |
| Restored implementation | 0 | 5.502 / 5.472 / 5.959 | 5.857 / 5.616 / 6.016 | 0 / 27 |

The final request clocks summed to approximately 88.693, 89.298 and
38.598 seconds. They exclude fixture creation and worker initialization.
The changed proof pin was refused even with all local schema results
reused. Deletion reduced the validated node count from 12,777 to
12,776. Both errors on the same-size invalid edit, the exact dangling
link and proof-pin errors, and the original malformed JSON traceback
survived comparison. Five final focused tests passed in 13.476 seconds.

The measurement supports a 103-test shadow comparison at an exact
revision as the next step. It does not establish its timing or
equivalence. Retain the original release gate and compare the full
receipt, report, per-request validation and rollback evidence before
considering any integration.

## Reproduction

In the `native-shape-030` worktree, use the shared project interpreter.
The default driver prints every matched diagnostic and phase clock as
JSON. It writes only to a disposable temporary fixture copy.

```powershell
$py = "../../.venv/Scripts/python.exe"
& $py -B -X utf8 -m unittest tests.test_validation_trial -v
& $py -B -X utf8 -m experiments.validation_trial
```

For a later independent WRITE replay, create `Worker(True)` after
loading the writer from the selected validation checkout. The bound
`worker.validate_data` can be installed with an external `patch.object`
on that writer's `_validate_data` before the native driver's timing
wrapper runs. Inspect `worker.samples` after execution, including
all fallbacks, along with its existing receipt and matcher traces.
The validator trial does not select a different WRITE roster, and no
103-test or release comparison is performed here.


## Registered follow-up on the whole WRITE module

Reuse the separate clean checkout of `591f721` and the same frozen
ordinary and native profile from ADR 0165 logs.
Apply the persistent worker only in an isolated serial driver.
Keep every schema byte and implementation check, five global checks,
independent file digests and fresh fixtures. Expect the same
103 outcomes, 117 report fingerprints, rollback, receipt and call
checks. Preserve path-dependent differences in the same six cases.
Require a record for every validation. Predict at least one cache hit
and less validation time than the earlier 283.515 s. Compare end-to-end
wall clocks separately. Do not change ordinary discovery.

## Checking complete diagnostics

The 103-test rehearsal can compare receipt details, which include
only the last line on success and a truncated refusal. Run a second
shadow with a fresh process on **every** validation against the
same still-live inputs. Expect exact status and full ordered stream
equality in all 69 comparisons. Preserve separate costs and a hash
of each complete output. Repeat the guarded-only measurement on
the same final source. The preliminary driver's end-of-run source
digest could refer to a later edit. Discard its clocks as evidence
for the final version. Neither run replaces any release check.

## End-to-end results on one protected module

Both [final profiles](../../experiments/results/validation_trial.json)
passed the 103 cases in the same isolated checkout of `591f721`.
Each reproduced the ordered outcome digest, 117 report hashes,
58 deltas, 135 receipt attempts including 134 readbacks and the
injected failure, the six expected dynamic-path differences
against the ordinary forward reference and 7,690 native calls.
[The comparator](../../experiments/validation_summary.py)
checks the historical fingerprints, phases, readbacks, call counts
and the ordered list of statuses. Both runs retained the same
48 internal validations and 21 fresh-process fallbacks when the
trusted source guard fired.

| Forward module time in seconds | All 103 | Validation in writer | Separate fresh reference |
|---|---:|---:|---:|
| [Native shape baseline](0165-native-shapes.md) | 817.951 | 283.515 | — |
| Guarded and paired reference | 989.021 | 463.752 | 291.833 included |
| Guarded only | 680.137 | 161.418 | — |

The paired check compared complete stdout, stderr and exit status
on each of 69 live requests. All agreed, including 67 successes
and two refusals. The 171.876 s of guarded calls in that run
include the 87.589 s delegated to fresh processes. The extra
independent processes cost 291.833 s. End-to-end timings exclude
driver startup and final serialization. Both final guarded runs
had 891 local hits and 453 misses over 28 corpora per internal
invocation. Each internal invocation ran all five fresh global
checks once in order. The preceding 17-request comparison used
the original 27 corpora.

Without running the extra reference, this module finished
137.814 s earlier than the previous native experiment, about
16.8% less wall time. These are serial runs under varying
shared-host load. The paired same-input check is stronger
evidence for the validation change. A first 729.528 s rehearsal
passed but its end-of-run implementation digest was ambiguous.
It has no place in the final comparison. The earlier measured
driver differs at `e8d9f9d` only by the added requirement for all
135 receipts. Keep both pins.

The last run recorded 365.094 s of parent CPU and 597.4 MiB
peak working set. Parent I/O counters reported about 71.2 GB
of reads and 11.1 GB of writes, which are logical process counts,
not device traffic. The 379 writer and 62 fixture integrity
passes spent 181.461 and 45.907 s respectively. The 21 fallbacks
alone took 83.186 s. Preserve those boundaries. Next compare
independent process scheduling and look for filesystem overhead
without weakening content checks.

The normal suite has many other modules. Eleven minutes and
twenty seconds for one accelerated module is not a release time.
No production validator, test roster or release rule changed.
The isolated adapter assumes absolute paths, a quiet checkout,
a fixed interpreter and its own timeout. It does not qualify
different newline conventions in malformed fields, changes
during a call, relative inputs or general interactive use.

### Replaying the two complete comparisons

Follow [ADR 0165](0165-native-shapes.md) to create both prerequisite
JSON files in `$logs`, keeping the same isolated checkout path.
Set `$driver` to the absolute path of this revision's
[validation driver](../../experiments/validation_write_trial.py).
Run from the isolated checkout, redirecting UTF-8 without a BOM.

```powershell
python -B -X utf8 $driver $logs --verify > "$logs/paired.json"
if ($LASTEXITCODE) { throw 'paired validation failed' }
python -B -X utf8 $driver $logs > "$logs/guarded.json"
if ($LASTEXITCODE) { throw 'guarded validation failed' }
```

The public summary for the recorded run used
`python -B -m experiments.validation_summary PATH_TO_PAIRED
PATH_TO_GUARDED` from the development checkout. This compares
against the registered historical profile and its exact build,
checkout-dependent inputs and source bytes. A rebuild at a new
path may yield different raw hashes. Compare the common projections
from the two driver runs, keeping new receipts separate. Do not
substitute new hashes into the recorded evidence.

The separate summary checks receipt counts, structure, rollback
and readbacks. Historical receipt content is compared in the
[native replay driver](../../experiments/native_write_trial.py),
with the six documented path-sensitive exceptions. Retain
that driver check when reproducing the comparison. A summary
file by itself cannot establish equality of receipt payloads.
