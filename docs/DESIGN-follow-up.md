# Can a reader recognize which change a speaker withdrew?

**Development protocol, written before new examples and scoring.**
The [previous study](TRANSFER-RESULTS.md) solved local identity once
the reference was known, yet missed seven of 16 inspected withdrawals.
Freeze new readers before requesting the two new samples. The existing
kinetic energy and density turns are development examples. Keep their
original comparison on the unchanged reader at `8b65686`.

## The decision

Given an accepted pair of changed inputs and one plain English follow-up,
which input should revert to baseline while its partner keeps the
accepted multiplier? Decline when neither choice fits. The answer is
a proposal only. The caller owns the conversation, names, units and
factors. No model writes state. Review the whole surviving plan before
applying a suggestion. A local alias or named factor can resolve a
reference. If a factor names both changes it cannot disambiguate them.

Evaluate two separate things.

1. Compare readers on **every** follow-up from the same accepted plans.
   First and last, single reference, nearest training example in cue
   space, a contextual rule, a small learned scorer and an optional
   larger loopback reader all get the same one-turn opportunity to
   propose a withdrawal. The rule, nearest example and learned scorer
   see the same anonymous cues. First and last see the plan order.
   The larger reader sees the named quantities and actual text.
2. Compare real sessions with and without a conservative clarification
   step. Keep the existing binder checkpoint and verification. Where a
   retrieval rule can already resolve the name, use it. When offering a
   possible reading, ask for confirmation and preserve the last accepted
   plan. Give the evaluation one scripted confirmation to check that
   the promised plan exactly matches what happens. Count rejected wrong
   offers as wrong offers. No claims about whether a human would accept
   an error or abandon a conversation.

## Sampling and decision rules

Each of two independent AI writers receives four accepted examples
about speed, voltage, rectangle area and molarity. For each example
request two withdrawals of each input, one underdetermined withdrawal
and one different request. No example follow-up, code or grammar is
provided. Keep all 48 responses and author labels. Ask a separate blind
reader to judge the target without the label. Report every disagreement.
Score against the original intent and separately on the agreed subset.
Synthetic writers and repeated formulas limit generalization. A raw
first/last policy should get 16 right and 32 wrong over the combined
set. Answers on the 16 ambiguous or other requests count as false
positives. Score the full accepted map, output and ratio rather than
crediting numerically lucky guesses on equal-degree inputs.

Train only on constructed patterns for two unnamed entities. Place
the vocabulary, role correspondence and factor recognition outside
the weights. The task is choosing the speech act in context. Never
give it the requested answer, equation, position in a dataset, writer
identity or true ambiguity flag. Check that reversing the local slot
names reverses a choice. Run CPU seeds 11, 23 and 47. Keep independent
checkpoints, weights and dataset fingerprints, report every reversal
against the rule and count cue overlap. If an exact rule solves all
the definite development turns with no bad offers, stop before fitting.

**Predictions.** A contextual rule should beat the single-reference
control on wrong offers. I expect the learned reader to solve at least
one missed turn, but doubt all three seeds will beat the rule on correct
offers with no extra mistakes for both writers. A learned advantage
requires that stronger result on previously unseen cues. A tie favors
the simpler method. No automatic application from this comparison.
Expect confirmation to recover at least one additional correct plan per
writer over the existing session with zero additional wrong direct
answers. Flag every wrong suggestion and block default use for any
silent mutation or incorrect confirmation. Record the failures before
any further development. Keep this study distinct from the independent
[receipt experiment](DESIGN-corrected-requests.md).

## Fixed training recipe

The first cue rule already misses explicit cases in both old samples.
Train on generated inventory, meeting and stage-setting revisions. The
encoder uses the two supplied input names, their aliases and multipliers
to assign local roles. Discard names, numbers and the subject domain.
Use one 16-unit GRU with 8-wide embeddings and three scores (first,
second, abstain), CPU, 18 epochs of 64-row batches, Adam at .01.
Average predictions in both input orders, enforce a .80 threshold
for a name and abstain without a grounded mention. Compare with the
nearest cue sequence by unit edit distance, abstaining on label ties.
Report any overlap after role reversal as well as literal matching.
Save each seed separately. The default session will initially try
only the rule for a confirmation after failed interpretation. Evaluate
the small model independently before any deployment decision.

## After the frozen C and D comparison

`336d411` records both wrong direct answers and the three unsafe
offers. Treat C and D as development data from here on. Keep the
comparison reproducible. Test a guard that sees the words before
the shared scanner discards which value or clause an amount refers to.
Expect it to block both wrong direct answers and improve coverage by
confirmation. Regressions on the earlier turns count against it.

After committing the guard, ask one more independent AI writer for
eight follow-ups each for force (mass tripled, acceleration doubled)
and triangle area (base doubled, height tripled). Include two definite
withdrawals per input, two unclear requests and two different tasks per
group. Compare frozen preview and guarded chat for each released seed
using the same author-intent and accepted-plan test. Record errors even
if the two readers agree. Expect at least one more confirmed correct
withdrawal without any new wrong answers or offers. A tie or an error
means this extra sample does not establish a gain. No training on it.
