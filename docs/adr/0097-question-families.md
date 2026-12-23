# 0097 — Can the reader distinguish which quantities the question requests?

## Decision before scoring the contrasts

Use the opened [ADR 0091](0091-requested-program.md) questions and fits
as a diagnostic. The group counts below were known before registering
the score comparison. The earlier public answer totals were also known.
Keep the GSM8K test split closed. No fitting, new phrase rules, changes
to chat or choice of a winning seed. The [audit](../../experiments/question_families.py)
loads the frozen encoders and checks their inputs without running inference.

The most common loss of information is **direction**. In 35 of 63 pairs
that reverse the arguments, the word-aware reader gets identical inputs
for both questions. Keeping a link to the first occurrence of each word
within a prompt separates all 35. The next training experiment should
give the reader those links and test whether it uses them on unfamiliar
wording. The present check establishes only that the inputs differ.

## What a random split could leak

The 1,000 distinct masked SVAMP prompts have 650 distinct masked
`Body` fields. Of these, 201 recur across 551 rows. Apply the
[GSM8K split function](../../experiments/terminal_data.py) hypothetically
to the whole masked prompt, holding out SHA-256 modulo five equal to
zero. There would be 203 held rows. **100 would share a masked body
with training**, across 87 split groups containing 266 rows. The nine
existing readers never trained on SVAMP. A shared masked body can
expose variants, but cannot recover all [source families](0091-requested-program.md).
Keep related source problems together before splitting any additional
data, then hold out whole writing styles for independent evaluation.

The 386 training and 101 held GSM8K chains reproduce their frozen
signatures. Each masked prompt already occurred on the same side of
the [first-step study](0085-rust-operations.md). None crosses the split
or matches SVAMP exactly. Only 19 training and six held chains have
more than three mentions. Ten held programs have a two-step tuple
absent from training. The 480 nonempty prefixes before the last
sentence are distinct. Six training and one held prompt lack a boundary.

As an exploratory check, flag a Jaccard similarity of at least 0.50
between sets of consecutive masked word trigrams. Require at least eight
tokens on each side. The full-prompt maxima against 386 training chains
were 0.3243 for the 101 held chains and 0.2273 for SVAMP. Compare
prefixes instead, taking the official public body for this audit only.
Comparing 368 training prefixes with 96 eligible held prefixes flagged
one pair at 0.5625. Comparing the same training prefixes with 993
eligible SVAMP bodies flagged one pair at 0.5455, involving a
different training row.
Common wording can trigger this heuristic and paraphrases can escape it.
For a future chain fit, compare all 386 with a sensitivity run omitting
linked training families on the same 101. Neither split is fresh.

## Frozen program and group definitions

Only concatenated body and question enter the reader. Check the full
SVAMP archive pin and preserve source order. As in [ADR 0085](0085-rust-operations.md),
look for an entire binary equation with two unsigned decimal literals.
Bind each value to exactly one mention. Require distinct addresses and
an exact answer from the signed integer executor. Keep the ordered
triple (operation, left index, right index), zero based. Addition and
multiplication use ascending addresses. Subtraction and division keep
equation order, even when the later mention comes first. This gives
755 targets. The other 238 equations and seven unbound cases remain
in the public answer denominator.

Match on masked official body, the reader's actual masked prefix, total
token count and all numeric token positions. The punctuation boundary
cuts the body short on 358 questions. It is never late. This key gives
162 repeated groups with 343 rows. For each, keep all uniquely bound
rows if at least two targets differ. Keep the whole resulting group.
There are **117 groups with 250 rows**, including 105 pairs, ten
triples, one group of four and one of six. In 26 groups the boundary
is early. No pair has identical numeric inputs.

| Change between targets | Pairs | Identical word-aware inputs |
| --- | ---: | ---: |
| Different unordered pair, same operation | 78 | 1 |
| Reversed order, same operation and pair | 63 | 35 |
| Different operation, same pair | 3 | 0 |
| Different operation and pair | 12 | 0 |

