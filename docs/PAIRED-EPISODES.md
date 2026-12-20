# Correcting a point-mass experiment

## Construction predictions, December 20, 2026

These are synthetic development examples with a hand-authored grammar.
The following plan was written before the generator or its tests. The
working tree records the plan and the outcome together. There is no
independent human sample, sensor feed or hardware control.

Freeze the population before rendering text. Each family has one pair
of requested mass and speed factors in that order, its own request and
correction templates, and these two possible initial bodies in the lab
frame. Each body is a point mass moving along positive x, with the initial
position zero. Body coordinates are kilograms and metres per second.

| Split | Factor families | Bodies |
|---|---|---|
| Train | (2,2), (2,3), (3,2), (4,4) | (1,2), (2,3) |
| Test | (3,4), (4,3) | (3,2), (4,1) |

Cross each family with both bodies, both mention orders, all six
permutations of mass, speed and a constant null channel, nominal and
half delivered force, and either withdrawn input. This gives 96 records
per family, 384 train and 192 test. The two withdrawal siblings share
everything through the provisional observation. Labels refer to the
first or second mention. Their balance is exact in each matched pair.
Never split paraphrases or views of a latent pair across folds. The
held-out factors are new combinations. The same dynamics and vocabulary
can recur. These are six families, not 576 independent experiments.

### What should happen

- The intended ratios for withdrawing mass or speed from (a,b) are
  respectively (1,b) and (a,1), with translational energy ratios b²
  and a. Score the change map first. Check the anonymous edits against
  these labels before evaluating the equation. Double mass alone, speed
  alone and both should give 2, 4 and 8. At (3,2) the two corrections
  should give 4 and 3. Use the [corpus law](../experiments/scale_laws.py)
  as a separate check in the tests.
- Sample baseline, provisional and revised states at seconds 0, 1 and 2.
  A mass change replaces the point mass at the same velocity and position
  at the start of each leg. Hold that mass fixed through the leg. Request
  a constant force to reach the commanded speed after one second. Apply
  either the full or half force on both legs. Predict exact attainment
  only at full force. Half force should miss the final velocity for both
  withdrawals in every family. Check against an independent closed form
  and compute actual energy from measured mass and velocity. The tolerance
  is zero because all simulated values are exact rational numbers, and
  all exported samples have small dyadic coordinates.
- At the second-1 cutoff the traces must coincide for opposite answers.
  Any deterministic reader with only that input has a 50% ceiling.
  At second 2, the withdrawn channel alone should fall. Expect a perfect
  rule after calibration. This would void any claim that the task requires
  learning. Swapping the two calibrated inputs should invert every answer.
- For a shuffled view rearrange the four traces in each family, mention
  order, sensor permutation and force condition without fixed points.
  Require two of four donor labels to agree, selected with seed 1729.
  For the unrelated view give opposite withdrawals the same trace from
  another family in their own split. Predict one half correct for the
  same calibrated rule under each control. A corrupted association
  must leave the original request, command and achieved state intact.

Any lost sibling, unequal population, split overlap, incorrect label or
unexpected physical result fails construction. Report control failures.
No ranking of learned readers, success on ordinary language, transfer
benefit or evidence about a real body follows from this construction.
The experiment does not measure actuation work, internal energy,
rotation, collisions, friction or an observed change of reference frame.

## What the construction showed

The [frozen counts and hashes](../experiments/results/paired_episodes.json)
match the plan. The [tests](../tests/test_paired_episodes.py) recover
factors from the rendered words, check the action assignments, solve the
motion independently and evaluate the corpus law on the readings. All
288 pairs retain the same baseline and provisional readings. All 288
half-force episodes missed the speed target. Every full-force episode
reached it.

| Count or exact score | Train | Test |
|---|---:|---:|
| Episodes / matched pairs | 384 / 192 | 192 / 96 |
| Distinct request and follow-up combinations | 16 | 8 |
| Distinct physical trajectories | 32 | 16 |
| Speed misses | 192 | 96 |
| Always withdraw first | 192 | 96 |
| Best possible with calibrated readings through second 1 | 192 | 96 |
| Best possible with all readings and no calibration | 192 | 96 |
| Falling channel with correct calibration | 384 | 192 |
| Falling channel with calibration exchanged | 0 | 0 |
| Falling channel with shuffled readings | 192 | 96 |
| Falling channel with unrelated readings | 192 | 96 |

