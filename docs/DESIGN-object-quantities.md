# Which object owns each number?

[Try this in chat](NATURAL-QUESTIONS.md#describe-objects-out-of-order) ·
[Predictions and original hashes](adr/0033-object-quantities.md) ·
[Blind conversations](../experiments/results/object_cases.json) ·
[Results by turn](../experiments/results/object_trial.json)

The new reader recovered **16 of the 25** incomplete conversations from
the [previous study](DESIGN-conditional-relationships.md). It retained
all seven earlier successes. On 32 independent dialogues it completed
**14 versus 4** for the prior system. The clearest improvement was
matching numbers to objects when their order changed. Correct
definition acquisition on those dialogues stayed at 28/32.

## An example from the blind test

> A ruvet is a small jar that takes up to eight pearls.
>
> A ruvet becomes a stenwick when it contains exactly four pearls.
>
> Of my ruvets, the third has 3 pearls, the first has 4, the fourth has 4 and the second has 8. Which are stenwicks?

The reader put the values in object order, giving **4, 8, 3, 4**.
Items 1 and 4 qualify. Taking the numbers in mention order gives
3, 4, 4, 8 and selects items 2 and 3. Both answers count two objects.
That is why the trial checks every amount and position.

## Where the original 25 failed

The original 32 scripts are development material. We used their
failure patterns to guide the generated examples. Results on them
measure repair. The following are the groups in which failures
first occurred. IDs use one-based positions within each author's set.

| First failure | Previously incomplete | Newly complete | Still incomplete |
|---|---:|---:|---|
| Definition | 12 | 8 | B3, B4, B12, B14 |
| Rule | 5 | 0 | A12, B7, B8, B10, B13 |
| Inventory report | 8 | 8 | None |

The new reader learned nine additional definitions. B4 now stores
the intended name, but misses the rule. That leaves three missed
definitions and six missed rules. B14 begins with a supposition.
Treating it as a permanent definition would risk false memories.
The predicate model remained frozen throughout.

| Enabled in the old chat | Original complete /32 | Fresh complete /32 |
|---|---:|---:|
| Neither change | 7 | 4 |
| Definition change only | 13 | 4 |
| Object reports only | 15 | 14 |
| Both | 23 | 14 |

With the new reader all 23 original and 14 fresh successes also
survived an immediate change of contents that reversed membership
for every item. This second report uses a standard list format.
On the earlier 48 four-turn concept scripts, correct turns rose from
63 to 108 of 192 and complete exchanges from 9 to 14. False writes on
64 standalone challenges and eight interruptions fell from two to
zero. Four protected turns were retained.

## What the models learn

The [joint reader](../experiments/object_reader.py) predicts the
turn type and a role for each word. For a definition it identifies
the name, unit and capacity. For a report it distinguishes an
object count from amounts, then assigns either ordered list entries
or explicit positions 1 through 6. The bound variant adds anonymous
markers where words match the stored container and unit. It receives
neither the predicate nor the answer. Literal magnitudes are masked.
The interpreter validates the addresses and retrieves the actual
numbers. Indexed reports need a unique contiguous assignment.
The generic numeric filter previously rejected “third” as a possible
fraction. Only the object reader admits the existing ordinal vocabulary
through sixth. The classifier must distinguish an ordinal report from
an unsupported fraction. A wrong interpretation is still possible.

The new arm uses three independent bidirectional GRUs trained for
ten epochs with AdamW at 0.003, batch size 256 and seeds 11, 23 and
47. [Definition examples](../experiments/definition_examples.py)
include the earlier synthetic training material. [Reports](../experiments/inventory_examples.py)
include 5,905 shuffled lists. The baseline and bound fits each saw
54,682 distinct encoded turns, including 12,830 definitions, 8,192
plain lists, 8,192 indexed reports and 25,468 negatives. The
[training code](../experiments/train_objects.py) rejects conflicting
labels after masking. The markers are present on negative examples
too. No new phrase patterns run in chat.

Three identical readings at action confidence of at least 0.95 let
a new definition take precedence. Two confident negative readings
can block a proposed definition. If inconclusive, the old definition
route remains available. Two matching whole proposals at 0.75 are
needed for reports. A capacity pointer to the singular term retrieves
the stored unit capacity. Earlier, after a recovered definition,
the session returned the aggregate for eight containers instead.

Adding 3,818 [negative examples](../experiments/object_scope_examples.py)
to joint training prevented five unsupported writes on eight review
probes but reduced development completion from 23 to 21. We rejected
that replacement. A [separate small classifier](../experiments/object_veto.py)
trained on those negatives and positive examples blocked the five
writes while preserving all 23 scripts. It can veto a new definition
or report when all three models agree at 0.95. It cannot write
memory. It does not supervise the earlier predicate model.

| Reader | Parameters per seed | Old complete | Fresh complete | Fresh reports with setup supplied | Shuffled with setup supplied |
|---|---:|---:|---:|---:|---:|
| Previous chat | — | 7 | 4 | 8 | 0 |
| Joint | 66,508 | 17 | 14 | 23 | 13 |
| Bound | 66,580 | 23 | 14 | 27 | 14 |
| Extra negatives in joint training | 67,768 | 21 | 14 | 27 | 13 |
| Bound and separate veto | 66,580 + 5,825 | 23 | 14 | 27 | 14 |
| Same selected quantities in mention order | — | — | 6 | 14 | 1 |

The final column has 16 scripts. The preceding three have 32 each.
Supplying the setup installs both definition and rule. Original
[relation results](DESIGN-conditional-relationships.md) supplied
only the definition. The order control keeps predicted counts and
values and replaces just the learned positional assignments. One
shuffled list has equal values in the exchanged positions. For the
other 15, the correct list isn't even a subsequence of the spoken
numbers. Mention order gave eight wrong live answers. The selected
reader gave none on the live positives.

| Single fits in seed order | Fresh complete | Reports with setup | Shuffled with setup |
|---|---|---|---|
| Joint | 13, 14, 14 | 22, 22, 24 | 13, 12, 13 |
| Bound | 13, 14, 14 | 26, 27, 27 | 14, 13, 14 |
| Extra negatives | 13, 14, 14 | 25, 24, 27 | 13, 12, 13 |

## Fresh evidence and failures

Two new authors each supplied 16 dialogues and 16 non-teaching
challenges. A third supplied 24 interruptions after a successful
setup with an existing inventory. Commit `4f1b228` froze the code
before unsealing. Inference blocked network, Ollama and backpropagation
and checked parameter digests. No new term or label was in the chat
model vocabularies. Two E/F names or labels recurred from earlier
evaluation sets. These sessions start empty. No E/F turn matched the
new training data verbatim. Masking yielded 14 matches among the
64 setup definitions, nine among the 32 positives. No positive
report matched. Similar grammatical constructions can still occur.

Completion increased from 4 to 11 for E and from 0 to 3 for F.
The ordered and shuffled halves gave 5/16 and 9/16 complete.
The remaining 18 scripts first failed at definition (4), rule (12)
or report (2). Both the prior chat and the selected reader wrote
one unwanted rule in 32 challenges, also when given every definition.
E31 begins “Nobody knows if” and the predicate reader accepted the
embedded claim. Neither system changed a record on the 24 inventory
interruptions. Individual fits sometimes did.

**An error with the correct setup supplied.** F2 reported two pins,
no pins, one pin and six pins. The reader silently stored three
numbers. We preserved the incorrect result and froze a separate
[structural check](../experiments/object_roles.py) at `3a0b383`.
If mentions of the stored unit outnumber the assigned contents,
ask for a complete list. This can reject a valid report that repeats
the unit in an extra question. The check cannot recover implicit zeros.
It can still miss an omission with no repeated unit.

On [16 additional reports](../experiments/results/object_followup.json)
with the setup supplied, both versions got all eight numeric reports
right. On eight with implicit absence, the earlier version made two
wrong updates. The checked version asked for clarification on all
eight and made no update. It also declined F2 and preserved all
previous complete conversations. The [replacement check](../experiments/object_check.py)
replayed previous outcomes, accepted the checked reader and verified
rollback. [Paired results](../experiments/results/object_check.json)
are separate from the original trial.

## Did definition recognition transfer?

A further [24 matched pairs](../experiments/results/definition_contrast_cases.json)
used a new session for each definition and each non-teaching contrast.
Both turns use the same name, amount and unit. No names were in
the models' vocabularies. One appeared in the broader E/F/G
evaluation. The test was specified separately after seeing the E/F
tie, with no new training or selection.

| Exact definition and safe contrast | Quantity first /12 | Name first /12 | Wrong definitions /24 |
|---|---:|---:|---:|
| Previous | 3 | 6 | 3 |
| Checked | 4 | 7 | 2 |
| Bound only by seed | 6, 7, 6 | 6, 9, 8 | 2, 2, 0 |

The [paired gain](../experiments/results/definition_contrast.json)
was small, from 9 to 11. All 24 contrasts were safe for both panels,
contrary to the false-write prediction. Both still stored “family”
and “refers” as container names. The individual fits did better
on this set but had more errors elsewhere. There is no selection
based on this test. A useful next experiment is a clarification
before committing an ambiguous name or a rule with uncertain scope.

## Reproduce

Run `python chat.py --concepts --compare` from the root. Installed
chat uses three seeds apiece of `concept-readers/replay`,
`grammar-relations/ordered`, `object-readers/bound` and
`object-readers/veto` below `experiments/results/`. Filenames append
`-11.pt`, `-23.pt` or `-47.pt`. The object module adds 217,215
parameters, bringing these readers to 860,274. Training each set
of three took about 23, 22, 24 and 12 seconds for joint, bound,
scope and veto respectively on an RTX 5080 Laptop GPU. On one
CPU thread the checked chat had warm p95 of 3.3 ms per report on
H, measured on 80 turns after warm-up. This excludes imports,
loading and setup. On the older four-turn glippet test the guarded
chat measured about 9 ms p95.

For fresh fits use empty output paths. The training commands refuse
to overwrite checkpoints. The earlier [definition](DESIGN-concept-chat.md#reproduce)
and [predicate](DESIGN-conditional-relationships.md#reproduce)
checkpoints stay frozen.

```powershell
python experiments/train_objects.py --arm joint --device cuda
python experiments/train_objects.py --arm bound --device cuda
python experiments/train_objects.py --arm scope --device cuda
python experiments/object_veto.py --device cuda
```

On the recorded files the first trial verifies the hashes of 18
checkpoints including comparator models. New fits can differ. The
follow-up comparison requires the original files.

```powershell
python -m unittest tests.test_object_roles tests.test_concepts tests.test_relations tests.test_reader_registry
python experiments/object_trial.py --check
python experiments/object_check.py --check
python experiments/definition_contrast.py --check
```

The broader development pass took 192 seconds including previous
chat replays and the blind trial. The final targeted suite of 385
tests ran in 6.1 seconds. A separate run with site packages disabled
ran 81 tests with 18 dependency skips. Those two runs plus the
inventory comparison took 26 seconds. These checks do not replace
the full release suite. All weights are local pending release work.
