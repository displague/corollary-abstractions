# 0247. Keep what was said through a message that has nothing to do with it

December 31, 2026. Registered before the code and before any new chat was read.

"I have 9 lemons and 4 limes." A word problem about eggs. "How many limes do I have?"
No answer. A name does the same: "My name is Sam." The reader of reported amounts drops
everything when a message is not fully read, because the message may have changed
something. It cannot tell "Bea took everything" from "My name is Sam".

[0218](0218-keep-what-was-read.md) kept the readable half of a half-read message and was
not installed. This is narrower: the message that was not read adds nothing, and what
stood before it stays only if the message cannot touch it. It is the first step of
[v0.32](../ROADMAP-v0.32.md).

## The rule

An unread message leaves an amount standing only if all of these hold.

- It does not point back: them, those, it, the rest, everything, all, half, more, another.
- It names nothing that is, contains or may be a kind of what was reported, nor its
  holder or place.
- If it has a number, the number has its own noun.
- If it has no number, it is a question or says what something is. "I dropped my bag"
  still clears.

After such a message no total is given, because an unread amount may belong to it.

## It is installed only if

1. **Two new writers**, chats opened once after the code is frozen. Where the message in
   between changes nothing: at least 40% of the final questions right, and at least twice
   as many as v0.31.0. Where it changes or may change the amount: at most 2 more wrong
   answers than v0.31.0.
2. **The gate** loses no right answer and gains no wrong one.
3. The public benchmarks do not change. Each is a single message, so they cannot.

I expect 2 to need repairs and 1 to be close on the 40%.

## First result: not installed

120 chats by writers A and B, opened once.

| | v0.31.0 | First version |
|---|---|---|
| Nothing changed: right | 7 of 60 | 17 of 60 (28%) |
| Nothing changed: wrong | 0 | 0 |
| Changed or unclear: wrong | 2 | 2 |

It is safe and more than twice as good, but **misses the 40%**. With nothing at all in
between, 37 of the 60 are answered, so the rule kept 17 of the 37 it could have kept.
It stopped sums with no question mark, "what's 6 times 45", "$15 an hour" and "it's
pouring". Those chats are practice material from here on.

The second version lets a question pass if it brings an amount of its own, and lets "it"
pass where it is the weather. It is judged on two new writers, C and D, **by the same
three rules**. Registered before their chats were opened.

## Second result: not installed

120 chats by writers C and D.

| | v0.31.0 | Second version |
|---|---|---|
| Practice chats (A, B), nothing changed: right | 7 of 60 | 28 of 60 |
| **New chats (C, D), nothing changed: right** | 6 of 60 | **12 of 60 (20%)** |
| New chats, nothing changed: wrong | 0 | 0 |
| New chats, changed or unclear: wrong | 4 | 4 |

The lists of words fitted the practice chats and little else. "Call me Marcus from now
on" was stopped for its "now". There is no end to such lists, so there is no third one.
Both versions are removed.

## The third version: say what was not read

The session need not decide whether a message changed an amount. It can keep the amount
and be open about the message.

> You told me 4 limes. I couldn't tell whether this changes that: "My sister is flying in
> on Friday."

- A message that another skill answered from the message's own amounts, and that names
  nothing reported, was read. The amount stands and is given plainly.
- Any other unread message is kept with the amount and quoted when it is asked for.
- This is offered only where the session would otherwise have no reply, so it cannot
  replace an answer.

**It is installed only if**, on two more writers, E and F, opened once after the code is
frozen:

1. Where nothing changed, and v0.31.0 answers with nothing in between, at least 90% of the
   replies give the right number, plainly or with the note.
2. Where the amount changed or may have, there are no more plain wrong answers than in
   v0.31.0, and no old amount is given without quoting what came after it.
3. The gate loses no right answer and gains no wrong one, and the benchmarks do not change.

## Third result: installed

The rule grew more general while it was built, before E and F were opened. The amounts
were first kept beside the skill that reads them, which gave 62 of 80 on the practice
chats: some of those questions are answered by another skill. Now, when nothing answers a
question, the session asks it again without the messages that were not read. That serves
every skill and gave 76 of 80. "Practice" is A to D.

| Writers E and F, 120 chats | v0.31.0 | Installed |
|---|---|---|
| Nothing changed: right | 2 of 60 | **38 of 60** |
| ...of the 40 answered with nothing in between | 2 | **38 (95%)** |
| Nothing changed: wrong | 0 | 0 |
| Changed or unclear: plain wrong | 6 | 6 |
| Changed or unclear: old amount, with the note | 0 | 19 |

Most replies carry the note: 32 of the 38. Three of the 60 changed chats got a note beside
an amount that was still right.

Two older tests caught a fault first. Leaving out "2+2" brought back an "if" and an open
choice that the calculation had ended. Calculations now stay, only questions are asked
again, and nothing that rests on an "if" or a choice is given this way.

The six older wrong answers are not repaired: "Sorry, I miscounted, it was 16" still
gives the first number. All 360 chats are now in the Rust tests
([keep.tsv](../../experiments/rust_executor/tests/keep.tsv)).

A trial in chat found one more fault that no writer met: an earlier question, "How many
limes do I have?", was quoted as if it could have changed the lemons. Questions answered
from the reports now stay in, like calculations. Repaired after E and F were opened; the
360 chats give no fewer right answers and no more wrong ones.
