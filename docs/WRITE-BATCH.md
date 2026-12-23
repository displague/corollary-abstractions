# Can one test worker reuse parsing across corpus changes?

## Predictions before measuring

Run three methods from [the real WRITE suite](../tests/test_write_stage.py).
First accept a new corpus and refuse a second claim on the same proof.
Next inject failure at the final corpus rename and require byte-identical
rollback. Finally refuse a candidate that passes validation but predicts
the wrong change to the matcher. Preserve fresh disposable repositories,
scratch trees, independent class digests, actual validation and all four
matcher comparisons. Run ordinary first and then one fresh worker with
a private table for this exact batch. Both start cold. Report host load
and startup separately. No changes to release requirements.

The [earlier trial](WRITER-PROFILE.md) shared work within one comparison.
Here share parsing across comparisons under one fixed parser. Read every
corpus again, compare its relative path and full text, discard missing
paths, and copy every returned object to isolate later readers. Repeat
all reports. Check the ordered report digests, on-disk receipts, application
outcomes and test identities against the ordinary run. Reject changes
in any of them. Test same-length edits with unchanged time, deletion,
renames, corrupt input, a new worker and mutation of earlier answers
before launching the batch.

Predict 31 parses and 189 reuses across eight loads, eight identical
report pairs across workers, and five matching receipts including the
one preceding the injected failure. Expect a drop of at least 50% in
launch-to-exit time but less than 10% in logical bytes written by the
worker. Additional reads to validate evidence belong to both arms.
Process counters exclude child validators and are not physical disk
measurements. This comparison is specific to the three methods and
does not justify a cache in the writer or across arbitrary tests.

## Results for three methods

The [record](../experiments/results/write_batch.json)
covers two cold Windows Python 3.13 workers at `11abd07`.
The full release run and other research ran concurrently
in separate checkouts. Both workers completed the three
tests. All eight complete report fingerprints agreed, as
did five receipts read back after writing, actual application
and refusal, and the restored file map after failed rename.
Both workers called the real validator four times.

| Measure | Ordinary | Shared |
|---|---:|---:|
| Launch through exit, seconds | 503.604 | 96.848 |
| Timed suite, seconds | 503.135 | 96.356 |
| Peak worker working set, MiB | 417.3 | 518.6 |
| Worker logical bytes read | 4,566,785,940 | 4,566,785,940 |
| Worker logical bytes written | 471,626,052 | 471,626,052 |

Time fell 80.8% in this pair. The first shared load took
58 seconds, every later load below 0.52 seconds. All timing,
parse and count predictions held. The unchanged I/O cost is
important. Each worker still read all data and actually
staged the writes. In a [separate restore test](RESTORE-PROBE.md),
skipping equal bytes changed behavior on read-only files.

Run `python -B -X utf8 -m experiments.write_batch` in
a clean copy of this revision. The [driver](../experiments/write_batch.py)
checks evidence before reporting any gain. The estimate
has one observation per arm and an uncontrolled OS cache.
Receipt hashes and byte counts may depend on platform.

## Prediction before testing the entire WRITE module

Execute the 103 tests in a separate clean checkout at
`c6c4e21` with only this loader substitution. Predict the
same ordered IDs and statuses as the previous full discovery
and the new unmodified discovery, zero skips, over 500
cache hits and under 1,200 seconds in the test module.
Require a clean checkout before and after. This compares
test outcomes only. The earlier three methods supply the
much narrower evidence for receipt and report equivalence.
The full run remains responsible for release eligibility.

## Complete module in isolation

At `c6c4e21` the [module driver](../experiments/write_module_shadow.py)
ran all 103 methods with zero skips. Its ordered ID and status
fingerprint matched [v0.26](../reports/test_gate_v026/outcomes.tsv)
at `921ce5b0ef8afcb90247d67d29a82f342696f73c2fd64ca20751eb205c02ff41`.
The earlier release used the same test module. Module discovery
and execution took 810.147 seconds. Process launch to exit took
810.553 seconds. The independent checkout remained clean.
The unmodified v0.27 discovery was running concurrently.

