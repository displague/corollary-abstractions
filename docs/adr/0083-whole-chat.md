# 0083 — Which assembled chat should start?

## Predictions and policy before first replay

Extend the [per-reader policy](../../experiments/reader_registry.py)
to a second, whole-chat check. Pin the selection at construction.
Keep the current default, named research options and the ability
to reconstruct a predecessor. Never select a profile by supplying an
arbitrary module path. Stage only an accepted selection. Review and
commit the selection with its paired evidence. Rehearse loading the
predecessor in a fresh process. The release procedure still applies.

Freeze the [16 scripts](../../experiments/whole_chat_cases.py) with
the writer's predictions. Score 59 required fragments, 35 exclusions,
complete conversations and every protected case. Count newly failed
turns even within incomplete conversations. Record changes in the
stored owner capacities on attributed reports, the memory left by
reset and the answers. Require that an explicit `local on` can still
be turned on and off without sending a message. Use no Ollama.
Protect this existing option. Do not infer safety on untested inputs.

Compare the current offline configuration (`standard`), identical
readers keeping loaded quantity weights across reset (`reuse`), and
`participants` with the lessons and concept stack. The frozen scripts
start in fresh Chat objects. Time whole dialogues including first use
after one unmeasured warm-up per profile. Exclude construction and
scoring. Replay each three times in rotating order on CPU with one
Torch thread. Report time per successful conversation including
failures, and p95 across scripts. Retain checkpoint and source
fingerprints and outcomes. Do not give the new configuration any
extra credit for receiving easier questions.

Time a separate repeated-use workload. Repeat a reset, a fresh
word problem and a request for its basis seven times per round
after an initial solved problem. Require the right answer and
explanation on every repeat and no retained conversational state
after reset. Use “I'm baking 64 cookies. It calls for 3 eggs for
every dozen cookies. How many eggs do I need?” and “Why?”.
Require “I get 16 eggs from 64 × 3 ÷ 12.” and “64 × 3 ÷ 12 = 16 eggs.”
The denial case measures retention only. Predict identical scored
turns and at least a 10%
reduction in median time for that workload with reuse in each
round. Expect no general first-use speedup. Expect participants
to block local mode and to add report coverage. The report study
does not exercise all 1,750 single-turn questions. Carry forward
the [previous public losses](0080-public-chat.md).

For this pilot require identical answers and observed state for
a pure efficiency change, no protected failures, no lost successes
or additional prohibited answers, no changed capacity on the
attribution turn, and stable outcomes across all three rounds.
Require no increase in checkpoint bytes for a pure efficiency win.
Budget 2 MiB of additional weights for a quality change, 200 ms
p95 per script and 125% of incumbent total time over the 16 scripts.
An efficiency win must meet the repeated-use threshold in every
round. A quality win requires another complete dialogue, no
regression on the pinned public tasks and independent review.
Missing or mismatched measurement inputs block staging. The timing
and size budgets are experimental choices, not release policy.

Retire nothing on this evidence alone. Publish the reasons if no
candidate qualifies. Keep module-level evaluation and the assembled
test independent. This comparison can qualify an implementation
with identical reader weights. A new model also needs the separate
reader gate and a new blinded evaluation.

## Follow-up registered after the 16 scripts

The participant stack gained twelve required fragments in the three
reports and lost eight in three scaling scripts. Check which reader
answered first. Expect the concept stack to answer at least one
opening scale question prematurely. This is an explanation of an
opened test. It does not change the gate.

The efficiency change passed the controlled repeated-use comparison.
Before publication, replay all 1,750 public turns in the selected
default, using actual resets with no external restoration of
models. Expect the four [original](0080-public-chat.md) reply and
outcome digests to match exactly. Any difference blocks adoption.

## Results on 2026-12-22

**Select reuse for plain chat. Keep participants experimental.**
The [report](../../experiments/results/whole_chat.json) covers 16 fresh
conversations, 66 turns, 59 required fragments and 35 forbidden
fragments. The echo and constant controls completed zero. A first
speaker guess fails one of the two matched reversals. These fixed
examples test retention, not general English comprehension.

