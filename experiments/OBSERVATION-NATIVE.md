# Observation link costs

## Predictions before timing

Predict identical flags at every position against direct pairwise
comparison and no Python retries on the two opened event writers
or the synthetic cases. Predict that omitting regular and lemma
links changes at least one result per writer. A constant zero
vector must also fail. Inspect repeated and absent links separately.

Time one complete call from lowercase tokens and a boundary through
the list of integer indicators. Include input checks, lexical lookups,
packing, crossing the interface and checking the response. Exclude
tokenization, loading pinned EWT train, model inference and Chat.
Measure library setup separately. Compare the typed [Python set
implementation](observation_native.py) and guarded Rust, rotating
order by input and round, with one initial pass and three warm rounds.
Use both writers separately, then 96-token synthetic inputs with many
different words and with few different words. The initial pass fills
both caches and the later rounds repeat those same texts. These
are paired timing controls, with no held-out accuracy claim.

Expect the initial pass to favor Python. For a useful speed path
require at least 10% lower warm median on **each** writer in **all**
three rounds and exact agreement. Predict this will hold for the two
writers and longer diverse inputs but miss on highly repeated inputs.
Keep the feature opt-in even on success. No whole-session gain follows
from a faster link call.

## Results

The [timed comparison](results/observation_native.json) met the
warm threshold on both writers. The first-pass prediction was
mixed. Python took less **total** time on all four groups, but
Rust had a slight median advantage on the first writer. On the
repeated inputs Rust took **20–22% longer** even when warm.
Keep Python as the default. The measured warm improvement on
opened text is only about 3–4 microseconds per call.

Each cell gives Python / guarded Rust median microseconds.
Each group starts with empty lexical caches. One pass covers 24
pairs. Each warm round traverses those same pairs 16 times, swapping
order by pair, traversal and round. The recorded p95 and totals
are for individual calls and the full round respectively.

| Group | Initial | Warm 1 | Warm 2 | Warm 3 |
| --- | ---: | ---: | ---: | ---: |
| [Writer one](event_blind.json) | 16.45 / 16.05 | 12.0 / 7.9 | 11.1 / 7.2 | 12.0 / 7.9 |
| [Writer two](event_second.json) | 12.95 / 14.6 | 9.5 / 6.8 | 9.5 / 6.7 | 9.35 / 6.6 |
| 96 distinct tokens | 79.7 / 148.05 | 40.3 / 18.0 | 41.0 / 18.6 | 43.9 / 19.8 |
| 96 repeated tokens | 14.75 / 17.5 | 13.9 / 16.7 | 13.4 / 16.3 | 13.3 / 16.1 |

Rust saved 34–35% and 28–29% respectively on the two warm writer
medians. Initial totals were 0.447 / 0.504 ms and 0.348 / 0.431 ms.
Qualification added 0.75–1.04 ms per group after loading the lexicon.
Diverse cases have zero, half or all positions linked by a regular
inflection. Repeated cases cycle through matching punctuation,
different punctuation and a mix of punctuation and irregular verbs.
The synthetic cases deliberately separate a large vocabulary from
a very small one at the same maximum length.

All 4,704 native calls and their Python counterparts exactly
matched the direct pairwise oracle. No native call retried. Each
writer had 24 nonzero vectors, over 676 and 558 positions respectively.
Using literal equality alone changed 22 and 21 vectors. Synthetic
groups each had eight all-zero vectors. This tests implementation
fidelity. It does not establish that a matched spelling resolves
a reference or licenses an answer.

## Contract

Use `python(terms, split, forms)` or call `qualify(library, forms)`
once and use its return value with those same three arguments.
Pass the same unmodified [EWT train dictionary](mention_ewt.py)
for the lifetime of the callable. Supply lowercase ASCII tokens
as a tuple, with nonempty sides and at most 96 positions combined.
Identity includes punctuation. A link also fires when either word
is a [regular variant](participant_lexicon.py) of the other or
both have at least one shared lemma. All duplicate positions
survive. Two regular variants of an unseen stem have no link
solely by sharing that stem.

Python tests sets of spellings and lemmas, caching up to 4,096
individual regular expansions. The [Rust alternative](rust_executor/src/observation.rs)
uses a separate cache of up to 4,096 packed words. Each row gives
the spelling, three regular forms and at most three EWT lemmas
as exact 16-bit labels. Zero pads absent lemmas and unused rows.
Before an input could exceed the limit, the entire label table
and row cache reset together. No text pair or output is cached.
Rust compares rows across the boundary, returns 96 flags with
status and length, and retains no pointers.

Use only a trusted local build. Qualification raises on a missing
library, invalid probes or a changed lexical shape. A different
dictionary, a call error or invalid status, size, range, padding
or one-sided link triggers a Python retry. Inspect `.calls` and
`.fallbacks`. These checks cannot detect every in-range semantic
error or a caller changing the same dictionary in place.
[Synthetic tests](../tests/test_observation_native.py) cover
qualification failures, malformed responses, cache rollover,
duplicates, direction and non-transitive matches.

## Reproduction

Use the pinned UD English EWT train file in the manifest archive
directory. This run used Python 3.13.12 and Rust 1.100.1 on Windows.
The isolated target leaves the default library unchanged. Compare
link digests and coverage. Build hashes and timings may vary.

```powershell
$manifest = "experiments/rust_executor/Cargo.toml"
$target = "experiments/rust_executor/target/observation"
cargo build --manifest-path $manifest --target-dir $target --lib --release --offline --locked
cargo test --manifest-path $manifest --target-dir $target --lib --release --offline --locked observation
python -B experiments/observation_native.py "$target/release/corollary_executor.dll"
python -B -m unittest tests.test_observation_native
```