There were 87 parses and 3,135 reuses in the instrumented
worker. It peaked at 588.1 MiB and recorded 67,033,923,484
logical bytes read and 11,062,404,702 written. The counters
exclude child processes. Any child interpreter still used the
ordinary loader. The substitution operated only within a
single fixed module and code revision. Startup outside the
timed module includes importing the fixtures and Git checks.
No claim about physical writes or whole-suite speed follows.

To repeat, start from a newer checkout with both drivers.
Run in a separate clean checkout of the historical revision.
The program gets the writer and matcher from that revision.

```powershell
$driver = (Resolve-Path experiments/write_module_shadow.py).Path
$python = (Resolve-Path .venv/Scripts/python.exe).Path
git worktree add --detach .worktrees/write-comparison c6c4e21
Push-Location .worktrees/write-comparison
try { & $python -B -X utf8 $driver } finally { Pop-Location }
```

The [unmodified discovery for v0.27.0](../reports/test_gate_v027/outcomes.tsv)
then returned the same 103 IDs and statuses in the same order.
All four module predictions held. The full stream recorded no
separate timer for that module. We cannot compute its exact
speedup or infer a 13-minute release. Byte equivalence for
receipts and reports is measured only on the three-method batch.
The next test should isolate a change to the parser configuration
inside a worker. Reuse based solely on path and text assumes the
parser and its rules stay fixed for the entire worker lifetime.

## Prediction for a rule change within a worker

Use two tiny corpora, one each for `BEFORE` and `LT`,
which normally share the `strict_order` alias. Read both,
then change the alias of `BEFORE` inside a test without
editing either file. Predict a path-and-text-only worker
will reuse both entries and disagree with the fresh matcher
on the alias group. A second worker that also snapshots the
declared parser settings must invalidate both entries,
agree with a fresh parse and regain the shared group on
restoration. Test a set mutation and a numeric limit too.
This is a small negative control for the optimization.
The measured batch and full module keep their original
loader, and release eligibility is unchanged.

### Result

Confirmed in [the small controls](../tests/test_write_batch.py).
After changing only the alias, the original worker reused two
files and reported one group. The fresh matcher reported zero.
`SettingsWorker` invalidated both entries when the alias changed
and again when it was restored. It agreed with all fresh results
and recorded six parses and two reuses. The set and budget test
recorded five parses and one reuse, as required by its sequence.

Run `python -B -m unittest tests.test_write_batch`. The new
variant deep-copies the settings listed in the driver. Its
coverage depends on that list remaining complete. It assumes
one implementation and no concurrent changes during a load.
It has no full-module timing. Neither variant is in production.
Use a new worker across implementations or unexamined changes.

## Prediction for the settings-aware module replay

A small in-memory check exposed another stale hit. With Python's
integer conversion limit set to 4,300, both `SettingsWorker` and
the fresh matcher parsed a template containing 700 nines followed
by ` = Q`. At a limit of 640, the warm worker still returned one
node. The fresh matcher raised `ValueError`. The corpus and the
declared matcher rules had stayed fixed.

Keep that worker as a negative control. For this trial, clear the
private table and call the ordinary loader while the integer limit,
recursion limit or parser implementation differs from the worker's
starting state. Predict the guarded worker will raise the same
integer error, respect a replaced parser method or default argument
and start cold on
restoration. Check that an in-place alias edit still invalidates
the cached parse. Assume one thread, ordinary call depth, fixed
dependencies, immutable default values and no changes during a load.

Run all 103 WRITE tests at `af95758` in a separate clean checkout.
The four fixture trees and test module are unchanged from `c6c4e21`.
Require the exact ordered ID and status digest from
[v0.27](../reports/test_gate_v027/outcomes.tsv), zero skips, paired
matcher loads and reports, real cache hits and no fallback loads.
Predict 87 parses, 3,135 reuses and under 1,200 seconds from
discovery through teardown. Record worker CPU seconds, peak memory
and logical I/O where available. These counters exclude child
processes. The full release gate stays in force. This run compares
test outcomes only. It cannot establish an exact speedup or receipt
equivalence across the module.

