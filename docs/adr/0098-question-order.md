# 0098. Can the reader use an anonymous link to the question?

## Before fitting

[The public contrast audit](0097-question-families.md) found a hard
information loss. Simply giving each new token an address can repair
that loss in principle. Here we test whether the training signal is
enough to learn which mentions to select and in what order.

Freeze nine fits of [the expanded reader](../../experiments/train_addresses.py)
at seeds 11, 23, 47, using exactly the training sequence, dropout,
optimization and vocabulary of the previous word arm. Two channels
add 320 zero-initialized coefficients. The zero control leaves both
channels empty. The statement control orders shared token types by
the first and last times they occur in the statement. The query arm
uses their order in the question. Both broadcast these two ranks
back to every occurrence in the statement. No values, closed list
of names, verb rules or public supervision enter the model.

Predict that query order distinguishes all 35 previously lost
direction pairs at the actual tensor boundary. Expect more fully
correct raw direction pairs than either control in at least two of
three matched seeds. Expect no consistent improvement in total
SVAMP accuracy. Report every seed, all 1,000 answers, 755 uniquely
bound programs, 117 complete groups, and the count-constrained
diagnostic separately. These public questions are open development
data.

## Fixed-magnitude challenge

An independent agent wrote [24 signed contrasts](../../experiments/direction_pairs.json)
and another derived all 24 keys blind from the projected questions.
The normalized LF SHA-256 is
`739e58680b6417287725ba0befe6c2e3f0d4fdfe8a943b4ed43b51c5dd048732`.
The model developer has not read the texts. The first 12 stories
have two operands and the rest include a distractor. The two
questions swap names only. A current-account convention in pair 17
is potentially perspective-dependent. Keep every story. Both signs
appear equally often in first questions. No fixed choice can solve
both. No source text or example is used for fitting or selection.

Score both signed integers per story as the primary fresh measure.
Also score exact operand choices, unanswered questions, wrong
numbers and latency including tokenization and execution. Run
the nine original fits and all new fits. No count constraint on
signed problems. Compare one prompt to the pinned local greedy
Qwen2.5-1.5B-Instruct with these instructions.

> Solve the user's word problem. Return only the signed integer answer in digits, using a minus sign for negative values. Return MISSING if the answer cannot be determined.

Use a complete signed integer only. Keep cuts, refusals and other
format failures in the denominator. Time single requests after
loading on the available CPU (tiny) and GPU (reference). Expect
the query fits to solve at least one fresh pair each but trail the
reference, given the original nonnegative training answers. This
single-operation challenge cannot establish broad performance.
Keep all models offline and the original chat unchanged.
