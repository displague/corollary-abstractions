# Which questions can an external source actually answer?

## First comparison before changing the reader

The [first design](adr/0030-external-rates.md) and implementation
`e5e6feb` used an ordered reader and an alphabetized control. A
file metadata limit was raised after import failed, before scoring.
In [the first comparison](../experiments/results/source_trial.json),
the live reader got 27/28 openings but only 3/16 revisions. Position
got 28 and 4. The ordered readers got 4, 3 and 4 complete two-turn
conversations against 1, 2 and 2 for sorted input. All three readers
solved both sides of the same four of eight pairs as position. The
sorted models solved zero pairs. The live reader answered five of
eight hard negatives. Some questions asked for properties absent
from the notebook even though both unit names were present.

## Follow-up prediction before opening D and E

Test the two possible interpretations of each row symmetrically.
Score whether each interpretation is supported, including a no-answer
alternative. Add training with nonadjacent units, implied revisions,
different forms of the same abstract question, and unsupported
requests that name both quantities. Give the reader the previous
direction relative to the candidate instead of just the presence
of context. Keep the numerical and lexical identity checks. Compare
the old and new readers with the same words, and report separately
the effect of relaxing a guard that rejected every unknown word in
an abbreviated follow-up. Reject a new noun immediately after the
number when it could attach to a different unit. No new question or
correction phrases in inference. Do not train on the earlier tests.

Use 16 new two-turn scripts and eight negatives in D, ten new pairs
and twelve negatives in E. Require both questions in a pair to be
right. Expect the candidate reader to beat position on paired
directions, beat the first reader on revisions and make fewer
proposals on E negatives. Use three seeds and a consensus threshold.
Keep it as the opt-in choice only if combined correct answers increase,
false alarms fall and wrong directions do not increase relative to
the first live system across D and E. Keep both sets and all failures.
These are joint changes to architecture, training and input guards.
A difference alone cannot distinguish which of them helped.

Each seed must select the same direction with a softmax score of
at least 0.85. Check training overlap in both orientations. Include
the original reader with the new vocabulary for the relaxed guard.
Preserve the existing chat smoke tests as a separate requirement.
In development the new reader handled the longer cookie example
but declined the short "How many eggs for 64 cookies?".

The independent sets were sealed before scoring. Their original
SHA-256 values in order D and E are
`1a3ad910664eacf618a8321cc24aff976cae5910bafce6c991aed863e2e307d2`
and `370a4b04bc4ab7b0653578ab0786800106e8af9a2423c9f4490e29bc92ea7609`.
The evaluation file regroups them into one JSON object.

## Blind decision and a stronger control

[D and E](../experiments/results/source_more.json) are now open.
[The follow-up](../experiments/results/source_followup.json) met the
aggregate targets. It got 37/52 right versus 35, with 1/20 unsupported
calculations versus 5 and zero wrong directions on answerable requests
for either. Both resolved 11/16 revisions. Full conversations fell from
11 to 10. The short development question still fails. Keep the ordered
reader as the opt-in interface and retain the new weights for research.

All ten E pairs swap the two masked units in place. The shared judge
must swap its scores under that change when there is no history.
This leaves ten direction choices. The original baseline can see
only adjacent labels. After seeing these questions, predict that
choosing the closest label at any distance will equal or beat six
complete pairs on E but make more unsupported calculations. Abstain
on ties between roles and reuse the previous role for a bare count.
Use the relaxed guard and its vocabulary. Score without changing
either frozen report or any chat decision. This is exploratory.
