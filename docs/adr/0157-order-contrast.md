# 0157. Can grammar change the answer with mention order held fixed?

## Prediction before asking for another blind set

On the [first independent set](0155-remember-rates.md), pairing
people with quantities in mention order got all eight owner pairs.
That set tests preserving names and rates but cannot separate
understanding of grammatical roles from positional agreement.

Freeze the same readers. Ask a new writer to keep the first rate,
each person's and quantity's order of mention and the final question
fixed within each of twelve paired histories. Let grammar switch the
recipient or owner of two amounts. Change verbs, syntax and domain
across pairs. No unknown final answers in this contrast. Require an
independent reader to identify both owners, their amounts, the rate
and the target before labeling. Validate order and answer changes
mechanically. No phrase matching or retraining. Keep invalid pairs
visible and exclude both sides from any contrast they fail.

Predict zero complete pairs for the order control. If it solves even
one complete pair, examine how the features differ. Predict fewer
than three complete pairs for the frozen expanded reader. Report
both directions, both units and abstentions. A shared answer on the
two sides may get one question right but cannot demonstrate the
required distinction. Include this set in the same assembled runner.

## Result

One writer produced the [24 conversations](../../experiments/contrast_inputs.json).
Another reader labeled [assignments, rates and answers](../../experiments/contrast_keys.json)
from messages alone. Neither had the preceding histories or treatment
code. [Seals](../../experiments/contrast_seals.json) bind the responses
and states. The [scorer](../../experiments/contrast_scores.py) checks
the combined sequence of person mentions and numbers, the identical
opening and question, both assignments, the inverse product, and
the different answers. All twelve pairs passed. Six ask about
the first person, six about the second. Keep this as a diagnostic
of the frozen configurations. It is now open.

| Assembly | Correct / wrong / unscored | With unit | Both sides correct /12 |
|---|---:|---:|---:|
| Default and participants (each) | 0 / 0 / 24 | 0 | 0 |
| People and composed (each) | 0 / 20 / 4 | 0 | 0 |
| Original, unconstrained | 1 / 16 / 7 | 1 | 0 |
| Original, constrained | 1 / 8 / 15 | 1 | 0 |
| Expanded panel | 2 / 7 / 15 | 2 | 0 |
| Expanded 11 | 4 / 0 / 20 | 4 | 0 |
| Expanded 23 | 1 / 6 / 17 | 1 | 0 |
| Expanded 47 | 5 / 7 / 12 | 5 | 1 |
| Order only | 12 / 12 / 0 | — | 0 |

Both predictions held. The expanded panel got the first side
right once with a wrong answer opposite it and once with an
unscored answer. Both sides were unscored in seven pairs and
both wrong in three. Seed 47 got both sides of the weaving
example. Selecting that reader after inspecting answers would
bias the comparison. The order control returned the same number
on both sides in every pair, with six first-side and six
second-side successes. None of these results justifies claiming
general transfer.

For instance, Neris keeps 12 skeins and allocates 18 to Pelin in
one conversation. In its twin Neris allocates 12 to Pelin and
keeps 18. At three skeins per two bobbins the answers for Pelin
are 12 and 8 bobbins. The identities, numbers and question stay
fixed. Compare learned event attachments to mention order and
to a supplied owner mapping. Audit whether candidate pairs
already collide in the representation before training again.

### Prediction after opening, before inspecting the reader's inputs

Count identical token IDs through the second turn under a supplied
unit vocabulary, with identical names and literal values still held
outside the network. Ask the same frozen panel to interpret that
turn in isolation. This gives it the correct units whether or not it
understood the opening. Count omitted, partial, wrong and exact
owner links with no help on who got what. Compare all seeds and the
order control. Predict at most two input collisions, more than six
pairs with identical decoded assignments or no assignment, and at
most two complete ownership pairs. This localizes a bottleneck
without establishing a chat score.

### Localization result

All three predictions held. The [opened diagnostic](../../experiments/contrast_path.py)
found zero identical input ID sequences and zero unavailable
statements. Given both units, the expanded panel got both assignments
right in 4/24 statements, gave two wrong mappings and returned no
mapping on 18. In eight pairs the two decisions gave the same mapping
or both omitted one. No pair was complete. The three individual seeds
got 4, 3 and 6 mappings right and 0, 0 and 1 pairs respectively.
The order control got 12 statements and zero pairs. Inspect
[all mappings by outcome](../../experiments/results/contrast_path.json)
or run `python -B experiments/contrast_path.py` with the installed
weights. This result excludes preprocessing collisions as a complete
explanation here. Distinct IDs alone do not prove that the relevant
grammatical cue survived. Separate action refusal, role errors and
panel disagreement next.
