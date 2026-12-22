# Does the tiny reader know which label refers to the number?

> On Maya's velnoria, luravi marks capacity and fesuno marks count, with 14 beads beside luravi.

The [first quartet](../experiments/results/repeated_label_cases.json)
also exchanges the assignments, the two measurement nouns,
and then both. The four targets are capacity, count, count,
capacity. A single raw reader gets only the current text.
The test also asks chat to interpret the statement and then
asks how many beads Maya's velnoria can hold.

**A repeated word helped the classifier. Chat still declined
all 96 statements.** It correctly said it didn't know after
48 counts, but it also had no answer after the 48 actual
limits. A correct unknown answer alone earns no completion.
No writes, invented speakers, pending lessons or other state
changes occurred on these statements or questions.

## A controlled change to the input

[ADR 0067](adr/0067-repeated-labels.md) preregistered four
variants. Each [reader](../experiments/label_reader.py) has a
32-dimensional trainable embedding for the existing vocabulary,
26 additional input channels, a bidirectional GRU and a six-way
classification head. Every variant has 38,422 trainable parameters.
Unknown words have the same base ID. All quantities are masked.
The two extra signals can be enabled independently.

* Repeat adds two bits per token. Has it appeared earlier?
  Will it appear again later? The calculation treats function
  words and unfamiliar names alike and ignores numeric values.
* English supplies the corresponding frozen replay reader's
  24-dimensional embedding. It uses zero for unknown words
  and numbers. The external table stays outside the new
  checkpoint. The evidence binds its file digest.
* Both uses both signals. Baseline uses zeros throughout
  the additional channels.

[Training](../experiments/train_labels.py) combined 57,600
earlier target examples with 28,800 new synthetic statements.
Each new quartet shared a bag of words across opposite meanings.
Batch order, architecture, optimizer and learning rate were held
fixed per seed. Six passes took 2,700 updates per fit. The twelve
fits took 90 seconds total on the laptop GPU including preparation.
Baseline had 13,216 distinct training inputs with conflicting
labels. English had 7,294. Neither repeat condition had any.

## Blind results

Both [sealed sets](adr/0067-repeated-labels.md#seals) passed
their byte checks. None of the 24 invented objects occurred
in training or 34 earlier case files. BO used invented tags.
One of 24 tag spellings occurred somewhere in synthetic
training. None had an ID in either lexicon. BP used 24 common
tags, of which twelve appeared in training, two had base IDs
and nineteen had frozen English IDs. None of the 96 complete
encoded inputs occurred in training in any condition.

[Scores](../experiments/results/repeated_label_trial.json)
require confidence of at least 0.80 per vote and a strict
majority of three. The input ceiling chooses the best label
for each unique encoding using reference answers. A noun
pair swaps only capacity and count. An assignment pair
exchanges the two labels while holding the noun positions
and the measurement fixed.

| Raw reader | Ceiling /96 | Exact | Abstained | Count called capacity | Noun pairs /48 | Assignment pairs /48 | All four /24 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Earlier matched | 50 | 18 | 25 | 0 | 0 | 0 | 0 |
| Baseline | 50 | 0 | 96 | 0 | 0 | 0 | 0 |
| Repeat | 96 | 78 | 3 | 10 | 35 | 30 | 11 |
| English | 70 | 0 | 96 | 0 | 0 | 0 | 0 |
| Both | 96 | 71 | 22 | 3 | 26 | 27 | 9 |

| Reader | BO exact /48 | BO quartets /12 | BP exact /48 | BP quartets /12 | Individual exact, seeds 11, 23, 47 | Individual quartets |
|---|---:|---:|---:|---:|---|---|
| Baseline | 0 | 0 | 0 | 0 | 0, 0, 0 | 0, 0, 0 |
| Repeat | 37 | 4 | 41 | 7 | 61, 87, 69 | 4, 18, 6 |
| English | 0 | 0 | 0 | 0 | 0, 0, 0 | 0, 0, 0 |
| Both | 36 | 5 | 35 | 4 | 0, 75, 89 | 0, 9, 19 |

The spread is substantial. English features alone increased
the number of distinguishable inputs but the panel declined
every item. With both signals BP got 19/24 correct when the
measurement came first and 16/24 when it came last. BO always
gave the measurement last. Different authors and wording limit
what these comparisons say about placement.

### How much grammar was actually required?

Word counts or noun and number positions alone allow only
48/96 and zero full quartets. The evaluator then gave a
symbolic control the two tag words as an unordered set and
the positions of the measurement nouns. It removed the
occurrence of the repeated tag on the measurement side and
paired the remaining two labels with the nouns in order.
**All 24 quartets were solvable that way.** Choosing the
nearest noun instead solved six, with 60 correct statements,
26 ties and ten wrong. A separate reviewer verified all 96
assigned meanings without the model outputs.

This benchmark supports the narrower claim that the reader
can exploit word recurrence on unseen assignments. It cannot
establish that it has learned the grammar of unrestricted
definitions. The shortcut gets supplied information. It is
never part of chat. The test also assumes that these displayed
measurements can be used as direct claims. A real conversation
may require confirmation of the source.

## Retention and the gap to chat

On [earlier cases](../experiments/results/repeated_label_history.json)
the combined panel retained all twelve rule recoveries. It
preserved all 22 correct edited answers on BK/BL. Of the
separate-vote system's 17 false writes it prevented 14 with
comparable setup, including eleven complete repairs. Two
further avoided writes lacked comparable setup. BL5 still
overwrote a denial. Both speaker directions were exact in all
24 simple report pairs and both branches completed in 16.
BI/BJ fell from 21 to 19 correct edited answers. AF/AG fell
from 15 to ten. Across the earlier edit and lesson scripts it
lost 109 completions. These historical comparisons concern
already inspected scenarios.

On BM/BN both repeat and combined classified four quartets
correctly. In chat they acknowledged four and six individual
counts respectively. Neither saved any capacities. BM6 still
turned “Accepted” into a speaker. A target classifier can
only refine an existing direct individual proposal. The BO/BP
chat result makes measuring that admission step essential.
There is no default replacement.

## Reproduce

Run with PyTorch and the pinned earlier readers installed.
Training refuses existing output files. For a fresh training
run use `python experiments/train_labels.py --device cuda`
with an empty output directory. A reproduction of the
scored results requires the original checkpoint digests.

```powershell
python experiments/train_labels.py --audit
python experiments/label_trial.py --history --check
python experiments/label_trial.py --check
```

The [evaluation](../experiments/label_trial.py) verifies
60 checkpoint files and regenerates the training arrays.
The history check took about 70 seconds and the fresh check
21 seconds on one CPU thread. It blocks local generation,
network connections and backward calls. Frozen dependencies
and learned weights are checked for changes. All twelve
fits remain separate locally. Release qualification and
permissions for older dependent assets are still open.
