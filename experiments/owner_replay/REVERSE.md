# Reuse the state after reverse padding

Before implementing or timing the change, compare the release build
at `43cc5bb` with one that reuses the backward GRU state reached
after exactly the required number of padding steps. A padding row
always has ID zero and both flags clear, but its embedding and the
recurrent biases can be nonzero. Starting at the first word with
a zero state would change the model.

On one CPU thread, time two consecutive qualified three-seed votes
on the same already tokenized utterance. Include each panel's own
encoding, native call, validation, decoding and any Python retries.
Use already opened material. Alternate build order in paired trials,
record the cold pair separately and report warm median and p95.
Predict at least 10% lower warm median for the pair. This measures
reader cost only. It cannot establish a gain in Chat accuracy or
end-to-end speed.

Require bit-identical raw Rust scores, masks and statuses, the same
votes and retries, and the existing PyTorch checks. Test all active
lengths from two through 32 against the full recurrence, including
nonzero padding, alternating fits, eviction and in-place changes to
the padding embedding, reverse matrices and biases. Include invalid
weights and input after a hit. Keep all validation and the whole-panel
retry on any unsafe decision. Use at most six fits per thread and
compare every relevant parameter bit. Retain no user text, active
token states or borrowed buffers.

Keep the two builds separate. Recheck enabled components, previous
responses and source histories before installation. Reject a change
that loses parity, weakens fallback or slows the median. Do not use
unopened outcomes to select an implementation.
