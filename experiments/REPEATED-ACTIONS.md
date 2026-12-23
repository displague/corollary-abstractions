# Can an action point to a later role?

[ADR 0150](../docs/adr/0150-repeated-actions.md) isolates a
failure in the [name reader](PEOPLE.md). Two people can be
distinct in memory while the activities distinguishing them
have identical token IDs. We tested whether looking up the
link between an activity and a role makes a difference.

## Scope

Each independent writer supplied 56 messages with the two
units. Each set contains eight pairs for each of three tests.
Keep the numbers and order of first mentions fixed, then swap
later name mentions, earlier roles, or earlier activities
referred to through occupations. Eight other messages lack
a supported complete split. The gold names, owners and pair
labels come from separate annotators. Capture before scoring,
using the same three fixed panels. A hit needs both distinct
owners in literal order. A complete reversal requires a hit in
both versions. A partial or invalid output is unanswered. An
extra is a proposed complete split on an unresolved example.
This component test gives the units to every method. It measures
neither complete Chat answers nor performance relative to a
language model.

## What a link means

[The index](role_derivations.py) checks the pinned local
[Open English WordNet 2025](https://en-word.net/downloads/english-wordnet-2025-json.zip)
archive ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).
It retains direct links from individual verb senses to noun
senses in the person category. The 3,168 sense links yield
18,266 surface pairs after expanding supplied forms and
regular inflections. There are 15,984 possible person-noun
spellings, including nouns without a derivational link.
Multiple links can support one pair. The action “pay” can
suggest payer and payee. A sense link is evidence for a
possible reading, never authority to store it.

[The matcher](links_capture.py) uses the same candidate names
as the primary neural reader. Position minimizes the total
distance from two different names to two literals. Repeat
prefers two distinct repeated words of at least three letters.
Prefix also admits a shared first four letters. WordNet permits
a direct derivation instead of a prefix match. For two links,
minimize the sum of distances from each name to its earlier
word and from each later word to its literal. When no pair of
links exists these methods fall back to position. Linked uses
the WordNet policy with fallback disabled. Every matcher
abstains on tied owner assignments. The retained evidence
includes zero-based token indices and supporting sense IDs.

## First writer

The [first messages](links_blind.json), [independent key](links_keys.json),
[sealed proposals](results/links_capture.json) and [grades](results/links_score.json)
include all controls. The table shows correct, wrong and
unanswered assignments out of 48. Extras are complete pairs
on eight negatives. Each reversal column is out of eight.

| Method | Right / wrong / unanswered | Extra | Names | Roles | Activities |
|---|---|---|---|---|---|
| Frozen reader | 9 / 1 / 38 | 0 | 4 | 0 | 0 |
| Case only | 7 / 0 / 41 | 1 | 3 | 0 | 0 |
| Collapsed | 2 / 4 / 42 | 0 | 0 | 0 | 0 |
| Position | 13 / 3 / 32 | 0 | 6 | 0 | 0 |
| Repeat | 16 / 23 / 9 | 5 | 3 | 2 | 0 |
| Prefix | 20 / 17 / 11 | 4 | 3 | 2 | 3 |
| WordNet | 20 / 17 / 11 | 4 | 3 | 2 | 3 |
| Linked | 13 / 14 / 21 | 4 | 0 | 2 | 3 |

The collapsed panel had identical network inputs on both
sides of every name reversal. The primary reader resolved
these collisions, but six role pairs and seven activity pairs
still collided. It completed exactly four name reversals.
Position beat that count and gave no extra pairs. WordNet
matched the prefix control on complete activity reversals.

## Opened correction

Two synthetic tests exposed a spurious path through a repeated
function word. In the first WordNet run, “and” appeared in 24
selected paths. Restricting the **later word** to a possible
person noun left the original models and distances alone.
On the [opened run](results/links_typed.json) the WordNet
method reached 27 / 7 / 14 with two extra pairs and 6 / 4 / 3
complete reversals. Prefix reached 23 / 7 / 18 with one extra.

