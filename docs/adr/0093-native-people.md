# 0093 — Can native inference make the speaker reader cheaper?

## Registered before implementing or comparing the native path

On 552ce73 a preliminary one-thread profile of one report attributed
2.89 of 3.03 ms to the [external participant panel](../../experiments/participant_reader.py).
On three examples a Python prototype shared the encoding and cached the
backward GRU state after padding. Forward time dropped from about 2.42 ms
to 0.75–1.22 ms. These examples informed this design.

Freeze the three [0078](0078-speaker-listener.md) external readers in
seed order 11, 23 and 47. Keep tokenization, local WordNet features,
decisions, voting, explanation and storage in Python. Compare complete
single-turn proposals on one CPU thread. Include input construction,
transfer, output checks and fallback. Report median and p95 separately
from loading. Compare the original panel, shared input with cached padding
and a native library. Use one warm pass then three rotated passes over
all readable single-quantity inputs from the historical reversals,
A/B and C/D verbs and linked controls. Count each registered occurrence
once per pass. These are repeated timings, not new
evidence of language understanding.

Expect native median below 0.75 ms, over twice as fast as full Python
and faster than cached Python. Expect at least one changed gate or
address when a negative control simply drops the padding. Compare
every gate and masked address logit. Require absolute error at most
0.0001 on each native score and exact effective decisions for each
voter and panel. Record raw disagreements and retries separately.
A gate within tolerance of zero, a live address margin within twice
tolerance or invalid output requires the original Python panel before
any decision. Refuse activation if qualification takes only fallbacks.
Check all lengths 1–40 on seeded synthetic features before writing a
local receipt. Pin the checkout, library, code, vocabulary, weights
and dictionary. No automatic build or qualification.

The 0.75 ms and 2× margins are predictions. Adoption requires a
faster median than both alternatives and no decision change. Require
cached Python to retain gate decisions, abstentions and each six-address
vote as well. Repair a disagreement before comparing speed. Raw native
drift above tolerance fails qualification even if Python retries.

Retain all linked inputs including unreadable ones in whole chat.
Use both empty and preloaded states and all three follow-ups from
0078. Require real native calls after reset. Keep an isolated
experiment if whole-chat checks disagree. Check replies,
attribution, facts, pending state, explanations, resets and previously
correct conversations separately before promotion. Leave general chat
and unsupported or unqualified readers unchanged.
