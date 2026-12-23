# 0123. Reuse only the backward state contributed by padding

Adopt this optimization for the optional Rust choice backend.
It preserves the [forward-prefix decision](0118-forward-padding.md).
A width-32 model still sees every backward step. Given identical
padding inputs, reverse parameters and a zero initial state, the
state after exactly k padding rows is independent of the sentence.
Restart at the last active row using that state. A new fit, longer
padding than previously seen or unavailable cache runs the full
backward recurrence. With no padding, run the full pass directly.

Each thread keeps up to six entries in insertion order, comparing
all 18 padding features and 3,168 reverse weights by bit pattern.
This costs at most 93,744 bytes of parameter and state payload per
thread plus containers and allocator overhead. It stores no active
states, text or caller pointers. Input and weight validation run
on every call. The whole panel still retries in Python on unsafe
results. The library grew from 245,760 to 253,952 bytes on this host.

## Paired results

The [protocol](../../experiments/owner_replay/REVERSE.md) predicted
a 10% reduction. Each worker began cold and alternated build order
on 768 opened numeric turns, 192 distinct. Each pair invokes two
three-seed panels including separate encoding and decoding on one
CPU thread. All times are microseconds. Warm columns exclude the
first pair.

| Round | First before / after | Median before / after | p95 before / after | Median reduction |
|---|---:|---:|---:|---:|
| 1 | 228.1 / 181.2 | 152.2 / 126.2 | 192.0 / 178.2 | 17.1% |
| 2 | 160.5 / 216.4 | 152.4 / 124.5 | 191.9 / 179.5 | 18.3% |
| 3 | 204.1 / 161.3 | 151.0 / 123.4 | 189.2 / 176.2 | 18.3% |

[Raw results](../../experiments/results/reverse_cost.json) cover
1,356 byte-identical score structures, 452 matching votes including
status and a maximum absolute difference of 0.00000859 from Torch
or less. No timed retry. Both builds rejected invalid input after
a hit and retried the whole panel on a tie and two invalid third
fits. All active lengths from 2 to 32, nonzero padding, in-place
changes and eviction are covered. A separate Rust test exercises
an unavailable cache. The 44 release tests, formatting and Clippy
passed. Cold performance varied. The paired figures apply to the
two readers together. Some turns never need both.

Requalifying expressions, quantities, participants, addresses
and choice preserved all 11 methods' previous replies and candidate
histories across two 128-session Chat studies. The public replay
retained all 1,750 responses. The comparison does not attribute
any language gain to Rust.

## Repeat

Use trusted, separate Cargo target directories for `43cc5bb`
and the new source. Build both with `cargo build --lib --release
--locked --offline` from `experiments/rust_executor`. This run used
rustc 1.100.1. Supply absolute paths to the two libraries in order.

```powershell
python -B -m experiments.owner_replay.reverse_cost $before $after
```

The [installation and rollback procedure](../../experiments/rust_executor/README.md)
still requires separate local approvals. To roll back, rebuild
the previous library and requalify or disable native choice.
