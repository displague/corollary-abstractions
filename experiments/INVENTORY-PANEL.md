# Three inventory votes in one call

## Predictions registered before implementation and measurement

Use the three [masked fits](../docs/adr/0132-inventory-context.md)
at seeds 11, 23 and 47. Compare the gate and **every active tag**
for each fit with [Torch and the three existing Rust votes](count_source.py)
even on a negative gate. Predict exact guarded agreement. A constant
negative gate and constant background tags should each fail somewhere.
Retain the [original qualification](INVENTORY-NATIVE.md) and retry
the entire panel in Torch on malformed native output or any gate or
active tag margin at most 0.0002. Force both kinds of uncertainty.

Replay all 1,750 public prompts, the 28 earlier controls and both
opened writers (40 and 36 sessions). Check each scene, question and
joined message separately. Apply the boundary reader's ordinary text,
width and count checks. Report skipped texts separately. Compare all
three votes wherever eligible, regardless of subsequent abstention.

Predict a median at least 20% below the three existing Rust calls
in **each** of three warm rounds on the pooled eligible texts. Rotate
execution order by question and round. Time from raw text through
eligibility, encoding, guards, retries and three returned votes on
one CPU thread. Include a cheaper Python control sharing the encoded
input across three existing native forwards. Report qualification
separately. Exclude imports, checkpoint loading, majority, decoding
after the votes, noun lookup and Chat. This tests fidelity and cost
on opened data. It measures no change in language ability.

## Results

Both predictions held in the [replay](results/inventory_panel.json).
The four implementations agreed on all 5,037 gates and 161,475
active tags. Constant refusal would miss 2,393 positive gates.
Constant background would miss 49,641 tags. The comparison includes
2,644 negative gates and still checks their tags.

| Inputs | Eligible | Skipped | Negative gates | Panel retries |
| --- | ---: | ---: | ---: | ---: |
| SVAMP | 1,000 | 0 | 2,244 | 5 |
| Object counting | 250 | 0 | 0 | 0 |
| Multistep arithmetic | 250 | 0 | 191 | 0 |
| Boolean expressions | 0 | 250 | 0 | 0 |
| Earlier controls | 28 | 0 | 44 | 0 |
| First writer | 81 | 39 | 83 | 0 |
| Second writer | 70 | 38 | 82 | 0 |

This replay applies the text checks directly to every input. A
complete Chat can answer before reaching the fallback. Repeated
scenes and the joined messages are correlated. The old Rust route
retried seed 11 on five SVAMP texts. On each of those five the
new guard retried all three fits. Six separate forced retries
preserved a nonempty result through gate and tag ties, close
margins and nonfinite parameters.

### Latency

Each warm round measured the same 1,679 eligible messages after a
parity pass. Entries are **median / p95 microseconds per input**.

| Round | Torch | Three Rust calls | Shared encoding in Python | Rust panel |
| --- | ---: | ---: | ---: | ---: |
| 1 | 609.4 / 695.4 | 298.0 / 393.1 | 226.4 / 311.8 | 179.6 / 255.8 |
| 2 | 610.5 / 662.7 | 299.0 / 389.0 | 226.5 / 306.5 | 180.0 / 252.8 |
| 3 | 636.3 / 795.2 | 319.0 / 434.4 | 238.3 / 335.7 | 187.4 / 264.6 |

The median fell 39.7–41.3% relative to three Rust votes and
20.5–21.4% relative to sharing the input buffer in Python. Both
older Rust paths call the original logit guard, including its
individual decode on a positive gate. The panel returns compact
decisions and skips that unused decode. All paths leave majority
and final parsing to the caller. These timings cannot establish
the savings on a complete reply.

### Contract

Pass three CPU evaluation readers with the same vocabulary and blind
mode and a trusted local library path to
[`inventory_panel.qualify(models, library)`](inventory_panel.py).
Call the returned object on a tuple of 1 to 96 tokens. Results are
three `(bool, list[int])` pairs in input model order. Counters
`.calls` and `.fallbacks` count panels. To disable, use the
original three votes. There is no persistent approval or default
change.

Qualification took 12.44 ms on the panel and 13.65 ms for the
older three readers in one process, in the opposite order. These
single measurements do not establish a startup advantage. All
three v1 checks still verify the model architecture and compare
scores including padding at seven lengths. Maximum absolute probe
error was below 0.000008. The panel additionally checks synthetic
clear, uncertain and invalid inputs and compares the packed votes
against the original guard on the actual fits. This samples drift
on one trusted build. It cannot bound error for every input.

The [new entry point](rust_executor/src/inventory/panel.rs) uses
the same forward pass, three contiguous C-layout weight records
(163,236 bytes) and one 192-byte ID buffer. The caller owns both
for the duration of the call. Rust retains no pointers. It validates
all scores and compares the two largest active logits in double
precision. The bridge checks status, length, gate and tag ranges
and zero padding on the 296-byte result. Invalid or uncertain
results discard every vote and run the original Torch prediction
on frozen model copies.

## Reproduction

Use the [masked checkpoints](../docs/adr/0132-inventory-context.md#reproduction)
and four pinned public files from [public Chat](public_chat.py).
This Windows run used Rust 1.100.1 and Torch 2.13.0 on one CPU
thread. Use an isolated build directory. The script prints results
or accepts `--out` with a new path. Compare non-timing outcomes.
Library digests can vary by build.

```powershell
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$target = Join-Path $PWD "experiments/rust_executor/target/panel"
$manifest = "experiments/rust_executor/Cargo.toml"
cargo build --manifest-path $manifest --target-dir $target --lib --release --offline --locked
cargo test --manifest-path $manifest --target-dir $target --lib --release --offline --locked inventory
python -B experiments/inventory_panel.py "$target/release/corollary_executor.dll"
python -B -m unittest tests.test_inventory_panel tests.test_inventory_native
```
