# 0217. Read clipped reports and questions, then test older proposers

Status: registered 2026-12-24, before code.

## Why

[0216](0216-claims-per-amount.md) read 4 of 37 numbers from a new
author. Four forms cause most refusals: an omitted "I", lists that
share a place or holder, questions other than "how many ... are", and
a category asked for by name ("birds" for hens and ducks).

The older Python assemblies were replayed on both opened sets, 88
questions. The composed one gives 3 right numbers, 29 wrong and 56
refusals. The people reader gives the same score.

## Design

- A clause that opens with a past verb and no subject is the
  speaker's. A form that could be an instruction ("put 6") is not.
- A list with an explicit item for every amount needs no place.
- A category matches its members through the pinned dictionary, only
  for groups listed together, never for people, who can overlap.
- A question may ask for "the number of", name only the item, or open
  with a request such as "remind me". Every word must still be used.
- Older readers propose a number for questions the session refuses
  while it holds claims. The proposal counts only if exactly one claim,
  or a sum of separate claims, gives that number. It must be right far
  more often than wrong to be worth installing.

## Predictions

1. Of the 84 opened numbers at least 30 are right (now 12), none wrong.
2. Every session test and all 24 earlier answers survive.
3. A new author's 30 conversations give at least 10 right, none wrong.
4. Older proposals add at most one right answer and pass at least as
   many wrong ones. If so, none is installed.
5. SVAMP split into turns stays at zero wrong.
