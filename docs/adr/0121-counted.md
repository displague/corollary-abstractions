# 0121. What does the number count?

**Preserve two pointers. Keep the new reader experimental.**
The selected three-model vote located the counted noun on
30/32 sentences from each of two independent writers. It got
both the container and the counted noun on 29 and 30. A
spelling change then broke every one of 23 controlled readings.
The tests used standalone sentences. No chat, correction or
LLM benchmark result changes.

## What we trained

[The earlier intervention](0120-counted-or-container.md) showed
why storing only the head of the container is insufficient.
[We registered](../../experiments/owner_replay/COUNTED.md) the
comparison at `f542a46` and froze the first twelve checkpoints
at `2b1581c`. Each 9,545-parameter reader has a pointer for
each of owner, container, item and integer. It can also name
the property being discussed. A mention may express doubt,
a denial or a proposal. These outputs cannot authorize a write.

- [Project](../../experiments/results/counted_project.json)
  uses 320 training rows from the observer and judgment sources,
  319 distinct patterns. In 304 the counted noun immediately
  follows the number, in 15 it precedes the number and in one it
  follows at a distance. Some cross sentence boundaries. Randomize
  the slot values each epoch. The items always end in “s”.
- [EWT](../../experiments/results/counted_ewt.json) uses direct
  grammatical supervision from the [English Web Treebank](https://universaldependencies.org/treebanks/en_ewt/index.html).
  The [numeric modifier relation](https://universaldependencies.org/en/dep/nummod.html)
  connects a number to the word it quantifies. On these examples
  only the integer and its common noun receive labels. This
  condition by itself has no owner, container or property training.
- [Joint](../../experiments/results/counted_joint.json) uses
  both sources. [Modified](../../experiments/results/counted_modified.json),
  selected in advance, also inserts zero to two anonymous
  modifiers before the project item. We replaced a preliminary
  renderer before evaluation because it perturbed later random
  draws. A separate random stream now keeps the other slots
  matched with joint training.
- After seeing the first writer's scores we added
  [project with modifiers](../../experiments/results/counted_project_modified.json).
  This fills out the comparison. It cannot replace the original
  selection. All five groups use seeds 11, 23 and 47, 24 epochs
  and the same 154 training words from the earlier scope study.
  Each epoch visits each project pattern three times and each
  treebank row once. Training exposure and update counts differ.

[UD English EWT r2.19](https://github.com/UniversalDependencies/UD_English-EWT/tree/6b021622f3ab7902730f313fa5955a8b8cdd52b8),
by the English EWT contributors, is CC BY-SA 4.0. Keep the
text in the ignored archive. The [loader](../../experiments/owner_replay/counted_ud.py)
tokenizes space-separated basic words, maps the dependency to
project token positions and keeps intact one-integer cases under
32 tokens with an alphabetic common noun head. This retained
238/12,544 training and 38/2,001 development sentences. No
test split was fetched. The two studies have different targets.
EWT gives a syntactic link. Project patterns can relate a
quantity across clauses or sentences.

## How a perfect shortcut failed

An independent writer supplied [16 pairs](../../experiments/owner_replay/counted_lines.json)
after the freeze. [Both](../../experiments/owner_replay/counted_key1.json)
[annotators](../../experiments/owner_replay/counted_key2.json)
agreed on all 32 labels. Changing the counted item within a pair
kept the owner, container, property and quantity. Nine sentences
put the head directly after the number and 23 put it two positions
later. Only nine pairs varied that offset. There were 28 distinct
encoded inputs. The first writer's two item errors were the
modifiers in “white mice” and “fossilized teeth”.

The [initial comparison](../../experiments/results/counted_score.json)
met the three predictions. Project training beat the misplaced
container pointer, yet missed every non-adjacent item. Modified
beat the first word on this writer, gained three non-adjacent
heads over project in EWT development and recovered both roles on
more than half the lines.

An independent reviewer then found that one could choose the
second token after the integer when it was an unknown word and
the first otherwise. Picking the word after the first possessive
“s”, or two places after “in”, also located all containers.
**Both shortcuts got all 32 right.** They disqualify that set as
evidence that learning these roles requires grammar. They run
only as diagnostic controls.

We registered the next comparison at `9b455e2`.
[Another writer](../../experiments/owner_replay/wider_lines.json)
and a [separate annotator](../../experiments/owner_replay/wider_key.json)
did not see the methods. Six nouns precede the number, twelve
immediately follow and fourteen follow with one to three intervening
words. The offset varies between stories but never within a pair.
Only 16 distinct model inputs remain because the noun substitutions
map to the same features. Count these as 16 groups. Both writers
cover one named owner, one container and one integer per line.

### Item accuracy

In the two writer columns each cell gives individual hits out of
32 and complete pairs out of 16. The last column counts the eight
EWT development items whose head was not immediately after the
number. All failures stay in the denominators.

| Reader or control | Opened 32 | First | Second | EWT 38 | EWT other 8 |
|---|---:|---:|---:|---:|---:|
| Prior container pointer | 5 | 0 / 0 | 4 / 2 | 4 | 0 |
| Earlier scope item | 28 | 9 / 0 | 18 / 9 | 16 | 0 |
| First alphabetic after | 28 | 9 / 0 | 12 / 6 | 32 | 2 |
| Last alphabetic | 22 | 10 / 2 | 8 / 4 | 7 | 1 |
| First ending in s after | 31 | 26 / 10 | 16 / 8 | 22 | 5 |
| Two positions later | 3 | 23 / 7 | 6 / 3 | 5 | 5 |
| Unknown second token, alphabetic | 30 | 32 / 16 | 14 / 7 | 26 | 5 |
| Unknown second token, ID only | 30 | 32 / 16 | 14 / 7 | 25 | 5 |
| Project | 28 | 9 / 0 | 18 / 9 | 28 | 0 |
| EWT | 31 | 28 / 12 | 18 / 9 | 33 | 3 |
| Joint | 31 | 26 / 11 | 22 / 11 | 33 | 3 |
| **Modified** | **32** | **30 / 14** | **30 / 15** | **31** | **3** |
| Project with modifiers, follow-up | 26 | 32 / 16 | 32 / 16 | 26 | 6 |

[Full follow-up](../../experiments/results/counted_stress.json)
reports individual seeds, errors and omissions. The selected panel
gave an item on every line. It got all five fields right on 26/32
and 28/32, completing ten and fourteen pairs. The paired shortcut
got both nouns on 10/32 for the second writer. The prediction
that the panel would also lose six hits **failed**. It kept 30.
The predictions that it would beat the shortcut there and recover
both nouns on at least 16 lines held.

On the second writer the reader found the snails in “The number
of snails in Alex's terrarium now stands at 8.” It mistook
“antique” for the counted item in both of Emma's long descriptions.
It interpreted both permission statements about Inez's barn as
current quantities. The latter error could put an unsupported
count into memory.

On EWT development it missed seven, against six for the first
alphabetic token. The 38 lines have 37 distinct masked strings,
36 distinct word encodings, zero masked repeats of training and
one encoded training overlap. Overlap here and in the reports is
against EWT training only. The [initial report](../../experiments/results/counted_score.json)
shows the exclusion of masked repeats separately. The extra
modifier-only fit gained 23 items over project on the first
writer as predicted but lost two on EWT. Treebank training
improved the selected fit by five on EWT relative to that control
and cost two on each newly authored set. There is no consistent
advantage across the tasks.

### The suffix intervention

Hold the 23 two-position examples from the first writer fixed.
Replace both the modifier and item with unknown lowercase tokens.
Only the two final-s bits vary. Each condition has 18 distinct
encodings. The [test](../../experiments/owner_replay/counted_stress.py)
uses supplied positions. A fixed second-position rule gets 23
in every column by construction.

| Hits / 23 | Neither | Item only | Modifier only | Both |
|---|---:|---:|---:|---:|
| Project | 0 | 0 | 0 | 0 |
| EWT | 8 | 22 | 0 | 8 |
| Joint | 3 | 21 | 0 | 0 |
| Modified | 9 | 23 | 0 | 21 |
| Project with modifiers | 20 | 23 | 0 | 23 |

The predicted loss of five or more was 23. Keep independent
tests of irregular plurals, singular items and modifiers ending
in “s”. Next balance these features **in training**, require
multiple items in a container, and test changes through Chat.
The two-role result alone cannot show that a correction will
find the intended stored observation.

## Cost and reproduction

The five training jobs spent 12.97, 4.31, 16.85, 17.50 and
13.98 seconds respectively summed over the three fits per
condition. Some jobs overlapped. All fifteen files, 676,740
bytes in total, matched independent rebuilds. Use PowerShell
7.4+, the project Python environment and [qualified choice
backend](../../experiments/rust_executor/README.md). Keep earlier
scope and opening weights installed. Omit training when these new
files are already installed. The trainer creates each destination
exclusively.

```powershell
& $py -B scripts/fetch_sources.py --fetch ewt-train ewt-dev
foreach ($arm in 'project','ewt','joint','modified','project_modified') {
    & $py -B -m experiments.owner_replay.counted_fit $arm "experiments/results/counted/$arm"
}
& $py -B -m experiments.owner_replay.counted_score
& $py -B -m experiments.owner_replay.counted_stress
& $py -B -m unittest tests.test_counted_roles tests.test_counted_ud tests.test_source_manifest
```

The grader checks the ledger and weight digest per group.
Native three-seed votes matched Python. The EWT panel fell
back once on the opened set and twice on the first writer. The
selected vote made no retries. Individual seed scores use PyTorch.
On five alternating passes over 32 tokenized sentences per writer,
the selected vote took median 79.3 and 81.1 microseconds in Rust,
against 2,163.85 and 2,169.5 in one-thread PyTorch. These costs
include encoding and exclude tokenization, model loading, chat
and memory. They compare equivalent votes, without an LLM timing
or a claim about conversation speed.
