# 0222. Choose a held question by meaning

Status: registered 2026-12-29, before any code.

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
