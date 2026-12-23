# ADR 0164 — Separate shared unittest fixtures from test cases

## Prediction registered before measurement, 2026-12-23

At e4c7bf1, [the existing timer](../../scripts/time_tests.py) records
startTest through stopTest and a shared remainder. A class fixture,
a module cleanup and time in the runner can all increase that remainder.
[ADR 0159](0159-suite-cost.md) found 134.77 seconds outside test cases
in the candidate analogy run. That observation cannot assign those
seconds to one fixture.

Keep discovery, the release gate and the existing timing receipts intact.
Use a separate diagnostic runner. On tests.test_asking_lessons, predict
the same four ordered passes in a fresh ordinary process and a profiled
process, with a measurable class setup (more than 1 ms) preparing 1,440
examples. Expect no module setup. Record both walls without inferring
a speedup or a stable overhead rate from two sequential runs.

Use a synthetic clock to place known costs in fixtures, cleanups, cases
and unallocated runner work. A control measuring cases alone must leave
the shared costs unattributed. Verify that failed and skipped fixtures
preserve their outcomes and cleanup behavior without fabricating case
times. Verify module transitions do not count teardown twice.

## Decision and measurement boundary

The [opt-in profiler](../../experiments/fixture_profile.py) uses a private
loader and delegates fixture dispatch to unittest. The suite labels each
phase. CPython's private _setupStdout and _restoreStdout callbacks bracket
the actual work even when buffering is off. This avoids counting the
previous module's teardown again inside the next module's setup. The
runner never replaces a tested function or a global unittest binding.

- Each case spans the per-test setup, method, teardown, cleanups and
  result handling inside startTest and stopTest. A rebuild invoked by
  a method stays in that case. There is no timer inside the method.
- Shared setup includes any immediate cleanup after failure or skip.
  Shared teardown includes normal cleanup. Even an inherited empty
  class hook or an empty module cleanup dispatch can cost a few ticks.
  These intervals include framework work within those boundaries.
- Runner wall equals case time plus shared fixture time plus unallocated
  time, in integer nanoseconds. Unallocated time includes transitions,
  recording and runner reporting. Some instrumentation also executes
  inside the intervals. Loading and import have their own clock. Process
  startup, revision lookup and JSON writing fall outside both clocks.
- The ordinary option uses the stock suite and the same event log.
  Compare the ordered started IDs and outcomes, including skip reasons,
  repeated IDs, failed subtests and fixture errors. A failed fixture can
  produce a result without starting a test. Successful subtests are
  represented by the parent outcome. Tracebacks stay on stderr.

## Observations

[Both runs](../../experiments/results/fixture_cost.json) used CPython
3.13.12 at base e4c7bf1 with the additive driver present locally. The
driver hash covers UTF-8 source with LF endings. The base revision
identifies the checkout before adding the probe. This diagnostic does
not certify clean sources or a complete environment.

| Clock in milliseconds | Ordinary | Profiled |
|---|---:|---:|
| Load | 6.0481 | 6.3268 |
| Runner wall | 40.4414 | 39.9503 |
| Four cases | — | 24.8241 |
| Class setup | — | 14.9468 |
| Class teardown | — | 0.0016 |
| Module teardown | — | 0.0016 |
| Unallocated | — | 0.1762 |

Both runs produced the same four ordered passes as direct unittest.
Class setup exceeded the 1 ms prediction and there was no module setup.
The 15.1262 ms outside cases comprised 14.9500 ms of shared fixtures
and 0.1762 ms left unallocated. The profiled wall was 0.4911 ms shorter
in this pair. One ordinary run followed by one profiled run on a shared
host cannot separate timer overhead from run-to-run variability. A
preliminary smoke run also passed four cases in 40.5406 ms of runner
wall. No coverage or speed claim follows for other modules.

All five [focused checks](../../tests/test_fixture_profile.py) passed.
On a controlled clock, the case-only control left 116 ticks unexplained.
The profiler assigned 82 to shared fixtures and 34 to unallocated work.
The two modules' teardown and setup stayed disjoint. Failed and skipped
setup ran registered cleanup with zero started cases. Both teardown and
cleanup errors survived, as did duplicate IDs and expected failures.
Targeted discovery passed all five checks. A missing named module exited
1 with a loader error and an empty discovery pattern exited 5.

## Reproduction

Run at the worktree root using the project interpreter. The recorded
pair contains the two JSON outputs under ordinary and profile, in that
order. Use --json with a fresh path outside the checkout for modules
that print to stdout. Review skip reasons and IDs before sharing logs.

```powershell
$py = "../../.venv/Scripts/python.exe"
& $py -B -X utf8 -m unittest tests.test_fixture_profile -v
& $py -B -X utf8 -m unittest tests.test_asking_lessons -v
& $py -B -X utf8 -m experiments.fixture_profile --ordinary tests.test_asking_lessons
& $py -B -X utf8 -m experiments.fixture_profile tests.test_asking_lessons
& $py -B -X utf8 -m experiments.fixture_profile --discover tests --pattern test_fixture_profile.py
```

Only serial standard unittest suites are in scope. Check the controlled
tests on a new interpreter before relying on private callback boundaries.
Custom suite dispatch and concurrent execution are unsupported. Full
discovery was not run. For a future dedicated diagnostic run, omit the
pattern from the last command and retain a separate JSON file. Keep
the ordinary release gate and publication checks unchanged.

## Follow-up on a slow module

The [ordinary algorithm under this profiler](../../experiments/results/fixture_analogy.json)
ran in a separate checkout at e4c7bf1 with the same driver digest.
All 45 test IDs in order and their outcomes match
[the prior run](../../experiments/results/suite_cost_ordinary.json)
after removing the named loader's `tests.` prefix. The earlier
measurement was at 526b981 with sampling instrumentation. The
tracked paths pinned in ADR 0159 did not change between revisions.
Concurrent reader work shared the host. This is an attribution
check and does not compare speeds between revisions.

| Scope | Seconds |
|---|---:|
| Loader outside runner | 0.071 |
| Runner wall | 376.911 |
| Shared fixtures | 160.380 |
| All test cases | 216.530 |
| Unallocated | 0.000791 |

`ControlTests.setUpClass` accounted for 160.379979 s. Regenerating
split files took 62.321 s, checking generator determinism 61.960 s,
and checking the specialization ledger 61.356 s. The setup and
three cases represent 91.8% of runner wall. The blind control
poisoning test took another 30.219 s.

Reproduce with `python -B -X utf8 -m experiments.fixture_profile tests.test_corpus_analogy_split`.
Next profile the common corpus construction function inside each
of the four expensive paths. Keep the independent regeneration
and poisoning checks. A cache that makes two builds identical by
construction would invalidate the determinism check.
