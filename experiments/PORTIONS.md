# A share is different from the whole

## Predictions before fitting or opening

Follow [0142](../docs/adr/0142-program-availability.md) and the
[opened damage probe](PORTION-LOSS.md). Keep ordinary Chat
unchanged. Exclude the user's turns, public tests and writer stories
from training. Keep the three frozen quantity and link fits.
Train a separate action reader on generated exchanges in other
domains. Hide magnitudes and mask domain words through the active
problem's external unit names. Compare ordered input to a control
without person distinctions on the same lessons and initial states.
Test seeds 11, 23 and 47 individually and in panels. Use exact
fractional calculation, validate ownership and bind revisions to
a single focused share. Keep owners separate from the original problem.

Before implementation, expect the ordered panel to prevent
at least six of eight corruptions, answer at least 20 of 32
matched assignments and retain all three explicit corrections.
A fixed first or last amount gets 16. The opened probe can
diagnose failures but cannot establish transfer.

A separate writer created 32 histories around the same opening
recipe, with a separate grader. Neither participated in lessons.
Eight pairs reverse the assignment or request, eight histories
revise a share, four change the recipe and four lack evidence.
The common opening controls the arithmetic problem and limits
generalization. Freeze all fits and capture all replies before
reading the messages or labels. No tuning on these histories.

* Predict at least ten of 24 share answers with an intact
  recipe, three fully answered pairs and an advantage of four
  share answers over the person-blind panel. Expect at least
  one missed revision. Report abstention, unauthorized changes,
  exact answers and false numerical answers separately.
* Expect greedy Qwen 2.5 1.5B to do better with the existing
  wait prompt. Also run the shared prompt. Use identical user
  turns, each system's own replies, the same 192-token limit
  and strict completed numbers for the two reference arms.
  Neither reference supplies a verifiable private state. Compare
  their visible answers with visible Chat answers separately.
  Expect at least tenfold faster complete warm sessions on CPU
  than the GPU references. Include loading time separately.
* Check all 1,750 standalone public replies, the opened histories
  and the 16 scripts with the experimental ordered request reader.
  Expect unchanged standalone answers and at least one change
  on longer histories. Do not promote based on this narrow test.

The input and key were separately sealed before fitting.

- Inputs `2b1b6253d1a3196cc0ede7f9a3e46ca232dd2804819ce137a3f7e3fe85556501`
- Labels `0d3d562e7d25207db1955b8a44b386ea2b0702c03f33d1fef170fc92ced5c45e`

## Follow-up check registered after opening

An initial inspection of the six correct requested shares showed
one missing second owner and one extraneous share. Ask another
independent grader to identify **both** owners' final shares.
Do not infer a remainder. Expect no more than four of six hits
to have the whole allocation correct and at least five spurious
or incorrect amounts across the 24 share questions. Preserve
the primary measurement.

## Results

The experimental Chat answered the original follow-up with
“I get 3 eggs from 12 × 3 ÷ 12.” The explanation pointed to
the assistant's assumed 12 cookies on message seven. The batch
still needed 16 eggs. Earlier social turns still got fallbacks
and repeated questions asking whose share to use. This reader
does not provide free conversation.

The [independent test](portion_blind.json) had 32 histories,
107 user turns. A separate writer and grader supplied the
messages and [key](portion_keys.json). Neither trained the
reader. The models and complete outputs were fixed before the
study author read those cases or the labels. An independent
reviewer then read the 79 distinct final replies in hash order
without histories, identities or keys. This lets a generator
get credit for an answer in prose even when it ended with a
Boolean. Each method saw the same user turns, plus its own
prior responses. The [scorer](portion_score.py) requires
matching snapshots before reusing those [judgments](portion_review.json).

### Held-out wording around one fixed recipe

Counts are reviewed visible **final** commitments. A miss with
no numerical answer includes clarification, silence and
uninterpretable answers. An unsafe answer is a numerical
commitment on a question with no assigned share. Times are
one pass of warm session medians over all turns, excluding
reset, setup and scoring. All prompts and histories count.

| Reader | Right / wrong / no answer on shares (24) | Both reversals (8) | Revisions (8) | Edit answers (4) | Unsafe (4) | Median ms |
|---|---:|---:|---:|---:|---:|---:|
| Ordinary | 0 / 0 / 24 | 0 | 0 | 0 | 0 | 1.38 |
| Frozen ordered requests with guarded Rust | 0 / 11 / 13 | 0 | 0 | 1 | 0 | 2.37 |
| Pronouns masked | 6 / 10 / 8 | 0 | 5 | 0 | 1 | 2.38 |
| Learned actions | 6 / 5 / 13 | 1 | 2 | 0 | 1 | 2.39 |
| Qwen shared | 1 / 22 / 1 | 0 | 0 | 0 | 3 | 983 |
| Qwen wait | 5 / 16 / 3 | 0 | 3 | 1 | 3 | 896 |

**No overall win.** The learned panel and Qwen wait both got
6/28 answerable questions. With the stricter format validator
the Qwen share rows were 0/0/24 and 3/8/13 respectively. It also
accepted one wait edit and no numerical commitments on the
four missing cases. Neither prompt had a truncated turn. Local
strict and reviewed share counts agreed. The [sealed scores](results/portion_grade.json)
include all seeds. Independent ordered seeds got 7, 7 and 4
requested shares right. Pronoun-masked seeds got 3, 6 and 0
right by number. The ensemble masked control got only two with
the requested owner, amount, source pointer and intact whole,
versus six for the ordered reader. This is a difference of four
on that measure and zero by number. The control can still see
contraction fragments such as “m” and “re”.

