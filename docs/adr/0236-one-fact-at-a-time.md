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
