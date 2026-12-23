# 0130. Recheck the frozen category reader against the whole conversation

Status: diagnostic

Reproduce [0088](0088-counted-classes.md) before changing any weights.
Use the [registered loss audit](../../experiments/COUNT-COVERAGE.md)
to distinguish the decision to answer, proposed items and external
evidence. Keep the same decoder even where it treats an indefinite
article as a count. Keep earlier corrections and receipt trials
separate from this inventory-only experiment.

## The first failure came before lookup

All six earlier readers reproduced their [original scores](../../experiments/results/inventory_trial.json).
On the opened 250 public questions, one stopped at usability and
72 failed decoding. Of 177 unanimous proposals, four had unknown
items. The other 173 gave 171 correct answers and two errors.
Adding every count got more right (204) and more wrong (46).

In the [loss audit](../../experiments/results/inventory_loss.json),
twelve of the twenty independent questions stopped first at
usability and eight at decoding. Bypassing usability rescued
**zero**. Handing the reader the noun phrases and targets gave
seven correct and three complete pairs. Giving it just the heads
gave ten correct, four complete pairs, three errors and seven
unknown categories. The predictions about the decoder and heads
held. The labels here are privileged diagnostics. A head can lose
essential information, including an exclusion or a modifier.

With the original three word fits in the ordinary offline session,
all 173 newly scored public answers came from previously unanswered
questions. Correct rose from 517 to 688 of 1,750, wrong from 81
to 83 and unscored fell from 1,152 to 979, as predicted. All
sixteen scripts stayed identical, including five incomplete ones.
On the independent set, both routes gave 18 on the negated list
through an existing multiplier. The separate arithmetic control
received no number. No changes enter plain Chat.

Run `python -B experiments/inventory_loss.py` with the six
[original weights and noun index](0088-counted-classes.md) and
the [public files](../RELEASE-v0.28.0.md) installed. Compare
outcomes, fallback changes and digests separately from timings.
See [native execution](0131-inventory-native.md) and
[the context intervention](0132-inventory-context.md).
