# 0254. A reader that checks whether a sentence answers

Status: registered 2027-01-01, before any training.
[Design](../DESIGN-does-it-answer.md) · [Before it](0253-knowledge-of-the-world.md)

## Counted first: can the search find the answer?

`COROLLARY_WORLD_TRACE=all` prints the sentences a reader would choose from, up to 32. On
the 80 opened questions of 0253, a sentence holding the wanted words is among them for
**47**. The program quotes a right one for 35 or 36.

- A perfect reader gains at most about 11 right answers. Most of its worth is in refusing.
- For the other 33 no reader helps unless the search offers more.

Much of that is our own doing. Before anything is ranked, rules stand in for a reader: a "how
far" sentence must hold a length, and the rarest word must be there. Without those rules, and
keeping every sentence that shares a fifth of the question:

| Sentences kept | Holding the wanted words, of 80 |
|---:|---:|
| 32, with the rules | 47 |
| 32, without | **57** |
| 64 | 57 |
| 128 | 58 |

So the reader replaces the rules and reads 32 sentences. More would cost time and find nothing.

The count is by words, so it is rough both ways: "Paris: the Louvre is a museum with ... the
Mona Lisa" counts for "where is it kept", and "no" never counts.

## Order of work

1. Train the reader on SQuAD 2.0 (CC BY-SA 4.0), and the blind control beside it.
2. Run it in the Rust session without those rules, freeze, and open two new writers' questions once.

## Installed only if

On 80 new questions and 20 that nobody can answer, with the old search run on the same ones:

| | Needed |
|---|---|
| Right | no fewer than the old search |
| Beside the point | at most half of the old search's, and at most 8 of 80 |
| Unanswerable, answered | at most 2 of 20 |
| Blind control (first two words of the question only) | clearly worse than the reader |
| Gate and public benchmarks | nothing lost, nothing newly wrong |
| Time | an answer within a second |

If it misses, it is not installed.

## What was built, before the two new sets were opened

- **Two readers.** MiniLM reads 32 sentences, and MPNet reads the 14 best of them again. On
  3,000 held-out SQuAD questions the first picks the right sentence 89% of the time. The blind
  control, which sees two words of the question, has 56%.
- **Agreement.** Another sentence with the same answer adds to its score, for three at most.
- The old rules are a price now, and no longer a ban.
- The weights are round numbers. Fitted ones did worse on the half they were not fitted to.

On 98 opened questions this has 65 right and 6 wrong at the bar chosen. Nearness alone had 42
and 21, and the two readers without agreement 51 and 7. The bar was chosen on these same
questions, so they prove nothing.

An answer takes about 0.7 seconds, and the first one 3. Each row of weights now meets every word
before the next row is read, which more than halved the time of every trained reader.

**Found on the way.** v0.32.0 looked for the article index only beside the program. A folder
with older trained files in it never looked in the shared place, so knowledge of the world was
silently off there. Each file is now looked for by itself.
