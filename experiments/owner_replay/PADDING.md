# Which parts of the input can be skipped?

On the already opened first judgment writer the sparse classifier
spent about a third of a second in construction. Its questions
took about 13 microseconds per warm call on one CPU thread. The
prepared Rust vote took roughly 105 microseconds. Focus on the
work that can be eliminated without changing the model.

1. Scatter nonzero token and bigram counts into a zeroed float64
   matrix instead of asking for every absent combination.
   Require bit-identical normalized training matrix, frequencies,
   weights and predictions, including empty and repeated features.
   Predict a median initialization reduction of at least 30% across
   five alternating paired trials after warm-up.
2. End **only** the forward choice GRU at the final active position.
   Its padded suffix cannot influence any preceding state. Retain
   every step of the backward direction and the original masking,
   validation and guarded fallback. Compare the same release build
   with and without the change on the existing verified choice
   models and the opened judgment sessions. Predict at least 10%
   lower median prepared vote time and lower median full four-turn
   time across three paired rounds. Report tail latency and reset.

Require identical earlier Rust outputs, unchanged Python comparison,
the prior reply and source digests, the real public and scripted
retention checks, and successful qualification before installing.
Reject a change that alters decisions, weakens fallback or slows
median performance. Never use the new sealed study for selection.
