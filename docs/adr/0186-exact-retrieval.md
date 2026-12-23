# 0186. What can exact Rust retrieval save in the analogy control?

## Before inspecting the live targets

[The isolated measurement](0184-fixture-costs.md) found 184.884 s
in the baseline case. Preserve the original frozen Python v0.6
experiment, the separate v0.7 poisoning controls and release gates.
Compare the original minimum over rendered authored strings with
a Python control that evaluates each distinct target just once and
with shared offline Rust retrieval. Use the actual ordered targets
and all live authored renderings. Keep their input fingerprints,
the selected source indices, distances, exact hits and row-weighted
mean similarity. Compute every winner before comparing with the
archived method. Count construction and process cost separately.
One predetermined run per expensive Python arm. Interpret clocks
as local observations. No language or release speed claim.

Predict fewer distinct targets than rows, exact parity for both
controls and at least a twofold reduction for the distinct Python
control. Expect the Rust process including input and output, after
building, to take less time than that control. Check empty strings,
Unicode scalar edits, first-in-pool ties, duplicate sources, changed
pool order and fresh contexts. Require a counterexample against the
other lane's lexical tie rule. Do not cache across experiments.
A string match can propose a source and never certify its meaning.

## Results on the pinned release

The search produced 40 target rows and five distinct renderings.
The source pool held 12,777 renderings in corpus order. All 40
Rust indices and distances matched, including repeated targets.
There were zero exact matches. Initial mean similarity differed
by two units in the last place, 0.7728664019817437 versus
0.7728664019817435. The prediction of exact aggregate equality
**failed on the first run**. Recomputing with the same winners
and distances in Python reproduced the reference. Compensated
summation in the Rust client recovered the same mean. No retrieval
logic or distances changed. Preserve this as a numerical test
on this population. It gives no guarantee for arbitrary reductions.

| Work measured locally | Elapsed |
|---|---:|
| Python 3.13 import | 1.526 s |
| Build rows and source pool | 58.184 s |
| Frozen Python, repeated full searches | 126.289 s |
| Python, one full search per distinct target | 16.224 s |
| Initial local Rust build | 2.459 s |
| Rust client, corrected, process through output with shell redirection | 0.140 s |
| Rust client, corrected, median of seven launches with pipes | 0.059 s |

The Python control was 7.78 times faster in the search section.
Both Python clocks included collecting source indices, distances
and weighted means for comparison. The Rust client independently
searched every target, with no query caching. Median internal
time from first search through printing all results was 46.154 ms.
Median peak process working set was 6.762 MiB. The [receipt](../../experiments/results/nearest_render.json)
lists pool and target digests, all zero-based winners and distances,
and the seven observations. Build, input extraction, setup, other
tests, qualification and publication are outside the client clock.
The controlled language tasks and release gate remain unchanged.

## Why the winner survives

[The library](../../experiments/rust_executor/src/retrieval.rs)
compares Unicode scalars. A candidate later in source order must
strictly improve the incumbent distance. The absolute difference
in string lengths is a lower bound. Strip equal ends and visit
only alignments within the remaining edit bound. A row wholly
above that bound cannot reach a cheaper final alignment. An
independent full matrix checks all ordered pools of up to three
short strings, over 13 possible strings and 13 queries. For query
`a` against `c, b, c` the first source wins. Sorting ties by
spelling would silently change this result.

## Reproduce from the repository root

Use the original Python, corpus and ledgers at `v0.29.0`. Choose
an empty destination for the two UTF-8 files. This snippet shows
the extraction and two reference queries. Time each complete
search and summary separately when repeating the comparison.

```python
from pathlib import Path
import sys
sys.path.insert(0, str(Path("experiments").resolve()))
import corpus_analogy as ca

data = Path("data")
quads = ca.build_quadruples(data, Path("reports/specializations.json"))
targets = [ca.render(q.actual[3]) for q in quads]
pool = [ca.render(ca.parse_template(n["structural_signature"]["anonymized_template"]))
        for n in ca.raw_nodes(data).values()]
for filename, rows in (("pool", pool), ("targets", targets)):
    assert all("\n" not in r and "\r" not in r for r in rows)
    with Path(filename).open("xb") as f:
        f.write(("\n".join(rows) + "\n").encode())

def search(q):
    return min(pool, key=lambda s: ca.edit_distance(q, s))

def summary(winners):
    ids = [pool.index(w) for w in winners]
    ds = [ca.edit_distance(q, w) for q, w in zip(targets, winners)]
    mean = sum(1.0 - d / max(len(q), len(w), 1)
               for d, q, w in zip(ds, targets, winners)) / len(targets)
    return ids, ds, ds.count(0), mean

full = summary([search(q) for q in targets])
once = {q: search(q) for q in dict.fromkeys(targets)}
assert full == summary([once[q] for q in targets])
print(full)
```

In the development crate, use `cargo run --example nearest_render
--locked --offline --release -- POOL_FILE TARGETS_FILE`. Compare
the ordered output from [the client](../../experiments/rust_executor/examples/nearest_render.rs)
to the reference and the receipt. The observed process timings
used the already-built executable. No corpus exports are shipped.
Next qualify the entire module by differential replay before any
release substitution. A nearest rendering conveys no authority to
claim a mathematical transfer.

## Combined development checks

The local release-mode binary and library rebuild took 4.220 s.
All 210 Rust tests passed in 7.994 s including test compilation.
All five native qualification procedures passed. The 195 focused
Python tests passed in 36.503 s. Saved evaluation and a smoke
conversation covering rate, reset and arithmetic also passed.
The last full live cumulative replay was at the earlier
[report scope integration](0183-source-scope.md). Neither new
library operation was used in that live comparison.
