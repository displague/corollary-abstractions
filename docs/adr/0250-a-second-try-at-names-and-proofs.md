# 0250. A second try at names and proofs

> Names were switched on by the user on January 1, 2027. See [0251](0251-one-rust-program.md).

December 31, 2026. Registered before writers I and J were read.

## What the first try found

Writers G and H were opened once, on commit `c14af02`.

| | Needed | Got | |
|---|---|---|---|
| Carried results | 60% right, at most 2 of 44 wrong | 37 right (84%), 0 wrong | passed |
| Names, tastes, self | 60% right, at most 3 of 76 wrong | 43 right (57%), 4 wrong | **missed** |
| Claims | a verdict on 40%, none wrong | 55 right of 100, **1 wrong** | **missed** |

- **The wrong verdict.** "If p or q holds and p is false, must q be true?" was read as
  "not (p or q and p)". A word it did not know was inside a part that was denied as a
  whole.
- **37 of the 44 unread claims** had a second sentence such as "Check it, please."
- **The 4 wrong personal answers** repeated something the person had taken back
  ("forget that", "no, it's autumn really") in words that were not read.

## What changed

- A request beside a claim is set aside. Anything else beside it still stops the reading.
- "p and q is false" is about both only when nothing else stands between.
- Every way to group a claim is tried. If they disagree, it asks which one is meant.
- "Forget that" and "no, it's ..." change the last thing said about the person. If such a
  message cannot be read, the next answer quotes it and asks.
- "You haven't told me" became "I don't know". The first may be false when a message was
  not read.
- A calculation may be asked in words: "what's 144 divided by 12?"

G and H are practice material from here on.

## It is installed only if

The same limits as before, on writers I and J, opened once after the code is frozen:
personal at least 60% right and at most 3 of 76 wrong; carried at least 60% right and at
most 2 of 44 wrong; a verdict on at least 40% of 100 claims and **none wrong**. The gate
loses nothing and gains nothing wrong, and the public benchmarks do not change.

A writer's own label may be wrong. Each such case is listed here with the reason, not
quietly changed.

## Result

Writers I and J were opened once, on commit `06485b9`.

| | Needed | Got | |
|---|---|---|---|
| Claims | a verdict on 40, none wrong | **70 of 100, none wrong** | passed |
| Carried results | 27 of 44, at most 2 wrong | **40, none wrong** | passed |
| Names, tastes, self | 46 of 76, at most 3 wrong | **38, none wrong** | **missed** |

The gate gained nothing wrong and lost nothing, with names on.

**Claims and carried results are installed. Names are built in and switched off.**
`COROLLARY_NAMES=on` turns them on. The Python that `chat.py` falls back to gets 15 of the
same 76 right and 1 wrong.

**More phrases are not the way on.** Fixes that took G and H from 43 to 73 of 76 took new
writers to 38. People say where they live as "now im over in Ghent for my phd".

**Picking the earlier message by meaning is not enough either.** With the installed MiniLM,
the nearest earlier message held the answer in 49 of 72 used chats. The first message held
it in 43. The idea was dropped and its code removed.

**Found after the reading:** one run of the kept claims lost about 48 verdicts because Lean
ran out of its 8 seconds, and each loss was remembered as "can't be proved". Running out
of time is now tried once more, never remembered, and said in the reply.
