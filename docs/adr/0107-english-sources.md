# 0107. Does training on English word problems help?

**Keep the twelve additional checkpoints for research. Keep the current
chat reader.** Every linked fit gained on SVAMP. The stricter screen
yielded 191–192 correct answers out of 1,000, short of Qwen's 285.
On a second set of independently written questions, those same readers
solved 13–17 of 80. None solved both sides of any signed reversal.
In chat, requiring unanimous agreement still introduced 73 wrong
numbers where the system had previously given no scorable answer.

[Predictions](../../experiments/ROLE-SOURCES.md) ·
[Original experiment](0106-quantity-links.md) ·
[Strict fits](../../experiments/results/roles_third.json) ·
[Half fits](../../experiments/results/roles_half.json) ·
[Scores](../../experiments/results/role_sources.json) ·
[Full chat](../../experiments/results/role_sources_session.json)

## What changed

The first reader trained almost entirely on generated questions.
Its strongest SVAMP seed got 132 answers right and completed no
reversals in the first 40 stories. To test how much the training
language mattered, we introduced [MAWPS](https://aclanthology.org/N16-1136/)
from the [pinned SVAMP distribution](https://github.com/arkilpatel/SVAMP/tree/78e727689e1c1bebfc4be39c446898e8e10b0518/data/cv_mawps/fold0).
Both fold 0 partitions supply training candidates. We make no MAWPS
evaluation claim. [SVAMP](https://aclanthology.org/2021.naacl-main.168/)
derives variations from ASDiv-A, so all 1,217 ASDiv-A prompts serve
only as exclusions. The [source decision](../../experiments/ROLE-SOURCES.md)
also excludes Orca-Math because its seed pool includes SVAMP.

The [importer](../../experiments/role_mawps.py) accepted 943 of 1,921
rows. It rejected 820 nonbinary equations, 135 unsupported numeric
forms, 20 invalid operand references and three arithmetic mismatches.
Removing 157 duplicates and both rows in a conflict left 784 prompts.
Each retained example has a checked binary program over distinct
mentions and a nonnegative integer answer. MAWPS contributes no
negative answers or missing-information labels in these fits.

The screen compares masked full questions and statements against
SVAMP, ASDiv-A, the first story set, the prior signed pairs and held
terminal examples. It checks exact matches at all lengths and
word-trigram Jaccard overlap for spans of at least eight words. A
second pass also masks the token after each quantity where possible.
This sometimes hides a verb. The screen propagates exclusions across
shared masked prompts and statements. No extra siblings fell out here.
There were 196 exact matches against ASDiv-A and 15 against SVAMP.
The same candidate can match both. Only input text enters these
comparisons.

| Minimum overlap | Removed in total | Extra removals from masking neighbors | Retained | Add | Subtract | Multiply | Divide |
|---|---|---|---|---|---|---|---|
| 1/3 (strict) | 323 | 53 | 461 | 176 | 163 | 77 | 45 |
| 1/2 | 252 | 12 | 532 | 208 | 179 | 82 | 63 |

All [screening predictions](../../experiments/role_mawps.py) held,
including 700–1,100 eligible examples and at least 300 strict survivors.
Lexical filtering can miss paraphrases and shared ancestry. SVAMP is
open development data and influenced exclusions.

The [mixture](../../experiments/fit_role_sources.py) keeps 1,800 rows
from each synthetic author in whole scenes, all four GSM8K examples
and 3,600 repeated shuffled draws from the retained pool. Each fit
uses 7,204 rows, AdamW at 0.004, 12 epochs and batches of 64.
Rebuilding the capped vocabulary changed the parameter count from
23,573 to 37,093 (strict) or 38,117 (half). The [count of training
requests labeled missing](../../experiments/results/role_sources_audit.json) fell from 600 to 292. The comparison changes
vocabulary size, repetition, answer distribution and language together.
A useful control would match the signed and missing labels, vocabulary
size and repetition rate before attributing a gain to grammar.

## Public results and predictions

Cells list seeds 11, 23 and 47 in order. The zero arm removes
context links but keeps overlap flags. The context arm also hides
the estimated final question's words while preserving length and
literal positions. Every independent request counts. A reader's
explicit MISSING is wrong on a solvable question. Failed executions
count in the no-result column. Only 755 SVAMP questions have an unambiguous
target program for this diagnostic.

| Reader | Correct /1,000 | Exact programs /755 | Complete groups /117 | Complete reversals /63 | Wrong numbers | MISSING | No result |
|---|---|---|---|---|---|---|---|
| Original linked | 114, 132, 119 | 109, 129, 112 | 7, 3, 5 | 8, 2, 5 | 591, 628, 682 | 268, 125, 116 | 27, 115, 83 |
| Strict context | 141, 135, 147 | 136, 131, 144 | 2, 0, 0 | 0, 0, 0 | 758, 700, 683 | 8, 25, 2 | 93, 140, 168 |
| Strict zero | 196, 171, 181 | 191, 170, 176 | 2, 1, 0 | 0, 0, 0 | 676, 626, 708 | 42, 35, 71 | 86, 168, 40 |
| Strict linked | 192, 191, 192 | 183, 188, 187 | 3, 5, 5 | 2, 4, 4 | 687, 653, 648 | 4, 34, 71 | 117, 122, 89 |
| Half linked | 203, 165, 216 | 197, 161, 204 | 8, 3, 7 | 7, 2, 7 | 713, 748, 633 | 50, 50, 29 | 34, 37, 122 |
| Qwen2.5-1.5B-Instruct | 285 | unavailable | 9 | 5 | 677 | 0 | 38 |

Against the [original readers](../../experiments/results/role_trial.json),
strict gains were 78, 59 and 73. Half gains were 89, 33 and 97.
Seed 23 missed the predicted 60-answer improvement under both
screens. No strict fit cleared the [signed-integer reference](../../experiments/results/role_reference.json)
of 285, missing the forecast of at least two. As expected, none
exceeded the [earlier numeric prompt](0091-requested-program.md)
at 505. Strict linked beat context on exact programs in all three
seeds and zero in two. Even hiding the question yielded 135–147
answers, so the public total alone says little about using a question.

## New requests and retention

The first 40 stories were already open. Their complete-pair counts
changed from 1, 3, 3 to 3, 2, 2 under the strict screen. Comparing
the recorded per-question outcomes, those readers lost 1, 3 and 2
previously solved pairs, respectively. The predicted regression held
even for the seed with a net gain.

The [second set](../../experiments/second_role_blind.json) was written
independently of model training and [keyed separately](../../experiments/second_role_keys.json).
Its design repeats the same four categories. This tests new wording
within a shared design. Each branch is a standalone request.
The [post-fit audit](../../experiments/results/role_sources_audit.json)
found zero matches against all 80 requests in each of the three
training mixtures at 1/3. No rows changed after that audit.

| Reader | Correct /80 | Wrong /80 | No result /80 | Complete pairs /40 | Complete reversals /16 | Numbers on missing requests /8 |
|---|---|---|---|---|---|---|
| Original linked | 17, 13, 18 | 54, 46, 48 | 9, 21, 14 | 2, 1, 4 | 0, 0, 2 | 4, 3, 5 |
| Strict context | 13, 5, 12 | 40, 45, 58 | 27, 30, 10 | 0, 0, 0 | 0, 0, 0 | 5, 7, 8 |
| Strict zero | 16, 11, 11 | 53, 47, 62 | 11, 22, 7 | 1, 1, 1 | 0, 0, 0 | 5, 6, 8 |
| Strict linked | 16, 13, 17 | 38, 48, 53 | 26, 19, 10 | 1, 3, 3 | 0, 0, 0 | 6, 3, 7 |
| Half linked | 23, 15, 21 | 53, 61, 47 | 4, 4, 12 | 4, 2, 2 | 2, 0, 1 | 8, 7, 7 |
| Qwen | 22 | 56 | 2 | 3 | 0 | 6 |

Only half seed 11 exceeded the [replication reference](../../experiments/results/role_replication_reference.json)
on this total, by one answer. It supplied a number on every missing
request. Picking it after evaluation would hide the variation and
the cost of unsupported answers. No strict seed improved its total
over the original on these requests.

The twelve new fits took 155.6 s summed across the logged training
intervals, excluding data preparation. Their files occupy 2,142,264
bytes. All 24 checkpoints together occupy 3,429,168 bytes.
Single-threaded strict linked readers had warm medians of 0.584–0.602 ms
on SVAMP and 0.587–0.618 ms on the second set. Qwen's GPU medians
were 77.901 and 82.963 ms, respectively. On the second set the tiny
readers spent 2.96–3.75 ms per correct answer including failed attempts,
versus 425.17 ms for Qwen. These timings exclude model load and depend
on hardware, generation and output format.

## What happened in chat

The [offline comparison](../../experiments/role_session.py) inserted
all three strict linked models into the normal candidate slot. They
received only the current request, with no task identifier. A numeric
proposal required the same program and value in all three, followed
by independent execution. Unanimous MISSING also passed. Both sides
used the Python readers with one Torch thread. Each public case began
after reset, with the execution order alternating between cases.

| [Replay](../../experiments/results/role_sources_session.json) | Correct | Wrong | Unscored | Coverage | Total seconds | Median ms | p95 ms |
|---|---|---|---|---|---|---|---|
| Default, all 1,750 | 517 | 81 | 1,152 | 34.2% | 8.151 | 8.000 | 8.435 |
| Candidate, all 1,750 | 565 | 153 | 1,032 | 41.0% | 9.119 | 2.329 | 10.596 |
| Default, SVAMP | 17 | 81 | 902 | 9.8% | 8.122 | 8.121 | 8.583 |
| Candidate, SVAMP | 65 | 153 | 782 | 21.8% | 9.080 | 10.105 | 10.784 |

All 136 changed answers were on SVAMP. Boolean expressions and
multistep arithmetic stayed at 250/250 each, object counting at
0/250. There were 48 gains and no lost correct public answers.
Of these gains, 47 came from unscored replies and one corrected a
wrong answer. Another 73 unscored replies became wrong numbers.
Two explicit MISSING replies remained unscored under the chat
extractor. Even limiting attention to the 121 changed generic
fallbacks gives 46 correct, 73 wrong and two unscored.

The overall median fell while total reply time and p95 increased.
Verifying and loading the strict readers took another 18.3 ms and
chat setup took 79.1 ms. The table excludes setup and resets.
This comparison does not measure the native backend.

Eight of 66 turns changed across three scripts. The bracelet
correction and catalog subtraction scripts already failed. All
five turns of the schedule and undo conversation went from passing
to failing. Complete histories fell from 11/16 to 10/16 with no
gains. The reader is stateless and a wrong early proposal can
change a conversation. Keep the default and require another
independent test of binding, missing facts and history retention
before reconsidering replacement.

## Repeat

Start in the checkout with the [previous inputs and twelve frozen
readers](0106-quantity-links.md#repeat), the four public archives,
default chat checkpoints and local Qwen snapshot provisioned.
Use the primary checkout's Python 3.13.12 environment with Torch
2.13.0+cu130 for training and scoring. In a primary checkout use
`.\.venv\Scripts\python.exe` for `$py`. The example below runs from
a linked worktree. Use fresh output directories for refits.
Skip the fit and copy steps if the matching weights are already
installed. Keep both tracked timing ledgers intact.

```powershell
$py = '..\..\.venv\Scripts\python.exe'
& $py -B scripts/fetch_sources.py --fetch roles-mawps-train roles-mawps-dev roles-asdiv-a-train roles-asdiv-a-dev
& $py -B experiments/fit_role_sources.py ../refit-sources
if ($LASTEXITCODE -ne 0) { throw 'Refit failed' }
foreach ($screen in 'third', 'half') {
    $dest = "experiments/results/roles-$screen"
    New-Item -ItemType Directory -Path $dest -ErrorAction Stop | Out-Null
    Copy-Item -Path "../refit-sources/$screen/*.pt" -Destination $dest -ErrorAction Stop
}
& $py -B experiments/role_sources_trial.py verify
& $py -B experiments/role_sources_trial.py screen
& $py -B experiments/role_sources_trial.py evaluate
& $py -B experiments/role_sources_trial.py session
```

Verification checks the file roster, sizes and digests against the
frozen manifests. The screen repeats the post-fit audit against the
second cohort. For the independent GPU reference use the system
Python 3.14.3 with Torch 2.10.0+cu130 and Transformers 5.13.1.
The original reference command covers the first cohort and SVAMP.

```powershell
python -B experiments/role_score.py replication
python -B experiments/role_score.py reference
```
