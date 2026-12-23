# 0118. Skip unused forward steps and absent feature lookups

**Stop the forward choice GRU at the last active token. Keep the
full backward pass.** On the [opened judgment study](0116-verb-transfer.md),
the median time for a prepared vote fell **19.1–19.7%** and the
median for a four-turn session fell **8.9–9.3%**. Separately,
writing only observed counts cut sparse reader setup by **62.0%**.
All three [predictions](../../experiments/owner_replay/PADDING.md)
held. The 10% threshold applied to the prepared vote alone.

## What can be skipped

The [choice reader](../../experiments/rust_executor/src/choice.rs)
pools and scores only active positions, including the null address.
Later forward states cannot affect those positions. The backward
GRU starts at the far end of the padded input, so even padding can
affect every active position. It still runs all 32 steps. Validation,
masking and the [guarded vote](0115-native-vote.md) stay in place.
The quantity and stance readers retain both full passes.

The [sparse reader](../../experiments/owner_replay/observer_model.py)
now scatters 18,601 nonzero counts into a zeroed 840 × 4,371
float64 matrix. The dense matrix still occupies 29,373,120 bytes.
Across [five alternating pairs](../../experiments/results/sparse_setup.json)
after warm-up, median construction fell from 338.28 to 128.51 ms,
exceeding the 30% target. Normalized matrix bytes, frequencies,
weights and predictions on 512 messages matched. The
[unit tests](../../tests/test_sparse_setup.py) include empty rows
and repeated tokens and bigrams.

## Timing and agreement

The [paired comparison](../../experiments/results/padding_cost.json)
alternated which DLL ran first. Each round covered 384 prepared
votes and 128 four-turn sessions per build, with one Torch thread.
Ranges span three rounds. Warm percentiles exclude each round's
first request. Session times exclude setup and reset.

| Work | Full median | Reduced median | Full p95 | Reduced p95 |
|---|---:|---:|---:|---:|
| Vote on prepared tokens, µs | 100.2–103.4 | 80.5–83.7 | 110.3–114.0 | 97.1–101.2 |
| Four turns, ms | 0.621–0.636 | 0.565–0.577 | 0.716–0.728 | 0.650–0.667 |
| Reset, ms | 0.511–0.532 | 0.509–0.533 | 0.549–0.600 | 0.555–0.583 |

Both DLLs returned byte-identical raw scores on 162 eligible lines
per fit across six choice, six observer and three judgment fits
(2,430 comparisons). Two out-of-range probes per fit were skipped.
Maximum absolute error against PyTorch was below 0.00001. No masks
or decisions differed. Neither timed path retried. Both reproduced
the frozen replies and source histories, including existing errors.

These are local costs on previously opened material. The
[comparison driver](../../experiments/owner_replay/padding_cost.py)
loads two explicit builds for the choice calls only. It neither
installs nor qualifies a library. Public and scripted retention and
native qualification remain separate checks before installation.
The rebuilt library passed the expression, quantity, participant,
address and choice checks. The [observer replay](../../experiments/owner_replay/vote_cost.py)
kept both earlier writers, the four task digests covering 1,750
replies, and 16 script results. All 15 first judgment variants
kept their transcripts, as did all 13 variants on both the
development and sealed input sets for the next experiment. The
12 instrumented variants on each set kept every history. These
checks compare behavior, leaving the answers to the sealed
questions out of the decision.

## Reproduce

Use PowerShell 7.4+ from the repository root with the project
environment active (Python 3.13.12, PyTorch 2.13.0+cu130), the
[judgment prerequisites](0116-verb-transfer.md#reproduce) and a
[qualified Rust expression backend](../../experiments/rust_executor/README.md).
Use only trusted local release builds. Pass the full DLL first.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$tmp = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $tmp | Out-Null
$crate = 'experiments/rust_executor'
git archive --format=zip --output="$tmp/before.zip" 64b7537 -- $crate
Expand-Archive "$tmp/before.zip" "$tmp/before"
cargo build --release --locked --offline --lib --manifest-path "$tmp/before/$crate/Cargo.toml" --target-dir "$tmp/full"
cargo build --release --locked --offline --lib --manifest-path "$crate/Cargo.toml" --target-dir "$tmp/reduced"
cargo test --release --locked --offline --manifest-path "$crate/Cargo.toml" --target-dir "$tmp/reduced"
python -B -m unittest tests.test_sparse_setup
python -B -m experiments.owner_replay.sparse_setup
python -B -m experiments.owner_replay.padding_cost "$tmp/full/release/corollary_executor.dll" "$tmp/reduced/release/corollary_executor.dll"
```
