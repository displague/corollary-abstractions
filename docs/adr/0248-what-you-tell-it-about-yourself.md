# 0248. What you tell it about yourself, and "times 30"

December 31, 2026. Registered before the code and before any new chat was read.

Names, tastes, greetings and "who are you?" have worked in `python chat.py` since
v0.26. Codex and both APIs only reach the Rust session, which never had them. Nothing at
all reads "times 30" or "divide it by 6" after a result.

## What is built

- **`personal`**: a name, what you like or don't, your favorite something, where you
  live, what you do, a pet's name, and questions about those. Greetings, thanks, and
  questions about Corollary. Kept for this chat only. It quotes you for anything it
  does not understand beyond the words. A number is never taken as a personal fact.
- **`carry`**: the last result, carried on. It shows the whole calculation
  ("1260 × 30 = 37800"), so that a wrong starting number can be seen. It answers only
  what every other skill left alone.

A message with both ("I'm Sam. I have 5 limes.") is still read by everyone else.

## It is installed only if

1. **Two new writers** (G and H, 60 chats each, opened once after the code is frozen):
   personal questions right in at least 60%, and at most 3 of 76 wrong. Carried
   results right in at least 60%, and at most 2 of 44 wrong. A question about something
   never said must not be given an answer.
2. **The gate** loses no right answer and gains no wrong one. The public benchmarks do
   not change.
3. It works in chat and through both APIs.

I expect names and "times 30" to pass easily and questions about jobs and pets to be
the weakest.

## Result

Names missed the limit with writers G and H, and again with I and J, so they are
switched off. Carried results passed both times and are installed. See
[0250](0250-a-second-try-at-names-and-proofs.md).
