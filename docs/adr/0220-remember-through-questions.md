# 0220. Keep amounts through a question that was not read

Status: measured 2026-12-24. Not installed. A repair it led to is.

## Why

[0219](0219-questions-by-elimination.md) found that 17 of 32 unanswered
numbers in a new set had been read and then dropped by a later turn. Two
rules drop them:

- An unread question suspends every amount if it has a past verb, a new
  number or a subordinate clause, because it may report a change.
- A question without a question mark, and without "how many" near its
  start, is treated as a statement. An unread statement suspends
  everything.

## Design

- A sentence that opens with a question word followed by its verb ("what
  did I", "whats on"), or that inverts its subject and auxiliary ("did I
  say"), is a question with or without the mark.
- "And the lemons" is a question when it has no verb or number and names
  something held. Otherwise it stays a statement.
- An unread question leaves the amounts alone unless it may report a
  change. It then gets no answer, as now.
- Unread statements still suspend everything. They are not part of this.

| Level | When an unread question has a verb no amount was reported with |
|---|---|
| 1 | Suspends every amount. |
| 2 | Keeps them in doubt. Only a question about the reported event itself may be answered ("how many did I buy"), never a present state or a total. |
| 3 | Is ignored. The careless control. |

At levels 1 and 2 a new number, a condition, a correction, or a word
such as "more" or "left" still suspends everything.

## Predictions

The four opened sets have 152 numbers. The current build gets 43 right.

1. Level 1 gets 4 to 9 more right, none wrong.
2. Level 2 adds at most 2 to that, none wrong.
3. Level 3 gives at least 4 wrong on a new trap file.
4. At least half of the numbers lost to an unread question stay
   unanswered, because the later question is unread too.
5. A new author's set gains 1 to 4 numbers over the current build, none
   wrong.

## Bar

Install a level only with at least 4 more right on the opened sets and no
new wrong answer there, on any trap file, on SVAMP split into turns or in
the session tests. Choose level 2 over level 1 only if it gets more right.
Keep it only if a new author's set has no wrong answer and more right ones
than the current build gives.

## Measured

Scored on the final drafts. The 46 new traps are in
[recall_traps.json](../../experiments/recall_traps.json): 36 have no
settled number and 10 do. The levels are kept as
[recall_levels.patch](../../experiments/recall_levels.patch).

| Level | Right of 152 | Wrong | Traps right of 10 | Traps wrong of 36 |
|---|---|---|---|---|
| Installed before | 43 | 0 | 1 | 3 |
| 1 | 43 | 0 | 6 | 0 |
| 2 | 43 | 0 | 8 | 0 |
| 3 | 45 | 0 | 8 | 21 |

Level 3 also gives 2 wrong answers on another opened set.

**No level meets the bar of 4 more right, so none is installed.** No new
author was asked, because the bar on opened sets comes first.

| Predicted | Result |
|---|---|
| Level 1 gets 4 to 9 more right, none wrong | **Missed.** 0 more, none wrong. |
| Level 2 adds at most 2, none wrong | **Confirmed**, by adding 0. |
| Level 3 gives at least 4 wrong on the traps | **Confirmed.** 21. |
| At least half of the lost numbers stay unanswered | **Confirmed.** 2 of 17 are answered even if every unread question is ignored. |
| A new author's set gains 1 to 4 | **Not tested.** |

Forgetting was a symptom. The question that made the reader forget is
usually the one with the wanted number ("what did I pick up thursday"),
and the next one is just as free ("where the conference room is
concerned, what number of chairs went in?"). Remembering helps short,
regular questions, which is why it helps my traps and not other authors.

## A repair

The traps found 3 wrong answers in the installed build. "How many lemons
did I eat?" was read, had no answer, and left everything as it was. "How
many lemons do I have?" then got the count from before the eating.

Now an unanswered question that mentions an unreported event or a
further amount puts the claims in doubt. After that only the reported
event itself can be answered ("how many did I buy?"). This only ever
removes answers. It removes those 3 and no right one on the opened sets
or any trap file.

## Checks

All 89 session tests, the archive tests, the standard suites and the
interface test pass. All 7,000 public grades across chat, Rust and both
APIs equal the baseline. On 138 turns from the new traps, chat and both
APIs match Rust on every reply. SVAMP split into turns is unchanged at
3 right, none wrong.
