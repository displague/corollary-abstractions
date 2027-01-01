# 0254. A reader that checks whether a sentence answers

Status: registered 2027-01-01, before any training.
[Design](../DESIGN-does-it-answer.md) · [Before it](0253-knowledge-of-the-world.md)

## Counted first: can the search find the answer?

`COROLLARY_WORLD_TRACE=all` prints the sentences a reader would choose from, up to 32. On
the 80 opened questions of 0253, a sentence holding the wanted words is among them for
**47**. The program quotes a right one for 35 or 36.

- A perfect reader gains at most about 11 right answers. Most of its worth is in refusing.
- For the other 33 no reader helps. The search must find more first. "How long does sunlight
  take to reach earth" and "can penguins fly" are among them.

The count is by words, so it is rough both ways: "Paris: the Louvre is a museum with ... the
Mona Lisa" counts for "where is it kept", and "no" never counts.

## Order of work

1. Widen the search until more of the opened questions have their sentence among those found.
   These questions are practice, so this is a repair and not a result.
2. Train the reader on SQuAD 2.0 (CC BY-SA 4.0), and the blind control beside it.
3. Run it in the Rust session, freeze, and open two new writers' questions once.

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
