# Learning a new question versus changing a quantity

Status — Proposed, December 21, 2026. Follow-up to [one session](0027-conversation.md)
and [the operand study](../DESIGN-word-problem-pairs.md).

## Prediction before training

Give a tiny recurrent reader a prior question and a current user turn.
It chooses among a new product, a correction and no proposal. For a
new question, point to two factors, an optional divisor, and the factor
whose unit is requested. For a correction, point to an old mention and
its replacement in the current message. Keep exact magnitude and word
identity outside the network. Include generic repetition, overlap,
positions near quantities and equality across turns as inputs. No
sentence patterns, named objects or cue lists in inference. Interpret
a single lexical unit such as “dozen” as a magnitude. Numerical values
can be copied and compared, never fed as raw size. Execute the proposed
expression only in an isolated working example.

Use the same masked GSM8K training partition as the last study. Omit
questions where the new dozen lexeme invalidates old indices. Use the
first worked product only to supervise its two operands. It can be one
step among many. A problem statement alone has no labels for dialogue.
Create changed versions of the same question, short corrections, and
unrelated transitions from the training pool. Supplement with generated
single-operation examples, including normalization, distractors and
negatives. No Goedel data, published test split or prior dialogue
evaluation is available to training. Compare with equal training steps
replacing real problems with sampled generated ones. Use seeds 11, 23
and 47. Train ten epochs of AdamW at 0.004, batch size 128.
Use no fresh examples for tuning. The motivating baking exchange is
known development material. Its words and numbers are not an evaluation.

## What would count

* Freeze training, checkpoints and decision logic before opening three
  separately authored sets of conversations and a negative set.
  Expect more correct operand pairs than always taking the first two
  on the old internal split. Predict the real examples help on fresh
  openings compared with the generated-only control. Report losses too.
* Separately score intent, exact new expression including divisor,
  both edit indices, wrong edits on new questions, all turns correct
  without gold history, and final state. Test same last turns after
  different contexts. Expect a gain over removing prior information
  on paired decisions. Include a count-only baseline. A high kind
  score alone would not establish correct quantity binding.
* Count unwanted proposals on unrelated turns. Expect some. Keep
  experimental state apart from user reports and existing plans.
  In chat, make the model interpretation visible. Use arithmetic
  in code. Require consensus for direct answers and decline conflicts.
  Do not assume general math ability. Keep the older symbolic and
  receipt studies unchanged.
* In optional local conversation, allow hypothetical preferences and
  portion choices. Keep imagined quantities separate from the complete
  problem. An explicit assumption about 12 units of a 64-unit batch
  should support a 3-unit ingredient result without overwriting the
  full 16. Use a loopback language model to interpret open conversation.
  Do not give generated prose permission to write personal facts,
  execute commands or choose arithmetic results. Test additional topics,
  resets, missing weights, unsupported operations and transport failure.

## Development observation before opening any fresh sample

Only one of three initial mixed readers chose the correct ratio on
the known baking turn. Two swapped the ingredient and divisor. Both
unknown nouns repeat after the last number. The feature saying
“repeated after the last number” cannot distinguish them. In a second
fit give each token an indication of whether it occurs next to
several quantities, and whether it also appears away from quantities.
Mask a random quarter of word IDs during fitting while retaining the
identity comparisons. Expect this to help on unfamiliar nouns.
Record the initial failure and retain the first fit separately.
Use the second fit for the blind comparison regardless of scores.
Require identical target and expression for directly answered chat.
Use the same random seed for the unrelated turns across training arms.
