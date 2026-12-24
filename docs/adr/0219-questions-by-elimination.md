# 0219. Match a question to held amounts by elimination

Status: registered 2026-12-24, before code. Install only if it passes
the bar below.

## Why

[0218](0218-keep-what-was-read.md) found that for 45 of 87 unanswered
numbers the session already holds the amounts it needs. (Corrected
below: it is 31.) The question
reader wants a known sentence form and refuses the rest.

## Design

This step runs only when the existing question reader declines.

- Every held claim starts as a candidate. A content word of the question
  supports the claims it describes: the item, its kind, a describing
  word, the holder, the place or the action.
- A word that supports some claims rules out the others. Answer when
  one is left. The reply still quotes its clause.
- Asking for the whole ("altogether", "sum", "add up") keeps every
  candidate, and they must be separate groups by the existing check.
- Decline on a comparison, a negation, an exclusion, a condition, a
  change after the report, or another person than the claim's.

| Level | A content word that supports no claim |
|---|---|
| 1 | Declines, unless the word only asks ("count", "say"). |
| 2 | As 1, but the main verb may differ if the person matches. |
| 3 | Is ignored. The careless control. |

Older readers get a narrower job: the operation and operand readers may
choose among held claims for questions level 1 declines. They supply
addresses, never a number.

## Predictions

1. Level 1 answers 10 to 20 more of the 87, none wrong.
2. Level 2 adds at most 5 more, with at least one wrong on the traps.
3. Level 3 gives at least 8 wrong on the traps.
4. The readers choose correctly for fewer than half of the questions
   level 1 declines, and also choose where no answer is settled.
5. A new author's set gains fewer answers than the opened sets
   suggest: 7 to 12 of about 33, none wrong.

## Bar

Install a level only with at least 10 more right on the opened sets and
no new wrong answer on those sets, both trap files, SVAMP split into
turns or the session tests. Keep it only if a new author's set has no
wrong answer and more right ones than the current build gives.

## Measured on opened sets

Frozen here, before a new author writes anything.

| Level | Right of 117 | Wrong | Traps wrong | SVAMP turns | Session tests |
|---|---|---|---|---|---|
| Installed before | 30 | 0 | 0 | 0 right, 0 wrong | pass |
| 1 | 40 | 0 | 0 | 3 right, 0 wrong | pass |

Level 1 meets the bar exactly, after draft bugs were fixed against sets
already opened. The new set decides whether it stays. The traps are in
[question_traps.json](../../experiments/question_traps.json).
