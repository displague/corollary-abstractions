# Can a small model bind edits in a sentence?

## Before training and opening the independent samples

A person should not have to discover which phrase template invokes a
change. The first symbolic projection reader at `8decaa4` did arithmetic
correctly but completed none of six independently written dialogues.
Repairs after inspection are development coverage. Freeze that reader
as a comparison, including its subsequent safety fixes.

Condition on a plan already in focus. Learn to label each word as
carrying a change to the daily rate, duration, rest interval, undo, or
none. Keep exact magnitudes outside the network. A single-word lexicon
identifies factors and counts. It may not use neighboring words to
choose a role. No sentence pattern, planner, corpus equation or generated
prose supplies an input label. The network must choose attachments,
suppress rejected changes and identify undo. A typed interpreter rejects
invalid programs. Empty proposals do not modify a plan.

Compare a bidirectional GRU with an order-blind neural tagger on exactly
the same data, lexicon and seeds 11, 23 and 47. Include the symbolic
plan editor on projected state. Fix the number of updates before
opening held questions. Use seven passes over the unique normalized
sentences from 14,000 draws, batches of 192, AdamW at 0.005, 5%
random word masking, and fivefold weight for non-background labels.
Use the first GRU seed (11) for any preview in chat.
No selection of runs by test results.
Freeze before reading either independent evaluation file.

* Train on annotated synthetic English. Exclude undo followed by a
  new change from training. Check external values and novel words
  separately from novel constructions.
* Independent writer A supplies 32 single turns with target programs.
  Score exact programs, wrong proposals, declines and negative controls.
  Evaluate the arithmetic separately with an identical starting state
  and a prior edit to undo. Equal products alone do not count.
* Independent writer B supplies 24 pairs with the same words but
  different attachments. Both answers must be correct for pair credit.
  Report normalized training overlaps and failures. Expect the GRU to
  beat the order-blind control on both-correct pairs. Expect neither
  to solve unrestricted language or all the free questions.
* Five additional end-to-end dialogues probe the revised symbolic
  path separately. The learned study assumes an existing plan and
  does not test discovery of a new plan, all of English, or transfer
  between domains. The motivating transcript is a known example.
* Retain each seed independently. An incorrect prediction on new
  language means the model cannot silently change a plan. Recheck
  the previous calculation and report history regressions.

Start both readers on a walking plan of 20 miles a day for 60 days,
after an edit from 13 miles per day. Undo and factor changes therefore
produce distinct rates. Compare the rate, duration and rest schedule
separately. No proposal counts as correct only for a negative case.
Score program order literally as an additional diagnostic. The bag
tagger sees no position but the decoder receives tags in sentence
order, so merely reversing independent edits cannot establish scope.

## What generalized

The training code was fixed at `f0b5ec6` and the symbolic editor at
`b546c25` before opening the independent samples. Two separate AI
writers provided the [32 turns](../experiments/results/rate_grammar_questions.json)
and [24 contrasts](../experiments/grammar_controls.py). These are small,
deliberately constructed samples. They do not represent arbitrary user
traffic. Neither input set overlaps the 12,776 training sequences after
lexical normalization. The fresh set has eight negatives. A reader
that never edits gets 8 of 32 and no complete pairs.

| Reader | Correct of 32 | Wrong positive edit | Missed edit | False positive | Both right of 24 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Symbolic plan editor | 10 | 0 | 22 | 0 | 0 |
| Order-blind 11 | 18 | 6 | 6 | 2 | 0 |
| Order-blind 23 | 20 | 4 | 7 | 1 | 0 |
| Order-blind 47 | 14 | 7 | 7 | 4 | 0 |
| Bidirectional GRU 11 | 27 | 2 | 3 | 0 | 11 |
| Bidirectional GRU 23 | 24 | 2 | 4 | 2 | 11 |
| Bidirectional GRU 47 | 25 | 2 | 3 | 2 | 12 |

The GRU has 11,305 parameters and the control 11,457. Exact learned
program matches and full projected state matches gave the same totals.
Independent day enumeration agreed with every nonempty target.
All three GRUs handle “Double the daily distance and halve the number
of days” and its reversed multipliers. Both readings give the same
total. Only the underlying state reveals which was understood.
On the three undo-plus-change requests the GRUs got 3, 3 and 2,
the controls 2, 2 and 0, and rules 1. Declining to change a plan
is different from giving a helpful clarification.

### What the score hides

* Twelve pairs swap only external literal values. The normalized
  network input is identical on each side. On the 12 pairs that
  actually change its input, the GRUs solve both sides 5, 5 and 6
  times, the controls zero. This supports some order-sensitive
  attachment. It leaves most of these contrasts unsolved.
* The raw labels for pairs 11 and 17 interpret “original” and “old”
  as current. Omitting both as ambiguous gives 10, 10 and 11 of 22.
  Five turns concern pages despite a walking context. The raw score
  only evaluates abstract roles. Removing 2, 15, 16, 20 and 31 gives
  23, 19 and 20 of 27 for the GRUs, 16, 17 and 11 for the controls
  and 9 for rules. These are checks after inspection.
* An unfamiliar alphabetic token occurs in 20 of 32 and 38 of 48
  turns. The fixed literal representation cannot emit “three times
  as fast” from a count or 3/4 from “cut by a quarter”. Two answers
  are unreachable even with perfect role tags. This caps the model
  at 30 of 32. The first preview also doubles the duration for
  “twice as many pages a day” and misses the duration in a two-part
  request involving every seventh day off.
* [Unrelated questions](DESIGN-rate-intrusion.md) triggered hundreds
  of proposals. The reader cannot safely decide when a question is
  about the active plan. It has no authority to apply an edit.

## In the conversation

For a 50-mile daily walk over 50 days, taking day 3 and each third
day thereafter off gives 34 active days and **1,700 miles**. Undo
the breaks and halve the pace for the same daily walking time and
the result is **1,250**. Halve the duration as well and the result
is **625**, or **1,250** at the original rate. The designated GRU
proposed all three edits independently, including the compound undo.
This was the motivating example, already known to the developer.

The [conversation record](../experiments/results/walking_followups.json)
retains the first replies, the revised replies and a stateless control.
The first editor at `8decaa4` finished zero of six dialogues. After
inspection the repaired symbolic path finished all six (26 turns).
On five new dialogues (17 turns) **none finished**, with or without
history. The revised reader started only two plans. It missed “5 miles
on each walking day” and a changed reading duration, then computed
225 pages on stale terms where 300 were expected. The other three
openings included a new cycling construction, different wording for
running and an unsupported activity measured in laps. These failures
are recorded without further phrase repairs. The tiny study above
assumes the plan is already available. It cannot fix a missed opening.

## Reproduce and inspect

With PyTorch and the six local checkpoints in
`experiments/results/rate-grammar/` run the following from the root.

```text
python experiments/compare_rate_grammar.py --check
python chat.py --compare
```

For independent training, choose a new directory.

```text
python experiments/train_rate_grammar.py --device cuda --output NEW_DIRECTORY
python experiments/compare_rate_grammar.py --weights NEW_DIRECTORY
```

Omit `--device cuda` for CPU. Use the default
output directory on a clean installation to enable the preview.
No automatic downloads or training occur in chat. The [record](../experiments/results/rate_grammar.json)
includes the original checkpoint hashes. A rerun can differ by environment.
The preview uses `gru-11.pt`. It runs before the rules and stays out of
the activity log, history sent to local generation and explanations.
With PyTorch already loaded on this CPU, ten passes through the 32
turns took a median 0.98 ms and 95th percentile 1.04 ms per model
read. This excludes process startup, loading weights and Ollama.
