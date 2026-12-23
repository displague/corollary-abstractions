# 0115. Return five decisions from Rust

**Use the guarded vote for new experiments with the three observer
readers.** Keep the earlier route for reproducing the [original
comparison](0113-observer-roles.md). Ordinary `python chat.py`
doesn't enable either observer. A faster reader still makes the
same two unsupported edits and confuses a denial with a fact.

[Predictions](../../experiments/owner_replay/VOTE.md) ·
[Implementation](../../experiments/rust_executor/src/choice.rs) ·
[Python guard](../../experiments/owner_replay/observer_vote.py) ·
[Measured results](../../experiments/results/observer_vote.json)

## What changed

With Rust already computing the GRU scores, Python still created
tensors, called three times per sentence, checked 399 returned scores
and masked positions, ranked the valid choices and took five votes.
The added call accepts the same three fixed parameter arrays and
a shared sentence. It returns a 12-byte structure with a status,
one act and four role addresses. Python still interprets the
addresses, decides what can be changed and keeps the sources.

Position zero is no named role. A split vote returns 255 only
for that column. Any invalid input, bad score, padding error
or top-two gap at or below 0.0002 in **any** of the 15 decisions
sends all three voters to the original PyTorch implementation.
The gap compares the float32 scores after widening. A decisive
majority cannot hide an unsafe third reader. The existing
single-reader interface stays available.

The [research factory](../../experiments/owner_replay/observer_vote.py)
loads fixed weights, requires the existing per-checkout
qualification and checks both panels in memory. Without a usable
qualified backend it loads the pinned Python readers. It refuses
unverified weights on either path. Independent chat sessions
share parameters and vocabulary while keeping their histories
separate. The benchmark fails if the native route goes unused.

## What was measured

Both native approaches agreed with the frozen Python vote on
all 96 distinct utterances in each of the two opened studies,
for each of the two three-reader panels. Both panels reproduced
the four frozen transcript and history digests, including
pre-correction source probes. Each also passed 34 executable
synthetic messages. Forced failures and split decisions are
separate tests. The live comparison had no retries.

| Four-turn sessions | Earlier median ms | One call median ms | Earlier p95 ms | One call p95 ms |
|---|---:|---:|---:|---:|
| Prior writer | 1.453–1.491 | 0.667–0.669 | 1.573–1.763 | 0.770–0.785 |
| Observer writer | 1.510–1.545 | 0.719–0.727 | 1.573–1.788 | 0.761–0.787 |

The [runner](../../experiments/owner_replay/vote_cost.py)
alternated which implementation ran first over 128 sessions per
writer and three rounds per writer. The word vote's median
improved **52.4–55.1%** and p95 fell in all six comparisons.
The 15% prediction held. On 384 prepared token lists per round
the median for a single decision fell from 0.300–0.313 ms to
0.096–0.103 ms. Calls across the boundary fell from 1,152 to
384 in each run. Timings include full replies for the session
comparison and exclude the first request for percentiles.
Loading and checking both panels together took 387 ms,
excluding sparse feature fitting and Chat setup. Median reset
on the new path still cost 1.95–1.97 ms.

The new factory also reproduced all four public output digests
(1,750 replies), all 16 scripts, the running, pace and recipe
probes and both previous 24-pair cohorts. It made 247 calls,
zero retries. The initial retention comparator also checked
two elapsed timing records. It rejected a rerun. The corrected
projection excludes those timings and tests that changed answer
codes still fail. No retuning or collection of new answers
from the generative reference. This study measures the cost of
preserving the current behavior.

## Reproduce

Use the [observer prerequisites](0113-observer-roles.md) and
[build and qualify the trusted local library](../../experiments/rust_executor/README.md#observer-vote).
Recheck every enabled component after rebuilding the shared
library. The measurements use the project interpreter with one
CPU thread. This experiment requires no online model.

```powershell
cargo test --manifest-path experiments/rust_executor/Cargo.toml --release --locked --offline
& $py -B -m experiments.owner_replay.vote_cost
& $py -B -m unittest tests.test_observer_vote
```
