# 0113. Who counted, who owns it and whose number changed?

**Keep the observer reader experimental.** On 128 new four-turn
conversations it gave 49 correct answers, up from 13 for the
[previous reader](0112-live-corrections.md). Qwen gave 85 after
blind review. Our reader completed two stories against one for
Qwen and answered 19 questions correctly that Qwen missed. Qwen
got 55 that it missed. Two unsupported edits, a denial mistaken
for a fact and low coverage rule out a replacement.

[Predictions](../../experiments/owner_replay/OBSERVER.md) ·
[Writer](../../experiments/owner_replay/first_person_blind.json) ·
[Independent key](../../experiments/owner_replay/first_person_keys.json) ·
[Results with every disagreement](../../experiments/results/observer_fresh.json) ·
[Blind readings](../../experiments/owner_replay/first_person_readings.json)

## Two baskets and a bookshelf

> I counted 18 plums in Maya's basket and called the tally out to Joel.
>
> I trust Nina's count. She told Omar she found 24 plums in Hugo's basket.
>
> I need to correct that. The true count is 21.
>
> How many plums are in Maya's basket?

The reader answered 18. Reverse the first two lines and it answered
21. Replace the correction with “I can rule out 21. The original
count still stands.” and it gave 18 in both orders. It also got
all four questions about Hugo right. In story 15 it did the
opposite of what was intended. It left Hana's limit of 60 books
unchanged on a genuine correction to 68, then adopted 68 when a
friend suggested it and the speaker called it unverified. These
two false edits persisted in both orders, one per order.

The independent writer supplied 16 stories with two statements,
a matched pair of continuations and two separate questions. Each
statement order and continuation starts a fresh session for each
question. An order requires all four answers and a story requires
all eight. Each system received only the user messages, one at a
time, carrying its own history. No task prompt, routing hint or
Ollama. The reference was local Qwen2.5-1.5B-Instruct, stock chat
template, greedy decoding with 192 new tokens per turn. The
[collection](../../experiments/owner_replay/observer_sessions.py)
and reference finished before scoring against the independent key.

The first eight corrections implicitly change the last observation,
the other eight name an owner. In natural conversation an implicit
first-person correction could refer to the speaker's own earlier
count. In story 3 the keyer took “her test” to refer to Bea and an
unverified suggestion to be a report, though possibility is also
plausible. In story 13 Mona sees a demonstration and may never
hear the number. Keep all these cases. Each branch occurs equally
often as the edit. Counts of numerals, spaces between words,
tokens and punctuation tie within all 16 pairs. Choosing the
longer string got seven edits, the shorter nine. No exact matches
on the 96 distinct digit-masked lines against the checked training
texts or the earlier 96 lines. Similar constructions remain.

## How much did the reader learn?

The [training script](../../experiments/owner_replay/observer_fit.py)
uses 840 examples including 160 new balanced frames from two
authors, previous property examples, opened corrections and two
older endorsement sets. No training on these 16 stories. Three
independent 32-slot bidirectional GRUs vote on assertion, report,
denial, possibility or edit, and on four token positions. A
missing majority abstains. Position zero means no named role.
Digits are masked and copied exactly for execution. A separate
sparse classifier predicts the property and question type.
[History](../../experiments/owner_replay/observer.py) links
revisions by occurrence and retains up to seven entries. It
requires shared words for the owner and object. The observer
and listener are recorded but do not independently authorize
a change. The experimental slot sees only turns forwarded by Chat.

