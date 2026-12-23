# Does checking the same Torch prediction twice slow startup?

## Prediction before profiling

The [standalone item reader](ITEM_COST.md) spent 354–358 ms
qualifying two three-seed panels after loading. Each fit checks
scores against Torch, then each panel recomputes its Torch
decisions over the same probes. I expect the repeated forwards
alone to account for at least 30% of qualification. I predict
that reusing only the identical Torch outputs in one combined
pass will cut median qualification by at least 25% and median
post-import setup by at least 10%. No warm speedup predicted.
Report misses as well as hits.

## Checks and measurement

Use the existing separate qualification calls as control. Profile
the stages and count actual Torch calls separately from the timed
runs. Compare three fresh processes per arm, alternating order,
on a single CPU thread with the same approved Rust library and
six frozen fits. OS file caches may be warm. Separate load,
qualification, remaining setup, first complete session, warm
median and p95, resets and total process wall time including
imports and an audit pass. Use the monotonic performance counter.

Require the same individual score comparisons, masks, guarded
decisions, native calls and retries on every probe. Reuse no
native result and no fallback. Match exact inputs within each
fit and check weight bytes. A changed fit must never benefit
from an earlier comparison. Check mutation, rejected output,
near ties, repeated invocations and incompatible inputs. No
approval or probe result may be persisted for reuse. Reproduce
all 128 timed transcripts and independently traced histories
against the frozen item report in each process. These are
startup measurements on previously opened conversations.

## Result

All three predictions held. [Six fresh workers](../results/qualify_cost.json)
reproduced the original transcripts and ordered source histories.
The table reports the median of three measurements per column
in milliseconds. Each warm statistic excludes the first of 128
four-turn sessions. The launch clock starts in the parent before
creating the worker. Setup starts after imports and prompt loading.

| Interval | Separate checks | Combined checks |
|---|---:|---:|
| Qualify six fits and two panels | 362.41 | 240.50 |
| Entire setup after imports | 616.74 | 491.86 |
| Process launch through first session | 2,272.80 | 2,170.09 |
| First session alone | 2.568 | 2.576 |
| Warm median | 0.558 | 0.558 |
| Warm p95 | 0.802 | 0.804 |
| Median reset | 0.509 | 0.507 |
| Launch through all sessions, trace replay and exit | 2,788.37 | 2,695.55 |

Qualification fell 33.6% and post-import setup fell 20.2%.
Including imports, launch through the first complete session fell
4.5%. There is no visible warm gain.
These small samples describe this host with shared OS caches.

In a separate control profile, individual checks took 197.41 ms,
including 141.27 ms in 204 Torch forwards and 19.95 ms in 408
native score calls. Panel checks took 157.89 ms, including 138.11 ms
repeating those 204 forwards, **38.9% of 355.31 ms** overall.
The combined profile spent 12.93 ms saving outputs and 8.97 ms
validating and consuming them. Both paths reread approvals ten
times and ran the same 68 native votes across 72 probes, which
include two out-of-range inputs per panel. No mask or decision
changed. None of the timed 384 judgment and 200 item calls per
worker retried.

## What can be reused

`observer_vote.qualify_fits` consumes the checked Torch outputs
in probe order for each frozen fit, including repeated inputs.
The comparison still encodes with the original vocabulary,
checks IDs and both flag columns and runs the usual Python vote.
It compares every serialized input passed to the Rust vote with
the inputs checked for each fit. This catches a dictionary that
changes its answer for only the native call. It rejects forward
hooks, overridden layers or changes to the frozen state, and
checks parameter bytes against both native copies. Only the
independent expected vote uses saved tensors. Individual and
whole-panel retries always call the live Torch reference.
No queue reaches the returned panels. The
separate calls remain available and recompute all scores.

Synthetic checks cover a changed unknown-word lookup, changed
flags, incomplete probes, mutation, masks, hidden score drift
and retries on a third-voter near tie. A separate local check
with `reverse_cost.rejection` on the observer word and shape
arms and both item-study panels also rejected invalid input and
retried the full panel on an exact tie and two invalid third fits.

From the repository root with the same approved release library,
offline dictionary and six item-study checkpoints, run
`python -B -m experiments.owner_replay.qualify_cost` to print the
report. The two diagnostic workers use Python 3.12+ code monitoring
to time the unchanged Torch forward method. This run used Python
3.13.12. The workers set OMP, MKL and Torch to one CPU thread.
`python -B -m unittest tests.test_qualification_reuse` exercises
the synthetic controls and checks the saved evidence.
