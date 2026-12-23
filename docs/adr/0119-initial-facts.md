# 0119. Getting a fact into memory

**Keep the reader experimental.** The [earlier diagnosis](0116-verb-transfer.md)
suggested that incomplete observations and misidentified nouns
contributed separately to wrong answers. We tested this with a
[registered training comparison](../../experiments/owner_replay/OPENINGS.md)
at `22225c7`. The joint reader was selected before the new
writer and frozen at `9464dfa`.

## What changed

The [training renderer](../../experiments/owner_replay/opening_fit.py)
uses the same 1,000 source frames and 154 vocabulary entries.
It moves the supervised addresses when inserting words. Only
fully labelled direct observations can acquire a first-person
confirmation. Other people's judgments and hypothetical
observations do not get this endorsement. The context condition
also varies the words between each subject and its predicate.
It measures the combined change, without isolating adverbs
from other surrounding language. The modifier condition inserts
zero to two arbitrary words before the supervised noun. No
evaluation example, phrase test, new dictionary or change to
the update rule enters training or selection.

Each condition retains three 9,545-parameter checkpoints trained
for 24 epochs at seeds 11, 23 and 47. The
[context](../../experiments/results/opening_context.json),
[modifier](../../experiments/results/opening_modifiers.json) and
[joint](../../experiments/results/opening_joint.json) fits took
27.60, 27.60 and 27.96 seconds respectively, summed over seeds
within each parallel job. All 406,044 bytes reproduced in separate
directories. A preliminary run was discarded before evaluation
because a contraction in the training text had been kept as one
token. The active files use the inference tokenizer.

## Opened development writer

[Results on the first judgment test](../../experiments/results/initial_facts_opened.json)
include the same controls and a check of the previous transcript
and trace digests. The last column requires an exact answer,
the selected source occurrence with a basis, property, owner and
object head. The match can still miss a distinguishing modifier.

| Training | Right | Wrong | Unscored | All 8 | Facts accepted / 32 | Exact facts / 32 | Right with roles and source |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original | 60 | 4 | 64 | 3 | 17 | 4 | 12 |
| Context | 82 | 14 | 32 | 3 | 26 | 13 | 40 |
| Modifiers | 48 | 4 | 76 | 1 | 16 | 11 | 36 |
| Both | 88 | 12 | 28 | 5 | 28 | 21 | 70 |

All three directional predictions held, including the gain of
at least 16 from both changes. Modifiers alone **lost 12 answers**
despite better noun binding. The three individual joint fits
got 76, 82 and 84 right. The joint vote accepted 14/32 approved
edits by occurrence, with four wrong internal object bindings.
It explicitly retained six values that should have changed.
No rejected proposal triggered a revision on this writer.
The 88 is a development result and cannot establish a comparison
with independent language models.

## Independent writer


An independent agent wrote [16 new stories](../../experiments/owner_replay/initial_facts_blind.json).
A second agent made the [key](../../experiments/owner_replay/initial_facts_keys.json).
Each story contributes eight sessions, one per combination of the two
speakers' approvals and two objects. The first two turns state facts,
the third proposes a change and the fourth asks about one object.
Eight stories concern counts and eight concern limits. Half the
questions ask about the untouched object. These are clustered
contrasts from one writer using familiar test verbs. Treat the 16
stories as the groups. General conversation remains unmeasured.

Systems saw identical user messages and their own replies, with no
task label, prompt engineering, Ollama or retry. Strict scoring
requires one unambiguous numeral in the uncut last reply. For
[review](../../experiments/owner_replay/initial_facts_readings.json),
three independent agents each read a disjoint set of 130, 131
and 131 deduplicated final replies with the user's lines. They saw
neither system labels nor keys. Style may reveal the system.
One judgment per reply gives no estimate of agreement. Review changed
55 Qwen readings and no Corollary readings. It measures the number
given, leaving any surrounding explanation unchecked.

[All results](../../experiments/results/initial_facts_fresh.json)
include strict and reviewed totals, per-session codes, transcript
digests and source audits. All 8 means every session in a story
was correct. Medians are for four turns, excluding setup, reset
and the first session.

