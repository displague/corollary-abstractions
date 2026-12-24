# 0216. Give every reported amount its own item and place

## Before implementation

[0215](0215-checked-totals.md) refused 32 of 33 independently written
reports. Items were usually linked. Every amount received every place.

Read a report as one claim per amount. A claim owns the words between
the sentence or coordination boundaries around its amount: its item,
subject, verb and description. An omitted item, subject or verb comes
from the claim before it. A description never does.

A question then has to be used up word by word. Its item, subject,
verb and description must each match the same claim, including the case
word that introduces a place or person. "To Bea" does not say what Bea
gave. A part needs exactly one matching claim. A total needs every
claim about the item, one action and no overlapping descriptions.

Refuse a whole report with a negation, modal, condition, choice,
comparison, reported speech, an approximate amount, a rate, or an
amount that is part of another. Refuse a total if some clause may hold
an amount that was not read. Any later statement that is not itself a
clear report suspends the claims. The installed learned readers decide
an item only when its spelling is not clearly a noun.

This reader runs only where the session would otherwise decline, so it
cannot replace an existing answer. No Python is added to the product.

Development: the 24 conversations opened in 0215. Test: a different
author after the freeze, then the 1,000 SVAMP problems as a stress
test for wrong answers. Baseline: answer each part question with the
amount nearest to the place it names, ignoring clause boundaries.

Predictions:

1. At least 12 of 47 development numbers, none wrong, no trap taken.
2. All 85 session tests and 21 earlier answers survive.
3. At least 3 right numbers from the new author, and none wrong.
4. The nearest-amount baseline does well on parts. It cannot refuse,
   so it takes traps. Clause boundaries matter mainly for refusal.
5. Some SVAMP answers, right and wrong. A later event worded as a
   report is the likeliest wrong answer.

## Results

| Predicted | Result |
|---|---|
| At least 12 of 47 development numbers, no wrong ones | **Missed.** 8, none wrong. |
| 85 session tests and 21 earlier answers survive | **Confirmed.** Plus three opened questions newly right. |
| At least 3 right from the new author, none wrong | **Confirmed.** 4 of 37, none wrong. Before: 0. |
| The nearest amount does well on parts and takes traps | **Confirmed.** 26 right, 12 wrong of 40. |
| Some SVAMP answers, right and wrong | **Missed.** None in 1,000. |

The frozen build is `09dd9c9`. It kept 20 of 42 fresh statements.
The build before it kept none. All 1,000 single-message SVAMP grades
in chat are unchanged (7 right, 24 wrong, all from the older engine).
One statement per turn at first gave one wrong answer, "8 extra
pieces" for all the pieces. That was fixed before the freeze.

The nearest-amount baseline answers far more. Its 12 wrong answers
are the reason it can only propose a reading, not decide one.

**A wrong answer the fresh set did not score.** After "the red box has
25 lemons" and "oops, it has 52 lemons", the frozen build still said
25. A later report now blocks the earlier number if it refers back,
opens with an unread aside, or may describe the same group. The fix
came after the freeze, so the fresh score of 4 is unchanged but no
longer blind for the current build.

**The learned readers do not decide anything here.** The design let
them settle an unclear item. Spelling, treebank and dictionary
evidence settled every item that was read, so their votes are only
recorded. This step is a gain from clause structure, not from bringing
a Python champion into Rust. No Python path was retired.

## Next

What still blocks the 33 unanswered numbers, most frequent first:

- An omitted "I": "picked up 12 eggs", "planted 14 tulips".
- Lists of different items sharing one place or holder.
- Other question forms: "what's the total number of", "beans only?",
  "remind me, how many", a verb in the past ("were").
- A category for its members: birds for hens and ducks. The pinned
  dictionary can witness that relation.
- "Plus" between amounts, and hyphenated words such as "t-shirts".

Then test older readers as proposers for these refused questions, with
this reader as the check. A new author must write that test.

The author was a Sonnet agent given only a description of the task.
Conversations and answers are in
[claims_blind.json](../../experiments/claims_blind.json), SHA-256
`c78dcd7464896a57c2bdb956feff71e6a31403ec4e5966b37b93eae872972073`.

```powershell
python scripts/ordinary_native.py --qualify
python tests/test_live_interfaces.py
cargo test --release --manifest-path experiments/rust_executor/Cargo.toml --test session -- --ignored
```
