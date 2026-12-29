# 0222. Choose a held question by meaning

Status: measured 2026-12-29. Not installed, and not worth porting.

## Why

[0220](0220-remember-through-questions.md) found that the session often
holds the right amounts but cannot read the question. The older readers
chose badly when offered held amounts ([0219](0219-questions-by-elimination.md)).
Search by meaning ([0081](0081-dictionary-search.md)) was never tried in
chat. If it works in Python, it is worth porting to Rust. If not, a port
would only make it fail faster.

## Design

- It runs only where the session holds amounts and could not read the
  question.
- Rust lists what it could answer: each held amount, and each total its
  own checks allow. Each entry has its words and its finished reply.
- The frozen MiniLM encoder scores the question against each entry. It
  picks one or none. It never supplies a number.
- Rust then gives the reply it prepared. A matched question no longer
  makes the session drop its amounts. An unmatched one acts as now.
- No training. One minimum score and one minimum lead over the next entry
  are set on opened sets.

| Level | Rust's checks on the question |
|---|---|
| 1 | Refuses a negation, comparison, condition, further amount, unreported event, another person, a present state after a change, or a pick that a word in the question rules out. |
| 2 | As 1, but the encoder judges unreported events ("eat" against "bought"). |
| 3 | None. The careless control. |

Two choosers that know no meaning are scored the same way: shared words,
and always the latest entry.

## Predictions

1. With no minimum, the encoder picks the right entry for 50 to 70% of
   settled questions whose answer is on the list.
2. With no minimum and no checks, it also picks an entry for every
   unsettled question, so at least 15 trap answers are wrong.
3. At level 1, with minimums that allow no wrong answer on opened sets and
   traps, it adds 5 to 12 right answers to the 43 of 152.
4. Level 2 needs higher minimums and ends with fewer right than level 1.
5. Shared words add fewer than the encoder at the same standard.
6. A new author's set gains 1 to 4 right answers. A wrong one is about as
   likely as not, because "limes" is close in meaning to "lemons".

## Bar

Go to a new author only with at least 10 more right on the four opened
sets, more than shared words adds, and no new wrong answer there, on any
trap file or on SVAMP split into turns. Port to Rust only if the new set
has no wrong answer and more right ones than the current build gives.

## Measured

Full conversations, where a pick also keeps the amounts for later turns.
The opened sets have 152 numbers, of which the current build gets 43
right and none wrong. The trial is
[question_meaning.py](../../experiments/question_meaning.py). The session
change is kept as [question_meaning.patch](../../experiments/question_meaning.patch).

| Chooser at level 2 | Opened right | Opened wrong | Traps wrong |
|---|---|---|---|
| Meaning, no minimum | 58 | 4 | 54 |
| Shared words, no minimum | 57 | 5 | 54 |
| Always the latest entry | 58 | 4 | 55 |
| Only if one entry is left | 56 | 2 | 32 |
| Meaning, minimum 0.5 | 53 | 1 | 28 |
| Meaning, minimum 0.86, lead 0.15 | 46 | 0 | 2 |

Level 1 with no minimum gets 47 right, 4 wrong and 20 wrong on the traps.
Level 3 gets 65 right, 27 wrong and 92 wrong on the traps. In a single
pass, no minimum at any level allowed even one right answer without a
wrong one somewhere.

**The bar is missed. No new author was asked and SVAMP was not run.**

| Predicted | Result |
|---|---|
| Picks the right entry for 50 to 70% of listed answers | **Confirmed.** 20 of 32. But shared words also gets 20. |
| At least 15 traps wrong with no minimum and no checks | **Confirmed.** 92. |
| Level 1 adds 5 to 12 with none wrong | **Missed.** 0. |
| Level 2 ends with fewer right than level 1 | **Missed.** Both add 0 at that standard. With no minimum it gets 58 against 47. |
| Shared words adds fewer at the same standard | **Missed.** Both add 0. |
| A new author's set gains 1 to 4 | **Not tested.** |

## What it shows

**The encoder adds nothing here.** The 15 extra right answers come from
Rust's list and its checks. Taking the latest entry does as well.

**Closeness in meaning is the wrong test.** "How many lemons arent on the
shelf" scores 0.96 against the lemons on the shelf. "How many lemons did I
eat" scores 0.83 against "I have how many lemons". Correct matches such as
"what did i pick up thursday" score 0.42. The hard part is noticing that
the question asks for something nobody said, not finding the nearest
amount.

A larger encoder of this kind has the same objection. Something that
judges whether the report settles the question would be a different test.

## Where the 109 unanswered numbers are lost

| | Numbers |
|---|---|
| Nothing was read from the report | 38 |
| Some amounts were read, not the needed ones | 9 |
| The needed amounts were read, then dropped, or a total or difference was not offered | 38 |
| The answer was on the list | 24 |

This is generous: any sum of up to four held amounts, or a difference of
two, counts as having them. So at least 47 are lost before any question.
(Corrected from 48. [0223](0223-why-reports-are-lost.md) sorts them by
cause.)

## Limits

- The first draft's checks missed "arent", "will" and "in all". They were
  repaired after the first sweep, on these same sets. That favours the
  encoder, and it still fails.
- A few trap replies counted wrong are harmless, such as 9 for "whats
  on the shelf". They do not change the result.
- Entry wording was tried three ways, with the same first choices right.
- Run with Python 3.14, Torch 2.10 and Transformers 5.13, not the 5.2 of
  0081. The encoder files are the same, checked by digest.
- No installed code changed, so the session tests were not needed.
