# 0234. Several readings, compared by their answers

December 30, 2026.

Plain chat still answers word problems with Python networks that the shared
session does not have. On SVAMP they add 16 right answers and 81 wrong ones.
The session itself reads each message with a row of readers, and the first
one to accept wins.

## The change

1. **Read once.** A trained encoder reads the message and judges three things:
   can it be answered, is each amount needed, and how does each pair of
   amounts combine (sum, difference, product or quotient, and which way).
2. **Build every calculation.** Those judgments allow many calculations. Rust
   builds them all, up to seven amounts, and works each out exactly.
3. **Compare answers, not parses.** Different calculations with one answer
   support each other. A clear winner is given with its working. Two close
   ones become a question that names both, and the next message can pick one.
   This takes up the parked check from v0.15: a question must name rival
   answers that exist, and the reply must remove one.
4. **Then retire.** The Python word-problem networks go if this does better on
   the tests below. Only our own readers count. A language model behind the
   chat never justifies removing anything.

The encoder never calculates. It is three MiniLM copies (Apache 2.0), trained
apart, whose judgments are averaged. The practice is GSM8K's training split
and MAWPS, minus anything close to ASDiv-A or SVAMP, and 6,080 items by eight
authors.

## How it was chosen

With two whole authors left out, one network got 80% of the calculations
right but was often sure and wrong. Averaging three, softer labels, and
practice in which a needed amount becomes "some" cut the wrong answers at a
confidence of 0.8 from 77 to 24, for 395 right of 657.

The first build was then tried in the session gate, on sets that are already
open. It added up everything, even when the question asked for one amount
("How many did Marcus get?") or for something the story never mentions. So the
same eight authors wrote two more sets: questions that pick out part of a
story, and questions whose answer is one stated amount or none.

With all four sets, longer training (8,000 steps, two in three items from the
authors) and two authors left out, three networks gave:

| Sure at least | Ordinary stories, 719 | Picking and missing amounts, 797 |
|---|---|---|
| 0.80 | 446 right, 35 wrong | 278 right, 93 wrong |
| 0.85 | 424 right, 33 wrong | 246 right, 74 wrong |
| 0.90 | 392 right, 23 wrong | 223 right, 55 wrong |

Requiring all three networks to agree was no better than averaging them. The
bar was set at 0.9. Below it, the session asks only when two answers together
reach 0.85 and the second has at least 0.15.

Stories with a distracting amount remain the weak place: at 0.9, one in five
answers there is wrong.

## Rules against sums that do not hold

The opened gate showed plain sums where the words do not support one. Six
narrow rules now keep the reader silent. Each was measured on the two
left-out authors first, and none stopped a right answer at 0.9:

- "Every third day off", or weekdays only: a number no amount stands for.
- "4, not 6": an amount that was taken back.
- "7 crayons, 2 erasers and a ruler": one more thing without an amount.
- "Pia won 8, Ravi won 19. How many does Ravi have?"
- "How many did my sister get?" when only I got some, or no sister was named.
- "How many boxes?" when only the pens in them were counted.

Three wider rules were measured and dropped. The widest would have silenced
213 right answers to stop 37 wrong ones.

## Changing an amount

The Python networks could also take a correction. Here that needs no network.
"Actually it was 5 boxes", "6, not 9" or "what about 2 boxes?" replaces the one
amount that fits and works out the accepted calculation again. If more than one
amount fits, nothing is changed.

