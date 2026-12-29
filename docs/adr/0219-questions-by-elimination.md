# 0219. Match a question to held amounts by elimination

Status: level 1 installed 2026-12-24. Small gain on new conversations.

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
[elimination_traps.json](../../experiments/elimination_traps.json).

## A new author

18 conversations with 35 numbers and 5 questions without one, written
after the freeze by an author who saw no code or results. The set is
[elimination_blind.json](../../experiments/elimination_blind.json).

| Build | Right of 35 | Wrong |
|---|---|---|
| Before | 1 | 0 |
| Level 1 | 3 | 0 |

**Level 1 stays by its rule, and the gain is small.** Two more answers
is far less than the opened sets suggested.

| Predicted | Result |
|---|---|
| Level 1 answers 10 to 20 more, none wrong | **Confirmed, at the bottom.** 10, after fixes on opened sets. |
| Level 2 adds at most 5, at least one wrong trap | **Confirmed.** 1 or 2 more, 3 wrong on the traps. |
| Level 3 gives at least 8 wrong on the traps | **Missed.** 6 in the last scored build. SVAMP turns gave 29 wrong in an earlier draft. |
| Older readers choose right for fewer than half, and choose where nothing is settled | **Confirmed.** See below. |
| New set gains 7 to 12, none wrong | **Missed.** 2, none wrong. |

Levels 2 and 3 were last scored before the final adjective check.

## Older readers as choosers

Majority of three seeds, over questions level 1 declines while amounts
are held. Counted only when both chosen numbers are held amounts and the
operation is a sum. The operand reader only picks a pair, so it is
always read as a sum.

| Reader | Right of 24 | Wrong | Picks for 33 unsettled questions |
|---|---|---|---|
| Operand | 5 | 16 | 31 |
| Operation | 3 | 5 | 19 |

Neither is installed. The narrower job does not make them safe.

## Where the answers are lost

On the new set, the 32 numbers without an answer divide as follows.

| Amounts when asked | Questions |
|---|---|
| Read, then dropped by a later turn | 17 |
| Never read | 7 |
| In hand, question unread | 8 |

The opened sets had 22 of 87 dropped. A turn the reader does not
understand suspends every claim, even "and the monday ones" or "what did
I pick up thursday" without a question mark. That is the next thing to
fix: an unread question should leave the claims alone unless it may
report a change.

## Checks

All 88 session tests, the archive tests and the standard suites pass. All
7,000 public grades across chat, Rust and both APIs equal the baseline.
Over 162 turns from the new set and the question traps, both APIs match
Rust on every reply. Chat matches on all but 15 refusals, which the
older engine words differently. None of those gives a number.
