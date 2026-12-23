# 0124. Test a named item through four ordinary Chat turns

Keep the reader experimental. It gets **56 of 128** final quantities
right, up from 24 with the prior joint reader. Independent reading
puts Qwen at **77 of 128**. Corollary is faster and gives fewer
wrong answers but answers much less often. Neither system completes
all eight variants of any story.

## What improved

The candidate pairs two three-seed votes with a 35,273-word
external dictionary. One identifies a speech act and two speakers'
verbs. The other locates the owner, container, counted noun and
amount of an observation and predicts whether it is a limit.
A learned sparse classifier handles the question property. An
exact match requires all three named roles to occur, in any order.
An accepted revision keeps the original source and adds the new
statement. It does not resolve synonyms, pronouns or word order
by this matching operation. No new phrase rules or public switches.

Dina may put 14 lanterns in a crate and eight in a chest.
When Gareth opposed raising the chest limit to 11 but the user
approved, the candidate updated eight to 11 and cited both
statements. It had failed to store the crate limit. Testing only
the chest would have hidden that loss.

| Final quantities | Strict right | Reviewed right | Reviewed wrong | No clear answer | Coverage | Warm median / p95, ms |
|---|---:|---:|---:|---:|---:|---:|
| Plain Chat | 0 | 0 | 0 | 128 | 0% | 0.178 / 0.364 |
| Previous joint | 24 | 24 | 4 | 100 | 21.9% | 0.486 / 0.702 |
| Item reader | 56 | 56 | 16 | 56 | 56.3% | 0.591 / 0.832 |
| Ignore item on retrieval | 46 | 46 | 14 | 68 | 46.9% | 0.578 / 0.840 |
| Earlier modifier training | 52 | 52 | 16 | 60 | 53.1% | 0.623 / 0.869 |
| Other speaker | 54 | 54 | 18 | 56 | 56.3% | 0.619 / 0.860 |
| No dictionary | 54 | 54 | 18 | 56 | 56.3% | 0.576 / 0.817 |
| Shuffled dictionary | 56 | 56 | 16 | 56 | 56.3% | 0.574 / 0.825 |
| Qwen | 42 | 77 | 45 | 6 | 95.3% | 6,687 / 11,497 |

The [report](../../experiments/results/items_fresh.json) includes
all 16 stories, every variant, gain and loss counts, timing,
coverage, controls, output digests and differences between the
two grading methods. Each question and distinct reply was read
with system identity hidden. Two independent model reviewers split
347 entries, 173 and 174. This is single review per entry, not
a measure of reviewer agreement. A clear final number qualifies
even if wrong or surrounded by other numbers. Ambiguity and
truncation are unscored. Strict scoring accepts a single unsigned
integer in the final reply. It missed clear answers where Qwen
explained a change with both numbers. Qwen reached the cap on
8 second turns and 24 third turns. Keep these sessions in the
denominator. No final answer reached the cap.

Of 32 sessions per contrast, the selected reader got 18 where
only the owner differed, 16 for container, 12 for item and ten
when all three differed. The item-removal control got zero of the
12 item-only hits and gained two elsewhere. Both preregistered
improvement thresholds passed. Individual noun seeds got 52,
56 and 50. The 32 crossed user-judgment pairs all collapsed to
identical encoded sequences with the bystander's verb fixed.
The external lookup can still see the original words. Three of
16 user verb forms appeared in earlier contrast families, covering
22 of 64 branches. This is not a wholly unseen-verb test.

## What broke

Only 16 of 32 openings were stored with every correct role. Five
more were stored incorrectly. Of the 56 correct final numbers,
50 had the correct binding, ordered source occurrences and exact
quoted basis. No setup edits. The candidate applied just 2 of
32 approved changes against 26 for Qwen after review. It answered
18 of 32 rejected changes correctly against eight for Qwen.
All 16 wrong candidate answers involved an approved change.

The candidate attempted to treat 16 proposals as observations.
Twelve were stored, including six rejected proposals. No edit
of an existing record followed a rejection. Without the target
opening, it inserted all 16, including eight rejected proposals,
and produced four numbers about the missing target. Zero edits
alone would have missed all of these. The other target received
36 correct answers, 28 abstentions and no wrong numbers.

The no-dictionary arm got no changed quantities right, as predicted.
Shuffling the dictionary produced the exact same transcripts as
the selected reader. The two correct changes therefore give no
convincing evidence that it uses word meaning reliably. When
supplied with the right user verb, MiniLM scored the correct
direction 62 times out of 64, missing two entries. The live
reader found the user's verb just 20 times. Always keeping known
initial amounts scores 96/128 **given** the correct facts and
question addresses. That shortcut has information missing from
the actual chat.

## Localize the loss before retraining

The [registered diagnostic](../../experiments/owner_replay/ITEM_DIAGNOSIS.md)
repeated the untouched histories, then supplied correct labels to
individual stages. These are privileged [repair measurements](../../experiments/results/items_diagnosis.json).
They do not compete with Chat or Qwen.

| Supplied readings | Right | Wrong | Unscored | Correct changed /32 |
|---|---:|---:|---:|---:|
| None | 56 | 16 | 56 | 2 |
| Opening speech acts and absent judgments | 84 | 20 | 24 | 6 |
| Initial noun roles, numeral and property | 58 | 18 | 52 | 2 |
| Revision act and judgment addresses | 68 | 4 | 56 | 14 |
| Question property | 56 | 16 | 56 | 2 |
| Opening and revision decisions | 98 | 6 | 24 | 20 |
| All four | 126 | 2 | 0 | 30 |
| All four plus true judgment signs | 128 | 0 | 0 | 32 |

