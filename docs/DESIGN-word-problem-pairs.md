# Can a small reader find two numbers that belong together?

## Prediction before extraction

Use English and worked solutions from the pinned GSM8K main training
split alone. Goedel has heavy overlap. Do not use it for training or
testing here. The published test split stays unopened. Predict that
a positional choice will beat uniform guessing and that a tiny
bidirectional GRU can outperform always taking the first two numbers.
A reader restricted to two neighboring words on either side might
already explain the difference. Report every run against both and
against the most frequent pair for each number of mentions. If the
recurrent model does not beat the local one consistently, do not claim
benefit from a wider context.

Select the first worked calculator annotation only when it is a correct
product of two distinct positive integers each appearing exactly once
among at least three numeric mentions. Exclude common fractional,
negative and percent forms. The problem may have other valid first
steps. This is agreement with the author's worked choice, **not** a
verdict about the only valid way to solve a problem. Do not expose the
equation, the answer, numeric values or labels to the reader. Preserve
word order and mask every digit run. Limit questions to 128 tokens.

Group by the complete normalized sequence. Drop groups with conflicting
labels and count them. Keep one example per remaining group. Assign
groups by SHA-256 of space-joined tokens as a big-endian integer
modulo 5. Bucket zero is evaluation. Build the vocabulary on training
only with minimum frequency two. This controls exact masked duplicates,
not paraphrases or near duplicates. Measure exact unordered pair match,
including the subset where the first two mentions are wrong. Also show
the number of nonadjacent reference pairs.

Use 16-dimensional embeddings and a bidirectional GRU with 24 units
per direction or a two-word window on each side with 48 hidden units.
Score each mention, sum candidate scores and normalize across unordered
pairs. Train independently for 12 epochs, batch size 64, AdamW at
0.005, seeds 11, 23, 47. Save every checkpoint with its vocabulary.
No evaluation-based selection. A successful result here would concern
operand selection in a supplied multiplication task. No operation
prediction, unit binding, edits, dialogue or transfer is tested.

## Follow-up after the first six runs

First two gave 77 of 181. The GRU gave 78, 94 and 82 versus 70,
61 and 65 with local words. The GRU also knows how far apart the
mentions are and where the sentence ends. This could explain the
difference. Before testing, predict that matching the GRU exactly
and replacing *all* nonnumeric words with a single unknown token
during training and evaluation will match or beat at least one full
run. Keep its parameter allocation, start, training order and split.
Measure wins and losses per question against both this control and
the first two positions. Keep the original results.

## Outcome

The pinned [GSM8K](https://huggingface.co/datasets/openai/gsm8k)
training file yielded 867 examples in 867 distinct groups. Of these,
686 went to training and 181 to internal evaluation. None of the 181
collided with a training example under the full reader vocabulary.
Two shared a training pattern when the control removed every word.
All numbers written as digits were masked. The tokenizer still shows
ordinary words, including number words from one to ten in 178 of 867
examples. Its filters are incomplete for spoken fractions, percentages
written in words, times of day and ordinals. The published test file
was never opened. This is a pilot within the training data.

| Choice | Correct of 181 | Correct of 104 where first two fail | Correct of 52 nonadjacent |
| --- | ---: | ---: | ---: |
| First two or training mode by count | 77 | 0 | 0 |
| Last two | 31 | 31 | 0 |
| Two neighbors on each side | 70 / 61 / 65 | 34 / 32 / 31 | 17 / 19 / 17 |
| Full GRU | 78 / 94 / 82 | 33 / 39 / 33 | 15 / 19 / 21 |
| Positions only, same GRU | 75 / 75 / 75 | 4 / 4 / 1 | 3 / 3 / 0 |

All triples give seeds 11, 23 and 47 in order. Uniform choice expects
39.2 correct. The position baseline beats chance. The full reader wins
on overall totals against both preregistered controls and the local
window. On the 104 harder examples it loses once to the local window.
**The follow-up prediction failed.** Removing all words failed to match
the full reader in every run. Against the first two positions, the full
reader gained 33, 39 and 33 correct choices but lost 32, 22 and 28.
The first run thus gains only one example overall. No seed was selected.

The GRU has 38,448 parameters, the window 35,520. Both score each
mention separately and select the two highest scores. Neither explicitly
models interaction between the two choices. Numeric matches may be
coincidental. Selection of the operation is provided by the study.
A correct choice does not establish that chat can solve the problem.
Retain the strong positional baseline in future tests. Hold out problem
families and measure operation selection and units separately.

## Reproduce

With PyTorch and PyArrow, from the repository root, fetch the pinned
training file once and check the [recorded results](../experiments/results/operand_reader.json)
with all nine local checkpoints under `experiments/results/operand-reader/`.

```text
python scripts/fetch_sources.py --fetch hf-openai-gsm8k
python experiments/operand_reader.py --check
```

To train from scratch, choose a new directory.

```text
python experiments/operand_reader.py --train --device cuda --weights NEW_DIRECTORY
```

Omit `--device cuda` for CPU.
Training refuses to overwrite an existing checkpoint. The first six
models took 8.1 seconds including startup and scoring on the local GPU
run. Adding the three position controls took about five seconds in a
second process. The checkpoints retain the vocabulary. Loading and
scoring use CPU. File hashes in `--check` identify the original files,
so compare counts separately when retraining on another environment.
No text or per-question solutions appear in the aggregate report.
