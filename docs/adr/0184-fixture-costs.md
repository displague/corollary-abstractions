# 0184. What runs between visible test starts?

## Before measuring

[ADR 0179](0179-discovery-intervals.md) attributed about 262 and
252 seconds to intervals starting at the handles census and corpus
analogy. These observations confound adjacent modules. Run each by
itself from the v0.29.0 tree in a fresh process with bytecode writing
disabled. Time import and loading, class setup, individual cases
(including their fixtures), and remaining suite cost. Include process
wall time. Compare the release's ordered ID and outcome hashes.

Predict all 44 outcomes and both digests survive. Expect the analogy
class setup to cost more than ten seconds and its combined cases to
cost more than setup. Expect at least one isolated suite time to fall
outside its observed interval. A concurrent evaluation may affect
timings. Do not change the release gate or extrapolate a speedup.

## Fresh process results

All predictions held. Each [case sequence](../../experiments/results/fixture_costs.tsv)
reproduced its complete [v0.29.0 module fingerprint](../../reports/test_gate_v029/outcomes.tsv).
Six and 38 passes respectively. There were no skips. Combined
wall time was 540.760 s, about nine minutes. This does not estimate a
new release time. They ran sequentially on the release checkout at
`25152a9` during other work, including the cumulative evaluation for
most of the analogy run.

| Seconds | Import and load | Class setup | Case spans | Suite | Process through exit |
|---|---:|---:|---:|---:|---:|
| Corpus analogy | 1.417 | 60.054 | 245.276 | 305.331 | 307.082 |
| Handles census | 0.052 | 5.184 | 228.020 | 233.205 | 233.678 |

Class setup plus case spans are parts of the suite clock. The
process clock also includes harness startup, capture and fingerprint
comparison. Both suite observations fall outside the earlier
visible-start intervals, in opposite directions. Different host
load and cache state as well as boundary effects can explain this.

* In [analogy](../../tests/test_corpus_analogy.py) the live baseline
  alone took 184.884 s, empty-ledger control 59.091 s. The original
  [evaluation](../../experiments/corpus_analogy.py) measures character
  edit distance repeatedly. Preserve its **first authored** tie rule
  and duplicate target weights. The [split comparison](../ANALOGY-COST.md)
  uses a different tie rule. Never memoize across clean and poisoned
  calls. Measure the contribution of repeated targets directly.
* In [census](../../tests/test_handles_census.py) separate hash-seeded
  processes took 113.819 s, recomputing the sweep took 57.852 s
  and a fresh inventory 55.354 s. Keep both independent processes.
  Check which fields could be produced by a smaller matcher traversal
  without losing parser errors, rewrites or provenance checks.

## Method

At the tag, launch one fresh `python -B -X utf8` interpreter per
module with repository root as working directory, one OMP and MKL
thread and `tests` first on the import path. Load each bare module
name with `unittest.defaultTestLoader.loadTestsFromName`. Wrap each
class's existing bound `setUpClass` once with a wall timer in
`try/finally`. Subclass `TextTestResult` and time `startTest` through
`stopTest`, with `TextTestRunner(verbosity=2)`. Use `perf_counter`
for every span and the shell clock for process launch to exit.
Require success, zero skips, no expected failures, no duplicate IDs
and SHA-256 of ordered UTF-8 `id + TAB + "ok" + LF` records matching
the release table. Preserve all teardowns. This was a transient
measurement harness. It added no runtime or test dependency.
No release requirements changed.
