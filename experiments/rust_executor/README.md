# Local Rust executor

The dependency-free library includes [ordinary clients](#ordinary-clients)
for a bounded dialogue from raw user turns. The original arithmetic
interface takes an explicit operation, validated literal values and an
already classified turn. Its caller owns reference resolution, role
selection and authority to assert a fact.
The separate `reader` executable loads three exported models and a
shared vocabulary for a single arithmetic proposal. It is a research
comparison with no access to chat history or saved facts.

## Before measurement

Predict the release build will succeed offline with the installed
Windows Rust toolchain and MSVC build tools. Expect both the Rust and
native C interfaces to reject invalid inputs, including malformed
payloads in non-writing branches. Expect reports and hypotheses to
preserve an empty or populated fact slot. The equivalent typed rules
are in [the AnTT example](../antt/Lib.antt). Agreement on examples
does not establish formal equivalence of the implementations.

For a native loop of 100,000 paired calls, predict under 10 ms per
round after compilation. The 32-step arithmetic cycle sums to 8,448
and repeats 3,125 times. The transition sum should be 983,339, giving
**27,383,339** overall. An executor that always preserves the old fact
would instead give 27,100,000. Compare all five rounds. Include the
integer input construction, calls and checksum in elapsed time and
exclude startup and printing. This measures native loop cost only.

## Build and reproduce

Run in `experiments/rust_executor` from a terminal with Rust and its
native linker. The default Windows output is
`target/release/corollary_executor.dll`.

```text
cargo build --lib --bins --release --locked --offline
cargo test --release --locked --offline
cargo run --example cost --release --locked --offline
cargo fmt --check
cargo clippy --all-targets --release --locked --offline -- -D warnings
```

The final two checks use the optional rustfmt and Clippy components.

## Scalar ABI v1

Every argument and result is a signed 64-bit integer. Validate types
and ranges before converting wider host values to the ABI. The error
sentinel is `i64::MIN`. Literals use the range 0 through 99,999,999
from the [quantity scanner](../quantity_literals.py). A successful
arithmetic result may lie outside the literal range.

| Function | Semantics |
|---|---|
| `corollary_abi()` | Returns 1 |
| `corollary_calculate(op, a, b)` | 0 adds, 1 subtracts b from a, 2 multiplies, 3 divides a by b only when exact and b is nonzero |
| `corollary_transition(tag, old, payload)` | 0 writes an approved assertion, 1 preserves old for a report, 2 preserves old for a hypothesis |

Only the old slot can use −1 to mean empty. Validate all fields even
when a tag would otherwise discard one. The ABI rejects fractional
division. Hosts needing fractional results must preserve that case
explicitly. An unknown tag or operation always produces the sentinel.

## Batch interface

Send `target/release/stream` (`stream.exe` on Windows) one batch on
stdin and close the pipe. Each ASCII row is `op a b tag old payload\n`
using signed decimal i64s, single spaces and LF (126 bytes maximum).
Expect one `result newvalue\n` per row in order, with an independent
error sentinel for each operation. Each row supplies its own old value.
Malformed rows should cause a nonzero exit. Discard partial output on
failure. Output is buffered until the buffer fills or input ends.

## Observations on 2026-12-22

On x86_64-pc-windows-msvc with Visual Studio 2022 Build Tools, rustc
1.100.1 (20ddd0171) and Cargo 1.100.1, the first release build took
511 ms wall time including Cargo startup. Cargo itself reported
0.47 seconds. The resulting DLL occupied 115,712 bytes. This single
observation excludes installation, lockfile creation, test compilation
and example compilation. No dependencies were fetched by Cargo.

All five Rust integration tests passed, including all 4,225 small
division inputs from 0 through 64 on each side. On the 60 fact
updates, indiscriminately keeping the old value fails 17 times and
indiscriminately writing fails 34 times. The release build passed
formatting and Clippy with warnings denied. Those checks used
optional components verified against the installed toolchain manifest.

Before adding a discarded warm-up, the five
[native loop](examples/cost.rs) times were 189,300,
187,200, 191,100, 186,900 and 191,900 ns. All rounds matched the
predicted checksum and ran below 10 ms. The optimized Rust example
links the Rust library directly and passes each input triple through
`black_box`. The optimizer can inline code. A round measures this
specific repeated workload. It does not account for loading the DLL,
marshalling inputs, reading a sentence or invoking a trained reader.

## Run a proposal without Python

See [ADR 0085](../../docs/adr/0085-rust-operations.md) for the frozen
weights and timings. Use a trusted local build and the original
development checkpoints. From the repository root on Windows:

```powershell
cargo build --manifest-path experiments/rust_executor/Cargo.toml --release --locked --offline
$dir = "experiments/rust_executor/target/words"
python experiments/operation_text.py --export $dir
"Each of 5 teams has 7 players. How many players?" | & experiments/rust_executor/target/release/reader.exe --text $dir
```

Only the one-time export needs Torch. The destination must be
new. Keep `vocab.txt` and `words-{11,23,47}.bin` inside the ignored
`target` directory. A new export verifies the weight files against
the recorded SHA-256 digests. The executable checks dimensions,
finite inputs and vocabulary structure. It cannot detect every
same-size edit or reordering. Only load trusted local artifacts.

The process accepts one LF or CRLF terminated ASCII question per
line, with 1,600 characters, 128 tokens and two to ten mentions as
limits. Unsupported inputs return `unsupported`. Each of three votes
has the form `operation left right value`. Operations use ABI numbers,
indices start at zero, and a rejected division has value `invalid`.
A vote is an unverified first calculation. Even identical votes can
all be wrong. Use `python experiments/operation_trial.py --inspect "..."`
for labelled token positions. Raw data never needs to go over a network.

The two-path benchmark `reader WEIGHTS INPUT` instead takes one
48,692-element little-endian float32 parameter array in Torch
parameter order and fixed 2,640-byte rows. Each row holds 128 u32
word IDs, 128 × 4 float32 features, ten i32 positions and ten u32
local addresses. It skips validated padding and emits one ordered
program per row. The [comparison](../operation_native.py) exports
temporary files and deletes them at exit. Thirteen Rust tests cover
the three binaries and library interfaces including the native text
path and malformed input. See the [timings](../results/operation_cost.json)
for the repeat with a discarded warm-up.

## Expressions

From the repository root, build and qualify a **trusted local**
library. Execute these commands only on a checkout and build you
trust. Local SHA-256 receipts detect changes after qualification.

```powershell
cargo build --manifest-path experiments/rust_executor/Cargo.toml --release --locked --offline --lib --bins --examples
python experiments/expression_engine.py --qualify
python chat.py "(12-5)*3" "Why?" "True and not (False or False)"
```

A new process checks the checkout-specific receipt under
`.cache/corollary/expressions` in the user's home directory.
`python experiments/expression_engine.py --disable` removes that
approval. A missing or outdated receipt selects the independent
Python stack implementation at the next start. No toolchain is
needed to use plain chat.

`corollary_expression_v1` takes a C struct by value, a 64-bit
unsigned length followed by 1,024 bytes. The signed 64-bit result
uses MIN, MIN+1 and MIN+2 for unsupported, false and true. Integer
magnitudes cannot exceed 10^15 at any step. Only ASCII input with
at most 256 tokens and 12 digits per literal is accepted. Chat's
length bound is 600. Division must be exact. Boolean `not`, `and`
and `or` cannot mix with integer operators. The `expression` CLI
provides a separate line interface for [parity checks](../expression_parity.py).
See [ADR 0087](../../docs/adr/0087-expressions-and-transfer.md).

## Frozen quantity readers

After the same build, with the three [v0.27 quantity checkpoints](../../docs/CHECKPOINTS-v0.27.0.md)
and CPU Torch in place, run the following from the repository root.

```powershell
python experiments/quantity_native.py --qualify
python chat.py "Each of 5 teams has 7 players. How many players?"
```

The approval is independent of expressions. Requalify both after
rebuilding. `python experiments/quantity_native.py --disable` restores
Python for new sessions. No approval, missing library, different
source or a changed model selects Python. New chat sessions validate
the three loaded tensors and shared vocabulary as one ordered digest.
See [ADR 0089](../../docs/adr/0089-native-quantity.md) for the limits.

`corollary_quantity_v1` takes pointers to two complete, immutable,
aligned C-layout buffers valid for the call. The first holds three
47,913-element float32 parameter arrays in PyTorch order. The second
contains [fixed-size features](src/quantity.rs). It returns a status
and three arrays of 54 scores by value. Errors and close decisions
go back through the original readers. The Python caller retains all
buffers. No process, disk access or session state lives in this kernel.

## External participant readers

With the [external readers, lesson files and local dictionary](../../docs/adr/0093-native-people.md)
installed, run `python experiments/participant_native.py --qualify`
on a trusted release build. Then `python chat.py --participants --compare`
can use `corollary_participants_v1`. A single call takes three aligned
weight rows and one 40 × 17 byte input. The output contains a status
and three sets of 241 float scores. Python retains the lexical lookup,
vote, memory and explanation. Run
`python experiments/participant_native.py --disable` to return to
PyTorch in new sessions. Ordinary chat does not load this reader.
Requalify each enabled component after rebuilding the shared library.

## Additional research readers

Use the [separate reader checkpoints](../../docs/READER-STATUS.md)
with a trusted release build. These commands leave ordinary chat
unchanged. Choice approval is per checkout. Question-order,
property and stance qualification live within the current process.

```powershell
python -m experiments.owner_choice.native --qualify
python -m experiments.owner_replay.scope_native
python experiments/address_native.py --qualify
python -m experiments.owner_replay.stance_compare
```

The [stance comparison](../../docs/adr/0105-endorsement.md) tests
the shared recurrent layer with 48 hidden units per direction.
The existing [choice](../../docs/adr/0095-reading-the-owner.md)
and quantity readers use 24. Python retains tokenization, scoring
policy, state and fallback. The research comparison validates
inputs and checks the native output before using the decision.
Disable the persistent choice approval with
`python -m experiments.owner_choice.native --disable`.

## Observer vote

For the six [observer fits](../../docs/adr/0113-observer-roles.md),
`corollary_choice_vote_v1` takes three consecutive arrays of 9,545
float32 weights and a single 96-byte choice input. The result is
a C structure with a signed 32-bit status and five bytes for
the intent and four token indices, 12 bytes including padding.
Only zero status permits reading the choices. Index zero is an
absent role. A split returns 255 for that field. Python keeps
tokenization, vocabulary lookup, source selection and history.
The [comparison](../../docs/adr/0115-native-vote.md) checks the
panels against Python and two frozen conversation sets.

The same ABI now [ends the forward pass early](../../docs/adr/0118-forward-padding.md)
after the last active position. The backward pass still accounts
for all 32 positions. It can [reuse the exact state](../../docs/adr/0123-reverse-states.md)
after a previously computed number of padding rows in the same fit.
Dropping their contribution would change the reader.
The judgment studies use this interface with independent weights.

Rebuild the trusted local library, requalify enabled components
including choice, then run the following in the project environment.

```powershell
python -B -m experiments.owner_replay.vote_cost
python -B -m unittest tests.test_observer_vote
```

The experimental `observer_vote.Factory` chooses Python when
the native path is absent or fails validation. The cost study
requires actual native execution. Neither changes ordinary Chat.

## Use the decision library directly

Add `corollary_executor` as a local Cargo path dependency pointing
to this directory. There are no third-party crates. The [v1
interface](src/v1.rs) works in a Rust process without Python or a
chat server. Run the following from the repository root.

```powershell
cargo test --manifest-path experiments/rust_executor/Cargo.toml --locked --offline --release --test lessons --test retention --test authority --test frontier_budget
```

[Lessons](tests/lessons.rs) starts from text and checks the
conditional conclusion, citations and prior state. [Retention](tests/retention.rs)
exercises six, four and shared historical proposals.
[Authority](tests/authority.rs) and [budget](tests/frontier_budget.rs)
use structured evidence supplied by a validator. The latter
two do not infer report scope from text. See [ADR 0181](../../docs/adr/0181-shared-kernel.md)
and [ADR 0182](../../docs/adr/0182-report-frontier.md) for the trust
boundary and rollback. Requalify enabled components after rebuilding
the DLL. No default activation follows from linking the library.

The [agenda](../../docs/adr/0185-scope-agenda.md) ranks conflicting
readings and retains citations for the decision library. Its
[client tests](tests/agenda.rs) use externally verified evidence.
The [ranking trial](tests/priority_receipts.rs) tests how much a
learned reader loses before verification. [Nearest rendering](../../docs/adr/0186-exact-retrieval.md)
returns a source index and exact Unicode edit distance. These are
independent library calls, with no authority to update a session.
Run the full locked Cargo test command without test filters to
include the new controls.

## Ordinary clients

The live Rust [session](src/session.rs) accepts raw user turns.
Use [the local build and qualification steps](../../docs/adr/0190-live-session.md#replay-and-rollback)
from the repository root. Give the direct `ordinary` binary one
line per message. For the normal interactive prompt run `python chat.py`.
The server advertises `corollary/ordinary` when qualified.

Embed `corollary_executor::v1::adapters::Client` in another host
that already has the pinned resources and predicates. The session
needs no HTTP service, Torch, Ollama or Python. The corpus and
lexicon still need to be installed. For each `turn(text)` inspect
`reply()`. Use `http_extension()` for the ordinary profile and
`prompt()` to select the interactive display. Only `Prompt::Legacy`
can send an ordinary request to historical skills. `ResetBoth`
also clears historical conversation state. A failed turn returns
an error without changing either decision. A limit error needs
an explicit reset. The ordinary HTTP profile always displays the
native text. Python still handles the terminal and the historical
HTTP server, including input validation and prefix replay.

[Coverage and limitations](../../docs/adr/0192-quantity-references.md)
apply to this operation. See [adapter verification](../../docs/adr/0193-session-adapters.md).
