# 0084 — What does a standalone proof check cost?

## Before measurement

Keep the pinned AnTT proof assistant separate from the Rattle
compiler. Use the [upstream tree](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt)
and its own locked dependencies. Record setup, release build,
first check with a fresh cache, repeat check, and a second
slow-kernel recheck of the emitted terms separately.

Test [the Lean pilot](../../experiments/DistributivityTransfer.lean)
at the level of pointwise distributivity. Use an explicitly typed
mapping. Check a successful transfer and deliberately swap an
operand in the proposed result. An always-accept control would
miss this corruption. An always-reject control would fail the
unaltered theorem. No claim of general translation or formal
equivalence between foundations follows from these checks.

Expect the toolchain build to take more than five minutes.
Expect each standalone check under 60 seconds once built,
an accepted positive case and a rejected negative case.
Repeat checks use a trusted local cache. A fresh, separately
checked proof is stronger evidence. No release gate, corpus
status change or runtime integration follows from this pilot.

While compiling and before the first proof run, also predict the
same type mismatch when reusing a previously successful cache after
changing just one operand. No cached success should survive that edit.
Repeat with five separate project directories. Compare the printed
theorems and summarize median wall times, including process startup.

A second experiment, also registered during compilation, models
one fact slot and three already classified kinds of utterance.
Predict a checked no-write result for a report and a hypothesis.
An assertion should install its payload for every previous value.
Changing the report branch to write its payload should give a
type mismatch both with the previous cache and a fresh one.

## What this tests

For each element `x`, map the three logical operands to membership
of `x` in sets A, B and C. AnTT represents predicates here as
functions returning `HProp`, a type together with evidence that its
elements agree. Use a product for conjunction and a propositionally
truncated sum for disjunction. [Lib.antt](../../experiments/antt/Lib.antt)
provides the two implications, applies them pointwise, and uses
propositional extensionality to give a path between the predicates.

The invalid target replaces A ∩ C with B ∩ C. On a singleton, make
A and C full and B empty. The original left side contains the sole
element, while the changed right side has no members. The checked
counterexample matters independently of whether a checker rejects
an attempt to reuse the old proof. A failed proof alone cannot
establish that the altered statement is false.

The separate `Turn Speaker Fact` type carries an assertion, a
report with an identified speaker, or a hypothesis. If the current
capacity is five, a report of eight and a hypothetical eight must
both preserve five. A direct assertion of eight must install eight.
The proof covers arbitrary speakers, payloads and previous values.
The tag is supplied. Deciding how a sentence should be tagged,
whether to accept a speaker's authority, and keeping other state
intact are outside this policy. A wrong tag can produce a wrong
answer even when every guarantee in this example holds.

## Results on 2026-12-22

The predictions held. On Ubuntu 24.04 under WSL2, x86-64 with
about 15.3 GiB of RAM, the first optimized AnTT build took about
ten minutes. Cargo reported 10 min 13 s. GNU time reported
595.08 s and 6,227,292 KiB maximum resident set size. The clocks
differed, so treat this as a rough single observation. The memory
figure is a process maximum, not the combined peak of all jobs.
Neither figure includes the temporary Rust installation or fetching
the checkout and dependencies. We did not time the entire setup.

With **the same prebuilt binaries** the [retained run](../../experiments/antt/results.json)
used five fresh temporary project directories. Each invocation
includes process startup and captures its output. Fresh means an
empty AnTT cache, without flushing OS filesystem caches.

| Operation | Median wall time | Outcome in five trials |
|---|---:|---|
| Check from source with a fresh cache | 83.49 ms | 5 accepted |
| Recheck the resulting core terms with the slow kernel | 16.95 ms | 5 passed |
| Repeat unchanged with the cache | 14.18 ms | 5 accepted from cache |
| Wrong set pairing, fresh / reused cache | 83.48 / 23.03 ms | 5 / 5 rejected in `pointwise` |
| Reporting writes a fact, fresh / reused cache | 83.74 / 22.32 ms | 5 / 5 rejected in `reportKeeps` |

AnTT admitted 13 declarations in our module. The second kernel
checked 396 items from six modules. The seven displayed statements
listed no axioms or native extensions. The first attempt to compare
the printed output failed because it included random directory names.
After replacing the temporary project path with `<work>`, all five
digests agreed. Read the statements in the JSON or use `--show`
to inspect their dependencies. It remains a human responsibility
to decide whether they state the desired result.

The repeat check explicitly reported that it skipped unchanged
kernel items. Reuse compiler binaries across runs. For this small
pilot the stronger fresh check plus slow recheck cost about
0.1 seconds. This does not measure production inference, Rattle's
bootstrap, the full Corollary suite, or release-to-publication time.

## Reproduce

Use a clean trusted checkout on x86-64 Linux, following the
[AnTT instructions](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/README.md#getting-started).
With Git, rustup, a C compiler and Python 3, run these commands
from Corollary's root. Use a Linux filesystem for the temporary
checkout. No Rattle compiler, Bazel, Mathlib or model is needed.

```bash
set -e
work=$(mktemp -d)
pin=3237c1496bb7566637d2bacf51c67d8c984d4e56
(
  git init -q "$work/upstream"
  cd "$work/upstream"
  git remote add origin https://github.com/anthropics/rattle.git
  git sparse-checkout init --cone
  git sparse-checkout set antt
  git -c protocol.version=2 fetch --filter=blob:none --depth=1 --no-tags origin "$pin"
  git checkout --quiet --detach FETCH_HEAD
  test "$(git rev-parse HEAD)" = "$pin"
)
root="$work/upstream/antt"
(
  cd "$root"
  cargo fetch --locked --target x86_64-unknown-linux-gnu
  cargo build --offline --locked --release -j 6 -p antt -p antt-core
)
python3 experiments/antt/check.py "$root" --show --output "$work/replay.json"
```

Setup used rustup 1.29.4 with the pinned `nightly-2026-08-15`
toolchain (rustc 1.99.0-nightly d453bdd8f), GCC 13.3, Python
3.12.3 and the upstream release profile with overflow checks.
Building needs Cargo. Replaying the last command only needs Python,
Git, the built executables, and the trusted sparse source checkout.

The [driver](../../experiments/antt/check.py) uses the standard
library in the pinned checkout. Run it against trusted inputs only.
The revision and binary digests record provenance. They cannot
establish that an existing executable was built from those sources.
The [second checker](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/antt/docs/core-checker.md)
rechecks core terms without the elaborator. The kernels have shared
assumptions and related implementations. Inspect the elaborated
statements against the intended mapping. This experiment grants no
proof status to a Python implementation or natural language proposal.
