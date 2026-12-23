# Which pair did the speaker request?

## Before training

Use the [strict MAWPS screen](TURN-OPERANDS.md) with three or four
source amounts and no question operands. At most 98 usable examples,
no division and one four-amount case are known. Keep only cases
whose visible digit positions align with parsed amounts and fit
within 96 tokens. Expect at least 90. Do not use any public test
or independent history for fitting. Preserve all eligible examples
and their measured hash, never the original source text in Git.

Generate 1,440 paired training stories with different requested
pairs under the same operation. Include three and four mentions,
coordinated and competing roles, actions and numerical echoes.
Expect hiding the question to force at least 1,440 errors on the
training rows. Check whether breaking overlap and uncommon-word
identity introduces at least one forced error. Repeated rows may
still conflict after masking. Count actual representation collisions.

Use three seeds per condition. Rank unordered pairs across equally
marked copies of one input. Keep the architecture and vocabulary
fixed, use a secondary six-way ordered calculation loss on the
correct pair, train the same number of updates per seed and
verify the exact label order. Compare full, hidden request, broken
word links, one repeated question per generated story and
class-matched generated replacements for the real examples.
Only the last removes authentic training supervision. All share
vocabulary statistics. Use four draws of each screened row.
Retain and rebuild every fit independently.

## Before public replay

Use the existing four-message selector and ordered admission
vote. Change only memory arithmetic. A two-amount source has one
possible pair. At higher arity rank all unordered pairs before
arithmetic feasibility checking. Restrict the earlier frozen
arithmetic vote to the winning two positions, retaining its
missing option. Compare fixed first and last positions. Also
compare the new model's own calculation head. Keep the original
wide reader, including all incidental mistakes. No new chat flag,
phrase checks or routing by benchmark. The hidden condition
hides the question from the new ranker only.

On all 1,000 two-turn public histories expect full to gain at
least 15 correct against wide (248) and at least ten against
hidden. Expect at least ten new errors and fewer correct than
numeric Qwen (441). Require exact reproduction of the old answers.
On the 56 opened crossings varying the pair at fixed operation,
predict at least eight fully correct, at least three more than
hidden, one more than repeated and one more than broken. A
benefit from authentic examples is uncertain. Expect at least
one loss on earlier writers. Check all 1,750 unmodified public
outputs, all script replies and previous histories. No selection
of a condition after seeing results.

## Before the next writer

After freezing, seek 24 independent same-history pairs. Twelve
change just the unordered pair under a fixed operation, four
change operation on the same pair, and eight change support
for a claim. Include numeric selectors, corrections, unrequested
remarks, conditional or reported information and confusable
entities. Use three or four source quantities. Require legal
distractor calculations. Inspect every user turn. Require exact
source, operand, operation and number for a program match.
Compare the ordinary and frozen readers with all conditions.
Expect at least four complete pair changes, two more than wide,
two more than hidden and one more than repeated. Predict at
least one unsafe answer and one premature one. Expect median
CPU sessions below five milliseconds but fewer supported hits
than the reference instructed to wait. Include shared, numeric
and wait Qwen prompts prospectively and judge every commitment
under both strict parsing and a separate anonymous review. Verify
no-history, altered-assistant, reset and native parity controls.
Measure setup and repeated sessions separately. Expect fewer
than 5% individual native retries and at least 10% lower median
proposal execution time. No expectation of faster entire chat.

## Training and controls

The [trainer](binding_fit.py) used all 98 strict MAWPS rows from
the three and four quantity screen. Each [generated story](binding_lessons.py)
keeps the operation fixed but asks about two different pairs with
distinct legal answers. There are 720 stories each with three and
four amounts. Addition, subtraction, multiplication and division
account for 576, 432, 216 and 216 stories. Of 306 stories with
numerical echoes, 78 change only the numeral the question repeats.
We revised a bag template before training to state its contents.

With 3,272 rows per epoch including 392 real draws, each pass
scored 14,148 proposals. Every condition shares 298 vocabulary
entries including two markers, plus 96 local addresses. Use the
[previous features](turn_fit.py) and spelling overlap with the
external EWT forms. Mark two source digit positions by token
ID. All flags stay fixed within the list. Numerals have no value
embedding. Uncommon words get local IDs. In broken, those IDs
are separate per turn and overlap flags disappear. The common
vocabulary remains visible.

