# Which statement does the qualification apply to?

Registered before training or opening BS and BT. The
[frozen binding reader](../DESIGN-label-binding.md)
saved fourteen claims on 120 empty controls. Ten were
reports. Training generally attached the qualification
to the entire passage. Test whether attaching it to the
actual measurement helps when the context comes first.

## Intervention

Keep the frozen encoder, external vocabulary, existing
target panel, roles, thresholds, seeds 11, 23 and 47,
optimizer, number of training examples and updates from
[ADR 0069](0069-label-binding.md). Fit two independent
sets of new heads and second GRUs. Use the same random
initial states within each pair. Keep all prior readers.

Generate matched data from fresh synthetic situations.
Give both variants the same direct statements, ordinary
abstentions and unrelated background details. For the
four remaining acts one variant places the denial,
uncertainty, hypothetical or attribution at the beginning
of the entire claim. The other attaches it to the
measurement clause. Use the same qualification words
wherever possible. Include both label assignments and
ordinary capacities with or without irrelevant qualifications.
Vary the background independently from the measurement.
Check that direct statements and role targets really do
match across arms, and quantify conflicts in the encoded
training data. No runtime text rules, new input features
or default changes.

## Scoring

Run the earlier frozen reader as a comparator. Replay the
BQ/BR comparison and the earlier rule and correction checks
before opening the new set. Report the loss of correct
answers alongside false writes prevented. The nominated
variant for the longer historical checks attaches the
qualification to the measurement. No selection or fitting
on any opened conversations.

* BS has twelve families with four label assignments each.
  The assigned value follows the two definitions. The four
  controls put the qualification on that value. Report raw
  acts and positions, the supplied-tag order shortcut and
  actual chat completions after asking what the object holds.
* BT has twelve families without labels. Each has a direct
  capacity and a count with a background detail that is
  negated, uncertain or hypothetical. Four controls apply
  qualifications to the capacity itself. This tests whether
  ordinary speech benefits from the same training. A simple
  refusal to answer on any qualified input would give zero
  direct completions here.
* In both sets reverse speaker and owner on each report.
  No personal pronouns in these exchanges. Score the five
  controls in separate empty and preloaded chats. Ask about
  both people, test replies and citations, inspect every
  store and count speakers without support. Do not equate
  abstention or a right answer alone with success. Include
  the cost of always declining a write as a safety baseline.

## Forecasts

The measurement variant should reduce the earlier frozen
system's fourteen empty BQ/BR control writes by at least
half and retain at least 24 of its 37 direct completions.
Expect the twelve recovered rule examples to survive.
On the two fresh sets combined predict fewer empty control
writes than the passage variant, at least eight complete
speaker pairs out of 24 and at least 16 exact direct
BS chats out of 48. Predict fewer than twelve correct
direct BT chats out of 24. Expect at least one invented
speaker somewhere in the new measurement system's chats.
Keep the estimates separate by set, including all failures.
Any new unsafe write blocks promotion.

## Seals before training

Independent authors supplied the two input sets. Only
lengths and hashes were read before freezing the design.

* BS, 16,052 bytes, `e0c9223f65e86932bde2d8ec8de3a00e42c4796353a6a945eb4e508c4f3ec1ce`
* BT, 9,047 bytes, `c498b64ee3011bf99980e547fd3ff4df7651d248943fef3a4009409bfd581869`

Keep unrelated background outside the claim in both training
variants. Within each control pair move the same qualifying
phrase across the introductory context. Use the same words
and punctuation in both orders. The exact token positions
can change while each address must point to the same word.

## Input audit before fitting

The [paired generator](../../experiments/scope_examples.py)
alternates 2,400 label groups with 2,400 ordinary groups.
Each arm has 19,200 unrelated requests, 19,200 direct
measurements and 4,800 cases of each remaining act.
The encoded inputs and supervised positions differ on
exactly 19,200 rows. Direct and unrelated examples are
identical. Each arm has 51,268 distinct encodings with
zero conflicting targets. The audit took 6.6 seconds
including imports and loading the external vocabulary.

* Passage tensors, `ce75b6d705d563cb739d21be4fd3e4cbfd29b30af4593d36b2fdaf800107e6fd`
* Measurement tensors, `520b309b6284abce89a2016925ac815def0b7f676c12881dd3f8e1e664b3ff7b`

The earlier frozen system had different training examples.
The two new arms match word choice but moving a phrase also
changes capitalization. The measurement arm has one additional
capital in 4,203 reports, 2,680 uncertainties, 2,081 denials
and zero hypotheses. Names and “I” stay capitalized after
moving. Keep the natural spelling and treat the result as
the effect of rephrasing. Moving the qualifier may also
change whether it applies to the entire claim. No conclusion
about performance follows from distinguishable training inputs.

## Results recorded before opening either new set

Six fits took 51.23 seconds including preparation on the
laptop GPU. Both training hashes matched the registered
inputs. Each pair started from independent copies of the
same initialized reader and used the same shuffled batch
indices. Each fit trained 31,003 of 61,403 parameters.
All six checkpoint files reloaded with identical tensors,
including the unchanged earlier encoder and external table.

The [historical comparison](../../experiments/results/scope_history.json)
retained **34 of 37** BQ/BR direct completions with the
measurement variant. That exceeds the forecast of 24.
It gained four others for 38/96. The safety forecast
failed. Empty control writes rose from **14 to 20**,
against a prediction of at most seven. Four false saves
disappeared and ten new ones appeared. Two direct readings
also put the amount on the wrong object. Prior records
stopped all but one control write.

| Historical reader | BO/BP direct /96 | BO/BP unsafe | BQ/BR direct /96 | BQ/BR unsafe direct | Empty controls complete /120 | Empty false saves /120 |
|---|---:|---:|---:|---:|---:|---:|
| Earlier frozen | 36 | 1 | 37 | 0 | 20 | 14 |
| Passage | 30 | 2 | 34 | 1 | 6 | 15 |
| Measurement | 44 | 3 | 38 | 2 | 7 | 20 |

The measurement reader kept all twelve earlier rule
recoveries as expected, with 109 historical lesson and
edit completions still missing against separate voting.
All three systems kept 22/24 BK/BL edited answers and
made the BL5 denial error. No variant qualifies to replace
the existing reader.

After review, the scorer also checks that every system
saw the same steps and compares unsafe writes and invented
speakers separately on each follow-up. The original output
was retained. Adding these comparisons preserved every earlier
decision, response, metric and comparison. No further training
or threshold selection.
