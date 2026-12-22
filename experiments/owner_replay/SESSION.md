# Can ordinary chat tell a capacity question from a count?

The offline comparison assumes the question asks for capacity.
That information is unavailable in a general session. Test the
existing `Chat(candidate=...)` hook with no edits to `chat.py`.
This is an offline replacement test. No public flag, external
model call by chat, lasting write or new phrase rule.

## Freeze

A separate writer prepared [12 unstructured histories](conversations.json)
and 24 independent questions at `51a7fc2` before another reader
annotated [values and source positions](answers.json). They were
agents. The annotator reported no ambiguous questions. No human
readability result. The model developer did not inspect these
texts while building the adapter.

| File | SHA-256 after LF normalization |
|---|---|
| conversations | `cf35a0facf1d35e86d1e6165a25e1d915c5bfe2bbe6b109ccf9a01b0da5bef0b` |
| answers | `3bb06271d517404fc9a87b41d81e81e865890beea9e7918d9312f99d102b3769` |

The first four stories state limits. The next four state present
counts. Four freer ones state both. Every pair asks one question
about each quantity, separately after identical user turns. Expect
the capacity-only assumption to cause wrong answers about current
inventory, even when all three readers agree on a single number.
A system that ignores the final question can never complete a
pair. A policy that only returns missing information gets eight
turns and zero pairs.

## Comparisons before replay

* Use the plain offline chat constructor as the control. An
  injected candidate receives only raw turns that actually reach
  it after the existing conversational and expression routes.
  Keep at most seven such messages in the session. Share frozen
  models only. Reset removes the pending interpretation and lines.
* For the first candidate, require all three native joint readers
  to agree on the complete decision and source readings. Use
  an owner token to answer an actual question. For a second
  candidate require all three independent sentence heads to
  identify questions and replies as such. Never supply owners,
  source lines missed by chat, class labels or test IDs.
* Measure the same full prefixes against the separately loaded
  instruction model with a prompt allowing either property. It
  gets the user turns joined by line feeds without chat's
  responses. Count only an exact integer or MISSING. Each chat
  answer needs the right property as well as the right action.
  A capacity answer on a count question is wrong even when the
  number coincides. A generic fallback is an abstention. Charge
  unsupported assertions, incorrect numbers, abstentions and
  missed pairs. Track the exact source used for numeric answers
  separately from the shared action score. Time all chat turns
  including setup replies, and the reference's full-prefix
  request, apart from loading. Report the different protocols.
* Replay all four opened owner populations with actual chat
  histories and both branches after a visible ask. On each
  original turn require a visible matching action. An earlier
  candidate answer on a setup statement fails that history.
  Repeat the prefix before each continuation and verify the
  same question was actually asked. No credit for supplying an
  ask. Check setup replies and count unsupported ones separately.
  Audit reset on each fresh history. These are opened capability
  checks. Keep them out of the new paired denominator.
* Require byte-identical default outputs on all 1,750 public
  questions and the 16 earlier scripts, including known misses.
  A loss of an earlier answer, a false quantity on a new
  conversation, any setup interception, or a failed reset vetoes
  deployment. Keeping every old output is necessary and cannot
  establish general conversation quality.