The Python session could also imagine a share for itself ("I'd take 4
cookies"), but only by asking a language model. That is not carried over.

## Rivals between readers

The gate was also used to measure how often this reader and an older one both
answer. They agreed 77 times and differed 39 times. The older, narrower reader
was right all 39 times. So the narrow readers still go first, and this one
speaks where they are silent. (One exception was added later, below.) Asking on every disagreement would have turned
39 right answers into questions.

## The gate, before the tests

The gate compared "that's" without its capital, so it first counted every
right answer here as wrong. It now ignores case.

The final build loses no recorded right answer, gains 66, and gives 33 new
wrong ones. Most of those are traps: 13 ask what a bystander owns, and 8 were
written to fool an earlier reader. **So the last prediction below has already
failed.** Raising the bar does not help, because the wrong answers are as sure
as the right ones.

On the same conversations, scaling aside, plain chat's Python networks add
1 right answer and 10 wrong ones.

## Registered before the tests were opened

Two new authors wrote 120 messages each. ASDiv-A is public, was never trained
on, and its answers have not been scored with this reader. SVAMP was used in
earlier development, so its score is only reported.

- New authors: at least 50% of the answerable messages answered correctly, and
  at most 6% of all messages answered wrongly.
- ASDiv-A: at least 55% right and at most 8% wrong.
- On each, more right and fewer wrong than the Python networks.
- The session gate loses no right answer and gains no wrong one. (Failed, above.)

- Corrections, from one more new author (40 conversations, 8 of which change
  nothing): of the 32 real changes whose first answer was right, at least 60%
  get the right new answer. At most 2 of the 40 second replies give a wrong
  number.

The first plan was to retire the Python networks only if the third and fourth
both held. The fourth has failed, but it measured this reader against silence,
not against the networks. They go if the third holds.

## Results

The reader was frozen at `35e13bf`, then every set was opened once.

| Test | This reader | Python networks |
|---|---|---|
| New author 1, 100 answerable of 120 | 42 right, 4 wrong | 1 right, 8 wrong |
| New author 2, 100 answerable of 120 | 46 right, 6 wrong | 0 right, 14 wrong |
| ASDiv-A, 1,217 | 716 right, 29 wrong | 97 right, 130 wrong |
| SVAMP, 1,000 (seen in development) | 211 right, 66 wrong | 23 right, 81 wrong |

- **New authors: missed.** 44% right, not 50%. Wrong answers held, at 4%.
- **ASDiv-A: held.** 59% right and 2.4% wrong.
- **Better than the Python networks: held** on every set, both ways.
- **Gate: missed.** Nothing lost, but 33 new wrong answers.
- **Corrections: missed badly.** 1 of 17 was reworked, with 1 wrong.

So the Python networks go, and two promises are still open.

## After the tests were opened

These changes were made with the answers in view. Their numbers show that
nothing broke. They are not a test.

- **Lists read as answers.** Six of the ten wrong replies above came from the
  older list reader ("12 chairs at 35 plus 60 delivery" gave 12). On one
  message that tells the whole story, the two disagreed 14 times on left-out
  authors: this reader was right 11 times and the older one 3. It now
  overrules lists and reports there, and only there.
- **Corrections** match the new amount by its unit, by "each" or "an hour",
  and by the other words. That gives 10 of 17, none wrong.
- **Questions about something else.** 21 Rust tests demanded silence and got
  an answer. Some of those answers are what a person would say. Others were
  wrong: "7 brass pins in each of 12 boxes. How many steel pins?" gave 84.
  New rules stop a different kind, a different person, a denied amount and a
  different place. On left-out authors they stop at most 5 right answers of
  615. On the four sets above they cost 8.
- 18 of those tests check what one older reader refuses, so they now run it
  alone. Every kind of sentence they caught is in
  [story_traps.json](../../experiments/story_traps.json) with its true answer,
  and the gate counts it: 13 right, 11 wrong, 20 silent.

| Final build | Right | Wrong |
|---|---|---|
| New authors 1 and 2 | 89 of 200 | 8 |
| ASDiv-A | 709 | 29 |
| SVAMP | 211 | 64 |
| Session gate, against the earlier record | 74 gained, 0 lost | 41 new |

## What was removed

Ordinary chat no longer loads the Python networks. Seven modules, the session
that ran them and five test files are gone. `dialogue.py` is pinned by saved
studies, so it is unchanged and `quantity_chat.py` now fills its slot with a
reader that never answers. The network code itself stays for studies that load
it directly. Studies that need the networks inside chat stop and say so; run
them from v0.30.0. The hint the Rust session passed to the networks is gone too.

## Still wrong

- Bystanders: "How many does the person who only watched have?" (13 in the gate).
- Two amounts for one place, "the tin" when there are two, "fell off the shelf".
- The same rule-by-rule repair will not scale. The next step is practice in
  which the question is changed so that the story no longer answers it.

`story-reader-v1.bin` (70 MB) is not in git. It ships with the next release.