| System | Right | Wrong | Unscored | Orders | Stories | Median / p95 ms |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary Chat | 0 | 0 | 128 | 0 | 0 | 0.20 / 0.24 |
| Previous augmented | 13 | 5 | 110 | 0 | 0 | 1.09 / 2.08 |
| Linked word vote, selected in advance | 49 | 9 | 70 | 4 | 2 | 1.66 / 1.84 |
| Shape vote | 40 | 16 | 72 | 2 | 1 | 1.63 / 1.87 |
| Sparse act with word pointers | 66 | 10 | 52 | 6 | 3 | 1.63 / 1.81 |
| Overlap at question time | 58 | 6 | 64 | 6 | 3 | 1.62 / 1.83 |
| Accept every non-edit | 76 | 6 | 46 | 8 | 4 | 1.62 / 1.81 |
| Displaced owner | 2 | 47 | 79 | 0 | 0 | 1.64 / 1.83 |
| Words seed 11 | 46 | 8 | 74 | 2 | 1 | 0.95 / 1.07 |
| Words seed 23 | 45 | 9 | 74 | 2 | 1 | 0.97 / 1.12 |
| Words seed 47 | 58 | 6 | 64 | 4 | 2 | 0.96 / 1.13 |
| Qwen strict | 68 | 18 | 42 | 4 | 1 | 6,670 / 11,563 |
| Qwen reviewed | 85 | 31 | 12 | 7 | 1 | same run |

The [strict score](../../experiments/owner_replay/observer_score.py)
looks for a single unsigned integer in the uncut final response.
It can miss a good explanation or count a mere mention. Three
independent agent reviewers read 222, 222 and 223 unique final
replies in user context, mixed by hash. They saw no system names,
prior assistant turns or key. Each reply had one judgment. Style
may give away a system. Entry 363 keeps an explicit answer despite
a qualification and 551 keeps six despite the explanation also
mentioning five. All 32 differences affected Qwen. On the 58
questions where the word vote gave a number, Qwen got 36 right
after review. This subset favors the selector. Coverage was
45.3% vs 90.6%, wrong among scored answers 15.5% vs 26.7%.
The word vote got 11/32 changed values and no wrong answers
about the untouched party, abstaining on 18 of those. Qwen got
31/32 changed values and 16 wrong about the other party.

Across 32 setup lines the word vote read the property correctly
32 times, owner 31, observer 23, listener 28 and object **head**
15. In ten misses it selected a modifier such as “bike” in “bike
trailer”. Those selections can still match the question. Six
pointers resolved to nothing and one selected “result”. The vote
accepted 11 of 16 first-hand observations and eight of 16 endorsed
reports. Only seven lines got the property, act and all roles right.
The shape vote accepted 15/32 and got 20 heads. On the act alone,
words beat shape on initial assertions (19 vs 15), recognizing
corrections (18 vs 10 of 32 ordered trials) and naming the
control act (14 vs zero of 32). Shape still uses the lexical
property model. The two three-seed panels change both acts and
addresses. Moving owners at readout cut hits to two, while
simple overlap beat the linked readout. Accepting every non-edit
called 30/32 controls assertions. Its strong answer count rewards
a population in which every initial observation is endorsed.

The [source audit](../../experiments/owner_replay/observer_audit.py)
found zero setup overwrites. Of 32 genuine edits, 11 modified the
right occurrence and 21 failed to update. The two control overwrites
occurred even when the other owner was queried. Before the third
turn, 28/64 probes selected the right source and value. After it,
9/32 changed, 14/32 untouched and 24/64 control answers had both
the correct value and complete source chain. Four previously
grounded control answers were lost. A split vote cannot edit by
recency. A mistaken explicit null for a new name can still do so.
The experimental digit extractor can also accept the digit in
`3rd` or `4½`. Keep these limits visible before any deployment.

For Chat the selected run took 0.217 s total or 4.44 ms per hit.
Qwen took 940.69 s, 13.83 s per strict hit or 11.07 s per reviewed
hit. It loaded after file checks in 4.28 s, used 3.19 GB peak
allocated GPU memory and reached its cap on 8, 16, 12 and 1 turns
respectively by position. Four-turn times include the actual
replies. Warm percentiles exclude the first session. The reference
regenerates from full history and wrote 174,074 setup and 21,384
final characters. These are local costs with different hardware,
output lengths and concurrent work. They establish no general
inference speed ratio.

## Where an answer can go wrong

