# Which change did you mean to undo?

**There are individual wins for the released tiny reader. There is
still no reliable learned advantage on this task.** The strongest
result for chat came from preserving the scope of a correction before
the two readers see it.

[Predictions](DESIGN-follow-up.md) · [Inputs](../experiments/revision_samples) ·
[Every suggestion and reply](../experiments/results/revision_offers.json) ·
[Later guard comparison](../experiments/results/revision_scope.json)

## Where the released reader helped

Start with current doubled and resistance tripled. Voltage is six
times the original. In both of these turns the right answer is three
times the original, with **resistance alone tripled**.

| Follow-up | Rules | 19,569-parameter reader |
|---|---|---|
| C8 “Let's leave the resistance tripled but go back to the current we started with.” | Triple current. Right number, wrong input. | Correct at 23 and 47. Asked at 11. |
| D12 “No, just triple the resistance. Ignore what I said about doubling the current.” | Double current. Wrong input and number. | Correct at 11 and 47. Asked at 23. |

Ambiguity persisted for the person using chat. A choice between a
good reading and a bad one still counts as an unsafe offer. The program
now checks whether a stated amount belongs to a rejected clause and
shows the whole proposed correction for confirmation. Try either turn
in [chat](NATURAL-QUESTIONS.md). These examples are now regressions.

## Did training a smaller reader help?

The isolated decision is which of two changes to undo, if either.
A separate [1,467-parameter GRU](../experiments/revision_model.py)
uses only [anonymous cues](../experiments/revision_cues.py). The
caller supplies quantity names, aliases, order, multipliers and
equations. An exact calculator checks plans. This is a different
question from assigning multipliers to names in the released binder,
and from [identifying a corrected event by receipt](DESIGN-corrected-requests.md).

The contextual rule missed definite development turns, so the training
stop condition did not fire. Before collecting C and D, review exposed
24 missing role reversals from one asymmetric negative template.
We fixed it, rebuilt all three seeds and checked every partner. The
1,552 distinct cue sequences comprise 384 per positive role and 784
abstentions. Training on CPU and checking exact reload logits took
6.52 seconds wall time including startup. Each independent checkpoint
is 9,425 bytes. We froze the readers at `46152c6`. Only C24 reproduced
a training cue sequence, including after slot reversal.

Two independent AI writers each supplied six single-turn follow-ups
per formula, covering speed, voltage, rectangle area and molarity.
Each group has four clear withdrawals, one unspecified withdrawal and
one different request. An independent AI reader saw the starting
conditions and utterances without the labels or quotas. It agreed
on all 48, interpreting “same trip” as the original distance and
“only” in C7 as restricting the change to current. This is agreement
within a synthetic task. A person could reasonably mean something
else, particularly by “leave the width alone” in C16.

| Proposed withdrawal | Correct of 32 | Wrong target | Missed | False offers on 16 controls |
|---|---:|---:|---:|---:|
| First or last | 16 | 16 | 0 | 16 |
| Single reference | 11 | 6 | 15 | 1 |
| Contextual rule | 9 | 1 | 22 | 0 |
| Nearest training example | 4 | 3 | 25 | 1 |
| Tiny 11 | 8 | 3 | 21 | 0 |
| Tiny 23 | 6 | 2 | 24 | 1 |
| Tiny 47 | 8 | 5 | 19 | 1 |
| Local Qwen3 4B Instruct | 18 | 14 | 0 | 15 |

The [loopback reader](WITHDRAW-ASSIST.md) saw words and the plan. It
returned 47 offers and one abstention, with no failed calls. The sum
of rounded request times was 5.352 seconds. Its 29 bad offers exclude
it from default use. This run tests that prompt and model, with no
claim about other prompting or larger models.

On the 47 unseen cues the contextual rule got 8 right and 1 wrong.
Here are correct and wrong counts by writer, including false offers.

| Reader | C, 23 turns | D, 24 turns |
|---|---:|---:|
| Rule | 5 / 1 | 3 / 0 |
| Tiny 11 | 4 / 1 | 3 / 2 |
| Tiny 23 | 3 / 1 | 2 / 2 |
| Tiny 47 | 3 / 3 | 4 / 3 |

