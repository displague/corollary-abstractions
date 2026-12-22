# 0095 — What the tiny reader gets from English

**Keep the Rust kernel available in research. Keep the reader out
of ordinary chat.** It recovered unfamiliar owners and objects in
some settings. All three words seeds beat the small local
instruction model in time, actions and complete pairs on fresh.
All three lost on pilot actions. No shape seed matched the
reference on actions in either set. No seed cleared the
shortcut bound or the refusal requirements.

[Question and cases](0094-when-to-ask.md) · [Controls and complete
records](../../experiments/results/owner_typed.json) ·
[Protocol](../../experiments/owner_choice/PROTOCOL.md) ·
[Full results](../../experiments/results/owner_study.json)

## A useful question needs two answers

Anita and Gordon each have bins. Both hold 11 bolts. Their limits
for rivets are 14 and 15. After an unrelated comment, a question
about bolts warrants 11. A question about rivets needs an owner.
Both “Anita” and “Gordon” have to lead to the correct number after
that question. Change either limit to a price or a delivery count
and the evidence has a different meaning.

Five scenes per population, two independent agent authors, two
independent reviews. The same text recurs with changed amounts,
item, evidence and order. There are 45 pairs of questions per
population. Each pair requires both orders and every continuation.
There are only five wording families per set. No human readability
or typical-user claim.

The [policy](../../experiments/owner_choice/policy.py) matched all
**1,860** complete records given the roles, including changed
histories and refusals. A second implementation of exact lookup
also got 180/180 initial turns in each set. All 17 corruptions in
each population failed at their registered stages. The first
report emitted extra pair totals on the changed prefixes. These
have different visible histories. We removed those totals and
verified every other field was identical.

* The rotation shortcut got all 60 decisions in one block and
  zero in either other block. Masking the item or its two lines
  allows at most 15 of 45 initial pairs over all blocks.
* A layout shortcut sees only numbers and the requested column.
  Treat every number as a capacity. It gets 120 initial actions
  and **20 pairs**. Raw word overlap gets 112 and 116 actions
  and 20 pairs in both. Supply the types of the attributes and
  word overlap gets 148 and 156 actions, 29 and 33 pairs.
  None of those scores tests either actual reply.
* The changed range leaks the target column on 180/180 questions.
  Keep the changes solely for sensitivity checks.

## From English alone

[Fitting](../../experiments/owner_choice/TRAINING.md) mixed earlier
question templates with new contrasts. Six independent CPU readers
have 9,545 parameters each. A bidirectional GRU votes on intent and
points at the owner, container, item and number. The words arm
retains common English and hides the training names and nouns.
Shape also drops alphabetic identity. On 1,713 of 3,600 training
pairs shape then requires two different labels for identical input.
The exact policy uses the copied values. No scene number, roster,
query type or answer choices enter a reader.

Each side had 420 original turns. The table gives correct / wrong /
abstained / blocked. Wrong includes explicit refusals on supported
cases. A blocked turn is a lost reply after a failed ask. Each
column sums to 420. The pair score excludes the 120 explicit owner
questions, which still count in the turn score. The reference used
the [full task instructions](../../experiments/owner_choice/reference.py)
on a local GPU with greedy, single-request generation. Only the
shared action counts in the comparison. A reference ASK gets no
credit for proving the two readings or generating natural wording.

| Reader | Pilot turns | Pairs /45 | Fresh turns | Pairs /45 | Fresh checked refusals /90 | Fresh median / p95 ms |
|---|---|---:|---|---:|---:|---:|
| Qwen2.5 1.5B | 173/214/3/30 | 2 | 171/229/0/20 | 1 | — | 60.823 / 89.652 |
| Nearest training example | 0/216/84/120 | 0 | 84/156/84/96 | 9 | 28 | 4.602 / 5.586 |
| Shape 11 | 96/228/0/96 | 4 | 84/240/0/96 | 9 | 14 | 0.749 / 0.895 |
| Shape 23 | 48/252/0/120 | 0 | 24/276/0/120 | 0 | 10 | 0.748 / 0.821 |
| Shape 47 | 48/252/0/120 | 0 | 0/300/0/120 | 0 | 12 | 0.750 / 1.014 |
| Words 11 | 96/192/36/96 | 4 | 228/144/0/48 | 17 | 34 | 0.768 / 0.921 |
| Words 23 | 144/144/60/72 | 8 | 228/144/0/48 | 17 | 38 | 0.786 / 1.021 |
| Words 47 | 72/156/96/96 | 1 | 192/156/0/72 | 18 | 24 | 0.771 / 1.188 |

Qwen asked unnecessarily on 182 fresh turns and gave 36 wrong
numbers. Words 11 made no numerical errors on supported turns
but refused 132. Of the 420 fresh turns, that reader alone got
118, Qwen alone 61, both 110 and neither 131. On pilot the two
unique counts were 51 and 128. The fresh refused action counts
on 90 separate probes were 42, 42 and 30 for words and 20 for
Qwen. Requiring the precise reason and intact state lowers the
words counts as shown. Replacing unrelated quantities preserved
correct actions on 228, 228 and 192 original turns versus 120
for Qwen. No benefit on one group erases an earlier loss.

**Actual chat.** Through the same `Chat()` constructor as
`python chat.py`, 600 fresh sessions produced a single distinct
first-question reply per set. No question reply contained a
digit. That means zero hits even with a permissive integer check
across 360 answerable questions. This diagnostic used separate
turns and did not impose the action format. No experimental
reader has been inserted into the default path.

