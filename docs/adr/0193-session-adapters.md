# 0193. Who owns the decision to fall back?

## Registration

The live chat and both HTTP paths run one Rust decision. Python
still decides whether an initial deferral goes to a legacy skill,
whether reset affects that skill, and which API status accompanies
a verified, disputed or missing answer. Migrate these decisions as
one operation. Keep the shared session independent of the network,
Python, the terminal and historical service. Use thin adapters
over it. Retain the existing raw ABI, CLI output, state fingerprints,
errors, served extension, model IDs, cache behavior, all three old
profiles, and local approval and withdrawal.

Predict the same user-visible transcripts and HTTP evidence for
every available history, including errors after twelve deferrals,
through a direct Rust client and both real hosts. Compare the
previous tested binary without retraining or test selection. Require
one real live question, a two-candidate clarification, a valid
choice and the next user turn to reach the library. Test the
initial legacy path, a later defer after a supported observation,
an invalid input and reset. The HTTP profile must never dispatch
an old skill. Preserve the independent grader. Verify Python line
reduction and record runtime and remaining host responsibilities.
This is an adapter migration. No new language competence is predicted.

## Migration and compatibility

The [Rust client](../../experiments/rust_executor/src/adapters.rs)
now calls the same `Session::reply` operation used by the direct
client. It returns an explicit prompt action and renders the
ordinary profile's `x_corollary` extension. An initial deferral
permits the historical prompt handler. A native observation, question
or answer takes ownership of the conversation until reset. A later
deferral stays with that session. An error changes neither owner
nor history. Reset clears both. HTTP has no legacy action. The
server adds just its existing ignored-input and session information
to the extension.

The old `corollary_session_reply_v1` ABI still returns a bare
result. The [delivery ABI](../../experiments/rust_executor/src/session_wire.rs)
adds prompt disposition and the HTTP representation. Both replay
the original user turns. Hosts continue to validate the bridge
schema. They cannot change the conditional conclusion or mint a
receipt. [The Python prompt](../../chat.py) owns terminal input,
the historical skills and process startup. [The service](../../scripts/serve_chat.py)
owns HTTP, OpenAI-compatible request and response envelopes,
assistant-history checks, caching and the three historical profiles.
Python is still required for these two entry points.

A read-only review suggested two malformed packet tests. We
interposed after native return on a reset and changed the decoded
extension before transport validation. A populated receipt and
statuses `waiting` and `refused` passed the preliminary check.
The `conditional` status and an unrelated profile were rejected.
The revised bridge validates the five allowed kind/status pairs
and requires an empty receipt. No fabricated response entered a
real conversation. The unmodified reset passed again after these tests.

## Replay

Concatenate `guarded.json`, `blind.json`, `second.json` and
`third.json` in that order from [live session inputs](../../experiments/live_session).
Use the [existing ungraded runner](../../experiments/live_session_check.py)
in two separately qualified checkouts. Keep the user turns intact
and each conversation separate. Compare stdout from the direct
binary and plain CLI, both endpoint texts, full `x_corollary`
objects including profile session identifiers, the capability
sheet and the model catalog except creation timestamps. Also
send each prefix to both ABI functions. The bare reply and the
delivery's text plus reasoning must match the direct binary.
No test code or key is supplied to the client. This is preservation
on opened inputs, with no new generalization claim.

Hash the 51 nested lists of turns. Each row is the array
`[user, bareReply, visibleCli, promptAction, nativeHttpExtension]`.
Use compact sorted-key Python JSON with ASCII escapes, no trailing
newline, SHA-256. The native extension is the served `x_corollary`
before adding `ignored` and `session`. The action names are
`native`, `legacy` and `reset`. The expected digest is
`51b42e1c92b2f73190e5051cb69bd2b097b98c8334f497d4f2692e5e7f89d843`.


## Result at `8b7e589`

Both the preliminary and stricter builds produced that digest.
The final replay took 117.694 s. All 51 CLI histories and all
325 decisions, texts and extensions per HTTP path matched
`d5fa044`, including every profile session ID. The model and
capability comparisons passed. A separate return-event trace
confirmed 325 native replies and 139 historical calls. The 186
native displays and one shared reset agree directly with Rust.
The other 138 use the legacy answer. The earlier [fresh score](0192-quantity-references.md)
remains 3/35. There is still no correct fresh dispute resolution.

The full-history error and subsequent reset also matched over
both endpoints and the prompt. All 217 regular Rust tests, 11
separate session tests, five existing native approvals and ordinary
qualification passed. The preliminary build passed 388 targeted
Python tests in 209.128 s. After strengthening the packet check,
we requalified, repeated the 325 turns, checked five corrupted
packets and the limit path, and reran the two profile tests in
13.316 s. No claim of full Python discovery on this cut.

For the negative control on a qualified checkout, call
`scripts.ordinary_native._select()` in a disposable process.
Save its `call` attribute. Interpose a function on that instance
which calls the saved function with the unchanged frame, decodes
the first `size` payload bytes as JSON, edits only one `http`
field as above, copies the changed UTF-8 JSON back into `bytes`,
updates `size` and returns the frame. Verify `replay(["reset"])`
raises `RuntimeError` on each, then restore the attribute and
require a valid reset. No change to files or library state.

## Costs and rollback

On this machine repeat the 325 turns with a new `Session` per
history. Use `scripts.ordinary_native.Session.reply` for bridge
cost. For the rendered measurement import `serve_chat` and
`ordinary_native` from `scripts` and call `render_ordinary_turn`
instead. Keep identical text and extension checks. These exclude
sockets, model catalog, Python CLI fallback, server construction
and first use. Per fresh process, warm up once and take the median
of twelve passes. Alternate prior and current processes in order
A B B A A B, then take the median of each three. Working set is
the Windows process peak after the repetitions, including Python.

| Median | Prior | Current |
|---|---:|---:|
| Bridge import and approval | 530 ms | 471 ms |
| Bridge only, all turns | 26.598 ms | 29.689 ms |
| Bridge peak bytes | 53,870,592 | 54,874,112 |
| Renderer import and approval | 611 ms | 765 ms |
| Rendered, all turns | 30.094 ms | 29.991 ms |
| Renderer peak bytes | 63,692,800 | 65,675,264 |

The rendered medians differ by less than process variation.
The bridge alone took longer, and peak memory grew. Live HTTP
p50/p95 was 8.028/30.986 ms for Chat Completions and 13.000/35.017
ms for Responses, including cache effects. The earlier replay was
1.569/27.937 and 1.906/30.852 ms. The final server took 10.710 s
to start. Median whole-history processes were 439 ms for the direct
client and 844 ms for plain chat. No speedup claim. The reason
to keep the change is that another Rust host can now consume the
same decisions without reproducing them. No historical engine
is retired. Rebuild and qualify `d5fa044` for the previous policy,
or disable the ordinary route as in [ADR 0190](0190-live-session.md#replay-and-rollback).
