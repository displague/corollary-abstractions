# 0240. The reader sets its own practice

December 30, 2026. Registered before any score.

Three rounds of written practice moved what the story reader is sure of and did
not make it better ([0239](0239-a-lighter-dose.md)). All three were fixed lists.
Nobody knew, when writing them, which stories this reader would get wrong.

[Dr. Zero](https://arxiv.org/abs/2601.07055) trains a writer and a solver against
each other. The writer is paid for questions the solver sometimes misses. Its
hop-grouped relative policy optimization (HRPO) writes one question per prompt
and compares each reward with others needing the same number of steps, so it does
not need several tries at every prompt. This is our own small version. Their code
is under a non-commercial licence and is not used. The repository
`yueeeeeeee/hrpo` is another method with the same initials, about mixing hidden
states into tokens, and does not apply.

## What we do

- **Writer.** Qwen2.5-1.5B-Instruct (Apache 2.0) with a small trainable addition.
  It is a practice tool. It never runs in the session. It is given a practice
  story and a different calculation over the same amounts, and changes the story
  to fit. It first learns this from stories we may practise on.
- **Label.** The calculation we asked for, so the answer is exact. A story counts
  only if its amounts are exactly those asked for and a separate local model
  (Gemma 4 12B), shown only the story, reaches the same answer. In their setup the
  writer supplies the answer and some are wrong. On 160 one-fact stories the
  checker was right 143 times, and on 36 of 52 with a changed word, so it will
  throw away some good hard ones.
- **Pay.** The reader tries each story five times with dropout and is right `k`
  times. Pay is (5-k)/5 if the story is checked, plus 0.25 if its amounts are
  right. Theirs pays nothing at k = 0 because such a question may be broken. Ours
  has been checked, so it is paid most.
- **Comparison groups.** Two, three, or four needed amounts.
- **Reader.** The lighter recipe of 0239 with four pairs per batch added, each a
  practice story beside the writer's changed version. Two rounds, the second
  against readers trained on the first.

## The comparison that matters

The same number of checked stories from the writer *before* it is paid for hard
ones, used the same way. If that does as well, the extra practice helps and the
loop does not. The other two are today's recipe and the lighter one.

Three networks each. Kept out of practice, of the writer's lessons and of its
starting stories: 381 MAWPS and 813 GSM8K problems, two authors, and the
one-fact stories.

## It goes on only if

Mistakes are counted where each recipe has as many right as today's has at 0.9.
Over the four sets, today's makes 227 and the lighter one 164.

1. The loop makes at most 148, and fewer than the unpaid writer's practice.
2. On changed words in the one-fact stories, with the bar set where the recipe
   makes as many mistakes over all one-fact stories as the lighter one at 0.84,
   it is right at least 1.5 times as often as the lighter one.

Then it is trained on everything and tested through the built session under the
five conditions of 0239, with two writers nobody has opened. These four sets did
not foresee ASDiv-A before, so passing here is permission to test and no more.

I expect the writer to become harder for the reader (its average k to fall by at
least 0.5), 1 to be close, and 2 to fail. The reader is a small network that has
now missed changed words through two kinds of practice.

## Result, December 31, 2026: not installed

Mistakes where each recipe has as many right as today's has at 0.9. Three
networks each, all scored in one run.

| Practice | MAWPS | GSM8K | Two authors | One fact | Total | Changed words, right of 147 |
|---|---|---|---|---|---|---|
| today's | 16 | 60 | 70 | 106 | 252 | 24 |
| lighter (0239) | 12 | 27 | 59 | 74 | 172 | 38 |
| lighter, and the unpaid writer | 13 | 37 | 59 | 64 | 173 | 38 |
| lighter, and the loop's first round | 16 | 32 | 51 | 68 | 167 | 39 |
| lighter, and both rounds | 10 | 37 | 48 | 58 | **153** | 38 |

- **Condition 1 fails, narrowly.** 153 mistakes, and the most allowed was 148. The
  loop did beat the unpaid writer, 153 to 173.
- **Condition 2 fails outright.** 38 changed words right, and 57 were needed. No
  kind of practice moves this number.
- **The registered 227 and 164 do not reproduce.** This run gives 252 and 172, and
  how the first pair was counted was not kept. Against 172 the same tenth fewer
  would allow 154, and the loop would pass 1. Condition 2 decides it either way.
- **The writer became only a little harder.** The reader was right 3.65 times in five
  on the unpaid writer's checked stories, 3.48 after one round and 3.46 after two.
  I expected a fall of at least 0.5.

Of the three expectations, "close" and "fails" held and "harder" did not.

The reader in use stays. The loop makes better general practice than a fixed list,
in one run of each, and does not teach the reader to notice the word that changes
the calculation. Four kinds of practice have now left that alone, so more practice
for this small network is not the next thing to try. [0242](0242-when-skills-disagree.md)
comes to the same place from the other side: what is missing is a second opinion
from a different reader.
