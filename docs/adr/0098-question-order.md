# 0098. Can the reader use an anonymous link to the question?

## Before fitting

[The public contrast audit](0097-question-families.md) found a hard
information loss. Simply giving each new token an address can repair
that loss in principle. Here we test whether the training signal is
enough to learn which mentions to select and in what order.

Freeze nine fits of [the expanded reader](../../experiments/train_addresses.py)
at seeds 11, 23, 47, using exactly the training sequence, dropout,
optimization and vocabulary of the previous word arm. Two channels
add 320 zero-initialized coefficients. The zero control leaves both
channels empty. The statement control orders shared token types by
the first and last times they occur in the statement. The query arm
uses their order in the question. Both broadcast these two ranks
back to every occurrence in the statement. No values, closed list
of names, verb rules or public supervision enter the model.

Predict that query order distinguishes all 35 previously lost
direction pairs at the actual tensor boundary. Expect more fully
correct raw direction pairs than either control in at least two of
three matched seeds. Expect no consistent improvement in total
SVAMP accuracy. Report every seed, all 1,000 answers, 755 uniquely
bound programs, 117 complete groups, and the count-constrained
diagnostic separately. These public questions are open development
data.

## Fixed-magnitude challenge

An independent agent wrote [24 signed contrasts](../../experiments/direction_pairs.json)
and another derived all 24 keys blind from the projected questions.
The normalized LF SHA-256 is
`739e58680b6417287725ba0befe6c2e3f0d4fdfe8a943b4ed43b51c5dd048732`.
The model developer has not read the texts. The first 12 stories
have two operands and the rest include a distractor. The two
questions swap names only. A current-account convention in pair 17
is potentially perspective-dependent. Keep every story. Both signs
appear equally often in first questions. No fixed choice can solve
both. No source text or example is used for fitting or selection.

Score both signed integers per story as the primary fresh measure.
Also score exact operand choices, unanswered questions, wrong
numbers and latency including tokenization and execution. Run
the nine original fits and all new fits. No count constraint on
signed problems. Compare one prompt to the pinned local greedy
Qwen2.5-1.5B-Instruct with these instructions.

> Solve the user's word problem. Return only the signed integer answer in digits, using a minus sign for negative values. Return MISSING if the answer cannot be determined.

Use a complete signed integer only. Keep cuts, refusals and other
format failures in the denominator. Time single requests after
loading on the available CPU (tiny) and GPU (reference). Expect
the query fits to solve at least one fresh pair each but trail the
reference, given the original nonnegative training answers. This
single-operation challenge cannot establish broad performance.
Keep all models offline and the original chat unchanged.

## Decision after scoring

**Keep the reader experimental.** Query order recovered 33 of 35
public reversals at the input boundary. It solved just 2, 3 and 4
of all 63 reversal pairs with raw programs. The three fits completed
0, 1 and 3 of the 24 new signed pairs. Qwen completed 3. The smaller
model returned much faster, but no seed surpassed the reference on
either pairs or individual answers.

[All outcomes, decision hashes and timings](../../experiments/results/question_order.json)
· [Scorer](../../experiments/question_order.py)
· [Training manifest](../../experiments/results/address_programs.json)

### Fresh signed questions

Each row covers the same 48 requests, one at a time. A pair requires
two correct signed answers under the name swap. The last 12 pairs
add a distractor quantity. The tiny readers' number scores matched
their exact ordered program scores on both individual questions
and pairs. The reference supplied numbers only. Unanswered includes
invalid execution, such as division with a remainder. Qwen returned
48 complete integers with no truncations.

The first nine rows reuse the original readers. Words sees the
whole request. Context hides the question words and shape hides
all words. The next nine use the matched training conditions above.
The reference is local Qwen2.5-1.5B-Instruct.

