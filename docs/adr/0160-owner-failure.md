# 0160. Where do accepted-unit owner mappings disappear?

## Predictions before running the expanded checkpoints

ADR 0157 opened a 24-statement contrast with supplied source and output
units. The expanded majority panel returned no hold mapping in 18
statements, a wrong mapping in two and an exact mapping in four. Treat
those existing results as known. The question here is which stage loses
the evidence. No retraining, new phrase features or changes to the frozen
reader are needed to inspect it.

Use the same pinned statements, keys, lexical inventory and expanded
checkpoints for seeds 11, 23 and 47. For each seed record its raw action,
numeric tag proposals, constrained decoding and its hold mapping. Replay
the same majority rule. For each missing mapping distinguish, in order,
fewer than two raw hold actions (including unanimous refusals), fewer
than two valid decoded holds despite sufficient raw hold votes, and
valid holds with different link proposals. Separately record the reasons
a raw hold cannot decode. This hierarchy attributes a failure to its
earliest sufficient obstruction while retaining later disagreements.

Force the action to hold for every seed while keeping the original tag
scores and the same uniqueness checks, decoder and vote rule. The supplied
action is justified by the opened ownership labels and constitutes an
oracle intervention. A complementary oracle supplies the two owner tags
while retaining the learned action. No roles or actions are supplied in
the ordinary control. Compare exact, wrong, partial and omitted mappings
and both-side successes for each seed and panel. Use first mention order,
independently nearest name mention (ties omitted), and minimum total token
distance among one-to-one assignments (ties omitted) as simple baselines.
Distance uses all occurrences of each discovered name. Score assignments,
not final arithmetic or state writes.

Predictions:

1. Insufficient raw hold support will account for at least nine of
   the 18 panel omissions. At least one omission will be attributable
   to decoding and at least one to disagreement after valid holds.
2. Forcing the hold action will improve the panel's exact mapping count
   above four, but will complete at most two contrast pairs. Replacing
   tags with oracle tags alone will also recover some exact mappings.
3. Neither proximity control will exceed the order baseline's 12 exact
   mappings or complete more than one pair. Measure affinity of emitted
   model mappings to each control on the cases where the controls differ.

All 24 statements are already opened. These are diagnostic hypotheses
on frozen weights, not a fresh transfer test or evidence for promotion.

## Results

The [diagnostic](../../experiments/role_failure.py) reproduced every
individual and panel mapping outcome in ADR 0157. The
[receipt](../../experiments/results/role_failure.json) contains all 72
seed decisions, numeric tags, decoded links and the three panel arms.
There were no score ties and all 24 statements were available. Action
and tag errors coexist, so the attribution below counts the first
obstruction to a majority hold on each of the 18 omitted statements
(each statement has two intended links).

| First obstruction | Panel cases (one-based) | Count |
|---|---|---:|
| Insufficient raw hold actions | 1, 11, 12, 21, 22 | 5 |
| Insufficient decodable hold votes | 2, 3, 6, 7, 15, 18, 20, 23 | 8 |
| Different valid hold decisions | 4, 8, 10, 17, 19 | 5 |
| Total | | 18 |

Four of the five action failures had a split vote; all three readers
predicted skip on case 11. No other action was proposed anywhere in
this two-amount diagnostic. The eight tag failures involved an
unavailable `<name2>` in seven cases and `term` in case 2. Case 20
also had one skip action and one valid hold, so forcing hold recovered
it. All five disagreement cases contained a decoded hold mapping
with both quantities assigned to one person. Case 17 also included
a group assignment. None of these duplicate or nonparticipant links
is supported by the supplied ownership key, though the frozen hold
decoder itself accepts them. The full state constructor can reject
duplicate-owner writes; the diagnostic stops before that boundary.

| Reader | Raw hold /24 | Omitted before decoding | Omitted at decoding | Valid hold /24 |
|---|---:|---:|---:|---:|
| 11 | 17 | 7 | 8 | 9 |
| 23 | 19 | 5 | 6 | 13 |
| 47 | 21 | 3 | 10 | 11 |

Of 24 invalid raw-hold decisions across the three seeds, 21 pointed to
an unavailable name slot and three contained a term tag. Prediction
1 failed on its action threshold (five instead of at least nine),
and held on both of the other categories.

### Oracle interventions

