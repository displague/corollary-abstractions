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

## Results

| Predicted | Result |
|---|---|
| At least 30 of 84 opened numbers, none wrong | **Missed.** 26, none wrong. |
| Session tests and 24 earlier answers survive | **Confirmed.** |
| At least 10 right from a new author, none wrong | **Missed.** 4 of 33, none wrong. Build before: 2. |
| Older proposals add at most one, with as many wrong | **Confirmed on the opened sets.** 1 right, 5 wrong. |
| SVAMP split into turns has no wrong answer | **Confirmed.** None answered in 1,000. |

The frozen build is `d4cae4e`. It kept 14 of 37 fresh statements, the
build before it 10. The nearest-amount baseline gives 23 right and 13
wrong on the same 37 questions.

All 1,750 public grades match main in chat, Rust and both APIs. The 74
fresh turns get the same reply from Rust and both APIs. Chat differs
only on 38 refusals, which it hands to the older engine.

**Adding forms does not carry over.** The rules took opened numbers
from 12 to 26 of 84 and unseen ones from 2 to 4 of 33. Each new author
brings other wording. Stop adding forms one at a time.

**Refused reports looked like the bottleneck.** Corrected in
[0218](0218-keep-what-was-read.md): over all three sets, unread
questions block more. On the fresh set the session
held no claims at all for 25 of the 33 questions it refused. One
unread word in a message discards every amount in the conversation.

**No older assembly is installed.** On all three sets the composed
reader proposes 7 right and 29 wrong numbers for refused questions.
Matching a proposal to one claim, or one sum, still lets 8 wrong ones
through and only 2 right. A number that happens to match is not
evidence. The people reader scores the same. The default and
participant assemblies propose nothing.

## Next

Keep what was read. Hold each readable claim and mark the words that
were not read, with what they could change: an item, a holder or
everything. Refuse only when an unread part could change the answer.
"This morning" or "lol" should not discard "fourteen tulip bulbs
along the fence". "Two of them died" still must.

Measure that first as an ablation on the three opened sets, counting
both the answers it recovers and the wrong ones it lets through.

The author was a Sonnet agent given only a description of the task.
Conversations and answers are in
[forms_blind.json](../../experiments/forms_blind.json), SHA-256
`f896ad2f6617015289a1f053187f5b89e39ccd531cbd70dacc77c57e56369f28`.

```powershell
python scripts/ordinary_native.py --qualify
python tests/test_live_interfaces.py
cargo test --release --manifest-path experiments/rust_executor/Cargo.toml --test session -- --ignored
```
