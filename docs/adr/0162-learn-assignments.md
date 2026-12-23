# 0162. Learn an assignment from two real participants

## Before fitting

An independent writer supplied 40 paired teaching statements without
reading the benchmark or other examples. A second reader checked all
directions. Clarify the writer's own share in pair 34 before fitting.
Every pair must preserve the interleaved order of participant and
quantity mentions. The expected links change. Check counterfactuals
for input collisions before fitting and report the training ceiling.
An order heuristic can get half the individual statements but cannot
resolve any complete pair.

Use a small shared scorer with a marked candidate person and a
marked candidate quantity. Train on both directions, together with
examples of no established assignment. Keep exact number, spelling
and unit addresses outside the scorer. Compare matches with order,
independent proximity, old neural outputs and the [legal-candidate
restriction](0161-candidate-mask.md). Check each seed and majority.
Preserve every prior model. Include an abstention for unsupported
or inconsistent assignments. Keep all prior intent, unit and
question decisions fixed so that assignment gains and downstream
losses are visible. No learned arithmetic.

Predict the three-seed panel can fit at least 32 of 40 training
pairs, solve at least two of the 12 opened contrasts given units,
but solve fewer than half the pairs from an independent new writer.
Require unseen forms, new verbs, nonparticipants and unresolved
assignments. Count joint pair success and wrong links separately.
Expect at least one false assignment in unsupported cases and a
loss between the supplied-unit diagnostic and the complete Chat
session. No deployment based on this pilot.

## Before the new writer

The training ceiling was reached. The panel fit 40/40 training
pairs and declined all 32 uncertain examples. Order got 40 of
80 statements and zero pairs. Freeze `d120889f114deb0097a32ddb7e8e5d88b4cf86fbe37e3d6801fb842fa37d19bf`
over the training sources, teaching data, model receipt, adapter
and previous freeze. Test 12 new pairs, each with the rate,
person order, quantity order and question unchanged across the
two conversations. Include eight additional histories in which
ownership is unestablished. Label independently and seal complete
session outputs separately. Report the rate of conflicting links
in addition to withholding. The diagnostic supplies rate vocabulary.
The chat pass receives only messages.

## What changed

The [13,101 parameter reader](../../experiments/assignment_reader.py)
scores each possible person and literal together. The shared GRU
sees markers for the two participants, the selected quantity and
the other quantity. The actual names, numbers and positions stay
outside the network. Competing with each person's score is a fixed
zero for no assignment. Ties, an unassigned literal and duplicate
owners all decline. The [adapter](../../experiments/assignment_worker.py)
accepts this replacement only on a two-person, two-literal hold
action. The earlier mask handles other decisions. Each seed votes
for an entire assignment or declines. No new chat phrase matcher,
arithmetic, Rust implementation, user option or language model.

[Training](../../experiments/results/assignment_fit.json) on CPU
took 14.02 seconds for all three seeds. Each fit 39, 40 or 40 of
the 40 teaching pairs and withheld on 32 uncertain examples. A
second fit reproduced the three 63,164-byte checkpoint files
exactly. No independent input had a complete encoding in training.
Two new statements (10 and 22) shared an encoding and label.

## Results with the units supplied

These [component scores](../../experiments/results/assignment_diagnostic.json)
grade both owners on the middle statement and do not require an
answer. The original assignment scorer runs without the old action
decision. The action-conditioned row reinstates it.

| Component | Earlier pairs /12 | New exact /24 | New pairs /12 | Wrong links | Offers on unknowns /8 |
|---|---:|---:|---:|---:|---:|
| Mention order | 0 | 12 | 0 | 40 | 8 |
| Nearest | 0 | 10 | 0 | 41 | 8 |
| Expanded | 0 | 11 | 0 | 3 | 0 |
| Masked | 2 | 16 | 4 | 4 | 0 |
| Unique owner constraint on expanded weights | 4 | 21 | 9 | 4 | 0 |
| New scorer panel | 3 | 21 | 9 | 4 | 0 |
| New scorer with action decisions | 3 | 20 | 8 | 2 | 0 |

Individual new seeds solved 7, 9 and 4 fresh pairs. Two offered
one unsupported assignment each. The panel exceeded the prediction
for fresh pairs and had no unsupported offer. The constraint on
existing weights tied it on these totals.

A reviewer found a simpler explanation after opening. Both names
precede both amounts on all eight unresolved cases. Elsewhere,
reversing if the second name immediately follows “to”, “for” or
“upon” gets 24/24 and 12/12 pairs. Removing “upon” gives 23/24
and 11 pairs. This diagnostic is confined to the evaluator. Its
success motivated [a new writer and matched cues](0163-matched-cues.md).

## Through the entire conversation

| Panel | Right / wrong / unscored | Right with unit | Both with units /12 | Unwarranted answers /8 |
|---|---:|---:|---:|---:|
| Expanded | 7 / 2 / 15 | 7 | 0 | 5 |
| Reviewed | 7 / 0 / 17 | 7 | 0 | 0 |
| Masked | 10 / 0 / 14 | 10 | 2 | 0 |
| Learned | 12 / 1 / 11 | 12 | 4 | 0 |

Five newly correct answers came with two losses to unscored and
one to error. The learned panel wrote 40 correct links and two
wrong ones. All 12 correct conclusions passed the independent
owner, amount, rate, span, unit and proof-address checks. In #19
it used 18 banners for Dalmaru instead of 26. The calculation gave
63 instead of 91 bobbins. Both #19 and #20 got the identical 63.
A repeated answer can be right by accident. The panel asked 30
questions versus 37, measured by final question marks. Seed 23
alone gave a number on an unresolved case.

The [grader](../../experiments/assignment_scores.py) counts a
distinct link once per history, even when carried or later dropped.
After review we widened only this study's full result renderer
to accept compound units and independently checked spans, word
and digit ordinals, unit token positions and final premises.
A lone “jars” fails the unit check for “jars of preserves”.
Sealed replies and state preceded the scoring changes.

Earlier integration lost two correct answers against the mask.
The previous fixed-order contrast gained two net correct and went
from zero to one complete pair. The revision and earlier deferred
numeric outcomes stayed fixed. The public totals remained 328 of
1,250 language questions and 500 of 500 formal questions, with
12 of 16 scripts complete and all protected scripts retained.
The frozen Qwen comparison has 358 language answers. There is no
Qwen comparison for either new set. Do not promote.

## Reproduction

Use the [assembled dependencies](../CAPABILITIES.md#replay). For
a new fit, choose a nonexistent output directory. The evaluator
expects `experiments/results/assignments`. Check the three digests
against the tracked receipt before installing a fresh replica.
Training times vary. Keep the tracked receipt intact.

```powershell
python -B experiments/assignment_fit.py ../replica-162 > ../replica-162.json
python -B experiments/assignment_diagnostic.py
python -B -m unittest tests.test_assignment_reader tests.test_assignment_diagnostic
python -B -S -m experiments.check_assembled_assets
python -B evaluate.py
```
