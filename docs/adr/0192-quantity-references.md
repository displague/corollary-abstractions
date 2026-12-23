# 0192. When does a repeated unit support an existing calculation?

## Prediction before implementation

The [second test](0191-grounded-followups.md) is open development
data. It exposed two losses. The successful conditional calculation
can disappear when the question repeats the measured unit. Asking
about production also needs a compatible production witness. Retain
the ownership and source checks. Distinguish the reference to an
existing amount from a competing owner, new amount, part or operation.

Extract case and third-person possessive relations on nominal heads
from the pinned EWT training split. Retain the document witnesses,
the question spans, the cited unit and the earlier predicate. Use
these observations as constraints on plausible readings. They do
not establish the identity of an arbitrary pronoun. Make the owner
and full-amount assumption visible. Preserve the inherited question
and current owner independently on a short follow-up. Test changes
of operation, object, person, amount and scope, and remove the
external support. Do not build a list of English phrases. Continue
to use the live user paths, with no role or premise inputs.

Predict at least one new two-question recovery on the opened
parallel histories. Check all 244 earlier turns and protect the
sixteen supported calculations and five withholds. Re-run the live
library, ordinary CLI and both HTTP clients on a separate blind set
created only after the implementation freezes. Seek a correct first
computation and change of owner in a new history. Separate simple
parallel cases from unrestricted dialogue. Report numerical hits,
wrong numbers, deferrals, clarification burden, state changes and
coverage. Credit neither a refusal nor Python for a Rust answer.
Keep a control without the extra evidence. Record any regression.


## Result — one complete new pair, no complete new history

At `c2a77d3`, the first five turns of [fresh history five](../../experiments/live_session/third.json)
worked in ordinary chat and on both HTTP paths.

> Processing 3 bundles yields 12 sheets.
> A stack contains 6 bundles and a pile contains 9 bundles.
> Lina has a stack and Oscar has a pile.
> How many sheets could Lina make from her bundles?
> And Oscar?

The answers were 24 and 36, each explicitly conditional on the
stated assignment and using the entire amount. Oscar's answer cites
the fifth turn for the new target, the fourth for the question
and input reference, and the first three for the conversion and
ownership. Both traces show two plans, one evidence request and one
excluded option. The following dispute failed. No two-way question
arrived, and after the user identified the accurate report the
system asked for assignments again. The other fresh success was
six cups from Nadia's twelve apples. “How about Victor?” failed.

A separate author in the same model family received the problem
families after the code froze. The first six histories specified
parallel labels, amounts, possession and an owner switch, with
possessives requested on some inputs. The last six allowed free
dialogue about changing quantities. The raw replies were sealed
before the [key](../../experiments/live_session/third-key.json)
was opened. Independent grading confirmed each emitted number,
owner and cited span. The final 19 tiles in the loan story assumes
no other losses. Neither reader answered it.

| Input | Correct numbers at c9e94d2 | Correct numbers at c2a77d3 | Required disputes resolved by a two-way question | Visible CLI matches Rust |
|---|---:|---:|---:|---:|
| Demonstrations | 12 | 12 | Three opened choices retained | 65/82 |
| First test, open | 4/32 | 4/32 | 0/3 | 35/80 |
| Second test, open | 0/33 | 4/33 | 0/2 | 43/82 |
| Fresh parallel | 0/19 | 3/19 | 0/1 | 44/44 |
| Fresh unrestricted | 0/16 | 0/16 | 0/1 | 0/37 |

No wrong or extra native numbers, no native fact writes and no
lost calculation on these histories. The new set had 32 unanswered
calculations, two missed disputes, one needless question, one
warranted withholding and 43 unkeyed turns. Always deferring ties
the withholding and misses all 35 calculations. Four recoveries
on opened history are two pairs, 28/70 jars and 36/72 scarves.
The new score of 3/35 includes both fresh strata. There is no evidence here of
unrestricted dialogue competence.


## How to inspect the evidence

Use the [same replay commands](0190-live-session.md#replay-and-rollback)
with `guarded.json`, `blind.json`, `second.json` and `third.json`
individually. [Timings and semantic hashes](../../experiments/live_session/references.json)
include all four groups. The HTTP text, evidence and revision-local
state agreed with Rust on 325/325 turns for each POST path.
Native CLI tracing agreed before fallback on 325, visible replies
on 187. The other 138 went through the historical skill path.
The previous executable matched all three earlier semantic hashes.
The five old pending-dispute fingerprints changed because debug
serialization now includes the optional reference field. Comparing
without the fingerprint showed identical text and evidence there,
and the same subsequent decisions. Do not use a fingerprint as a
portable session or proof.

Across the 81 new turns including deferrals, p50/p95 were
1.416/26.741 ms for Chat Completions and 1.733/22.601 ms for
Responses. Server boot was 9.847 s. Median whole-history process
times were 392.787 ms direct and 711.172 ms through the CLI.
These overlap the test run. They include startup on the two CLI
paths and permit cache hits on HTTP. No speed comparison with a
language model.

The [grammar observations](../../experiments/rust_executor/src/scope_cues.rs)
require eight independent sentences. Learn case markers that share
a nominal head with an adjacent possessive, and third-person
possessive modifiers separately. Both Lina and Oscar cite training
lines 16638 and 21715. They support a candidate attachment. They
cannot independently establish a pronoun's referent. The runtime
still requires a single named subject, supported operation and
the same measured unit. The [controls](../../experiments/rust_executor/tests/session.rs)
mask either dependency relation in memory. The two answers then
disappear. Masking punctuation instead retains both. The explicit
question without a possessive still works in all three conditions.

An intermediate implementation answered from crates even when
asked about pumpkins. It now withholds on that change, an unrelated
owner, an unsupported operation, negation or a partial amount in
the tested questions. Another change initially lost a supported
question ending in an adverb. The earlier transfer test caught it
and passed again after allowing one independently supported adverb.
This remains a narrow, symbolic interpretation with external corpus
evidence and exact arithmetic. No neural update, Ollama, prepared
scenario or phrase list. Rebuild and qualify `c9e94d2` to restore
the previous reader. No profile or checkpoint was retired.
