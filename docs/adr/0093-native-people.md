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

## Panel replay

The [recorded run](../../experiments/results/participant_cost.json) used
Python 3.13.12, PyTorch 2.13.0+cu130 on one CPU thread and rustc 1.100.1
on Windows x64. For each of 527 inputs all three votes matched, including
abstentions, as did the complete proposal. The maximum absolute native
logit error was 0.00001145 rounded up. No retry hid a difference.
The cached Python votes also matched. Dropping the padding changed
33 individual votes across the four groups, respectively 1, 16, 4 and
12 on 96 historical, 96 A/B, 96 C/D and 239 eligible linked inputs.

| Warm proposal, 1,581 calls each | Median ms | p95 ms |
|---|---:|---:|
| Original PyTorch | 2.6727 | 3.0982 |
| Shared encoding and cached padding | 1.5267 | 1.8825 |
| Rust including the Python bridge | 0.2545 | 0.2736 |

All three speed predictions held. A preliminary run gave medians of
2.6644, 1.5361 and 0.2570 ms. The retained run spent 386.2 ms loading
the external models and dictionary after imports, 3.25 ms initializing
the cache and 11.45 ms binding Rust. These panel times start with a
parsed request. They exclude chat routing, tokenization and qualification.
The original interpretation errors remain.

## Reproduce or disable

Install the three `experiments/results/participant-readers/external-{11,23,47}.pt`
files, NumPy, PyTorch and the pinned local WordNet archive. For chat
also install the [lesson dependencies](0078-speaker-listener.md#reproduce).
Use a trusted local build with stable Rust and a linker. The comparison
runs directly against that build without writing an approval.

```powershell
cargo build --manifest-path experiments/rust_executor/Cargo.toml --release --locked --offline --lib
python experiments/participant_parity.py
python -m unittest discover -s tests -p "test_participant*.py"
```

The [versioned interface](../../experiments/rust_executor/src/participant.rs)
borrows two fully initialized, immutable, aligned C-layout buffers for one
call and returns scores by value. A nonzero status, invalid mask, nonfinite
score or close decision retries all three voters in Python. The tolerance
is empirical. Arbitrary foreign pointers or an untrusted library are unsafe.

To opt in, run `python experiments/participant_native.py --qualify`.
The synthetic check covered all 40 lengths with 97 active gates among
120, zero vote changes and no retries. A local receipt applies only
to the external participant reader in new sessions. A missing or stale
receipt keeps PyTorch. Rebuilding the shared library can also invalidate
[expression and quantity approvals](../../experiments/rust_executor/README.md).
To opt out, run `python experiments/participant_native.py --disable`
and restart the session.

## What reaches chat

The [first replay](../../experiments/results/participant_chat_cost.json)
gave a much smaller median change over 2,544 replies, 5.787 to
5.719 ms. To locate it, [repeat in reverse order](../../experiments/results/participant_chat_strata.json)
and separate the initial reports, questions and linked controls.
Single thread, identical inputs, warmed profiles, elapsed time
inside `Chat.reply` only. Preloading known claims, checking memory
and resetting between scripts are outside these durations.

| Warm median ms | Turns | Full | Cached | Rust |
|---|---:|---:|---:|---:|
| Initial reports | 576 | 2.998 | 1.855 | 0.448 |
| Three follow-ups each | 1,728 | 5.754 | 5.792 | 5.745 |
| All including 240 linked turns | 2,544 | 5.747 | 5.760 | 5.705 |
| Total ms for all replies | 2,544 | 13,423 | 12,600 | 11,430 |

The count-free follow-ups take a different path. Overall p95 was
5.908 ms for full and 5.958 for Rust. No general tail improvement.
Setup includes a shared native load and a positive control even in
the Python arms. Do not infer comparative cold start from it.

Both runs preserved the external panel's 46/48 historical, 20/48
A/B and 12/48 C/D complete pairs in both memory conditions. They
matched reply and explanation text, decisions, facts, lexical and
pending state and the 16 prior scripts. Each run included 822
participant calls after warm-up across these probes, zero retries.
The default kept all 1,750 reply hashes and 517 successes. The
separate [profile comparison](../../experiments/whole_chat.py)
still declines to replace plain chat with participants. Both
complete 11/16, with losses on three scaling scripts. Select the
native panel only for the existing, explicitly enabled participant
path after qualification. Keep the documented rollback.

Install default quantity and scaling weights, participant dependencies,
the public fixtures and the full native build, then qualify all three
engines. The later timing harness adds per-group totals to both orders.
Use fresh output paths. The real-library unit test also requires an
explicit opt-in. This assumes a trusted build on disk.

```powershell
python experiments/expression_engine.py --qualify
python experiments/quantity_native.py --qualify
python experiments/participant_native.py --qualify
python experiments/participant_chat_cost.py --out ../people-forward.json
python experiments/participant_chat_cost.py --reverse --out ../people-backward.json
python experiments/whole_chat.py --measure ../people-profiles.json
$env:COROLLARY_TEST_PARTICIPANT_BUILD = "1"
python -m unittest tests.test_participant_native tests.test_whole_chat
```
