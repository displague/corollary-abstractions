# 0169. Do six historical readers agree for a good reason?

## Registered comparisons

The [v0.28 and composed replay](0167-prior-contender.md) preserved
the earlier application. A separate retrospective read found four
intermediate assemblies with 161 hits beyond those endpoints.
Our four replays reproduced the pinned reply and grade digests.
Their public outputs are open. The union uses the answers. It
cannot choose a response. No trained model, default or release
change follows from this diagnostic.

Before running the shared Rust replay, record every typed output or
absence, source digest and old reply digest. Retain all six for each
row. Require identical source order and reproduce every original
outcome. The reader never gets an outcome or the corpus name.
Check all rows, including absent proposals. Treat related readings
as one family. A variant that changes a gate is not an independent
witness. Do not count equal values as equal derivations.

Test two cheap *answer-level controls*, neither verified. Take a
common typed value if all nonempty proposals agree. Separately
require all six to answer with that value. An empty pool withholds.
Run the former through shared reconsideration with no independent
source of new evidence. Expect no changes in value, a refusal on
disagreement, all 500 formal questions preserved, and wrong
language results even on the six-way agreement set. Measure paired
wins and losses against both endpoints. Grade using the original
typed values and the common frozen evaluator. Include naive
fallbacks from v0.28 and scope on missing composed replies as
open arithmetic controls. Keep safety and coverage separate.

Neither missing context nor a rejected answer establishes an
alternative. This first bridge has already lost hypotheses
suppressed within each assembly. Measure this loss separately
before considering any deployment. The next test needs the
actual proposal *before* action selection and independent
source checks on new conversations.

### Results on the four already-opened tasks

[Agreement and transition receipt](../../experiments/results/historical_agreement.json) ·
[Unlabelled proposals](../../experiments/results/historical_proposals.tsv)

| Configuration | Correct | Wrong | Unscored | Hits beyond both endpoints |
|---|---:|---:|---:|---:|
| Earlier experimental v0.28 | 718 | 130 | 902 | — |
| Composed | 828 | 384 | 538 | — |
| Scope quorum | 847 | 358 | 545 | 89 |
| Ordered request | 851 | 427 | 472 | 105 |
| Words | 855 | 441 | 454 | 107 |
| Open quorum, unsafe | 919 | 521 | 310 | 134 |

[The typed variants](0135-typed-requests.md) and
[ordered requests](0141-current-requests.md) reproduced all 16 original
reply and grade streams. Each endpoint passed its own archived
checks. All six preserved 500/500 formal items. The upper bound
obtained by consulting the answers rises from 876 to 1,037.
Among 161 newly covered rows, 76 are common to all four related
variants. Nine wins are unique to v0.28 and 67 to composed.
Scope gains 125 and loses 106 against composed. Its aggregate
advantage conceals a one-hit loss on SVAMP and 52 count errors
against 16. Withheld configurations remain reproducible.
None gains eligibility from this replay.

| Output control, language only | Correct | Wrong | Unscored |
|---|---:|---:|---:|
| All available values agree, even one | 370 | 429 | 451 |
| Same proposals with review | 370 | 429 | 451 |
| All six answer and agree | 164 | 10 | 1,076 |
| Composed then earlier on missing | 360 | 428 | 462 |
| Composed then scope on missing | 407 | 558 | 285 |

All predictions held. On 347 disputes Rust requested new evidence
and received none. Another 104 inputs had no value. Of 1,299
agreements including singletons, 429 were wrong. Even unanimous
six-way agreement missed 10 of 174 language answers. On the 392
language items both composed and the available-value control
scored, each made 136 errors. They agree by construction.
Switching to this control gains 114 hits but loses 72.
Falling back to scope recovers 79 with 174 extra errors.
The archived Qwen prompt had 358 language hits. These post-hoc
output combinations cannot support a win, a safe confidence
threshold or an improved ability to bind roles.

### Replay and cost

The proposal file uses one lowercase hex SHA-256 of the UTF-8
question and six tab-separated fields in table order per row.
Each has the response SHA-256, a colon and either a canonical
rational prefixed with `n`, a Boolean prefixed with `b` or `-`.
Hash the ASCII file with LF newlines. The whole-file pin is
`259feea47c6fc2ad0653ad2c8e9c77a175903f81a4b5cd4db26d0dfb711ab28c`.
The independent replay verifies raw source order, original grades,
the complete set of distinct values and family counts. Each
decision records the number present, distinct values, independent
families, three zero-based representative indexes or absences
and the reason for stopping. An index identifies an equivalent
value. It conveys no priority among the original explanations.

Fresh endpoint and intermediate production together took 30.55 s,
including historical controls. Rust replay of all 1,750 rows cost
78.4 and 15.6 ms including startup and transport forward and in
reverse. Median/p95 processing within the worker was 2.1/2.9 and
2.0/2.6 microseconds per row, peak working sets about 5.1 MiB.
These costs exclude reading English, training, generating the
proposals and grading. The two orders matched. Concurrent work
and process startup make the wall samples noisy.

Use the [v0.28 prerequisites](0167-prior-contender.md), the
[lesson workers](0168-disputed-bindings.md) and `cargo build
--manifest-path experiments/rust_executor/Cargo.toml --release
--locked --offline --bin historical_agreement`. The main
`python -B evaluate.py --json` includes `historical_agreement`.
Its `history` contains the four reproductions, masks and per-task
paired codes. `--reverse` preserves fixed public order for the
archived hashes, with the Rust control always run in both orders.
`python -B -S evaluate.py --saved` verifies the recorded evidence
without model libraries. Rollback leaves the prior references
runnable independently. No production import or new chat path.
