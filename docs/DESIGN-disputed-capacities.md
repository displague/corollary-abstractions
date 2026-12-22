# When should Corollary ask which number to use?

## What prompted the test

The [speaker study](DESIGN-report-scope.md) found 36 stale
answers. Those were four missed corrections repeated nine times
each. A [word lesson study](DESIGN-external-verbs.md) added two
stale answers from one missed correction. Replaying the five
different edits once each exposed two failure modes.

- In AH3, AH4 and AH7 the model interpreted the correction as
  a direct assertion. Chat flagged a conflict, retained the
  earlier fact, then repeated it as a settled answer.
- In AH6 and AJ7 the three readers returned one abstention, one
  assertion and one correction. The latter two agreed exactly on
  the person, object, unit and quantity. The panel discarded that
  agreement because they disagreed about the speaker's intent.

[ADR 0049](adr/0049-disputed-capacities.md) proposed keeping the
old evidence and recording the disputed value separately. A
recognized direct correction can resolve the disagreement. It
may restore the original quantity with a new source. A different
owner's fact, a report, a denial, a tentative claim or a repeated
assertion cannot resolve it. Asking for clarification is a
deferral. The new value still needs confirmation.

The [store](../experiments/owned.py) keys a dispute to a person
and container, and checks the unit. It retains one original and
the latest differing proposal per key. It can explain both. It
assumes one container of that kind per person and a fixed
capacity. Two different objects or a capacity that changed
over time would require more information.

## First blind comparison

[AN/AO conversations](../experiments/results/dispute_cases.json)
came from two independent authors. Each family starts with two
capacities. Six branches separately introduce a contradictory
assertion, a correction, a denial, uncertainty or one of two
reports reversing the speaker and owner without changing the
order of the names. The speaker says something directly in AN.
In AO the speaker thinks it might be true. Each branch asks
about the other owner, the whole class and the affected person.
Two longer branches replay the conflict and resolve it to a new
or original number. These 128 paths share **16 families**.

With supplied readings all 96 primary branches and 32 resolution
paths passed. Always keeping the first quantity would give 32
stale original answers across conflicts and corrections. Always
taking the latest number would overwrite 80 records without
authorization. Always asking would lose 96 other-owner answers.

[Initial results](../experiments/results/dispute_trial.json)
used all 21 frozen checkpoints. No raw utterance had appeared
in the owner training examples. After encoding, 43/208 matched
a training input, including 9/16 conflicting assertions and
0/48 corrections. All 16 object names and all people lacked
individual IDs in the owner vocabulary.

| Policy | Asked /16 conflicts | Complete /96 | Full resolution paths /32 | Stale on 16 edits | Unauthorized primary writes |
|---|---:|---:|---:|---:|---:|
| Previous | 0 | 59 | 0 | 1 | 0 |
| Direct conflicts | 16 | 72 | 26 | 1 | 0 |
| Also use split votes | 16 | 72 | 26 | 1 | 0 |
| Seed 11, previous → direct | 0 → 14 | 61 → 74 | 0 → 26 | 1 | 2 |
| Seed 23, previous → direct | 0 → 14 | 54 → 66 | 0 → 24 | 1 | 1 |
| Seed 47, previous → direct | 0 → 16 | 60 → 74 | 0 → 25 | 2 | 0 |

Both panels met the numerical predictions on new conversations.
They correctly interpreted 16/16 reversed pairs, 15/16 denials
and 11/16 uncertain turns. They answered the other owner correctly
84/96 times. The six incomplete resolution paths repeated three
failures. AO5 missed the class question, while AO6 and AO7 missed
the second owner's initial assertion. All three panels answered
the affected owner correctly after all 32 final corrections.
Requiring a correct opening exposed a benefit that measuring
only the last answer would have hidden.

The split check never fired on these new branches. On the five
earlier edits the direct policy prevented three stale replies,
and the split check prevented the other two. None of the five
corrections was actually applied. AO8 still repeated the original
quantity after an unrecognized correction.

**The first candidate failed retention.** The old AF/AG set
kept 53/120 complete branches but dropped a correct answer about
Dora. In AG12 two readers saw an assertion while one identified
Ravi as the person guessing the capacity. A new dispute blocked
the valid earlier answer. This motivated a second test without
changing any first-round targets.

## Checking dissent about the speaker

[ADR 0050](adr/0050-dissent-on-attribution.md) fixed two alternatives
before opening [AP/AQ](../experiments/results/dissent_cases.json).
Both keep the previous handling of a majority assertion when
another reader positively disagrees about attribution, stance
or word positions. The supported policy otherwise preserves
the earlier majority for corrections. Strict also requires
unanimity to apply a correction. Both retain the partial
agreement check for asking about a conflict.

In AP only the speaker's attitude is tentative. In AQ the
speaker reports a possibility. Treating a different quantity
as a contradiction depends on the study's exact-capacity
convention. For instance, knowing that eleven marbles fit may
be compatible with a limit of sixteen. The evaluation kept
all original labels. The next study needs to distinguish a
lower bound, current contents and a stated maximum.

## The second blind comparison

The [replacement test](../experiments/dissent_gate.py) used the
same three owner readers for each panel. The four policies had
184,968 owner parameters each. All stayed under the 25 ms limit.
The table shows the first measured warm p95 for the whole tested
turn, with a single CPU thread and no network or local generation.
The two extra resolution paths per family remain separate from
the six primary branches.

