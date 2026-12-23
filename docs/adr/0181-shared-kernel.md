# 0181. Expose the decision kernel independently of chat

## Before implementation

Both historical and lesson workers compile a private copy of
[adjudication](../../experiments/rust_executor/src/adjudication.rs).
Use one versioned library path for their actual decisions and
for conditional arithmetic and fact transitions. Keep the workers'
transport, historical proposals and user-visible selection unchanged.
Preserve all existing tests, but count identical executions once.
An external Rust caller should exercise the same operations with
no chat process, model or corpus. Recheck the lesson transport,
archived controls, proof correspondence and the prior C interface.

The prior independent audit of the [six frozen proposal streams](0169-historical-agreement.md)
is open evidence. Reproduce it before interpreting a reduction.
Among all 63 nonempty subsets we expect the unique smallest one
preserving all response-hash and typed-value fields per question
to retain v0.28, composed, Words and Open quorum. Expect both
agreement controls unchanged, but multiplicity of nonmissing
proposals changed on 1,358 of 1,750 questions. Check the LF pin
and all rows. Compare keeping six identities while sharing equal
entries with dropping two sources. Keep answer keys outside this
audit. This cannot establish a live speedup or eligibility. Keep
Open isolated. No reader is retired by this experiment.

The next client will use [competing source reports](0180-source-pairs.md).
Require distinct source addresses even on equal totals. A missing
premise or exhausted budget must never refute a queued alternative.
Require explicit evidence of elimination and verify the surviving
assignment and next turn. Separate structured input from any claim
to recognize which wording asserts a correction.

## Result at c66635f

Both [workers](../../experiments/rust_executor/src/bin) now import
`corollary_executor::v1` from the same library. An [external Rust
client](../../experiments/rust_executor/tests/lessons.rs) prepares a
lesson from raw messages, inspects two possible plans, stops with
zero requests and resolves Bob's 36 cups and Alice's 24 with one
request. Ordered alignment also succeeds. The client checks the
cited quantities, both equations and unchanged prior state. A
missing definition and a stale span fail closed. No Python, Torch,
Ollama or server is needed for this example.

Use `cargo test --locked --offline --release --manifest-path
experiments/rust_executor/Cargo.toml`. The versioned
[interface](../../experiments/rust_executor/src/v1.rs) covers the
bounded lesson reader, proposal pool, generic adjudicator, positive
exact ratios, unit conversions and single-fact transitions. Spans are
half-open Unicode scalar offsets with zero-based message indices.
`Prepared::parse` applies the bounded extractor. `Prepared::new`
expects caller-supplied semantic roles and is not a remote trust
boundary. Require input limits there. Generic `decide` and `bounded`
trust the caller's revision evidence. Supply explicit validation
to `bounded_with_evidence` when checking actual citations. Keep the
[proof limits](../../experiments/lesson_proof/README.md) in view.
The C ABI is unchanged. Requalify local builds after rebuilding.
Rebuild `0e7bf39` in isolation to restore the binary-local version.

[The Rust comparison](../../experiments/rust_executor/tests/retention.rs)
checked all 63 subsets. Only masks 51, 55, 59 and 63 in the
[fixed order](0169-historical-agreement.md) preserve all fields.
The same four preserve the typed set including absence and the
available-value control. Eleven masks preserve the stricter
all-present control alone. Both predictions held. Unique full
response fields by reader were 366, 793, 0, 0, 8 and 199.
Unique supplied typed values were 34, 343, 0, 0, 8 and 193.
An option can be uniquely wrong.

The six, four and shared representations gave identical available
decisions on every row through the same Rust adjudicator. Sharing
kept six provenance slots including refusals and reconstructed
every original field. Dropping two lost their identities and changed
nonmissing counts on 1,358 rows. This is replay of recorded fields.
Live intermediate roles, startup, speed and unseen conversations
remain unmeasured for the reduced assembly. Keep all six frozen.
The Rust test compares canonical typed tokens. Independent replay
checks the LF digest and grammar, including on CRLF checkouts.

The merged checkout before extraction passed 204 Rust executions.
Of 224 focused Python tests, 214 passed and ten skipped in 254 s
with no installed models. This included the historical retraction
tests, which still report the failed closure-size threshold.
Lean and AnTT accepted the intended contracts and rejected the
deliberate corruptions. The extraction moved 53 unique tests into
the library, removed 26 duplicate executions and added three direct
client tests. All 181 passed across the crate and client runs.
After installing the local research inputs, all 195 focused Python
checks outside the retraction module passed in 33.65 s. Ordinary
chat still returned 60 miles for three days, reset and explained
`(12-5)*3` as 21. This is focused evidence, separate from release
discovery. See [cost and migration](../CONSOLIDATION.md).

The live forward `python -B evaluate.py --json` with the
`c66635f` sources, verified local input copies and fresh native
qualifications took 599.478 s including process startup on the
shared Windows host. All thirteen semantic digests matched
the saved results and the earlier [reverse replay](0180-source-pairs.md#independent-replay).
This includes the original 22 profiles and both historical and
lesson decisions. No accelerated release gate or score gain follows.
