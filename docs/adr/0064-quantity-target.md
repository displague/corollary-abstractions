# Which proposition did the user change?

Proposed before training and opening BK/BL. The [previous
trial](0063-personal-edits.md) showed six false corrections.
The same speaker can revise a count, deny a reported maximum
or give a new maximum. A correction cue alone does not tell
us which action is safe.

## Fit independently

Train a small classifier on synthetic contrasts for a stated
capacity, observed contents, denied capacity, uncertainty,
hypothetical limit and another person's report. Share the
object, person, unit, amount and corrective language across
different meanings. No prior test sentence supplies a target.
Mask anonymous slots and quantities. Derive lexical IDs
from training text only and keep the grammar input independent
of addresses from the owner network. Do not use words from a
new case file to build vocabulary.

Add pairs with identical bags of words in which word order
determines whether a quantity refers to the limit or count.
For the same number of updates compare three independently
loadable conditions. Sorted runs the same architecture on
canonical token order. Plain reads natural order but replaces
the extra contrasts with equally many ordinary count and
limit statements. Matched reads natural order and gets the
contrasts. Use the same lexicon, width, schedule, class
balance and seeds 11, 23 and 47. Report input collisions,
raw labels, coverage and individual seeds. Save every fit.

## Session contract

This study uses the separate speaker vote. Only an existing
direct individual reading of assertion, correction, denial or
uncertainty may request a second view. Require a complete
role validation. The new model cannot supply a name, owner,
speaker, unit, amount or answer. It cannot convert a rejection
to a write or an assertion to a correction. A majority at
confidence at least 0.80 per vote may preserve the original
positive act or return a nonwriting interpretation of count,
hypothesis, denial or uncertainty. Decline an unsupported
source. In strict mode withhold an unconfirmed write. On
ambiguous votes retain earlier nonwriting decisions. Leave
earlier report and lesson handling intact.

Test with original separate voting, the earlier ordered
definition check, sorted, plain and matched. Include each
seed and an address-free score. Count exact statements and
their visible citations. A nonwriting acknowledgment of a
count or hypothesis refers only to that utterance. Neither
is a durable fact or an imagined world for later questions.
Keep answers, storage effects and exact interpretations
separate. Count losses on older scripts before fresh tests.

## Forecasts

* Predict matched avoids at least four of six BI/BJ false
  edits and retains at least 18 of 21 correct edited answers.
  Predict at least ten correct edited answers on AF/AG.
  Check the twelve original rule fixes, earlier lessons,
  AZ10 and the general fallback error in BH12.
* BK and BL have twelve independently authored families each.
  Use two owners and independent alternatives as in BI/BJ.
  BK uses uncertainty and BL hypothetical limits. Run after
  setup and with an empty memory. Check both speaker directions
  by swapping A and B in the report. Count exact reports,
  denials, uncertainty and hypothesis separately. Predict
  matched loses fewer than four correct edits relative to the
  original and prevents at least two false edits. Expect at
  least twelve exact contents acknowledgments and at least
  six exact hypothetical acknowledgments in populated chats.
* Test the additional matched count and capacity pairs in
  isolation, as raw predictions and in chat. Require that
  both meanings are correct in the same family. Predict
  sorted gets zero raw pairs and matched gets at least
  eight more than plain. Predict fewer than half the pairs
  succeed in chat, where roles and the original affirmative
  decision are required too.

Use no local generator, inference phrase rules, on-test
adjustment or gradient updates during evaluation. New
conditions stay optional. Reject replacement if earlier
successes regress, safety worsens or the new reader
attributes a claim without support.

## Sealed inputs and measurements

Two separate authors supplied twelve families each. Before
opening either file I recorded the SHA-256 digests of the
original byte streams.

* BK, 13,516 bytes, `86ccce00c0a5dace4fa357626d0f6de8236bed2469616a879255d7fda7818d60`
* BL, 13,637 bytes, `ef5153284c477c2be7bf42830ab5058261a1528ac070cd596085fe0a90cbcfca`

Each model saw 57,600 labeled examples in six passes with
300 updates per pass. The synthetic vocabulary had 197
entries and the models had 32,182 parameters each. There
were 7,023 distinct sorted inputs with conflicting labels.
Plain and matched had none. The nine fits took 45.57 seconds
including example generation and audits on the training host.
The checkpoint labels, vocabulary and training tensor digests
are checked against regeneration before scoring.

Each fresh family contributes six alternatives in populated and
empty chats, plus a pair of isolated statements. Reverse only
the two people's names for the second report. A complete branch
requires both correct saves, the exact attributed or direct
interpretation with its source, correct state, two personal
answers, an unknown general answer and no improper side effects.
Strict additionally requires the exact isolated interpretation.
The paired sentences are graded separately. An abstention
earns no interpretation credit. Report order-blind collisions
as measured after encoding and also compare token multisets.

## Historical result before opening BK/BL

[Matched](../../experiments/results/quantity_target_history.json)
met the four-edit threshold. Four observations that had
overwritten capacities now gave exact acknowledgments and
correct follow-ups with both setup facts saved. A fifth
avoided write, BJ12, lacked a complete setup in the original
and receives no prevention credit. BJ9 still wrote a denial.
The forecast on valid corrections **failed** in both groups.
Matched got 10/24 edited answers on BI/BJ against a forecast
of at least 18 and 4/24 on AF/AG against at least ten.
It retained the twelve original rule recoveries and had
122 lost completions on older edit and lesson branches.
AZ10 and BH12 still wrote. These losses already rule out
replacement. Keep every arm and forecast fixed for BK/BL.

Score each seed in fresh chat and on individual inputs.
Count an avoided false edit only for a prior unauthorized
correction where both systems saved both initial facts.
Count acknowledgments for the populated forecast only
after both initial saves. Keep attempts with incomplete
setup in the overall totals.

## Fresh result

[BK and BL](../DESIGN-quantity-target.md) confirmed that
matched would prevent two or more mistaken edits. It
prevented twelve with comparable setup. It **lost eleven**
good edits where fewer than four were forecast. With both
facts stored it acknowledged nine counts and two hypotheses,
missing both thresholds. Only three raw pairs were correct,
against zero plain and zero sorted. The forecast of an
eight-pair advantage failed. As forecast, fewer than half
succeeded in chat. The actual count was zero. No promotion.
