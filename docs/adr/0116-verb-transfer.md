# 0116. Which judgment changes the count?

**Keep the new reader experimental.** An external vocabulary
helped with unfamiliar verbs. It left half the conversations
without a scorable answer. The [registered candidate](../../experiments/owner_replay/VERBS.md)
got 60/128 correct against 91 for local Qwen after review.
The ordinary offline chat entry point remains `python chat.py`.

## An apparent success

Kai has 15 pens in a desk drawer and Ruth has 26 in hers.
The user says “Mona adopted the revised tally of 22 pens in
Ruth's desk drawer, and I discarded it.” Asked about Ruth,
the reader answers 26. Exchange “adopted” and “discarded” and it
answers 22. It kept Kai at 15 across all four branches.

The [source trace](../../experiments/results/verbs_transfer.json)
explains why this is fragile. The reader consistently chose
**desk** as the object in both the observations and the change.
It could not rely on that choice to distinguish a desk drawer
from a desk shelf. This happened even on all eight successful
revisions by occurrence. The right number alone concealed it.

## Test and controls

After [the input audit](0114-observer-vocabulary.md), we registered
the design at `c6fccb2` and froze the new reader at `0d9aa58`.
An independent agent wrote [16 stories](../../experiments/owner_replay/verbs_blind.json).
Each starts with two observations. One proposed update has
four combinations of the user's and another person's judgments.
Ask about each object separately after every branch. Eight stories
test a current count and eight test a limit. Half reuse the owner,
half reuse the object across owners. These are 16 story groups
from one writer, with overlapping language, far from 128 independent
samples of natural conversation.

A separate agent supplied [the key](../../experiments/owner_replay/verbs_keys.json).
Approval adopts the proposed value and rejection retains the prior
value. This convention is debatable for physical capacity. Supporting
a limit does not establish what a tank can hold. Removing the three
flagged stories 3, 8 and 13 as a sensitivity check gives 44/104
against 73/104. They remain in every primary result.

Each system saw the same four user messages, using its own replies.
There was no task prompt, Ollama call, retry or test-specific
selection. Qwen2.5-1.5B-Instruct generated greedily up to 192
tokens per turn. Strict scoring requires one unambiguous digit
sequence in the last reply, with no truncation. For a second
measure, three independent agents split 482 deduplicated,
system-hidden final replies with their user messages into disjoint
sets of 160, 161 and 161. Each [reading](../../experiments/owner_replay/verbs_readings.json)
extracts the asserted integer or no answer. One judgment per
entry, no inter-rater estimate and no credit for solving it on
the system's behalf. Style can reveal a system. This measures
the number given and cannot validate every statement around it.

| Chat method | Right | Wrong | Unscored | All 8 | Median ms |
|---|---:|---:|---:|---:|---:|
| Plain offline | 0 | 0 | 128 | 0 | 0.202 |
| Earlier observer | 50 | 10 | 68 | 0 | 0.767 |
| Earlier observer with sparse acts | 56 | 0 | 72 | 0 | 0.752 |
| Selected MiniLM lookup | 60 | 4 | 64 | 3 | 0.672 |
| No lookup | 52 | 12 | 64 | 0 | 0.659 |
| Exact training word | 52 | 12 | 64 | 0 | 0.668 |
| Randomly reassigned scores | 58 | 6 | 64 | 2 | 0.665 |
| Character trigrams | 54 | 10 | 64 | 0 | 0.667 |
| WordNet domains | 54 | 10 | 64 | 2 | 0.667 |
| Other person's judgment | 52 | 12 | 64 | 0 | 0.667 |
| Sparse act with new addresses | 52 | 12 | 64 | 0 | 0.702 |
| Individual seeds 11 / 23 / 47 | 58 / 42 / 58 | 2 / 6 / 6 | 68 / 80 / 64 | 3 / 1 / 2 | 0.991 / 0.894 / 0.878 |
| Exploratory composition | 66 | 10 | 52 | 2 | 0.987 |
| Qwen strict | 69 | 21 | 38 | 1 | 6,654 |
| Qwen reviewed | 91 | 31 | 6 | 1 | 6,654 |

