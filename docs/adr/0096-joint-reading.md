# 0096 — Reading the same owner across several statements

**Keep the joint decoder as a research comparison.** Each frozen
reader got 408 of 420 actions and 40 of 45 complete pairs on both
new sets, with no wrong numbers. The decoder assumes the user wants
a maximum and that the statements form a small grid of people and
items. These assumptions would be unsafe in open chat. Only one
of the three seeds passed the evidence requirements on both sets.

[Predictions and freeze](../../experiments/owner_replay/README.md) ·
[Protocol](../../experiments/owner_choice/PROTOCOL.md) ·
[Controls](../../experiments/results/replay_typed.json) ·
[All results](../../experiments/results/replay_study.json) ·
[Previous results](0095-reading-the-owner.md)

## What changed

Consider two bins, two owners, and capacities for two items in
each bin. The same owner's name can appear in a different sentence
position each time. The [joint decoder](../../experiments/owner_replay/joint.py)
tries consistent assignments of repeated words to the people,
container and items, then uses the sentence reader's pointer scores
to rank them. It copies the numbers and applies the same exact
decision policy. If both owners give the same limit, it can answer
without choosing a person. If they differ, it must ask and handle
either reply. A count of what's in the bin today need not tell us
how much it holds.

Two independent agent authors supplied five scenes each, checked by
two other reviewers. The test repeats those ten wording families in
different orders, with different numbers and requests. Each population
has 180 initial questions, 120 explicit owner questions and 120
dependent replies. A parent that fails to ask loses both children.
A complete pair requires both questions in both orders and every
dependent reply. An additional evidence score checks the readings,
partition, history and actual parent. We call this a proof in the
tables. It certifies agreement with the independent record on this
fixture. It gives no guarantee for a new sentence.

With roles supplied the policy matched 930/930 records per set,
including 420 changed histories and 90 refusal probes. Each set
detected all 17 corruptions. The strongest registered blind ceiling
was 20/45 initial pairs. Literal matching with true attribute labels
got 25/45, exact lookup with supplied roles 45/45.

## Results

`reference` is local Qwen2.5-1.5B-Instruct, greedy on GPU with the
frozen task instruction and a single strict action. Both systems
receive the visible text and must use their own ASK for continuations.
Only actions are comparable to Qwen. `words` scores each sentence
separately. `joint` reuses the same 9,545 parameters with the shared
assignment above. `ridge` and `dense` replace its capacity classifier
with [paired unigram regression or nearest MiniLM training examples](../../experiments/owner_replay/attribute.py).
`rare` uses token rarity from training in place of neural pointers.

Actions and proof turns are out of 420, pairs out of 45 and refusals
out of 90. Wrong numbers are a subset of errors. Abstentions and
blocked children count as misses. Pass requires all cell thresholds,
proof pairs above 20, 90 checked refusals, 420 unchanged nonempty
actions on irrelevant revisions and no permutation changes. Times
are medians in milliseconds after the first executed original
request, including tokenization and choosing an action. Blocked
children consume no inference time.

### Household

| Reader | Actions | Wrong numbers | Abstain / blocked | Pairs | Proof turns / pairs | Refusal action / proof | Pass | ms | Rust ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| reference | 133 | 33 | 2 / 24 | 0 | – | 4 / – | – | 61.853 | – |
| rare-sparse | 384 | 0 | 0 / 0 | 40 | 212 / 28 | 90 / 90 | no | 0.090 | – |
| rare-minilm | 382 | 0 | 0 / 0 | 40 | 212 / 28 | 90 / 90 | no | 16.474 | – |
| words-11 | 192 | 0 | 60 / 72 | 14 | 192 / 14 | 24 / 20 | no | 5.006 | 0.782 |
| words-23 | 288 | 0 | 36 / 48 | 28 | 288 / 28 | 36 / 32 | no | 4.987 | 0.787 |
| words-47 | 192 | 0 | 60 / 72 | 14 | 192 / 14 | 24 / 18 | no | 4.951 | 0.785 |
| joint-11 | 408 | 0 | 0 / 0 | 40 | 384 / 36 | 90 / 90 | no | 4.200 | 0.611 |
| joint-23 | 408 | 0 | 0 / 0 | 40 | 408 / 40 | 90 / 90 | yes | 4.127 | 0.620 |
| joint-47 | 408 | 0 | 0 / 0 | 40 | 392 / 40 | 90 / 90 | no | 4.114 | 0.634 |
| ridge-11 | 408 | 0 | 0 / 0 | 40 | 384 / 36 | 90 / 90 | no | 4.186 | 0.651 |
| ridge-23 | 408 | 0 | 0 / 0 | 40 | 408 / 40 | 90 / 90 | yes | 4.137 | 0.640 |
| ridge-47 | 408 | 0 | 0 / 0 | 40 | 392 / 40 | 90 / 90 | no | 4.133 | 0.722 |
| dense-11 | 408 | 0 | 0 / 0 | 40 | 384 / 36 | 90 / 90 | no | 20.829 | – |
| dense-23 | 408 | 0 | 0 / 0 | 40 | 408 / 40 | 90 / 90 | yes | 21.376 | – |
| dense-47 | 408 | 0 | 0 / 0 | 40 | 392 / 40 | 90 / 90 | no | 21.085 | – |

