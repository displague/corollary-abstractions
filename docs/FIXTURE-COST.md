# What does one partial-write test copy?

## Prediction before the run, December 20, 2026

The isolated
[receipt writer test](../tests/test_write_stage.py)
should need zero files from its disposable repository. Preserve both
class-level working-tree digest checks. Measure three executions with
ordinary setup and three with first-access setup. Alternate which goes
first across rounds. Record wall seconds and logical files and bytes
copied from each fixture tree. A separate control must construct a full
copy, prove the target is private, change the sandbox copy and verify
the original is unchanged. Any failed, skipped or absent test, missed
integrity check or shared backing file invalidates the experiment.

This is a probe of one test. The
[release gate](../reports/test_gate_v026/runs.md) stays in force.

## Result

**The zero-copy prediction held for this method.** The six executions
of `AcceptedCandidateTests.test_receipt_writer_retries_partial_os_writes`
passed. Each still exercised the patched partial writer and checked
the reassembled receipt. The method never requested its disposable
repository. The class checks still read the real working tree.

| Setup | Round 1 (s) | Round 2 (s) | Round 3 (s) | Median (s) | Files copied per run | Logical bytes per run |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary | 9.268708 | 0.614736 | 0.632471 | 0.632471 | 326 | 60,426,429 |
| First access | 0.366299 | 0.382956 | 0.349399 | 0.366299 | 0 | 0 |

The forced seventh run took 0.709152 s. Its counts matched all three
ordinary runs for each tree.

| Source | Files | Logical bytes |
|---|---:|---:|
| scripts | 196 | 5,683,594 |
| data | 54 | 54,481,285 |
| prover | 70 | 219,764 |
| schema | 6 | 41,786 |

The forced run accessed the deferred fixture, checked that its schema
file resolved inside the temporary repository, had one hard link and
differed in file identity from the source, then compared their bytes.
It overwrote only the temporary file, read the new bytes back and
confirmed the original bytes had stayed intact. All seven runs also
passed the original class-level digest comparison.

## Reproduction and limits

Run `python -B experiments/fixture_cost.py` at the repository root.
The [standalone probe](../experiments/fixture_cost.py) prints JSON
and makes no changes to test discovery or the release suite. The
recorded run used Windows, Python 3.13.12 and the WRITE test and input
trees at `01083c5`. Line endings and local fixture inputs affect sizes.

- Each timing covers one fresh unittest suite in the same process,
  including the real class setup and teardown, test, cleanup and
  instrumentation. The ordinary setup ran first in rounds 1 and 3.
  The first ordinary run took much longer than either repeat. The
  cause is unknown. No samples were removed.
- Only the test module's fixture copies are counted. A wrapper passes
  a counting function to `copytree` that performs the usual `copy2`
  and checks the resulting file. This includes the native Windows
  path that can bypass `shutil.copyfile`. Counting adds overhead.
  Logical bytes exclude subsequently generated artifacts, metadata,
  digest reads and cleanup. Disk traffic and cache effects are unknown.
- The shadow subclass defers only construction of the existing
  `MiniRepo` and registration of its cleanup. It inherits the real
  partial-write method and both class checks. The probe requires
  exactly two calls to the original working-tree digest per suite.
  The modified sandbox was private and disposable. No writer shared
  a mutable fixture.
- Other tests may depend on a complete working copy. The full suite
  amortizes class setup over many methods and includes unrelated
  workloads. These timings support no estimate of a whole release,
  a minute target or the cost of changing the production suite.
