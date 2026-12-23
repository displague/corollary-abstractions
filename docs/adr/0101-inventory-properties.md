# 0101. A limit and a present count can both be true

**Keep the readers experimental.** A case might fit eight reeds
but contain three. The old capacity reader could answer only one
of those questions. Giving the same tiny architecture distinct
labels for each property let it answer both questions in 9, 12
and 7 of 24 fresh histories. The earlier gated reader completed
zero. All three new word readers still gave wrong numbers.

The [registered test](../../experiments/owner_replay/SCOPE.md)
used separately authored training language, stories and keys.
The [retained results](../../experiments/results/inventory_properties.json)
include all methods, both prompts, ordered outcomes, time, input
and output digests, native comparisons and retention checks.
The [independent tests](../../tests/test_inventory_results.py)
recount pairs directly from those ordered outcomes.

## What changed

The [training set](../../experiments/owner_replay/scope_train.json)
has 40 constructions in each of five classes. Two classes state
a limit or a present count. Two request those properties. The
last covers other speech. The [six fits](../../experiments/owner_replay/scope_fit.py)
reused the 9,545-parameter sentence reader and its Rust interface.
They learned the class and positions of the person, place, item
and amount. Generated names and nouns change during training.
Digits share a single input ID. `words` uses a 154-token vocabulary.
`shape` hides alphabetic token identities while keeping order,
capitalization, the final-s indicator and punctuation.

The [offline candidate](../../experiments/owner_replay/inventory.py)
keeps up to seven recent readings, including empty slots for
unrecognized messages. It compares the person and item by exact
case-folded spelling, prefers the requested property, and copies
the literal. If it finds only the other property it can say that
the requested one is unknown. It declines duplicate matching
statements. It predicts a place but does not use it to distinguish
two locations. No solver gets the test identifier or the correct
property. There is no new chat switch or phrase list.

The [sparse control](../../experiments/owner_replay/scope_sparse.py)
fits two decisions using the same training constructions. It
distinguishes statements, questions and other speech, then shares
a property classifier across questions and statements. It selects
a supporting line using rare shared words. Two matching words can
be the item and place even when the person is wrong. The `hybrid`
keeps the corresponding word reader's role predictions and exact
lookup but replaces its class prediction with the sparse one.
`previous` is the three-reader panel with a sentence intent check
from the [earlier comparison](0099-session-questions.md).

## Fresh results

The [scorer](../../experiments/owner_replay/scope_eval.py) asks
about the limit and the current count independently after identical
user messages. A complete pair requires both successes. Answering
during setup fails the request. All 12 chat methods gave the generic
fallback on all 276 setup messages, including repeats. None
interrupted setup or returned unsupported digits on the final
question. Users still get no indication that the reader retained
an observation.

A **scoped** success requires the right property and the right
number or an explicit unknown for missing information. **Value**
ignores the property, including for explicit unknowns. This is the
common measure with local Qwen2.5-1.5B-Instruct, which outputs no
property label or source. Its wrong replies are scored on values.
A failed format counts as an abstention. All totals include the
full 48 requests or 24 pairs.

Wrong numbers and wrong properties can overlap. A wrong-property
number fails even if its value coincides. Source counts correct
scoped numbers with the exact supporting line in the proposal.
Every correct scoped number had this support. This checks the
stored evidence. Whether a user saw the explanation is separate.

| Method | Issued | Scoped right | Scoped pairs | Wrong | Abstain | Wrong numbers | Wrong property | Source | Value right | Value pairs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| default | 0 | 0 | 0 | 0 | 48 | 0 | 0 | 0 | 0 | 0 |
| previous | 19 | 11 | 0 | 8 | 29 | 6 | 8 | 7 | 11 | 0 |
| shape-11 | 26 | 14 | 3 | 12 | 22 | 8 | 7 | 7 | 14 | 3 |
| shape-23 | 25 | 14 | 4 | 11 | 23 | 5 | 9 | 10 | 17 | 4 |
| shape-47 | 29 | 11 | 3 | 18 | 19 | 10 | 14 | 6 | 14 | 4 |
| words-11 | 26 | 24 | 9 | 2 | 22 | 2 | 2 | 13 | 24 | 9 |
| words-23 | 35 | 29 | 12 | 6 | 13 | 3 | 2 | 17 | 30 | 12 |
| words-47 | 31 | 24 | 7 | 7 | 17 | 2 | 5 | 14 | 24 | 7 |
| sparse | 46 | 33 | 13 | 13 | 2 | 10 | 4 | 19 | 34 | 13 |
| hybrid-11 | 29 | 28 | 11 | 1 | 19 | 1 | 1 | 16 | 28 | 11 |
| hybrid-23 | 35 | 30 | 13 | 5 | 13 | 3 | 1 | 17 | 30 | 13 |
| hybrid-47 | 31 | 25 | 9 | 6 | 17 | 3 | 3 | 15 | 26 | 9 |
| reference | 48 | - | - | 34 | 0 | 34 | - | - | 14 | 3 |
| reasoned | 13 | - | - | 9 | 35 | 9 | - | - | 4 | 0 |

