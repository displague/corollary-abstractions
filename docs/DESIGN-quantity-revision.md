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

## What the word problems taught

The [training code](../experiments/train_quantity_reader.py) uses 675
GSM8K main training questions. The earlier digit-based partition had
686 training and 181 internal test questions. Eleven training questions
contained `dozen`, which would move digit addresses after tokenization.
Keep them out. Use each worked first product to label two mentions.
That product may be an intermediate step. Replace the magnitudes with
distinct sampled values and preserve their identities across turns.
There is no dialogue annotation in that data.

Generate a changed turn for each positive example by restating a value,
referring to an earlier mention or giving a replacement. Include 1,800
generated products, 1,800 generated rates, 900 other questions and 600
extra unrelated turns. The control replaces the 675 corpus examples
with generated positives sampled with replacement. Both arms use
10,050 training rows. They differ in supervision and vocabulary size.
The mixed model has 47,913 parameters against 14,345 for the control.
The comparison cannot isolate the effect of vocabulary capacity.
No published test questions or Goedel examples enter training.

The bidirectional recurrent reader scores new, edit or pass, factor
addresses, optional divisor, output unit and old and new edit addresses.
Exact values live outside the network. Repeated words retain identity
even when their embeddings are masked. On the known baking problem one
of three first fits got the ratio right. After adding identity across
mentions and masking a quarter of word IDs, all three got it right.
That is development evidence. There is no cookie or ingredient dispatch
in the reader. The word `dozen` denotes 12 in the external lexicon.

### First independent set at `c869e95`

[Prompts](../experiments/results/quantity_dialogues.json) ·
[Predictions](../experiments/results/quantity_trial.json).
Columns with triples use seeds 11, 23 and 47 in that order. The
mention-count control picks the first two factors and treats a lone
number with context as a change to the first slot. The internal
product column measures just the factor pair on 181 questions.

| Reader | Internal /181 | Turn type /104 | New expression /70 | Exact edit /34 | Complete /44 | Final state /44 | Unwanted /24 |
|---|---|---|---|---|---|---|---|
| Count | 77 | 88 | 12 | 5 | 2 | 5 | 24 |
| Generated | 47, 36, 35 | 73, 81, 68 | 30, 26, 37 | 5, 12, 4 | 2, 4, 4 | 12, 8, 14 | 14, 13, 12 |
| Mixed | 94, 82, 82 | 60, 68, 77 | 23, 24, 32 | 3, 5, 10 | 3, 3, 6 | 7, 11, 9 | 12, 14, 11 |
| Mixed agreement | — | 14 | 8 | 3 | 1 | 3 | 3 |

The mixed readers beat position on the internal product task. All
three lost to the generated control on new expressions in conversation.
On eight pairs with identical last turns the mixed readers solved both
sides of 0, 0 and 1 pairs. A constant prior got zero throughout.
Neither result establishes general grammatical understanding.

### Second independent set at `61461a5`

[Prompts](../experiments/results/quantity_round2.json) ·
[Predictions](../experiments/results/quantity_followup.json).
The [separate scorer](../experiments/quantity_links.py) has 1,859
parameters and 17,528 training examples. It compares mentions across
turns using positions, word overlap and numeric identity. The linked
condition also selects a legal combination of factors and divisor
from the frozen model. Changes in new expression scores therefore
cannot be attributed solely to a better choice of turn type.

| Reader | Turn type /72 | Edits recognized /24 | Exact edit /24 | New expression /48 | Complete /24 | Final state /24 | Old negatives triggered /24 |
|---|---|---|---|---|---|---|---|
| Count | 55 | 7 | 3 | 10 | 0 | 3 | 24 |
| Mixed | 44, 55, 57 | 9, 14, 16 | 4, 6, 8 | 12, 14, 18 | 1, 0, 2 | 4, 2, 6 | 12, 14, 11 |
| Linked | 63, 65, 65 | 15, 17, 17 | 9, 11, 12 | 17, 16, 20 | 2, 0, 3 | 7, 4, 8 | 19, 19, 19 |

The exact edit prediction held across seeds. The complete-conversation
prediction missed at seed 23. No reader labeled a new question an edit
in either set. That test alone hides a serious failure. Even unanimous
linked proposals fired on 11 old negatives. In chat the alignment models
can veto an edit suggested by the mixed readers. They cannot initiate
one. Their stand-alone scores above describe a research condition.

Both sets have zero exact normalized overlap reported against the
first-stage training prompts. This check does not rule out similar
constructions. Turn scores use correct prior context and count
abstention as a miss. A new expression requires the two factors and
optional divisor. An edit requires the old and replacement indices.
These scores exclude output wording and unit selection. Complete
credit uses only the reader's own history and requires every program
and the final state to match. Final state alone allows recovery.

## Reproduce the readers

