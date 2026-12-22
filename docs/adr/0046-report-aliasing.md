# Can identical reader inputs require different reports?

After opening AH and AI, several reporting verbs appear to lie
outside the fixed vocabulary. Check the representation before
attributing every missed pair to insufficient training. No edits
to training, labels, thresholds or the original study.

Group the 128 paired report turns by their actual token IDs,
suffixes and capitals including padding. Compare the required
output label with both belief and possibility, and all five
positions. Count the best possible turn accuracy of a deterministic
reader restricted to those features, giving each input group
its most common target. This is an optimistic bound on these
examples, never a deployable answer. Compare the coarser target.
Measure overlap with training after masking separately.

Predict at least one incompatible input group and at least four
unavoidable detailed errors. Keeping raw token identities should
remove within-sample collisions, but names and quantities could
just identify particular cases. Also check a narrower diagnostic
that restores token identity outside the five required positions
only. It uses supplied roles and cannot demonstrate inference.
Show examples of conflicting utterances and retain the measured
results even if all encoded groups agree.
