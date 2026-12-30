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
