# 0215. Add reported counts only when they are separate groups

## Before implementation

The first capability of the [recovery milestone](../OPERATING-PLAN.md#milestone--recover-earlier-wins-through-the-shared-adjudicator).
At `8c443dc` an archived Python reader supplied totals that the live
session refused. That same reader gave the total when asked for one
of the parts. Its operation is worth checking. Its answer is not
safe to deliver.

Development uses the lemon examples in this repository and new
neighbors of them. Three independent causes were traced on the base
build `39347f0`:

* "Altogether" is recognized and "in total" is not.
* Two counts add only inside one coordinated clause. Two sentences
  or two turns with the same item, person and action do not.
* A question the session cannot read erases the reports before it.
  The next, supported question then fails as well.

Take the phrase from treebank evidence, not a list in the code. Add
reports when the item matches, the action and person match, and no
two places can be the same one. State that condition in the reply,
with every turn used. Refuse on a repeated place, a nested place, a
different person or action, and mixed kinds of report. A question
changes nothing in the world, so keep the reports after a failed one.
Statements that may change the counts still suspend them.

Controls: the frozen base build, the question for each part before
and after the total, exchanged amounts, a repeated place, a nested
place, another person, and an intervening change.

Predictions:

1. All three causes are fixed on development examples, with each
   part still answered separately.
2. No protected answer is lost. All 83 session tests still pass.
3. No new wrong number on opened conversations or public questions.
   Public language answers through Rust stay at zero, because those
   problems state no locations.
4. Conversations written by an independent author after the freeze
   gain at least one total. Most still fail earlier, on the wording
   of the report.
5. The older reader's addition, given the same checks, recovers
   nothing the session cannot already add. If so, reading the report
   is the bottleneck and choosing the operation is not.
