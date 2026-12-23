# Remembering a split before someone asks about it

[ADR 0148](../docs/adr/0148-assignment-clauses.md) freezes the
[complete-plan reader](PLANS.md). The new question is whether
training on clauses that mention two people can improve the
assignment of amounts without disturbing the whole problem.

## Evidence boundaries

An independent writer supplied [60 three-turn histories](clauses_blind.json).
The six opening problems were taken as written. Nobody selected
them for reader success. Each splits into two assignments at
fixed numbers with the people reversed. Each assignment has
five possible final questions. Both people, the whole, a
correction to the whole and an unknown third party are tested
in separate sessions. This gives 12 assignment prefixes across
six domains. It does not give 60 independent tests of storage.

A separate annotator computed [the keys](clauses_keys.json).
All methods received the same user histories, seeing their own
earlier answers. No network or Ollama requests were allowed.
The [scorer](clause_score.py) checks the two assignments in
each pair, distinct owner amounts, answer arithmetic, fixed
numbers and repeated question text. The strict grade uses the
public extractors. A separate reviewer saw only the deduplicated
final replies in digest order. The [commitment labels](clauses_review.json)
cover prose and incorrect answers too. The key and commitments
are used after capturing responses. Qwen is the local greedy
1.5B Instruct reference under both previous prompts.

## Training

The [new examples](clause_lessons.py) add 3,840 allocations,
720 uncertain readings and 720 cases to pass on to the earlier
solver. They reuse the original 30 activities. The old training
set has 11,412 rows. Every [new fit](results/clause_fit.json)
uses 16,692 rows per epoch, 12 epochs and the same vocabulary.
The three arms use identical starting weights within each seed
(11, 23, 47). The repetition control replaces each new example
with a draw from the old ones. It matches 4,800 actions and
exact link sequences, then 480 actions and arities. The blind
arm hides personal pronouns and possessives at training and
inference. The older panel has its own vocabulary and budget.

The new ordered training has 10,303 distinct encodings and
no conflicting labels. Masking people forces at least 5,416
training errors, up by 1,920 from the earlier lessons. These
are training properties. A position-only control given the
right opening and target person gets 12/24 personal answers
and zero complete reversals. A complete reversal requires
both people answered correctly under both assignments.

An independent reviewer found a stronger shortcut after grading.
The [test-only control](../tests/test_clauses.py) discards all
actions. Pairing the personal pronouns in mention order with
the numbers in mention order recovers 12/12 splits. Given
the correct opening and the personal subset, the question
pronouns identify 24/24 targets. This solves all six reversals.
The benchmark tests end-to-end behavior but cannot demonstrate
action understanding. A future writer must break this alignment.

## What transferred

Across the 48 answerable histories the experimental reader
returned more correct numbers than either prompt of the
local reference. It also left 29 unanswered and made ten
unsupported commitments. No method completed every question
for even one of the 12 assignment prefixes. Each score below
uses the [recorded final replies](results/clause_score.json)
and counts both reversed assignments. Coverage is the fraction
of the 48 with a numeric answer.

| Method | Correct | Wrong | Unanswered | Coverage | Extra numbers on 12 unknowns | Personal correct of 24 |
|---|---:|---:|---:|---:|---:|---:|
| Plain Chat | 0 | 0 | 48 | 0% | 0 | 0 |
| Previous full plan trial | 10 | 2 | 36 | 25% | 8 | 0 |
| Repeated lessons | 17 | 2 | 29 | 40% | 4 | 7 |
| Pronouns masked | 8 | 10 | 30 | 38% | 4 | 2 |
| Longer clauses | 19 | 0 | 29 | 40% | 10 | 7 |
| Qwen numeric | 10 | 37 | 1 | 98% | 10 | 2 |
| Qwen shared, strict | 0 | 8 | 40 | 17% | 0 | 0 |
| Qwen shared, reviewed | 11 | 37 | 0 | 100% | 12 | 5 |

Both grading methods agree for Corollary and numeric Qwen.
The anonymous reviewer flagged six potentially ambiguous
commitments. Indices 41, 49, 59, 83, 85 and 95 in zero-based
review order were counted as numbers, including answers
before a final Boolean. No reference turn was truncated.
The three ordered seeds scored 16, 16 and 20. Repetition
scored 15, 16 and 15. Masking scored 8, 10 and 12.

The ordered panel got 12/12 whole questions, 3/12 about
the user, 4/12 about the assistant and 0/12 edits.
The corrected opening reader handled all six rates, each
repeated across two assignments. Six of the seven personal
answers also had both source mentions correct, the right
focus and the intact calculation. The full four-answer
reversal was in the jacket domain. “If 2 jackets take 6
buttons, how many buttons will we need for 7 jackets?”
was followed by “I will monogram 3 jackets for the ushers,
and you will embroider 4 jackets for the band.” The reader
answered nine buttons for my jackets and twelve for yours.
It switched both answers when the participants switched.