### Where the advantage comes from

Eight stories state only limits, eight only counts and eight both.
The first column below splits fresh value pairs by those three
groups. The mixed column counts individual value successes where
both properties were given. Unknown counts correct explicit
unknowns. The opened columns revisit the earlier 12 histories
and use scoped success. The last column compares each candidate
with the default on 16 separate scripts.

| Method | Pairs by group /8 each | Mixed /16 | Unknown /16 | Opened /24 | Opened pairs /12 | Changed scripts /16 |
|---|---:|---:|---:|---:|---:|---:|
| default | 0 / 0 / 0 | 0 | 0 | 0 | 0 | - |
| previous | 0 / 0 / 0 | 0 | 4 | 4 | 0 | 0 |
| shape-11 | 1 / 2 / 0 | 1 | 7 | 3 | 0 | 0 |
| shape-23 | 1 / 2 / 1 | 4 | 4 | 1 | 0 | 0 |
| shape-47 | 1 / 2 / 1 | 2 | 5 | 3 | 0 | 0 |
| words-11 | 4 / 4 / 1 | 4 | 11 | 6 | 1 | 0 |
| words-23 | 5 / 4 / 3 | 8 | 12 | 11 | 3 | 0 |
| words-47 | 2 / 3 / 2 | 7 | 10 | 7 | 2 | 2 |
| sparse | 5 / 5 / 3 | 8 | 14 | 11 | 4 | 1 |
| hybrid-11 | 4 / 5 / 2 | 6 | 12 | 9 | 3 | 0 |
| hybrid-23 | 5 / 6 / 2 | 6 | 13 | 12 | 4 | 0 |
| hybrid-47 | 3 / 4 / 2 | 7 | 10 | 9 | 3 | 2 |
| reference | 0 / 0 / 3 | 9 | 0 | - | - | - |
| reasoned | 0 / 0 / 0 | 2 | 0 | - | - | - |

* **The word predictions held across all three seeds.** Each
  completed more scoped pairs than its shape control, completed
  at least one mixed pair, and exceeded 16 scoped successes.
  A constant MISSING gives 16 value successes and zero pairs.
* **The reference prediction held with a limitation.**
  Each word fit beat the strict reference on value pairs and took
  less than half its warm median time. The strict reference
  returned 48 numbers, including 16 when evidence was absent.
  Its 14 successes fall below the constant on individual turns.
  With both quantities stated, it scored 9/16 against 4, 8 and 7.
  **None of its three successful pairs was completed by any word
  fit.** These results do not establish a general language advantage.
* **The cheap classifier was competitive.** Sparse and hybrid-23
  both completed 13 scoped pairs. Each gained one pair and lost
  one relative to the other. Sparse issued 46 replies with ten
  wrong numbers. Hybrid-23 issued 35 with three wrong numbers.
  The higher coverage carries a cost. The training-only
  leave-one-construction-out diagnostic scored 166/200 with
  shared decisions and 113/200 with five direct classes.
* **The follow-up prompt did not recover more answers.**
  Allowing [brief reasoning](../../experiments/owner_replay/reasoned_reference.py)
  under the same evidence instructions and token cap produced
  35 format failures, zero truncations and four correct values.
  The longer time and format risk materialized. Keep this
  sensitivity check outside the registered comparison.
* **Retention failed for three candidates.** Sparse changed one
  transcript, words-47 and hybrid-47 changed two each. All
  candidates preserved all 1,750 default public outputs, including
  misses. Default accuracy remained 17/1,000 on SVAMP, 0/250 on
  object counting and 250/250 on each formal task, or 517/1,750.
  Matching public outputs cannot cancel the changed conversations.

## Cost and native checks

