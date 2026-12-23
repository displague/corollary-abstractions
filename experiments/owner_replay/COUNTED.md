# Learn the counted noun separately from its container

The [contrast pairs](FACT_LOSS.md) revealed an incompatible role.
A tin containing beans and a stock of beans both count **beans**.
The tin is a separate address. Compare a fixed size reader with a
separate pointer for each before integrating with memory. Only
measure the grammatical link. A correct noun cannot authorize a
write or settle whose assertion to believe.

## Training

Keep the existing 9,545 parameter architecture, three seeds 11/23/47,
24 epochs, one CPU thread and 154-word vocabulary from the earlier
training-only property patterns. Use four outputs for the positions
of the owner, container, counted item and amount. On project data
also distinguish whether a count or limit was mentioned, regardless
of stance. This task does not authorize accepting the mention.

Use the two observer and two judgment training sources directly,
with no previously opened examples. Compare these four conditions.

1. The 320 patterns with randomized names, containers, counted nouns,
   quantities and judgment predicates.
2. English Web Treebank r2.19 training sentences with exactly one
   decimal integer token attached by [nummod](https://universaldependencies.org/en/dep/nummod.html)
   to an alphabetic common noun. Supervise only item and amount.
3. The union, keeping the same per-source sampling. This increases
   the number of training updates. Avoid causal attribution of a
   difference to the corpus alone.
4. The same union with zero, one or two random alphabetic modifiers
   before the counted item on project examples. Supervise its head
   at its new position. Keep the same template count. **Select this
   arm before evaluation.** Add no phrase rules at inference.

Use the project's ordinary tokenization on the space-joined basic
treebank words. Count exclusions and remove exact masked token
repeats of training lines from dev reporting separately. Keep
test untouched. Use only the [pinned source](../../data_sources/manifest.json).
Never publish raw external examples. Save independent model files
and confirm byte reproducibility. Check native and Python decisions.

## Tests

Score the existing opened contrast pairs for engineering only,
the eligible EWT dev rows, and a new writer after all fits freeze.
Use the matched first alphabetic token after the number and the
last alphabetic token as controls. The previous model's box pointer
is a diagnostic of role mismatch. Require all three individual
results and the majority vote. Include coverage and abstentions
from disagreement, adjacency versus non-adjacency, right container
and item together where available, and both members of pairs.
Report fractions and time separately from Chat. No task routing,
Ollama or comparison of isolated pointers to conversational answers.

Ask a fresh writer for 16 pairs with one owner, one integer and
one named container on each line. Each pair changes which noun the
number counts, with at least one head separated from the amount by a
modifier. Vary order, including clauses where a container follows
the count. Keep all pairs and measure whether the requested contrasts
actually hold. Obtain independent annotations apart from the writer.

Expect the project-only item reader to improve on using the old
box location for counted items, yet struggle with intervening
modifiers. Expect the selected vote to beat first-after on fresh
pairs, improve over the project-only arm on non-adjacent dev heads
and recover at least half the fresh cases with both roles right.
Failing any prediction remains reportable. This study cannot
replace the current reader.

Before any evaluation, training review found two confounds.
The modifier generator consumed the same random stream as the
training examples. Rebuild that arm with an independent stream
from an unused random placeholder before freezing. All synthetic
items end in “s”, so include the first alphabetic token ending
in “s” after the number as a further head control and report
abstentions. Keep the one repeated project pattern in all arms.

## Follow-up after seeing the first scores

Freeze the initial four conditions. On the 32 new sentences
the selected vote got 30 items versus 26 for the suffix baseline.
Its only item errors were “white mice” and “fossilized teeth”.
The new writer is now open. Treat these next comparisons only as
diagnostics. Do not replace the selected reader or reuse the
sentences for training.

Train a fifth, project-only group using exactly the same modifier
renderer as the selected group to complete the factorial comparison.
Expect it to recover at least half the 21-item gap from plain
project training on this writer. Compare the eight non-adjacent
treebank dev cases too. Total training updates still vary.

On the 23 new sentences with one intervening alphabetic word,
replace the modifier and counted word with two distinct anonymous
out-of-vocabulary tokens. Vary only their final-s flags in all
four combinations. Compare the selected, both project-only and
other two votes and the suffix baseline. Include a position-only
second-token control. Expect the selected vote to lose at least
five items with the s only on the modifier versus only on the item.
This uses supplied positions and edited synthetic features. It
cannot increase the measured generalization score.

## Second independent writer

A reviewer discovered a post hoc control that appears to solve the
first writer's item task. Choose two tokens after the integer if
that token is an alphabetic word outside the learned vocabulary,
otherwise one token after. Test this on all three sources before
any new claims. Withhold this cue from the new writer and keyer.
Keep it out of the conversational runtime.

Freeze all five groups. Ask another writer to use 16 pairs with
the same roles, changing the counted noun, varying offsets by
using unmodified items, multiword modifiers and at least four
head-before-count examples. Include following adverbs, irregular
plurals and a mix of counts and limits. No substitutions based on
the actual vocabulary. Obtain a separate independent key. Check
realized distances, order and how often the same encoded input
occurs. Report every group, the six controls including the old
box pointer, all-item and paired accuracies and ties or failures
before accepting a claim. Predict both the selected panel and the
new shortcut lose at least six hits from the first 32-line writer.
Expect the new panel to beat the shortcut on items and to recover
both roles on at least 16 lines. Retain wrong answers separately
from abstentions. This remains an isolated component test.

Also include the reviewer's simpler ID-only variant (test for
an unknown ID at the second position, without the alphabetic
condition), and the first possessive s plus one, else first in
plus two for the container. Missing and out-of-range addresses
abstain. On the second writer request more varied possession
and container descriptions. These post hoc shortcuts on the
first writer have no authority to answer chat questions.
