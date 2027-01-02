> **Closed at [v0.33.0](RELEASE-v0.33.0.md).** The answer-checking reader (§1.1) and the six small
> features of §3b shipped. The [triage](TRIAGE-v0.33.md) says where each item went. Taking a fact
> back (§2) is in the [backlog](BACKLOG.md). The rest is [v0.34](ROADMAP-v0.34.md).

# Roadmap v0.33: does that answer it?

[Release](RELEASE-v0.32.0.md) · [Triage](TRIAGE-v0.32.md) ·
[Design](DESIGN-does-it-answer.md) ·
[Receipt](../reports/design-direction-v0.33.json)

**Rules for the whole cycle.** A skill counts once chat and both APIs run it through
the one Rust session and [the gate](../scripts/session_gate.py) checks it. What misses its
bar is not installed.

## 1. Does that answer it?

Chosen first by the owner.

1. **Done: the answer-checking reader, beside the rules** ([ADR 0256](adr/0256-both-searches.md)).
   Alone it missed its bar by one answer ([ADR 0254](adr/0254-does-it-answer.md)). Together they are
   right on 42 of 80 new questions where the rules were right on 35. v0.33.0 carries the two
   files, with their notices.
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
things once possible and not askable today. **The six small ones are done**
([ADR 0255](adr/0255-go-on-about-it.md)): 23 of a new writer's 60 follow-ups were good at first, and
most of the rest ask for laws the library lacks (§1.5). Wrong answers still open are listed there.

## 4. Remove the Python that Rust has outgrown

1. The nine rate files, after "Go back" and "a 300 page book" are read.
2. Scaling: "no wait, make that triple".
3. Square roots, |x|, primes and 2^n in claims.
4. Who said it, taught names, earlier statements (26 files), then the chat shell (8).

## 5. Standing checks

Run [`session_benchmarks.py`](../scripts/session_benchmarks.py) with every release, and try
the [Codex steps](CODEX.md) by hand.
