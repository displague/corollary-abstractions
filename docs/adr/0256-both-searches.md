# ADR 0256: Ask both searches, and trust a sentence that both choose

Status: **installed 2027-01-01.** Registered the same day, before the new questions were opened.

## Why

[ADR 0254](0254-does-it-answer.md) missed by one answer. Its readers and the search by rules were
each right on 8 questions where the other was not. On those opened questions the rules were right
and the readers refused mostly where **both had chosen the same sentence** and the readers were
just short of their limit.

## What

Both choose. The readers' sentence is given if they are sure of it, as before. It is also given if
the rules chose the same sentence and accept it, and the two are sure enough together (3.1).
Nothing was trained for this. On the 207 opened questions it brings back the strings of a violin,
the country of the Great Barrier Reef and the patent of the ballpoint pen, and adds no wrong one.

Where the two choose different sentences the readers decide. Preferring the article that the
question names was tried on paper: it mended one answer and broke another.

## Bars

80 questions and 20 that nobody can answer, by two new writers (y and z), marked by two judges who
do not know which program is which. Against the same program without the readers, by both judges:

1. Right: no fewer.
2. Right less beside the point: at least 6 better. ADR 0254 would have missed this, with 5.
3. Beside the point: at most 8 of 80.
4. Of the 20 that nobody can answer, at most 2 answered.
5. An answer within a second on this computer, once it is warm.
6. The session gate loses nothing and has no new wrong answer, and no benchmark falls.

**If it misses, it is not installed.**

## The first count, and why it was not enough

On y and z every bar but the sixth was met, by both judges: right 46 and 48 of 80 where the rules
alone had 35 and 36, beside the point 8 and 6 where they had 14 and 13, and none of the 20 that
nobody can answer. But **30 of the 80 questions were not new.** They repeat, in nearly the same
words, questions of the opened sets, since writers think of the same trivia. On the 50 new ones it
was right on 26 and 28 (rules 19 and 20) and beside the point on 7 and 5 (rules 8 and 7). By the
first judge that is over the share that bar 3 allows.

So, written before the next questions exist: the program stays as it is. A new writer writes
enough questions to replace the 30, and a script takes the first 30 that share less than half of
their content words with any used before. They are asked once and marked by two new judges. The bars
are then counted on the 50 and the 30 together, 80 new questions.

## Result

| Of 80 new questions, by the two judges | Rules alone | Both searches |
|---|---:|---:|
| Right | 35 and 36 | **42 and 44** |
| Beside the point | 8 and 8 | 7 and 6 |
| Right less beside | 27 and 28 | 35 and 38 |
| Answered, of 20 that nobody can answer | 0 | 0 |

The 20 are those of y and z, and two of them repeat old ones. Every bar is met. The gate gained 3, lost
0 and has no new wrong answer, and the benchmarks are unchanged. Once warm, an answer took 0.5 to 0.8
seconds on a computer that was also doing other work. The first question that needs the larger
reader takes about two seconds.

**What it costs.** "How fast is light" was answered by the rules and is refused now. So is the
main grain in risotto. On the 30 replacement questions the two programs did equally well.

**What is left.** 30 of the 80 are still refused. Misspelled names ("the hobit") and questions that
ask for a name by what it does ("Which instrument has 88 keys?") are common among them.

**How to get it.** Two files, 23 and 110 MB, trained on SQuAD 2.0 (CC BY-SA 4.0). They are
attached to [v0.33.0](../RELEASE-v0.33.0.md#assets) with their notices, and are not in the repository. `corollary setup` links them where they are found. Without
them the program searches by the rules alone, as in v0.32.1. `experiments/answer_reader.py` trains them.
