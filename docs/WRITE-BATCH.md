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