These 156 comparisons overlap. Only five groups change operation.
Use complete groups as the main unit. The [encoder](../../experiments/requested_program.py)
check compares token IDs, features, positions and links, including
padding, for every matched row using the vocabulary from each fit.
All six blind fits give identical tensors within each of the 162
groups as predicted. All three word-aware fits have the same 35
conflicting groups containing 36 indistinguishable pairs. An auxiliary
ID for each distinct spelling resolves all conflicts. Adding only
within-prompt equality to the original input resolves 35 of 36, above
the post-hoc prediction of at least half. Neither diagnostic enters
the model. A deterministic raw reader can therefore complete at most
82 groups with words and zero with either blind input. The count
constraint can see magnitudes and has no such ceiling.

The frozen roster uses SHA-256 of compact JSON in source order.
Labels include a null for every missing program. Groups contain
zero-based row ordinals, ordered by first occurrence before filtering.

- All 1,000 labels hash to `ffba09d73e015db316577d586516f37a5d5486e7e97e678cbf14f87eab51dc44`.
- The 117 groups hash to `77dc48a7c3d6b985d5a2e10298697af1dfa86ce4ae13364c6ee50c12e826f7a7`.
- The script checks the aggregate digest including both rosters,
  model hashes, lexical conflicts, chain links and public source pin.

## Score plan and predictions

1. First report right, wrong and unscored on **all 1,000** questions.
   Count invalid executions as unscored. Check the earlier raw and
   constrained numeric totals against [ADR 0091](0091-requested-program.md).
2. Measure operation, unordered operands, ordered operands and exact
   program on all 755 targets. Separate reversed subtraction and division.
   Count a correct number from another program separately. On the
   250 matched rows report both program and number. A complete group
   requires every member right under the stated metric. Also report
   both-correct program pairs by the four changes above.
3. Compare words, context and shape at seeds 11, 23 and 47. Use raw
   argmax and separately the [same count constraint](../../experiments/requested_trial.py)
   on every fit. In descending score order take the first valid exact
   integer result at least zero, otherwise decline. Check raw decisions
   on identical inputs for batch effects. The fixed controls on mentions
   zero and one are sum, subtraction in both orders and larger minus
   smaller, ties in mention order. Preserve their program addresses.
4. Predict zero complete raw program groups for each blind fit and
   every fixed value-independent program. Predict at least one complete
   raw program group for words on at least two seeds. Expect the count
   constraint to complete a direction pair even without request words
   on at least two context seeds. Predict absolute difference completes
   more direction pairs than each raw word fit. Publish misses as well
   as successes. A numerical gain after constraining signs cannot alone
   support a language claim.

Keep this public diagnostic separate from any new evaluation. In a
follow-up, compare with and without anonymous links at equal training
budget, on statement-matched questions with the same values and
positions, unseen wording, reversals and omitted-quantity controls.
Require correct ordered programs and refusals before considering a
route into chat.

## Reproduction

Use the local pinned GSM8K main train and SVAMP archives plus the
nine [ADR 0091 fits](../../experiments/results/requested_programs.json)
in `experiments/results/requested-programs`. The audit needs PyArrow
and Torch. The tests use synthetic inputs and Torch. Neither command
downloads data, writes corpus rows or scores a reader.

```powershell
python -B experiments/question_families.py
python -B -m unittest discover -s tests -p test_question_families.py
```

## Results after the roster freeze

All prior public totals reproduced. In the following tables each triple
is in seed order 11, 23, 47. The [complete report](../../experiments/results/question_contrasts.json)
retains all 22 runs, including invalid executions and decision hashes.

| SVAMP, all 1,000 | Right | Wrong | Unscored |
| --- | ---: | ---: | ---: |
| Words | 134 / 116 / 147 | 432 / 654 / 642 | 434 / 230 / 211 |
| Context | 76 / 95 / 99 | 328 / 335 / 457 | 596 / 570 / 444 |
| Shape | 113 / 111 / 103 | 766 / 681 / 699 | 121 / 208 / 198 |
| Count words | 276 / 253 / 243 | 724 / 747 / 757 | 0 / 0 / 0 |
| Count context | 162 / 278 / 228 | 838 / 722 / 772 | 0 / 0 / 0 |
| Count shape | 237 / 220 / 216 | 763 / 780 / 784 | 0 / 0 / 0 |
| Sum | 80 | 920 | 0 |
| First minus second | 125 | 875 | 0 |
| Second minus first | 109 | 891 | 0 |
| Absolute difference | 234 | 766 | 0 |

