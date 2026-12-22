# Learning a single sentence

Before fitting or viewing either population, I expect the words arm to beat
shape on the difference between a capacity and another count. I expect the
addresses to transfer better than the statement intent. Novel ways of
expressing nonlimits and invalid replies are the likely misses. These are
forecasts. The training report has no evaluation scores.

Each draw pairs two statements with the same owner, nouns, number, casing
policy, introductory material and punctuation. With probability 0.5
the generator selects a short contrast. Twelve of thirteen templates
match after masking. Across both branches 1,713 of 3,600 pairs give
identical shape inputs and require different labels. The other branch mixes new
examples and the older `train_owners.clause` patterns. Questions include
`train_owners.question` and new examples with and without an owner. Replies
and unrelated sentences have their own supervision. Sampling with replacement
preserves the frequency of short replies. Count collisions of encoded inputs
with opposing statement labels on these training draws only.

Both arms use the same 24-unit bidirectional GRU, five intent scores and
four pointers with a null position. Words has an anonymous token for all
training names and nouns, and drops a fraction of other lexical cues during
training. Shape masks every alphabetic identity. Both retain case, final s,
punctuation and a single token for any decimal. Only the final copy step
gets the original spelling and count. Each call sees one sentence.

Run `../../.venv/Scripts/python.exe -B -m experiments.owner_choice.learn`
from this worktree with an empty output directory and no existing training
report. Fit eight epochs on one CPU thread for each of seeds 11, 23 and 47
without model selection. This mixes older and new training examples.
The older-language-only forecast in ADR 0094 remains untested.
The report records SHA-256 digests of sources,
ordered supervision and checkpoints. Reproducibility of serialized weights
is scoped to the training environment. The source pins describe
the original training bytes (LF for `learn.py`, CRLF for
`train_owners.py`). For scoring verify committed sources after
restoring just those line endings. Verify each checkpoint byte for byte.