## Where to work next

After opening the results, replace one group of readings with
the supplied labels, holding everything else fixed. Each cell
is complete proof pairs out of 45 for the three words seeds.

| Substitution | Pilot | Fresh |
|---|---|---|
| None | 4, 8, 1 | 17, 17, 18 |
| Only the attribute on recognized statements | 8, 12, 9 | 22, 26, 22 |
| Only the addresses on recognized statements | 5, 10, 2 | 18, 18, 19 |
| All statements and detour | 27, 36, 22 | 36, 36, 27 |
| Only the questions | 8, 12, 5 | 21, 26, 19 |
| Only the replies | 4, 8, 4 | 17, 17, 18 |
| All of these | 45, 45, 45 | 45, 45, 45 |

A missed statement cannot be fixed just by moving its pointers.
Test recurring entities across the whole prefix and alternative
ways to recognize a capacity. Compare a symbolic control,
training contrasts and an external vocabulary. Require new
writers before claiming generalization. Keep corrections and
receipts separate.

## What Rust changed

The [forward pass](../../experiments/rust_executor/src/choice.rs)
shares the quantity reader's 24-unit GRU. Retain the full padded
sequence in the reverse direction. The original Python code
handles tokenization, copying and refusals. A failed recheck
removes the old approval. Close scores retry the original model.

[Training and invented controls](../../experiments/results/choice_native_cost.json)
matched all 960 proposals including 24 declines before inference.
Paired warm medians over 2,880 training calls per backend were
0.8061 and 0.1366 ms including conversions. On the two English
sets **55,224 native sentence calls, zero retries** preserved
all returned roles, action streams, errors, proofs and counts.
Python words medians for full fresh requests were 4.96–5.41 ms.
The corresponding Rust times above include rebuilding the context
and selecting the action. They exclude proof rendering, fixtures
and blocked requests. Divide total original request time, including
explicit questions, by completed pairs. The fresh result was
about 16–18 ms for native words versus 26.91 seconds for Qwen.
This ratio is sensitive to a single Qwen success.

One-thread CPU, local GPU for Qwen, other verification running.
The six native replays overlapped Qwen. Python replays followed it.
The paired training comparison alternates which backend runs first.
Model load took 6.1–12.4 ms for native, including local approval
checks, and 5.22 seconds for Qwen excluding snapshot checks. The
first pilot GPU call took 2.18 seconds. Approximate process-family
working sets sampled every 100 ms peaked near 511 MiB for native
and 6,164 MiB for Qwen. The latter also allocated up to 3.13 GB of
GPU tensors. The tiny network still runs in a Python process
with Torch. These observations do not predict standalone memory.
The raw runs include startup, component times, paired results,
every block and seed, output digests, failure categories and
accuracy after intervention.

## Reproduce

The original runs used `3d44557` for Python and `a30b5e0` for native. The nearest
control failed before inference from unpacking the training return
value. Commit `61a0f53` fixed only this control, its test and the
corresponding file pin. Its separate replay used those new pins.
[Source and weight checks](../../experiments/owner_choice/pins.json)
protect the main study. Plain chat also requires the v0.28 data
dependencies. The six later networks are outside that release.
Use this merged checkout for the commands below. The
[reproduction tool](../../experiments/owner_choice/reproduce.py)
rebuilds the six models in a new directory. It checks all hashes
and installs only absent checkpoints. The CPU
fits used Python 3.13 and Torch 2.13. The offline reference used
Python 3.14, Torch 2.10 and Transformers 5.13.1 with its local
snapshot. Use a checkout you trust for compilation and approval.

```powershell
$out = Join-Path $env:TEMP ("corollary-" + [guid]::NewGuid())
$cpu = (Resolve-Path .venv/Scripts/python.exe).Path
New-Item -ItemType Directory "$out/retry" | Out-Null
& $cpu -m experiments.owner_choice.reproduce "$out/refit" --install
& $cpu -m experiments.owner_choice.audit > "$out/typed.json"
& $cpu -m experiments.owner_choice.plain > "$out/plain.json"
python -m experiments.owner_choice.trial reference > "$out/reference.json"
& $cpu -m experiments.owner_choice.trial nearest > "$out/retry/nearest.json"
cargo build --manifest-path experiments/rust_executor/Cargo.toml --offline --locked --release --lib
& $cpu -m experiments.owner_choice.native --qualify
foreach ($arm in 'words','shape') {
  foreach ($seed in 11,23,47) {
    & $cpu -m experiments.owner_choice.trial "$arm-$seed" > "$out/$arm-$seed.json"
    & $cpu -m experiments.owner_choice.trial "$arm-$seed" --native > "$out/native-$arm-$seed.json"
  }
}
& $cpu -m experiments.owner_choice.native --disable
& $cpu -m experiments.owner_choice.diagnose > "$out/diagnostics.json"
& $cpu -m experiments.owner_choice.collect $out > "$out/comparison.json"
```

The [collector](../../experiments/owner_choice/collect.py) consumes
the JSON outputs as `reference.json`, `plain.json`, `retry/nearest.json`,
`diagnostics.json`, `words-11.json`, `native-words-11.json` and
analogous names. The published aggregate adds process observations
under `runs`. Use the original freezes to compare their exact pins.