The mean contribution over all 24 repair orders was 33.17 answers
for opening acts, 16.83 for revision decisions, 11.17 for noun
frames and 8.83 for questions. These values distribute interactions.
Opening authority led as predicted. Revision alone gained 12,
exceeding the prediction of fewer than eight, and prevented the
12 mistaken insertions. Both upper checks matched expectations.
Prioritize a learned distinction between an observation and a
proposal, with negative examples for denials and reports. Simply
admitting more observations added wrong answers.

## Retention and resources

The two earlier writers went from [88 to 80](../../experiments/results/items_verbs.json)
and [22 to 12](../../experiments/results/items_opening.json).
Two earlier correction cohorts went from 52 and 33 to 48 and 34.
[Optional roles and vetoes](0125-optional-container.md) did not
solve the unauthorized writes. The [retention report](../../experiments/results/items_retention.json)
keeps all 1,750 public outputs unchanged, with 517 right, 81
wrong and 1,152 unscored. It keeps 11/16 scripts complete despite
five changed replies. The runner and pace probes mentioned 5/5
and 4/4 expected quantities. The recipe gave 16 eggs but missed
the three-egg follow-up. The [earlier public reference](../RELEASE-v0.28.0.md)
got 501/1,750 with its shared prompt and 358 of 1,250 on the two
language tasks against 17 for this reader. The public aggregate
depends on 500 exact formal answers. It is no general benchmark win.

The first complete session took 0.617 ms versus 7,506 ms.
Across 128 sessions, 0.078 CPU wall seconds versus 914.32 GPU
wall seconds yielded 1.39 versus 11,874 ms per reviewed correct
answer. Hardware and response lengths differ. Qwen loaded in
4.45 seconds and peaked at 3,180,721,152 allocated CUDA bytes
on a laptop RTX 5080. The standalone candidate uses six 9,545-parameter
fits across two votes, 270,696 checkpoint bytes total, plus
a 1,439,593-byte external table. These sizes exclude ordinary
Chat, runtime libraries and the separate embedding model used to
build the table. No embedding inference runs per turn.

Three [standalone processes](../../experiments/results/items_cost.json)
reproduced all candidate replies and histories. After imports,
setup took 605–616 ms including 354–358 ms qualifying the panels.
The comparison harness spent over 1.5 s just preparing its several
reader variants. Standalone first sessions took 2.56–2.69 ms,
warm medians 0.556–0.562 ms and p95 0.803–0.831 ms. Reset added
0.50–0.51 ms at the median. All 384 judgment and 200 noun calls
per run completed without fallback. In the separate audit,
640 tokenizations took 1.53–1.56 ms total. Process time including
imports, 128 sessions, resets and a second traced pass was
2.69–2.77 seconds. Both [cost predictions](../../experiments/owner_replay/ITEM_COST.md)
for setup and the warm median held. The 128-session comparison
reproduced all 11 methods' transcripts and ten candidate histories.

## Reproduction

The [protocol](../../experiments/owner_replay/ITEM_CHAT.md) and
the implementation froze at `a262c96`. A separate author wrote
16 stories after the freeze and an independent annotator keyed
them. Each session has two observations, a proposal with two
judgments and a question. Each alternative starts with the same
two observations. Two judgments vary independently across four
alternatives and we reset for each of the two questions. Thus
128 sessions share only 16 independent story settings. They are
written tests, not a random sample of human conversations.

Use the [balanced models](0122-balanced-items.md), the
[earlier readers](../READER-STATUS.md) and the pinned offline
verb dictionary. Use a fresh directory for the local transcripts.
The reference uses the cached Qwen2.5-1.5B-Instruct snapshot on
CUDA. It receives the same four user turns in sequence with its
own previous replies, no grading instructions and no task ID.
Generation is greedy with at most 192 tokens per reply. The
three-seed readers use one CPU thread. The sparse question reader
and exact memory are shared by the item conditions. Timing is
whole-session wall time after loading. Report the first session
separately and omit reset and trace collection from the warm
median. No Ollama or internet access is needed to run the trials.

```powershell
$run = New-Item -ItemType Directory ../item-run
python -B -m experiments.owner_replay.items_sessions capture > "$run/capture.json"
python -B -m experiments.owner_replay.items_missing > "$run/missing.json"
python -B -m experiments.owner_replay.items_sessions verbs > "$run/after-verbs.json"
python -B -m experiments.owner_replay.items_sessions opening > "$run/after-opening.json"
python -B -m experiments.owner_replay.items_sessions retention > "$run/after-retention.json"
& $gpuPython -B -m experiments.owner_replay.items_reference > "$run/reference.json"
python -B -m experiments.owner_replay.items_score $run --export "$run/review.jsonl"
python -B -m experiments.owner_replay.items_score $run --replay verbs
python -B -m experiments.owner_replay.items_score $run --replay opening
python -B -m experiments.owner_replay.items_score $run
python -B -m experiments.owner_replay.items_diagnosis
python -B -m experiments.owner_replay.items_cost
```

The same tool grades the two earlier cohorts using strict scores
and checks the previous joint reader and ordinary Chat against
their pinned results. For the new writer the independent readings
are bound to a digest of the deduplicated questions and replies.
A different output set requires new blind review. The diagnostic
loads the reviewed report, reproduces the unmodified transcript
and histories, then supplies labels. Never compare those repairs
with a deployed system as if they were predicted.
