# When does a shared experience help?

**Aligned observations helped the specialists with zero labeled target
rows. Sharing the core gave no consistent extra benefit.** A rule using
the known reliability of each observation remains optimal in this
constructed problem. The deployed conversation keeps the existing
reader checkpoints and exact arithmetic.

See the [predictions](DESIGN-identity-transfer.md), [research rationale](TRANSFER-EVIDENCE.md)
and [full results by seed, budget and family](../experiments/results/transfer_trial.json).
The clean task and its noisy derivative answer different questions.

## 1. What survived the language step?

The [visibility audit](VISIBILITY-AUDIT.md) exhausts legal pointer
decisions. At `ebbe2d8` the same cue string on A29 and A30 required
incompatible decisions. At `01083c5` the scanner resolved the withdrawn
quantity first. The surviving input had a different external name, and
the same pointer could select it in both cases. An identical neural
input alone does not establish a ceiling.

At `01083c5` the symbolic binder reached 88/96 definite answers. A10
failed after binding. Expanding “doesn't” left a space before a comma.
The conditional clause “If it doesn't, how far off is it?” acquired a
negation that rejected both correct multipliers. The repair tolerates
that space in the existing conditional rule. On replay only A10 changed.
All six policies now get 24/25. The new symbolic total is **89/96**
and the three learned totals are **82/78/78**. All missed definite
cases for the symbolic reader stop before binding. All 24 unclear cases
force a decline. These are inspected development questions.

The [identity probe](../experiments/identity_probe.py) starts *after*
resolution. The same equality operation works on quantities, room
exceptions and remapped channels. Each has 16 matched pairs. Equality
got both members of every pair, always picking first or last got 16/32,
swapping links got zero, and stale channel positions were wrong 16 times.
All 16 unknown references per domain were rejected. These are three
renderings of the same small task. No reason to train on that decision
survives this control.

## 2. What if someone asks in their own words?

The [point-mass generator](PAIRED-EPISODES.md) produced 576 episodes
but only 24 distinct pairs of utterances. All three released v2 seeds,
in the revised conversation, got 16/16 training and 8/8 test wordings
right including both change maps and the final ratio. The grammar was
visible during development. Two other AI writers independently supplied
12 follow-ups each without reader code. Each received the same two
starting questions and answers, plus instructions to balance retractions
of the first quantity, the second and genuinely unspecified targets.

Each row below gives **direct answers out of eight / specific requests
to identify the target out of four unclear turns**. Each seed gave the
same result. The remaining definite turns went unanswered. The remaining
unclear turns received a generic refusal. No wrong direct answer, wrong
offer or accepted ambiguous edit occurred on these rows. One follow-up
only, no retry. The assistant's optional language model was off.

| Conversation | [Writer A](../experiments/withdrawals.json) | [Writer B](../experiments/withdrawals_second.json) |
|---|---:|---:|
| v0.26.0 | 0 / 0 | 1 / 0 |
| Initial local identity, `9a82a4c`, before seeing A | 0 / 0 | — |
| First repair, `1e6f918`, after A and before B | 5 / 4 | 1 / 1 |
| After inspecting both samples | 5 / 4 | 4 / 4 |

**Both predictions of an increase on fresh wording failed.** The first
prediction was recorded during the first writer's assignment and before
scoring. The assignments and predictions were preserved with the results,
without an external timestamped registration. On B,
the first repair gained item 12 and lost item 4. “Scratch the extra
mass. What does doubling the speed do on its own?” was intercepted by
the new withdrawal rule. The second repair checks both readings of
a restatement against the complete remaining plan. A contradictory
second request asks for final multipliers. Unspecified targets request
a name. This is a correction in shared code. It cannot be credited
to a learned binder.

The reader at `8b65686` solves A3, A4, A9, A10, A12 and B4, B6, B7,
B12. It misses A1, A6, A8 and B1, B3, B9, B10. The [later preview](FOLLOW-UP-RESULTS.md)
recovers A1, B3 and B9 after confirmation. “The speed doesn't
double” alone could mean a different non-unit factor. Clarification
can be preferable to committing the writer's intended withdrawal.
The supplied labels record intended meaning. They do not prove a
careful listener could infer it. Neither sample estimates human accuracy.

## 3. Does training transfer when reports are unreliable?