Use the separate-checkout procedure above with `af95758` as the
revision and a new checkout directory. Invoke the newer driver there
with `& $python -B -X utf8 $driver --settings`. Keep logs outside the
checkout so they cannot move the working-tree digest.

### The first replay failed its instrumentation check

The driver at `8bcaa95` reached the verifier after all 103 outcomes
matched the reference digest. It recorded 117 completed loads,
117 completed reports, 87 parses and 3,135 reuses. It then rejected
the odd number of loads. Timestamps on the run and error log suggest
about 871 seconds elapsed. The driver exited before printing its
timing and resource measurements. Leave this run failed and its
timing prediction unscored.

We had assumed every summary belonged to a before/after comparison.
[One test](../tests/test_write_stage.py#L1454) calls
`_matcher_summary` once to compare its keys to the counters required
in a prediction. That explains how 117 could be correct. The first
driver collected totals only, so we cannot attribute its calls to
individual tests.

### Prediction before the second replay

Repeat `--settings` at the same clean `af95758` with the same parser.
Expect 58 complete matcher comparisons and exactly one independent
load and report from `test_every_matcher_summary_key_is_gated`.
Keep the original outcome, reuse and timing predictions. Record
the calls inside each test, including tests that refuse a candidate
before reaching the matcher. Each comparison must load and report
twice in order. Each report must receive the very nodes and problems
returned by the preceding load. Check the trace after the suite
returns, so a writer refusal cannot hide an instrumentation error.
Publish the verdict, trace, digest and timing even if a post-run
check fails. Reject an extra call in another test even when it
balances a missing call and the totals agree.

### Guarded replay at af95758

The [second run](../experiments/results/write_settings.json) using the
driver at `6488003` confirmed all predictions. The 103 tests passed,
in order, without skips. The 58 comparisons used 116 loads and reports.
One standalone test accounted for the other pair. Every report received
the objects returned by its own load. The worker parsed 87 times and
reused 3,135 parses. A [small receipt test](../tests/test_write_settings_receipt.py)
reconstructs the ordered projection and checks the recorded sequences.

Discovery through teardown took 881.049 seconds, with 336.406 CPU
seconds and 588.5 MiB peak memory for the worker. Its logical I/O
counters rose by 67,468,400,802 bytes read and 11,062,404,702 written.
This measures process activity. Physical writes, other processes
and wear cannot be inferred. Other verification ran concurrently.

At 14 minutes 41 seconds this one module would consume almost the
entire routine release budget. Keep the ordinary release gate.
Matching outcomes and ordered call traces do not compare the bytes
of the receipts or rejected writes. A future replay should compare
those bytes and isolate the remaining I/O by call site.

## Does test order change the evidence?

The [order comparison](../experiments/results/write_order.json) used
two fresh processes in the same clean checkout at `af95758`. The
[driver](../experiments/write_order_shadow.py) ran all 103 tests in
discovery order and then in reverse. Both passed with no skips.
Each completed 58 comparisons and one standalone report. Both
recorded 87 parses and 3,135 reuses across 3,222 corpus visits. All
117 matcher reports agreed by test and position using sorted JSON
fingerprints. Both runs met the 1,200-second prediction.

| Worker measurement | Forward | Reverse |
|---|---:|---:|
| Discovery through teardown, seconds | 860.800 | 862.499 |
| CPU seconds | 335.562 | 342.109 |
| Peak working set, MiB | 589.7 | 590.4 |
| Logical bytes read | 67,469,247,753 | 67,469,247,753 |
| Logical bytes written | 11,062,404,702 | 11,062,404,702 |
| Successful receipt readbacks | 134 | 134 |
| Injected receipt failures | 1 | 1 |

The timed work includes hashing reports, reading receipts immediately
after successful writes and checking the checkout after discovery.
Other verification ran concurrently. The counters exclude child
validators and give no estimate of physical writes.

**Six receipts differed.** Both runs observed 135 attempts including
the expected `OSError` at the rollback test's final write. We retained
the actual differences in filename, payload and readback hashes, with
no substitutions for temporary paths. The six differences all came
from the first receipt in tests that never called the matcher.

### Vary the directory independently of the order

The [path probe](../experiments/write_path_probe.py) used the
unmodified writer at the same revision. It ran only those six tests
in both orders at each of two temporary paths. Each test received a
fresh `MiniRepo`. Only the fixture's temporary directory choice was
replaced. A profiler observed the original calls. Before cleanup the
probe compared every file's bytes with the payload sent to the writer.

The [result](../experiments/results/write_path.json) confirmed the
predictions in 69.201 seconds. The 24 tests passed with 28 readbacks
and zero matcher comparisons. At either fixed path, reversing the
order changed zero receipts. At either fixed order, changing the path
changed six of seven receipt names and payloads at exactly the
positions found in the full comparison.

Five fixtures embed a temporary target in candidate seed text. The
sixth supplies an absolute corpus path that also enters its seed.
All six seed hashes and record IDs changed. The absolute corpus also
changed the recorded check and refusal text. Outcomes and integrity
fields stayed equal. The same test's relative-path receipt matched
the original logs in all four runs.

This explains the six differences. The module-wide comparison used
two guarded workers. It cannot measure a speedup over the ordinary
writer or detect a receipt omitted in both runs. Keep full discovery
as the release gate. Next compare guarded and ordinary execution on
one revision at fixed paths, and measure which operations account
for the remaining writes.

### Reproduce the comparison

The [projection tests](../tests/test_write_order_shadow.py) and
[path tests](../tests/test_write_path_probe.py) check the retained
reports and synthetic counterexamples without running WRITE.

```powershell
python -B -X utf8 -m unittest tests.test_write_order_shadow tests.test_write_path_probe tests.test_write_settings_receipt
```

For a new observation, allow about 30 minutes at the measured rates.
From the newer project root, use PowerShell 7.4 or later for byte
preserving native redirection. Choose a fresh checkout and log
directory. Keep the logs outside the checkout. Run both directions
serially so only one process uses the checkout at a time.

```powershell
$python = (Resolve-Path .venv/Scripts/python.exe).Path
$driver = (Resolve-Path experiments/write_order_shadow.py).Path
$probe = (Resolve-Path experiments/write_path_probe.py).Path
$logs = Join-Path ([IO.Path]::GetTempPath()) ("write-order-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $logs -ErrorAction Stop | Out-Null
git worktree add --detach .worktrees/write-order-check af95758
if ($LASTEXITCODE) { throw "Checkout failed" }
Push-Location .worktrees/write-order-check -ErrorAction Stop
try {
    foreach ($direction in "forward", "reverse") {
        & $python -B -X utf8 $driver $direction > "$logs/orderwrite-$direction.json"
        if ($LASTEXITCODE) { throw "Order run failed" }
    }
} finally { Pop-Location }
@'
from experiments.write_order_shadow import projection
from pathlib import Path
import json, sys
print(json.dumps(projection(Path(sys.argv[1])), indent=2, sort_keys=True))
'@ | & $python -B -X utf8 - $logs > "$logs/write_order.json"
if ($LASTEXITCODE) { throw "Comparison failed" }
Push-Location .worktrees/write-order-check -ErrorAction Stop
try {
    & $python -B -X utf8 $probe $logs --replicate > "$logs/write_path.json"
    if ($LASTEXITCODE) { throw "Check the new contrast in write_order.json" }
} finally { Pop-Location }
Get-Content "$logs/write_order.json", "$logs/write_path.json"
```

Without `--replicate`, the probe requires the original private log
hashes. A replication records the fresh hashes and still requires
the same checkout, successful traces and six changed positions.
Each must differ in name, payload and readback only. A different
pattern needs a new investigation. The probe records observations,
so inspect both contrasts even when the command exits successfully.
