# 0135. Which calculation, and whose things?

Status: experiment. Keep the released Chat. Retain the native panel
as an optional implementation of a measured stage. Reject both
proposed readers as defaults.

A change in the question can require a different calculation on
the same amounts. A change in the name can make the question
unanswerable. We got both calculations right for a ticket sale
and a tile mosaic. We also gave Niko 61 spoons from Omar's delivery.

## What ran

The [protocol](../../experiments/TYPED-REQUEST.md) separates the
original selection from secondary comparisons, then a diagnostic
after opening the new replies. All Corollary candidates use the
existing offline Chat. No task label, answer or new phrase rule
selects a reader. The candidate gets one preceding unanswered
message if the new request supplies no new explicit quantity.
A premature number can therefore lose the source on the next
turn. There is no fact-store update. No Ollama or new chat switch.

[Three new fits](../../experiments/results/typed_fit.json) use
the earlier convolutional architecture. Each has 13,602 parameters,
a pooled eligibility decision and tags for two people and a category.
At most 512 ordinary vocabulary entries are learned. We trained on
7,200 role examples, 6,000 list lessons, 7,204 existing program
examples and 461 strictly screened MAWPS examples. Eight epochs on
one CPU thread took 16.77–18.35 seconds per fit. The three files
total 201,990 bytes and rebuilt byte for byte.

The [training audit](../../experiments/results/typed_audit.json)
found 20,727 distinct token sequences and 17,035 distinct encodings
in 20,865 rows. No encoding received conflicting supervision. No
exact tokens or encoded rows matched any public question or the
three writers' sources, queries or joined messages. This checks
these training rows only. It cannot exclude exposure in a prior
reader or a public language model.

We kept anonymous identity outside the network. For 1,200 positive
training pairs the only change is which name appears in the request.
Both names encode identically. All 1,200 passed or stopped correctly
when comparing the predicted addresses in the original text, and all
1,200 mismatches got through without the comparison. These are
in-sample controls. The generator draws events and questions
independently. In 63 pairs a purchase question contained “buy”
without “bought” or “market” in the statement. Eligibility is weak
supervision for request type. It cannot establish that buying
actually happened.

The [selected method](../../experiments/typed_request.py), Words,
requires a majority on eligibility and on each position. It can
miss both names and proceed. A predicted category uses earlier
noun spans, [suffix lookup](0134-noun-boundaries.md) and paths
in Open English WordNet. A binary request can use the frozen
[linked roles](0107-english-sources.md). The arithmetic panel
votes over executable programs and a missing answer. It assumes
nonnegative results. [Independent controls](../../experiments/PAIRED-ARITHMETIC.md)
show the price of this assumption on signed reversals. Execution
here uses the exact Python integer reference.

Scope uses the new category decision to invoke the older count
resolver, with its own learned admissibility and symbolic search.
That search may choose a different category. Open tries the older
count reader then arithmetic without the new gate or owner check.
Quorum requires half the valid arithmetic probability mass. It has
no calibration guarantee. Masked hides the question only from
the arithmetic scorer. Difference always subtracts the smaller of
the first two amounts from the larger at that stage.

## Public results

[All 17 replays](../../experiments/results/typed_replay.json)
include 1,750 prompts and 16 scripts each. Right, wrong and unscored
below total 1,250 language items. The last column adds correct
formal answers on the same 500 expression prompts.

| Method | SVAMP / 1,000 | Counts / 250 | Right | Wrong | Unscored | All right / 1,750 |
|---|---:|---:|---:|---:|---:|---:|
| Released | 17 | 0 | 17 | 81 | 1,152 | 517 |
| Counts only | 24 | 173 | 197 | 126 | 927 | 697 |
| Words, selected | 182 | 173 | 355 | 441 | 454 | 855 |
| Words without identity check | 185 | 173 | 358 | 451 | 441 | 858 |
| Signed | 151 | 173 | 324 | 476 | 450 | 824 |
| Masked | 121 | 173 | 294 | 530 | 426 | 794 |
| Difference | 146 | 173 | 319 | 511 | 420 | 819 |
| Scope, secondary | 181 | 193 | 374 | 459 | 417 | 874 |
| Scope with quorum | 154 | 193 | 347 | 358 | 545 | 847 |
| Open | 271 | 193 | 464 | 729 | 57 | 964 |
| Open with quorum | 226 | 193 | 419 | 521 | 310 | 919 |
| Open with difference | 229 | 193 | 422 | 813 | 15 | 922 |
| Shared Qwen2.5 1.5B | 341 | 17 | 358 | 521 | 371 | 501 |