Clean calibrated observations at second 2 identify all 192 test
withdrawals. The earlier prefix and uncalibrated traces each admit
at most 96 correct. The mathematical view checks the requested
intervention. Half of the simulated executions missed the speed goal.
The [construction](PAIRED-EPISODES.md) distinguishes requesting,
commanding and achieving it.

The [noisy trial](../experiments/transfer_views.py) asks only **which
mention was withdrawn** after separate exact front ends have already
resolved the text or the calibrated sensor change. Simulate four
fallible reports of that choice with independent flips. The language
reliabilities are .85, .75, .69 and .58. The sensor view permutes them.
A network sees just four signs. The external rule sums each sign times
`log(p/(1-p))`. This deliberately simple world allows an exact check
over all 16 inputs and both labels. A learned success here is evidence
about combining noisy reports. It says nothing about learning the
front ends or deriving an equation.

Split siblings together. Of 384 training rows, 256 supply source labels
or pairs and a disjoint nested 0, 8, 32 or 128 supply target labels.
Each test family has 96 rows. These are repeated stimuli with sampled
noise. The two families are the bead and the wagon. There is no useful
estimate of uncertainty over new domains from two families.

### Matched observations help at zero labeled target examples

Each entry is correct out of 192, ordered by seeds 11, 23 and 47.
The paired arm uses votes from the *other* view's known likelihood
rule on the 256 pairs to teach a separate target model. It has access
to unlabeled target reports. The independent arm at zero has no such
data. The broken pairings are the comparable training-cost controls.

| Target | Independent | Aligned | Shuffled | Unrelated | Best single | Majority | Likelihood |
|---|---|---|---|---|---|---|---|
| Text | 89/94/96 | 168/164/163 | 83/96/99 | 96/63/62 | 168/163/159 | 153/153/158 | 173/163/161 |
| Sensor | 67/96/114 | 177/162/159 | 39/144/96 | 142/118/96 | 177/168/163 | 160/158/149 | 176/168/166 |

Aligned minus shuffled on bead / wagon was +37/+48, +38/+30 and
+32/+32 for text. Sensor differences were +67/+71, +10/+8 and +32/+31.
The first run reapplied the recipient's noise after replacing the trace.
That changed the observed distribution. The repeated run above moves the
complete noisy report. Shuffling preserves the exact multiset of reports.
The unrelated donor can repeat. Being correct on half the clean cases
with one rule does not make an arbitrary shuffled representation
independent of the label.

**A finite win disappeared.** On sensor seed 11 the paired model got
177 vs 176. Summing the probability of correct predictions over the
entire specified population gives 85.00% for that model and **86.7355%**
for the rule. Exact paired accuracies were 85.00%, 85.87%, 86.17% on
text and 85.00%, 84.39%, 82.60% on sensors. The checker verifies the
bound for every saved model. The known rule itself needs no labels.

### Does sharing a core buy anything else?

The first available label budget to reach 80% (154/192) in *each*
seed is below. A dash means no budget met it. Scores are nonmonotonic.
At 32 labels the independent text model got 155/154/163 and at 128 it
got 162/151/160. The last two columns give the worst change in prior
correct count vs its independent specialist over all seeds and budgets.
Compare joint or selective training from scratch as interference. Those
models never had the old specialist's before state.

| Method | Text labels | Sensor labels | Prior sensor when targeting text | Prior text when targeting sensor |
|---|---:|---:|---:|---:|
| Independent | 32 | 128 | 0 | 0 |
| Independent, twice the target steps | 32 | 128 | 0 | 0 |
| Aligned reports | 0 | 0 | 0 | 0 |
| Shuffled reports | — | 128 | 0 | 0 |
| Unrelated reports | — | 128 | 0 | 0 |
| Random frozen core | 32 | 128 | 0 | 0 |
| Pretrained frozen core | 32 | 128 | 0 | 0 |
| Balanced joint | 32 | 128 | 0 | −7 |
| Source then target | 32 | 128 | 0 | −7 |
| Alternating full source and target | — | 128 | 0 | −8 |
| Eight old pairs replayed | — | 128 | −22 | −17 |
| Same buffer with soft targets | 32 | 128 | 0 | −3 |
| Sensor gradient blocked at core | — | 128 | 0 | 0 |

