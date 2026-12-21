# Which questions can an external source actually answer?

Run `python chat.py --facts examples/rates.json --compare` with the
ordered readers installed. See [setup below](#reproduce) and
[notebook format](NATURAL-QUESTIONS.md#use-a-local-notebook).
This is a small step toward [one conversation](ROADMAP-v0.27.md).
No Ollama, web lookup or new question-matching rules were needed.

The file names both sides and supplies the ratio. Chat matches literal
labels against this small table. The network sees the words around
two anonymous roles and a count marker. It cannot see the row values
or compute the answer. Code checks the selection, performs exact
rational arithmetic and names the supporting row. There can still
be a fluent, exact calculation of the wrong thing.

## First comparison before changing the reader

The [first design](adr/0030-external-rates.md) and implementation
`e5e6feb` used an ordered reader and an alphabetized control. A
file metadata limit was raised after import failed, before scoring.
In [the first comparison](../experiments/results/source_trial.json),
the live reader got 27/28 openings but only 3/16 revisions. Position
got 28 and 4. The ordered readers got 4, 3 and 4 complete two-turn
conversations against 1, 2 and 2 for sorted input. All three readers
solved both sides of the same four of eight pairs as position. The
sorted models solved zero pairs. The live reader answered five of
eight hard negatives. Some questions asked for properties absent
from the notebook even though both unit names were present.

## Follow-up prediction before opening D and E

Test the two possible interpretations of each row symmetrically.
Score whether each interpretation is supported, including a no-answer
alternative. Add training with nonadjacent units, implied revisions,
different forms of the same abstract question, and unsupported
requests that name both quantities. Give the reader the previous
direction relative to the candidate instead of just the presence
of context. Keep the numerical and lexical identity checks. Compare
the old and new readers with the same words, and report separately
the effect of relaxing a guard that rejected every unknown word in
an abbreviated follow-up. Reject a new noun immediately after the
number when it could attach to a different unit. No new question or
correction phrases in inference. Do not train on the earlier tests.

Use 16 new two-turn scripts and eight negatives in D, ten new pairs
and twelve negatives in E. Require both questions in a pair to be
right. Expect the candidate reader to beat position on paired
directions, beat the first reader on revisions and make fewer
proposals on E negatives. Use three seeds and a consensus threshold.
Keep it as the opt-in choice only if combined correct answers increase,
false alarms fall and wrong directions do not increase relative to
the first live system across D and E. Keep both sets and all failures.
These are joint changes to architecture, training and input guards.
A difference alone cannot distinguish which of them helped.

Each seed must select the same direction with a softmax score of
at least 0.85. Check training overlap in both orientations. Include
the original reader with the new vocabulary for the relaxed guard.
Preserve the existing chat smoke tests as a separate requirement.
In development the new reader handled the longer cookie example
but declined the short "How many eggs for 64 cookies?".

The independent sets were sealed before scoring. Their original
SHA-256 values in order D and E are
`1a3ad910664eacf618a8321cc24aff976cae5910bafce6c991aed863e2e307d2`
and `370a4b04bc4ab7b0653578ab0786800106e8af9a2423c9f4490e29bc92ea7609`.
The evaluation file regroups them into one JSON object.

## Blind decision and a stronger control

[D and E](../experiments/results/source_more.json) are now open.
[The follow-up](../experiments/results/source_followup.json) met the
aggregate targets. It got 37/52 right versus 35, with 1/20 unsupported
calculations versus 5 and zero wrong directions on answerable requests
for either. Both resolved 11/16 revisions. Full conversations fell from
11 to 10. The short development question still fails. Keep the ordered
reader as the opt-in interface and retain the new weights for research.

All ten E pairs swap the two masked units in place. The shared judge
must swap its scores under that change when there is no history.
This leaves ten direction choices. The original baseline can see
only adjacent labels. After seeing these questions, predict that
choosing the closest label at any distance will equal or beat six
complete pairs on E but make more unsupported calculations. Abstain
on ties between roles and reuse the previous role for a bare count.
Use the relaxed guard and its vocabulary. Score without changing
either frozen report or any chat decision. This is exploratory.

## Results and decision

The broader proximity prediction held. On these examples **every
selection by either live reader also matched the nearest-unit
control**, including false alarms. We have evidence for rejecting
some irrelevant questions. We have no demonstrated advantage at
choosing directions over this stronger control.

| D + E, no generation | Right /52 | Wrong /52 | Missed /52 | Unsupported calculations /20 | Complete dialogues D /16 | Both directions E /10 |
|---|---:|---:|---:|---:|---:|---:|
| Adjacent unit | 31 | 0 | 21 | 13 | 11 | 2 |
| Adjacent, relaxed guard | 36 | 0 | 16 | 13 | 16 | 2 |
| Nearest unit, relaxed, **post hoc** | 50 | 2 | 0 | 18 | 16 | 9 |
| Ordered chat, retained | 35 | 0 | 17 | 5 | 11 | 3 |
| Ordered consensus, relaxed guard and larger guard vocabulary | 37 | 0 | 15 | 5 | 13 | 3 |
| Support consensus, strict guard | 35 | 0 | 17 | 1 | 8 | 6 |
| Support chat, candidate | 37 | 0 | 15 | 1 | 10 | 6 |

“How many tables go with 42 benches?” followed by “Sorry, I meant
54.” produced 28 then 36 tables with both readers. On a new count
of 66 brass tide gears the support reader obtained 36 coral clocks
and in the reverse question 121 gears. The ordered ensemble passed
on both and the nearest-unit control solved both. The support reader
also inferred 50 fog lanterns when asked how tall an 80-inch sign
was. A real solution needs to identify what the 80 describes and
whether the source says anything about the requested height.

Individual support seeds 11, 23 and 47 got 39, 40 and 40 right,
with 7, 4 and 2 unsupported proposals and 6, 7 and 7 complete pairs.
The stricter consensus removed useful answers too. In D the candidate
won two revisions and lost two. It also lost two openings. In E it
gained five individual answers and lost one. These are small samples
written by other agents. All E pairs are exact role swaps. Two D
negatives never reached the model. All 52 original correct totals
are integers. There are no negative follow-ups in D/E. The tests
are now development material.

Each dialogue used its own predicted history. The evaluator blocks
network connections and calls to local generation. For each live
selection it recomputes the rational answer from the source fields
and checks the citation. Doubling the resource amounts in a second
pass changed every selected result and no selection in either trial.
This tests dependence on a file, not the truth of its contents.
No eligible positive in D/E matched a training token sequence in
either orientation. Eligible negatives also had zero exact matches.
Similar syntax can still transfer. The first audit covered eligible
positive sequences in their original order.

## Reproduce

On this machine the weights are installed in the main checkout.
They are local until a release includes them. On a new checkout
with PyTorch, fit in empty output directories. The default device
is CPU. For the recorded fits on an RTX 5080 we used the following.

```powershell
python experiments/train_source_reader.py --device cuda
python experiments/train_source_support.py --device cuda
```

| Location under `experiments/results/` | Parameters per model | Training examples | Total fit time |
|---|---:|---:|---:|
| `source-rates/`, ordered and sorted, three seeds each | 7,956 | 6,494 | 10.9 s |
| `source-support/`, three seeds | 12,041 | 13,169 | 11 s |

The original opt-in reader needs only the three `ordered-*.pt`
files. The support reader uses one bidirectional GRU and the same
scorer for both orientations. The third logit is fixed at zero.
It trains for eight epochs with AdamW at 0.004 and batches of 128.
Two views share the same 15% word masking. The context bit marks
agreement with the previous direction. The strict guard checks
every alphabetic token in abbreviated turns for vocabulary membership.
The relaxed guard checks only the token immediately after the count.
Neither is reliable evidence that the user means a familiar unit.

```powershell
python experiments/source_trial.py --check
python experiments/source_trial.py --followup --check
python -m unittest tests.test_external_rates
```

The checks compare complete reports including checkpoint hashes.
The second command prints the exploratory control separately.
Omit `--check` to inspect new fits without replacing either report.
Runtime changes can affect training and checkpoint bytes. On this
machine, 40 repetitions of the three cookie turns after one warm-up
cycle took median 3.1 ms per turn for ordered chat and 3.7 ms for
support chat, with p95 of 4.7 and 5.3 ms on one CPU thread. This
excludes startup, other topics and generation.
