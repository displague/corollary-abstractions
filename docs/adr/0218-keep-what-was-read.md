# 0218. Measure keeping readable amounts beside unread words

Status: registered 2026-12-24, before code. A measurement, not an
installation.

## Why

In [0217](0217-everyday-report-forms.md) one unread word discarded
every amount in the conversation. That left nothing to answer from for
25 of 33 refused questions.

## Levels

| Level | Unread part of a report |
|---|---|
| 0 | Discards every amount. The installed behaviour. |
| 1 | An unread clause that states an amount is set aside with its words. Later questions that share a content word with it are refused, and so is every total. |
| 2 | Also sets aside an unread clause without an amount, unless it may change one: it refers back, names an item, holder or place already reported, or leaves its object or quantity open. |
| 3 | Ignores everything unread. The careless control. |

Every level still refuses on a negation, a revision, a hedge or a
reported claim in the same clause as an amount.

## Predictions

1. Level 1 gains 5 to 12 right answers over the 114 numbers in the
   three opened sets, with at most one wrong.
2. Level 2 gains at most 4 more than level 1, with at most 2 more
   wrong.
3. Level 3 gives at least 8 wrong answers on the keyed traps.
4. All 87 session tests and 24 earlier answers hold at levels 1 and 2.
5. SVAMP split into turns first shows wrong answers at level 2 or 3.

Install a level only if it gains at least 8 right answers and adds no
wrong one on the sets, the traps and SVAMP.

## Results

Numbers are over the three opened sets. They hold 117, not the 114
registered above, which was an adding mistake. There are also 40
keyed traps with 43 questions, 18 of which have no settled number.

| Level | Right of 117 | Wrong | Traps wrongly answered | Session tests failed |
|---|---|---|---|---|
| 0, installed | 30 | 0 | 1 | 0 |
| 1 | 35 | 0 | 1 | 3 |
| 2 | 35 | 0 | 6 | 3 |
| 3, careless | 39 | 0 | 20 | 4 |

Level 3 also gives 2 wrong answers on the older opened sets.

| Predicted | Result |
|---|---|
| Level 1 gains 5 to 12 right, at most one wrong | **Confirmed, at the bottom.** 5, none wrong. |
| Level 2 gains at most 4 more, at most 2 more wrong | **Missed.** No more right, 5 more wrong on the traps. |
| Level 3 gives at least 8 wrong on the traps | **Confirmed.** 20. |
| Session tests and 24 earlier answers hold at 1 and 2 | **Missed.** The answers hold. Three tests fail, one with a wrong answer: 9 lemons after "I sold 4 at the market". |
| SVAMP shows wrong answers at level 2 or 3 first | **Confirmed.** 6 at level 3, none below. |

**No level is installed.** The rule asked for at least 8 more right
answers and no new wrong one.

**0217 named the wrong bottleneck.** Ignoring every unread word gains
only 9 answers. Its count of 25 refusals without claims was true of one
set, not of all three. For the 87 numbers it does not answer, the installed
session holds:

| Amounts held | Questions |
|---|---|
| The answer itself, as one amount | 24 |
| Amounts that add to the answer | 21 |
| Only other amounts | 10 |
| None | 32 |

**Correction, 2026-12-24.** This table counts amounts the session had
held earlier, even if a later unread turn had dropped them. When each
question is asked, 31 have the needed amounts in hand, 3 have only other
amounts, 22 have lost them and 31 never had any.

In those cases the report was read well enough and the question was not.
Examples are "how many hats did I set out?", "how many lemons did I get?" and
"what do they add up to?". These counts say where to look, not that
every one can be answered safely: some are comparisons, and a held
amount may match by chance.

**One wrong answer was already installed.** "I reckon there are 9" was
taken as a fact because the treebank lacks "reckon" and it was read as
a noun. Verbs of opinion now suspend the claims, and a test pins it.

## Next

Match the question to the held claims by elimination. Every claim is a
candidate, and each question word rules some out. Answer when one claim
or one stated group is left and no word contradicts it. Report the word
that decided. Test the older focus and operand readers on that narrower
choice, where they pick among claims and cannot supply a number.

The traps are in [unread_traps.json](../../experiments/unread_traps.json).
They were written by the author of the levels, so they can show a level
unsafe but not safe.

The levels are kept as [a patch](../../experiments/unread_levels.patch)
against `d4cae4e`, switched by `UNREAD_LEVEL`. It is not in the build.
