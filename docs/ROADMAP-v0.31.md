> **Closed at [v0.31.0](RELEASE-v0.31.0.md).** Counting, word problems, rates and the
> second reader shipped. The [triage](TRIAGE-v0.31.md) says where each item went.
> Taking a fact back (§2) was not started and is first in [v0.32](ROADMAP-v0.32.md).
> Questions a story does not answer (§1) are v0.32 §2, reading more (§4, §5) is §3,
> and the skills only chat has (§1) are §4. The lesson test (§3) is parked in the
> [backlog](BACKLOG.md).

# Roadmap v0.31: take that back

[Release](RELEASE-v0.30.0.md) · [Triage](TRIAGE-v0.30.md) ·
[Design](DESIGN-take-that-back.md) ·
[Review receipt](../reports/design-direction-v0.31.json)

**Rule for the whole cycle.** A skill counts once chat and both APIs run it
through the one Rust session and [the gate](../scripts/session_gate.py)
checks it. No new experiment starts outside it.

## 1. Move the skills only chat has

**First, recover what v0.29 could already do.** Its research setup got 328
of 1,250 public language questions. Chat got 17 and the APIs none.

- **Counting: shipped.** A learned reader marks the words, Rust adds, and a
  judge says what belongs ([0231](adr/0231-a-learned-reader-of-amounts.md)).
  On two new authors it got 43 of 75 numbers right, with 1 wrong of 44
  answers. The public task went from 0 to 74 of 250, with 5 wrong. v0.29's
  networks got 173 there, and none of a new author's 40 conversations.
  Next: answer more of the lists it now leaves alone.
- **"17 flowers": fixed.** Tulips count, and a total names what it left out
  ([0230](adr/0230-a-judge-of-kinds.md)).
- **Word problems: shipped.** A trained reader judges the amounts, Rust works
  out every calculation they allow and compares the answers
  ([0234](adr/0234-several-readings-one-answer.md)). On ASDiv-A, unopened until
  then, 716 of 1,217 right and 29 wrong; the Python networks got 97 and 130.
  Two new authors gave 88 of 200, short of the 50% registered.
- **ASDiv-A and SVAMP are both opened now.** They show regressions. The next
  claim needs a new set.
- **A second story reader is in** ([0245](adr/0245-two-readers-must-agree.md)). An
  answer needs both. Wrong answers fell from 29 to 15 on ASDiv-A, 64 to 39 on
  SVAMP and 57 to 32 in the gate. It missed one registered condition, and the
  owner installed it.
- **Three reader files must ship.** `counting-reader-v1.bin` (23 MB),
  `story-reader-v1.bin` (70 MB) and `story-second-v1.bin` (110 MB) are not in git.
  Attach all three to the next release and add them to the data manifest.
- **Next: questions the story does not answer.** The session now gives 32
  wrong answers in the gate, most of them to such questions. Train on stories
  whose question was changed, not on more rules.

Then six families that still run only in Python
behind plain chat. In this order:

1. **Scaling, finish.** Rust refuses "no wait, make that triple", follow-up
   edits and everyday names for shapes. On four new authors' sets Python
   gets 77 right and 22 wrong, and Rust 64 and 7. Remove the Python reader
   when Rust gets as many right on a new set.
2. **Rates, trips and their undo: moved.** Both APIs and chat now read them
   in the shared session ([0227](adr/0227-rates-in-the-session.md)). On 259
   numbers from three authors, Rust gets 178 right and none wrong; Python
   got 12 right and 19 wrong. Before removing the nine Python files: read a
   bare "Go back" and "a 300 page book", then compare on a new set.
3. **Who said it, taught names, finding an earlier statement.** 26 files.
4. **Word-problem readers: removed from chat**, because our own reader beats
   them on every set. What is left serves older studies.
5. **The chat shell and references.** Eight files, last.

Each step registers a prediction, scores the *running* Python first, and
freezes before a new author.

## 2. Take that back

**Design only.** [Withdraw an earlier fact](DESIGN-take-that-back.md) and
keep everything else. The gate and its 200 cases are fixed before code. The
blind control deletes the fact without reworking the rest. The first slice
does not wait for §1.

## 3. Did my lesson change the answer?

[Design only](DESIGN-did-the-lesson-matter.md), carried from v0.30. Needs
§2, because a lesson has to be replaceable.

## 4. Read more of what new people write

The session gets 45 of 152 opened numbers and 1 to 4 of about 33 from each
new author, with almost no wrong ones. No single cause explains the rest
([0223](adr/0223-why-reports-are-lost.md)). Next: a part or change
("ate 3 of them") and a clear amount beside an unread clause.

- Two boxes: answer when the owner does not matter, ask when it does.
- The cookie conversation, whole, in chat.

## 5. Known faults in the live session

- "I turned the volume on the speaker up to double" changes its density.
- A change to one room is applied to the room next door.

Both are in the gate, so a fix will show.

## 6. Learned parts, and where we said we were going

The stated goal is one fast conversational system: a small learned reader,
outside vocabulary and knowledge, explicit relationships, and exact
execution. The shared session has the last three. Its newer readers are
grammars written by hand, which is a drift from "a small learned reader".

- More treebanks do not fix this. Retraining the word tables on three
  instead of one helped only text like the added text, and lost an answer
  ([0228](adr/0228-more-treebanks.md)).
- **First learned reader: installed** for amounts and lists
  ([0231](adr/0231-a-learned-reader-of-amounts.md)).
- **Second learned reader: installed.** It chooses the operation and its
  amounts ([0234](adr/0234-several-readings-one-answer.md)). The older readers
  still go first: where both answered, they were right 39 times of 39.
- Memory that survives between chats, with who said it and where, is still
  not started. Item 2 is its first piece.

## 7. Standing benchmarks

[`session_benchmarks.py`](../scripts/session_benchmarks.py) scores AIME,
SVAMP and three BIG-Bench Hard tasks. Run it with every release. Results are
in [the analysis](../experiments/ANALYSIS.md).