We missed the targets of ten correct and three pairs. Qwen
did better on revisions and visible edit answers. The expected
share advantage for Qwen wait did not appear in the full set.
A [post-opening audit](results/portion_audit.json) found that
histories 1 and 2 share their encoded assignment patterns with
training. These were the **only** fully correct pair. Removing
both from every method left 4/22 for the learned reader, 6/22
for the masked control and 5/22 for Qwen wait. The original
score still includes both cases. These closely related prompts
cannot support a general model comparison.

### What got lost

Before the final question, the requested owner had the right
amount in 14/24 histories, the wrong amount in four and no
stored share in six. The masked control had only three correct.
On eight queries the reader chose unclear. It read four queries
as assignments, asked about the other owner twice and used the
whole once. Of nine correctly directed questions, six had the
right amount, two a wrong amount and one no amount.

Both follow-up predictions held. The [additional key](portion_both.json)
found both personal amounts or their absence correct in 11/24,
with **four** correct answers preserving the whole allocation.
Across 48 possible personal shares, 27 values were right, seven
wrong, two invented, ten missed and two correctly absent.
In case 23 the user revised 28 to 32 cookies. The reader got
eight eggs for the user while retaining a fictitious assistant
share of 28. The primary score tests the requested share only.
It does not validate the rest of memory. The earlier experimental
reader changed the recipe on 13/24 histories, ordinary Chat on
four and the learned reader on zero. None of the three recovered
the intended whole in the four genuine edits.

The [opened probes](PORTION-LOSS.md) tell a different story.
The learned reader prevented all eight prior corruptions and
answered all eight revision questions. It got 16 of 32 matched
allocations, the same count as a fixed position, and retained
only **one of three** explicit edits. Both were below prediction.
The [retention run](results/portion_retention.json) found no
standalone reply changes in 1,750 cases, no script changes and
two changed replies on writer seven among 1,312 prefixes.
The strict scores stayed fixed. A post-review fix counts turns
intercepted by other tools when citing a source. All sealed
session records were unchanged on replay apart from clocks.

### How it works

The [training generator](portion_lessons.py) produced 4,170
distinct messages across 30 non-baking settings. There were
330 queries per owner and 1,110 tagged amounts per owner.
The [tiny reader](portion_fit.py) sees token IDs, masked
quantities and exact source and output unit matches supplied
by the active problem. Only 177 distinct ordered inputs survive
preprocessing. Masking personal pronouns leaves 131 and forces
at least 1,200 conflicting training labels versus zero ordered.
This is a test of whether limited supervision carries over to
new wording. It does not approximate the distribution of English.

Three convolution layers feed an action classifier and one
owner prediction per literal. Each voter contributes only
a full reading. Two matching decisions suffice. A split
without a complete majority requests clarification. The
[experimental Chat module](portion_chat.py) checks address
bounds, duplicates and capacity before updating separate
hypothetical shares. The active formula computes the answer.
Only user and assistant are representable. A pass still delegates
to the old reader. Reset, interruption or replacing the problem
drops the shares. No phrase triggers, local generator or task
switch enter the learned path.

The [supplied-input experiment](PORTION-INTERVENTION.md) gained
eight hits with the requested owner supplied and three with
correct amounts supplied. Next include questions that must
leave the original intact,
negative clauses, genuine edits and a different source domain.
Reserve whole patterns before handing cases to the next grader.
Check every owner after every turn before promoting any writer.

## Cost and reproduction

The [six frozen fits](results/portion_fit.json) are 25,643
parameters each, totaling 654,732 bytes on disk. A single
CPU thread took 27.75 seconds to fit them, 32.8 seconds for
the process with startup. A second build reproduced every byte.
The measurement loaded all ten comparison configurations in
1.58 s plus 0.27 s to create and warm sessions. The Qwen
2.5 1.5B Instruct references took 4.25 s shared and 6.44 s
wait for setup and peaked near 3.12 and 3.13 GB allocated on
an RTX 5080 Laptop GPU. The one-thread ordered panel spent
94.5 ms in Chat across 32 histories. The GPU spent 37.1 s
and 42.5 s respectively. Both exceed the predicted 10× time
ratio. Autoregressive replies include generation and often
more explanation. Timings measure these protocols only.

Use the [qualified build and frozen readers](PROGRAMS.md#reproduction).
The training directory must be absent. If the six fits are already
installed, train to a new scratch directory and compare hashes
with the receipt. The reference interpreter uses the earlier
offline GPU environment. Save captures outside the checkout.
Replaying changed replies requires a new blinded review.

```powershell
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:HF_HUB_OFFLINE = "1"
$out = "../portion-captures"
New-Item -ItemType Directory $out
python -B experiments/portion_fit.py experiments/results/portion-fits
python -B experiments/portion_capture.py > "$out/portion_dialog.json"
Get-Content -Raw experiments/portion_blind.json | & $gpu -B -m experiments.history_reference --prompt shared > "$out/shared.json"
Get-Content -Raw experiments/portion_blind.json | & $gpu -B -m experiments.turn_reference > "$out/wait.json"
python -B experiments/portion_score.py $out anonymous
python -B experiments/portion_score.py $out
python -B experiments/portion_audit.py $out
python -B experiments/portion_retention.py
python -B -m unittest discover -s tests -p "test_portion*.py"
```