The score for a proposed pair is logit one minus logit zero,
averaged across models at inference. Fit with cross entropy over
three or six candidates and 0.35 times cross entropy for a six-way
relative calculation on the correct pair. Eight epochs with AdamW,
learning rate 0.004 and 64 stories per batch. Keep the same seed
for initialization and order across conditions. Adjacent stories
share ordered labels, so the repeat condition can duplicate one
question from each without changing the label sequence. Generated
replacements match arity, positions and ordered operation.

The [receipt](results/binding_fit.json) shows no forced pair errors
on full. Hiding requests forces at least 1,440 on full inputs and
none with repeated supervision. Broken forces 79. At least 78 of
these are already explained by the selector numerals. These checks
meet the predictions and establish input distinguishability only.
The first fit took 85.707 seconds, a byte-identical rebuild 86.305.
All 15 checkpoints have 15,160 parameters apiece, 1,033,095 bytes
together. Freeze `1b5248c` preceded the independent writer.

## Public stories split across two messages

[Every method](results/binding_public.json) got all 1,000 bodies
and questions, each in a fresh offline Chat. The numeric Qwen
control comes from the [previous study](TURN-PROGRAMS.md).
The selection column counts correct pairs **before arithmetic**
on 352 admitted cases with three or four amounts and uniquely
bound source equations. Wide has no separate ranker. The next
column requires all four programs on each of the 56 opened blocks
changing only the pair. The last covers all 92 legal contrasts.
Crossed variants do not enter public scores.

| Reader | Right | Wrong | Unscored | Pair of 352 | Exact of 56 | Exact of 92 |
|---|---:|---:|---:|---:|---:|---:|
| Earlier wide | 248 | 510 | 242 | — | 4 | 9 |
| First two | 195 | 517 | 288 | 88 | 0 | 4 |
| Last two | 222 | 474 | 304 | 124 | 0 | 2 |
| Full | 263 | 476 | 261 | 189 | 7 | 16 |
| Repeated | 256 | 484 | 260 | 186 | 5 | 13 |
| Hidden | 202 | 510 | 288 | 117 | 0 | 3 |
| Broken | 206 | 510 | 284 | 103 | 0 | 3 |
| Generated replacements | 248 | 487 | 265 | 181 | 9 | 18 |
| Joint | 144 | 405 | 451 | 189 | 4 | 5 |
| Numeric Qwen | 441 | 469 | 90 | — | — | — |

Full gained 54, including 49 exact, and lost 39 against wide.
Net gain met the prediction exactly. It introduced 46 wrong
answers, with 73.9% coverage. Hidden trailed by 61. The three
individual voters got 249, 263 and 249 right. Full missed the
eight-block prediction by one. Its gains against hidden, repeated
and broken met the predictions. Both blocks with a repeated value
after crossing contributed to the 16 successes. Counting only
pair consistency, full and repeated both solved 13/56. There
is evidence that these readers use questions, weaker evidence
that matching requests on the same training facts is necessary.
Replacement of authentic draws helped on crossed blocks and hurt
on the full 1,000. Do not choose the best variant per test.

All local methods emitted 416 premature numbers. Full got 156
final answers right without an early number, against 140 for
wide. The joint policy uses the same selected pairs but its
auxiliary head chooses before checking legality and lacks the
frozen missing option. Its result confounds the operation model
and policy. Full lost eleven right pairs at the missing vote
and joint lost 56 at execution.

The [retention check](results/binding_replay.json) matched all
1,750 standalone outputs and traces for wide, full, typed and
joint. These retain the previous experimental one-turn reader
at 855 correct, 441 wrong and 454 unscored. All 66 script replies
held, including the five incomplete scripts. Across five previous
writers full and wide both got 67 of 116, 33 wrong and 16
unscored. Both answered 35/52 unsupported. Full lost one hit on
the first writer and gained one on the second, with premature
numbers rising from 64 to 66. The regression prediction held.

## Sixth writer

The [48 histories](binding_blind.json) have 24 distinct shared
prefixes, 110 turns before the final questions and 40 supported
answers, ten per operation. We stored the local and reference
transcript digests and obtained [independent annotations](binding_review.json)
of all 281 distinct replies in hash order before opening the
[key](binding_keys.json). We restored the frozen control to the
roster after freezing weights. No new phrase rules or Ollama.

The first key check incorrectly required a repeated numeral to be
an operand. It can identify an exclusion. We corrected the check to
require that numeral in the source, retaining every question, answer
and label. On cases 28, 29 and 47 there is no alternative yielding
a different legal answer with the same operation. All 12 contrasts
changing the pair have such distractors. Two of the four echo
contrasts change only a digit string.