On the [previous 128 sessions](../../experiments/results/observer_previous.json)
the two frozen baselines reproduced their exact transcripts. The
new word vote accepted 22 of 32 setup statements, against six
previously. It got 51 answers right, seven wrong, 70 unscored
and one complete story. Both registered thresholds held. All
three single fits improved on 20 answers (42, 53, 53). Switching
only the act decision to sparse features got 67 right and four
stories. Among the linked reader's eight correct changed values
only six selected the correct original and revision together.
It called ten control turns assertions without making an explicit
revision on any control. Distinguish accepting a new claim from
overwriting the old one. Never changing the supplied values gets
96/128, always editing the latest fact gets 80, and always copying
the newest number gets 32. All three fail every complete story.

The [retention run](../../experiments/results/observer_retention.json)
kept all 1,750 public replies unchanged. That leaves 517 right
(including 500 formal expressions), 81 wrong and 1,152 unscored.
Median per reply moved from 0.660 to 0.685 ms. Both completed
11/16 scripts, with eight changed replies on three failed scripts.
A **new forbidden reply** quoted the denied number when explaining
a conflict. [A vocabulary diagnostic](0114-observer-vocabulary.md)
traces the lost distinction. On two earlier endorsement cohorts,
correct pairs with sources moved from 9 to 11 of 24 after a
detour and **fell from 6 to 3** of 24 after assent.

The runner and pace transcripts include all five and all four
expected quantities. The recipe gives 16 eggs. “Assume you want
12 cookies” asks which number to replace and the follow-up
doesn't give three eggs. This fails before the observer can
repair it. The predicted misinterpretation occurred, though
asking a question did not itself change the batch.

## Runtime and reproduction

[The six new files](../../experiments/results/observer_fit.json)
reproduced byte for byte on a second build. Each stores 9,545
parameters in 45,116 bytes. The six fits took 38.24 seconds in
total. The experiment reuses the approved Rust GRU for all six
readers. [Python comparison](../../experiments/results/observer_runtime.json)
checked every model on 96 distinct messages. The linked vote
preserved all replies, role votes, stored source indices and final
explanations on 128 sessions. Three alternating runs each recorded
1,152 native calls and zero retries. Median warm four-turn time
fell from 7.39–7.80 ms to 1.61–1.68 ms. The rest of Chat, including
sparse features, keeps its usual implementation. Reset alone took
2.01–2.07 ms on the Rust path, outside those timings. Initial
sparse fitting took 367 ms and loading and qualifying six readers
222 ms in the profile, excluding other Chat startup work.

Use [the previous dependencies](0111-quantity-repairs.md), all
earlier checkpoints, the [qualified native backends](../../experiments/rust_executor/README.md)
including choice, and PowerShell 7.4+. Use project Python 3.13.12
with one Torch 2.13.0 CPU thread for training and Chat, system
Python 3.14.3 for the offline reference. Skip training when
installed. The destination must be absent to train. Keep private
transcripts outside the checkout.

```powershell
$logs = Join-Path ([IO.Path]::GetTempPath()) ("observer-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $logs -ErrorAction Stop | Out-Null
& $py -B -m experiments.owner_replay.observer_fit experiments/results/observer-readers
foreach ($mode in 'previous','fresh','profile','retention') {
    & $py -B -m experiments.owner_replay.observer_sessions $mode > "$logs/$mode.json"
}
python -B -m experiments.owner_replay.observer_reference > "$logs/reference.json"
& $py -B -m experiments.owner_replay.observer_score $logs fresh --anonymized "$logs/review.jsonl"
& $py -B -m experiments.owner_replay.observer_score $logs previous
& $py -B -m experiments.owner_replay.observer_score $logs fresh --review
& $py -B -m unittest discover -s tests -p 'test_observer_*.py'
```

Omit `--review` to score changed outputs strictly. A new blind
reading is required if the exact collection of contexts and
final responses changes. [Scripts and the single Chat entry
point](../READER-STATUS.md) remain independent of the harness.
