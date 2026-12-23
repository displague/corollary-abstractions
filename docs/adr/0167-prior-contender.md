# 0167. Keep the earlier operating point in the comparison

Reproduce the v0.28 experimental composition at `9884a2d` and the
v0.29 composed experiment at `591f721`. Both are withheld from default
chat. Keep the released answerer, settings, all checkpoint ledgers,
WordNet and the same four public tasks. Historical outputs cover
the ordered questions and grades. That run lacks per-item state
digests. Require current reply, state and paired grade fingerprints,
and compare all nine correct/wrong/unscored transitions.

The independently reported replay predicted 670 retained hits, 48
losses and 158 gains. Our first repeat agreed. This is open data.
Preserve every task's code strings. As a retrospective control, on
unscored current rows substitute the old grade. Expect 32 further
hits and 44 further errors. No grade may drive a chat decision.

## Additional comparison fixed before running

The two got 272 language items into both scored sets. Expect 86
old errors and 75 current errors there. That intersection conditions
on both decisions. Also hold each task's scored count constant by
uniformly thinning the larger answered set to the smaller count.
Report exact expected errors over all subsets at that coverage
and the two original rates. No resampling or cherry picking.
This is a coverage control only. It says nothing about choosing
which answers to keep via confidence. Freeze calibration and a
policy before trying to recover the losses on unseen cases.

Maintain the earlier [experiment](0091-requested-program.md)
as a contender with a fresh execution in the shared runner. Preserve
the original 22 profiles and score hashes separately. Keep old
checkpoints usable independently. Capture proposals from each
before final selection for a subsequent arbitration comparison.


## Results

The [repeat](../../experiments/results/prior_contender.json)
reproduced all anchors and predictions. The new composition gained
158 and lost 48. The losses include 16 SVAMP answers turned wrong,
13 turned unscored and 19 counting answers turned unscored. All
500 formal answers stayed correct. On language tasks, scored
coverage rose from 348 to 712 of 1,250. Errors among scored
answers rose from 37.36% to 53.93%.

The selected intersection has 86 and 75 errors respectively.
Under uniform thinning within tasks to 348 answers, expected
errors are 130 and approximately 137.78. These controls ask
different questions. Neither proves which reader would win at a
calibrated threshold. Substituting grades for unscored outcomes
would bring totals to 860 correct, 428 wrong and 462 unscored.
The 360 language hits would exceed the archived reference by two
on already opened material. There is no policy or benchmark win.

Use `python -B -S evaluate.py --saved` to inspect the frozen
contenders. For live replay follow [the full setup](../CHECKPOINTS-v0.29.0.md#replay-whole-conversations)
including the [v0.28 inventory and programs](../CHECKPOINTS-v0.28.0.md).
Install the sources [needed by the old loader](0091-requested-program.md)
too. `python -B evaluate.py --json` includes `prior_contender`,
with its own digest
`381b8191ab5e86dea3b7846df8de8431917ee0e0561d13f6a40da1d146240acb`.
Even in reverse replay this separate historical comparison uses
fixed source order to check old output hashes. It protects the
v0.28 operating point without folding it into the earlier 22.
The historical and composed clocks have different instrumentation.
Use neither to claim a change in speed.