[Results](results/binding_grade.json) after review follow. Wrong and
unscored refer to the 40 supported questions. Coverage includes all
48. Unsafe counts answers on eight insufficient histories. Early
counts numbers before the question, including duplicate prefixes.
A complete pair needs both correct outcomes including an explicit
decline on an unsupported request. Quiet pairs also avoid early
numbers. Change counts the 12 contrasts changing the required pair
under a fixed operation. Each time is a warm median for a history.

| Reader | Right | Wrong | Unscored | Covered | Unsafe | Early | Pairs | Quiet | Change | ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ordinary | 0 | 0 | 40 | 0 | 0 | 6 | 0 | 0 | 0 | 0.76 |
| Frozen | 1 | 1 | 38 | 2 | 0 | 20 | 0 | 0 | 0 | 1.21 |
| Wide | 10 | 15 | 15 | 31 | 6 | 24 | 1 | 1 | 0 | 2.27 |
| Full | 15 | 11 | 14 | 32 | 6 | 26 | 4 | 3 | 1 | 2.41 |
| Repeated | 14 | 12 | 14 | 32 | 6 | 26 | 3 | 2 | 0 | 2.60 |
| Hidden | 2 | 20 | 18 | 26 | 4 | 22 | 2 | 2 | 0 | 2.63 |
| Broken | 5 | 18 | 17 | 28 | 5 | 20 | 1 | 1 | 0 | 2.47 |
| Generated replacements | 13 | 13 | 14 | 32 | 6 | 26 | 2 | 1 | 0 | 2.40 |
| Joint | 6 | 17 | 17 | 27 | 4 | 28 | 1 | 1 | 0 | 2.04 |
| Qwen shared | 19 | 19 | 2 | 46 | 8 | 16 | 5 | 3 | 4 | 732 |
| Qwen numeric | 23 | 17 | 0 | 48 | 8 | 78 | 5 | 0 | 3 | 533 |
| Qwen wait | 24 | 13 | 3 | 45 | 8 | 12 | 5 | 5 | 4 | 709 |

Full's strict and reviewed final scores agree. Under the strict
numeric parser Qwen shared, numeric and wait respectively had
4/8/28, 22/14/4 and 15/6/19 right/wrong/unscored, 2/8/6 unsafe
and 4/72/6 early. Two wait replies reached the generation limit.
Keep reviewed commitments distinct from strict completed numbers.
The reference is a different model on different hardware. Full met
the speed, early, unsafe and reference predictions. The three
seeds alone got 10, 14 and 14 supported hits.

Full retrieved the intended message on 38 of 40. It chose the
right quantities on 20 before calculation and gave 15 exactly
grounded answers. Twelve used a nonadjacent message. Thirteen
final attempts were denied, including eleven supported questions.
Three more got a missing vote. The four successful pairs include
two support contrasts and one operation change. Just one varied
the quantities, missing the prediction of four and both two-pair
margins. The one-pair advantage over repeated held. None of eight
word-only quantity contrasts succeeded. These results do not
justify replacing the default or claiming a general advantage.

For six hours of kiln rental, the reader selected both the $14
and $19 rates correctly, yielding $84 and $114. For novels and
biographies it selected both pairs, but multiplied 126 by 18
instead of dividing on the novels question. Asked for runners
outside a given wave it added 23 and 31 under both readings.
Changing just the answer head cannot fix that error. No reader
returned a final number without the earlier messages in the local
controls. Full passed assistant substitution and reset on all 48.

## Open diagnosis before changing admission

Replay all 1,000 split stories and all six opened writers with the
ordered gate and an always-open gate, for wide and full. Close that
gate on full as a control. Keep the fallback paths and all earlier
turns. Predict opening full recovers at least two exact answers
on writer six, adds at least two wrong answers there and increases
unsupported answers across writers. Predict no change to early
public numbers even with the closed gate, since the gate needs
history. Attribute early numbers to prior calculations, standalone
or other paths and deduplicate earlier prefixes separately. As a
simple symbolic control, rank amounts by spelling overlap with the
question within four tokens either side, counting repeated digits
too. Weight matches by 1/(1 + distance), breaking ties by earlier
position. Compare on the same admitted sources before arithmetic.
Expect full to beat it on public three and four amount questions
and to miss at least one that overlap gets right on writer six.
Treat all results as diagnostic, never a new blind test.

