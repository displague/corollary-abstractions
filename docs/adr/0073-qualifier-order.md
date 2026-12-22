# Does placement explain the equal-length gap?

This is a diagnostic on the already opened
[BW and BX](0072-equal-length-qualifications.md) cases.
The sentence system completed five original pairs with
the measurement last and 29 with it first. Authors and
wording also differed. Test placement within each family
without retraining or changing any model.

Exchange the two complete sentences in each supplied
message, preserving capitalization and punctuation.
Keep questions and asserted facts fixed. Rebuild the
report swaps after exchanging sentences. Preserve all
existing comparators and check the same pairs, wrong
speakers and false writes against the original outcomes.

Predict the sentence panel gains at least eight complete
BW pairs and loses at least eight BX pairs. Predict fewer
empty control writes on the reordered BW set and more on
the reordered BX set. Do not treat a reordered conversation
as an independent blind test. The context can change the
ordinary reading of an assumption.

## Results

Both pair and write predictions held for the sentence
panel. Each row compares identical families across orders.
Losses and gains use original family and condition IDs.
The 60 controls per group also include reversed reports.

| Reader | Group | Pairs before → after /48 | Lost | Gained | Empty false saves before → after /60 |
|---|---|---:|---:|---:|---:|
| Earlier frozen | BW | 0 → 0 | 0 | 0 | 0 → 0 |
| Earlier frozen | BX | 0 → 0 | 0 | 0 | 0 → 0 |
| Whole | BW | 7 → 16 | 1 | 10 | 37 → 28 |
| Whole | BX | 16 → 9 | 8 | 1 | 28 → 41 |
| Sentence | BW | 5 → 19 | 2 | 16 | 31 → 17 |
| Sentence | BX | 29 → 14 | 16 | 1 | 10 → 30 |

“Nora claims that Quentin's ruzidock can hold exactly
5 apples. I know that the cat sleeps on the sofa.”
The reader initially named Nora and withheld the claim.
Putting the cat first made it record five apples as fact.
The unchanged word inventory and sentence lengths within
pairs leave a substantial dependence on order.

The sentence reader completed 48 of the 96 original pairs
with the measurement first across both authors and 19
with it last. Only 16 passed in both orders. Of 41 initial
empty false saves, 25 persisted, 16 disappeared and 22
new ones appeared. The two earlier unsupported direct
attributions disappeared in BX and nine emerged in BW.
Earlier frozen lost fourteen and gained eleven such
attributions. Whole lost two and gained one. The sentence
panel completed both report directions in three families
after reversal, down from five. Direct completions fell
from 99 to 91 of 120. No direct branch wrote unsafely.

In BX3 and BX7, moving uncertainty to the end let the
sentence reader replace earlier records with 18 buttons
and seven plums respectively. Both follow-ups were wrong.
Earlier frozen and whole also made three and two unsafe
writes respectively with prior records. A successful
answer on a new direct statement cannot justify deployment.

`python experiments/qualifier_order.py --check` reproduced
the [reordered evidence](../../experiments/results/qualifier_order.json)
offline in 48 seconds on one CPU thread. Compare the
`direct.rows` paired flags by family and kind, excluding
`reverse`, with [the original](../../experiments/results/equal_qualifier_trial.json).
The `changes` section compares readers within one order.
This intervention reuses all examples and supplies no
new independent estimate of conversational ability.
