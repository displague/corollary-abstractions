# Which part of a share question fails?

## Expectations before intervention

This is an opened diagnostic from [0143](../docs/adr/0143-personal-quantities.md).
No changes to fits, ordinary Chat or the recorded trial. Limit
intervention to the moment immediately before the last question
of every personal share and every missing question. Keep all
earlier errors and the actual unmodified problem. Never infer
remaining shares by subtraction. Require literal evidence for
each supplied owner. Keep the four edits separate.

The [existing audit](PORTIONS.md) predicts **six** correct final
share answers with neither input supplied. Expect nine correct
requested shares given the true memory alone, 14 given the true
requested owner alone and all 24 given both. Expect supplying
the query to remove the one unsafe number and the same error
to persist with only the memory supplied. A supplied owner
might accidentally expose bad stored quantities on more turns.
Expect at least one such new wrong answer. Count mistranslated
and discarded assignments separately from missing questions.

Compare fixed user, fixed assistant and reversed requested
person given the same supplied memory. Check both members of
each pair, distinguishing a change to the allocation from a
change to the question. No numerical success under an intervention
is an independent benchmark result.

## Results

The [replay](portion_intervention.py) matched every earlier
reply, state, reason and route in the frozen capture, including
the unassisted final result. This is a crossover on the same
opened 28 histories, with 24 supported questions and four missing.
The ordered panel met each prediction.

| Given to the reader on the last question | Correct | Wrong | Unanswered | Both sides of allocation swaps / 4 | Both sides of question swaps / 4 | Unsafe / 4 |
|---|---:|---:|---:|---:|---:|---:|
| Neither | 6 | 5 | 13 | 1 | 0 | 1 |
| Both people's amounts | 9 | 2 | 13 | 1 | 0 | 1 |
| Which person was asked about | 14 | 4 | 6 | 1 | 2 | 0 |
| Both | 24 | 0 | 0 | 4 | 4 | 0 |
| Amounts, always user | 12 | 10 | 2 | 2 | 0 | 1 |
| Amounts, always assistant | 12 | 10 | 2 | 2 | 0 | 1 |
| Amounts, reversed owner | 0 | 20 | 4 | 0 | 0 | 2 |

Supplying the question role gained eight answers but exposed two
new wrong answers. Three old errors disappeared, leaving four.
Eleven of the 14 hits had both owners right. Supplying the
amounts fixed three errors but left all 13 non-answers. It did
not solve either side together on any question swap. Both fixed
choices actually beat the learned queries on number of hits with
supplied amounts. Each also made eight more mistakes.

The three independent ordered fits scored 7, 7 and 4 unaided,
14, 11 and 8 with supplied memory and 15, 12 and 12 with supplied
questions. The pronoun-masked ensemble scored 6, 5 and 3
respectively. Correcting its stored state could remove lucky
hits. All five methods reached 24 with both inputs supplied.
This is an execution control on a single known recipe.

For each supplied share require a unique matching literal
strictly between the opening and final question. Record its
user turn and position. This worked for every label here.
Clear focus when providing the ledger. Replace only the action
prediction on the final question for the supplied-person arms.
Retain the same capacity checks, stored formula and question
routing. The evaluator can use the labels for these controlled
interventions only. No production reader sees them.

## Decision

Test what the last utterance asks for with balanced **questions**
on identical evidence. Keep assignments and both owners' state
fixed. Include follow-ups that ask about the whole, do not ask
for a quantity or change the subject. Include swapped instructions
and verb families excluded after masking. Separate knowing the
answer from being entitled to answer. Keep evaluating earlier
edits and assignments in the full system.

The [record](results/portion_intervention.json) includes per-arm
clocks, strict outcomes and hashes. Reuse the [sealed capture](PORTIONS.md#cost-and-reproduction).
The command took 6.1 s with 980 session replays including
initialization, control construction and verification.

```powershell
python -B experiments/portion_intervention.py "$out/portion_dialog.json"
python -B -m unittest tests.test_portion_intervention
```
