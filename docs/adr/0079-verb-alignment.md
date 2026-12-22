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

## Independent test

Code, fits and opened results were frozen at `b8673ff`.
Both original author hashes matched. [C and D](../../experiments/results/alignment_cases.json)
contain 40 distinct verb spellings absent from both training sets
and A/B. All were found in WordNet. All objects were new. No
unreadable or previously encoded message. [Full results](../../experiments/results/alignment_trial.json)
keep both starting states and individual decisions.

| New pairs /48 | Earlier external | Direct | Aligned |
|---|---:|---:|---:|
| Exact addresses by seed | 6, 14, 10 | 16, 6, 10 | 18, 10, 12 |
| Complete C /24 | 0 | 2 | 2 |
| Complete D /24 | 12 | 6 | 10 |
| Complete both orders of names /24 families | 6 | 4 | 6 |
| Complete pairs | 12 | 8 | 12 |
| Majority gate active /96 | 74 | 58 | 64 |
| Wrong speaker per memory state /96 | 19 | 25 | 21 |
| Wrong listener per memory state /96 | 10 | 10 | 12 |
| Unsupported writes /96 | 0 | 0 | 0 |

The predicted win failed. The aligned reader matched the earlier
reader and missed the minimum of 16. Its three seeds beat their
matched direct controls individually. It found both name-verb
links on 62/96 statements. Two votes split and 32 deferred.
The supplied-location control got 40/48 directions as expected.
Fixed name got zero. “Uploaded” and “downloaded” had identical
verb-domain bits and no distinct IDs. Both name orders collided
for every reader. No further training on this representation
can solve that pair.

These examples include written, signed and nonverbal exchanges.
“Listener” is the intended recipient or observer. Some exchanges
are ambiguous, such as a person opening an email before another
forwards it. English capacity wording and report placement also
changed. Keep the earlier experimental option. No replacement.

## Diagnostic registered after opening

The earlier external panel got both people correct on 24 pairs
under the complete proposal vote but completed only 12. Count
the cases where at least two seeds agree on **both** correct
people in **both** directions independently of the other fields.
Expect at least four more such pairs than with complete-proposal
agreement for the aligned reader and at least twelve cases where
the name of the object or owner lacks a correct majority. This is
an analysis of recorded votes only. It cannot earn chat credit.

### Object selection hid correct participant votes

`python experiments/participant_projection.py` recomputes the
diagnostic from stored proposals without fitting, running chat
or changing any response. At least two of the three fits must
agree jointly on both people for each side of the reversal.
No mixing a speaker from one proposal with a listener from another.

| C/D pairs /48 | Earlier external | Direct | Aligned |
|---|---:|---:|---:|
| Correct people within a complete proposal vote | 24 | 10 | 18 |
| Correct people when voting on those two fields alone | 26 | 16 | 26 |
| Of those, missing a correct majority for the object | 14 | 8 | 14 |
| Of those, missing a correct majority for the owner | 0 | 0 | 0 |
| Actual complete chats | 12 | 8 | 12 |

Both diagnostic predictions held. The projected score is **not**
what the chat interface achieves. The learned choice of object
can fail even with unanimous participant votes. On C1, “At the
window, Lucy mouthed the words as Eli deciphered them. Nina has
a vorpella that holds 18 marbles.” all three earlier external
models linked the marbles to Nina's window. Next test independent
measurement and participant readers with competing objects on
both sides. Check that an intervening report still withholds
the measurement. Preserve all wrong attributions in that test.

### Reproduce

Use the [0078 dependencies](0078-speaker-listener.md#reproduce)
and six additional alignment checkpoints retained for the next
release. Fresh fitting uses `python experiments/train_alignment.py --device cuda`
in an empty alignment checkpoint directory. Exact replay requires
the original files.

```powershell
python experiments/alignment_trial.py --history --check
python experiments/alignment_trial.py --check
python experiments/participant_projection.py
```

A one-thread replay took 27 s for development and 21 s for
C/D. These are experiment checks. They do not replace release
verification. This comparison does not turn on new chat defaults.