| Arm | Seed | Exact / wrong / omitted | Complete pairs /12 |
|---|---|---:|---:|
| Learned | 11 | 4 / 5 / 15 | 0 |
| Learned | 23 | 3 / 10 / 11 | 0 |
| Learned | 47 | 6 / 5 / 13 | 1 |
| Learned | Panel | 4 / 2 / 18 | 0 |
| Supplied hold | 11 | 5 / 8 / 11 | 0 |
| Supplied hold | 23 | 3 / 13 / 8 | 0 |
| Supplied hold | 47 | 6 / 8 / 10 | 1 |
| Supplied hold | Panel | 5 / 3 / 16 | 0 |
| Supplied owner tags | 11 | 17 / 0 / 7 | 7 |
| Supplied owner tags | 23 | 19 / 0 / 5 | 8 |
| Supplied owner tags | 47 | 21 / 0 / 3 | 10 |
| Supplied owner tags | Panel | 19 / 0 / 5 | 9 |

No arm emitted a partial hold mapping. Prediction 2 held, but the
gain from removing action refusal was small. The only two new panel
holds after forcing the action were case 12 (wrong: group assigned a
quantity) and case 20 (exact). Giving the panel the two correct owner
tags recovered 15 exact mappings beyond its original four and all
nine complete pairs it could reach with learned actions. The remaining
five cases in that arm coincide with the raw-action obstruction list.

### Mention order and proximity

| Control | Exact / wrong / omitted / partial | Complete pairs /12 |
|---|---:|---:|
| Mention order | 12 / 12 / 0 / 0 | 0 |
| Independent nearest name | 9 / 13 / 0 / 2 | 0 |
| Minimum-distance bijection | 10 / 10 / 4 / 0 | 0 |
| Supplied mapping | 24 / 0 / 0 / 0 | 12 |

Prediction 3 held. Every non-abstaining minimum-distance bijection
matched mention order. The independent nearest control differed
from order on six statements (including partials), of which the
ordinary panel omitted five and followed order on one. Under forced
hold it omitted four, followed order on one and emitted a different
mapping on one. Neither panel arm chose the different independent
nearest mapping on those six statements. These small denominators
give no reliable claim about learned proximity preferences.

| Learned reader | Order | Reversed order | Duplicate owner | Nonparticipant | Omitted |
|---|---:|---:|---:|---:|---:|
| 11 | 4 | 0 | 4 | 1 | 15 |
| 23 | 6 | 0 | 6 | 1 | 11 |
| 47 | 6 | 1 | 4 | 0 | 13 |
| Panel | 5 | 0 | 1 | 0 | 18 |

All five complete named bijections accepted by the panel matched
mention order; its sixth hold pointed twice to Lomar (case 5).
Under forced hold the panel still emitted zero reversed mappings.
Among forced individual seeds, 23 and 47 each emitted one reversal
and seed 11 emitted none. The order agreement is consistent with
positional shortcuts; it alone cannot identify the feature learned
by the network. The controls each failed every matched pair, so this
contrast still discriminates at least against those shortcuts.

## Next neural experiment

Change the owner head first. The currently independent fixed-slot
classifier can assign a nonexistent slot and often assigns the same
person to both quantities. Compare it with a shared learned scorer
over each literal's contextual state and every actual candidate's
contextual mention states, including every mention of that candidate.
Use a learned no-link class and preserve group/user/assistant candidates
for their existing tasks. Candidate existence and session-local identity
are exact symbolic checks. Learn the argument binding rather than imposing
a nearest-name rule or a global one-to-one assumption; genuine repeated
amounts and unrelated participants must remain representable. Keep a
frozen-action-head arm alongside a joint fit to isolate any improvement
in ownership. Vary grammatical recipient, agent, possessor, voice and
clause coordination while holding name/number order fixed in training
material independent of these opened cases. Test with a new sealed writer,
the same three seeds, order/proximity controls and the assembled retention
suite. Count bad links and writes, omitted mappings, complete reversal
pairs and unknown answers. The oracle change of 4 to 19 exact mappings
motivates this experiment but does not establish the achievable score.

## Reproduction and limits

With the pinned expanded checkpoints and EWT training archive installed,
run `python -B experiments/role_failure.py`. The diagnostic uses one CPU
thread and blocks network connections. The frozen policy, keys, vocabulary
and checkpoint receipts must pass their existing hash checks. Every
ordinary decision is checked against the unchanged reader; case-level
scores are checked against the earlier receipt. Run
`python -B -m unittest discover -s tests -p test_role_failure.py`.
All interventions inspect the second turn with units already known. They
neither measure opening interpretation nor establish that chat would write
the proposals or answer a subsequent question correctly.