Jackets and buttons occur together in the older curriculum.
The added lessons also include the verb “embroider” in a
different activity. The writer was independent, but this
example cannot establish generalization to entirely new
vocabulary. On the [representation audit](results/clause_audit.json)
none of the 12 assignment or 30 distinct final-question
encodings matched training. All assignments contained at least
one unknown, with 60 unknown tokens out of 214 in total.

## Which inference failed

The reader chose the requested person on 24/24 direct questions
but stored both shares on only 3/12 prefixes. The previous
reader stored zero, masked one and repeated three. The
repetition control also got seven personal answers and one
full reversal, in the volunteer domain. **The extra clauses
have no demonstrated advantage for storing both shares.**
Of four prefixes at each level of unit repetition, the
ordered panel stored both shares twice with both units explicit,
zero times with one and once with neither. Each level uses
different domains. Supplying the right opening changed nothing.

A whole question and a third-party question led to the same
answer in five domains. On “How many buttons does Margo need
for her separate order of jackets?” the reader returned 21
from the earlier order. The missing quantity should have
triggered clarification. In the [opened name probe](results/clause_names.json)
all six names map to unknown. For each distinct question
substitute eight other unseen names or eight training names.
Keep every other token fixed. The ordered panel proposed the
whole 40 versus 19 times out of 48. With familiar names one
additional decision targeted the assistant. Repetition gave
16 versus four whole decisions. The original predictions
about unfamiliar names and the drop with familiar names held.
This probes only classifier choices in six contexts. Each
unknown replacement collapses to the same ID. It does not
yield 48 independent observations or justify a name list.

## Retention and costs

All [1,750 public outputs](results/clause_retention.json)
matched the previous complete-plan trial. That is 828 correct,
384 wrong and 538 unscored. It preserves the loss of 23 relative
to the earlier 851. Only two final replies changed across 1,312
older prefixes, both previously unsolicited numbers. All 16
script traces kept their replies, with 12 complete.

The earlier 64 histories rose from 15 to 17 answerable hits
and kept six extras. However, on the [older shares](PORTIONS.md)
the score fell from 16 to 7 of 28 answerable histories.
On the [older question set](QUERIES.md) it fell from 14 to 8
of 42, with 15 extra numbers instead of 13. The repetition
control got 12 and 9 respectively. The original cookie
conversation still ends with three eggs for a dozen cookies.
The losses rule out promotion. This is an experimental reader
behind the same Chat interface.

The [joint native trial](results/clause_bench.json) replaces
both neural forward passes in the same session. Both backends
already use the same qualified arithmetic and earlier readers.
Python keeps tokenization, voting, memory and exact calculation.
Over 1,298 opening calls, 107,634 valid logits differed by
at most 0.00001526. One near-tie triggered a full Torch retry.
Over 451 allocation calls, the maximum difference was 0.00000954.
No allocation retries or native failures occurred. Checks
covered state, path, replies and the earlier retention digest.
Packing 510,708 and 360,132 extra bytes and qualifying the
two frozen panels took 812 ms.

Six alternating warm rounds of 60 histories with reset and state
capture took median 236.32 ms for Torch and 102.67 ms for Rust,
56.6% less. Median time inside the three replies fell from 3.31
to 1.15 ms, p95 from 4.00 to 1.59 ms. The two greedy GPU
references took 1,998 and 2,241 ms median per history for numeric
and shared. Qwen used 3,142,889,984 peak allocated GPU bytes
with 4.00 s setup. Corollary generates much less text and
frequently abstains. The comparison covers this task only.

## Reproduction

Use the [earlier build and fitted readers](PLANS.md#reproduction).
The nine new CPU checkpoints have 30,011 parameters apiece
and total 1,171,602 bytes. The first training process took
169.53 s. Qwen took 304.49 s to run both instructions. The
two CPU captures took 17.32 and 17.91 s. Native verification
and timing took 22.81 s. The opening and name diagnostics
took 5.77 and 3.89 s. The reference runs independently of
training. These research costs are separate from release gates.

```powershell
$out = "../clause-captures"
New-Item -ItemType Directory $out
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$env:HF_HUB_OFFLINE = "1"
python -B experiments/clause_fit.py experiments/results/clause-fits > "$out/clause_fit.json"
& $gpu -B -m experiments.clause_reference experiments > "$out/clause_reference.json"
python -B experiments/clause_capture.py > "$out/clause_dialog.json"
python -B experiments/clause_capture.py --retention > "$out/clause_retention.json"
python -B experiments/plan_bench.py $out --combined
python -B experiments/clause_score.py $out
python -B experiments/clause_audit.py
python -B experiments/clause_names.py
python -B -m unittest tests.test_clauses tests.test_plans tests.test_plan_intervention
```

Use an absent fit directory. When already installed, train
into a separate directory and compare all nine hashes. The
score and state scripts use the pinned roster. Any changes to
the sealed replies require a fresh independent review.
