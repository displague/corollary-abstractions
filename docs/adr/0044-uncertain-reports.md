# Where does the uncertainty live?

Start from `b3521e3`. The contrast reader got 11/24 speaker pairs
on AF/AG, including zero of eight uncertain pairs. The three
panels each got only 3/16 individual uncertain reports exactly
right. Before changing training, separate the joint label from
the five word positions. Use the existing three panels and their
three seeds each. This is an audit of frozen models on earlier
data and matched constructions, with no new blind score.

## Predictions

On the 16 existing turns, predict at least ten confident sets of
positions but fewer than eight confident joint labels for contrast.
Require a majority for the entire set of positions and a majority
for the entire label separately. Then preserve the original
whole-reading majority for the actual decision. Compare with
supplying just the expected label or just the expected positions
inside each fit before voting. Require the same thresholds for
the remaining learned component. Count raw proposals, exact
validated meanings, actual writes and clean reversals separately.

Construct 12 paired frames per cell crossing the source's
attitude with a modal in the reported content. Compare a plain
report, a tentative reporter, a reported possibility and both.
Keep the names and amount fixed across every frame. Reverse roles
without switching mention order. Include the plain frame as the
baseline. A fixed speaker by position cannot get both readings.
Expect at least eight plain pairs to pass for contrast. Predict
at least four fewer pairs on the reported possibility than on a
tentative reporter with no modal. Predict no more than half the
pairs pass with both cues. Test with empty and established memory.
Expect no writes for contrast but count unsupported readings
independently of changes to the store.

These are projections onto the existing coarse label. “Bo guesses
Amy's box can hold eight” and “Bo says Amy's box might hold eight”
have a different source of uncertainty. Their interpreted action,
attribution and item slots alone cannot tell them apart. Measure
how much the current interface can support before proposing a
finer distinction. Keep the original evidence and record any
missed predictions.