### Technical

| Reader | Actions | Wrong numbers | Abstain / blocked | Pairs | Proof turns / pairs | Refusal action / proof | Pass | ms | Rust ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| reference | 182 | 49 | 0 / 66 | 1 | – | 0 / – | – | 74.747 | – |
| rare-sparse | 376 | 4 | 0 / 0 | 36 | 256 / 32 | 90 / 90 | no | 0.092 | – |
| rare-minilm | 372 | 4 | 0 / 0 | 35 | 256 / 31 | 90 / 90 | no | 17.311 | – |
| words-11 | 408 | 0 | 0 / 0 | 40 | 408 / 40 | 78 / 78 | no | 5.006 | 0.772 |
| words-23 | 408 | 0 | 0 / 0 | 40 | 408 / 40 | 78 / 78 | no | 4.946 | 0.790 |
| words-47 | 372 | 0 | 24 / 0 | 32 | 372 / 32 | 90 / 90 | no | 5.013 | 0.778 |
| joint-11 | 408 | 0 | 0 / 0 | 40 | 408 / 40 | 90 / 90 | yes | 4.256 | 0.610 |
| joint-23 | 408 | 0 | 0 / 0 | 40 | 408 / 40 | 90 / 90 | yes | 4.186 | 0.607 |
| joint-47 | 408 | 0 | 0 / 0 | 40 | 408 / 40 | 90 / 90 | yes | 4.137 | 0.656 |
| ridge-11 | 408 | 0 | 0 / 0 | 40 | 408 / 40 | 90 / 90 | yes | 4.154 | 0.667 |
| ridge-23 | 408 | 0 | 0 / 0 | 40 | 408 / 40 | 90 / 90 | yes | 4.201 | 0.625 |
| ridge-47 | 408 | 0 | 0 / 0 | 40 | 408 / 40 | 90 / 90 | yes | 4.206 | 0.642 |
| dense-11 | 408 | 0 | 0 / 0 | 39 | 408 / 39 | 90 / 90 | no | 21.966 | – |
| dense-23 | 408 | 0 | 0 / 0 | 39 | 408 / 39 | 90 / 90 | no | 21.908 | – |
| dense-47 | 408 | 0 | 0 / 0 | 39 | 408 / 39 | 90 / 90 | no | 21.738 | – |

## Which predictions survived?

- **Pooling helped unevenly.** Compared with the same `words` seed
  in order 11, 23, 47, `joint` gained 26, 12, 26 household action pairs
  and 0, 0, 8 technical pairs, losing none. Two technical ties falsify
  a strict gain in every comparison. Each seed got 168/180 initial
  questions and all 240 explicit and follow-up actions on each set.
  All 12 errors were unnecessary questions. Household seeds 11 and 47
  fell below 9/10 explicit owner proofs in some cells despite getting
  all explicit actions right. Eight dependent proofs also failed for
  seed 11 because their parent failed.
- **The sparse contrast did not improve count recognition.** On 50
  distinct statements per set each `joint` and `ridge` fit recognized
  30/30 capacities and 16/20 other counts. Equal totals hid movement.
  For each technical seed `ridge` gained 12 actions and five pairs
  over `joint` and lost exactly as many. With rarity alone plus the
  sparse classifier, the fastest method tied the household action pair
  score. Its proof pair score fell to 28. It returned four wrong
  technical numbers. The evidence for neural pointers is stronger
  for faithful readings than for completing household action pairs.
- **The external index cost more without a clear gain.** Both methods
  used 3,600 training pairs. MiniLM indexed the 3,820 distinct
  sentences left after normalization. Its 384-dimensional
  index occupied 5,867,520 bytes alongside 90,852,864 parameter bytes.
  Loading and building took 17.25–17.99 seconds. Each `dense` seed lost
  one net technical pair relative to `joint`. Each solved only 3/5
  missing-limit scenes for one item in each block. A larger index or
  encoder remains an open question.