Words gained 338 answers over the release and introduced 360
wrong numbers, all on previously unscored inputs. Against the
previous suffix reader, Words repaired three errors, lost one
correct answer to an error, turned three errors into abstentions
and introduced 325 new errors. Against Masked it gained 103 and
lost 42, including 41 now wrong. Only 73 SVAMP answers and ten
counts were right for both Words and the [shared reference](../../experiments/results/long_reference.json).
That leaves 272 right only for Words and 275 only for Qwen. To
reproduce, intersect the zero-based `correct` indices in `words.json`
with `c` in the concatenated SVAMP and object-counting `outcomes`.

The predictions for absolute totals and the shortcut held.
Identity checking cost three correct answers and suppressed
ten errors. Scope's aggregate lead comes from counts. Even
Open with Difference exceeds 358 while making 813 errors.
Taking Qwen's last literal instead of strict formatting gives
515 language hits. [Numeric Qwen](../RELEASE-v0.28.0.md)
gets 505 on SVAMP alone. No evidence here supports a general win.

Words changed two of 66 script turns, both initial fallbacks,
in bracelet correction and catalog subtraction. The same 11/16
scripts completed. On the earlier and recent split sets Words got
13/32 and 13/24 with five and three fully evidenced pairs.
Scope got 14 and five with four and one. Removing history left
Words at zero on both. Joining yielded 14 and 13. Words committed
on six earlier opening turns and none on the recent set. It gave
one unsupported earlier number, and still answered 18 on an older
negation control. Relative to [the adjacent reader](0133-source-counts.md)
the anticipated regression held. Relative to the suffix reader
the earlier score rose by three and the recent total held.

## Independent conversations

After all opened replays, a separate writer without repository
access created [12 contrasts](../../experiments/typed_blind.json)
and a [separate key](../../experiments/typed_keys.json). Each
system saw the same two user turns in a clean session and its
own intervening reply. The key was opened after capture. A second
independent agent reviewed [102 distinct replies](../../experiments/typed_review.json)
in hash order without labels, including opening turns and joined
and source-removed controls. It extracted one visible numerical
claim, including numbers before a trailing Boolean. This is one
blinded reading, subject to judgment. An opening claim need not
answer the eventual question.

[Complete scores](../../experiments/results/typed_grade.json)
include every variant. The first three columns cover 16 answerable
questions. Unsupported counts numbers on eight others. A confirmed
pair needs two correct answers or a correct answer and the explicit
Chat fallback or decoded Unknown. An unparseable reply or Boolean
cannot confirm a refusal. Opening counts first replies with a number.
Strict scores extract a number with each system's existing format.

| Two turns | Right | Wrong | Unscored | Unsupported | Confirmed / 12 | Opening / 24 |
|---|---:|---:|---:|---:|---:|---:|
| Plain or source removed from Words | 0 | 0 | 16 | 0 | 0 | — |
| Symbolic count fallback | 2 | 3 | 11 | 2 | 1 | 0 |
| Earlier adjacent | 1 | 2 | 13 | 0 | 1 | 0 |
| Words, strict or reviewed | 8 | 2 | 6 | 3 | 2 | 1 |
| Without identity check | 9 | 2 | 5 | 3 | 3 | 1 |
| Masked | 7 | 3 | 6 | 2 | 2 | 1 |
| Difference | 5 | 5 | 6 | 3 | 0 | 1 |
| Scope | 7 | 2 | 7 | 2 | 2 | 1 |
| Open | 5 | 1 | 10 | 1 | 3 | 17 |
| Open with quorum | 9 | 2 | 5 | 3 | 4 | 6 |
| Qwen shared, strict | 1 | 2 | 13 | 4 | 0 | 0 |
| Qwen numeric, strict | 9 | 3 | 4 | 7 | 2 | 21 |
| Qwen shared, reviewed | 10 | 5 | 1 | 8 | 2 | 10 |
| Qwen numeric, reviewed | 13 | 3 | 0 | 8 | 3 | 24 |

The stronger prompt improved strict coverage and increased strict
unsupported commitments as predicted. Review found eight unsafe
numbers for both prompts. Words returned 13 numbers across all
24 questions. Numeric Qwen returned 19 strictly and 24 on review.
Words solved both operation pairs 9 and 12, neither owner nor
authority contrasts. All eight correct answers used the actual
preceding source, expected operands and operation or noun paths.
None of the four correct answers requiring a named person also
had that person's two addresses. Removing the identity check
recovered Mara's purchase. It lost no correct owner pair,
contrary to prediction. Joining the messages gave eight correct
and three wrong on answerable questions. Keeping only the second
message gave no numbers.

The reader treated a proposed layout as current, combined miles
and minutes into 108 and multiplied two prices into 104 before
the question arrived. It answered the ticket sum and difference
and divided stickers among bags correctly, then subtracted to
compute a marble total. These observations rule out promoting
the higher public score or using ungated arithmetic as a fallback.