The two false pairs matter. One proposal was pending approval
and another plan had fallen through. On the 12 earlier splits
in ADR 0149 the filtered matcher got three correct and six
wrong, including both correct director/designer reversals.
The frozen network got one correct and two wrong. Keep any
lexical suggestion separate from a decision to remember a fact.

## Independent replication

A second writer supplied [new messages](links_repeat.json)
and another annotator made [the key](links_repeat_keys.json).
The [sealed proposals](results/links_replication.json) and
[grades](results/links_validation.json) include both versions.
No adaptation followed the second capture.

| Method | Right / wrong / unanswered | Extra | Names | Roles | Activities |
|---|---|---|---|---|---|
| Frozen reader | 9 / 0 / 39 | 0 | 3 | 0 | 0 |
| Case only | 3 / 1 / 44 | 0 | 1 | 0 | 0 |
| Collapsed | 0 / 6 / 42 | 0 | 0 | 0 | 0 |
| Position | 14 / 4 / 30 | 0 | 7 | 0 | 0 |
| Repeat | 9 / 27 / 12 | 2 | 1 | 2 | 0 |
| Prefix | 19 / 19 / 10 | 3 | 1 | 2 | 6 |
| WordNet | 19 / 19 / 10 | 3 | 1 | 2 | 6 |
| Linked | 17 / 19 / 12 | 3 | 0 | 2 | 6 |
| Filtered repeat | 22 / 8 / 18 | 0 | 7 | 4 | 0 |
| Filtered prefix | 34 / 8 / 6 | 0 | 7 | 4 | 6 |
| Filtered WordNet | 34 / 8 / 6 | 0 | 7 | 4 | 6 |
| Filtered linked | 20 / 6 / 22 | 0 | 0 | 4 | 6 |

The case panel also proposed a partial allocation on negative
46. A zero in the extra column does not imply zero single-owner
proposals. The test scores pairs before Chat state validation.

The common-word filter supplied the right name roster on
both sets. Case alone admitted an extra capitalized word in
36 of the 56 replication messages and none in the first set.
The primary network had identical inputs for every role and
activity pair. The filtered spelling and WordNet methods
produced identical owner choices on all 56 messages. Both use
the WordNet person category, so the comparison isolates the
additional value of derivation edges. All eight wrong pairs
gave a share to an observer. In one case Jelra was the
calligrapher, Kelvi the designer and Rasven counted the
materials. The matcher gave the designer's share to Rasven.
[Tests](../tests/test_role_links.py) check the observer
errors and the agreement.

Next learn which mention is attached to each action or role,
using the lexical evidence as candidates. Include negated
and merely proposed assignments. Compare at equal coverage
with the spelling control, then check full histories, state
and unsupported writes. Keep these open sets as regressions.

## Reproduction and cost

Use the [previous checkpoints and environment](PEOPLE.md#reproduction)
plus the pinned local OEWN archive. No new weights. The first
index took 337 ms. The filtered build took 372 ms. The second
capture measured 381 and 451 ms. On the second set, medians
from six alternating warm passes over 56 messages were 40.91 ms
for the primary Torch panel, 1.82 ms for position, 6.42 ms for
WordNet, 3.33 ms for filtered WordNet and 3.29 ms for filtered
prefix. This includes tokenization and evidence capture. The
panels run on one CPU thread. No new Rust implementation was
justified by these component timings.

```powershell
$out = "../link-captures"
New-Item -ItemType Directory $out
python -B experiments/links_capture.py > "$out/links_capture.json"
python -B experiments/links_score.py "$out/links_capture.json"
python -B experiments/links_capture.py --typed > "$out/links_typed.json"
python -B experiments/links_repeat.py > "$out/links_replication.json"
python -B experiments/links_validation.py $out
python -B -m unittest tests.test_role_links tests.test_role_derivations
```

The graders check prediction digests with timings excluded.
Keep both original captures and both independent keys.
