# Can the reader change its stance choices without losing older answers?

Status proposed before fitting or opening AU/AV.
[Balanced training](0052-balanced-stance.md) recovered seven
additional direct pairs on AS/AT. Both continuation methods
also supplied unsupported speakers in 112/120 AL/AM sessions
versus one originally. The same unknown reporting word in a
fixed sentence frame appears repeatedly there, so this does
not imply 111 distinct new linguistic errors.

Keep full and balanced as frozen comparators. Reuse the same
three seeds, the complete matched training schedule, optimizer
step count, learning rate, vocabulary and thresholds. Compare
two more copies per seed.

* **Distilled.** Update all weights. Keep the original supervised
  loss on the 64 contrast examples. On the 192 replay examples
  preserve the parent's distributions over intents and word
  positions with temperature 2 and KL multiplied by 4. Use all
  five position distributions. Add the intent KL to the mean
  position KL, both from teacher to student. Combine the replay
  and contrast losses with
  weights 3/4 and 1/4. The teacher adds training cost only.
* **Isolated.** Keep the same objective but change only the
  final three intent rows for direct individual assertion,
  denial and uncertainty. Verify every other parameter bitwise.
  This protects raw scores on the other classes and all address
  logits, but normalizing and thresholding can still change
  decisions. Train 195 scalars per seed. No extra parameters
  at inference. No turn routing or word lists.

Reuse the frozen scoring protocol and the original retention
checks. Include AS/AT as historical checks. Report the old
AR contrasts separately as before. Use two further independent
sets AU and AV with varied ordinary wording and entirely new
objects, 12 families per author, with the same fixed index
assignments as AS/AT. Use both statement orders from 0052
(the two statements exchange order, the questions stay fixed).
The primary endpoint again requires *both* direct decisions
in a fresh empty chat. A constant stance gets zero and
supplied readings must solve all families. Check both speaker
directions and unsupported updates even on incomplete paths.

Before testing, predict isolated will preserve all the earlier
AL/AM sessions that full completed. Expect distilled to retain
more of those completions than balanced but still lose at least one previously
correct answer or make a new unauthorized change elsewhere.
On the new 24 pairs predict distilled gains at least four
over full and finishes at least two more pairs than isolated.
Expect at least two of the three distilled seeds to beat
their full controls on that measure. Predict isolated loses
at most one specific report pair full got right. Report complete
conversations, seed scores, writes and latency, even for arms that
fail historical checks. Do not promote any reader on aggregate
gains alone. Use the original 0052 replacement limits and
disposable bindings. No change to chat defaults.

Sealed SHA-256, AU then AV

`78d795d5d17fe7ccb348f1c2766a2f83a927075e993518f7a9d24813cb95ed67`
`a4dbf2b2d1f0ccbc97c7f5686c6e5d0f05369e541ce1e0046667c41cc240ee79`

## Validation failure before any new model scores

Both sealed hashes matched. The unchanged scorer then stopped
before inference. Both direct statements in AU5 contain
“positive,” which the shared number reader refuses as a
possible sign. The original supplied-path requirement therefore
failed. Preserve both turns as written and charge both misses
to every learned path. Count blocked inputs separately from
masked collisions. Supply token addresses in the scoring
control only, once through the original intake and once past
the unsupported-number-word check to isolate the store. Run
all trained readers with the unchanged original intake.
No change to training, thresholds, forecasts or the denominator.

All 24 names differ from AS/AT and one another. Four object
names appeared in earlier evidence. The intended historical
novelty condition failed. Also report the subset of 20 names
absent from all 24 previous case files, without replacing any
example or using the subset for selection.

## Decision

[Retain full](../DESIGN-stance-transfer.md). The isolated fits
preserved all 103 AL/AM completions and all 18 successful
speaker pairs from full on the new material. They gained
zero direct pairs. Distilled gained five over both full and
isolated, and every seed beat its full control. It also lost
old answers and changed memory without support as anticipated.
Its predicted improvement over balanced on prior AL/AM
completions failed. Both retained only eight. All learned
panels used the unchanged intake and the original denominator.
The supplied baseline through that intake finished 94/96.
Neither the novelty condition nor the intact symbolic path
criterion passed.
