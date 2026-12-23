# 0128. Give the reader an external signal at every unknown word

Status: tested offline and withheld

[0126](0126-speech-authority.md) found a loss of polarity before
speech classification. Compare paired lessons with and without a
signed feature under the [registered protocol](../../experiments/owner_replay/LEXICAL.md).
Keep the same Rust ABI, exact state and training vocabulary across cells.
The table stays external to the weights. A word's direction is a feature
available to a model, never permission to write a fact.

Before commissioning the new writer, split the 16 quartets equally
between first-person changes in case (I/me) and matched word bags
where two subject positions can exchange names without changing
case. Balance properties in both. A string-length or bag-only reader
cannot distinguish a positive from an identical negative input. Measure
the optimistic upper bound that credits every separable quartet, and
also evaluate a fixed bag classifier trained only on the same lessons.
Keep dictionary misses and mistakes. Report overlaps with supervision,
including the older text and generator wrappers. Apply the same
comparison to the unguarded act and the complete guarded conversation.

After capture, before grading, diagnose two further ceilings separately
from real decisions. First supply the correct sign at the one annotated
word, leaving all other tokens unchanged. Then supply just the correct
opening vote to the original guarded path. Expect both to improve,
and expect residual losses even with each answer supplied. These are
privileged interventions. Neither is an eligible benchmark method.

## Results

All [18 fits](../READER-STATUS.md) rebuilt byte for byte. Each has
9,545 parameters and took 9.61–11.57 seconds with six one-thread
training jobs in parallel. The existing external table occupies
1,439,593 bytes and was built with MiniLM and eight anchor pairs.
No encoder runs in Chat. Only its signed direction at otherwise
unknown words changes in this experiment. Even positive scores
on irrelevant nouns or names can affect the learned classifier.

The [new writer](../../experiments/results/lexical_fresh.json)
contributed 16 claims with four shuffled statements each. The same
author supplied a separate key, inspected after capture. An independent
review checked the roles. Hashes protect those judgments. Structural
validation alone cannot tell who endorsed a sentence. Of 32 verbs
outside the anchors and common index, one, “bought”, occurred in a
purchase context in older training. The table covered all 32 and gave
25 the intended sign. The labels treat endorsement as acceptance
for this conversation, even for verbs such as “believed”.

| Training and lookup | Isolated quartets /16 | Exact through Chat /16 | Positive answers /16 | Unconfirmed numbers /48 |
|---|---:|---:|---:|---:|
| Restored | 0 | 0 | 2 | 4 |
| Sparse | 0 | 0 | 12 | 34 |
| Basic | 0 | 0 | 4 | 6 |
| Noise | 1 | 1 | 3 | 3 |
| Signed | 1 | 1 | 4 | 6 |
| Paired, absent | 0 | 0 | 4 | 6 |
| Paired, shuffled | 2 | 2 | 6 | 11 |
| **Paired, signed** | **2** | **2** | **7** | **12** |
| Remove at inference | 0 | 0 | 1 | 1 |
| Shuffle at inference | 0 | 0 | 3 | 8 |
| Unordered ridge | 1 | 1 | 6 | 9 |

The selected reader missed the predicted eight and tied shuffled
training. Each positive answer had exact evidence. Nine positives
were unscored and 14 unconfirmed statements entered memory. Twelve
of those elicited numbers. One exact quartet requires the right
amount, property, owner, container, item and quotation, and no
write or number for any other branch. Warm median was 0.356 ms
per two-turn script. The three independent fits completed 2, 3
and 2 quartets.

Token length could separate zero quartets, character length at
most six, signed bags five and ordered signed inputs nine. These
are optimistic limits without a requirement to learn a classifier.
The trained ridge control received a separate untimed Chat replay
after capture. It used the same examples with one rendering per
seed. No selected-reader success survived the eight reversals with
identical bags. Supplying the true predicate sign helped isolated
votes from two to five but left all eight failures. Supplying the
correct vote yielded **16/16** supported quartets, falsifying the
expected residual loss. This test isolates an admission problem.

On the opened [verbs](../../experiments/results/lexical_verbs.json),
[openings](../../experiments/results/lexical_opening.json) and
[items](../../experiments/results/lexical_items.json) the selected
arm got 74, 20 and 82 right, 36 wrong and 172 unscored in total.
One rejected proposal entered memory. On [32 older pairs](../../experiments/results/lexical_speech.json)
the isolated vote passed 12, attempts 13 and writes 13. The first
missed the target of 13. Seven unconfirmed writes met the ceiling.
[Retention](../../experiments/results/lexical_retention.json)
preserved all 1,750 public outputs but gave three numbers for a
removed source out of 64 targeted questions. No promotion.

## Reproduction

Use the offline [reader prerequisites](../READER-STATUS.md), approved
Rust library, pinned dictionary and restored speech and item fits.
Train once per name in `lexical_fit.METHODS` with
`python -B -m experiments.owner_replay.lexical_fit NAME experiments/results/lexical/NAME`
in absent directories. The loader verifies every receipt and payload.
Run `python -B -m experiments.owner_replay.lexical_sessions MODE`
for `verbs`, `opening`, `items`, `speech`, `retention` and `fresh`.
Redirect the last JSON to a scratch file and pass its path to
`python -B -m experiments.owner_replay.lexical_score FILE`.
Compare content excluding timing. These experiments use the same
Chat interface without per-task routing or a reference LLM run.
