# Choosing an operation and keeping its meaning across turns

[ADR 0147](../docs/adr/0147-joint-plans.md) records the predictions
and the failed first fit. The corrected panel made fewer errors
on the new single questions than its predecessor. It still missed
every answerable continuation. Keep the reader and the native
implementation experimental. Ordinary `python chat.py` is unchanged.

## What the panel sees

The [encoder](plan_model.py) hides magnitudes. It supplies word
IDs, mention addresses, exact word repetitions, links to the
one-word gloss following each number, membership in the final
span and the number of mentions. A convolutional reader ranks
complete candidate plans. Two, three and four literals give
9, 29 and 68 candidates, including insufficient and non-request
alternatives. Operand order distinguishes subtraction and
division. Products and ratios carry a separate target address.
A majority must agree on the entire plan. Losing that vote is
not evidence the question is impossible.

The [Chat trial](plan_chat.py) keeps the previous request gate,
uses the same reader for every eligible new problem and leaves
active follow-ups to the [previous panel](QUERIES.md). The
scorer saw 47 of the 48 single questions. It does not choose a
reader by benchmark or query keywords. Integers and fractions
are executed exactly outside the network. As before, a displayed
answer can follow from a mistaken reading. All candidate runs
blocked network connections and local model requests.

Each [fit](results/plan_fit.json) saw 3,600 older examples,
8,256 [new lessons](plan_lessons.py) and 1,383 additional draws.
One arm repeated 461 [screened MAWPS examples](role_mawps.py)
three times. The control sampled existing generated messages with
replacement, matched by operation and number of mentions. Both
marginalized unspecified product targets on those extra draws.
Same vocabulary, paired initial weights, 12 epochs, batch 128 and
seeds 11, 23, 47. The control reserves the same vocabulary slots
but does not train on the authentic sentences. Sentence diversity
and repetition differ, so this is a test of replacing draws.

## Where the evidence changed

The writer supplied [64 histories](plans_blind.json). A separate
annotator supplied the [key](plans_keys.json). The first fits
started before the final lesson edit. Reconstructing that draft
reproduced both original training digests. An incidental number
could reuse the quantity slot in multiplication. The revised
curriculum changed 144 plan labels. Also clarified the monthly
rate wording. Old and new totals, operation counts and vocabulary
checks alone could miss an edit. The audit now reconstructs the
training tensors and the tests reject duplicated synthetic
placeholders. The draft weights are quarantined outside the
active roster.

With the draft fits, the first public score was 697. The fixed
extractor left 432 digit-bearing answers unparsed. Returning a
standalone value for sums, differences and division, with the
work in the explanation, brought this to 820. No paths or
stored states changed on the 64 writer cases. That draft got
16/36 singles and 0/12 follow-ups. It is invalid as evidence for
the corrected curriculum. The repeat used the same architecture
and the unmodified extractor. **Its evaluation is open.**
The writer was independent, but the questions had been seen
before refitting. Do not treat this as fresh confirmation.

## Same messages, two ways of scoring

Every method saw identical user messages. The longer tests
retain each method's own replies. The [sealed scoring report](results/plan_score.json)
checks alignments, model and output hashes. The strict score
uses the existing public extractor and the two existing Qwen
instructions with a final-line decoder. A separate reviewer
saw only distinct final replies in digest order. The corrected
run reuses 223 exact matches and adds 30 newly reviewed replies.
The [annotations](plans_review.json) give visible numeric
commitments, including prose. Neither grade certifies the unit
or the explanation.

Each cell shows correct / wrong / unanswered on answerable
cases. Extra counts numbers on 12 insufficient single questions
and four insufficient continuations respectively.

| Method | 36 single | Extra | 12 longer | Extra |
|---|---|---:|---|---:|
| Plain Chat | 4 / 1 / 31 | 2 | 0 / 0 / 12 | 0 |
| Previous experimental reader | 10 / 14 / 12 | 9 | 0 / 6 / 6 | 0 |
| Generated control | 15 / 5 / 16 | 5 | 0 / 0 / 12 | 0 |
| Mixed, primary | 15 / 7 / 14 | 6 | 0 / 3 / 9 | 0 |
| Mixed, hide spelling | 11 / 15 / 10 | 9 | 0 / 0 / 12 | 0 |
| Mixed, remove equality links | 3 / 11 / 22 | 4 | 0 / 6 / 6 | 0 |
| Qwen numeric, strict | 18 / 15 / 3 | 9 | 4 / 4 / 4 | 3 |
| Qwen numeric, reviewed | 20 / 15 / 1 | 10 | 4 / 8 / 0 | 3 |
| Qwen shared, strict | 12 / 0 / 24 | 5 | 2 / 0 / 10 | 1 |
| Qwen shared, reviewed | 31 / 5 / 0 | 7 | 3 / 8 / 1 | 4 |

The two grades agree for all Corollary methods. The primary
attempted 22/36 and 3/12. It got 7/12 rates, 0/6 sums, 3/6
differences, 2/6 products and 3/6 divisions. Singles by seed
were 13, 18, 15 mixed and 13, 14, 16 generated. The primary
improved by five over the previous reader. Replacing generated
draws with real examples did **not** improve its total. The
generated panel got 10/12 rates. Mixed got 1, 3 and 3 out of
four with the divisor first, middle and last. Only one of 12
fixed numeral groups got three operations right and stayed quiet
on the fourth. That group also had all three exact arithmetic
plans. No group had all four exact plans, including the explicit
missing-information label. No method completed all four
continuations of any conversation family.

## Why a correct calculation can fail

