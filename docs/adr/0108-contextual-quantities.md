# 0108. Can a frozen encoder identify the right quantity?

**Retain the diagnostic. Keep the encoder out of chat.** The same
bank transactions can imply positive cash flow or negative spending
minus receipts. We gave each reader the transactions and just one
question. The best vector reader got both signs right in one of
16 new reversals. The reference got two.

[Predictions](../../experiments/VECTOR-ROLES.md) ·
[Training](../../experiments/results/vector_role_training.json) ·
[All readouts](../../experiments/results/vector_role_scores.json) ·
[Earlier readers](../../experiments/results/vector_role_controls.json) ·
[New reference](../../experiments/results/vector_role_reference.json) ·
[Forced decisions](../../experiments/results/vector_role_forced.json)

## Reuse language knowledge while keeping the arithmetic exact

Freeze the [stricter 7,204 examples](0107-english-sources.md).
Mask each number. Fit a linear classifier by ridge regression over
all possible mention pairs, weighting each problem equally. Six
classes select a program, including both directions of subtraction
and division. The seventh rejects this pair. Take the largest
margin above rejection across the request. If no margin is positive,
return MISSING. A failed exact calculation stays unscored.

The [hashed reader](../../experiments/role_vectors.py) uses word
and bigram counts in the request and within four words of each
number. The [external MiniLM](0081-dictionary-search.md) comparison
uses either one pooled sentence vector, or that vector plus both
masked token states. All have the same six layout features. With
a linear pooled head, the sentence contribution cancels between
two pairs for the same operation and orientation. This is a limited
test of one readout. It cannot settle what a vector can represent.
The hidden-question control masks words in the estimated last
sentence, retaining length and all number slots. A misplaced
boundary can leave part of the question visible.

The encoder stayed frozen. Load took 3.20 seconds for 90,852,864
parameter bytes. Feature building took 1.26 seconds for words,
64.41 for hidden and 65.97 for mentions. Pooling reused the
mention bank. Fitting the four readouts took 4.79 seconds in
addition. Each readout has 2,730 to 10,794 coefficients. The four
independent files total 244,644 bytes. An embedding service or a
language generator plays no part in the candidate.

## Public development questions

All 1,000 SVAMP questions count. A wrong number differs from an
explicit MISSING or no scorable result. All three lose here.
The program column requires both quantity addresses and the
operation on the 755 uniquely bound programs. Complete groups
require all answers sharing one statement. There are 117 groups.
Times are single-thread CPU milliseconds after the first request,
including feature extraction and execution, with other work active.

| Reader | Right | Wrong numbers | MISSING | Unscored | Exact program | Groups | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Words | 97 | 516 | 357 | 30 | 93 | 0 | 0.29 / 0.36 |
| Pooled | 69 | 471 | 420 | 40 | 65 | 0 | 9.72 / 12.67 |
| Hidden | 82 | 482 | 382 | 54 | 80 | 0 | 9.69 / 12.55 |
| Mentions | 79 | 496 | 381 | 44 | 77 | 1 | 9.66 / 12.63 |

The extra state raised exact programs from 65 to 77, less than
words alone. Hiding the question increased the public score by
three. The prior learned readers got 191–192 correct, the
[fixed GPU reference](../../experiments/results/role_reference.json)
285 and the [earlier numeric prompt](0091-requested-program.md)
505. None of the vector variants warrants a full chat trial.

## Independent writer after the freeze

Forty [new stories](../../experiments/vector_role_blind.json)
ask two separate questions with identical facts. Another reviewer
[assigned answers](../../experiments/vector_role_keys.json).
There are 16 signed reversals, eight operand changes, eight
operation changes and eight unknown controls. Story 27 changes
both operands and operation. Each branch has eight negative
answers. The post-fit one-third overlap screen found zero matches
using masked prompts and estimated prefixes for each of the three
training mixtures. It cannot exclude related examples in the
external model's original training.

Right includes correct MISSING decisions. Wrong numbers on unknown
questions are a subset of all wrong numbers. A pair needs both
answers. The reference saw the same text and signed-integer
instructions. It used a GPU, took 4.68 seconds to load and had no
retry. All timings exclude model setup and the first request.

| Reader | Right /80 | Wrong numbers | MISSING issued | Unscored | Pairs /40 | Reversals /16 | False numbers /8 | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Words | 14 | 36 | 26 | 5 | 2 | 1 | 7 | 0.28 |
| Pooled | 16 | 42 | 21 | 1 | 0 | 0 | 8 | 9.52 |
| Hidden | 12 | 40 | 26 | 2 | 0 | 0 | 7 | 9.92 |
| Mentions | 19 | 38 | 20 | 4 | 1 | 1 | 7 | 9.94 |
| Qwen2.5-1.5B | 33 | 45 | 3 | 2 | 8 | 2 | 5 | 74.51 |

The previous strict linked seeds got 16, 10 and 18 answers with
one, zero and one complete pair. The first synthetic-heavy linked
fits got 15, 11 and 19 with zero, one and two pairs. On the first
two writers, now open diagnostics, the mention model solved
two and zero pairs. The pooled model solved one on each.

## Is the rejection decision the problem?

After opening the results we [disabled only the final MISSING
option](../../experiments/vector_ablation.py). This retains the
ranking and execution checks. We predicted at least 50 additional
correct answers each from words and mentions. Words gained 27
correct answers and 268 wrong numbers. Mentions gained 31 correct
and 317 wrong. The other 33 rejections became unusable results.
Both models now gave wrong numbers on all eight new unknowns.
All four models failed to gain a single complete pair on this
writer. Changing the threshold alone cannot repair those rankings.
Keep explicit unknown supervision separate from learning which
pair to use in an answerable request.

## Repeat

Use the [screened training environment](0107-english-sources.md#repeat)
as `$py` and system Python 3.14.3 with Torch 2.10.0+cu130,
Transformers 5.13.1, the cached MiniLM revision and the same Qwen
snapshot as before. Keep timing logs separate from the frozen
ledgers. Both evaluation paths reject network calls. Reproduce
28 files into a new directory outside the checkout or verify an
existing installation. Add `--install` only for missing files.
Installation verifies every candidate before creating any file.
After interruption, inspect any partial write before retrying.

The first Windows rebuild trained 24 fits, then failed importing
the socket module. The Python 3.13 environment had exported its
own library location to Python 3.14. The driver now clears
`PYTHONHOME` only in the child environment. A new run took about
480 seconds from launch to final log write. It reproduced all
28 distinct checkpoints byte for byte, 3,673,812 bytes in total.
The sorted path and digest list has SHA-256
`b6c4af0eca7cfad3fe3d93f8df25d4e7834c9ce2b4d9d1f13275b9c24e97b372`.

```powershell
& $py -B -m experiments.reproduce_roles ../roles-rebuild --encoder-python (Get-Command python.exe).Source
& $py -B -m experiments.reproduce_roles --verify
python -B -m experiments.vector_role_trial --verify
python -B -m experiments.vector_role_trial
python -B -m experiments.vector_ablation
& $py -B experiments/role_sources_trial.py vector
python -B experiments/role_score.py vector
```