**The word-aware prediction failed.** Only seed 47 completed any
group of raw programs. The others each got some individual answers
right while missing at least one program in every group. The six
blind fits and three fixed value-independent controls completed zero
program groups, as predicted. Context got all the numbers in one
group in each of two fits by using an incorrect program somewhere
in the group. On the 755 bound rows the word fits got 129, 114 and
139 programs right, with another 4, 2 and 5 right numbers from a
different program. The corresponding exact counts for reversed
subtraction were 19, 27 and 31 of 172, and for reversed division
30, 13 and 9 of 70.

| Matched inputs | Exact programs /250 | Right numbers /250 | Complete programs /117 | Complete numbers /117 |
| --- | ---: | ---: | ---: | ---: |
| Words | 30 / 34 / 44 | 34 / 34 / 47 | 0 / 0 / 1 | 0 / 0 / 1 |
| Context | 12 / 11 / 14 | 13 / 13 / 14 | 0 / 0 / 0 | 1 / 1 / 0 |
| Shape | 34 / 24 / 29 | 37 / 25 / 29 | 0 / 0 / 0 | 0 / 0 / 0 |
| Count words | 64 / 75 / 82 | 69 / 76 / 85 | 15 / 22 / 25 | 15 / 22 / 25 |
| Count context | 26 / 65 / 53 | 27 / 69 / 56 | 2 / 15 / 9 | 3 / 16 / 9 |
| Count shape | 75 / 56 / 63 | 79 / 60 / 65 | 20 / 13 / 15 | 20 / 13 / 15 |
| Absolute difference | 66 | 69 | 26 | 26 |

| Both programs right | Pair changes /78 | Direction /63 | Operation /3 | Both /12 |
| --- | ---: | ---: | ---: | ---: |
| Words | 0 / 0 / 0 | 0 / 0 / 1 | 0 / 0 / 0 | 0 / 1 / 0 |
| Count words | 1 / 0 / 1 | 15 / 23 / 24 | 0 / 0 / 0 | 0 / 1 / 0 |
| Count context | 0 / 3 / 1 | 2 / 13 / 9 | 0 / 0 / 0 | 0 / 0 / 0 |
| Count shape | 5 / 3 / 3 | 17 / 10 / 13 | 0 / 0 / 0 | 0 / 0 / 0 |
| Absolute difference | 0 | 29 | 0 | 0 |

Every omitted row in the last table is zero throughout. Both
direction predictions held. Every context seed completed at least
one reversal after the count constraint. Absolute difference beat
all three raw word fits, and even their constrained versions. No
pair holds the input magnitudes fixed. A value-dependent constraint
can reverse a subtraction without learning who the question names.
Selecting the right pair of mentions remains a separate weakness.

Identical inputs never produced different raw choices within a fit.
Reversing all 1,000 samples before batching and restoring output
order changed zero of 9,000 decisions. Keep the existing weights
experimental. Test the anonymous links with fixed magnitudes before
attributing any improvement to question understanding.

### Reproduce the scores

With the same archives and weights, run the [scorer](../../experiments/question_contrasts.py)
from the repository root. The check recomputes the roster, scores
and hashes. To write a separate result, supply a fresh `--out` path
in place of `--check`.

```powershell
python -B experiments/question_contrasts.py --check
python -B -m unittest discover -s tests -p test_question_contrasts.py
```

For a subsequent model, pass the rows and groups from
`question_families.roster()` to `question_contrasts.score(rows, groups, choices)`.
Supply one canonical program triple or `None` per source row. For a
masked tensor of joint scores, `decode(samples, logits)` returns both
the raw and count-constrained lists. Only the model's predicted
programs and the fixed executor determine the numerical replies.
