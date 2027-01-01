# 0250. A second try at names and proofs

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
