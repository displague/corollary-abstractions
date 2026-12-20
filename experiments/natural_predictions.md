# Natural questions, written before fitting or opening either question file

December 19, 2026. Test the interpretation of scaling questions. Both
systems receive the same external vocabulary and cues, the same target
and exact rational multipliers, the same rejection checks, the same
formulas. Only the choice of active changes and which input each one
belongs to varies. Freeze the program and record the two challenge file
digests before opening the new sets. Keep the first report if it fails.
The older 72 questions are development material.

- Two agents working independently of the code each supply 40 questions.
  Count plain changes, scope contrasts and questions needing clarification
  separately. Report the total and the subset whose exact masked cue
  sequences were absent in training. Keep extraction failures in the total.
  Also check both members of each adjacent scope pair as a unit.
- Train on generated cue sequences only, with seeds 11, 23 and 47.
  The learned system has no access to entity ids, factor values, formulas,
  correct answers or item kinds. Score a nearest argument control, the old
  local heuristic adapted to the same cue stream and a new independent
  symbolic policy with explicit scope rules before fitting on the new
  benchmark. Use the strongest control in each comparison. A perfect control
  makes that slice vacuous for a learned advantage.
- No retries or confirmations on scored turns. Require the exact intended
  output and the entire map of active changes. An unanswered solvable
  question is a miss. A direct answer on a negative or an incorrect
  interpretation counts as a wrong answer. Report paired wins, losses,
  misses and wrong answers. No averaging away failed seeds.
- N1. All seeds will answer at least half of the plain questions correctly.
  Expect little benefit from learning there.
- N2. Predict a learned advantage on scope. Require more correct answers
  with no more wrong answers than the best rule, for every seed, on the
  masked-unseen scope subset. A few isolated wins do not prove this.
- N3. Predict that each seed will withhold answers on all eight unclear
  questions per set. State the actual failures regardless of N2.
- N4. A session can revise one multiplier, add a second change, explain
  the calculation, and clear all earlier assumptions without training again.
  Measure this by explicit integration tests. The single-turn challenge
  gives no evidence of general conversational ability.

These are working-tree predictions. The challenges are agent-authored.
Results on familiar names do not measure human comprehension.

## First run, retained before revising the reader

The two independently written files were unopened until the program
was frozen. SHA-256 (LF) for A and B was
`2269a5ebc5c5ea85c00fabefd52d6556941985143b0d1110c15187ec5cef966d` and
`2bcc954a8a87209b62215b97957130f69352349e7baa88f09a3cef46f124e2f4`.
The first launch failed during training tensor construction because a
string substitution also changed AUX. Corrected to whole-token replacement
and checked vocabulary membership before any fitting or reading the questions.

The [report](results/natural_first.json) gives 23 correct and 10 wrong
answers for the independent rule. Seeds 11, 23, 47 gave 20, 19, 21
correct and 14, 13, 14 wrong respectively. N1 missed at 13/32 each.
N2 missed at 7, 6, 8 of 18 readable unseen scope questions against 8.
N3 missed at 13, 13, 11 declines of 16. All 64 gold interpretations
executed. A fixed input count and equal output names can mask different
instructions when the repeated noun's identity is erased. N4 belongs
to the subsequent conversation implementation.

## Second run, before inspecting set C

Treat A and B as development data from now on. Keep the learned core small,
teach it more varied filler and negation, and give both policies the same
resolution of repeated names and explicit edits. C is a separate 40-question
sample by another agent. It includes new laws and some familiar ones.
N5 repeats N1, N2 and N3 on C only. Keep raw paired wins and losses.
Do not claim a learned advantage from the adapted A/B data. Repeat the
oracle, and score a conservative interactive policy separately. It answers
only on agreement, asks when one side needs help, and treats any question
for confirmation as an extra turn. N6 predicts fewer wrong direct answers
than either individual reader on C. A tie misses.

## Second run, frozen before conversational changes

C SHA-256 (LF) was
`5b58a2b9d1c730d68f774be29f42651b8aa5d5f12b5a05c84083d54b11f91ab7`.
The [report](results/natural_transfer.json) records 32 executable gold
readings and eight unclear prompts. N5 passed for unclear (8/8 declines),
missed for plain (8, 8, 7 of 16) and missed for unseen scope (3/10 for
every seed versus 5/10 for the symbolic policy). No seed won a question
the best rule missed. N6 missed too. Agreement made exactly as many errors
as the learned policy (5, 5, 4). Both readers shared errors in extracting
amounts and recognizing retractions. C is now development data.

## Conversation checks

N4 is still open. After the frozen run, add corrections for relative
amounts and alternatives, then test typed follow-ups, clarification,
reset, explanation and transfer. Predict that the shared fixes will remove
all seven wrong direct readings by the rules on C, possibly at the cost
of asking more questions. Count that as a regression test only. A separate
agent will suggest twelve two-turn examples for development. Expect at
least half to work end to end without clarification. Any larger optional
local reader must ask for confirmation and gets no credit in either test.

N4 passed. The new [session tests](../tests/test_natural_chat.py) cover
edits, explanation, transfer, clearing context and expiry of proposals.
On C after the fixes, the symbolic reader had 25 correct, 7 misses and
zero wrong answers. The 12 two-turn development dialogues had 10 complete
on first run and 12 after revisions, using the local seed 11 checkpoint.
Both regression predictions passed. See [the analysis](ANALYSIS.md).

## Retrospective comparison of individual questions

I initially expected at least one A or B question on which all three
learned readers were right and the symbolic rule missed, but none where
all three also beat both positional controls. That first expectation
was already ruled out by the published seed 11 results. This is a
retrospective check of the saved answers. It adds no new test questions.

Count exact direct readings on definite questions only. **Zero** all-seed
wins over the symbolic policy in A, B or C. On A29 only seed 47 was
correct, on A30 only seed 23. All three deterministic methods missed
both. In the other direction the symbolic policy alone among it and
the three seeds solved A28, B07, B10, C21 and C22. The positional
controls also solved B07 (both) and B10 (local). See the item lists
from `python experiments/compare_natural.py --show`.
