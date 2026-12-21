# Follow-up study of conversational quantity binding

## Prediction before opening the second set

The first [frozen design](adr/0028-quantity-conversation.md) at `c869e95`
taught operand selection and edit recognition jointly. Agreement of
three seeds completed only one of 44 fresh dialogues. The 104 turns
contained 70 new questions and 34 edits. Counting mentions alone got
88 intent labels right and 17 complete programs. The three mixed
readers got only 60, 68 and 77 intents and 26, 29 and 42 programs.

Retain those results. Freeze the arithmetic encoders. Teach a separate
small scorer to compare the previous and current question. Compete a
new question and no proposal with all candidate edits of an old
mention from a new mention. Use only generic word overlap, numeric
identity, count and position. No questions or labels from either
dialogue set enter training. Vary the context surrounding mentions
from the training pool, including partial restatements. Predict that
this will improve recognition of edits, particularly when two numbers
are present. Count the cost in wrong edits of new questions. The
observed failures above are development material from now on.

Train for 15 passes, AdamW at 0.005, batches of 128, seeds 11, 23 and
47. Use all three mixed first-stage models unchanged. Compare with
their original decisions and counting the mentions. For new questions
select the two factors and a distinct optional denominator jointly
from the frozen heads. Report full expressions and edit addresses,
not just intent. Require agreement before attempting a live edit.
Use the existing 24 negatives as safety regressions only. Expect
an improvement over the original mixed reader on whole conversations
and edits for all seeds in 24 additional independent conversations.
Do not tune on that second set. A separate six-conversation sample
tests local social interaction around quantities and a share.
On those, predict at least one miss despite the motivating example
working. Check the full conversation, including missed openings.

## Additional local experiment after the six social trials

At `9260b99` none of six finished. Four did not start a calculation,
one had a wrong factor, and a correct opening failed on a multiword
unit. In local mode only, ask the existing loopback model to identify
the original quantities and unit spans independently. Give it no tiny
prediction or permission to return an answer. Only accept literal
copies with unique numeric addresses, distinct roles and unit text
supported by those mentions. Keep these labeled interpretations in the
hypothetical workspace. Always calculate with exact fractions. Disclose
disagreement with the tiny reading. Report the six now-inspected cases
as development evidence. Predict at least two complete dialogues on
six further unseen conversational problems. Keep failures visible.
Also test six independent everyday conversations without arithmetic.
Count an exchange only when the complete reply sequence meets the
author's criteria. Expect at least one failure on an elliptical turn.
These are black-box checks with the installed local model, distinct
from the seed comparisons and sensitive to runtime and checkpoint.

## Ordinary conversation comparison before opening another eight

At `6997bd7`, all four new whole-and-share conversations succeeded
with local interpretation. All four new ordinary dialogues missed at
least one requirement. The installed model sometimes lost the speaker,
changed an earlier choice or returned no usable text. Preserve those
transcripts. Keep the same local model, output checks and conversation
budget. Shorten the system message, remove the requirement to justify
every reply and use the same native message format throughout when
there are no separate facts. Predict more complete conversations than
`6997bd7` and than clearing the session each turn on another eight
independently written ordinary conversations at both sampling seeds
11 and 23. Score all turns together against the author's requirements,
with the evaluator blind to the condition. Record unusable replies
separately. The changed prompt and message format are a joint test.
No conclusions about the tiny readers follow from this comparison.
