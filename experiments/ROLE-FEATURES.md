# Sharing role features for arithmetic

## Predictions registered before profiling or implementation

[The linked panel](paired_arithmetic.py) encodes an identical sample
for each of the three frozen fits (11, 23 and 47). Predict that one
[Python encoding](role_reader.py) including tensor construction takes
at least 10% of the original median whole-panel time. Check that
threshold before porting the stage. Predict that sharing one encoding
in Python saves at least 20% over three, and sharing one guarded Rust
encoding saves at least a further 10% over sharing in Python. Judge
those savings on the median **whole arithmetic call** in each of three
warm rounds, rotating order by input and round, one CPU thread.

Use all 1,000 opened SVAMP prompts and both individual turns and
their concatenation for the 24 opened [typed histories](typed_dialogues.py).
Report parser refusals and retries. Include all texts in the whole
call, from parsing through all three Torch forwards where applicable,
the original executable vote and the complete proposal or refusal.
Time encoding separately on parseable texts. Exclude setup and all
other Chat stages. A constant refusal and zero spelling links should
both fail to match the reference somewhere.

Predict exact agreement on every padded input tensor and every proposal
including operands and explanation. Keep spelling identity separate
from model vocabulary IDs, even for unknown words. Retain the Python
reference on any detected native failure. This is a cost and fidelity
comparison on opened data. It cannot measure generalization.

The preliminary profile found tensor construction dominates the single
Python encoding. Before measuring the alternatives, include an additional
control that supplies explicit integer and floating dtypes to Torch
after the same Python feature calculation. Keep the original shared
control for the registered comparisons.

## Results

All three timing predictions held. In the preliminary pass, the
median single encoding took 193.5 µs against 1,633.85 µs for the
whole panel (11.8%). Converting an already encoded sample into
tensors took 148.05 µs. These were separate medians on the same
population as the comparison below.

The [replay](results/role_features.json) found identical IDs, positions,
features and spelling edges, including padding, on 1,048 eligible
inputs. All 1,072 complete proposals or refusals matched. No call
retried. Constant refusal misses 989 proposals and removing all
spelling links changes 1,036 inputs. These are fidelity checks.
The proposals can still be wrong.

| Inputs | Texts | Encoded | Nonzero links | Proposals |
| --- | ---: | ---: | ---: | ---: |
| SVAMP | 1,000 | 1,000 | 995 | 949 |
| Opening | 24 | 24 | 17 | 17 |
| Question alone | 24 | 0 | 0 | 0 |
| Opening and question joined | 24 | 24 | 24 | 23 |

One warm-up comparison preceded three measured rounds. Times below
are median / p95 µs for one complete call, including all parser
refusals. The rounds reuse correlated texts. No history selection,
eligibility model, or Chat session runs here.

| Round | Original | Shared Python | Explicit dtypes | Guarded Rust |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1682.0 / 2264.4 | 1242.3 / 1652.5 | 1160.0 / 1547.1 | 1094.6 / 1467.5 |
| 2 | 1697.4 / 2261.8 | 1254.8 / 1653.2 | 1178.7 / 1548.5 | 1106.9 / 1455.7 |
| 3 | 1675.7 / 2096.7 | 1243.0 / 1548.5 | 1163.7 / 1420.8 | 1096.8 / 1343.1 |

Sharing in Python alone saved 25.8–26.1% of the original median.
Rust saved 11.8–11.9% over sharing and 34.5–34.9% overall. Explicit
dtypes narrowed the additional benefit of Rust to 5.6–6.1%. Most
of the gain is available without building a library. Keep Rust
optional. Encoding alone took 578–593, 193–197, 118–123 and
58–59 µs median respectively. The native stage includes constructing
labels, crossing the interface, validation and exposing the buffers
to Torch. Setup took 3.37 ms for sharing and 9.81 ms for native
qualification on one run after loading the panel.

## Contract

Pass the original [words or signed panel](paired_arithmetic.py)
to [`role_features.share(panel)`](role_features.py) or
`role_features.qualify(panel, library)`. Use `share(panel, explicit=True)`
for the Python control with explicit dtypes. Use a trusted local build.
Both wrappers copy the three linked CPU fits, preserve quorum and
use one encoding for the three Torch forwards. The Python parser,
model, exact arithmetic, vote and explanation stay unchanged.
Use the original panel to opt out. Masked and difference modes
are outside this experiment.

Python supplies the [Rust encoder](rust_executor/src/role_features.rs)
128 bytes of first-occurrence addresses, a length and a question
boundary. Zero denotes a quantity or trailing padding. Values and
model indices stay in Python. Rust rejects malformed addresses,
lengths, boundaries, counts and padding. It returns a C-layout
11,272-byte record by value and retains no pointers. The wrapper
checks status, length, feature range, boundary markers and padding.
A failed runtime check discards the result and retries the whole
encoding once in Python. Counters `.calls` and `.fallbacks` count
encodings and retries. [Synthetic tests](../tests/test_role_features.py)
force ten invalid responses or errors. Qualification compares all
cells on four probes, including repeated unseen words and maximum
length. An in-range semantic error elsewhere could still pass the
runtime guards. Agreement on these inputs cannot prove equivalence
for every text or library build.

## Reproduction

Use the [pinned role fits](../docs/adr/0107-english-sources.md)
and the [SVAMP archive](public_chat.py) already on disk. This run
used Python 3.13.12, Torch 2.13.0+cu130 on CPU and Rust 1.100.1
on Windows. Compare non-timing evidence. The binary digest can
vary by build. Run from the repository root in PowerShell.

```powershell
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:CARGO_TARGET_DIR = Join-Path $PWD "experiments/rust_executor/target/features"
$manifest = "experiments/rust_executor/Cargo.toml"
cargo build --manifest-path $manifest --lib --release --offline --locked
cargo test --manifest-path $manifest --lib --release --offline --locked role_features
python -B experiments/role_features.py "$env:CARGO_TARGET_DIR/release/corollary_executor.dll"
python -B -m unittest tests.test_role_features tests.test_paired_arithmetic tests.test_role_reader
```
