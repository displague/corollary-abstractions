# Sharing work across the three arithmetic forwards

## Predictions registered before profiling or implementation

Follow [the shared encoder](ROLE-FEATURES.md) with the same three
frozen linked fits in [the arithmetic panel](paired_arithmetic.py).
On one CPU thread, predict that the three Torch forwards together
take at least 60% of the median whole call, and more than either
encoding or the final executable vote, with both explicit Python
types and the qualified Rust encoder. Use separate warm medians.

If the forwards dominate, try a batch-one specialization. Reuse
the length and question boundary, share gathering indices, and
precompute legal pairs and each fit's order projection by number
of mentions. Keep the original Torch shapes for the learned heads
and the existing exact executor, vote and explanation. Predict at
least 20% lower median whole-call time against each corresponding
encoder baseline in each of three warm rounds. Rotate order per
input and round. Count preparation and refusals in whole calls.
Time the components separately on eligible inputs. Report setup
and retries. No training, networking or changes to default readers.

Use all 1,000 opened SVAMP requests and both turns separately and
joined for each of the 24 histories per opened event writer.
Predict exact agreement of the three ordered score vectors and all
proposals or refusals, including operands, signs and explanations.
Check signed subtraction, missing decisions, ties and quorum, with
and without native encoding. A constant refusal and using only
the first fit should each disagree with the panel somewhere.
This is a test of fidelity and arithmetic cost on opened data.

## Results

All predictions held in the [replay](results/role_kernel.json).
The original three forwards took 868–873 µs with typed Python
and 857–861 µs with Rust, 79% and 84% of the respective median
arithmetic calls. Encoding took 126–128 and 55–56 µs, respectively.
The executable vote took 64–66 µs. The preliminary profile that
selected the forward stage gave 855 and 856 µs for the forwards.
The medians of the stages need not sum to the median of a call.

Times are median / p95 µs for one whole nonnegative arithmetic
call without quorum, including parsing and refusals. The controls
already encode once. Each measured round used the same 1,144 texts.

| Round | Typed Python | Typed with sharing | Rust | Rust with sharing |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1105.70 / 1241.1 | 825.90 / 940.2 | 1024.20 / 1136.6 | 744.65 / 863.6 |
| 2 | 1100.05 / 1202.8 | 822.85 / 911.3 | 1022.65 / 1103.6 | 740.80 / 812.6 |
| 3 | 1106.05 / 1235.9 | 823.85 / 923.6 | 1027.80 / 1139.9 | 744.60 / 832.2 |

The [specialized forwards](role_kernel.py) saved 25.2–25.5% with
typed Python and 27.3–27.6% with Rust. Rust encoding saved a
further 9.6–10.0% against the specialized typed version. The
three forwards still took 578–591 µs. In a separate timing of
the vote's executable plan construction, filtering and indexing
took only 9.0–9.1 µs. Keep the existing vote. Porting that small
piece would also require crossing the library boundary. The
Rust component here is the existing qualified feature encoder.

One setup pass took 18.1 ms to load the pinned fits. The typed
and native controls took 2.2 and 5.9 ms to construct from them,
and the specialized versions 16.7 and 43.6 ms including checks.
These are single observations after imports. No cold-start or
whole Chat speedup follows from this benchmark.

## Fidelity

Every ordered 3 × 401 score tensor matched the three separately
encoded fits on the 1,096 eligible texts. Both candidate encoders
preserved every full proposal and scorer result under all four
voting policies. No retries. Each policy also rejected all 48
standalone questions at parsing. The columns below account for
the eligible texts. Negatives are included in proposals.

| Policy | Proposals | Negatives | Missing argument | Vote refused |
| --- | ---: | ---: | ---: | ---: |
| Nonnegative | 1,025 | 0 | 71 | 0 |
| Signed | 1,036 | 217 | 60 | 0 |
| Nonnegative with quorum | 706 | 0 | 37 | 353 |
| Signed with quorum | 623 | 120 | 33 | 440 |

Always refusing misses 1,025 nonnegative proposals. The first fit
alone changed 390 decisions on this policy, including 360 on
SVAMP. These tests check behavior, including wrong proposals.
The source and joined probes are correlated. They exercise no
history selection or memory policy.

## Scope and guards

Pass the original frozen panel to `role_kernel.specialize(panel)`
for typed Python or `role_kernel.specialize(panel, library)` for
a trusted local Rust build. Keep the original to opt out. The
candidate owns a copy and supports only linked float32 CPU fits
in evaluation mode. Treat these copies as immutable. The order
projection is fixed at construction. Rebuild after any weight
change. CPU autocast is rejected. Native qualification and
fallback use [the same contract](ROLE-FEATURES.md#contract).
Inspect `.encoder.calls` and `.encoder.fallbacks`.

The parser emits strictly increasing mention positions. For each
fit, projecting the full ten-slot order once suffices because
padding cannot enter either head. Two masks per arity select
legal programs and the distinct pairs for the missing head.
At batch size one trimming removes all padding before convolution.
A maximum over the question or preceding text agrees with
zero masking after ReLU. An empty preceding text contributes
zeros. The head shapes and order of additions stay fixed. All
nine arities have to match the original Torch forwards on setup
probes. The [synthetic tests](../tests/test_role_kernel.py)
also cover the full width, empty context, ties, rejected encoding,
quorum, signed subtraction and corruption of the masks. These
checks cannot prove equality on every build and every input.

## Reproduction

Use the [feature prerequisites](ROLE-FEATURES.md#reproduction)
and both opened event input files. This run used Windows, Python
3.13.12, Torch 2.13.0+cu130 on CPU and Rust 1.100.1. The script
checks the original APIs and full vectors before three timed rounds.
It prints aggregate JSON only. Compare the non-timing evidence.
The library digest depends on the build.

```powershell
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:CARGO_TARGET_DIR = Join-Path $PWD "experiments/rust_executor/target/kernel"
cargo build --manifest-path experiments/rust_executor/Cargo.toml --lib --release --offline --locked
python -B experiments/role_kernel.py "$env:CARGO_TARGET_DIR/release/corollary_executor.dll"
python -B -m unittest tests.test_role_kernel tests.test_role_features tests.test_paired_arithmetic tests.test_role_reader
```
