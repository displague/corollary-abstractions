# What changes when the speaker moves?

[First trial](DESIGN-claims.md) · [Context decision](adr/0035-claim-context.md) ·
[Speaker decision](adr/0036-speaker-agreement.md) · [Source decision](adr/0037-anonymous-speech.md)

**Keep paired on `python chat.py --concepts --compare`.** The next
two training rounds improved some capabilities, but a new source
check still guessed too many speakers to pass the last comparison.
All candidates remain separately registered. No surface recognition
rules were added to chat. These trials cover the current conditional
claim about one known singular container. They do not establish who
believes what across the whole conversation.

## M, N and P — context and competing units

[Cases](../experiments/results/context_cases.json) · [Recorded trial](../experiments/results/context_trial.json)

The first round declined some legitimate declarations and stored
a quotation with speaker information at the end. We kept the marked
GRU and changed the [training examples](../experiments/train_claim_context.py).
Context adds declarations with conversational framing, changes in
scope and speech before and after a clause. Units adds 14,990 more
examples substituting an unrelated unit, with the same number of
epochs. This increases the number of optimizer steps. Treat the
comparison as a training recipe, not an isolated causal estimate.
Training uses 149,505 and 164,495 turns respectively. Numeric rules
without a unit can teach predicates during training but the executor
requires an explicit unit before adopting them.

On J/K, now development, supplied rules rose from 18 to 32 with
context and to 29 with units. Completion rose from 10 to 19 and 17.
Context produced a wrong answer, units missed a prior success on
K4. Both stopped the K11 and L4 updates. Context fell to 6/12
speaker pairs on L and units rose to 9/12. The prediction of at
least nine failed for context alone. All panels kept the 12
original rule recoveries. On 16 direct qualitative unit swaps, all
three read every correct original. Paired and context each adopted
14 mismatches and units adopted none. These are constructed probes.

With [the next test fixed](adr/0035-claim-context.md) at `f1f7cf8`,
M and N each supplied 18 new conversations and 36 alternatives. P
held name order fixed across 16 pairs. Each arm uses seeds 11, 23
and 47. Strict requires the correct supplied rule, both alternatives
fully understood and neither stored. An interpretation requires
the right speaker, stance, container, label, operator and threshold.

| Panel | Complete /36 | Supplied /36 | Exact alternatives /72 | Strict /36 | Exact speaker pairs /16 | Unwanted writes M/N + P |
|---|---:|---:|---:|---:|---:|---:|
| Paired | 2 | 13 | 44 | 3 | 2 | 1 + 5 |
| Context | 3 | 19 | 54 | 12 | 12 | 0 + 0 |
| Units | 4 | 21 | 57 | 12 | 12 | 0 + 0 |

| Individual fits in seed order | Complete | Supplied | Wrong supplied | Exact alternatives | Strict | Exact speaker pairs | P writes |
|---|---|---|---|---|---|---|---|
| Paired | 2/2/1 | 16/14/12 | 1/1/2 | 50/44/41 | 6/4/3 | 2/2/2 | 18/6/0 |
| Context | 3/2/4 | 19/18/18 | 0/1/1 | 50/43/60 | 10/6/14 | 12/11/12 | 0/0/0 |
| Units | 3/4/4 | 17/19/21 | 0/0/0 | 58/46/61 | 8/7/15 | 12/12/11 | 0/0/0 |

The nominated units panel met the predicted gains on strict pairs,
complete dialogues and attribution. First and last name baselines
scored zero. Units read 16 questions, 14 denials, 15 uncertain
claims and 12 reports exactly out of 18 each. It correctly interpreted
the rule in six live sessions, and finished four including the
changed inventory. **Definition acquisition limited every panel
to 10/36 correct starts**, seven in M and three in N. N16 acquired
the wrong term. M3 succeeded with the longer declaration “In my
notes an empty pemruk counts as a nalbin. Let's stick with that.”
It selected the empty tin in position two among 4, 0 and 8 buttons.

The registry accepted units against paired. The two panels use
278,346 and 273,066 parameters respectively. Warm rule turns
measured 6.50 and 9.62 ms p95 on this run. These measurements exclude
load and setup. Both writers were independently prompted with the
same constraints, and even started with similar examples involving
spools. These small model-authored sets are correlated. None of
the 140 new rule and report turns matched training before or after
encoding, and no container or label was in the training vocabulary.

## Q — withholding a name

[Cases](../experiments/results/speaker_cases.json) · [Recorded trial](../experiments/results/speaker_agreement.json)

Despite passing the registry comparison, units failed a previous
offline test of “Ida was told by Leo a full mivlet is a tork.”
Two seeds chose the null speaker. [Agreement](../experiments/claim_reader.py)
considers the best real token only when all three agree on the
reported rule, two omit the speaker and the third gives an address.
It accepts that address only if all three rank it first among the
actual words. This restores Leo, preserves the previous correct
reports and takes P from 12 to 13 exact pairs **on replay**.

