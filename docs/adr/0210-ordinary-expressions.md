# 0210. Carry exact standalone expressions through the shared session

## Registered alongside [0209](0209-learned-bindings.md)

Independent replay at `f6b2ebd` found that the prompt relies entirely
on fallback for the 500 public formal answers. The ordinary Rust
session and both HTTP surfaces defer. Keep this comparison separate
from language grounding. Use the existing Rust expression operation
in the ordinary decision, insist on complete syntax and verified
execution, and preserve source and follow-up evidence. No recognition
by corpus identity or conversion of arbitrary prose into expressions.

Predict 500/500 formal at all four surfaces after integration,
without losing any previously correct prompt results. Test all
1,750 standalone inputs with fresh sessions, including the two
actual HTTP endpoints. Compare route, status, evidence, state,
answers, abstentions, costs and invalid-expression behavior.
Retain the established profiles and the independent grader.
The learned reader has a separate registered challenge.


## Decision and actual surfaces

Share the complete-input evaluator. It checks syntax to exhaustion
and bounded integer operations under the mathematics specialist,
with the source turn, span, type, result and evaluation count in
`evidence.expression`. Boolean results remain booleans. The 600
character, no-control-character and 12-turn session bounds remain
in force even though the standalone evaluator can take longer
input. Bare unprompted values remain available for choices.
An exact question may be followed by the existing explanation
commands. Reset or another subject ends this explanation.
Suspend abbreviated dispute choices and expire hypothetical
and one-turn actions. Preserve checked relations and observations.
No calculation is a new claim of ownership.

| Pinned standalone tasks | Ordinary Rust, each HTTP endpoint before → after | Prompt before → after |
|---|---:|---:|
| Arithmetic | 0 → 250 correct | 250 → 250 |
| Boolean | 0 → 250 correct | 250 → 250 |
| SVAMP | 1,000 → 1,000 deferred | 7 right, 24 wrong, 969 unscored unchanged |
| Object counting | 250 → 250 deferred | 250 unscored unchanged |

Full comparison from `f6b2ebd` to `55d14c3`. The live
[public regression](../../experiments/live_session_check.py)
took 31.11 s on the latter. Run `python experiments/live_session_check.py
--public <private-output.json>` from the qualified root. It starts a
loopback server, sends the same natural requests to Chat Completions
and Responses, compares the direct native session and exercises
unflagged `chat.py` with explicit resets. Uses local pinned files
only. The CLI retains a different fallback on deferral. The
command fails on transport or formal failure. Separately check
the [saved per-row grades and hashes](../../experiments/live_session/grounding_live.json)
under `public` for changes in language outcomes.

The independent baseline had 1,750 legacy decisions. On the
candidate an additional unflagged in-process prompt trace captured
the delivery return and actual text. It matched all 1,750 replies
from the previous prompt individually. Its native evidence
digests matched both real HTTP endpoints. There were 500 exact
operations on the **native** prompt path and 1,250 legacy
decisions, all on language tasks. No writes or non-200 replies.
P50 in ms for arithmetic and Boolean respectively was 0.042 / 0.040
at the native bridge, 0.904 / 0.892 at Chat Completions and 0.906 /
0.916 at Responses. HTTP p95 ranged from 17.14 to 23.66 ms under
concurrent load. These are warm requests without startup.
No gain over the earlier working prompt is claimed on this set.
Experimental compositions and post-hoc agreements do not count
as product results.

Manual live histories included calculation recall, an expired name
confirmation, walking at 50 miles per day for 50 days across an
unrelated subtraction and explanation, Boolean and arithmetic
explanations with reset, malformed input, and a suspended choice
between equal-sized batches. The prompt recalled the expression
and recovered 2,500 miles via the legacy host. The arithmetic and
choice checks exercised the shared session. Direct Rust and both
HTTP responses agreed throughout, including on deferrals.

Two of 388 native-enabled Python checks at `79a5cc2` failed
because extracting helper methods changed the sealed historical
`dialogue.py`. Restored the exact source, kept interruption and
recall in the thin host, and added the frozen file to ordinary
qualification. No seal change. Requalified, repeated the public
and retained tests, and got all 388 passes. The 2,054 protected
prompt records are byte-identical, as is the separate 318-vote
correction trace. The three prior API profiles remain separate.
Historical tag, corrected-request trials, receipts and release
requirements are unchanged. Rebuild `f6b2ebd` with its pinned
projection and requalify for rollback.
