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
