# 0088 — Do external category links help answer everyday questions?

## Register before fitting or opening fresh problems

The longer Qwen reference gave 17 strict counting hits and 88
last-number hits. A prior look at two public questions showed
a counted list and a question about a category. Keep these
opened diagnostics separate from 10 new pairs authored without
model or benchmark access, plus eight refusal cases.

Train a general token labeller for counted items and the requested
class, with a single usability decision. Use synthetic word forms
rather than teaching a table of object memberships. Hold out
all real nouns by using invented words for items and targets in
training. Compare lexical inputs to the same network with just
count cues, punctuation and position. Record all three seeds
(11, 23, 47), with no tuning against the public or independent
results. Numerical values come from the existing external
quantity lexicon. Item membership comes from the pinned local
Open English WordNet noun taxonomy. Retain a path of senses for
each positive inclusion. Check every count has an item and
each item and category has a known sense. Require positive
support to answer. A missing path for a known word is treated
as exclusion in this experiment. This closed-world assumption
is a risk. Unknown words, disagreements, malformed lists and
absent evidence should lead to abstention.

Predict at least one lexical model beats summing all counts on
complete fresh pairs, with at least one lost single answer on
the public task. Expect a failure from sense ambiguity or
missing support. Compare replacing membership by including
everything and removing the lexicon entirely. Report wrong
answers, unsafe commitments and abstentions. A zero on the
safety checks is necessary but insufficient for automatic use.

Evaluate a single routed candidate on all four tasks including
the signed ledger, counted classes and formal expressions. It
receives raw turns without task IDs. Compare prior outputs on
all 16 scripts. Report any regression and accidental commitments,
including on newly authored questions. Avoid benchmark-specific
defaults, hard-coded phrase dispatch, or test-driven choice of
a seed. Require unanimous complete proposals for learned modules.
No default promotion based on aggregate score alone.

## Decision, 22 December

Keep this out of the default route. Six fits of 8,262 parameters
each took 12.7 s in total on CPU, eight epochs on 2,400 synthetic
examples. The offline index derived from [Open English WordNet
2025](https://en-word.net/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/))
expands plurals, normalizes spellings and follows noun hypernyms.
It indexed 71,864 synsets and 98,928 forms, below prediction.
First local load took about 0.55 s and added about 54 MiB.
The [loader](../../experiments/noun_facts.py) records the archive
and [results](../../experiments/results/inventory_trial.json)
pin its digest. No dictionary or benchmark data is bundled here.

| Procedure on opened object counting | Right /250 | Wrong | Abstentions | Gains / losses vs sum |
| --- | ---: | ---: | ---: | ---: |
| Sum every count | 204 | 46 | 0 | — |
| Words 11 | 171 | 2 | 77 | 25 / 58 |
| Words 23 | 183 | 2 | 65 | 27 / 48 |
| Words 47 | 188 | 2 | 60 | 27 / 43 |
| Agreement with noun paths | 171 | 2 | 77 | 25 / 58 |
| Agreement, include all parsed items | 148 | 29 | 73 | 0 / 56 |
| Agreement, literal identity only | 0 | 0 | 250 | 0 / 204 |

Shape controls got 0, 144 and 144. The dictionary helps given
the same parses. A possible sense is weak evidence and an absent
path can hide a relevant object. The cheap sum wins outright on
raw accuracy. On the 10 new pairs, each lexical reader declined
all 20 questions. Each shape control completed one pair. The
prediction failed. We cannot credit the public score as transfer.

All eight controls passed the isolated agreement check. In the
[full chat comparison](0087-expressions-and-transfer.md), a separate
arithmetic question can legitimately receive 16. Of the seven
remaining controls, one negated list fell through to a multiplier
which gave 18 oranges. This happened in both default and candidate.
A specialist declining to answer does not reliably protect a user
from a spurious answer. Compare a learned distinction between
unsupported claims and unrelated questions before promotion.

Run `python experiments/inventory_reader.py` only to train into
an absent directory. With the pinned local WordNet archive and
the six frozen checkpoints, run `python experiments/inventory_trial.py --check`
and `python -m unittest tests.test_inventory_trial tests.test_noun_facts`.
Retain each 38,018-byte fit separately at the next checkpoint release.
