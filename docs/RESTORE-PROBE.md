# What does restoring unchanged files cost?

## Predictions before the probe

The [writer](../scripts/write_stage.py) calls `_restore_snapshot`
both to populate a new directory for verification and to restore
the original data files on rollback. In the new-corpus case,
rollback removes the new file first. Every earlier file can still
have exactly the right bytes. The [earlier timing](WRITER-PROFILE.md)
covered staging a candidate. It did not exercise either restore.

Use the repository's `data/` at `7ebe5be` as read-only
input. The preliminary inventory found 54 files totaling 54,481,285
bytes on Windows. Run the ordinary helper and a variant that reads
existing files in full and passes only changed or missing files to
the same helper. Use separate temporary trees and two rounds, with
each method first once. Each tree starts empty. Restore again with
every file present, then change one byte without changing file size
or modification time and delete a different file. Choose the two
smallest nonempty files in different directories, breaking ties by
relative path. Compare the entire resulting file map and the
writer's working-tree digest at every step.

1. In an empty tree both methods will write every file. The
   selective method will save no payload and take at least as long
   in the median. Empty means an empty destination, with no
   assumption about operating system caches.
2. On an unchanged tree expect zero writes and a full read for
   the selective method. With damage expect exactly two writes.
   Expect lower median elapsed time in both populated conditions.
   A method that merely skips existing files must miss the edit.
3. Both methods should leave an unrelated extra file in place.
   The independent comparison must catch it. Refuse unsafe paths
   before either method runs. Inject read and write failures on
   synthetic inputs. Expect different behavior on an equal file
   that cannot be written and a changed file that cannot be read.
   On Windows also try a real read-only attribute in a temporary
   directory. Expect the ordinary writer to fail on an unchanged
   read-only file and both writers to fail on a changed one.

Count successful logical file payloads, separately for reads and
writes within the restore. Time both helpers with the same counting
and path checks. Exclude setup, preparation, readback, digest checks
and cleanup. This is a helper comparison. No prediction about
physical storage traffic, complete WRITE time or release policy.

## Results

**Equal final bytes did not imply equal failure behavior.** On
Windows the ordinary helper raised `PermissionError` on a read-only
file whose content was already correct. The selective helper
succeeded by leaving it alone. Both raised on a read-only file
that needed changing. This rules out a transparent replacement
under the existing failure contract.

All twelve ordinary and selective restorations in the writable
trees returned exactly the original file map and working-tree
digest. The real source matched again at the end. The [probe](../experiments/restore_probe.py)
ran on Windows with Python 3.13.12. The source and writer were
unchanged between `7ebe5be` and the measurement at `11abd07`.
The digest of the source data tree was
`22091b1f6edce1f5c30780422cf30bc3bbc855042c40e48ff1d1ad5a45980a2c`.

| Destination | Method | Round 1 ms | Round 2 ms | Median ms | Files written | Bytes written | Bytes read |
|---|---|---:|---:|---:|---:|---:|---:|
| Empty | Ordinary | 74.0581 | 52.1215 | 63.090 | 54 | 54,481,285 | 0 |
| Empty | Selective | 56.4049 | 66.3184 | 61.362 | 54 | 54,481,285 | 0 |
| Unchanged | Ordinary | 62.6839 | 63.9329 | 63.308 | 54 | 54,481,285 | 0 |
| Unchanged | Selective | 26.8710 | 26.7583 | 26.815 | 0 | 0 | 54,481,285 |
| Damaged | Ordinary | 61.2432 | 69.9868 | 65.615 | 54 | 54,481,285 | 0 |
| Damaged | Selective | 28.0220 | 27.8214 | 27.922 | 2 | 1,359 | 54,480,316 |

**The empty-tree time prediction missed.** Neither method saved a
write. The faster method switched between rounds. In a rollback
with unchanged earlier files, checking content exchanged 54,481,285
bytes of writes for that many bytes of reads. Median restore time
fell by 36.494 ms. The damage test avoided 54,479,926 written
bytes and saved 37.693 ms in the median. We flipped one bit in
the disposable `closure_worlds/manifest.json` (390 bytes), restored
its timestamp and removed `closure_targets/visual.rt0000.reachable.0.state.json`
(969 bytes). The measurement checks every path and byte count.

The [small tests](../tests/test_restore_probe.py) also confirm that
skipping existing paths leaves the same-size edit in place. Both
helpers leave extra files alone, and the independent comparison
rejects the result. Simulating a read failure stopped the selective
helper before any write. The ordinary helper could still restore
the file. Only a missing file authorizes the selective method to
proceed without reading its existing content.

The experiment restricts destinations to private temporary trees
outside this checkout. It rejects unsafe keys, hard links and
reparse points before calling either helper. The initial synthetic
tests found that Windows `DirEntry.stat()` gave zero links for
regular files. The probe now uses `os.lstat` for the link count.
The checks assume a stable directory during the run. They do not
protect against a concurrent swap or change the writer's policy.

## Reproduce

Run from the repository root. Only the second command copies
the corpus. The tests use tiny synthetic files.

```powershell
python -B -X utf8 -m unittest tests.test_restore_probe -v
python -B -X utf8 experiments/restore_probe.py --measure
```

The second command emits the four runs in execution order.
Counters measure file payloads returned by `read_bytes` and
`write_bytes` during each restore. They omit failed opens and
filesystem metadata. There is no physical disk or wear estimate.
The timer includes the common safety checks and instrumentation.
Two observations per condition, concurrent work and an uncontrolled
file cache preclude a stable speed estimate. Larger edits may
require reading and writing the same large file. The experiment
never ran the application pipeline, looked up a prior pass or
changed the release gate.