| Fit | Right | Wrong | Unanswered | Pairs /24 | Two quantities /12 | Distractor /12 | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| words-11 | 1 | 3 | 44 | 0 | 0 | 0 | 0.464 | 0.541 |
| words-23 | 5 | 13 | 30 | 0 | 0 | 0 | 0.475 | 0.523 |
| words-47 | 2 | 18 | 28 | 0 | 0 | 0 | 0.473 | 0.541 |
| context-11 | 0 | 6 | 42 | 0 | 0 | 0 | 0.445 | 0.535 |
| context-23 | 0 | 4 | 44 | 0 | 0 | 0 | 0.459 | 0.544 |
| context-47 | 4 | 8 | 36 | 0 | 0 | 0 | 0.446 | 0.473 |
| shape-11 | 14 | 32 | 2 | 0 | 0 | 0 | 0.449 | 0.515 |
| shape-23 | 10 | 32 | 6 | 0 | 0 | 0 | 0.476 | 0.569 |
| shape-47 | 14 | 24 | 10 | 0 | 0 | 0 | 0.462 | 0.546 |
| zero-11 | 1 | 3 | 44 | 0 | 0 | 0 | 0.500 | 0.609 |
| zero-23 | 5 | 13 | 30 | 0 | 0 | 0 | 0.486 | 0.502 |
| zero-47 | 2 | 18 | 28 | 0 | 0 | 0 | 0.483 | 0.520 |
| statement-11 | 0 | 4 | 44 | 0 | 0 | 0 | 0.552 | 0.735 |
| statement-23 | 3 | 33 | 12 | 0 | 0 | 0 | 0.502 | 0.683 |
| statement-47 | 2 | 36 | 10 | 0 | 0 | 0 | 0.490 | 0.508 |
| query-11 | 0 | 8 | 40 | 0 | 0 | 0 | 0.494 | 0.530 |
| query-23 | 7 | 35 | 6 | 1 | 0 | 1 | 0.487 | 0.514 |
| query-47 | 14 | 29 | 5 | 3 | 1 | 2 | 0.496 | 0.575 |
| reference | 17 | 31 | 0 | 3 | 2 | 1 | 94.582 | 109.494 |

**Both predictions for the signed pairs failed.** Seed 11 missed
all 24 pairs. Seed 47 tied the reference while answering three fewer
individual questions correctly. It solved pairs 9, 17 and 24,
including the predeclared perspective issue in pair 17. Qwen solved
1, 11 and 16. These sets are disjoint. Seed 23 solved pair 24.
All other fits completed zero pairs. The [retained checks](../../tests/test_question_order.py)
also compute three simple controls. Subtracting the first two numbers
in either fixed order or taking their absolute difference gets
16 individual answers and zero pairs each. Every tiny fit trailed
that individual score. A gain on a few reversals is too small to
recommend a replacement.

Times include input processing and answering after loading. The
median and p95 exclude the first request. One CPU thread with
Torch 2.13.0 ran the tiny fits. The local Qwen reference ran greedy
float16 generation with Torch 2.10.0 on an RTX 5080 Laptop GPU.
Across all 48 requests including the first, each query fit took
24–26 ms in total, versus 5.60 s for the reference, of which
1.47 s was its first request. These are reader timings on a narrow
task. They leave out ordinary chat and model startup.

### Open public diagnostic

The first three columns after the fit cover all 1,000 SVAMP answers.
The rest measure exact programs. Bound and matched count individual
rows. Groups require every program right and direction requires both
programs right in a reversal pair. Pairs can overlap. Raw selects the
highest score. Count takes the first valid nonnegative integer result
in descending score order, using the values. No such constraint was
applied to the signed questions.

| Decode and fit | Right | Wrong | Unscored | Bound /755 | Matched /250 | Groups /117 | Direction /63 |
|---|---:|---:|---:|---:|---:|---:|---:|
| raw zero-11 | 134 | 432 | 434 | 129 | 30 | 0 | 0 |
| raw zero-23 | 116 | 654 | 230 | 114 | 34 | 0 | 0 |
| raw zero-47 | 147 | 642 | 211 | 139 | 44 | 1 | 1 |
| raw statement-11 | 132 | 472 | 396 | 128 | 34 | 0 | 0 |
| raw statement-23 | 117 | 778 | 105 | 115 | 35 | 0 | 0 |
| raw statement-47 | 145 | 785 | 70 | 138 | 44 | 4 | 3 |
| raw query-11 | 129 | 473 | 398 | 126 | 35 | 3 | 2 |
| raw query-23 | 132 | 781 | 87 | 130 | 41 | 3 | 3 |
| raw query-47 | 156 | 773 | 71 | 148 | 45 | 4 | 4 |
| count zero-11 | 276 | 724 | 0 | 268 | 64 | 15 | 15 |
| count zero-23 | 253 | 747 | 0 | 246 | 75 | 22 | 23 |
| count zero-47 | 243 | 757 | 0 | 232 | 82 | 25 | 24 |
| count statement-11 | 264 | 736 | 0 | 258 | 73 | 21 | 20 |
| count statement-23 | 219 | 781 | 0 | 213 | 75 | 25 | 24 |
| count statement-47 | 192 | 808 | 0 | 185 | 74 | 24 | 23 |
| count query-11 | 242 | 758 | 0 | 235 | 61 | 11 | 10 |
| count query-23 | 193 | 807 | 0 | 190 | 64 | 13 | 13 |
| count query-47 | 230 | 770 | 0 | 220 | 81 | 16 | 16 |

