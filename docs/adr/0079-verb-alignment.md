# 0079 — Learn which verb belongs to which person

## Registered after opening 0078, before fitting or reading C and D

With verb and name locations supplied the [domain comparison](0078-speaker-listener.md)
got 42/48 reversals. A chat reader using the same external domains
completed only 20. Test a decomposition. Learn the locations of
the two names, the verb associated with each and four measurement
addresses. Use the difference in training domain counts between
source and recipient to orient these two learned links. Ties
abstain. No candidate locations, part of speech annotations, gold
roles or phrase rules at inference. This tests dependencies in a
restricted order where the first verb belongs to the first name.
It cannot establish general parsing.

Compare the frozen external reader, a direct six-address reader
trained on revised data, and the aligned eight-address reader
on those same data. Use all three seeds per reader. Exclude the
training report verbs from the learned ID vocabulary of both new
readers. Vary the surrounding language. Include uncertain or
denied contexts with the same surface cues as affirmative examples.
Recheck linked controls. The first two studies' inputs are now
development examples. Predict at least 30/48 complete reversals on
opened A/B for the aligned reader and at least 40/48 on “said”
versus “heard”. Expect some false interventions.

Two independent authors reserved new verbs, new objects and the
other combinations of voice and placement. C uses active reports
before the measurement. D uses passive reports after it. Check
these SHA-256 values before reading:

- 3e41308d7109da1224a39b0eef26d1f45bd1cbd4c5197c51437ff4f8362dd5a1
- 1790b6db46d73cfea8668354f5e134281f3995600d762a9d6ea20386dd2438e6

Use the complete conversation scoring from 0078 unchanged, including
both name orders and both memory conditions. Report per-seed
address accuracy, the privileged comparator, gate errors and
wrong attributions. Predict the aligned reader will beat both
direct readers with at least 16/48 complete new pairs. Expect the
privileged control to beat it, and no unauthorized write. Do not
promote from this study. Preserve all six new fits.

## Development result

[Replay](../../experiments/results/alignment_history.json) on the
opened cases. Both new readers received byte-identical inputs in
the same order, with 1,600 positives in each placement, voice
and direction cell. No conflicts across 25,340 distinct encodings.
The 18 supervised report verb spellings have no task ID. The
domain preference is unchanged from 0078. The direct network has
17,423 parameters, the aligned network 17,553 plus 15 learned
domain differences. Six fits took 20.79 seconds combined on CUDA,
including generating data and verifying reloads. Training from the
same seed on CPU may draw different batch orders across arms.

| Opened pairs /48 | Direct by seed | Direct live | Aligned by seed | Aligned live |
|---|---|---:|---|---:|
| Said and heard | 46, 48, 46 | 46 | 48, 47, 45 | 47 |
| A/B | 32, 26, 21 | 26 | 30, 31, 35 | 30 |

Both aligned thresholds held. On A/B the aligned panel got all
six addresses on 31 pairs. Follow-up questions cost one pair.
It located both person-verb links on 79/96 statements, with 10
gate deferrals and seven splits. In each starting state it gave
18 wrong speaker credits, up from 15 for the earlier external
panel. No writes. Among the 239 readable linked controls the
direct and aligned majority gates fired twice and once, but
neither panel proposed roles. The false intervention prediction
failed. These isolated controls do not establish safe fallback.

The prior training shortcut no longer identifies reports. Its
surface signals are shared with hedged contexts. Simple cues
still exist. All 12,800 training positives have a local alignment
that can be reconstructed with capitalization, vocabulary membership
and fixed offsets. The 6,400 hedged negatives have distinctive
sentence openings. Neither diagnostic runs in chat. Test crossed
dependencies and matched affirmative and negative openings next.