| Method | Right | Wrong | Unscored | All 8 | Median ms |
|---|---:|---:|---:|---:|---:|
| Plain offline | 0 | 0 | 128 | 0 | 0.167 |
| Earlier observer | 42 | 30 | 56 | 0 | 0.659 |
| Original judgment reader | 24 | 8 | 96 | 0 | 0.579 |
| Context | 34 | 10 | 84 | 0 | 0.578 |
| Modifiers | 36 | 12 | 80 | 0 | 0.573 |
| **Both, selected** | **22** | **6** | **100** | **0** | **0.565** |
| Both without lookup | 20 | 8 | 100 | 0 | 0.557 |
| Shuffled scores | 18 | 10 | 100 | 0 | 0.554 |
| Other speaker | 20 | 8 | 100 | 0 | 0.550 |
| Sparse act | 20 | 8 | 100 | 0 | 0.567 |
| Individual seeds 11 / 23 / 47 | 38 / 12 / 16 | 6 / 8 / 12 | 84 / 108 / 100 | 1 / 0 / 0 | 0.796 / 0.757 / 0.757 |
| Qwen strict | 54 | 16 | 58 | 0 | 5,798 |
| Qwen reviewed | 90 | 31 | 7 | 3 | 5,798 |

**The development gain reversed.** Against the original reader the
joint fit gained ten answers and lost twelve. It improved three
stories, declined on two and tied eleven by number correct. Correct
answers with exact roles and sources rose only from 12 to 14.
The improvement over missing or shuffled lookup came from a
single story. Neither choosing seed 11 nor switching to the observer
after seeing the results would test the original prediction.

Against reviewed Qwen the selected reader gained seven answers
and lost 75. It led on two stories and trailed on fourteen. It
answered 21.9% with 21.4% errors among answers. Qwen answered
94.5% with 25.6% errors among answers. The selected reader got
2/32 approved changes, 8/32 rejections and 12/64 untouched questions
right. Qwen got 20, 20 and 50. All six wrong numbers from the
selected reader came on approved changes.

### Where the answer went astray

- The newly trained reader located **20/36** user verbs separated
  from “I”, above the prediction of eight. The original located
  zero. Context alone found 24. On adjacent verbs the joint fit
  fell from 24/28 to 20/28. There were no exact subject exchanges.
  Correct location alone cannot show who had authority.
- Across 64 proposals it found 64 owners, 44 object heads, both
  predicates 40 times and the expected review type 28 times.
  Only 16 got all of these together. The 32 paired user contrasts
  still collapsed at the tiny word input. None of the eleven
  distinct verb forms was in the training vocabulary. All were
  in the external table. With supplied positions the cached
  MiniLM scores classified 64/64 user signs, trigrams and shuffled
  scores 32 each and word identity gave 64 ties. With supplied
  values, addresses and target, that lookup gave 128/128. Last
  predicate gave 110, always keeping, always replacing and taking
  the other side each gave 96. These controls skip reading the
  conversation.
- Only 16 of 32 initial statements were accepted and **four**
  matched owner, head, property and quantity. The original got
  18 and six. The joint reader made two correct edits out of 32,
  missing 30. It made zero wrong-target or rejected revisions,
  yet inserted **eight bad assertions**, four on rejections.
  Every branch of Nina's bottle example stored 22 against
  “suggested”. The last answers were unscored. Looking at
  final errors alone would hide the writes.
- Asha's ticket count correctly changed from 39 to 36 when
  she was the subject and the user validated the change. Holding
  Luis's support fixed and switching the user's judgment back
  to invalidation restored the answer 39 in the paired session.
  None of the four questions about her 15 posters got an answer.
  In Mara's case the reader missed 24 silver beads and recorded
  17 under “gold”. It answered 17 even after the user approved 21.

### What a symbolic address can recover

We [registered a diagnostic](../../experiments/owner_replay/HEADS.md)
after the annotator identified four shared heads, before opening
the scores. It supplies owner, head and property. It counts four
proposals and two questions per story, independent of approval.
The [results](../../experiments/results/head_addresses.json)
below refer to finding the intended occurrence. They give no
credit toward chat accuracy.

| Supplied strategy | Hits on 24 collisions | Hits on 72 others | All six, /16 | False selections when the intended source is missing, /96 |
|---|---:|---:|---:|---:|
| Require a unique owner, head and property | 0 | 72 | 12 | 24 |
| Also require the preceding word | 24 | 48 | 12 | 0 |
| Check the preceding word only on ties | 24 | 72 | 16 | 24 |
| Use the latest match | 12 | 72 | 12 | 24 |

