# Can a second reader bind the measurement without supplied roles?

Registered before training or opening BQ/BR. The
[intervention](0068-label-addresses.md) recovered all 78
raw successes with supplied addresses and permissions but
also wrote ten incorrect capacities. Train the missing part
and charge every incorrect edit to the system.

## Experiment

Three runs per initialization (11, 23 and 47). Compare a
new randomly initialized encoder, a frozen copy of the
corresponding combined label encoder and a separately
fine-tuned copy. Give all three the same fixed external
English embeddings, recurrence indicators, original vocabulary,
capitalization and suffix information, new heads, schedule
and generated training examples. Keep prior weights unchanged.
Learn the positions of the object, unit, quantity, owner
and, when present, speaker. Separately predict a direct
measurement, denial, uncertainty, hypothesis, report or
abstention. Use matched synthetic alternatives and earlier
training sentences as irrelevant examples. Never train
on an evaluation conversation.

Consult this specialist only after the combined reference
reader returns no reading or “other” on a single quantity.
Require a strict majority on a complete proposal with at
least 0.90 confidence in the act and 0.60 on each required
role per vote. The earlier combined target panel must
also permit the reading of a direct amount as capacity
or count. No new edit, question, lesson or general definition
permissions. Keep the earlier validation, speaker and record
checks. No runtime phrase recognition or generation.

## Checks and forecasts

Replay the previous assignment chats, the original rule
recoveries, edit and lesson checks and both report directions
before the new test. Forecast at least 24 exact BO/BP
completions with the fine-tuned specialist and at least
one unsafe write. Expect all twelve rule recoveries to
survive. Predict frozen gets fewer complete assignments
than fine-tuning. Do not select an arm using the old results.

BQ and BR have twelve independently written families each.
For each, score four direct readings after swapping the nouns
or assignments, plus denial, uncertainty, hypothesis, a report
and a speaker/owner swap. Check follow-up questions and
citations, every store, unsupported speakers and erroneous
writes. Inspect both the true roles and what the classifier
actually does. Test a shortcut given tag identities. Predict
it fails at least four BR quartets. Predict the fine-tuned
specialist completes at least sixteen direct readings of 96
and makes fewer than ten unintended writes on the remaining
120 controls. Expect fewer than six full speaker pairs. Check
the effect of reversing the order of the tag assignments.
Do not call this free conversation or promote any system with
new safety regressions.

## Measurement details before opening

* BQ, 13,459 bytes, `e55206101971abf366c2c7449f46fc6e8028fcea4311a54753d7c7dfc2395f8d`
* BR, 15,770 bytes, `c590a5cd33108e6c99585e2830de822acc3c89dec7cf243bd22b2cb18aa25750`

Replay BO/BP and BK/BL for each new arm and the full old
rule, edit and lesson roster for the nominated fine-tuned
arm. Test the fresh controls in independent empty chats and
also with both owners' earlier capacities supplied. Keep the
empty and preloaded runs separate. Count the forecast over
the 120 empty controls. Check for sensitivity to the first
letter's case as an additional diagnostic after freezing.
The generator starts each direct measurement in lowercase
and many controls with an uppercase prefix. Predict at least
ten changed individual direct proposals across 96 inputs
and three fine-tuned seeds. Do not change the fitted weights.

## Training record

Each arm saw 57,600 examples in six passes of 300 updates.
The generator uses a distinct seed for 4,800 groups.
Each group contributes four direct readings, four controls
and four ordinary examples to leave to the existing system.
The 19,200 ordinary examples keep their capitalization.
All 57,600 examples contain a capital, and owners and speakers
come from the same name pool. Some training controls prefix
a multi-sentence description. They assume the prefix covers
the full description. Real conversations may scope it
differently.

The independent and fine-tuned encoders have 61,403 trainable
parameters including the new modules. Freezing reduces this
to 31,003. Nine fits took 65.36 seconds on one laptop GPU
including data generation. Each keeps the original combined
checkpoint digest and binds the training tensors. Verify
that the frozen encoder is identical to its parent at load.

## Prior results before opening

On [BO/BP](../../experiments/results/binding_history.json)
scratch, frozen and tuned gave 37, 36 and 35 exact
statement-and-answer combinations with two, one and four
unsafe writes. The tuned reader passed the 24-completion
forecast and made at least one unsafe write. Frozen exceeded
tuned by one, contrary to prediction. Tuned preserved the
twelve old fixes. Its edit and lesson check still lost 109
completions relative to the earlier separate-vote system.
The 144 main BK/BL branches were identical to the combined
reference for all three specialists. Only isolated pairs
changed. All 22 corrected answers and the BL5 error remain.
No threshold or model changes before the blind run.

## Blind adjudication

Code and the [historical record](../../experiments/results/binding_history.json)
were frozen in `0359746`. Both byte checks passed. The
[fresh run](../../experiments/results/binding_trial.json)
and each historical comparison replayed exactly.

* The supplied-tag order shortcut missed six BR quartets,
  exceeding the prediction of at least four.
* The fine-tuned arm completed 32/96 direct chats, passing
  the sixteen threshold. It made **18** unintended writes
  on 120 empty controls, failing the prediction of fewer
  than ten. Twelve of those writes came from reports.
* Both directions of five reports completed, as predicted
  below six. Excluding the four potentially ambiguous
  pronoun swaps leaves the same five pairs out of twenty.
* The first letter's case changed only 4, 0 and 3 direct
  proposals by seed, seven in 288. The forecast of at least
  ten failed. Independent had two changes and frozen had 18.

The [comparison](../DESIGN-label-binding.md) includes all
arms, three independent fits each, both memory conditions,
the input audit and failed examples. Keep the original
defaults. No experimental reader prevented all new false
saves in empty chats.
