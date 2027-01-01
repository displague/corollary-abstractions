# Design: does this sentence answer that question?

Written 2027-01-01, before any code or data. [Plan](ROADMAP-v0.33.md)

## What forced it

Asked how many bones a body has, the program quoted "the adult skull is normally made up of
28 bones" ([0253](adr/0253-knowledge-of-the-world.md)). Every word fits. Of 80 questions, 21
got such a quotation. A nearer match removed 7 of them, and the other 14 score as high as
right answers. Nearness in meaning is not the same as answering.

v0.31 found the same fault in stories: the reader picks a calculation for a question the
story does not settle ([0245](adr/0245-two-readers-must-agree.md)).

## What is built

One small reader that takes a question and a sentence together and says which words of the
sentence answer, or that none do. The present search proposes up to 32 sentences. The reader
chooses, and may refuse them all. The reply still quotes the sentence and its article.

- It starts from a network we already run in Rust (all-MiniLM-L6-v2).
- It practises on questions people wrote about Wikipedia, a third of which have no answer.
- It runs in the one Rust session.

## What it must beat

New questions by two new writers, opened once. The old search runs on the same questions.

- Right: no fewer than the old search.
- Beside the point: **at most half** of the old search's, and at most 10% of questions.
- Unanswerable questions answered: at most 2 of 20.
- Gate and benchmarks: nothing lost, nothing newly wrong. An answer within a second.

**On a miss it is not installed.**

## What would defeat it

- **The blind control.** A reader that sees the sentence and only the question's first two
  words. If it does as well, the reader has learned what answers look like and not whether
  they answer.
- **The search.** If the right sentence is rarely among the 32, no reader can find it. That
  is counted first, before training.
- **The practice.** Its unanswerable questions were written to look answerable. If the
  reader passes on those and fails on ours, they were the wrong lesson.

## If it works

The same reader is asked whether a *story* settles its question. That is the open half of
v0.31's fault, and has its own registration and its own new stories.
