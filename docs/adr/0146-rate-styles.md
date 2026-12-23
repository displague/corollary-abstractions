# 0146. Hold out examples and grammar separately

The first diagnostic (untracked scratch before writing this
record) predicted at least 20% divisor-first among three-number
ratio training cases, under 150 without prior state, then
at least 80% exact program and unit on fresh generated
examples with that position. It found 313/945, 55 and 178/178.
Across positions a new seed with no duplicate ordered vocabulary
IDs gave 541/541 for both frozen and preserve-division decisions.
Independent syntax gave only six numerical hits in 24 rates.
Reproduce that split and evaluate the program alone on both.

Before lexical masking, predict that hiding the spelling
immediately after each literal everywhere in the same example
will preserve at least 80% correct generated programs but
leave at least a 30 point gap to the independent questions.
Preserve all equality features, token positions and quantity
counts. Compare also when *all* words are unknown except
the number token, leaving the same structural inputs.
Expect the controlled generated advantage to fall below
20 points then. This is a diagnostic on opened inputs.
No extra knowledge or new phrase rules enter ordinary Chat.

## Results and decision

[Reproduction](../../experiments/legal_style.py) · [Counts and digests](../../experiments/results/legal_style.json)

Both training predictions held. Of 10,050 mixed rows, 945
supervised new three-number ratios with 313 divisor-first.
Of 186 with no previous problem, 55 had it first. The first
position was represented during training. Its absence cannot
explain the zero of eight on [independent wording](0145-legal-roles.md).

Seed 61102 makes new examples using the training generator.
Keep only three-literal ratios and the first occurrence of
each ordered vocabulary ID sequence absent from all mixed
training rows, including prior-context examples. Test the
same three frozen quantity readers on both sets without
supplying a formula. A correct program requires both factors
and the divisor at the right addresses. As in the original
reader, voters must agree on the output index before any
program is accepted. Disagreement counts as a pass. The generated set
also supplies the output-unit index. The 24 writer cases are
the opened ratios from the previous test. No test label is
fed to the reader. These are component decisions, before
Chat fallback, with no new independent writer here.

| Vocabulary available | Generated right /541 | Writer right /24 | Generated unique unseen | Writer unique unseen |
|---|---:|---:|---:|---:|
| All | 541 | 6 | 541/541 | 6/24 |
| Hide words following numbers | 541 | 5 | 510/510 | 5/24 |
| Only number markers | 142 | 1 | 5/29 | 1/22 |

This table uses the preserve-division panel. The original
panel got 541, 541 and 132 on generated inputs and 4, 4
and 1 on the writer. With full vocabulary both panels
also got every generated target index right, including
178/178 first-divisor cases. Always choosing the most
frequent position would give 283/541 or 8/24 when the
family is supplied.

Replace the affected spelling everywhere with the existing
unknown token. Keep equality, addresses, membership and other
features fixed. A following word can be an adjective or a
function word. It is only a proxy for familiar item names.
Hiding it leaves a 79-point difference, confirming both
predictions for this condition. Hiding all other words too
leaves 22.1 points on the complete samples, missing the
under-20 prediction. That comparison includes 497 generated
rows whose masked token IDs now match training. With repeated
and training-matched sequences removed under each mask, the
last gap falls to 12.7 points on just 29 and 22 rows.
Only ordered ID strings are compared for overlap. Remaining
features can still distinguish occurrences.

Do not infer general English competence from unseen inputs
drawn from familiar templates. This contrast also changes
domains and wording together. Next reserve entire grammatical
constructions, vary noun spellings independently and make
identical numbers support different operations or no answer.

With the pinned GSM8K training archive and the existing mixed
weights installed, run `python -B experiments/legal_style.py`.
One CPU thread took 3.18 s including imports. The diagnostic
uses batches of 32. No training or default change.
