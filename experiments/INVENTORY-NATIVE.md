# A native forward pass for counted lists

## Predictions registered before implementation and measurement

For the [three word fits](../docs/adr/0088-counted-classes.md) at
seeds 11, 23 and 47, compare Rust with the original single-example
CPU Torch reader. Use the same 250 opened object-counting questions
and the 28 previously opened inventory controls. Predict at most
0.0001 absolute drift in every gate and token score, including
padding, and identical guarded votes and unanimous proposals. Expect
at least one nonempty proposal across the two sets, so unconditional
abstention would fail. A tie, margin at most 0.0002 or invalid result
must send that fit back through Torch. Count these retries. Check the
guard separately with forced ties, close scores and malformed buffers.

Predict the Rust median is at least 20% lower for three predictions
and agreement in each of three warm rounds. Time both orders on
alternating questions and reverse the starting order each round.
Include the ordinary text checks, encoding, score guard, any retries,
decoding and vote. Exclude imports, model loading, one-time
qualification, noun lookup and Chat. Measure single-thread CPU
latency on this machine. This comparison tests implementation
fidelity and cost on old material. It measures no language gain.

## Result

Both predictions held in the [offline replay](results/inventory_native.json).
All 834 forwards agreed on the gate and every tag argmax. The largest
absolute difference among 321,924 scores was 0.00000573 or less. All
834 individual readings and 278 agreement decisions matched. The panel
produced 177 complete proposals on the public questions and declined
all 28 earlier controls. Constant refusal would match those 28 alone.
A proposal still needs supporting noun paths before it can give an
answer.

The three fits took 12.27 ms together to pack and qualify. Each warm
round measured 278 paired requests after the parity pass. Times are
microseconds per question on one Windows CPU thread.

| Round | Median Torch | Median Rust | Median reduction | p95 Torch | p95 Rust |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 644.90 | 310.45 | 51.9% | 695.1 | 388.2 |
| 2 | 645.90 | 307.05 | 52.5% | 694.2 | 390.3 |
| 3 | 645.35 | 310.70 | 51.9% | 689.5 | 388.2 |

There were no natural retries. Forcing a gate tie, a 0.0001 gap and
a nonfinite weight on an isolated copy of seed 11 caused three Torch
retries, each preserving a nonempty proposal. A separate 512-word
model with nonzero padding matched within 0.00000036 at all lengths
from 1 to 96. These checks sample the numerical error of this build.
Other fits and inputs can differ.

## Use and limits

Pass an evaluation-mode CPU reader and a trusted local library path to
[`inventory_native.qualify(model, library)`](inventory_native.py).
It checks the architecture, vocabulary and float32 weights, takes a
frozen copy for retries, and compares all logits with Torch at seven
lengths. Invalid inputs and excessive score drift block qualification.
Keep using the original reader to disable this path. This writes no
approval and leaves the default route unchanged.

The [Rust ABI](rust_executor/src/inventory.rs) reads the active embedding
row count, a zero-extended table of 515 rows by 12 features, 7,422 other
parameters and 96 unsigned 16-bit token IDs. It rejects malformed
padding, out-of-range IDs and weights outside ±64. Each ReLU masks the
padding again. Tokenization, agreement and decoding stay in Python.
The guard compares the two highest logits of the gate and each active
token, even when the gate declines. Any invalid status or score, tie
or close result retries that individual reader. The remaining voters
still run, and the original unanimity rule applies.

## Repeat

Use the three original word checkpoints and the local pinned public file
from the [counting study](../docs/adr/0088-counted-classes.md). From
the repository root, choose a separate build directory so existing
native approvals keep their original library. This build used Rust
1.100.1 and Torch 2.13.0 on CPU.

```powershell
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$target = Join-Path $PWD "experiments/rust_executor/target/inventory"
$manifest = "experiments/rust_executor/Cargo.toml"
cargo build --manifest-path $manifest --target-dir $target --lib --release --offline --locked
cargo test --manifest-path $manifest --target-dir $target --lib --release --offline --locked inventory
python -B experiments/inventory_native.py "$target/release/corollary_executor.dll"
python -B -m unittest tests.test_inventory_native
```

The script prints aggregate comparisons. Use `--out` with a new path
to retain a separate measurement. Timing and binary digests can vary.
