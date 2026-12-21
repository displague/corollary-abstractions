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