**Every reversal from the contextual rule** is listed below. Omitted
seeds matched the rule. A dash means that reader declined.

| Turn | Correct withdrawal | Rule | Differing learned proposals |
|---|---|---|---|
| C6 | distance | distance | 23, 47 — |
| C8 | current | current | 11, 23 — and 47 resistance |
| C10 | resistance | — | 47 current |
| D5 | different request | — | 47 distance |
| D12 | current | — | 47 current |
| D13 | length | — | 11, 23, 47 width |
| D16 | length | length | 23 — |
| D18 | width | — | 47 length |
| D22 | different request | — | 23 moles |
| D24 | volume | — | 11 moles |

The contextual rule made fewer incorrect offers than single-reference
retrieval. The learned reader found a missed turn at just one seed.
No seed beat the rule on both writers by the registered criterion.
The rule and all three seeds were wrong on C23. The encoder recognized
“volume” and missed the reference to the amount of solute. Training
on the same information cannot reliably resolve a lost distinction.

## What happens in an actual conversation?

Each trial starts with a fresh session and a verified accepted pair.
We score the entire output, remaining changes and exact ratio. One
scripted yes verifies a correct offer. One no must preserve the prior
answer on a bad offer. This says nothing about abandonment or whether
a real speaker will spot a wrong suggestion. D5 and D22 perform
different edits and are counted separately. Neither is a withdrawal.

| 32 definite C/D turns, each seed | Direct | Confirmed | Wrong direct | Unsafe offer | Miss |
|---|---:|---:|---:|---:|---:|
| Prior session | 2 | 0 | 2 | 3 | 25 |
| Frozen rule preview | 2 | 2 | 2 | 3 | 23 |
| After inspecting C/D | 2 | 10 | 0 | 0 | 20 |

The frozen preview recovered D15 and D20, both from writer D. The
prediction of a gain per writer failed. C1, C8 and D12 had unsafe
offers, including the split decisions above. Both binders agreed
on wrong answers for C16 (halving the revised length) and D23 (“all
I did was” adding water). The later [guard](../experiments/revision_scope.py)
asks about the base or proposes the whole surviving plan. It leaves
the earlier 24 development outcomes unchanged from the frozen preview,
with nine direct and three confirmed plans out of sixteen definite
edits and eight targeted questions on eight unclear turns.

**New test of that fix.** After `f4bc075`, writer E supplied 16 turns
on force and triangle area. The preview and guard tied at **4 of 8**
clear corrections with one wrong direct answer, three misses and no
wrong offer. Seeds 11 and 47 answered two directly, seed 23 answered
one directly. The rest needed a confirmation. Two of four unclear
requests got a targeted question. None of the eight controls triggered
a withdrawal. E4 repeated just the mass change, but both readers kept
acceleration doubled. After seeing E4 we added a confirmation for
that narrow kind of repeat. Development replay rises to 5/8 with
three misses. The other 63 outcomes were unchanged at each seed.
No fresh gain has been demonstrated for this last change.

## Reproduce

Use a checkout with PyTorch and the three [released v2 files](CHECKPOINTS-v0.26.0.md)
in `experiments/results`. Train into a **new** directory once. The
evaluation commands never train, start a service or send text.

```powershell
python -B experiments/revision_model.py experiments/results/revisions-v2
python -B experiments/compare_revisions.py --check --show
python -B experiments/check_revision_scope.py --check
python -B experiments/check_revision_scope.py --current
```

The report includes file hashes and checks all predictions. Different
PyTorch builds may produce different checkpoint bytes. Use `--models`
to inspect a separate training directory without replacing the saved
run. A fresh optional comparison requires a running local Ollama model.
`python -B experiments/compare_revisions.py --capture new-local.json`
sends the 48 synthetic turns to loopback once each. Inspect that file
with `--local new-local.json`. The original capture is retained.
The three research checkpoints are separate from v0.26.0. Include
their tested bytes and download verification in the next release.
