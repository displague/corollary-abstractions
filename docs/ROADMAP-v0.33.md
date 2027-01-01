# Roadmap v0.33: does that answer it?

[Release](RELEASE-v0.32.0.md) · [Triage](TRIAGE-v0.32.md) ·
[Design](DESIGN-does-it-answer.md) ·
[Receipt](../reports/design-direction-v0.33.json)

**Rules for the whole cycle.** A skill counts once chat and both APIs run it through
the one Rust session and [the gate](../scripts/session_gate.py) checks it. What misses its
bar is not installed.

## 1. Does that answer it?

Chosen first by the owner.

1. **Tried once, missed by one answer, not installed** ([ADR 0254](adr/0254-does-it-answer.md)).
   **The answer-checking reader** ([design](DESIGN-does-it-answer.md)). Count how often the
   right sentence is among those found, then train, then test on new questions.
2. The same reader on stories that do not settle their question (v0.32 §2).
3. **Composed replies.** A suggestion, a sentence with a given word, a kind word. Three
   rounds of patterns left good replies at a third. No design yet, and no fourth round.
4. Live search for current events, asked for by the owner. It sends the question to another
   computer, so it is off until turned on, and says each time that it looked.
5. The laws people ask for that `data/` lacks, through the seeds.

## 2. Take that back

[Design](DESIGN-take-that-back.md), unchanged. Its prerequisite shipped.

1. Withdraw one message by its number, for reported amounts, in chat and both APIs.
2. Then in your own words, then the cookie conversation.

If the first slice is not decided in this cycle, both go to the backlog.

## 3. Read more of what new people write

- Counting: 74 of 250. It leaves alone most lists it could answer.
- Two boxes: answer when the owner does not matter, ask when it does.
- "The volume on the speaker" and a change to the room next door are answered wrongly.
- The next public test must be new. SVAMP and ASDiv-A are both opened.

## 3b. What earlier releases could do

A [review of every release](REVIEW-what-was-lost.md), asked for by the owner, lists twelve
things once possible and not askable today. The small ones come first: answering "which one?",
what a law is a special case of, whether it is proved, where an answer came from, editing a
scaling answer, and carrying it to another formula. Wrong answers still open are listed there.

## 4. Remove the Python that Rust has outgrown

1. The nine rate files, after "Go back" and "a 300 page book" are read.
2. Scaling: "no wait, make that triple".
3. Square roots, |x|, primes and 2^n in claims.
4. Who said it, taught names, earlier statements (26 files), then the chat shell (8).

## 5. Standing checks

Run [`session_benchmarks.py`](../scripts/session_benchmarks.py) with every release, and try
the [Codex steps](CODEX.md) by hand.
