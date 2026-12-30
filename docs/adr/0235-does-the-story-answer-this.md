# 0235. Does the story answer this question?

December 30, 2026.

The story reader ([0234](0234-several-readings-one-answer.md)) added 41 wrong
answers to the session gate. The arithmetic in them is right. The question is
about something the story never says: a bystander, a narrower kind, another box.
Hand-written rules stop some of these, and each new writer finds more.

## An old result that applies

The Lean proof work of August 2026 met the same fault. Four of its findings
carry over. None was used when the story reader was built.

- **A legal step can lead nowhere.** Lean accepted `clear h`, which throws away
  the one fact the proof needed. Of the steps later explored to a dead end,
  101 of 227 were `clear`. Here a legal calculation is likewise no evidence
  that it answers the question. Lean checks the finished proof against the
  goal. The story reader has no such check against the question.
- **Try the cheapest rival first.** A learned ranker of proof steps scored
  0.81 against 0.44 for simply guessing the commonest step. In the live search
  a plain frequency order then did as well, and closed rules did better.
  So a control that cannot see the story comes before any claim here.
- **A good score on examples is not a gain in use.** That ranker is why the
  test below is the running session, not the network alone.
- **Refusals are free lessons.** In the first live proof, Lean refused 75 of 86
  proposals and nothing learned from them. A story with a known answer refuses
  every other calculation in the same way.

The proof search itself is not wired to the session, and nothing suggests that
wiring it in would help with word problems.

## The change

Matched practice. Six writers each write 50 stories with two pairs of
questions. The two messages of a pair differ by a few words, and only one can be
answered. In a third of the pairs the question is the same and the story
differs, so neither half gives it away alone. Four writers are practice at first
and two are held out to choose the settings.

The network and the Rust side stay as they are. Pairs are trained side by side.

## Registered before any of it was scored

Two more writers, never used for choosing, wrote 120 messages each (half
answerable). They are opened once, through the built session.

1. **The practice is not a giveaway.** A word-count model that sees only the
   question gets at most 60% of the held-out writers' pairs in the right order.
   The same holds for one that sees only the story.
2. **Hidden writers, unanswerable half:** at most half as many wrong answers as
   the installed reader gives.
3. **Hidden writers, answerable half:** at least 90% as many right answers.
4. **Gate:** at least 15 of the 41 wrong answers go, and at most 5 recorded
   right ones.
5. **ASDiv-A** (already opened): at least 680 right and at most 29 wrong.

It is installed if 2, 3 and 5 hold and the gate is better on balance. If 1
fails, the practice is rewritten before training counts for anything.

## How it was chosen

The practice passed the first check: a word count that sees only the question
puts 57% of the held-out pairs in the right order, and one that sees only the
story 57%.

One network each, scored on the two held-out writers (200 answerable, 200 not)
and on two left-out authors of ordinary questions. Wrong answers are counted
where each version has the same number right:

| Practice | Matched, at 95 right | Ordinary, at 607 right |
|---|---:|---:|
| As installed | 98 | 98 |
| 800 matched messages, pairs trained against each other | 52 | 105 |
| The same, with twice the weight on pairs | 54 | 103 |
| 1,760 matched messages | **41** | **85** |
| 1,760, twice the weight on pairs | 46 | 93 |

More practice did what more weight did not. After the first round the four
practice writers wrote 960 more messages about the kinds that still failed:
a different measure, and a word like "he" that fits two people. The held-out
writers were not asked for more.

Three networks averaged, as the session uses them, on the same held-out people:

| Sure at least | Matched, 199 and 200 | Ordinary, 1,346 and 164 |
|---|---|---|
| Installed recipe, 0.90 | 81 right, 65 wrong | 607 right, 61 wrong |
| New, 0.90 | 97 right, 40 wrong | 606 right, 51 wrong |
| New, **0.88** | 102 right, 43 wrong | 636 right, 63 wrong |

The bar moves to 0.88. That is where the new reader is about as often wrong on
ordinary questions as the old one. The shipped file is trained on all writers.

## The gate, before the tests

706 right and 57 wrong became 703 right and 53 wrong. More answers changed than
that suggests: about as many right ones are lost as gained. **Prediction 4 has
failed.** Most of the 41 wrong answers it was meant to remove were already
stopped by the rules in 0234, or are short bystander questions this reader still
answers.

## A silent failure

Rust checks the reader file against a pin of its own. With the wrong pin it says
nothing, every story goes unanswered, and `--qualify` still passed. It now asks
one question of each trained reader and fails if the file is in place but unused.

## Result: not installed

The hidden writers were opened once, after `b4bb2cd`, through the built session.
Each half has 120 questions.

| Reader | Answerable: right / wrong | Unanswerable, answered | ASDiv-A right / wrong | SVAMP right / wrong |
|---|---|---:|---|---|
| Installed (0.90) | 55 / 3 | 17 | 709 / 29 | 211 / 64 |
| New (0.88) | 55 / 2 | 12 | 690 / 25 | 206 / 64 |
| Installed, bar at 0.91 | 55 / 3 | 17 | 685 / 24 | 196 / 58 |
| Installed, bar at 0.92 | 54 / 3 | 15 | 667 / 23 | 186 / 50 |
| Installed, bar at 0.94 | 53 / 3 | 14 | 624 / 19 | 159 / 35 |

1. Control at most 60%: **held** (57% and 57%).
2. At most half the unanswerable questions answered: **missed**. 12 of 17.
3. At least 90% as many right: **held**. 55 and 55.
4. Gate: **missed**. 57 wrong became 53, and about as many right answers were
   lost as gained.
5. ASDiv-A at least 680 right and at most 29 wrong: **held**. 690 and 25.

The rule was to install only if 2, 3 and 5 held, so it is not installed. The
last three rows were added after the test was opened. They say why the rule
should not be bent: raising the old reader's bar by 0.01 gives the same ASDiv-A
score without any training. What the training added is five fewer answers out
of 120 on questions like its own practice, which is too few to be sure of.

The held-out writers promised more than the hidden ones paid (43 wrong against
65). That comparison used the networks alone. In the session, the rules in 0234
already stop many of the same mistakes.

On AIME the installed reader gets 0 right and 1 wrong of 60, and the new one 0
right and 0 wrong.

The hidden writers are now opened, so another attempt needs new ones. It should
be chosen through the built session, not on the networks alone. The practice
messages, the trainer and `b4bb2cd` are on the unpublished branch
`feature/question-fits`. Only this record, the qualification check and the Lean
source were merged.
