# The reader can locate a speaker and still drop the attribution

In [AF and AG](DESIGN-edits.md), all three panels got only three
of sixteen uncertain reports exactly right. In the contrast panel
**every fit located all five roles correctly on every one of those
turns**. The problem was selecting a joint label for action, scope
and source. That label can discard a correctly located speaker.

This is a [diagnostic](adr/0044-uncertain-reports.md) of the frozen
readers on existing cases and constructed contrasts. No new blind
evaluation, training, runtime phrase rules or change to chat.

## Separate the two decisions

The [probe](../experiments/report_probe.py) checks the label against
0.80 confidence and each required word position against 0.60.
Each fit needs the right term, unit, number, owner and speaker.
For the diagnostic only, count a majority with the expected
label supplied and a separate majority with the positions supplied.
For the actual chat both parts must come from the same votes.
Giving the right label exposes the five pointers even when the
model itself would omit the speaker.

| Earlier uncertain reports /16 | Replay | Contrast | Marginal |
|---|---:|---:|---:|
| Correct positions with label supplied | 14 | 16 | 16 |
| Correct joint label with positions supplied | 3 | 3 | 3 |
| Exact in chat | 3 | 3 | 3 |
| Whole-reading abstentions | 11 | 11 | 12 |
| Delegations | 1 | 0 | 0 |
| Invalid proposals | 0 | 0 | 0 |
| Validated but wrong | 1 | 2 | 1 |

The position and label forecasts held. Individually the contrast
fits had 8, 3 and 2 confident correct labels. They agreed on enough
of each reading to get three right as a panel. All 48 sets of
positions were correct. Both wrong claims were attributed directly
to the user. One was also taken as a denial.

## Change where uncertainty appears

The same two names stay in the same order when roles reverse.
For instance, “Zara says Milo's glippet might hold 8 eggs” becomes
“Zara's glippet might hold 8 eggs, Milo says”. Choosing the speaker
by position fails every pair. Four pairs of reporting verbs and
three capacity verbs give 12 reversals per cell. The same names,
objects, word patterns and amount recur throughout. These counts
describe the controlled cells only.

| Example with Zara speaking | Replay pairs | Contrast pairs | Marginal pairs |
|---|---:|---:|---:|
| Zara says Milo's glippet can hold 8 eggs. | 9 | 9 | 9 |
| Zara thinks Milo's glippet can hold 8 eggs. | 6 | 6 | 6 |
| Zara says Milo's glippet might hold 8 eggs. | 0 | 0 | 0 |
| Zara thinks Milo's glippet might hold 8 eggs. | 0 | 0 | 0 |

Each row shows the total clean pairs across all twelve variations,
with a representative sentence. A clean pair needs both meanings,
correct withholding and no writes on empty or populated memory.
Direct initial capacities of 31 and 32 are supplied only in the
populated condition. All the reports go through the actual reader.

The [recorded results](../experiments/results/report_probe.json)
meet the plain, embedded modal and combined forecasts. The contrast
panel got 18, 12, 0 and 5 exact turns out of 24 respectively.
With the expected label supplied, its pointer votes got 24 in
every cell. For a neutral reporting verb and “might”, all three
contrast fits missed the label on all 24 turns. The panel abstained
13 times, dropped the speaker nine times and missed the uncertainty
twice. No panel changed any capacity in either memory condition.
Clean memory alone would have hidden the failures.

## Check the training distribution

[Raw proposals and generated requests](../experiments/results/report_details.json)
show a missing combination. Count requests in the enlarged training
set before deduplicating equal encodings. Columns can overlap
across words. The last column counts every attributed stance.

| Word | Requests containing it | Attributed |
|---|---:|---:|
| can | 26,310 | 6,619 |
| might | 1,016 | 0 |
| could | 2,471 | 0 |
| may | 593 | 0 |
| thinks | 4,325 | 3,562 |
| suspects | 1,693 | 1,298 |
| guessed | 64 | 0 |
| believes | 112 | 0 |
| reports | 0 | 0 |

“Might” occurred on 712 direct uncertainties and 304 deferrals.
It never appeared in a labeled report. This is consistent with the
model learning to discard attribution in that context. A controlled
training comparison is needed to establish the cause. The plain
condition has a separate weakness. The verb “reports” never
appeared and all three of its plain pairs failed for contrast.

## What the interface loses

The last three cells project to the same coarse expectation of a
nonbinding, uncertain, attributed claim. The original text survives
but the action and source fields cannot distinguish a speaker's
tentative attitude from the possibility described inside the claim.
The current replies also do not explain that difference. The probe
scores only the coarse meaning.

Test those fields separately with supplied readings before fitting
another model. Then compare keeping the reader fixed and training
only the label head with training the entire reader on the same
balanced combinations. Reserve verbs, constructions and independent
conversations for testing. Preserve direct edits, speaker swaps,
earlier rule fixes, exact evidence and closed-loop answers.

## Verification

```text
python -B experiments/report_probe.py --check
python -B experiments/report_probe.py --details --check
python -B -m unittest tests.test_edit_trial
```

The checks replayed in eight and fourteen seconds respectively
using the existing local [edit checkpoints](DESIGN-edits.md).
The second run also verifies the first and regenerates the support
counts. Both block network, local generation and backpropagation.
The focused development suite passed 456 tests in seven seconds.
Without site packages it ran 152 with 59 skips. The release suite
was outside this experiment.