The [intervention](results/binding_gate.json) confirmed all five
predictions. With all other paths live, closing memory suppressed
every final answer on these splits. All 1,000 first replies were
identical in every condition. Of the 416 numbers, 304 had a
standalone trace and 112 had no candidate trace. Across six
writers the denominator is 156 supported and 60 unsupported
requests. Older writers need separate annotations before treating
every earlier number as unsolicited.

| Policy | Split right / wrong / unscored | Six writers right / wrong / unscored | Unsafe | Earlier numbers |
|---|---|---|---:|---:|
| Wide | 248 / 510 / 242 | 77 / 48 / 31 | 41 | 88 |
| Wide open | 303 / 625 / 72 | 85 / 61 / 10 | 54 | 142 |
| Full closed | 0 / 0 / 1,000 | 0 / 0 / 156 | 0 | 47 |
| Full | 263 / 476 / 261 | 82 / 44 / 30 | 41 | 92 |
| Full open | 313 / 592 / 95 | 93 / 54 / 9 | 54 | 147 |

Opening full recovered two exact answers on the sixth writer,
added five wrong answers on supported cases and two more unsafe
answers. Of 55 distinct earlier prefixes, 13 elicited numbers
under full. Five came from memory, five from standalone readings
and three had no candidate trace. Opening produced 22, closing
still produced eight. No gate input exceeded its length limit.

The first spelling audit included three public cases requiring an
operand from the question. We excluded these from both selectors
to match the original 352 eligible admitted stories. All public
scores still cover 1,000. Both chose the right pair on 117,
full alone on 72, spelling alone on 44 and neither on 119. On
28 admitted three or four amount cases with correct retrieval
from writer six, the counts were 14, 6, 2 and 6. Score the
decision to answer separately from the evidence supporting it.
A positive score for an unsupported question can reflect a real
request, even though the system should decline the calculation.

## Cost and reproduction

See [native checks](BINDING-NATIVE.md) for guards, retries,
the rejected slower draft and paired timings. Across 288 complete
sessions Rust saved 21.7% against batched CPU Torch with identical
answers and traces. In the fresh capture full had p95 4.83 ms
and took 0.136 s total. Loading the pair fits took 28 ms and
qualifying the panels 120 ms. These are incremental setup costs.
Previous components and warming all fifteen arms took about
another 1.86 s. Split SVAMP full took 2.33 s, the retained numeric
reference 653.19 s.

Qwen2.5-1.5B-Instruct used the [same reference](TURN-PROGRAMS.md#cost-and-reproduction),
greedy batch one, fp16, 192 tokens per reply, Python 3.14.3,
Torch 2.10.0+cu130, Transformers 5.13.1 and RTX 5080 Laptop GPU.
For shared, numeric and wait, setup took 23.01, 4.02 and 4.03 s,
sessions 38.60, 43.98 and 76.38 s and p95 1.58, 2.55 and 4.54 s.
Peak GPU allocation was at most 3.15 GB. Totals include the
first session. Percentiles exclude it. These timings describe
one machine and include response generation.

Use the previous training prerequisites, Python 3.13.12, Torch
2.13.0+cu130, the newly qualified native library and PowerShell 7.
The trainer requires a new directory. For the reference set
`$gpu` to the separate interpreter. Keep decoded replies outside
Git. Changed outputs require new seals and independent review.
The original CPU runs took 86 s for the public controls and extra
crossings, 34 s for retention and 19 s for the opened gate study.

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$out = "../binding-captures"
New-Item -ItemType Directory $out
python -B experiments/binding_fit.py experiments/results/binding-fits
python -B experiments/binding_public.py
python -B experiments/binding_replay.py
python -B experiments/binding_capture.py > "$out/dialog.json"
Get-Content -Raw experiments/binding_blind.json | & $gpu -B -m experiments.history_reference --prompt shared > "$out/shared.json"
Get-Content -Raw experiments/binding_blind.json | & $gpu -B -m experiments.history_reference --prompt numeric > "$out/numeric.json"
Get-Content -Raw experiments/binding_blind.json | & $gpu -B -m experiments.turn_reference > "$out/wait.json"
python -B experiments/binding_score.py $out digest
python -B experiments/binding_score.py $out anonymous
python -B experiments/binding_score.py $out
python -B experiments/binding_measure.py "$out/dialog.json"
python -B experiments/binding_gate.py
python -B -m unittest discover -s tests -p "test_binding*.py"
```
