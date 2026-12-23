# A legal calculation can still answer the wrong question

[Decision and predictions](../docs/adr/0145-legal-roles.md) ·
[Scores](results/legal_score.json) · [Public replay](results/legal_retention.json) ·
[Second pass](results/preserve_retention.json) · [Rust](results/legal_timing.json)

The [screen](legal_capture.py) used one calculation with
ten different subjects. All ten contained 72, 4 and 12.
Sometimes the same quantity was selected as a factor and the
divisor. This prevents the three readers agreeing on a new
word problem. The baseline opened four correctly. A repair
opened nine. Always saying 24 gets ten. These are diagnostics.

## Independent questions

A new writer supplied [48 questions](legal_blind.json) without
seeing the models. A separate grader wrote [keys](legal_keys.json).
Twenty-four require a ratio, eight a product, eight a sum or
difference and eight lack evidence. The ratio denominator is
first, second and last equally often. No opening was filtered.
The [original repair](legal_reader.py) intervenes only when
an opening model chose a new problem and reused a positive
factor as divisor. It scores legal alternatives from the same
frozen logits. Retain the action and unit heads and require
three identical complete decisions. Use the existing external
exact arithmetic. No training or new text rules.

One reviewer saw [129 unique replies](legal_review.json)
anonymously, sorted by reply digest. The [scorer](legal_score.py)
retains strict extraction and visible commitments separately.
Numbers on missing information count as extras. Each system
got the same turns, including the unsolvable ones. The
last row was devised **after** looking at mistakes. Its
replies already had anonymous reviews. It needs a new writer.

| System | Right /40 | Wrong | No number | Coverage | Extra /8 | Rate right /24 | Median ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Ordinary Chat | 10 | 1 | 29 | 28% | 1 | 4 | 0.62 |
| Underlying offline trial | 12 | 14 | 14 | 65% | 4 | 4 | 1.14 |
| Rank legal alternatives | 13 | 13 | 14 | 65% | 4 | 6 | 1.19 |
| Qwen shared, reviewed | 27 | 13 | 0 | 100% | 4 | 17 | 1097 |
| Qwen numeric, reviewed | 29 | 10 | 1 | 98% | 6 | 16 | 182 |
| Preserve division, opened | 14 | 12 | 14 | 65% | 4 | 6 | 1.19 |

Strict Corollary and reviewed scores agree. Strict Qwen
shared was 11/4/25 plus one extra. Numeric was 25/10/5
plus six extras with two cutoffs. Checking actual commitments
changes the conclusion one could draw from shared strict
extraction alone. Generation length matters. Numeric took
66.10 s total and shared 70.01 s. One reference load took
4.85 s and peaked at 3.11 GB GPU allocation. Both used the
same offline greedy Qwen2.5-1.5B-Instruct with 192 new tokens
maximum. The CPU readers used one Torch thread.

## Which choices failed?

At nine labels per two meters of tape, the repair correctly
computed 72 labels from 16 meters. It also recovered a fuel
question. But it changed a correct sum of 65 and 38 dollars
to a product of 2,470. The expected rate gain materialized.
The no-new-errors prediction failed.

The original repair changed 51 standalone results, far above
the expected five. All were SVAMP. One new hit, 16 lost hits
and 35 newly wrong answers took the overall score from
851/427/472 to 836/462/452 (right/wrong/unanswered) on
1,750 public items. Repairing a conflict must not silently
turn a division into a multiplication. Requiring the new
program to retain division and delegating short inputs restored
the sum and removed all 35 new errors. It also removed the
one public gain. One standalone reply still changed at equal
score. Both repairs kept the earlier answers on 1,312
conversation prefixes including 263/1,000 split SVAMP and
all 16 scripts. Those replay sets are separate. The split
result still trails the [441 numeric reference](PROGRAMS.md).
The share reader and corrected-request experiments stay
separate from these opening probes.

The [opened diagnosis](results/legal_diagnosis.json) found
that all 24 ratio questions passed the request gate. With the
divisor first, all eight failed to open and the voters
disagreed on all eight. Even a fixed divisor address gets
eight of 24 rates correct given the family. The best panel
got six, split 0/3/3 across the three positions. Supplying
the ratio family and **only** ranking the denominator made
the first position correct on 18 of 24 individual votes.
The prediction of at least twelve misses was false. Majority
ranked correctly on 7/8, 7/8 and 6/8 across positions.
These are conditional choices, never system answers. Test
operation and address selection jointly on novel syntax,
including unsupported requests, with no supplied family.

## Native cost and scope

[Repeated timing](legal_timing.py) holds the second-pass logic
fixed. The reference reruns all three Torch models when any
voter has a collision. [Rust](rust_executor/src/ratio.rs)
ranks legal plans using existing native scores and checks
the best two plans and the selected unit for close margins.
The [binding](legal_native.py) validates returned addresses.
A close call goes back to Torch. On a fresh run requalify the
trusted local build first. The upstream quantity path still
handles the original independent margins.

The audit checked individual decisions against Torch on
637 eligible openings in the replay and 40 in the combined
writer and screen. Another 354 short replay inputs delegated
unchanged. The 230 replay collisions required 274 native
rankings and zero retries. All votes matched. Four alternating
rounds checked standalone reply hashes, historical prefix
traces and replies, and scripts. The separate writer and
screen capture also checks state. Full replay medians were
6.95 s rescoring collisions in Torch and 5.16 s using Rust,
a 25.8% reduction. This cleared the 20% prediction. The
unchanged trial ran in 4.69 s in a separate single pass.
Extra ranking and setup still cost time. No default promotion
or new model asset.

## Reproduction

Use [the qualified build and frozen panels](PROGRAMS.md#reproduction).
Capture outside the repository. `$gpu` denotes the earlier GPU
reference interpreter. The two arms share one GPU load and
alternate order. Seals exclude clocks and GPU allocation.
Keep the literal answer key and review separate until capture
finishes. Changes to the sealed outputs require fresh review.

```powershell
$out = "../legal-captures"
New-Item -ItemType Directory $out
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:HF_HUB_OFFLINE = "1"
& $gpu -B -m experiments.legal_reference experiments > "$out/legal_reference.json"
python -B experiments/legal_capture.py > "$out/legal_dialog.json"
python -B experiments/legal_capture.py --preserve > "$out/preserve_dialog.json"
python -B experiments/legal_score.py $out
python -B experiments/legal_diagnosis.py $out
python -B experiments/legal_retention.py
python -B experiments/legal_retention.py --preserve
python -B experiments/legal_retention.py --audit
python -B experiments/legal_retention.py --audit --preserve
python -B experiments/legal_timing.py
python -B -m unittest discover -s tests -p "test_legal_roles.py"
```

The [replay](legal_retention.py) uses the existing generic
`ordered` column for the trial being compared. Add `--audit`
to repeat each eligible decision against the reference. The
same evidence digest must result. In the first run the two
unaudited processes took 16.49 and 15.42 seconds. The audited
replays took 24.47 and 20.70 seconds. The timing process took
64.44 seconds with one audit and eight measured replays.