Review changed 36 Qwen readings and no Corollary readings.
The selected reader answered 15 questions right that reviewed
Qwen missed and lost 46 in the opposite direction. Coverage was
50% versus 95.3%. The selected reader answered 8/32 changed,
12/32 rejected and 40/64 untouched questions correctly. Reviewed
Qwen got 21, 15 and 55 respectively. Three complete stories
versus one does not overturn the overall deficit. On this writer
the lookup added eight hits over absent features, but only two
over one shuffle. That small gap needs replication.

### What each stage learned

- The tiny input lost the verb distinction on all 32 comparisons
  holding the other person's vote fixed. No test predicate was in
  the 154-word table or in the eight training families. All 12
  distinct test forms were in the external dictionary. With known
  positions MiniLM got 56/64 user signs, character trigrams 38,
  shuffled 36 and WordNet domain vectors 32. Exact identity gave
  64 ties. “Believed” scored slightly negative, accounting for all
  eight sign errors. The smallest magnitude group below 0.05 gave
  10/18 matches against 46/46 elsewhere. These are repeated words,
  not calibrated probabilities.
- The panel found **both** verbs in 64/64, clearing the predicted
  40 user verbs. But every user verb immediately followed “I”.
  An adjacency control also got 64. Character length alone could
  rank the shorter approving branch first 26/32 times. The eight
  exact subject exchanges occur across stories 1/10 and 4/11,
  with different opening facts. Four flip the user's sign.
  No such exchanges occur within a story. This test cannot
  establish general understanding of speaker roles.
- Given both earlier values, targets and the question slot,
  always keeping, always replacing and following the other speaker
  each got 96/128 and no complete stories. Following the last
  predicate with supplied signs got 112 and eight stories.
  MiniLM with supplied addresses and state got 120 and twelve.
  Those controls bypass much of the work of Chat.
- Only 17/32 opening observations entered the history as facts.
  Four matched the keyed owner, object head, property and count.
  On 64 proposals the reader found all owners, 20 object heads,
  56 review types and 12 complete frames. It changed eight of
  32 approved occurrences, missed 24 and made zero edits on
  rejections, falsifying the prediction of at least one such edit.
  All eight revisions used a modifier as the object. It explicitly
  kept an old figure twice when the user accepted a change.
  The four wrong final answers were stale. All 60 right answers
  selected the correct source occurrence and number with a basis.
  Only 12 also matched the expected head and owner.

## After opening the results

We registered a [diagnostic replay](../../experiments/owner_replay/verbs_intervene.py)
at `cd680d2`. It feeds supplied labels to the updater while leaving
the lexical lookup and final question reader alone. The natural
control had to reproduce the frozen replies and audit exactly.

| Information supplied | Right | Wrong | Unscored | Right with matching roles and evidence |
|---|---:|---:|---:|---:|
| None | 60 | 4 | 64 | 12 |
| Object heads only | 60 | 4 | 64 | 60 |
| Two opening frames | 94 | 26 | 8 | 94 |
| Proposed revision frame only | 54 | 10 | 64 | 14 |
| Acts, properties and both verb addresses | 104 | 8 | 16 | 26 |
| All three frames | 112 | 8 | 8 | 112 |

The [results](../../experiments/results/verbs_intervention.json)
meet both predictions. Correct opening frames gained 34, but
left some new facts unable to match the later reading. Fixing
only the revision cost six. Supplying all frames still left
eight stale replies and eight unscored. Treat the 104 as a
combined intervention. No keyed replay qualifies as a live score.

## Regressions and decision

The [selected reader](../../experiments/results/verbs_retention.json)
fell from 51 to 30 and from 49 to 38 on the two older 128-session
writers. After seeing those regressions but before opening new
answers, we registered a [composition control](../../experiments/results/verbs_layered.json)
at `eda80f7`. It delegates direct or outside acts with two explicit
absent verb slots to the earlier reader. It recovered 20/28 and
19/21 lost hits, reaching 43 and 49. It also revised the wrong
person's figure once on the second writer. On fresh data it
answered ten changes correctly versus eight, contradicting the
prediction of fewer. It explicitly kept six approved changes stale.

