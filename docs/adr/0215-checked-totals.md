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

## Results

**The addition works. Independent wording never reaches it.**

| Check | Base `39347f0` | Totals `0208916` |
|---|---:|---:|
| Pinned session tests | 83/83 | 85/85, two new |
| Archive tests | 14/14 | 14/14 |
| Three opened conversation sets, right / wrong | 21 / 0 | 21 / 0 |
| 24 fresh conversations, 47 numbers, right / wrong | 0 / 0 | 0 / 0 |
| Public questions, all four interfaces | passed | passed, no mismatch |

The 1,000 SVAMP replies at the prompt match main in every grade.
Both APIs matched Rust on 123 of 123 opened turns, with no writes.

1. **Fired.** All three causes are fixed on development examples.
   "In total" needs a cardinal's case phrase in the treebank and the
   dictionary sense for a full quantity. The treebank shape alone also
   admits "at least". "In all" lacks that evidence and stays unread.
2. **Fired.** Nothing protected was lost.
3. **Fired.** No new wrong number, and no new public answer.
4. **Missed.** No fresh total was gained. The session kept 1 of 33
   reports. The remaining 32 were refused before any question.
5. **Split.** On fresh wording the composed Python reader found no
   total. It gave 3 right and 16 wrong numbers for the 47 questions.
   On opened wording its sum would complete four conversations whose
   reports the session holds but whose question it cannot read.

The session already has useful evidence about the refused reports.
Where an amount states its own item, the majority of the three
installed readers names that item exactly in 13 of 15 cases, judged
by hand. Places are the failure. Each amount receives every place in
the message. Elided items ("another 6") get nothing or a wrong word.

## Next

Assign places within the clause that holds each amount, then keep
each amount, item and place as its own checked claim. Use the fresh
set above, now opened, for development and a new author for the test.
For a question the session cannot read, let an older reader's sum
prompt a clarification, never an answer. That reader also proposes
the sum when a part was asked for.

The author was a Sonnet agent given only a description of the task.
Conversations and answers are in
[totals_blind.json](../../experiments/totals_blind.json), SHA-256
`6713fc9d28be157c67ef82aa617434317fd566bb9c809bb3b74398caf1a521a4`.

```powershell
python scripts/ordinary_native.py --qualify
python tests/test_live_interfaces.py
cargo test --release --manifest-path experiments/rust_executor/Cargo.toml --test session -- --ignored
```
