# 0099. Which quantity did the person actually ask about?

**Keep both candidates out of default chat.** Imagine asking how
many reeds are in a case after hearing that it can hold six. The
right response is that we only know the limit. The tiny panel
sometimes returned the limit even with unanimous agreement on the
source and number.

## What happened

The [precommitted comparison](../../experiments/owner_replay/SESSION.md)
gave each candidate the same 12 independently written histories with
two questions asked separately. Four give limits, four give present
counts and four give both. Only visible replies from an actual
`Chat` session count. The reference received all user turns as one
prefix with an explicit distinction between limits and counts.
Both sides ran offline. Each setup reply is included in chat timing.
The GPU reference needs one request. Timings exclude model loading
and the first request. Results reflect this machine with other
verification active.

| System | Right /24 | Pairs /12 | Wrong actions | Wrong numbers | Abstentions | Median ms |
|---|---:|---:|---:|---:|---:|---:|
| Default | 0 | 0 | 0 | 0 | 24 | 3.00 |
| Unanimous | 5 | 0 | 8 | 5 | 11 | 6.37 |
| With sentence intent check | 4 | 0 | 5 | 4 | 15 | 5.23 |
| Qwen2.5-1.5B-Instruct | 7 | 1 | 17 | 17 | 0 | 54.87 |

Wrong numbers are a subset of wrong actions. Both tiny candidates
gave exactly two correct numbers with the right source. Their other
successes identified missing information. They supplied a capacity
action to six and four current-count questions respectively. Neither
completed any of the eight questions about mixed inventories. The
reference got five of those eight. A constant MISSING would get 8/24
and zero pairs, beating all four individual totals. Every one of the
126 setup replies in each mode was the generic chat fallback.
Storing text in the reader while telling the user that we cannot
answer is a poor conversation.

## Replay of opened histories

Each entry gives correct / wrong / abstained / blocked, out of 420
actions. A missed clarification blocks both dependent replies. The
same prefix is replayed for each branch. Every default run was
0 / 0 / 300 / 120. Numbers uttered by other routes receive no credit
without property evidence. No such digits occurred on these final
questions. Handing the model a question boundary in a benchmark
removes the opportunity to mistake a detour for a question.

| Earlier population | Unanimous | With sentence intent check |
|---|---:|---:|
| Pilot | 188 / 104 / 64 / 64 | 84 / 72 / 168 / 96 |
| Fresh | 324 / 48 / 24 / 24 | 300 / 48 / 48 / 24 |
| Household | 304 / 56 / 36 / 24 | 288 / 0 / 100 / 32 |
| Technical | 364 / 24 / 24 / 8 | 372 / 0 / 48 / 0 |

The unanimous reader interrupted 48, 0, 72 and 24 setup turns
including repeats. The sentence check stopped all those interruptions
but gave up correct answers. A pending question may still survive an
unrelated turn taken by an earlier chat route. Reset cleared the
histories on all runs. The three frozen readers took 11.624 ms to
open, with 77,247 native calls and no retries. Both candidates
preserved all 1,750 default public outputs (517 correct) and all
16 script transcripts including misses.

## Reproduction

Use the local checkpoints and qualified Rust build for the owner
reader. The [chat run](../../experiments/results/session_chat.json)
used CPU Python 3.13 with Torch 2.13. Run the
[reference](../../experiments/results/session_reference.json)
separately with the pinned local GPU model. Neither mode contacts
Ollama. Both deny socket connections.

```powershell
python -B -m experiments.owner_replay.in_chat chat
python -B -m experiments.owner_replay.in_chat reference
python -B -m unittest discover -s tests -p test_owner_session.py
```

The next reader must identify the property requested as well as
the property stated, retain an explicit link to the source of each
number, and demonstrate gains on new paired histories. Preserve
the 12 failures as an open diagnostic.
