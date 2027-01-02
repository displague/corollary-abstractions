# Roadmap v0.34: which is taller?

[Release](RELEASE-v0.33.0.md) · [Triage](TRIAGE-v0.33.md) ·
[Design](DESIGN-which-is-taller.md) ·
[Receipt](../reports/design-direction-v0.34.json)

**Rules for the whole cycle.** A skill counts once chat and both APIs run it through
the one Rust session and [the gate](../scripts/session_gate.py) checks it. What misses its
bar is not installed. New questions are checked against every earlier set **before** they are asked.

## 1. Which is taller?

[Design](DESIGN-which-is-taller.md). Say something that no source says, from two that do.

1. By hand, 20 pairs: does it get both single answers right? Fewer than 10, and the single questions
   come first.
2. Then the slice, its blind rival and its gate.

## 2. The laws people ask for

Through the seeds: momentum, weight, electric power, the laws of cosines and sines, Boyle's law, the
binomial theorem. Two formulas joined through a shared quantity ("why does it get hotter?") waits
for these.

## 3. Stories that leave their question open

The reader of v0.33 says whether a sentence answers. Does a *story* settle its question? All stories
with one fact are opened, so this needs new ones.

## 4. Look it up now

Live search for current events, asked for by the owner. It sends the question to another computer, so
it is off until turned on, and says each time that it looked.

## 5. Read more of what new people write

- Misspelled names, and questions from the other end: "Which instrument has 88 keys?"
- Counting: 74 of 250. It leaves alone most lists it could answer.
- Two boxes: answer when the owner does not matter, ask when it does.
- From [the review](REVIEW-what-was-lost.md): reports kept apart from facts, your own name for a
  quantity, naming the assumptions used.
- The next public test must be new. SVAMP and ASDiv-A are both opened.

## 6. Remove the Python that Rust has outgrown

1. `scale_chat.py` and what only it uses, since the follow-ups are in Rust.
2. The nine rate files, after "Go back" and "a 300 page book" are read.
3. Square roots, |x|, primes and 2^n in claims.
4. Who said it, taught names, earlier statements (26 files), then the chat shell (8).

## 7. Standing checks

Run [`session_benchmarks.py`](../scripts/session_benchmarks.py) with every release, and try
the [Codex steps](CODEX.md) by hand.