- **A narrow advantage over the local instruction model.** On
  household each `joint` seed gained 275 actions over Qwen with zero
  losses. On technical the gains were 228, 226, 228, the losses
  2, 0, 2. All `joint` actions stayed identical under irrelevant
  revisions. Qwen got 120 and 172 revised actions right and 106 and
  120 right on both versions. Reversing the evidence order changed
  28/180 and 60/180 Qwen initial actions and none for the other arms.
  The restricted grid, assumed intent, small number of wording
  families and a single instruction model limit these conclusions.
  No public score, general chat behavior or default routing changes.

## What the Rust comparison measures

The Rust forward pass reproduced every recorded non-timing field in
18 matched population comparisons, including raw prediction digests,
action and proof errors, probes and line permutations. The nine
benchmarks recorded **105,852** calls with zero fallbacks on the
main readers. The separate untimed attribute checks load their own
model. Those calls are outside this counter. The comparison checks
decoded readings and decisions. Logits can differ within those results.

Across six `joint` comparisons Rust medians ranged from 0.607 to
0.656 ms against Python's 4.114–4.256 ms. Rust p95 ranged from 1.662
to 3.784 ms. Each set of original requests took 0.38–0.47 seconds
with Rust, 1.85–1.98 seconds with Python and 28.96 or 24.58 seconds
with Qwen, including first calls. Qwen executed only 396 and 354
requests. Loading took about 13–14 ms for Rust `joint` and 7.82 s for
Qwen. Setup including imports took 1.34–1.62 s and 12.86 s respectively.

The nine matched processes took a summed 116.66 s for Python and
45.35 s for Rust, including checks, imports, interventions, refusals
and permutations. The full 15 standard runs summed to 544.50 s.
The native sequence overlapped the Qwen run and other machine
activity. These are single runs and summed process durations.
Process trees sampled every 100 ms peaked near 513 MiB for Rust
`joint`, 514 MiB for Python `joint` and 5,588 MiB for Qwen, with
another 3.13 GB of peak Qwen GPU tensor allocation. Rust still runs
inside Python with Torch. The retained report includes per-run CPU
samples, first requests, p95, errors, successes by block, paired
gains and losses, timings for secondary probes and original time
per successful pair where defined.

## Reproduce

The trials ran at `e16b41a`. Use the [frozen inputs](../../experiments/owner_replay/pins.json),
the [six original checkpoints](0095-reading-the-owner.md#reproduce)
and the cached [Qwen](../../experiments/owner_choice/pins.json) and
[MiniLM](../../experiments/dictionary_search.py) snapshots. The
[collector](../../experiments/owner_replay/collect.py) now includes
the same process sampling procedure. Run in a trusted checkout
with Python 3.14.3, Torch 2.10.0+cu130, Transformers 5.13.1,
psutil and a CUDA GPU. These commands run the panels sequentially.
Timing and local build hashes may vary.

```powershell
$out = Join-Path $env:TEMP ("corollary-" + [guid]::NewGuid())
$env:HF_HUB_OFFLINE = '1'
$env:TOKENIZERS_PARALLELISM = 'false'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
cargo build --manifest-path experiments/rust_executor/Cargo.toml --offline --locked --release --lib
python -m experiments.owner_choice.native --qualify
python -m experiments.owner_replay.collect $out --measure base
python -m experiments.owner_replay.collect $out --measure native
python -m experiments.owner_replay.collect $out > "$out/comparison.json"
```

To remove the local approval, use
`python -m experiments.owner_choice.native --disable`.
Check the retained result without external snapshots or training
with `python -B -m unittest discover -s tests -p test_owner_replay_collect.py`.

## Revisiting the two earlier sets

After opening the results we repeated the three native joint fits
on the original pilot and fresh sets. This is a diagnostic. Both
sets had already informed the design. Run
`python -B -m experiments.owner_replay.retention` in the qualified
environment for the [same measurements](../../experiments/results/owner_retention.json).

| Earlier set | Seed | Actions /420 | Action and proof pairs /45 | Refusal actions /90 |
|---|---:|---:|---:|---:|
| Pilot | 11 | 252 | 23 | 66 |
| Pilot | 23 | 324 | 27 | 78 |
| Pilot | 47 | 252 | 23 | 66 |
| Fresh | 11 | 324 | 27 | 78 |
| Fresh | 23 | 324 | 27 | 78 |
| Fresh | 47 | 348 | 37 | 78 |

No wrong numbers on original turns and no native retries. All six
comparisons missed refusal probes. The 40-pair result is sensitive
to which five scenes the author wrote. Keep the harder populations.
