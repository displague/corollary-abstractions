# 0154. Can a release candidate account for every post-freeze fit?

## Prediction before reconciling the files

The [inventory](../READER-STATUS.md) reports 277 post-freeze
checkpoints in 25 sets totaling 19,068,240 bytes. The current
[reader check](../../experiments/check_reader_assets.py)
verifies the first 21. Check the complete inventory against
committed training evidence before trying to package it. Keep
the 57 published v0.28 files and earlier dependencies separate.

Predict that both checkouts can reproduce the same complete
path, size and SHA-256 manifest without loading Torch, reading
any model as code, retraining or downloading. Expect under ten
seconds each on this host. Inspect legacy and replacement paths
separately. Equal bytes at distinct semantic paths need explicit
accounting. Reject missing files, unknown members within a set,
a changed byte, unmatched ledger entries, aliasing and stale
training records. Do not bless a file merely because both
checkouts have it. No tag, asset upload or change of gate.

## Follow-up before archive creation

The receipt comparison found 277 paths but 274 distinct hashes.
The three unlinked fits have equal bytes at matching seeds 17,
29 and 43 under `observations` and `observations-controlled`.
Keep both documented experiment paths. Build a local candidate
ZIP from each checkout in sorted path order with fixed metadata.
Predict byte-identical archives on this machine and that a fresh
read can verify every entry using just the training ledgers.
Check corruption, missing and extra paths, duplicate members
and existing output rejection. No model deserialization.

## Result

Both trees matched the documented **277 files, 19,068,240
bytes**. There are 274 distinct file digests. Three unlinked
fits have equal bytes at corresponding paths in the two
[observation experiments](../../experiments/OBSERVATIONS.md).
The verifier retains all six names, rejects a different sharing
pattern and checks for hard links. Three existing pins cover
the first 21 files. A digest over 47 further named, LF-normalized
training receipts binds the other 256. The six owner-choice
files lack individual size fields. They have per-file hashes
and count toward the size check.

The scope is the 25 sets in the [reader inventory](../READER-STATUS.md),
spread over 32 top-level directories. The legacy observation set
comes from `observation_fit.json` and the controlled set from
`observation_corrected.json`. The latter lives in
`observations-controlled`. An intermediate directory named
`observations-corrected` has different bytes. It is outside the
declared roster, as are older dependencies, external archives,
encoders and other unregistered directories. Enumerate only the
verified paths when packaging.

### Reproduce on an installed checkout

```powershell
python -B -S -m experiments.check_assembled_assets
python -B -S -m experiments.check_assembled_assets --manifest
python -B -S -m experiments.check_assembled_assets --build ../postfreeze.zip
python -B -S -m experiments.check_assembled_assets --check-zip ../postfreeze.zip
python -B -S -m unittest tests.test_assembled_assets tests.test_reader_assets
```

The output must be absent for a build. An interruption can
leave an incomplete ZIP. Use a new name for a retry.
The verifier reads archive members without extraction.
It needs the pinned training receipts and no installed models.
`--results` accepts the directory containing those receipts.

| Check on this Windows host | Development | Main |
|---|---:|---:|
| Verify installed files, seconds inside Python | 0.061 | 0.837 |
| Build and read back, seconds including startup | 0.810 | 0.795 |

The first two lookups ran in the same interpreter. Caches and
filesystem contention can vary. Both archives were 16,571,125 bytes.
A third checkout without any installed weights verified a bundle
from the same ledgers. These are local preflights. They establish
neither download integrity after publication nor release eligibility.

| Evidence | SHA-256 |
|---|---|
| Ordered manifest | `9a741ae5f6397580fce5d31a5b595e5e05f9be61d4d4b735a72ed24e806dc0c9` |
| Local ZIP | `683ea809a9efe93578905c38c5126dd44fd3092274ea6e713bab28fed0a7a419` |

The [tests](../../tests/test_assembled_assets.py) reconstruct the
manifest without local models, then exercise small real files for
changed bytes, aliases, missing and extra paths, duplicate and
linked members, truncated names, overwrite refusal and offline
archive readback.
