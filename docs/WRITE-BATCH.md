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
