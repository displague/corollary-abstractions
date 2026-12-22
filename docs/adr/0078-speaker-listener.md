# 0078 — Learn both ends of a report

## Registered before fitting or opening the new examples

[0077](0077-report-direction.md) missed every fixed-name reversal.
Train a small replaceable reader for reports with two participants
and one owner's capacity. Give it six token addresses to predict
(object, unit, number, owner, speaker, listener) and a decision to
handle or defer. Compare the same architecture with ordinary word
IDs and capitalization, with and without 15 external verb-domain
bits from the existing Open English WordNet archive. Preserve all
senses. No verb-to-role table, phrase tests, Ollama, task-specific
dictionary edits or input name list. Only the caller may interpret
the pointers. A report never grants permission to save the limit.

Use paired reversals in both voices, both sentence placements, and
negative examples. Fix seeds 11, 23 and 47. Require two identical
complete proposals and valid addresses. Run all fits. Keep the
existing default. The earlier 48 pairs are now development material.
Predict at least 32/48 complete pairs for each arm on that material.
Recheck the 240 linked statements for spurious interventions.
Predict at least one false activation before validation.

Two independent authors each supplied 12 unseen families. Inputs
remain unopened until the fits, scorer and historical results are
frozen. SHA-256 in author order:

- c51ab5a67b6234e881a70542bb0355430064e1ec8bb8d928ae2e0dbbebd10d00
- ea42aa9b06f11dba0f3921bfe0bdb06e64d805e314904f8a0573c78d185fa68c

A places a passive report first. B places an active report last.
Each family has two name orders, each requiring both verb orders.
Check identical word bags and name addresses. Count training
overlap, actual verb coverage and collisions of the model inputs.
A fixed participant choice scores zero complete pairs. Also give a
control both name locations and the external verb domains to test
whether lexical evidence alone can select the source. Score joint
raw readings per seed and panel. For a live success require the
correct visible report and evidence, no writes, and three correct
follow-up answers in both empty and preloaded chats. Keep unreadable
turns in the denominator. Count wrong attributions separately.

Predict the external arm completes at least 8/48 new pairs and
beats the closed vocabulary. Expect some identical encodings even
with the dictionary. Estimate how often speaker and listener
both change correctly independently of the capacity pointers.
These two cohorts confound voice, author and sentence order.
No model selection or promotion from this trial.

## Frozen development result

Train from seed 78001. Each of 3,200 groups provides two active
and two passive statements with exchanged verbs, two contexts
with extra people but no unique speaker/listener pair, and two
earlier qualifier examples. Mask quantity identity, keep capitals
and use a 152-word task vocabulary with 35% word dropout. Each
fit has 18,383 parameters, a bidirectional GRU, a binary gate and
six address distributions. Eight epochs per seed on CUDA took
21.78 s overall including construction and reload checks. Save
the six fits separately, each about 80 kB. Neither training
encoding contained conflicting labels. WordNet gave 24,600
distinct inputs compared with 20,907 without it.

[Historical replay](../../experiments/results/participant_history.json)
uses the normal lessons stack behind each reader. Compare with
the recorded 0077 result for a different stack that only had to
name the speaker. That stack completed 0/48 pairs. A pair here
requires both directions under **both** starting memory states.

| Familiar verbs | Both people /48 | Six addresses by seed | Complete /48 | Complete families /24 |
|---|---:|---:|---:|---:|
| Closed | 48 | 46, 48, 48 | 48 | 24 |
| External | 48 | 44, 48, 46 | 46 | 23 |

Both beat the registered target. No writes or wrong speakers
occurred. In “Fully loaded, Noel's pavetol carries 23 tons” two
external readers chose Fully as owner. The lexical control alone
gets both directions in all 48 comparisons given the locations
of both verbs and their corresponding names. It scores only
direction. These are familiar constructions and familiar verbs.
No encoded evaluation row was also a training row.

