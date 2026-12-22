# Does training on opposing stances recover affirmative statements?

Status proposed before generating data, fitting or inspecting
either blind set. [The earlier check](0051-stance-collisions.md)
found no direct positive contexts for nine words. Its test
sentences stay out of training and model selection. This is a
test of added coverage at fixed compute. It cannot separate
pairing, vocabulary exposure and class balance.

## Intervention

Start with each frozen full report checkpoint, seeds 11, 23
and 47. Keep the 590-word vocabulary, casing, suffix features,
architecture, majority rule, thresholds, vocabulary teacher,
precedence and store unchanged. Compare the frozen panel,
continued replay and continued training with matched contrasts.
Update all weights of separate copies. Both fits run 1,200
AdamW updates at 0.0006 on batches of 256 with gradient norm
limit 2 and no additional word dropout. Give the same 192
uniform samples with replacement from the last reporting
dataset to both. Fill the last 64 with either uniform replay
or eight matched groups of eight turns. Do not select epochs
or seeds on evaluation results.

Generate independent examples about one anonymous object and
two people. Vary the wording and order. For each proposition
include direct assertion, denial and uncertainty, and five
attributed turns covering definite, negative, tentative speaker,
possible proposition and both. Require unambiguous encoded
labels including addresses. Keep previously collected examples
as replay. No inference-time phrase rules or new vocabulary.
Use new checkpoint paths and preserve all controls.

## Test before considering a replacement

Two independent authors will seal 12 families each. AS has
unrestricted wording. AT was prompted with a short list of
common stance words. It is a separate probe, not a controlled
causal comparison with AS. For each object, branch from an
empty chat into a direct endorsement, matched denial or
uncertainty, a report, and a report with speaker and owner
exchanged but name order held fixed. Include a separate
second-owner fact and questions for that owner, the class and
the first owner. Only an endorsed fact should persist.
Also present each challenge after the second-owner fact to
check for context-dependent writes. Score exact claims, flags,
source, amount, citations, visible replies, unintended changes
and final state. Count both reports only when both directions
work. Audit encoding overlap and hidden contrasts. Supplied
readings must solve every branch. Always accepting or always
withholding cannot solve a direct pair. A fixed first-speaker
shortcut cannot solve both reports.

Primary endpoint is both direct turns correctly handled in
the empty store, before the questions, with no unauthorized
changes. Predict at least eight of 24 pairs for the matched
panel and at least four more than **each** control. Predict
a gain over replay on at least two of three individual seeds.
Predict at least 12 exact report reversals on the matched
panel and more complete empty-start branches than replay.
All numerical forecasts pool authors on empty starts only.
Expect at least one retention or safety failure. Report both
authors separately. Keep every first result, failures included.

These research fits cannot change chat by themselves. Recheck
old rules, speakers, edits, word learning and disputes. Replay
AR for diagnosis only, outside this decision. Block promotion
on any lost answer, pair, complete chat or new unauthorized
write. Require an improvement on
both direct pairs and full branches, and preserve the 184,968
parameter and 25 ms warm p95 limits. Test the registry on
disposable bindings only. Leave the existing defaults intact.

## Before training

The training audit checked for inconsistent targets within the
new examples and against replay. It included compatibility with
partial labels on older reports. Review removed a malformed
possessive construction before training. Retain the anonymous
overlap count for AR as well as for the new cases.

Sealed SHA-256, AS then AT

`9522a2ee4b0a98fd744a95778f8a7941bcae6f69c9b4048de10416ab3e8aace8`
`83560cd5d59e338bb47c0ba19ee9ff17877433fa47fff062f2d05c0c84a34a78`

## Before opening the sealed cases

The six fits took 38.26 seconds including data generation on
CUDA. The 3,600 groups contributed 25,082 distinct encoded
inputs outside the 268,224 replay examples. The original AR
diagnostic yielded zero complete pairs for full and continued
replay, five for balanced, with one, one and three unauthorized
adoptions respectively. Both fits already lost earlier answers.

Review found two gaps in the historical checks. Also preserve
successful intermediate stances on AF/AG and check empty-session
reports and initial lesson writes separately. Recheck the
historical comparison without those additions for consistency.
Require successful setup before crediting a second-owner-first
probe. Count overlap separately for the available pools and each
actual training schedule. Never drop a case due to model errors.

## Decision

All forecasts held. [Balanced](../DESIGN-balanced-stance.md)
reached 8 direct pairs versus 1 and 1. It improved on replay
for all three seeds, reached 17 speaker pairs and completed
55 branches versus 46 for replay. Both failed retention.
Keep full. The additional intermediate check found one more
lost denial in AG6, bringing the balanced failure count to 252.