A table keyed by literal count alone recovers 1,536 of the
8,256 synthetic plans. All seven decisions appear at each of
16 fixed numeral sequences. Divisor positions each occur 1,152
times. Division and subtraction both occur equally often in
each direction. All 8,256 masked messages are distinct. Even
so, holding out one domain at a time still lets a lookup by
length and positions recover 5,838 plans. Include hidden-view
links and that becomes 7,780. Neither table found a match
among the 52 distinct independent openings. Neither arm had an
exact training overlap on them. The tables show why fresh
numbers or nouns alone are a poor measure of progress.

The [noun audit](results/plan_audit.json) found 30 surface
mismatches in 156 literal glosses against separately annotated
[noun heads](plans_heads.json). Even when the raw panel had
the complete product or rate plan, two of 13 output glosses
were wrong. For “8 identical bowls” the system said “14
identical.” Supplying head nouns for the links alone changed
six single votes, lowering exact raw plans from 16 to 14.
The isolated panel sees every input. Chat admits only 47.
These post-hoc controls do not improve the main score.

Consider “You archive 4 hours of the recordings and I archive
the other 5 hours.” At 6 gigabytes per 2 hours, the answer to
“How many gigabytes do my recordings take up?” is 15. Reverse
the person and it becomes 12. The panel chose the right opening
but never recorded the split. Across four prefixes it opened
three correctly, called all three assignments unclear and
skipped the fourth. It read the requested person correctly on
all six questions it reached. The [controlled replay](results/plan_intervention.json)
pins both shares to actual earlier mentions. Supplying just
the opening or just the requested person recovered zero of
eight personal questions. Supplying the shares recovered six.
Supplying both opening and shares recovered eight with correct
addresses. Supplying the requested person added nothing in
any combination. Reversing that person with perfect state
gave eight errors. All five diagnostic predictions held.
This isolates the next supervised task. None of those supplied
answers count toward conversational performance.

## Retention and cost

[Public retention](results/plan_retention.json) dropped from
851 / 427 / 472 to 828 / 384 / 538 correct / wrong / unanswered
across 1,750 items. Coverage dropped from 73.0% to 69.3%.
There were 98 gains, 121 losses and 196 newly wrong numbers.
Both formal tasks stayed at 250/250 and object counting at
173/250. SVAMP fell from 178 to 155/1,000. The separate split
SVAMP set rose by one to 264/1,000. It is part of the 1,312
prefix checks. Writer seven had a gain, a loss, two new wrong
answers and four new unsolicited numbers. Twelve of 16 scripts
completed, up one. The earlier 48 openings improved from 12 to
23/40 answerable. The earlier shares stayed at 16/28, the
question set at 14/42. The original recipe returned 16 eggs
and then three for the assistant's dozen, but the preference
conversation in between still failed.

The [native trial](results/plan_bench.json) changes only the
complete-plan neural forward pass. Python keeps encoding,
voting, state and arithmetic. The guard snapshots frozen
parameters and checks a qualified local library before use.
It repeats the entire vote in Torch when a margin is at most
0.0002 or the native call fails. It allocated 510,708 packed
bytes in addition to reference models. Setup took 925 ms.
The audit covered 102,414 valid logits on 1,238 calls with
one retry, no failures and maximum absolute difference
0.00001526. All checked evidence agreed. Across six alternating
warm rounds including reset and state capture, median time
for all 64 histories fell from 150.03 to 92.48 ms, 38.4%.
Median time in replies per history fell from 1.25 to 0.46 ms.
Warm timings exclude setup. The speed gain applies to this
experimental path only.

On the same histories, greedy Qwen2.5-1.5B-Instruct in FP16
on an RTX 5080 Laptop GPU had reply medians of 183 ms numeric
and 1,137 ms shared. Both prompts had one final truncation at
the 192-token cap. Model setup took 4.36 s and peak allocated
GPU memory reached 3,154,018,816 bytes. Running both prompts
took 234 s. This was a separate generation stack. Corollary
does substantially less language work and still trails on
reviewed answers.

## Reproduction

Use the [existing readers, archives and qualified build](QUERIES.md#cost-and-reproduction)
including the [MAWPS and ASDiv-A pins](role_mawps.py).
Python 3.13.12 with Torch 2.13.0+cu130 fit all six 42,559
parameter readers in 56.83 s on CUDA. The `plan-fits` directory
must be absent to train. Use a fresh directory to check an
existing installation. The loader checks the six checkpoint
hashes against the tracked receipt. Times may differ.
The reference used Python 3.14.3, Torch 2.10.0+cu130 and
Transformers 5.13.1. Its interpreter is `$gpu` below.
Use a fresh output directory and PowerShell 7.

```powershell
$out = "../plan-captures"
New-Item -ItemType Directory $out
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:HF_HUB_OFFLINE = "1"
python -B experiments/plan_fit.py experiments/results/plan-fits > "$out/plan_fit.json"
& $gpu -B -m experiments.plan_reference experiments > "$out/plan_reference.json"
python -B experiments/plan_capture.py > "$out/plan_dialog.json"
python -B experiments/plan_capture.py --retention > "$out/plan_retention.json"
python -B experiments/plan_bench.py $out
python -B experiments/plan_score.py $out
python -B experiments/plan_audit.py
python -B experiments/plan_intervention.py $out
python -B -m unittest tests.test_plans tests.test_plan_intervention
```

The two capture processes took 12.49 and 18.13 seconds,
the audit and six paired rounds 21.86 seconds, the training
overlap audit 8.00 seconds and the intervention 3.94 seconds.
Only the small reports and independent annotations are tracked.
The generic `ordered` column denotes the primary mixed trial.
Any changed answers require a fresh anonymous review.