For each ceiling, group identical visible inputs and sum the larger
label count in each group. These ceilings apply only to the specified
sensor inputs. A reader of the synthetic correction can also solve the
task simply by matching the repeated role word to a mention. Both
shortcuts rule out using success here as proof of a need for learning.
The same two roles, point-mass simulator and lab frame recur across
splits. Physical parameter holdout does not test a new embodiment.

The unrelated control samples a donor from the next family cyclically,
matching baseline, gain, mention order and channel layout. Both siblings
receive that donor's trace. Each visible trace is thus paired equally
with both answers. An initial test also expected equal donor frequencies
within a family. That extra assumption failed (54 versus 42 assignments
for the cart family). The test checks opposite answers per donor and
exactly two matches in every four-row block for both controls. Only the
shuffled control uses every donor once. All draws use seed 1729.

## Reading a record

From the repository root, import the
[generator](../experiments/paired_episodes.py) as follows.

```python
from experiments.paired_episodes import episodes, falling_channel

for e in episodes("test", "gold"):
    observed = e.observations(2)
    predicted = falling_channel(observed, e.trace_order)
    assert predicted == e.retract
```

Use `episodes("train")` for training rows. Omit the split for both.
The other pairings are `"shuffled"` and `"unrelated"`. The iteration
order is identical across pairings. The report hashes the ordered list
of dataclass dictionaries as compact key-sorted JSON, formatting exact
fractions as strings. To display the report and check it against the
pinned results, run the following commands. Adding `--write` to the
first command regenerates the JSON file.

```text
python experiments/paired_episodes.py
python -m unittest tests.test_paired_episodes tests.test_scale_laws
```

- Language consists of `text` and `followup`. The initial mentions have
  roles `order` and multipliers `factors`. The target `retract` is the
  zero-based index of the withdrawn mention.
- The sensor view is `observations(cutoff)` through second 0, 1 or 2
  inclusive. Each row has three anonymous columns. The calibration
  `trace_order` gives the column indices for the initial mentions.
  It is shared by both siblings. The audit field `channels` gives the
  physical names. Units are kg, m/s and dimensionless for the constant
  null input, respectively, in the order given by `UNITS`.
- The audit fields `intended`, `commanded` and `achieved` are final
  ratios to baseline in fixed (mass, speed) order. The first two are
  integer pairs and the last is a pair of floats. `intended_energy`
  and `achieved_energy` are corresponding ratios of translational
  kinetic energy to its original value. `mismatch` records a final
  speed miss. The `equation` describes the request. Each element of
  `actions` gives a start second, channel index and factor relative
  to baseline. `trajectory` records seconds, kg, m/s, position in m
  and delivered force in N on the preceding one-second interval.
  At time zero the force field is a zero placeholder.
- Keep `episode_id`, `pair_id` and `trace_id` for joins, sibling grouping
  and donor audit only. Counterpairing changes only `trace`, `trace_id`
  and `pairing`. The original rollout and request remain intact.
  Pass only the selected view and its allowed calibration to a reader.
  The equation, action log, labels, future samples and simulator state
  can reveal the answer directly.

### A missed command

“Triple the mass and double the speed. What happens to kinetic energy?”
Then “Actually, undo the change to speed.” Start at 1 kg and 2 m/s.
For half force and columns (null, speed, mass), the calibration is
(2, 1). The three rows are (1, 2, 1), (1, 3, 3) and (1, 2.5, 3).
The request and command are (3, 1) for 3× kinetic energy. The observed
ratios are (3, 1.25), giving 4.6875×. Withdrawing mass instead leaves
the first two rows unchanged and gives (1, 3.5, 1) at second 2.
That sibling requests 4× and achieves 3.0625×.