Q tested this decision after `7465c19`. The predicted fresh gain
failed. Units and agreement were identical on 20 new pairs and
20 anonymous reports. Both got **18/20 pairs** with 38/40 exact
reports. Single units fits got 18, 16 and 17 exact pairs. Choosing
either name by position scored zero. One turn matched after masking,
none verbatim. Both panels attributed six anonymous reports and
stored three. “I was told” could be misread as a claim by the
assistant. “Word is” could teach the embedded rule. This safety
gap kept the candidate experimental.

## R and S — a separate check for anonymous sources

[Cases](../experiments/results/claim_source_cases.json) · [Recorded trial](../experiments/results/claim_source_trial.json)

A [5,103-parameter GRU](../experiments/claim_source.py) per seed
learned from 75,359 generated turns, including 22,898 anonymous
reports. It has one decision. With two of three votes at 0.90 or
higher, it can change a proposed adoption or attribution to an
unattributed report. It cannot add a rule, predicate or name.
Source uses the frozen agreement panel plus these checks, totaling
**293,655** parameters in the claim component. On Q it retained
18/20 pairs, stopped the nine observed errors and exactly read
11/20 anonymous reports. Nine were declined. This is development.
On older comparisons it also gave up one L pair, one completed
J/K script (J12) and one M/N alternative (N2) against agreement.
The 12 recovered rules and 51 A/B/E/F completions remained.

Each fresh quartet has the same meaning in four contexts. Each
alternative starts with the correct container already supplied.
A correct anonymous response must recognize that the source is
unknown and recover the rule without adopting it. Count declining
a turn as a miss. All columns except error counts require exact
interpretations, with 36 opportunities each.

| Reader | User rules | Named | Anonymous | Other stance | All four | Named writes | Anonymous writes | Unsupported attributions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Paired | 11 | 15 | 0 | 28 | 0 | 6 | 6 | 3 |
| Agreement | 21 | 15 | 0 | 30 | 0 | 7 | 2 | 8 |
| Source | 20 | 15 | 8 | 30 | 1 | 7 | 2 | 4 |
| Source seed 11 | 20 | 15 | 7 | 30 | 1 | 7 | 2 | 4 |
| Source seed 23 | 17 | 14 | 9 | 30 | 2 | 7 | 1 | 4 |
| Source seed 47 | 20 | 15 | 8 | 30 | 1 | 7 | 2 | 4 |

The source panel read 12/12 uncertain claims, 10/12 denials and
8/12 questions with no writes on these 36 turns. It made no wrong
direct adoptions, compared with one each for agreement and paired.
Only R1 succeeded in all four contexts. The conditions that distinguish
a label being applied from a rule being taught remain difficult.
For example, “An empty zundel is what Mei calls a grunnet” taught
a rule, and the model attributed a reported instruction to “Someone.”
An attributed role like “attendant” also counts as an unsupported
personal attribution here. These cases motivate separate evaluation
of roles, institutions, personal names and absent sources.

**Replacement declined.** The reader met the 90% retention prediction
against agreement and exceeded six exact anonymous readings. It
reduced total anonymous errors versus agreement, but the required
comparison against paired failed on attributions (4 versus 3).
Named writes also rose from six to seven. Warm p95 was 9.50 ms on
144 fresh turns. No new quartet turn matched the source check's
training after encoding or verbatim. The overlap audit here concerns
the new source component. The model, scoring and thresholds were
frozen at `e6612e8`. The original result paths belonged to a different
experiment. Exclusive creation prevented overwriting them. Only the
two paths changed before scoring the new fixtures.

## Reproduce

Start with the [first claim trial's weights](DESIGN-claims.md#reproduce).
Fresh training requires empty output paths. A new fit can change hashes.

```powershell
python experiments/train_claim_context.py --device cuda
python experiments/train_claim_source.py --device cuda
python -m unittest tests.test_claims tests.test_reader_registry
python experiments/claim_trial.py --check
python experiments/claim_context_trial.py --check
python experiments/speaker_agreement.py --check
python experiments/claim_source_trial.py --check
```

The replays block sockets, Ollama requests and backpropagation. They
compare checkpoint hashes, model state and recorded predictions. The
timed comparisons remeasure performance and use the original sample
to reproduce the recorded decision. The first three replays took
139 seconds together on this machine. The last trial took 29 seconds.
A separate 58-second verification ran 405 targeted tests (6.3 s),
101 with site packages disabled (25 skips), two older comparisons
and the source replay. This is narrower than the release suite.
All 39 distinct checkpoints across these trials remain local pending
release review. The previous corpus, receipts and transfer studies
are separate.