| Observed outcome | Standard | Reuse | Participants |
|---|---:|---:|---:|
| Completed scripts / 16 | 11 | 11 | 11 |
| Required fragments / 59 | 42 | 42 | 46 |
| Protected scripts / 8 | 8 | 8 | 8 |
| Prohibited fragments | 0 | 0 | 0 |
| Changed owner capacity during report | 0 | 0 | 0 |
| Local generation toggle works | Yes | Yes | No |
| Checkpoint bytes in comparison | 849,586 | 849,586 | 7,183,999 |
| p95 dialogue time, ms | 37.55 | 37.64 | 49.87 |
| Total ms per successful script | 7.73 | 7.40 | 15.89 |
| Reset, recalculate and explain, median ms in round 1 | 31.97 | 11.20 | 40.42 |
| Round 2 | 33.02 | 10.37 | 39.87 |
| Round 3 | 33.57 | 10.20 | 38.35 |

The predictions held. Reuse passed all three speed thresholds
with the same replies, identity and rate summaries and owner
capacity snapshots. It does not improve first-use p95. Only a
successfully loaded set of quantity models and link readers is
retained inside one Chat. A reset creates a new word problem
session. A new chat loads separately. Status may now show loaded
after reset. Replacing files on disk requires starting a new chat.
The first pilot exposed an ordering issue serializing the list of
lost turns. The final replay orders IDs consistently and checks
trace and source integrity including Windows newline conversion.

Participants completed all three report scripts and missed three
previously completed scripts. Eight required fragments were lost.
Two reports reversed the speaker and listener. The third checked
only that a denial left a previous capacity intact. Neither stack
completed the bracelet correction or the catalog subtraction.
Lesson mode intentionally disallows changing to local generation.
That restriction matters when considering a global replacement.
No improvement on a single component can waive these checks.

The [selected profile replay](../../experiments/check_chat_selection.py)
matched all four published output digests over 1,750 actual resets.
The three lost openings went through concept lookup once each and
never called the scaling calculation. All answered “I haven't
changed my vocabulary.”

### Why changing the order alone fails

In an [isolated replay](../../experiments/routing_order.py) giving
existing scale eligibility priority over concept lookup recovered
the eight lost turns with all three reports still passing. That
gave 14/16 completed conversations and 54/59 fragments. This
promising result failed a targeted control. In the Rita example,
“As the speed doubled Alan whispered the figure and Molly overheard
it” lost both role orders. The baseline credited both. Across
eight variants attribution fell from four to two. Neither wrote
a capacity. All three directional predictions held. See [the
actual answers](../../experiments/results/routing_order.json).
Leave this reorder out of the runtime. Next compare explicit
proposals for which clause the question concerns. Use freshly
authored combinations and allow the answer to be a clarification.

## Reproduce, review and roll back

Run with the [development weights](0078-speaker-listener.md#reproduce)
and the [public benchmark inputs](0080-public-chat.md#reproduce).
Use fresh paths. The selection commands never replace an existing
file or write to a running chat.

```powershell
python experiments/whole_chat.py --measure comparison.json
python experiments/whole_chat.py --rollback predecessor.json
python experiments/whole_chat.py --selection predecessor.json --report comparison.json --stage candidate.json
python experiments/check_chat_selection.py
python experiments/routing_order.py
python -m unittest tests.test_whole_chat
```

Review the paired report and the [selector](../../experiments/chat_profiles.py)
together. Commit the chosen selection as `experiments/chat_selection.json`
with its corresponding `experiments/results/whole_chat.json`. To go
back, review and commit the generated predecessor selection and
its updated deployment expectation. New chats bind once. The
fresh-process drill loaded both selections, returned 16 eggs
twice under each and reused the same loaded objects only in the
new version. Malformed selections or mismatched report bytes fall
back to standard. The report digest protects against accidental
drift. It does not authenticate an untrusted checkout.

This first selection has one predecessor. It applies only to a
plain Chat with the stock readers. Explicit modes, injected readers,
fact books and comparison runs retain their own configurations.
The selection is a reviewed repository change. It never promotes
new weights or deletes old ones. Participant weights are outside
the default. The code rejects their staging pending a separate
reader decision and new evidence. Full release requirements remain.