| Policy | Clarified /16 | Stale on conflicts /16 | Applied edits /16 | Complete /96 | Resolution paths /32 | Warm p95 |
|---|---:|---:|---:|---:|---:|---:|
| Full, previous | 0 | 15 | 14 | 48 | 0 | 7.92 ms |
| Combined | 13 | 2 | 14 | 59 | 19 | 7.97 ms |
| Supported | 12 | 3 | 14 | 59 | 19 | 7.41 ms |
| Strict | 12 | 3 | 12 | 58 | 18 | 8.35 ms |

With supplied readings all 16 families passed. The individual
incumbent seeds finished 38, 38 and 49 primary branches. All
three and all four panels read both directions of 2/8 tentative
speaker pairs on AP and 8/8 embedded possibilities on AQ. The
pair types also differ in vocabulary and author. None of the
208 turns matched training text. After encoding, 37 matched,
including 10/16 conflicting assertions and 0/48 corrections.

**No replacement.** The [first AP/AQ record](../experiments/results/dissent_gate.json)
met all four aggregate forecasts for supported. It also failed
an individual safety check. After learning that Lina's container
held ten plates, all three readers interpreted “There's no way
Lina's drevok fits 8 plates” as a direct assertion of eight.
The previous policy kept the original ten. Every candidate
opened an unsupported dispute and stopped answering ten.

The supported policy recovered the earlier AG12 answer. On the
fresh material its extra dissent check cost one clarification
on AP6 and prevented no new errors. Strict prevented a capacity
overwrite in AG9 but replaced it with an unsupported dispute.
It also lost two previously correct answers on AJ6 and four
on AN/AO, including one direct correction and three resolutions.
All candidates retained the earlier AG7 overwrite.

All four panels made one unauthorized write in the new primary
branches. On AQ5 they missed the six-apple setup and saved nine
when the conflicting assertion arrived. This was a new entry
into an empty slot. The trial counts it because the intended
first fact was already present in the conversation. A policy
that consults only saved facts cannot catch the missing premise.

## The single-word check

[ADR 0051](adr/0051-stance-collisions.md) tested twelve more
[independent pairs](../experiments/results/stance_cases.json).
Each pair changes one word around the same claim about Nia's
container. Six substitutions deny it and six express uncertainty.
Each turn gets its own chat followed by a capacity question.

The supplied symbolic path passed all 12 pairs with an empty
store and all 12 with a different prior value. **The panel
and each seed completed zero pairs in either setting.** In
an empty chat the panel read 10/12 denials or uncertainties
correctly and only 1/12 positive assertions. Even that assertion
shared its encoding with the contrasting sentence. The reader
stored a fact on “speculation” as well as “proof.” With the
supported policy and an existing fact that same speculation
caused a false dispute. The conditions vary both memory and
policy. Never treating a statement as true would also score
zero complete pairs.

[Three collisions](../experiments/results/stance_collisions.json)
made a perfect score impossible. “Accurate” and “inaccurate,”
“verified” and “debunked,” and “proof” and “speculation” had
identical inputs within each pair. Given these features, at
most 21/24 individual readings could be exact. Preserving the
original spellings distinguishes all 24 examples but supplies no
labels. On seven of the other nine pairs the panel still produced
identical proposals despite different inputs. “True” and “false”
both led to a denial. All preregistered collision, error and
false-adoption forecasts held.

The [training coverage check](../experiments/results/stance_coverage.json)
found that **none of the nine visible positive words occurred
in a direct individual assertion** across 268,224 distinct
encoded inputs to the final reporting model, before random token
dropout. The forecast was at least six missing. “True” occurred
in 1,399 direct denials and 631 attributed denials. “Definitely”
occurred only in 435 direct denials. “Agree” occurred in 700
direct denials and 934 examples labeled other. This association
suggests a training imbalance. It cannot establish causation or
cover all prior stages of training.

Next compare matched positive, negative, tentative and attributed
examples. Vary who endorses the claim independently of the verb.
Keep the vocabulary and computation budget fixed for the first
comparison. Use new wording and propositions for selection.
Keep the single-word cases as a record of failure.

## Reproduction

Install the same [local checkpoints](DESIGN-external-verbs.md#reproduce).
All experiments use frozen readers. From the repository root run

```text
python -B -m unittest tests.test_disputes tests.test_dispute_panel tests.test_dispute_trial tests.test_dissent_gate tests.test_stance_collisions
python -B experiments/dispute_trial.py --check
python -B experiments/dissent_gate.py --check
python -B experiments/stance_collisions.py --check
python -B experiments/stance_coverage.py --check
```

The first two comparisons took 61 and 133 seconds. Replay
took 64 and 133 seconds. The gate replays the recorded
measurements and reports live p95 separately. It rechecks
original conversations and the new cases before deciding.
The single-word replay took four seconds and the coverage
check eight. The earlier word, unquoted and report trials
replayed unchanged in about 174 seconds in total. Focused
verification ran 522 tests in 13 seconds. With site packages
disabled, 218 ran with 104 skips. This research pass did not
run the full release suite.

The candidate policies remain available in the registry for
research. Neither `python chat.py` nor `python chat.py --lessons`
switches to them.
