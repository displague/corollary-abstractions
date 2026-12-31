# 0238. Choose a reader on problems people wrote

December 30, 2026. Registered before training.

Two retrained story readers looked better on stories left out of practice and
then lost on ASDiv-A ([0235](0235-does-the-story-answer-this.md),
[0237](0237-stories-that-turn-on-a-word.md)). Those stories came from the same kind of model that wrote the
practice. MAWPS and GSM8K were written by people, and all of both is practice.

Now 2 in 5 MAWPS problems and 900 of the GSM8K training problems are kept out,
with every practice problem close to one of them. Three recipes are trained on
the rest, three networks each, without authors 7 and 8:

- **today**: the installed recipe;
- **full**: with the practice of 0237, eight turning and four matched pairs a step;
- **light**: three turning and two matched pairs a step.

They are compared by mistakes at the number of right answers today's recipe gives
at 0.9, on the human-written problems, the two left-out authors, and the 957
one-fact stories, all now opened.

## Predictions

1. On the human-written problems, full makes more mistakes than today. Then this
   yardstick would have foreseen ASDiv-A. If full makes fewer, the yardstick is
   no better than the old one.
2. Light makes no more mistakes than today there.
3. On the one-fact stories, full and light both make fewer than today.

**Rule.** A recipe goes on to be built and tested on new writers only if it makes
no more mistakes than today on the human-written problems, both sets together,
and at least 10% fewer on the one-fact stories. If prediction 1 fails, nothing
goes on, since the yardstick has not shown it can tell.

## Result: the yardstick would not have warned us, so nothing goes on

381 MAWPS and 813 GSM8K problems were kept out, 349 and 255 of them solvable by
the example maker, and 225 close ones left practice. Mistakes at the number of
right answers in brackets, three networks averaged:

| | Today | Full | Light |
|---|---:|---:|---:|
| MAWPS (226) | 16 | 9 | 12 |
| GSM8K (39) | 60 | 32 | 27 |
| Two left-out authors (608) | 70 | 67 | 59 |
| One-fact stories (421) | 81 | 63 | 66 |

1. Full makes more mistakes than today on the human-written problems: **missed**,
   41 against 76.
2. Light makes no more than today there: **held**, 39.
3. Both make fewer on the one-fact stories: **held**, by 22% and 19%.

By the rule nothing goes on.

## Why ASDiv-A disagrees

One look, after the rule was applied. The same nine networks on ASDiv-A,
mistakes at 700 right:

| | Network 1 | 2 | 3 | Together |
|---|---:|---:|---:|---:|
| Today | 46 | 41 | 42 | 33 |
| Full | 60 | 51 | 58 | 45 |
| Light | 51 | 49 | 28 | 29 |

The loss with full practice is real. Every full network is worse than every one
of today's. Light is level with today together, and its networks differ widely.

A likely reason the kept-out problems missed this: practice leaves out anything
close to ASDiv-A, so the MAWPS problems that remain are the ones least like it.
"Written by people" was the wrong distinction. That is a guess, not tested.

Light is the first recipe here that is no worse than today on every set looked
at. That is a reason to test it, not to install it: it was seen after the rule
had stopped, and ASDiv-A has now been looked at once for it. A test would need a
new registration, new writers, and SVAMP and the gate through the session.
