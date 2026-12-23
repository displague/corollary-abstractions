# Does mentioning a number make it a fact?

[Keeping constant words](../../docs/adr/0104-constant-words.md)
introduced an apparent conflict after a denial. Freeze these
expectations before inspecting the new stories. Use a new writer
and an independent key. No refit, new phrase patterns or chat
options. Compare two independent histories per question. One turn
changes, and its number stays fixed. In one version the user asserts
the amount. The other version denies it, attributes it to someone
else without endorsement or leaves it uncertain. Only direct facts
count. In each group of eight, four stories include another supported
amount for the same property and four leave the property otherwise
unknown. Actions must change between branches.

1. Check shortcuts before scoring readers. Always accept, always
   exclude and using the same answer for both variants cannot solve
   a pair. Check whether simply taking the shorter sentence of the
   pair as asserted always works. If it does, the contrast cannot
   establish understanding. No online method gets both branches.
2. For one sentence at a time, compare accepting every line,
   accepting at most eight whitespace-separated words, and the
   three frozen balanced owner readers from the prior stance study.
   Use their intent head alone. Accept a direct assertion or direct
   correction, exclude denial, uncertainty and attribution, and
   abstain on invalid input, other or question. Take a two-of-three
   vote as a separate arm. Expect each seed to distinguish both
   sentences of at least one pair, stronger on reports than on
   hypotheticals. Measure direct rejection and false acceptance.
3. Keep the sparse property reader, all shared identifiers and
   source intersection fixed. Score plain chat, the unchanged
   intersection, the length control, the three frozen readers and
   the panel on all 48 raw chats, and one fixed GPU reference with
   the same policy in its instructions. Require the right property
   in chat. Also give common value-only scores, source checks and
   unsupported numbers. Time complete prefixes, preserving setup
   mistakes. Keep all 16 older scripts and the previous replication.
   Expect at least one more complete pair from the panel than from
   taking every statement as true, fewer wrong numbers and some
   losses on the previous replication. Predict the panel stops
   calling the earlier denial a conflict. Check what answer replaces
   it. No promotion on this small set.

## Second round and execution cost

The paired shorter-line trick identified 21/24 direct facts. The
online eight-word policy earned 13/24 sentence pairs and five
complete conversations. The panel earned six and two respectively,
and changed a false conflict to the correct 12. It also abandoned
34/48 questions. Replicate with a fresh set of 24 stories where the
two versions of each changed turn have equal whitespace word counts.
Predict the online length policy loses its directness pairs, the
panel still gets at least four directness pairs and one complete
conversation pair, and at least one seed still makes a false
acceptance. Keep the reference prompt, weights and thresholds.

The first panel took 8.5 ms per conversation against 2.6 without
stance. Compare with a cheaper Python control that computes intent
alone and batches independent lines from the **same** conversation
when several matches need checking. Compare a qualified Rust
forward pass on CPU with the same frozen weights and no new
persistent runtime switch. Expect maximum absolute drift below
0.0001, no changed decisions after the close-call guard, and a
lower warm median for Rust than either Python panel. Include cold
qualification, retries, whole histories and the 16 prior scripts.
Keep prior regressions and refusals visible.