Four lost answers exceed the two-point retention allowance. Replay,
alternation, joint and sequential training each crossed it somewhere.
Distillation stayed inside. Independent source baselines were 173/162/163
for text and 171/165/159 for sensors. At 128 labels, pretrained and
random frozen cores tied on text. On sensors they got 176/166/163
vs 176/167/163. Keep independent models and the exact rule. A future
trial should measure transfer on a new relationship without giving
either front end the answer first.

## Repeat with new random draws

The [repeat](../experiments/results/transfer_repeat.json) changes only
the initialization, sampling and observation noise to seeds 71, 89 and
107. At zero target labels, aligned sensor reports taught text readers
that got 158/148/161 of 192. The reverse got 157/168/161. Each of these
six scores exceeded both broken pairings. **The 80% prediction missed
on text seed 89.** It got 148/192 despite exactly 80% in expectation.
For all six seeds together, aligned training first reaches the threshold
in every seed at 32 text labels and zero sensor labels. Independent
training needs 32 and 128 respectively. The text advantage on that
criterion vanished. A known-reliability rule still needs no training.

Old-task failures also changed. Hard replay again breached the margin,
losing up to 20 of 192. Distillation lost as many as 11 this time.
Sequential training without old data lost 32. The [original predictions](DESIGN-identity-transfer.md)
and these failures argue against promoting a shared core. The repeat
checks randomness on the same stories. It adds no independent task.

## Costs and reproduction

Run from a checkout with PyTorch and the [published weights](CHECKPOINTS-v0.26.0.md).
The noisy trial needs no downloads. Use a new directory per run.

```powershell
python experiments/identity_probe.py
python experiments/check_corrections.py
python experiments/withdrawal_check.py --show
python experiments/withdrawal_check.py --sample second --show
python experiments/transfer_check.py
python experiments/transfer_trial.py experiments/results/transfer-local
python experiments/transfer_check.py experiments/results/transfer-local
python experiments/transfer_check.py --repeat
```

For the repeat, use a separate new directory. The following commands
leave the default seeds and tracked files untouched.

```powershell
python -c "import sys; sys.path.insert(0,'experiments'); import transfer_trial as t; t.SEEDS=(71,89,107); t.main()" experiments/results/transfer-repeat-local
python experiments/transfer_check.py --repeat experiments/results/transfer-repeat-local
```

For the earlier chat comparisons, use a detached checkout of the named
revision and add `--source PATH` to the withdrawal command. Keep the
current checker and asset directory. The script validates starting
plans and compares the accepted map and final ratio. The checker for
the training runs uses the [tracked counts](../experiments/results/transfer_trial.json),
source and dataset hashes. It reloads all 624 files, comparing each
view, arm, seed, budget, family score and population score. The training
command's `--write` updates the tracked reference deliberately.

- A [reader](../experiments/transfer_trial.py) has a 40-parameter input
  layer, 72-parameter core and 18-parameter head. That is 130 parameters,
  260 for two specialists, or 188 for shared deployment. Frozen training
  updates 58 target parameters. The two views are saved separately even
  when they share a core. The local CPU files contain complete weights,
  task contract, training and data fingerprints, and separate component
  hashes. They are experimental artifacts outside Git. They are not part
  of v0.26.0 or replacements for the chat models.
- Training used Windows, Python 3.13, PyTorch 2.13.0, CPU, one Torch
  thread. The repeated run took 20.432 seconds inside the driver including
  generation, optimization, scoring, saving 2,498,352 bytes and reloading.
  The fresh-seed repeat took 16.800 seconds for another 624 independent
  files. Timings exclude interpreter startup. No GPU or hardware claim.
- Adam at .03, 32 steps of 16 draws with replacement per stage.
  At 128 available labels the 32-step runs consumed 126/127/127 distinct
  target examples, the double run 128. Source draws covered 223/220/224.
  Pretraining and tuning use separate optimizers. The double control
  continues one optimizer. Pairing adds 256 teacher votes and 32 updates.
  Joint and selective arms take 32 steps on both batches together.
  Alternation, replay and distillation take 64 steps after source training
  when target labels are available. Distillation stores probabilities at
  temperature one on 16 old examples. These are different compute and
  supervision budgets. Broken pairings isolate alignment more closely
  than comparing paired pretraining to random initialization.
- The independent [receipt work](DESIGN-corrected-requests.md) has its
  own population, timestamps, labels and criteria. No simulated trajectory
  or noisy prediction here establishes a completed request.
