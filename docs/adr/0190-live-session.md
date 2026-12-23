# 0190. Follow the evidence from ordinary dialogue to both HTTP paths

## Registration before implementation

Use a bounded two-owner conversion as the first complete operation.
[ADR 0189](0189-ordered-evidence.md) preserved the words and digits.
Start with raw user turns. Keep the original messages, extract source
addresses, preserve competing reports, ask for missing discriminating
evidence, check the links and the reciprocal arithmetic and render
only conditional conclusions. Keep a subsequent question about the
other owner, corrections and temporary changes distinct. Never
silently turn a proposal into an established fact. No phrase rules,
caller-selected scenes or inference-time keys. Leave unrelated
historical capabilities reachable. Preserve all three historical
profiles. Expose a qualified ordinary profile through the existing
OpenAI-compatible server and exercise the real paths over loopback.

Compare one Rust session via direct library, plain `python chat.py`
and both HTTP paths. A native decision must be distinguishable
from a Python fallback. Observe prefix replay, actual state,
turn citations, failure paths, reset and the next consequence.
Test unequal and equal quantities with reversed owners. Test a
genuine conflicting assignment, resolve only the disputed link
from a user clarification and show both readings before that
clarification. Repeat with irrelevant and invalid clarifications.
Probe hypothetical changes followed by a return to the original.
Keep the user's cookie and van examples visible even if they fail.

Predict successful conditional answers and opposite-owner
follow-ups on structurally parallel examples. Expect failures on
unconstrained negation, multi-clause corrections and some word
orders. Avoid credit for two matching refusals. Record unanswered,
spurious and wrong answers separately. An always-defer control
earns no positive credit. Compare the preceding ordinary chat
unchanged and check the protected historical routes. Report all
inputs and costs, including any temporary Python glue. Freeze
implementation before obtaining independent paraphrases. Separate
development and blind responses. Keep the release requirements
and prior research intact.


## Adversarial checks before the first freeze

Both HTTP replies matched the library on all 45 opened turns and
plain chat matched 29. The other 16 used historical Python behavior.
Independent probes also showed why agreement alone fails. An
unresolved single-person amendment left the old answer intact,
an unrelated turn discarded a question, and rejecting the object
or asking about its destruction still yielded a possession result.
Even the broad WordNet possession class includes a rejection sense.

Use the existing pinned Open English WordNet archive for a finer
necessary condition. Test positive ownership and acquisition senses,
containment, production, equivalence and denotation by synset,
with explicit addresses. No new English phrase dispatch. Predict
losses of coverage on synonyms, sense mixtures and unseen verbs.
Require the rejection and destruction examples to lose their numbers
while preserving the opening and swapped examples. Withhold after
unresolved, relevant observations. Preserve an unrelated interruption
of a clarification. Recheck available and absent profiles separately.


## First frozen result — zero of 32 fresh calculations

At `37edd71` the same Rust engine ran in the ordinary CLI and both
live HTTP paths. Its native reader deferred **80 times in 80 turns**
on [twelve independent histories](../../experiments/live_session/blind.json).
It missed every one of 32 warranted calculations and all three
necessary questions. It withheld on both negative controls, tying
always defer. The other 43 turns had no answer key. No conversation
was resolved. The author received the problem family and grading
format after code freeze. The [key](../../experiments/live_session/blind-key.json)
was separate. We inspected it only after the raw output was sealed.
The author is a separate session of the same model family.

[Opened examples](../../experiments/live_session/guarded.json)
gave twelve checked numbers across 82 turns. They included the
owner reversal, response after an intervening unrelated statement,
teaching two labels, and a hypothetical assignment that expired
after one question. Seven clarifications include a repeated request
and checks that withhold a stale reading. There were 41 observations,
21 deferrals and one reset. All tested fact effects were empty.
The [receipts](../../experiments/live_session/first.json) keep the
decision sequence and timings. O, A, C, D and R mean observe, answer,
clarify, defer and reset. Digest the nested arrays of direct replies
including evidence with sorted JSON keys, ASCII escaping and no spaces.

Both endpoints matched every direct reply and evidence record,
including the state fingerprint. A second CLI run with `sys.setprofile`
captured the return events of `ordinary_native.Session.reply` and
`dialogue.Chat.reply`. CLI native evidence matched the direct client
on all 162 turns and stdout matched the uninstrumented CLI. Historical
chat was called on 17 open fallback turns, one reset and all 80 blind
turns. The visible CLI matched Rust on 65/82 open and 0/80 blind.
All 80 blind CLI replies matched the prior checkout `a265d49`.
The 16 opened runner, rest-day, cookie and van turns retained their
prior replies including the missed share and van. No Ollama calls.
This is live transport agreement with severe undercoverage.

Median whole-history process time on blind input was 310 ms for the
direct client and 2,170 ms for plain chat including Python fallback.
The server boot took 7.209 s. Chat Completions and Responses p50/p95
were 0.979/16.034 and 1.133/18.456 ms over loopback using the same
server, alternating in that order. Cache reuse is possible. These
times measure mostly deferrals. No comparison with an LLM follows.

## Replay and rollback

From the root with the pinned EWT training data and Open English
WordNet 2025 archives installed, use the following commands.

```text
cargo build --locked --offline --release --lib --bins --manifest-path experiments/rust_executor/Cargo.toml
python scripts/ordinary_native.py --qualify
cargo test --locked --offline --release --manifest-path experiments/rust_executor/Cargo.toml --test session -- --ignored
python chat.py
python experiments/live_session_check.py experiments/live_session/blind.json local.json
```

[The verifier](../../experiments/live_session_check.py) receives
only messages and starts the actual server on a loopback port. For
manual use run `python scripts/serve_chat.py` and select
`corollary/ordinary` when advertised. See the [wire contract](../SPEC-chat-completions-skin.md).
Use `python scripts/ordinary_native.py --disable` and restart to
withdraw the local route. The other three profiles remain available.
Rebuild the previous checkout and requalify its own optional paths
to roll back the shared library. Do not transfer approvals.

The [Rust session](../../experiments/rust_executor/src/session.rs)
keeps original turns, scoped observations, pending assignments and
user selections. It rechecks supported branches through the lesson
adjudicator including reciprocal arithmetic. Spans use zero-based
turns and half-open scalar offsets. The visible reply counts turns
from one. The [sense checks](../../experiments/rust_executor/src/predicates.rs)
use explicit synsets of [Open English WordNet](https://en-word.net/)
2025, CC BY 4.0, and inflected forms projected locally by the
[bridge](../../scripts/ordinary_native.py). No licensed data is
committed. A sense witness supports a possible conditional reading.
It does not prove the speaker's intention. The projection contains
87,485 rows, 1,716,625 bytes. UTF-8 LF SHA-256 is
`53733cd4b8f09e5dcf9f66cd5cee085d3e0036933ae532483ce43818d8c228db`.

The combined check passed 216 standard Rust tests, all five separately
enabled corpus tests and 388 targeted Python cases including the live
service module. The timed Python run took 145.397 s. No change to
full discovery. Rust owns the reasoning and replay. Python still hosts
the normal prompt, HTTP transport, legacy skills and local qualification.
After the native session accepts a calculation context, reset before
switching back to a legacy skill. The 12-turn limit, single-token
references, rigid links, cautious scope and narrow predicates exclude
ordinary phrasing. The milestone remains open.
