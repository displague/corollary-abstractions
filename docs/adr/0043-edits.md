# When a direct edit is mistaken for a rejected value

Start from `1584c28`. [AD](../DESIGN-owners.md) identified seven
stale answers from the replay panel. Supplying corrections removed
all seven. We still need to know which parts of those readings
failed. Expect wrong or low-confidence stance before address errors
on at least four of seven. Inspect the votes on AD only. No tuning
on fresh conversations.

## Proposed measurement

Have two independent authors write AF and AG, 12 families each.
In each family the same two named owner records and questions
surround five alternative turns with the same proposed amount.
Only one directly corrects a prior limit. The other four deny,
speculate or introduce someone else's view with the owner and
speaker reversed in a pair keeping mention order. Balance the three
stances on reports. Each branch starts a new offline chat.

A keep-everything baseline should preserve four of five branches
but miss every edit. Always adopting the latest proposed value
should preserve only one in five. Neither should resolve a single
whole family. Expect 0 of 24 reversal pairs from choosing a speaker
by fixed name order. Check the same interpreter with all labels
and addresses supplied before crediting any language model.

Score partial edits on established memory separately from all six
turns through chat. Count exact speaker, stance, name, unit, owner,
value and source text, correct withholding, unauthorized writes,
final facts, evidence-backed answers for both individuals and
unknown class answers. Distinguish stale values from unknowns,
abstention and other wrong answers. An entire family requires all
five independent branches. Keep prior readers and weight files
intact, with no new matching rules or changes to default chat.

## After inspecting the seven missed AD edits

All seven lacked a majority confident in the edit label. Of 21
individual predictions, 20 had all four required word positions
right, 19 also cleared every position threshold. The only incorrect
set of addresses was a low-confidence edit prediction. Preserve
the external vocabulary pattern, address selection, majority rule
and confidence thresholds. Focus training on action and source.

Fit two extensions of replay with the same generated additions,
architecture, optimization and three seeds (11, 23, 47). Contrast
sees alternative stances around the same fact, including rejecting
a new number versus retracting an old one, and moving the source.
Marginal also penalizes the probability missing from the correct
action and source across joint labels. No extra inference weights.
Nominate contrast before training. Evaluate marginal independently
even if it wins on development. Do not retrain on AD or AE.

Predict contrast gets at least 9/12 AD edits exactly right and
at most two stale AD answers, retaining the 51 previous successes
and 12 critical fixes. On the 24 fresh families predict at least
six more exact corrections on established state than replay,
at least four fewer stale answers in full chats and at most two
unauthorized writes on 96 established non-edits. Expect at least
eight clean source reversal pairs and six complete edit chats.
Predict marginal gets at least two more established reversal pairs
than contrast without increasing bad writes. Record the whole
family score even if it is zero. For established state supply the
initial facts and question readings only. Keep every intervention
unassisted in both regimes. Separate any all-supplied control.
Check for leakage after masking and for collateral changes to
earlier tasks. No promotion on the strength of an assisted result.

## Freeze before AF and AG

The contrast and marginal panels each produced 12/12 exact edits,
24/24 correct personal answers and no stale answers on AD. They
retained 51/64 earlier completions and the 12 critical fixes.
The original nomination stands. On AF and AG use the same full
readings and require exact owner, speaker, stance and withholding
on both halves of a clean reversal. A stale answer must match the
exact question and cite the superseded value and statement.

SHA-256 of the original independent files in AF, AG order

`0917a082f1d9ca7edc66c504612e4862a16668f8b04a106af3ba84b67b06390a`
`e433bc31d21d9fc41c1ba4e364e465ed5a901287adbf4cdeecf58b6a1e9ade9b`

SHA-256 of the six binary checkpoint digests in filename order

`3b2fa874be5c20d14410134da59bba013b7909f4c0937987c53b600eff1e226a`

## Separate diagnostic after the fresh run

Contrast recognized every correction but completed 51/60 AF and
only 4/60 AG branches. On AG its final personal memories were
right more often than its paired answers. Supply the two initial
statements alone, then the three questions alone. Compare against
the recorded zero and five supplied turns without changing any
intervention. Predict perfect questions recover at least five more
complete AG branches than perfect initial statements, with the
difference smaller on AF. Check all three panels and keep the
original trials intact.

An existing limit can also prevent an incorrect assertion from
taking effect. Replay all 96 non-edits with no facts in memory.
Predict at least one unsafe contrast assertion in this condition
despite zero writes with the facts supplied. Compare the actual
record changes with the proposed actions on both conditions.
Treat this as a diagnostic on existing data only.

## Memorization check after the two interventions

The two authors differ sharply. Contrast encountered eight
intervention inputs matching training after masking, including
one direct correction. Remove any intervention matching either
training pool at the token ID and suffix level. Expect at least
20/23 remaining corrections and 75/112 remaining interventions
with exact meanings for contrast. Check the actual union size.

Can a simple memory of examples explain that result? Compare
contrast with retrieval on the same generated training set,
including the unrelated tasks. Give retrieval the same token IDs,
suffixes and capitals. Use maximum Dice similarity on the set of
unigrams, bigrams and trigrams, first training example on ties.
Transfer the joint label and word roles by unit-cost sequence
alignment. An unaligned required position abstains. No tuning or
nearest-neighbor threshold. Use the same validator, records,
real chat path and exact questions. Predict at least five more
novel edit readings, ten more exact novel interventions and ten
more end-to-end successes for contrast. Report any missing
advantage and count bad writes even when no answer is given.
This comparison is post-study on known material.
