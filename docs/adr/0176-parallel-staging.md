# 0176. Parallel staging, with evidence for every case

> **Retired December 29, 2026.** [ADR 0232](0232-checks-that-resume.md) runs
> the whole suite in parallel, these 103 tests included. The adapter and its
> two test files were removed. The last commit that holds them is `ec0ed87`.
> The measured result stays in `experiments/results/parallel_shadow.json`.

The [guarded validation trial](0170-guarded-validation.md)
measured 680.137 seconds for 103 WRITE tests on `591f721`.
Could two workers reduce elapsed time without hiding a refusal
or changing a report? Keep the original serial commands and
release requirements. The release fixture repair at `8adfd36`
is outside this comparison.

## Comparison design

Before running, the private design anticipated extra native
requests from two cold caches and possible storage contention.
It required complete coverage of the original 103 tests, paired
cold verification first and full comparison against prior logs.
It made no quantitative speed prediction. Split test classes
by descending count of observed deltas, then size, then name.
Assign the next class to the lighter group, using test count
to break load ties. Preserve order inside groups. Never select
tests by their outcomes.

A first private run took 554.125 s with independent checks.
The portable pilot took 559.700 s paired and 404.878 s guarded
from launch through exit. Both paired pilots had identical
per-worker native counts, parse counts and per-test validation
counts. Use these as additional pins on the final repeat.
The older serial verifier log has ordered validator signatures
but no per-test assignment for every call. The pilot cannot
prove that historical association.

Keep the historical implementation and two clean runtime clones
at their own revisions. Pin the driver at `910801e`. Recheck
source bytes, native binary, interpreter and dependencies.
Recreate the pilot's class distribution and fail on drift.
A separate measurement without cold duplicates must first
reverify a successful paired run from the same adapter bytes.
Keep the deliberate refusal, rollback, source fallback, bad
diagnostic, missing step and descendant cleanup controls.

## Evidence on the final adapter

The coordinator and replay instructions
and offline comparison
preserve the real fixture, matcher and validator calls in both
children. Use clean clones and trusted tools on Windows.
Each child has its own Git directory and temporary directory.
Job Objects handle descendants. These checks assume a trusted
machine. The POSIX cleanup test simulates the exited leader.

All 103 cases passed in each arm. The ordered status SHA-256
is `921ce5b0ef8afcb90247d67d29a82f342696f73c2fd64ca20751eb205c02ff41`.
All 117 matcher reports, 58 deltas, 135 receipt calls and
134 payload readbacks matched the declared comparison. One
injected failure exercised rollback. As in the path study,
six first receipts differed in name, payload and readback
hashes. They were required to differ in exactly those fields
and the bytes read back had to match what was written. No
claim of path-independent payload equality for those six.

For the paired run, all 69 guarded responses matched an
independent cold invocation on status and complete output.
Of the 69, 48 used internal checks and 21 triggered the
existing trusted-source fallback. The latter performed both
a fresh fallback and the independent comparison. Total cold
invocations were therefore 90 paired and 21 guarded. Separate
cold verification accounted for 157.034 and 120.176 seconds
in the two shards. These clocks overlap.

## Elapsed time and repeated work

[Retained comparison](../../experiments/results/parallel_shadow.json).
The separate preparation took about 9.35 seconds. The next
column includes the coordinator checks and comparison. The
worker clock starts at launch and stops at last exit. Child
CPU and logical I/O exclude descendant processes. The two
process peaks need not have occurred at the same instant.

| Method | Through comparison, s | Worker interval, s | Child CPU, s | Worker peaks, MiB |
|---|---:|---:|---:|---:|
| Paired | 578.962 | 569.778 | 376.859 | 599.7 and 554.7 |
| Guarded | 408.397 | 399.296 | 385.891 | 599.3 and 553.6 |

The launch intervals were 42.4% and 41.3% shorter than the
prior 989.021 and 680.137 second serial module observations.
These are different runs with concurrent work and different
startup boundaries. They do not estimate a release duration.
Repeating the complete paired prerequisite plus guarded timing
and preparation took about 997 seconds including external
process launch. The separate gate still ran ordinary discovery.

Both runs made **15,319 native requests**, versus 7,690 serial,
using two independent caches. The 63-test worker made 7,658
and the 40-test worker 7,661. There were 114 parses and 3,108
reuses. The two children together counted about 71.2 GB of
logical reads and 11.1 GB of logical writes per run. No device
wear or reduction in physical writes was measured. Each new
adapter run checks the recorded operation counts from the
pilot by worker and the other profiling counts in aggregate.

The two guarded workers took 389.60 and 290.89 s in the tests.
The longer one spent 95.78 s on writer digests and 31.29 s
on fixture digests. Next assign whole classes using measured
time in addition to delta count and compare the maximum load.
Retain the exact cold and refusal controls. Before considering
any gate change, repeat on the actual release revision in both
orders, reconcile the six path-specific differences and measure
all remaining modules through public asset verification.
