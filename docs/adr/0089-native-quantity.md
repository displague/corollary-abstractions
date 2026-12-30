# 0089 — Replace the three quantity encoders together?

## Forecast before the comparative replay

On the first ad hoc CPU profile of 66 retained turns, 24.7 of
32.7 ms went to nine quantity voter calls. The three voters process
128 positions even for short texts. The backward GRU traverses
padding before it sees any words. Simply deleting it changed 29
of 108 choices on an exploratory sample. Seeding with the correct
state from a cached zero suffix changed none there and cut the
66-turn time to about 14 ms. A Rust feasibility check on 165
inputs saw deviations below 4e-6 and direct calls near 0.4 ms.
These figures informed this test.

Freeze the mixed-11, mixed-23 and mixed-47 weights. Keep Python's
feature extractor, interpretation, correction, exact arithmetic
and fallback. Compare unmodified inference with cached padding,
discarded padding and a full native forward pass in one call
including packing and final choices. Require all per-seed choices
to match, including abstentions, with fallback to the original
for near ties. Record fallback frequency, raw disagreements,
maximum logit error, startup, warm median and p95. Test all
supported SVAMP inputs plus multi-turn edits and the same
1,750 public questions and retained whole-chat scripts. Compare
answers and state traces, checking public confidence by unchanged
output hashes. Measure one CPU thread. Exclude compilation and
qualification from warm latency and report their cost separately.

Predict at least one decision loss without correct initialization.
Expect seeded and native predictions to preserve the retained
chat replies. Expect native to beat both full and cached Python
on median three-voter latency, and improve median whole public
reply latency by over 2×. Adopt only on a qualified trusted build
bound to the source and weights with explicit rollback. Any
unresolved discrepancy, unsafe ABI behavior or slower whole
system blocks adoption. This measures cost and retention only.
Keep research gains in accuracy separate.

## Decision and measurements, 22 December

Select the native reader on explicitly qualified builds with
the pinned ensemble. The portable reference stays available. No
training or change to the three existing mixed fits. The release
build was about 1.3 s here. The synthetic comparison took about
1.3 s plus interpreter / Torch startup. These development checks
are separate from the release suite.

**Failure first.** [The first trial](../../experiments/results/quantity_reset_loss.json)
showed a 0.558 ms proposal and 8.104 ms per complete reply.
It called native code only four times. Recreating the problem
session on reset retained the Python voters but dropped the new
engine. Retain both together and discard all conversational
state. The original reports' `selection` field describes the
expression backend. Use the mode key to identify quantity
inference. The repeat records separate per-task call counts.

| Warm milliseconds | Full Python | Seeded Python | Rust |
| --- | ---: | ---: | ---: |
| Three votes, median | 7.876 | 2.771 | 0.549 |
| Three votes, p95 | 8.155 | 3.699 | 0.619 |
| All chat replies, median | 8.037 | 2.606 | 0.621 |
| All chat replies, p95 | 8.914 | 3.833 | 0.748 |
| SVAMP chat alone, median | 8.116 | 3.050 | 0.657 |
| All chat replies, median on repeat | 7.952 | 2.603 | 0.622 |
| All chat replies, p95 on repeat | 8.276 | 3.800 | 0.735 |

[First corrected run](../../experiments/results/quantity_cost.json)
and [independent repeat in a new process](../../experiments/results/quantity_confirm.json).
Each single-thread run rotated voter timings by input. The routed
runs used fixed order, one warm pass per mode. Setup is measured
after imports and earlier benchmark work, so it is warm too.
In the first corrected run, binding the native engine took 2.6 ms
after model load versus 8.6 ms for the cached Python states.
The pre-fix run took 34.8 ms to bind. Avoid using either estimate
as application startup cost. The native buffers copy 574,956
bytes of parameters alongside the Python originals. The first
corrected run spent 1.355 ms per correct answer including time
spent on errors and unscored requests. Both runs preserved all
1,750 complete public outputs, including 81 wrong and 1,152
unscored, and all 16 prior script traces. In the repeat Rust
handled 990 SVAMP calls and no other public tasks. The other
tasks exercise different routes. Over the larger routed check,
all 1,010 quantity calls used Rust without needing a retry.

**Parity and controls.** On 1,000 SVAMP questions plus 120
quantity turns with the immediately preceding raw turn as
context when present, native and initialized-prefix Python
changed zero of 3,360 individual decisions. Max native absolute
logit difference was below 0.000005. Native replayed two
near-ties in Python. Dropping padding without the correct state
changed 423 + 29 + 52 decisions. Initializing from the zero
suffix matters because even an all-zero word changes the hidden
state through the GRU biases. Near-tie detection uses twice the
empirical acceptance tolerance of 0.0001. This provides a
local safety margin, with no mathematical error bound on new
inputs. Synthetic qualification checks lengths 1 through 128.

**State check added after review.** A previous raw correction
can differ from the edited problem. To test real carried state
the repeat also sent 120 turns through chat with reset between
scripts and verified replies, explanations, problems, units and
shares against full Python. Of 106 inference calls 16 had a
prior problem. All 318 votes matched. Only two labelled edits
changed a retained problem. This is evidence of agreement,
including inherited failures. It gives no accuracy assurance on
the other edits or guarantee that the two changes were correct.

### Reproduce

> Closed by [0234](0234-several-readings-one-answer.md). To run these commands, check out v0.30.0.

Use the [build and activation instructions](../../experiments/rust_executor/README.md#frozen-quantity-readers)
and the existing public inputs. Run
`python experiments/quantity_cost.py --out experiments/rust_executor/target/repeat.json`
with a new output path and
`python -m unittest tests.test_quantity_native tests.test_quantity_chat tests.test_quantity_reader`.
The session binds on loading a trained ensemble. Tests and
scripts never load an unqualified build automatically. A missing
or stale receipt reverts to Python in a new process. Do not load
untrusted builds. Keep the actual checkpoints distinct from a
local receipt or local compiled library.
