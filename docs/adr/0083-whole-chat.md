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
