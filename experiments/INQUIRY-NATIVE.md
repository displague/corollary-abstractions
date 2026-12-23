# The cost of three binary judgments

## Predictions before comparison

Use the three unchanged [typed request fits](typed_request.py), seeds
11, 23 and 47, as an implementation check. These fits were trained for
a different task. Their positive votes say nothing about how well a new
reader distinguishes a question from an assertion.

Predict exact agreement in all three ordered votes with full Torch, for
the shared typed CPU implementation, the original guarded Rust inventory
panel with its tag outputs discarded, and Rust computing only the binary
gates. Predict no gate-only retries on the opened writers and at least one
positive and one negative vote across the replay. A constant decision or
a method that always retries cannot pass as evidence for native inference.
Deliberately close any one gate and expect a retry of all three. Close
only the tags and expect no gate-only retry. Reject malformed inputs.

Start with one complete, already tokenized user message. Include encoding,
all three inferences, foreign calls where applicable, checks, any retry and
conversion to three Python booleans. Replay every message, including
repetitions, in [observations](observation_blind.json) and the two event
writers ([first](event_blind.json), [second](event_second.json)). Also
exercise synthetic inputs of every length 1 through 96. Compare an initial
pass and three warm rounds with method order rotated by case and round.
Record setup separately from calls, including model snapshots, packing,
library binding and checks where applicable. Exclude loading the common
fits, tokenization, retrieval, training and Chat.

Predict the narrower Rust call saves at least 10% of warm median time
against the full Rust panel, and at least 50% against shared typed Torch,
on **each writer in each round**. Expect a smaller percentage saving
against the panel on longer synthetic inputs. Retain an optional path
regardless of timing. A call-level gain cannot establish a session gain.

### Follow-up prediction after the first replay

The first three-way replay saved 29–36% of the full Rust panel median
and 81–86% of the shared Torch median on the opened writers. That
combines several changes. The original panel builds an intermediate
Torch tensor, rechecks the resulting IDs and copies token tags into
Python lists. To isolate the remaining difference, repeat with a fourth
method calling the original Rust symbol with the new input packing.
Read only the status, length and three gates in Python. Rust still
computes all tags and checks their margins. Predict less than 10%
additional warm median savings for the narrower Rust call against this
control on each writer in each round. This comparison includes Python
result checking and transfer costs, so it cannot isolate kernel cycles.

## Results

**Input and output handling accounted for the writer speedup.** On the
[retained four-way run](results/inquiry_native.json), the gate-only
call met both initial thresholds. Warm medians fell by 32–38% versus
the original full panel and 82–86% versus shared Torch on the writers.
The synthetic saving against the panel fell to 15–16%, as expected.
The follow-up prediction also held. With identical input packing, the
new call actually took **0.2–1.9% longer** than the existing panel
symbol across all nine writer comparisons. On the synthetic set it
saved 0.6–1.8%. Keep the separate gate path optional. Its demonstrated
benefit over that control is that uncertain tags cannot trigger retries.

Each cell lists three warm medians in microseconds. Each round covered
eight passes over the same rows. The [receipt](results/inquiry_native.json)
also gives p95, totals and the first timed pass after comparison with
the oracle. The latter already ran the gate kernel, so the first timed
pass cannot estimate cold process startup.

| Input | Shared typed Torch | Original panel | Panel with matched packing | Gate only |
| --- | --- | --- | --- | --- |
| 112 observation messages | 440.80 / 443.00 / 440.65 | 98.55 / 100.15 / 99.85 | 61.10 / 61.90 / 61.90 | 61.55 / 62.55 / 62.60 |
| 48 first event messages | 440.40 / 442.40 / 547.35 | 116.80 / 117.90 / 125.10 | 79.05 / 79.80 / 82.40 | 79.85 / 80.15 / 82.55 |
| 48 second event messages | 428.75 / 421.40 / 424.75 | 98.90 / 97.40 / 97.60 | 60.85 / 60.50 / 60.95 | 61.90 / 61.65 / 61.50 |
| 96 synthetic rows | 426.00 / 424.35 / 425.90 | 243.15 / 242.70 / 239.40 | 206.70 / 208.00 / 206.00 | 205.40 / 204.20 / 204.50 |

Single setup times in measurement order were 4.51 ms for shared Torch,
14.12 ms for the original panel (also used for matched packing) and
7.14 ms for gates alone. Torch ran on one CPU thread. Setup includes
the common architecture check and snapshot. The gate path bound the
same library already loaded by the panel. These measurements describe
one machine and process. Variation across rounds matters, particularly
on the first event writer.

