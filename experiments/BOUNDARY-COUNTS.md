# Can the frozen CNN select phrases for lookup?

After opening both [two-turn writers](../docs/adr/0133-source-counts.md),
a supplied-span [diagnostic](NOUN-PROJECTION.md) gave 22/24
correct on the second writer using the longest known suffix.
Keep the original comparison frozen. Try to recover the effect
without supplied phrases. This is an opened regression experiment.
Use no model updates, task labels, extra lexicon or phrase rules.

At the same fallback, require a majority of the three frozen
masked usability decisions and take a strict majority vote on each
tag. Only an indefinite article with a background vote may lose
its number interpretation. Decode the whole sequence with the
original reader, preserving the full source of each label. On
split questions require all item and quantity labels in the
previous message and the category in the current one. Use the
longest known suffix per phrase. Present the source and lookup
strings separately in the explanation. Make no claim of unit or
sense preservation.

Compare the selected reader to keeping all phrases whole,
the last token only, removing history, the CPU reference, and
the unrestricted noun hypotheses of 0133. Measure the number
of previously new public errors retained, lost or created across
all 1,750 responses. Check all scripts, both turn orders as
presented in 0133 (split and joined), missing sources and each
prior control. Keep first-turn numbers and unsupported commitments.

Predict at least two more complete pairs with correctly identified
source spans and inclusions on the second writer than 0133 and
at least one fewer on the first. Predict at least 100 more
public successes than default and at most 25 newly wrong numbers.
Expect at least one wrong compound interpretation or lost item.
Require exact Rust/Torch equality of visible responses and
evidence before interpreting results. No promotion on these cases.
