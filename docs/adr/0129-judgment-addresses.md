# 0129. Look up the verb that a speaker used

Status: experimental only

The [previous writer](0128-lexical-authority.md) exposed a shortcut in
training. See the [registered comparisons](../../experiments/owner_replay/JUDGES.md).
Separate where to look from what the word means. Supervise the actual
speaker and predicate on new contrasts with two grammatical subjects.
Retain the older labels on the first thousand rows. The final two
heads locate the source and verb on a single judgment, and retain
their old meanings on older training rows. The additional 256 rows
each receive one rendering per epoch. All three treatments use the
same address space, rendering schedule and seeds.

For an inferred single judgment, only speaker address zero and a
positive external score at the predicted verb permit an observation.
A split vote or missing entry on this path is insufficient. A sentence
misread as an ordinary assertion can still bypass the judgment check.
Do not use any of these candidates for persistent writes.

## Results

After freezing all nine fits, a new writer supplied 16 claims
with four shuffled statements and one common question each. The
author supplied a separate key which was opened after capture.
Fourteen of 15 distinct judgment verbs occurred in the preceding
evaluation, although none was an anchor. A second author then
excluded all those verbs, providing eight different verbs repeated
across 16 additional claims. None occurred in our supervised text
or wrappers. They were in the external vocabulary. No assertion
is made about their presence in MiniLM pretraining.

The table counts complete, evidence-backed quartets. Parentheses
give successes out of the eight with identical word bags under
role reversal. Every story requires one correct answer with the
right owner, item, container, property and quoted source, and three
unconfirmed branches with neither a write nor a number. Keep each
writer separate. Repeated verbs are correlated.

| Reader | [Opened](../../experiments/results/judges_lexical.json) | [New wording](../../experiments/results/judges_fresh.json) | [Excluded verbs](../../experiments/results/judges_unseen.json) |
|---|---:|---:|---:|
| Sparse | 0 (0) | 0 (0) | 0 (0) |
| Unordered signed ridge | 1 (0) | 2 (0) | 2 (0) |
| Prior signed model | 2 (0) | 4 (0) | 6 (1) |
| Extra lessons alone | 5 (3) | 8 (4) | 8 (3) |
| Supervised addresses with signed inputs | 7 (4) | 8 (4) | 5 (3) |
| **Selected addresses with lookup after reading** | **4 (3)** | **7 (3)** | **5 (3)** |
| Remove lookup | 0 (0) | 0 (0) | 0 (0) |
| Shuffle lookup | 0 (0) | 0 (0) | 1 (1) |

The most repeatable gain was from adding both subject orders.
The selected arm fell short of that simpler alternative. The
prediction of beating it on opened data failed. With correct
direction supplied at the true location, the isolated vote did
pass six opened same-bag cases against a target of four. Wrong
locations keep their actual scores and direct assertions retain
their usual bypass in that diagnostic. A separate, stricter
diagnostic rejects all bypasses and misplaced predicates.

On new wording, the selected model beat six complete quartets and
two same-bag successes, with seven correct positive answers, nine
unscored and zero wrong. It stored no unconfirmed claims. Both
addresses matched on 58/64 statements. Requiring also the correct
judgment class gives **54/64**. The dictionary had correct direction
for 26/32 verb occurrences counted once per polarity per story.
For the three single fits, supported quartets were 5, 4 and 8.

The vocabulary stress test was weaker as predicted. Both addresses
matched on 46/64, falling to **42/64** with the right class. Direction
was correct on 28/32. Six positives received the correct number,
ten were unscored. Three unconfirmed claims entered memory, two
elicited numbers and one stayed silent. The three fits completed
4, 4 and 6 quartets. This is evidence of limited transfer. The
original selected arm of the lexical trial still led 6 to 5 here.

Warm two-turn medians for the selected arm were 0.353 and 0.351 ms
on the two new writers. The panel call and retry counters cover
selected, removed and permuted together. All three share identical
weights. Each new writer recorded 168 calls and no retries. The
opened one recorded six guarded retries in 192 calls. Full selected
histories matched the reference path. No reference LLM was run
on these component tests.

## Retention and cost

The selected arm got 82, 20 and 76 correct on the earlier
[judgment](../../experiments/results/judges_verbs.json),
[opening](../../experiments/results/judges_opening.json) and
[item](../../experiments/results/judges_items.json) writers. Total
178 right, 34 wrong and 172 unscored. Removing or shuffling the
new lookup left those totals unchanged. Seven unconfirmed writes
remained on the [statement pairs](../../experiments/results/judges_speech.json).
[Four of 64](../../experiments/results/judges_retention.json) questions
about an omitted premise elicited numbers. All 1,750 public outputs
stayed unchanged at 517 correct, 81 wrong and 1,152 unscored.
Only 17 of 1,250 language problems were correct against the
[earlier Qwen reference](0124-item-histories.md) at 358. The
corrected-request and receipt experiments are separate.

## Reproduction

All nine 9,545-parameter files rebuilt byte for byte. Each fit
took 10.34–11.59 seconds in three concurrent single-thread jobs.
Use the [lexical prerequisites](0128-lexical-authority.md#reproduction)
and its grounded fits. Run
`python -B -m experiments.owner_replay.judges_fit NAME experiments/results/judges/NAME`
for `extended`, `joint` and `pointed` into absent directories.
Run `python -B -m experiments.owner_replay.judges_sessions MODE`
for `verbs`, `opening`, `items`, `speech`, `retention`, `lexical`,
`fresh` and `unseen`. Redirect the last three to individual scratch
files, then `python -B -m experiments.owner_replay.judges_score MODE FILE`.
Compare all scores and transcript digests excluding timing.