Each of four methods made 7,600 timed calls. Every ordered vote matched
the original Torch `Reader.forward` with `inventory_reader.inputs`.
Neither Rust interface retried on the replay. One pass across all
304 inputs gave 381 positive and 531 negative votes. The largest gate
logit discrepancy was 2.87e-6 or less. Six malformed inputs were
rejected before native inference. All 12 deliberate faults (each
voter with zero, 1e-4 or 2e-4 margin, or NaN bias) retried the whole
triple. A three-model control with all tag logits tied gave the
expected mixed votes without retry. Synthetic rows alternate repeated
punctuation with a sequence including unknown spellings, numbers
on either side of the eight-digit cutoff and number words.

## Interface and limits

Use [`inquiry_native.typed(models)`](inquiry_native.py) or
`inquiry_native.qualify(models, library)` and call the result on a tuple
or list of 1–96 nonempty strings. The return value is a list of three
booleans in model order. The caller owns tokenization, majority,
retrieval, policy and any arithmetic. Neither method calls a tag
projection. The typed method and native retries create one CPU
`torch.long` tensor and one mask, with CPU autocast disabled.

Both methods accept three uninstrumented, standard, CPU float32
[inventory readers](inventory_reader.py) in evaluation mode with the
same vocabulary and masking option. Both use the existing
[packing checks](inventory_native.py), which still validate the whole
model at setup, including the tag parameters, and own frozen copies.
The native path needs a trusted, explicitly supplied library. It
checks rejection of null and empty inputs, then compares all six
logits with typed Torch to 1e-4 at lengths 1, 2, 5, 13, 41, 95 and 96.
Qualification failure raises. Finite probe coverage and empirical
agreement do not guarantee a universal floating-point error bound.

At each call [Rust](rust_executor/src/inventory/inquiry.rs) checks
row counts, ID range, padding and the bounds on the weights it uses.
It runs the [shared convolutions](rust_executor/src/inventory.rs) and
pooled binary head only. Python checks type, status, length and all
six score magnitudes (at most 3e16). An invalid result, foreign-call
error or any gate margin at most 2e-4 discards all three decisions and
recomputes in Torch. Exact ties select the first class. Counters
`.calls` and `.fallbacks` exclude qualification probes and malformed
inputs. This does not detect every incorrect but plausible response
from a bad library. It creates no approval and changes no defaults.

## Reproduce

Run from the worktree root with Torch and the three pinned
[typed-request checkpoints](typed_request.py) installed. Use an
isolated target and a new output file. On Windows with PowerShell,

```powershell
cargo build --release --locked --offline --manifest-path experiments/rust_executor/Cargo.toml --target-dir ../../.git/inquiry-f8f4944/native
python experiments/inquiry_native.py ../../.git/inquiry-f8f4944/native/release/corollary_executor.dll --out ../../.git/inquiry-f8f4944/native/replay.json
python -m unittest tests.test_inquiry_native tests.test_inventory_panel tests.test_inventory_native
```

## Follow-up on trained panels

The first writer run with the new fits showed a larger drop in the
whole-history median than predicted, but only 4% less total time and
a slightly higher p95. Repeat both implementations in isolation on
the same 40 histories, reversing order on alternating histories and
rounds. Predict a lower median each round and at least 10% less
aggregate time over six rounds. Fail on any transcript, evidence
or decision drift from the sealed run. Count all sessions in totals.
Continue reporting the original run separately.

The [isolated check](results/inquiry_parity.json) used all 177
length-eligible selections from every user turn across four writers.
This includes possible inputs that earlier routing could preempt.
Across five panels and six passes per panel, all 5,310 native calls
matched all three typed votes, with zero retries. Maximum absolute
logit drift was below 5.73e-6. Majority admissions on one pass ranged
from 72 to 133. The ordered panel admitted 124. Its median time per
three-vote call was 112.50 / 115.65 / 114.45 µs in Rust versus
385.10 / 396.20 / 397.10 µs in typed Torch.

For [paired sessions](results/inquiry_sessions.json), only the
admission implementation varied. Both arms used the same Rust
arithmetic features and executor. The median fell in all six
rounds, to 1.86–1.93 ms from 2.37–2.54 ms. All 240 sessions per
method together cost 0.484 versus 0.639 seconds, a 24.2% saving.
Neither the 408 calls nor any of the earlier comparisons required
a natural retry. As in [the original trial](INQUIRY.md), medians
and p95 exclude the first history in each pass. The predicted
aggregate saving held here. The original mixed run showed more
noise. This is a gain on a workload exercising the new reader.
Standalone public inputs never need this decision.
