# 0117. Reuse compiled scale laws across resets

**Keep one set of compiled laws and reread all four files on every
load.** Rebuilding 20 laws consumed 89.9–90.1% of reset time, above
the [predicted 60%](../../experiments/owner_replay/REFRESH.md).
Reuse cut median reset time by **71.5–72.6%** and p95 by **69.6–71.7%**.
All six paired comparisons exceeded the required 30% reduction on
both measures.

## What is safe to reuse

The [loader](../../experiments/scale_laws.py) keys its single entry
by the four files’ exact bytes and the ordered statement and slot
names. A change triggers parsing and compilation on the next load.
Missing files, invalid UTF-8 and malformed JSON still raise errors.
The [freshness tests](../../tests/test_law_refresh.py) change
`V = I*R` to `V = R*I` while preserving file size and timestamp.
A check of those two attributes misses the edit. The chat that
resets sees the new formula. An independent chat keeps its own copy.

Each caller gets fresh mutable mappings and copies of formula and
condition data. Chat still clears private history and aliases and
keeps the selected model. The cache holds **260,211 input bytes**
(about 254 KiB) in this checkout, plus declarations, compiled laws
and Python object overhead. That figure sums the four `nodes.json`
files in physics, chemistry, geometry and differential geometry.
It excludes transient reads and per-session copies. File reads
remain sequential, so concurrent edits across files can mix versions.

## Evidence

The [offline comparison](../../experiments/owner_replay/refresh.py)
alternated which loader ran first over 128 four-turn sessions per
implementation, three times for each of two previously opened writers.
The [measurements](../../experiments/results/law_refresh.json) use
Python 3.13.12, PyTorch 2.13.0 and one Torch thread. Ranges span
the six rounds. Percentiles exclude each round’s first session.

| Time in ms | Rebuild | Warm reuse |
|---|---:|---:|
| Median law load | 1.763–1.827 | 0.357–0.390 |
| Median reset | 1.956–2.026 | 0.538–0.578 |
| Reset p95 | 2.002–2.355 | 0.571–0.716 |
| Median four turns plus reset | 2.586–2.744 | 1.192–1.302 |

Including first sessions, the 768 conversations and resets per
implementation took 2.032 s rebuilding and 0.961 s reusing laws.
With the application cache cleared before each of 32 loads, the
first took 3.706 ms and the remaining loads had a median of 1.666 ms
and p95 of 1.918 ms. The operating system’s file cache remained
in place. These timings exclude process and model startup.

Both loaders reproduced the frozen replies and source histories.
The [retention check](../../experiments/owner_replay/vote_cost.py)
matched all four output digests covering 1,750 public replies.
It also reproduced 16 scripts, both older paired cohorts and the
runner, pace and recipe probes. Existing mistakes persist, including the missed
hypothetical cookie allocation. This measures the cost of resetting
a chat with the [native observer vote](0115-native-vote.md).
It establishes no improvement in language accuracy.

## Reproduce

Use the [observer prerequisites](0113-observer-roles.md) and
[qualified native library](../../experiments/rust_executor/README.md#observer-vote).
From the repository root with the project environment active, run

```powershell
python -B -m unittest tests.test_law_refresh tests.test_scale_laws
python -B -m experiments.owner_replay.refresh
```
