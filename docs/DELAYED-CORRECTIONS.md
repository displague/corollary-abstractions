# Which light did the speaker want to keep on?

A simulation starts with this instruction.

> In ten minutes, turn off the downstairs lights if nobody is downstairs then.

Thirty seconds later, someone says “Keep the den lit, not the hall.”
The correct targets are the hall and kitchen. The original deadline and
the vacancy check remain in force. Keeping a room lit means excluding it
from this shutoff. The initial state is unknown and nothing turns on.
There are no device addresses, real
timers or physical commands here.

Run `python experiments/compare_delayed.py --show` to see the interpretations
of all 18 follow-ups. This reads a [saved run](../experiments/results/delayed_first.json).
The [first-turn plan and contract](../experiments/delayed_contract.md)
are supplied. Only the exception in the second turn is inferred.

## Where the model helps and where it fails

| Reader | Correct of 12 | Wrong, including unclear | Misses of 12 | Declined of 6 unclear |
|---|---:|---:|---:|---:|
| Always ask | 0 | 0 | 12 | 6 |
| First named room | 6 | 8 | 0 | 4 |
| Last named room | 7 | 7 | 0 | 4 |
| Dedicated rules | 3 | 1 | 9 | 5 |
| Rules transferred from scaling | 5 | 2 | 5 | 6 |
| Tiny, seed 11 | 6 | 0 | 6 | 6 |
| Tiny, seed 23 | 5 | 0 | 7 | 6 |
| Tiny, seed 47 | 5 | 1 | 6 | 6 |
| Local Qwen 4B, constrained choice | 6 | 12 | 0 | 0 |

Each tiny seed identified more exceptions than the dedicated rules, with
at most as many wrong offers and fewer misses. **No learned run beat the
strongest deterministic control on the registered test.** The last room
mentioned won on correct count and guessed incorrectly seven times. Even
the simple first-room policy ties the best tiny seed on correct count while
making eight wrong offers. These costs matter whenever a person would need
to correct a plan.

- On turns 4 and 5 all tiny seeds correctly kept the first room lit when
  the speaker explicitly rejected the second. The dedicated rules asked.
  The transferred symbolic policy also got both right.
- On turns 8 and 14 the tiny seeds withheld a plan after a correction.
  The last room was right both times. The transferred rules and larger
  model retained the superseded room.
- Qwen handled all three cases naming only the two rooms to go dark
  (3, 10, 13), but guessed on every unclear request. A constrained output
  format does not guarantee a justified selection.

These are 18 AI-authored follow-ups from one independent writer. The two
transfer readers receive the same masked cues, with an exception encoded
as a unary change. Only nine turns reached these two policies. The common
scanner stopped definite turns 3, 7, 10 and 13 and unclear turns 2, 6, 9,
12 and 18. This caps either policy at eight correct direct readings and
accounts for five of their six correct declines. The dedicated rules and
Qwen read raw wording. Training
used only the earlier generated scaling examples. No post-run wording fixes
contribute to the table. We tightened the local response validator after
the run. The original wire responses were not saved for revalidation.

## What would the proposal do?

Run `python experiments/delayed_contract.py` for the independent table,
with no third-party dependencies. The clock is virtual. The schedule can
produce a proposal in **three of 72 worlds**. It requires current permission,
the latest revision and fresh evidence of vacancy at firing. Every earlier
occupancy is possible. A stale or unknown observation cannot establish
vacancy. The six deliberately faulty policies all fail, including an
always-inactive policy that gets 69/72 worlds right.

For a definite correction, the evaluator renames the intended exception
to the kitchen role and applies the same permutation to the candidate.
The evaluator alone sees the answer key. All plans use the same coded
guard. Each correct proposal matches all 72 cells. Each missed definite
request loses three positive cells and each wrong exemption has three
wrong target cells. The 864 checks per reader reuse the same 12 intents.
They measure no extra language ability. No plan is scored for an unclear
request, but any proposed room still counts as a wrong offer. Acceptance
and application are separate simulated events. Only a matching application
after acceptance completes the current generation. See the
[receipt tests](../tests/test_delayed_contract.py).

This tests a fixed guard and one kind of revision. It leaves unrestricted
plan synthesis, speech, device behavior and human success unmeasured.

## Reproduction

```powershell
python -m unittest tests.test_delayed_contract tests.test_delayed_rules tests.test_compare_delayed
python experiments/compare_delayed.py --device cpu --report rerun.json.tmp
```

Add `--ollama` to send just the synthetic prompts to a local Ollama server
on loopback with `qwen3:4b-instruct` available. The default run needs
PyTorch and trains three seeds without changing chat checkpoints. A local
service failure means that policy is unmeasured. Timings in the report
cover a warm text proposal only. There were 18 measured turns, so the
nearest-rank 95th percentile is the maximum. These timings are sensitive
to local load and sleep. See [the prior predictions](../experiments/delayed_predictions.md).
