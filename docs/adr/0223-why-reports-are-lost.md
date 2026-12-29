# 0223. Why reports are lost before the question

Status: diagnosis, 2026-12-29. Nothing was installed.

## Question

[0222](0222-questions-by-meaning.md) found numbers that no question could
reach, because the report was never read. What stopped the reading?

The four opened sets have 47 such numbers in 36 conversations, by four
authors. (0222 first said 48. Its count merged two equal amounts.)

## Method

A trace showed the rule that stopped each report. Each suspected blocker
was then reworded by hand, and the installed session read the result. For
35 of 36 conversations the needed amounts are read once every blocker is
reworded. The exception counts how many times something was done. See
[report_blockers.py](../../experiments/report_blockers.py).

## Causes

A report can have several, so the rows add to more than 47. "Alone" means
no other cause was in the way.

| Cause | Numbers | Alone | Conversations | Authors |
|---|---|---|---|---|
| Item left out ("eight in the dishwasher") | 11 | 7 | 7 | 4 |
| Word given the wrong role ("own", "did", "bake sale") | 10 | 5 | 7 | 3 |
| A clear amount beside an unread clause (a plan, a guess, a comment) | 9 | 7 | 8 | 3 |
| Other wording ("of my own", "his 5 bikes", "3 times") | 9 | 4 | 7 | 3 |
| Part, change or correction ("ate 3 of them") | 8 | 6 | 7 | 3 |
| Number word ("a dozen", "a couple of") | 7 | 4 | 5 | 3 |
| Amount inside another phrase ("a tin with 62 stamps") | 2 | 1 | 2 | 1 |
| Missing apostrophe or comma | 2 | 1 | 2 | 2 |

## The word-role rule is a general fault

The session gives each word its most common role in the training text and
ignores the sentence. So "I have 3 bikes" is read and "I own 3 bikes" is
not, because "own" is usually an adjective.

A Python probe, since replaced by [roles.rs](../../experiments/rust_executor/src/roles.rs)
([0224](0224-word-roles-in-the-session.md)), compared that rule with a
small table of role sequences, counted from the same file. On 1,200
held-out sentences, leaving out punctuation and numbers:

| | Words right | Sentences with every word right |
|---|---|---|
| Most common role | 86.2% | 29% |
| Using the sentence | 91.8% | 47% |

It corrects "own", "before breakfast" and "that jar". It does not correct
"bake sale" or "did 6 laps".

## Reading the report is not enough

With every blocker reworded but the authors' own questions kept, 13 of the
47 are answered, none wrong. Rewording only the question answers none.
Clearing just the first two causes and number words would let 20 numbers
be read, but only 3 of those would be answered.

**So neither side alone is the bottleneck.** That explains why three
trials on questions gained little, and a trial only on reports would too.

## Next

Try word roles in context first. It is counted from public text, not
written from these conversations, and both the report and question readers
depend on it. Measure it on all 152 numbers and the traps before
installing, because it changes every reader.

- Items left out and number words come next. Both recur across authors.
- Keep refusing an unread clause for now. [0218](0218-keep-what-was-read.md)
  tried keeping the amounts beside it and gave a wrong answer.
- Changes need arithmetic on events, which is a separate design.

## Limits

- Causes were assigned by one reader and confirmed by rewording. A
  rewording can remove more than one difficulty.
- One conversation ("office do") hides an extra cause, listed only in this
  note because its number is read without it.
- The role probe uses one split of one file. It is not a Rust measurement.
- A probe found a doubtful installed answer: 4 for tyres in the cellar
  after "4 summer tyres plus 1 spare". It is not fixed here.