The [opened address test](../../experiments/results/typed_addresses.json)
found **zero of 16** named histories with both exact name positions.
Ten had both words outside the learned vocabulary. All 16 passed
the raw gate. Enforcing both names everywhere silenced all 24.
Supplying gold positions at the identity check after majority
preserved the gate and category, suppressed the wrong spoon answer
and **recovered** the plant count. The latter contradicts the
prediction. The tool measures a possible repair, outside the
benchmark. There were no supported owner pairs.

## Runtime and cost

[One guarded Rust call](../../experiments/INVENTORY-PANEL.md)
replaced three in the experimental panel. On 1,679 eligible inputs
out of 2,006 all 5,037 gates and 161,475 active tags matched.
Five calls retried the panel in Torch. Median stage time dropped
39.7–41.3% relative to three Rust calls. Sharing the input buffer
in Python alone accounted for some of that gain. Words used the
new panel on 1,145 eligibility and 459 noun calls during the
public and script replay, with zero retries. Scope still calls
the older resolver separately. Guarding the new panels preserved
all Chat replies, trace digests, scripts and earlier controls
against Torch for Words and Scope.

On one CPU thread the selected path took 1.994 s over the public
prompts versus 2.715 s for Torch and 0.670 s for plain Chat in
the paired run. Words had median 0.800 ms and p95 2.763 ms.
After imports, preparing the dependencies and strategy took
642 and 37 ms, followed by 59 ms for both ordinary Chat setups.
The language subset took 1.985 s for Words at batch one versus
119.952 s in the retained GPU Qwen run at batch 32. Hardware,
batching and output length differ. These totals measure workload
cost, not a matched latency ratio.

Fresh histories used batch one for both. Warm median and p95,
excluding the first history, were 2.87 and 3.84 ms for Words,
versus 3.64 ms median for its Torch equivalent and 0.85 ms for
plain Chat. The [separate timing replay](../../experiments/results/typed_phases.json)
matched every local reply and trace. It measured 0.824 and
0.646 ms medians for Words' opening and final turns. Medians
do not add. Qwen used greedy decoding up to 192 tokens per turn
on an RTX 5080 Laptop GPU. Shared and numeric whole-history
medians were 528 and 318 ms with p95 of 2,047 and 5,926 ms,
setup 6.78 and 4.23 s and peak allocations of 3.11 and 3.13 GB.
The first reference and CPU capture overlapped. Treat these small
samples as local observations.

## Reproduction

Use [the previous prerequisites](0133-source-counts.md#reproduction),
[the role checkpoints](0107-english-sources.md), a qualified
local library built with the [panel](../../experiments/INVENTORY-PANEL.md)
and PowerShell 7. Set `$cpu` to the CPU Python 3.13.12 executable
with Torch 2.13.0, `python` to the reference environment and
`$out` to a new empty scratch directory. Use an absent fit
directory for training or retain the three exact fits and skip
that line. [The loader](../../experiments/typed_request.py) checks
every receipt. Keep raw model responses outside Git.

```powershell
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:HF_HUB_OFFLINE = "1"
& $cpu -B experiments/typed_fit.py experiments/results/typed-request
& $cpu -B experiments/paired_arithmetic.py
$arms = & $cpu -B -c "import sys; sys.path.insert(0,'experiments'); import typed_request as t; print(' '.join(t.ARMS))"
foreach ($arm in $arms.Split(' ')) {
    & $cpu -B experiments/typed_replay.py $arm > "$out/$arm.json"
}
& $cpu -B experiments/typed_replay.py aggregate $out
& $cpu -B experiments/typed_dialogues.py pairs > "$out/pairs.json"
& $cpu -B experiments/typed_dialogues.py run > "$out/dialog.json"
& $cpu -B experiments/typed_dialogues.py phases $out
Get-Content "$out/pairs.json" -Raw | & $cpu -B experiments/typed_audit.py
Get-Content "$out/pairs.json" -Raw | python -B -m experiments.count_source_reference > "$out/shared.json"
Get-Content "$out/pairs.json" -Raw | python -B -c "import json,sys; from experiments import count_source_reference as r; r.reference.FORMAT=r.reference.NUMERIC; print(json.dumps(r.run(json.load(sys.stdin.buffer))))" > "$out/numeric.json"
& $cpu -B experiments/typed_dialogues.py anonymous $out
& $cpu -B experiments/typed_dialogues.py digest $out
& $cpu -B experiments/typed_grade.py $out
& $cpu -B experiments/typed_addresses.py
& $cpu -B -m unittest tests.test_typed_request tests.test_typed_grade tests.test_inventory_panel tests.test_paired_arithmetic
```

Compare non-timing evidence. A changed ordered transcript needs
new blinded review. The diagnostic uses supplied name positions
only after grading. Keep the corrected-request and receipt
experiments separate.

Next test whether roles survive crossing the same name between
buyer, bystander and queried person with both changed and unchanged
actions. Preserve the spelling and turn of each mention. Compare
a symbolic identity baseline with a learned address reader and
measure how often the correct operands attach to the wrong event.