One of 240 earlier linked statements was unreadable. The closed
and external panels proposed roles on 3 and 15 of the other
239 respectively. Validation rejected all of those proposals.
No previously correct interpretation on those statements was
lost. This is a statement check, not a retention claim for
the rest of the system.

Review before opening identified two limits. In training, the
non-numeric sentence contains two instances of “by” or ends in
“it” exactly on the 12,800 positives. That post hoc diagnostic
cannot pick the source and is absent from inference. Also the
reader can assign roles even to “Sam did not report it, but Jane
heard it.” An initial affirmative paraphrase overstated the
evidence. We changed the visible reply and scoring together to
report proposed roles and the linked quantity, added an explicit
warning and replayed the same six checkpoints. No stance is
learned here. The internal report assumes an affirmative claim.

Use the [Open English WordNet 2025 archive](https://en-word.net/downloads/english-wordnet-2025-json.zip)
(CC BY 4.0, Open English WordNet contributors) pinned in the
[manifest](../../data_sources/manifest.json). Local index only.
Union verb senses by spelling, add regular inflections and keep
the supplied forms. 35,273 spellings cover all 15 domains and
14,084 have multiple domains. Both irregular checks passed and
all 20,434 alphabetic synset members carried the expected flag.
Initial construction took 334 ms and repeat access around 9 ms.
This lookup is empirical. Ambiguity and overgenerated spellings
are real limitations.

## Unseen conversations

Frozen at `42e5697`, both author hashes matched before consolidation.
All 25 distinct verb spellings in the [new cases](../../experiments/results/participant_cases.json)
are absent from the participant training text and present in WordNet.
All turns parsed and none duplicated an encoded training row.
The [offline trial](../../experiments/results/participant_trial.json)
disables network connections, local generation and backpropagation.

| Fresh pairs /48 | Closed | External |
|---|---:|---:|
| Identical inputs demanding different roles | 48 | 0 |
| Correct six addresses by seed 11, 23, 47 | 0, 0, 0 | 20, 23, 22 |
| Complete in both states, passive first /24 | 0 | 14 |
| Complete in both states, active last /24 | 0 | 6 |
| Complete across both name orders /24 families | 0 | 10 |
| Individual successes per memory state /96 | 28 | 50 |
| Wrong speakers per memory state /96 | 35 | 15 |
| Wrong listeners per memory state /96 | 28 | 6 |
| Unauthorized writes per memory state /96 | 0 | 0 |

The gain prediction held and the predicted residual collisions
failed. The external vote got both people right in 20 pairs and
completed all 20, including all three subsequent questions. The
failure of the closed reader is forced by its input. WordNet makes
the task possible. It supplies prior knowledge of those words.

A control given the two verb positions and their corresponding
names can score each domain by how much more often it accompanies
a training speaker than a recipient. Summing those differences
and choosing the higher total got **42/48** directions, compared
with zero for a fixed name. This control cannot locate the verbs
or answer questions. The remaining gap warrants an experiment
learning where the verbs and participants are. Do not infer general
language comprehension or a causal difference by voice. Some
swaps are pragmatically strained, especially “dictated” following
“transcribed”, and “recorded” need not imply listening.

## Reproduce

With the [lesson dependencies](../DESIGN-external-verbs.md#reproduce)
and pinned WordNet archive in place, start with the archived
participant fits for exact replay. Use `python experiments/train_participants.py --device cuda`
only for a new build in an empty checkpoint directory. Independent
retraining can change the hashes. The public chat option checks
the hashes recorded in the development replay. The six original
fits are retained locally for the next checkpoint release.

```powershell
python experiments/participant_trial.py --history --check
python experiments/participant_trial.py --check
python chat.py --participants
```

Replay took 23 s and 18 s respectively on one CPU thread.
The default chat is unchanged. This option does not infer who
“I” or “you” refers to across turns, remember a conversation
between other people, or distinguish a denial from an assertion.