Both orders gave the same totals. Recency changed which
collisions it missed. With full memory all remaining misses
were abstentions except the twelve recency errors. Every method
got all 96 earlier requests right with full memory, abstaining
on all 96 with the intended source withheld. That writer had
no collisions. On the new four stories with collisions the actual
joint reader got 2/32 and zero of eight changes, reviewed Qwen
22/32 and three changes.

The [implementation](../../experiments/owner_replay/head_addresses.py)
uses the preceding token only when alphabetic and the head occurs
once. It can mistake a possessive ending for a modifier. Even an
exact local match can choose the wrong surviving record for red
metal and blue metal bins. [Synthetic tests](../../tests/test_head_addresses.py)
preserve this counterexample. Test whole referring expressions,
with explicit missing sources and paraphrases, before relying on
uniqueness. A tie breaker cannot protect a forgotten observation.

### Resources

The frozen timing run predates the [forward optimization](0118-forward-padding.md).
The revised Rust replay retained every reply and traced history.
On the original run the selected reader also matched the Python
replay, with no retries over 1,920 shared panel calls across five
variants. One CPU thread spent 72.8 ms loading the dictionary,
720.2 ms on the earlier reader factory, 193.1 ms on the original
judgment models and 200.6 ms on the joint group. These are study
setup components. Warm reset median was 0.513 ms. The 128 timed
sessions took 72.71 ms plus 66.82 ms resetting. Excluding reset
that is 3.31 ms per correct answer.

Qwen2.5-1.5B-Instruct ran locally in float16 on an RTX 5080 Laptop
GPU with greedy generation capped at 192 tokens per reply. Setup
took 20.48 s. Peak allocated GPU memory was 3,181,278,720 bytes.
Its 128 sessions took 807.91 s, or 8.98 s per reviewed hit. Turns
one to four reached the generation cap 0, 8, 18 and 1 times.
Different reply lengths, hardware and coverage limit the speed
comparison. The large time advantage does not close the accuracy gap.
## Retention and decision

On the two [earlier correction writers](../../experiments/results/initial_facts_retention.json),
the joint reader got 52/12/64 and 33/11/84 right, wrong and
unscored. The earlier observer had 51 and 49 correct. No setup,
wrong-target or control edits occurred there. Ten turns changed
across three scripts compared with plain Chat, with no previously
passing script lost. The unauthorized explanation in the earlier
judgment trial disappeared. Public replies matched all 1,750
plain Chat outputs at 517 right, 81 wrong and 1,152 unscored.
Runner and pace retained 5/5 and 4/4 expected mentions. The
cookie batch got 16 eggs but the hypothetical share still failed.
The five side probes kept the original quantity and cleared on
reset. A new assertion was inserted on both unfamiliar-owner
and unfamiliar-object probes. The loss of 16 answers on the
second correction writer alone rules out replacement.

## Reproduction

Use the [first judgment prerequisites](0116-verb-transfer.md#reproduce).
Use PowerShell 7.4+, the qualified Rust modules and the project
interpreter in `$py`. The standalone reference uses system Python
and local weights. Omit the training loop if the files are
installed. Keep the three new destinations absent on a rebuild.

```powershell
$logs = Join-Path ([IO.Path]::GetTempPath()) ("facts-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $logs -ErrorAction Stop | Out-Null
foreach ($arm in 'context','modifiers','joint') {
    & $py -B -m experiments.owner_replay.opening_fit $arm "experiments/results/opening-frames/$arm"
}
foreach ($mode in 'opened','retention','capture') {
    & $py -B -m experiments.owner_replay.initial_facts_sessions $mode > "$logs/$mode.json"
}
python -B -m experiments.owner_replay.initial_facts_reference > "$logs/reference.json"
& $py -B -m experiments.owner_replay.initial_facts_score $logs --development
& $py -B -m experiments.owner_replay.initial_facts_score $logs --export "$logs/review.jsonl"
& $py -B -m experiments.owner_replay.initial_facts_score $logs --review
& $py -B -m experiments.owner_replay.head_addresses
& $py -B -m unittest tests.test_opening_fit tests.test_initial_facts_score tests.test_head_addresses
```

Omit `--review` for strict scoring alone. New readings are
needed for a changed set of anonymized replies. No research
route changes `python chat.py` or the separate corrected-request
and receipt experiments.
