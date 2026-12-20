# [SUITE-GATE-V26] Full suite for v0.26.0

**Green on run 3.** Python 3.13.12 on Windows, PyTorch 2.13.0+cu130,
UTF-8 output, `python -m unittest discover -s tests -v`. Each invocation
ran to completion. The launches overlapped in separate checkouts.
Times are the durations reported by unittest and include suspension
of the first host session. They are unsuitable for performance comparisons.

| Run | Source | Tests | Seconds | Failures | Errors | Skips | Exit |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | `476670d` | 3,198 | 40,594.061 | 1 | 16 | 16 | 1 |
| 2 | `f3b13e4` | 3,198 | 22,916.648 | 0 | 16 | 16 | 1 |
| 3 | `03f4ef0` | 3,322 | 22,109.265 | 0 | 0 | 5 | 0 |

## The two repairs

The first failure caught three new files named like question collections
in the top level of `experiments/`. An older census forbids sealing a
question set there. The second checkout put all three into their
[own directory](../../experiments/scale_samples). The
[scaling test](../../tests/test_scale_chat.py) now requires all three
splits, checks the recorded digest of each and reads all 72 rows.
The [census test](../../tests/test_onestep_census.py) is unchanged.

In both early runs Git failed with a missing configuration value.
The [WordNet tests](../../tests/test_gloss.py) had replaced the whole
process environment and then restored it. On Windows an empty value
could disappear from the environment seen by a child even while Python
still showed it. The same Git invocation succeeded before the tests.
Four Git calls failed in a ten-test reproduction. Mocking the lookup
only in the module under test preserved the empty value and all ten
tests passed. The larger ordered check passed 189 tests.

The first two logs have the same 3,198 distinct test identifiers. The
third includes every one and adds exactly 124 from
[`test_house_rules_run`](../../tests/test_house_rules_run.py).
Seven class setups had previously errored before those methods ran.
Eleven history-dependent skips also cleared.

## Passing checkout

Run 3 used a clean clone at
`03f4ef0f2a555053e352420d708a0c9227f7606d` with the nine checkpoints
and local source archives. It started at 08:09:53 UTC and the process
returned at 14:18:36 UTC on 2026-12-20. The checkout remained clean.
There were 3,317 passes and five explicit skips.

- The pinned TheAlgorithms source files were absent.
- The full graph decomposition at minimum family size one is a slow check.
- The tracer build directory was absent.
- Both transliteration regeneration checks require slow tests to be enabled.

The [per-module record](outcomes.tsv) covers all 122 modules with
reported tests. Each digest covers the module's test identifiers in
execution order. For each, append a tab, the status (`ok` or `skipped`)
and an LF to the fully qualified identifier printed in parentheses by
discovery. Hash the concatenation as UTF-8 with SHA-256. Every identifier
was counted exactly once. The table omits diagnostic text and test names.

## Raw stream fingerprints

Both streams of every run are retained locally outside the checkout.
Verbose logs include machine-local paths and fixture names covered by
the repository disclosure check. Only their exact byte counts and
SHA-256 fingerprints are published. The release assets are the model
weights. See the [previous receipt](../test_gate_v025/runs.md) for the
fixture-name issue.

| Run | Stream | Bytes | SHA-256 |
|---|---|---:|---|
| 1 | suite.out | 4,201 | `e661b6e74db1adbb7776b1da296d01e24e4dd8e07a224255aac5b04496943de5` |
| 1 | suite.err | 569,697 | `04652dac8c25f05d397963ec76c7aee6b561dbaa008f7d5daa3e619ee1e43311` |
| 2 | suite.out | 4,201 | `a9b0322b3c6ca5aa8078ea668b3ffc704e5a2b0089d7180c5ddf26075eecfdb4` |
| 2 | suite.err | 571,120 | `bb21d419931c0c1a1b12cc2e23cf5ce8b0e5cc9f5b3968799435e80a7c133a4a` |
| 3 | suite.out | 4,201 | `52278fbd3dd56d01e2070c24ba42f7230b8addbeb098141c98468a770707a235` |
| 3 | suite.err | 558,764 | `8e33cd3d09be5cefcae7952a7f271963fb6523079e3ff2a290e1cc64270f221d` |
