# 0220. Keep amounts through a question that was not read

Status: registered 2026-12-24, before any code.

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
