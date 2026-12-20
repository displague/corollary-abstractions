# How much of the v0.26 release gate can we replay quickly?

## Registered before timing

The current [release procedure](../.claude/skills/release/SKILL.md) still
requires the complete suite on the frozen tip. No experiment here can
authorize a release, reuse a pass, or change that procedure.

Use the [retained v0.26 evidence](../reports/test_gate_v026/runs.md).
On the **same** clean `03f4ef0` checkout as run 3, project its 3,322
individual outcomes onto two disjoint groups. Require identical ordered IDs,
outcomes and skip reasons per group. A missing, additional, duplicate,
failed or differently skipped check invalidates agreement.

- Keep the archive tests, timing checks, census filename guard, citation
  check and historical Git check in one process. Include the seven
  algorithm-ingest tests as a control for preserving a genuine skip.
  Predict 25 tests with one skip.
- Keep the five natural-language and scaling modules together. Predict
  41 passes. Across both groups predict 65 passes and one skip, leaving
  3,256 original tests unexecuted.

Compare one serial interpreter, two simultaneous interpreters (one per
group), and the smaller first group alone. Use three trials each, rotating
their order. Include startup and imports. Predict the smaller group finishes
first. Expect two workers to help only if overlapping the Git checks with
the reader import offsets extra interpreter cost. Register a speedup only
if the two-worker median is lower. These are observations on one machine
without cache eviction. No fresh full run or upload.

For both earlier failures, project the historical outcomes onto each group.
Predict the archive/Git sequence catches both broken Git runs and the census
guard catches the earlier filename collision. Expect a reader-only control
to miss both. Plant invalidations for source, seed, matcher, proof, tests,
history, archive, configuration, runtime, environment and missing inputs.
Known documentation, reader and weight changes may suggest a first check
only. Unknown or incomplete evidence must route to full verification.
Force an unselected failure and require the comparison to flag it.

## What the replay found

**Two workers saved 2.169 seconds on these 66 tests.** The median fell
25.7%. Dropping all 41 reader checks then saved just 0.155 seconds
relative to running both groups together. Keep both for early feedback.
They still leave 98% of the full suite untested.

| Mode | Executed / skipped | Omitted | Wall seconds, all three trials | Median | Worst | Median worker CPU seconds |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| One interpreter | 66 / 1 | 3,256 | 9.019, 8.433, 8.156 | 8.433 | 9.019 | 3.531 |
| Two interpreters | 66 / 1 | 3,256 | 6.330, 6.264, 6.172 | 6.264 | 6.330 | 3.812 |
| Archive, Git and census group | 25 / 1 | 3,297 | 6.080, 6.109, 6.123 | 6.109 | 6.123 | 1.938 |

All nine trials matched the retained IDs and outcomes, including the
skip for missing optional algorithm sources. The [compact measurements](../experiments/results/release_shadow_v026.json)
give per-module timing and the exact hashes for the compared subsets.
The serial history check alone took a median 4.194 seconds. Each trial
recorded 149 subprocess launches via Python's audit hook. CPU time sums
the test interpreters and excludes their children. The largest observed
worker peak working sets were 752.2 MiB serial, 298.3 and 524.2 MiB
parallel, and 298.2 MiB focused. Separate worker peaks need not coincide.

Wall time includes starting interpreters, importing modules, running
fixtures, executing tests, collecting responses and waiting for workers.
Per-module columns separate loading, timed test methods (including their
setup and teardown), and the remaining fixture and runner time.
Processing retained streams and checking the checkout before and after
every trial brought the nine-trial measurement to 64.636 seconds.
Three observations give little information about the tail. No claim about
the full suite, a cold machine, or time through publication follows.

## Could these groups have caught the two incidents?

**The 41 reader tests passed in both broken runs.** On those same logs
the other 25 tests exposed both incidents. A historical projection cannot
recreate the broken environment or prove the smaller run would induce it.
These groups were chosen with the incidents already known.

| Retained tip | Census failures visible | Git errors visible | Other method errors omitted | Setup errors omitted | IDs absent versus run 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `476670d` | 1 | 4 | 5 | 7 | 124 |
| `f3b13e4` | 0 | 4 | 5 | 7 | 124 |
| `03f4ef0` | 0 | 0 | 0 | 0 | 0 |

Each failed run reported 16 skips across nine methods. Eight skip events
came from subtests of one method. The green reference had five skipped
methods. This difference matters when checking a proposed reduction in
work. Count setup errors separately from methods that actually ran.

## How the experiment refuses incomplete evidence

The [impact model](../experiments/release_shadow.py) takes a list of
changed paths and **simulated** before and after dependency fingerprints.
It suggests the 25 checks first for three named documentation files, and
all 66 first for seven reader sources or either default checkpoint.
Every other path, a mixed edit, a dirty tree, or a changed, extra or
missing dependency requires full verification. The prototype cannot
establish that a caller supplied every dependency. It has no pass cache.
Neither a documentation check nor a weight check here replaces disclosure
scans, complete asset verification or fresh-clone demonstrations.

The [controls](../tests/test_release_shadow.py) force 13 path invalidations,
including writer, seed, schema, matcher, proof, selection code and test changes.
Each one also blocks a proposed documentation shortcut in a mixed edit.
All nine context fields were changed and dropped individually. A planted
failure outside the selected group left its local result unchanged.
Comparing the full outcomes exposed it and required full verification.
This last control demonstrates exactly why the omitted tests still matter.

## Reproduce

The portable checks need only the committed files.

```sh
python -m unittest discover -s tests -p test_release_shadow.py -v
```

For a fresh private comparison, use a clean full-history checkout at
`03f4ef0f2a555053e352420d708a0c9227f7606d` with the pinned WordNet
archive and both default v2 checkpoints. Use the release Python and
PyTorch environment. Run the [measurement driver](../experiments/release_shadow_replay.py)
from the newer checkout containing this experiment. Set `RECEIPTS` to the
parent of the three retained `v026-run-<short-tip>` folders, each with
`done.json`, `suite.out` and `suite.err`. Set `TREE` to the run 3 checkout
and `OUT` to a new JSON path outside that checkout.

```sh
python -B -X utf8 experiments/release_shadow_replay.py --receipts "$RECEIPTS" --tree "$TREE" --out "$OUT"
```

The driver checks all six stream lengths and hashes against the published
receipt and reconstructs all 122 per-module digests. It compares each
worker's exact ordered outcomes, then the union against the matching
projection. The subset digest uses the reference order and compact UTF-8
JSON of `[id, status]` pairs with Python's default ASCII escaping.
Workers use separate Python processes sharing the clean checkout.
Only these inspected groups were run together. A dirty checkout, wrong
tip, missing pin, timeout or outcome mismatch aborts the experiment.
No command here launches full discovery, publishes anything or issues
a release verdict.
