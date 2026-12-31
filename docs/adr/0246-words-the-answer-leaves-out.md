# 0246. Can a list of words catch what the readers overlook?

December 31, 2026. A measurement only. Nothing is built.

Both story readers miss the same words: "all but $385", "at least 40", "unevenly"
([0245](0245-two-readers-must-agree.md)). A rule in the program could look for such
words and ask, instead of answering, when the calculation leaves them out. Before
building it I counted how many mistakes it would stop, and how many right answers.

## The words

Fixed before the first count, and not changed after it.

| Rule | Looks for |
|---|---|
| A bound, not an amount | at least, at most, up to, over, under, more than, nearly, about + a number; "40 or more" |
| A part with no number | unevenly, somehow, some of, others, a few, several, some more, another bunch |
| All but | all but, all except, everything but, everyone but, except for, "still has 12" |
| Each, but divided | "$42 apiece" in the story, "each" in the question, and the answer divides |
| Multiplied with no "each" | nothing in the message says one amount repeats |

I had read the mistakes of writers g and h, and wrote the list from them. So the
other rows are the test.

## Result

Every story already opened, through the installed build: 2,021 answers.

| Stories | Right | Wrong | Wrong stopped | Right stopped |
|---|---:|---:|---:|---:|
| Writers g and h, whose mistakes I had read | 213 | 48 | 22 | 0 |
| Writers a to f | 635 | 111 | 10 | 28 |
| ASDiv-A, written by people | 726 | 15 | 0 | 12 |
| SVAMP | 234 | 39 | 0 | 1 |
| **All but g and h** | **1,595** | **165** | **10** | **41** |

By rule, wrong stopped and right stopped, over everything: bounds 10 and 16, parts
10 and 13, all but 6 and 9, each divided 6 and 3. The last rule never fired.

## Decision: not built

The list looks perfect on the writers it came from. On everyone else it stops four
right answers for each mistake, and none of the 54 mistakes on the public
problems. "She has about 12 eggs" and "some of them" are usually harmless.

This is the fifth attempt at the changed word, after four kinds of practice
([0235](0235-does-the-story-answer-this.md) to [0240](0240-the-reader-sets-its-own-practice.md)).
A word is not wrong by itself. What matters is whether taking it out would change
the calculation, and neither a list nor our readers judge that yet.
