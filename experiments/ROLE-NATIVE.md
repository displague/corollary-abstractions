# Three linked arithmetic readers in Rust

## Predictions registered before implementation

Keep the precomputed inputs from the [batch-one kernel](ROLE-KERNEL.md),
including the fractional spelling links. Replace only its three Torch
forwards. For synthetic, reproducible inputs with two to ten mentions
and up to 128 tokens, predict identical masks and maximum absolute
error below 0.0001 on **every** legal score, including the missing
argument, across all three frozen fits. Zeroing the links and using
only the first voter should each change at least one score. Expect
no retries on valid inputs and reference recovery on malformed output.

On one CPU thread, predict at least a 30% reduction in the warm
median time for the three forwards together in each of three rounds.
Alternate order between calls and rotate the starting arm each round.
Include input validation, packing the prepared tensors and checking
the response. Report p95 too. Exclude one-time setup, text processing,
voting, exact arithmetic and Chat. These probes measure implementation
fidelity and cost. They cannot establish better answers.

## Results

All predictions held on 161 deterministic inputs to the three
[frozen linked fits](../docs/adr/0107-english-sources.md). For
each arity `k`, the generator uses lengths `k`, 16, 32, 48, 80
and 128. The query begins at the first, middle or last token,
deduplicating the middle and last at length two. Mentions rotate
among repeated tokens. These synthetic sequences have no target
answers.

All 3 × 401 masks agreed on every call. Maximum absolute error
over legal entries by seed was 0.00000573 (11), 0.00000763 (23)
and 0.00000859 (47), rounded up. Zeroing spelling links changed
scores on 132 inputs. Repeating the first reader's vector for the
other two changed scores on all 161. There were 644 native calls
including the initial comparison and zero retries.

The median fell by 82.0–82.7% across these three warm rounds.
Times are µs per panel, including validation on the Rust path.

| Round | Torch median | Rust median | Torch p95 | Rust p95 |
| --- | ---: | ---: | ---: | ---: |
| 1 | 569.1 | 99.0 | 671.6 | 181.1 |
| 2 | 565.0 | 101.5 | 668.4 | 184.7 |
| 3 | 569.2 | 98.7 | 666.3 | 179.1 |

Setup from an existing panel took 14.68 ms in one observation.
It retains an independent Torch snapshot and 445,128 bytes of
packed weights. Each call copies a 12,384-byte input buffer and
returns a 4,812-byte score buffer. These sizes exclude temporary
activations and runtime overhead. Score agreement is empirical.
It neither proves bitwise equality nor guarantees the same winner
near a tie, cutoff or quorum threshold.

On the [second build](results/role_native.json) medians were
563–571 µs in Torch and 98–100 µs in Rust. The [guarded
comparison](PROGRAMS.md#rust-in-the-same-reader) used that same
library and retained all other reader components.

## Contract

Pass a specialized kernel and trusted local build to
[`role_native.qualify(panel, library)`](role_native.py). The
returned callable takes `(sample, tensors)` from that panel and
returns a CPU float32 tensor of shape `(3, 401)`. It counts
`.calls` and `.fallbacks` after qualification. Use
`.reference(sample, tensors)` to recheck uncertain decisions
with the retained Torch kernel. Requalify after a model change.
The caller owns all selection and decision margin checks.

The [Rust code](rust_executor/src/role.rs) accepts token IDs,
features, positions, spelling links, length, query start and arity.
It validates ranges, padding and the correspondence between
positions and numeric tokens. No quantities cross the boundary.
It applies both convolutions, the residual connection, pooling,
fractional edge aggregation and the ordered-pair heads. Each
nonempty set of distinct pairs contributes to the missing head.
Only forward pairs compete for addition and multiplication.
Either order can compete for subtraction and division.

Qualification checks the model architecture, malformed buffers
and all arities against Torch. A runtime rejection, missing write,
nonfinite legal score, out-of-bounds magnitude or wrong mask
discards **all three** outputs and retries the original tensors
once. Invalid tensors can still fail on the reference path.
In-range errors can evade structural checks. The
[tests](../tests/test_role_native.py) inject faults, including
corruption of the last reader after earlier rows were written.
Rust tests plant a known response with fractional links and an
illegal self-pair that would win the missing head if unmasked.
In an additional integration check, setting the final bias of the
third packed reader to NaN after qualification triggered one
retry. All three returned score vectors matched Torch exactly.

## Reproduction

Run from the repository root with the pinned role fits on disk.
The run used Windows, Python 3.13.12, Torch 2.13.0+cu130 on CPU,
Rust 1.100.1 and library SHA-256
`2e1280d3fa8ba7bc560fc6d55671192c510d324417228ff363e718580134ee68`.
The digest and timings can vary by build. Use a separate output
directory from any approved library.

```powershell
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:CARGO_TARGET_DIR = Join-Path $PWD "experiments/rust_executor/target/role-study"
$manifest = "experiments/rust_executor/Cargo.toml"
cargo build --manifest-path $manifest --lib --release --offline --locked
cargo test --manifest-path $manifest --lib --offline --locked role::
python -B experiments/role_native.py "$env:CARGO_TARGET_DIR/release/corollary_executor.dll"
python -B -m unittest tests.test_role_native tests.test_role_kernel tests.test_role_features
```