The two `--check` scripts below were removed after v0.30.0; check out that
version to run them. Use PyTorch and PyArrow with the pinned GSM8K training archive. The
training commands create new checkpoints and refuse to overwrite them.
Skip training when the evaluated files are installed. Retraining on
different hardware can change hashes. The checks include the exact
hashes of the evaluated checkpoints.

```powershell
python scripts/fetch_sources.py --fetch hf-openai-gsm8k
python experiments/train_quantity_reader.py --device cuda
python experiments/quantity_links.py
python experiments/quantity_trial.py --check
python experiments/quantity_followup.py --check
```

The six evaluated recurrent fits took about 31 seconds on the local
RTX 5080. The three alignment fits took about 12 seconds on CPU.
The earlier development fit took about 36 seconds. The evaluated
files belong in `experiments/results/quantity-identity/`. The
current chat uses the mixed and alignment files. The generated-only
checkpoints are controls. The original trip, receipt and corrected
request studies retain their own data and decision procedures.

## Conversation in the application

[Full local transcripts](../experiments/results/quantity_conversation.json)
capture independently authored prompts, expected values or criteria,
and responses. Each dialogue starts with a new `Chat(local=True,
compare=True)` and uses `reply` for every turn. The installed Ollama
model was `qwen3:4b-instruct` (`0edcdef34593`). These are observations
of that configuration. Every inspected set becomes development data.

| Set and first reading | Complete on first use | Subsequent observations |
|---|---|---|
| `revised`, six social problems at `9260b99` | 0/6 | 6/6 after independent local role selection at `17e3929` |
| `new`, six different social problems at `17e3929` | 0/6 | 6/6 after separating a choice from arithmetic at `6997bd7` |
| `ordinary`, six other conversations at `17e3929` | 1/6 | 2/6 at `6997bd7`, then 1/6 at `e3a0371` |
| `last`, four social problems at `6997bd7` | 4/4 | Same replies at `e3a0371` |
| `last`, four ordinary conversations at `6997bd7` | 0/4 | 1/4 on replay at `e3a0371` |

For `revised`, `first_replies` is the first run and `replies` is the
first repair. For `new` and `ordinary`, `replies` is the first run
and `recheck` is an intermediate development replay. `final_replies`
is always `6997bd7`. `native_replay` records the subsequent replay at
`e3a0371` only when the text changed. An independent reviewer checked
full sequences, including the choice, reassignment and final answer.

The first attempt at a local interpretation missed the predicted two
successes on six new problems. Five openings were right but no offered
choice succeeded. Some choices became products, replacing the question.
The local model can now mark a choice, and the host requires an offered
number compatible with the existing input unit and total. For the four
fresh successes, the opening came from local interpretation in every
case. The tiny readers abstained three times and disagreed once.
The final amounts were 12 scoops, 6 reels, 16 gigabytes and 30 tokens.
With exact arithmetic a wrong reading still produces a wrong answer.
One earlier unanimous reading yielded 660 in place of 132.

The known baking exchange worked in the command line with all three
tiny readers agreeing on `64 × 3 ÷ 12`. Local mode supplied the unit
names. It entertained an imagined preference, took a portion and
updated that portion to 12 cookies. The share used 3 eggs. Asking
about the whole still gave 64 cookies and 16 eggs. The assistant can
repeat itself when pressed for an answer.

### A separate ordinary conversation check

[Eight prompts, criteria and 48 complete records](../experiments/results/ordinary_dialogues.json)
test the prediction above. A complete exchange must satisfy the author's
criteria across three replies. Two independent reviewers scored four
cases each with the six alternatives per case shuffled and stripped of
seed and condition labels. The same prompts recur across seeds.
These are eight distinct scenarios, not 48 independent conversations.

| Condition | Complete at seed 11 | Complete at seed 23 | Unusable turns /48 | Elapsed for 48 turns |
|---|---|---|---|---|
| `old`, `6997bd7` | 2/8 | 2/8 | 6 | 26.6 s |
| `native`, `e3a0371` | 3/8 | 2/8 | 3 | 19.3 s |
| `fresh`, `e3a0371` with history cleared | 0/8 | 0/8 | 5 | 20.6 s |

History helped. The new version did not beat the old version at both
seeds. The revised model followed a change in where to put a mail bag
at both seeds, but lost the activity being planned in the rainy-day
exchange. Correctly phrased prose can still forget who is speaking,
drop a condition or change a referent. Output checks can also suppress
a harmless draft. Keep these failures separate from numerical errors.

To replay, use the prompts in `cases` with each revision and model
above. Start a new chat for each case, or every turn for `fresh`.
Set the seed in `local_dialogue.request` options before each request.
Use the stored run order, shuffled with `random.Random(317)`. All
three modes used the same conversation limits and answer filters.
The wall times include the chat calls on a running local service.
They exclude model installation, human use and release verification.