The raw direction prediction held for **all three seeds**. Query beat
both matched controls at each seed. The prediction of no consistent
aggregate improvement also held. Against zero, query changed total
raw correct answers by −5, +16 and +9, with more wrong answers in
every case. Under the count constraint query lost 34, 60 and 13
correct answers and completed fewer reversal pairs at every seed.
[Absolute difference](0097-question-families.md) still completed
29 direction pairs. Correct answers sometimes hid a wrong program.
For example query-11 with raw decoding completed four groups by
number and three by program.

### What the ranks still lose

**We expected to separate all 35 and missed two.** In a follow-up
inspection, both remaining public reversals had a last-sentence
boundary **too early**. The reader treated only 21 of 37 and 8 of 23
story tokens as the statement. Both swapped words were out of
vocabulary and occurred for the first time beyond those cuts.
Neither could carry a rank back to the statement. A separate
operand-selection collision remained in every fit. Its two unknown
words occurred once each in their respective prompts, so even
word equality alone cannot distinguish them.

In the fresh challenge, zero and statement gave identical inputs on
21 of 24 pairs. Query reduced this to two, pairs 4 and 8. Here the
boundary was **too late**. In pair 8 the instruction to take one
person's mail count away from the other's falls before the final
sentence, “What is the result?” Both names disappeared from the
part treated as the question. [Whole-prompt first-occurrence addresses](../../experiments/question_families.py)
distinguish both fresh collisions and both public reversal collisions.
[The synthetic test](../../tests/test_question_order.py) reproduces
both boundary failures. Preserve anonymous identity across the whole
input in the next comparison. Then test whether a reader trained on
signed reversals actually uses that information.

### Matching and reproduction

The nine fits used 3,600 generated examples plus the same four
usable GSM8K training singles. Each fit had 18,684 parameters and
took 5.39–6.62 seconds to train and save, 51.644 seconds summed
over fits and 749,862 checkpoint bytes total. The training fingerprint
matches [the earlier fits](../../experiments/results/requested_programs.json).
The zero controls reproduced the original word readers' signed
choice hashes and both public decoders' full scores and decision
hashes. Reversing batch order changed zero of the 9,000 new raw
public decisions.

Use the archives and nine original checkpoints from
[ADR 0097](0097-question-families.md), the nine new files under
`experiments/results/address-programs`, and the pinned
[offline reference](../../experiments/long_reference.py) in its
GPU environment. The two runs refuse existing output paths. The
[combined report](../../experiments/results/question_order.json)
joins the original `tiny` and `reference` objects under their common
`source` hash. Reruns can change timings. The tests check the
saved outcomes and synthetic fixtures without opening the archives
or checkpoints.

```powershell
python -B experiments/question_order.py tiny order-tiny.json
python -B experiments/question_order.py reference order-reference.json
python -B -m unittest discover -s tests -p test_question_order.py
```

To refit separately, run
`python -B experiments/train_addresses.py --directory new-fits --report new-fits.json`
with the training archives. Compare checkpoint hashes and training
inputs against the committed manifest. Keep the original manifest
because it also records measured training times.

To inspect the remaining boundary failures without running inference,
run the following Python from the repository root with the public
archive and address checkpoints available. The three seeds share a
vocabulary, so one per arm suffices. The printed triples are the
reader's prefix length, story length and whether first-occurrence
addresses would distinguish the two inputs. The story length is
used only for inspection.

```python
import json
import sys
from itertools import combinations
from types import SimpleNamespace

sys.path.insert(0, "experiments")
import question_order as q

def inspect(model, rows, pairs):
    features = q.addresses.encode([row.sample for row in rows], model.vocab, model.arm)
    for i, j in pairs:
        if all(q.torch.equal(t[i], t[j]) for t in features):
            a, b = rows[i], rows[j]
            yield a.sample[1], len(a.body), q.families.anonymous(a) != q.families.anonymous(b)

models = q.addresses.load_all()
rows, counts = q.families.public_rows()
_, _, groups = q.families.public_audit(rows, counts)
pairs = [(i, j) for g in groups for i, j in combinations(g, 2)
         if q.families.change(rows[i].target, rows[j].target) == "direction"]
signed, _ = q.challenge()
stories = json.loads((q.HERE / "direction_pairs.json").read_bytes())
fresh = [SimpleNamespace(sample=q.addresses.prepare(s),
                         body=q.families.parse(stories[i//2]["facts"]).words)
         for i, s in enumerate(signed)]
for arm in q.addresses.ARMS:
    model = models[arm + "-11"]
    public = list(inspect(model, rows, pairs))
    fixed = list(inspect(model, fresh, zip(range(0, 48, 2), range(1, 48, 2))))
    print(arm, len(public), len(fixed))
    if arm == "query":
        print(public, fixed)
```