The [comparison](../../experiments/owner_replay/scope_compare.py)
times one real Chat construction and all user turns per question,
including setup replies. Qwen gets the user messages as one joined
prefix, with a prompt explaining the difference between properties.
It runs greedily on the GPU. Chat uses a single CPU thread and no
Ollama. Each run denies socket connections. These are different
interfaces. Request times exclude model loading. The median and
p95 exclude each method's first request. Total time includes it.
Milliseconds per value success divide the time for all 48 requests
by the number of correct values, charging misses too.

| Method | First ms | Median ms | p95 ms | Total s | ms per value success |
|---|---:|---:|---:|---:|---:|
| default | 8.706 | 2.503 | 2.680 | 0.19325 | - |
| previous | 6.029 | 5.498 | 9.375 | 0.27476 | 24.98 |
| shape-11 | 3.926 | 3.509 | 3.694 | 0.16895 | 12.07 |
| shape-23 | 3.517 | 3.439 | 3.537 | 0.16432 | 9.67 |
| shape-47 | 4.001 | 3.472 | 3.670 | 0.16711 | 11.94 |
| words-11 | 3.670 | 3.524 | 3.899 | 0.17083 | 7.12 |
| words-23 | 3.485 | 3.407 | 3.523 | 0.16311 | 5.44 |
| words-47 | 3.579 | 3.478 | 3.672 | 0.16724 | 6.97 |
| sparse | 2.701 | 2.464 | 2.589 | 0.11922 | 3.51 |
| hybrid-11 | 4.390 | 3.500 | 3.614 | 0.16801 | 6.00 |
| hybrid-23 | 3.579 | 3.563 | 3.841 | 0.17171 | 5.72 |
| hybrid-47 | 3.759 | 3.485 | 3.617 | 0.16679 | 6.42 |
| reference | 1531.893 | 54.342 | 60.165 | 4.11093 | 293.64 |
| reasoned | 1918.987 | 388.617 | 2100.765 | 31.25374 | 7813.44 |

The [training manifest](../../experiments/results/inventory_property_training.json)
records 39.043 seconds and 269,928 bytes across the six checkpoints.
Loading and qualifying them together took 239.1 ms. Sparse fitted
in 8.51 ms with 1,624 coefficients over 406 features and a
30,062-byte serialized state. The strict and reasoning GPU runs
loaded in 4.377 and 4.366 seconds respectively. Peak allocated
GPU memory was 3,118,855,680 and 3,119,752,192 bytes. These are
allocator measurements. No matching CPU peak was recorded.

The [native adapter](../../experiments/owner_replay/scope_native.py)
registered 5,715 calls and no retries across the new readers,
including hybrids, earlier stories and retention. Its separate
synthetic qualification processed 204 calls and skipped 12
out-of-range probes. A second comparison used 186 fresh messages
per fit, 1,116 calls with zero skips. All masks, raw and guarded
class decisions and role positions matched PyTorch on both checks.
Maximum fresh score drift was about 0.00001204, below 0.0001.
These checks establish agreement on these inputs only.

## Reproduction

Use the frozen `choice-readers` and `inventory-properties`
checkpoints under `experiments/results`, the pinned public
archives and the local dependencies for ordinary chat. The chat
run used Python 3.13.12 and CPU Torch 2.13.0. Build the trusted
library and qualify the checkout before the comparison. Choose
a fresh output path.

```powershell
cargo build --manifest-path experiments/rust_executor/Cargo.toml --locked --offline --release --lib
python -B experiments/expression_engine.py --qualify
python -B experiments/quantity_native.py --qualify
python -B -m experiments.owner_choice.native --qualify
python -B -m experiments.owner_replay.scope_compare inventory-chat.json
```

For both local reference runs the pinned GPU snapshot used
Python 3.14.3, Torch 2.10.0 and Transformers 5.13.1. Their file
hashes, generation settings and prompts are in the retained
results. To assemble that record, store the chat output under
`chat` and the two JSON outputs below under `reference` and
`reasoned`. Timings will vary.

```powershell
python -B -m experiments.owner_replay.scope_eval reference
python -B -m experiments.owner_replay.reasoned_reference
```

For a check without checkpoints, a GPU or prompt access, run
`python -B -m unittest discover -s tests -p test_inventory_results.py`.
The retained traces support recounting answers, pairs and changes
in coverage. Source and parity counts are recorded summaries.
Independent verification of individual source choices requires
a replay.

These are small agent-written histories with explicit people
and items. The [next test](0102-missing-combinations.md) changes
one role and holds the numbers fixed. Preserve ambiguous owners,
corrections, denials and reported quantities for separate tests
before reconsidering a replacement.
