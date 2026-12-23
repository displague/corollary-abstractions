# Does the same correction work in either order?

The [last comparison](../../docs/adr/0111-quantity-repairs.md)
gave the reference a policy and a single joined prompt. Reuse the
frozen plain session, the fallback without edits, both word edit
readers and the additional endorsement check. The preselected
candidate for this comparison is augmented words. No new fits,
routes, phrase rules, tools or instructions added to the session.

Ask a new writer for 16 stories with two facts, two continuations
and two final questions. One continuation revises a number, the
other mentions that number without changing either fact. Eight edits
refer implicitly to the last speaker's observation and eight explicitly
name an owner. Both statements come from the user. Each person has
one distinct named possession. All three numbers differ. Cross each
continuation with both orders of the same two facts. Ask each
question separately. Use a separate answer key. Do not consult the
key until all systems have finished. Preserve all ambiguous cases.
The test is synthetic and targets this one distinction.

Both systems now receive one user message at a time. They reply
to each and carry their own replies forward. No extra task prompt,
role hints, retries, tool access or test IDs. Use the stock chat
template for Qwen2.5-1.5B-Instruct, greedy decoding, the existing
192-token per-turn cap and one session at a time. Time all four
turns including input preparation and output rendering. Report
setup separately, median and p95 whole-session latency, time per
correct answer, truncations and coverage. Start each session from
scratch. Score only final spoken text, including default answers,
with the same decoder. Require one unsigned decimal integer token
and no other number, allowing prose and final punctuation. Reject
negative, fractional or cut answers. A number mention can still
be misleading. Keep a second, independent assessment of final
replies in context, with system names withheld. Record cases where
the metric disagrees. Do not use an internal proposal or a label
to repair an answer.

Compare changing nothing, always updating the last fact and always
following the most recent mention as controls supplied with fact
boundaries. Keep them outside chat comparisons. A story requires
all eight correct answers. Report also four-answer success within
an order and errors on the untouched party. Predict that reversing
order hurts named corrections less than unnamed ones for Qwen.
Predict zero full stories for the controls and default, fewer than
five for the augmented reader, more correct individual answers
for Qwen and lower warm latency for the candidate. Check the
earlier 1,750-answer and 16-script results for the frozen readers.
These observations do not authorize a replacement.
