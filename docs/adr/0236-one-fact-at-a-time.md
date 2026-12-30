# 0236. Change one fact and see whether the answer follows

December 30, 2026. Registered before any score.

More practice made the story reader a little more careful and no better at
ordinary problems ([0235](0235-does-the-story-answer-this.md)). That does not say
what it misses. It may overlook a fact, or see every fact and combine them badly.
The cures differ.

## The test

New writers each write 30 small stories in eight versions, changing as little as
possible: a needed number, a word that changes the calculation, an extra number
that does not matter, that extra number again, other names, another order, and
a change that leaves the question without an answer. Two writers are opened now.
Two are held back.

Everything is asked through the built session. A version counts only when the
first version of its story was answered right. For each one the reader follows,
keeps its old answer, gives some other wrong answer, or says nothing.

## Predictions

1. A changed needed number is followed at least 90% of the time.
2. With an idle number added or changed, at least 85% stay right.
3. A changed word is the weak spot: at most 60% are followed.
4. With other names or another order, at least 85% stay right.
5. When the question loses its answer, at least 20% are answered anyway.

## What decides the next step

An extra pass over the top layers can help only if the facts are seen. So look
at the changed-word versions that were not answered right. If the networks mark
exactly the needed amounts in at least half of them, the failure is in combining.
Then train the extra pass. If not, stop.

The networks looked at are three trained with the installed recipe. They are
not the shipped file, which cannot be opened that way.

## The extra pass, if it is reached

Layers five and six run a second time, with the same weights. What the second
run changes is multiplied by one number per layer that starts at zero, so the
network begins as today's. Otherwise the recipe, practice and seeds are those of
the installed reader. The confidence bar is chosen on the opened writers and the
two authors left out of practice.

It is installed only if, through the built session:

- on the held-back writers it gets at least 10% more right than the installed
  reader, with no more wrong in total, and
- on ASDiv-A it gets at least 709 right and at most 29 wrong, and
- the gate is no worse in right answers or in wrong ones.

## Result: the changed word is overlooked, so no extra pass

The two opened writers, 60 stories, through the built session. 43 first versions
were answered right. These counts are for the other versions of those 43.

| Change | Right | Kept the old answer | Other wrong | Silent |
|---|---:|---:|---:|---:|
| A needed number | 43 of 43 | 0 | 0 | 0 |
| A word that changes the calculation | **7 of 41** | **21** | 0 | 13 |
| An idle number added | 29 of 43 | 0 | 1 | 13 |
| That idle number changed | 28 of 43 | 0 | 0 | 15 |
| Other names | 37 of 43 | 0 | 0 | 6 |
| Another order | 26 of 43 | 0 | 0 | 17 |
| The question loses its answer | 38 silent | 2 | 3 | |

1. A needed number at least 90%: **held**, 100%.
2. An idle number at least 85%: **missed**, 67% and 65%.
3. A changed word at most 60%: **held**, and far worse than expected, 17%.
4. Other names or order at least 85%: **missed** for order, 60%. Names 86%.
5. At least 20% answered without an answer: **missed**, 12%. Most writers simply
   removed a number, which is easy to notice. This part says little about the
   harder questions in 0235.

"Our tank had 15 fish. We sold 6 new ones" still gives 21. "120 miles north,
then 45 miles back" still gives 165. The reader follows the shape such stories
usually have and passes over the word that breaks it.

**The rule says stop.** In the changed-word versions that went wrong, the
networks marked exactly the needed amounts in 12 of 28. Half was required. Six
more could not be checked this way, because their calculation uses an amount
twice or one not written down. The extra pass was not trained.

Looking only at amounts was a narrow measure. In 9 of those 12 the amounts were
right and the relation between them was wrong. With 21 of 41 keeping the old
answer, the likeliest cause there too is the changed word being missed.

Two notes on the count. A first run read one file while its writer was still
correcting it, and gave 16 of 27. The table uses the finished files. One changed
version (b24 in the first copy, a22 and a24 in both) was left out before scoring
because its answer could be argued. The final files had already repaired them.

## What it suggests

- Practice in pairs that differ by one word and need different calculations. The
  earlier pairs taught when to stay silent, not which way a story turns.
- A second loss is caution. With an idle number, or the facts in another order,
  nearly every miss is silence.

The opened stories are in `experiments/one_fact.json`. The held-back ones
were opened in [0237](0237-stories-that-turn-on-a-word.md) and are there too. SHA-256: `cf213747cb5a46d956eb9a93b32b660064d837f84acae3c65beb93493e43bbb1` and
`3cb2ce671feb7228768c0b20849f451393a7854c6cd408f9f317c417c37775aa`.