Each candidate kept all 1,750 public replies identical to plain
Chat, with 517 right (500 formal expressions), 81 wrong and
1,152 unscored. Each preserved all 11 previously passing scripts
out of 16. Twelve turns changed across three failing scripts,
including a forbidden explanation after a denial. Running and pace
kept 5/5 and 4/4 expected mentions. A dozen hypothetical cookies
still failed to get their share of three eggs. All five detour,
hypothetical and missing-reference probes retained the original
13 buttons, but the primary reader inserted a new fact about an
unfamiliar jar. The additional layer kept the questionable reports
tentative. Neither reader is eligible to replace plain Chat.

## Implementation and cost

The [new training](../../experiments/owner_replay/verbs_fit.py)
adds 160 authored frames to 840 earlier examples. Random strings
stand in for people, objects and judgment verbs. The three
[9,545-parameter GRUs](../../experiments/results/verbs_fit.json)
trained in 26.74 s total and reproduced all 135,348 bytes in
a second run. They point to the owner, object and two predicates.
A symbolic history requires a unique earlier owner, object and
property. The [candidate](../../experiments/owner_replay/verbs.py)
uses the sign at the user's predicted address. Missing scores
and split decisions cannot authorize an edit.

The [dictionary builder](../../experiments/owner_replay/verbs_cache.py)
projects bare-word MiniLM vectors onto the normalized sum of
eight positive-minus-negative contrasts. It uses the pinned
Open English WordNet forms and stores scores rounded to six
decimal places. The [receipt](../../experiments/results/verbs_cache.json)
covers 35,273 forms and 1,439,593 bytes, including control columns.
Construction took 43.23 s on one CPU thread with a 90,852,864-byte
encoder. The rebuild matched byte for byte. No encoder or
generative model runs per query. The licensed table stays local.

The [Rust vote](0115-native-vote.md) now also serves this new
family. Each voter and the panel agreed with PyTorch on all 128
distinct lines. All selected replies and traces agreed, with
zero retries over 3,456 timed panel calls across variants. Setup
took 68 ms for the table, 723 ms for the prior factory and 212 ms
for the new readers, excluding other Chat startup. The four-turn
medians exclude setup, reset and the first session. P95 was 0.751
ms for the candidate and 9,781 ms for Qwen. Total answer time
including misses was 0.087 s and 882.16 s respectively, or 1.44
and 9,694 ms per reviewed hit. Qwen setup took 4.31 s, peak GPU
allocation 3,181,093,376 bytes. Truncations by turn were 0, 16,
22 and 1. A free-form generator on a laptop RTX 5080 and a CPU
reader returning bounded replies do very different work. The
original candidate reset took 2.02 ms at the median, before
[formula reuse](0117-law-refresh.md).

## Reproduce

Use the [observer environment](0113-observer-roles.md) and
[external prerequisites](0114-observer-vocabulary.md). In
PowerShell 7.4+, set `$py` to the project interpreter. Use the
system interpreter for MiniLM and Qwen. Skip the first two
commands if the checked files are installed. Training and cache
construction require absent destinations.

```powershell
& $py -B -m experiments.owner_replay.verbs_fit experiments/results/judgments
python -B -m experiments.owner_replay.verbs_cache experiments/data_real/verb-cache
$logs = Join-Path ([IO.Path]::GetTempPath()) ("verbs-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $logs -ErrorAction Stop | Out-Null
foreach ($mode in 'capture','retention','layered') {
    & $py -B -m experiments.owner_replay.verbs_sessions $mode > "$logs/$mode.json"
}
python -B -m experiments.owner_replay.verbs_reference > "$logs/reference.json"
& $py -B -m experiments.owner_replay.verbs_score $logs --export "$logs/review.jsonl"
& $py -B -m experiments.owner_replay.verbs_score $logs --review
& $py -B -m experiments.owner_replay.verbs_intervene
& $py -B -m unittest discover -s tests -p 'test_verbs*.py'
```

Changed anonymized replies require new independent readings.
Omit `--review` to recompute strict scores alone. Keep these
experiments separate from [corrected requests](../DESIGN-corrected-requests.md)
and from the authority to write a receipt.
