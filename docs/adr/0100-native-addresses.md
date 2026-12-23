# 0100. Run a fixed convolutional question reader in Rust

Keep a second implementation behind the experimental reader.
The one-question PyTorch profile measured 267 µs in the forward
pass out of 443 µs for one prediction on a prepared 16-token
example. Rust now computes that pass for all nine 18,684-parameter
[question-order readers](0098-question-order.md). The training
code, spelling, anonymous links, external numeric execution and
reference implementation remain in Python. No route has changed
in `chat.py`.

## Agreement and time

[Two runs](../../experiments/results/address_runtime.json) cover
the same 1,000 public questions and 48 signed questions for each
fit. In each run all 9,432 timed outputs, including the executed
values, agreed. The direct kernel and guarded adapter both matched
the raw and nonnegative choices. The repeat also used the actual
guarded scores method and compared with the original batches of
64 on all public inputs. All 18 decision hashes matched.
The [comparison](../../experiments/address_compare.py) times asking
one question at a time, alternating implementations by question
and fit. These are paired warm CPU timings including tokenization,
feature construction, packing, validation, retry and execution.

| Measurement | First | Repeat |
|---|---:|---:|
| Range of PyTorch medians, ms | 0.500–0.531 | 0.494–0.515 |
| Range of guarded medians, ms | 0.172–0.187 | 0.174–0.182 |
| Predictions retried | 28 | 28 |
| Load and synthetic qualification of nine readers, ms | 120.79 | 120.37 |

The predictions of at least a twofold reduction in each median and
fewer than 5% retries held. Both runs checked 155,520 finite scores
and 3,617,280 masked positions. Maximum absolute drift was
0.00001526, below the stated 0.0001 tolerance. All masks agreed.
The guard retries if **any** two finite scores differ by at most
twice the tolerance. Even the second decoder, which can skip the
winner, needs its ranking preserved. The tolerance is an empirical
bound. The experiment does not establish equality for every future
input. Existing interpretation failures still occur, only faster.

## Reproduction

Use Python 3.13.12, CPU Torch 2.13.0 and NumPy 2.4.4 for the
accelerated validation path. The bridge also supports Torch
alone. Use the committed training report and nine matching
checkpoints. To reproduce weights, train in a new directory and
compare every checkpoint digest with the published manifest.
Keep the original manifest for loading, since it also pins the
original training times. To check another directory without
installation call `address_native.load_all(directory=path)`.

```powershell
cargo test --manifest-path experiments/rust_executor/Cargo.toml --offline --locked --release
cargo build --manifest-path experiments/rust_executor/Cargo.toml --offline --locked --release --lib
python -B experiments/address_native.py --qualify
python -B experiments/address_compare.py measurements.json
python -B -m unittest discover -s tests -p test_address_native.py
```

Only run the explicit comparison against a trusted local library.
Each load checks the vocabulary and flattened parameters, validates
13 synthetic inputs per fit in process and leaves no persistent
approval. [The ABI](../../experiments/rust_executor/src/address.rs)
accepts fixed-size inputs, checks masks, placement and bounds,
and emits 400 scores. [The bridge](../../experiments/address_native.py)
rejects integer truncation, nonzero padding and stale weights.
Training data and benchmark answers never cross the native interface.
