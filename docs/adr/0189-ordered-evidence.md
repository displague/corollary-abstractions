# 0189. One addressable view of words and external evidence

## Before the client and worker comparison

[The twelve reversals](0185-scope-agenda.md) need ordered tokens
and exact digit strings. Move the existing Rust grammar, scope
cues and unit lexicon with their tests from the lesson executable
to the versioned library. Keep one implementation for each. Expose
a reusable ordered record of original tokens, repeated spelling
addresses across turns and external evidence from a pinned source.
Preserve case, punctuation gaps and leading zeros in the source.
Never conclude that spelling equality proves entity identity.
A dictionary witness is not an assertion about a new conversation.

Predict no change in any of the 210 existing tests or in the prior
lesson worker's decisions and citations. Compare all ten relevant
live diagnostic outputs from the first lessons through the two-report
panel using the same files. Preserve abstentions, elapsed time
separate from results and a no-library rollback. Reject a bad
corpus pin. Require real source-line witnesses for a common word,
no invented entries for a new term, and exact source recovery for
Unicode and digit spans. Test changed identity links when a name
is replaced, earlier address stability after an append and no
inheritance across a new history.

Test the twelve opened contrasts from text. Compare spelling bags,
order with numbers masked and order with literal numeric tokens.
Expect six and twelve distinctions respectively for the ordered
views. These are representation checks. No interpretation accuracy
is inferred. Keep ordinary chat eligibility unchanged.

## Additional falsification before the newline control

The first extraction matched the nine Rust-backed semantic hashes.
Inspection then found that the cue reader splits dependency blocks
at literal LF LF but increments the other cursor using `lines()`.
Predict that the same eight synthetic sentences repinned with CRLF
will lose their singular determiner witness. A spare blank line
should also expose the cursor mismatch. Require both to preserve
head positions at their true source lines. Keep rejecting any
change against the original byte pin and repeat worker parity.

Two more adversarial checks follow from review. Expect a separator
made of spaces and a tab to let a final singular head overwrite
eight plural ones, falsely supporting a determiner. Expect an
uppercase dotted I in a plural to lose its corpus match on a
second alphabetic check after lowercasing. Require no false witness
and a recovered exact plural without accepting malformed raw forms.


## Result

The [client tests](../../experiments/rust_executor/tests/language.rs)
distinguished 0/12 with per-report word bags, 6/12 in order with
digit tokens masked and 12/12 with original digits. This measures
available information. A reader that always abstains could expose
those same distinctions. The tests never use a decision key.

[Transcript and Resources](../../experiments/rust_executor/src/language.rs)
are public through `corollary_executor::v1::language`. A repeated
spelling refers back to its first occurrence, with a separate
address for each mention. A new transcript has no prior index.
Token addresses count Unicode scalar values within a turn.
A spelling index cannot settle two people with the same name.

The CRLF test lost the witness at line 4 before repair. The
whitespace separator test manufactured a singular cue and the
dotted I case lost eight independent witnesses. We reproduced
all three failures. Both passes now use the same boundary test,
and lexicon lookup accepts the expansion of a word validated
before lowercasing. The spare blank line is also covered after
repair. The first failing assertion prevented an isolated
before-measurement of that case. Changing bytes with the old pin
remains an error. All 216 release-mode Rust tests passed in
8.398 s after a separate 6.582 s library and binary build.


## External usage and cost

From the repository root verify the EWT training file against
[the recorded SHA-256](../../experiments/rust_executor/src/grammar.rs)
before using its non-cryptographic byte check. No corpus is shipped.
An independent optimized Rust client used these inputs.

```rust
use corollary_executor::v1::{grammar::EWT_TRAIN_PIN, language::{Resources, Transcript}};
let text = std::fs::read_to_string(EWT_TRAIN_PIN.source).unwrap();
let resources = Resources::from_pinned_conllu(EWT_TRAIN_PIN, &text).unwrap();
let turns = ["I have a glippet.", "The glippet has 007 boxes.", "What if I add one box?"];
let history = Transcript::new(&turns);
let boxes = history.occurrences("boxes").next().unwrap();
let lookup = resources.units(boxes, &["box"]);
assert_eq!(lookup.proposals[lookup.selected.unwrap()].exact.len(), 3);
```

On this host loading the 15,040,965 bytes and building the indexes
took 297.147 ms for 14,781 keys in 12,544 sentences. The client
checked the three document witnesses for boxes against the source.
It recovered a caution cue for “if” on line 154, found two mentions
of “glippet” and retrieved no tags for that spelling or “007”.
Rebuilding this transcript, looking up usage and getting each
spelling ID took 4.414 µs on average over 10,000 iterations.
This excludes plural lookup, model inference, adjudication and I/O.

## Same decisions after extraction

The [worker](../../experiments/rust_executor/src/bin/lesson_reasoning.rs)
imports the three modules from the library. Test with
`cargo test --release --offline --locked` from the crate and
[replay](../CAPABILITIES.md#replay) from the repository root.
For this differential, redirect just the executable passed to
`native_measurement.execute` to the new release build, preserving
the wire, arguments and working directory. Compare every semantic
digest with the prior live result. From decisions through report
pairs, all nine matched across 119 launches in ten modes and
3,770 output records. Total wall time was 78.058 s, of which
52.082 s were worker calls, with peak reported working set
56,979,456 bytes. The tenth diagnostic, the 22-profile lesson
comparison, does not call this executable and matched separately
in [ADR 0188](0188-qualification-bridges.md).

Rebuild at `b796006` to restore the binary-local modules. No
default route changed. Carry these observations into a session
that can use the same evidence for CLI and HTTP decisions.
