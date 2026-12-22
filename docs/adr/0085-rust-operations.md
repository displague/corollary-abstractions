# 0085 — Can the reader choose a calculation? Can a Rust executor help?

## Register before opening any new evaluation

Keep default chat and all existing checkpoints frozen. Do not teach
a grammar by adding phrase rules. Use a typed proposal consisting
of an operation and two distinct mention indices. Addition and
multiplication use increasing index order. For subtraction and
division keep the proposed order. The executor receives only
bounded integer operands, never a question or answer key.

### What is learned

Adapt the [first calculator annotation study](../DESIGN-word-problem-pairs.md).
Read the pinned GSM8K training parquet only. Keep a first annotation
with exactly two nonnegative integer operands, a signed integer result
and a verified equation. Each operand must occur exactly once among
the two to ten parsed mentions. Reject equal operands, unsupported
literals, ambiguous addresses, nonintegral division and conflicting
masked groups. Do not skip to a later annotation. Keep one member
per masked group. Split by the prior stable SHA-256 modulo five
rule so a masked question cannot straddle training and internal
evaluation. Remove any groups shared with the already opened SVAMP
questions. Record the counts and hashes. The GSM8K published test
split remains sealed. Predict at least 1,000 eligible groups and all
four operation classes, with relatively few reverse-order divisions.

Classify only masked words and positions. Evaluate three fixed seeds
(11, 23, 47) against the same architecture deprived of words, a
training mode by mention count, a lexical bag-of-words control and
a fixed first-pair product. Report operation, unordered operand pair
and exact program separately. Report reverse-order selection and
performance when the training mode fails. Zero-shot checks use 16
independently authored paired problems with their own exact answers.
Require both halves and exact programs. Report scope of ties and
losses. Predict the new reader beats the wordless model on internal
program count in at least two seeds, but fails at least half of
the fresh pairs in every seed. Expect fewer than half of reverse
programs right on the fresh set. Expect at least one correct pair
with all three readers agreeing, with some confidently wrong turns.
Do not select a seed or tune against fresh results.

On [SVAMP](0080-public-chat.md), evaluate output numbers with all
1,000 questions in the denominator. Decline missing or illegal
operations. Report incidental matches, agreement coverage and
errors separately. Predict each full model beats the previously
measured 17, and at least one beats the constant-one control of 76.
This forced specialist receives a known math problem. It has no
general chat routing, correction handling, verified unit or evidence
that the first step answers the entire question. Even a win cannot
promote the model. The inspected public questions are a diagnostic.

### What is executed

Build Rust with the existing local toolchain and no external crates.
Use a versioned scalar C ABI, with operands 0 through 99,999,999,
signed subtraction, exact integral division and a rejection sentinel.
Keep a typed Python reference. The same library takes an already
classified assertion, report or hypothesis with one prior value
and payload. Only assertions write, matching the [AnTT pilot](0084-antt-check.md)
on this bounded domain including a designated empty prior. Check
boundary inputs and invalid operations, the fresh paired programs,
held-out predicted programs, and actual recognized chat reports.
Test deliberately wrong directions and writing all reports.
Predict no Python/Rust discrepancy. Neither implementation is formally
proved equivalent to AnTT. Keep the DLL outside the default runtime.

Compare 5 runs of 100,000 calculations plus 100,000 transitions in
a fixed loop. Check the same checksum. Separate native optimized
execution from Python reference, loaded Python-to-Rust calls, and
time from raw question through model inference and execution. Include
warm-up, limit Torch to one thread and alternate timing order at the
language boundary. Expect native Rust to win the loop but scalar
calls to add overhead and change median reader-plus-executor time
by less than 10%. Neither loop is a benchmark of general dialogue.
Preserve outputs and record verification costs separately.

### Additional checks before scoring

Of the SVAMP labels, 762 have a single binary expression.
Split numerical hits according to whether the calculation also
matches the operation and values, counting commutativity. Repeated
equal values leave addresses ambiguous. Multi-step equations can
give numerical hits, never credit for recovering that program.
Predict that fewer than 30% of hits lack a matching expression.

Compare an additional standalone Rust process reading a batch
of 100,000 text rows with a Python loop returning exactly the
same bytes. Predict it beats Python with prebuilt input but loses
its advantage when Python also has to build and decode the text.
Measure the costs separately. Neither loop includes language
understanding. No protocol change to production chat.

### After the first scoring run

All word-aware fits beat the product and count controls on SVAMP.
That result could simply reflect the dominant task. As an explicit
post-hoc stress test, predict subtraction of the second number
from the first beats at least one reader there. Compare both
directions. Do not change the fits or replace the predeclared
controls. Also report gains and losses against position alone.

A second Rust question concerns the expensive work. Export the
six frozen parameter arrays and preprocessed features, with no
targets. Require exactly the same discrete choices as single-row
Torch inference and count any disagreement with batched Torch.
Predict over 99% agreement and that Rust beats single-row PyTorch
on prepared questions. Test all 1,484 questions per fit, 5 rounds
after warm-up. Distinguish offline serialization, process startup,
and parsing from native inference. Keep native inference a shadow
even on perfect agreement.

Fixed subtraction hit 125 one way and 109 the other. An obvious
stronger diagnostic uses values, hidden from the trained readers.
Predict taking the absolute difference hits over 200. Include
signed reversals and equal inputs. Keep it labeled as post-hoc.

Time prepared PyTorch batches of 64 as well as single rows.
A native single-row loop can avoid framework overhead and trim
padding. Predict PyTorch batching closes at least half of the
single-row gap. Keep CPU threads and output conversion fixed.

### Before raw input replay

The prepared reader matched all 8,904 selections. Can a local
Rust process perform the entire proposal from raw text after a
one-time export? Keep the same masked vocabulary and all three
word-aware readers. Encode one line at a time. Restrict native
support to ASCII, explicitly refusing other input. Score all
1,484 prior inputs with unsupported rows counted separately plus
malformed and non-ASCII inputs. Expect less than 10% unsupported,
zero changed accepted votes including invalid division, and
a lower median single request time for a warm native subprocess
over pipes than calling all three Python readers in process.
Measure model export and first reply separately. Do not promote
on speed or parity. Require a rejection of the deliberately
corrupted exported vocabulary before evaluating.

## Findings on 2026-12-22

**Use Rust for a complete, measurable inference component. Keep
Python for training, comparisons and the current chat.** The
implementations agreed on this evaluation. The decisions themselves
fail too often to justify a replacement. Arithmetic alone took
longer through a scalar DLL call. No Python installation is required
to run the [native proposal](../../experiments/rust_executor/README.md#run-a-proposal-without-python)
after export. Neither the weights nor the executable enter default chat.

### Selecting a first step

We used 7,473 [GSM8K](https://github.com/openai/grade-school-math)
training records, 2,211 eligible and 2,210 distinct masked groups.
No eligible group had conflicting labels or an exact masked SVAMP
match. Training used 433 additions, 341 subtractions, 782 products
and 202 divisions. The prediction about reverse division failed.
**104 of 202** divisions put the later mention first. Exact masking
does not remove paraphrases. The 32 new probes also have distinct
masked questions and no exact match with either source.

The supervision is weak. Choosing the author's first step is one
possible solution plan. A digit in a clock time or ordinal can
match an operand by accident. English number words such as “two”
remain visible, while digit runs and “dozen” are masked. The reader
sees token positions, repeated words and equality of the words
after numbers. It uses two convolutions, pooled context and a
joint score over legal addresses and operations. The position
control removes lexical IDs and equality signals. The bag control
uses a nearest TF-IDF question with the same number of mentions.

[Recorded scores and hashes](../../experiments/results/operation_trial.json)
give seeds in order 11, 23, 47. Each of six independent fits holds
48,692 parameters in a 242,550-byte file. Twelve epochs used
AdamW at 0.004 and batch size 64. First training took 24.8 s
across six fits on one CPU thread. A second run in a fresh
directory reproduced all six SHA-256 digests in 24.2 s including
reload and tensor comparison.

| Method | Operation / 452 | Unordered slots / 452 | Exact / 452 | Reverse exact / 58 | New exact / 32 | Both new / 16 | SVAMP number / 1,000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Product, first two | 210 | 256 | 106 | 0 | 2 | 0 | 40 |
| Training mode by count | 210 | 256 | 106 | 0 | 2 | 0 | 60 |
| Nearest bag | 175 | 215 | 70 | 7 | 2 | 0 | 84 |
| Positions | 210/211/214 | 258/258/256 | 107/113/113 | 0/0/0 | 2/3/2 | 0/1/1 | 40/45/48 |
| Words | 256/250/267 | 253/241/247 | 164/153/162 | 5/8/4 | 4/5/1 | 0/2/0 | 177/166/167 |
| All three agree | 92 | 91 | 81 | 1 | 0 | 0 | 70 |

Words helped select operations on the internal split in all three
fits. **They failed to beat positions on unordered slots in any
fit.** Exact wins and losses against the matched position control
were 91/34, 80/40 and 87/38. On the 346 mode failures the word
readers recovered 92, 89 and 91. Two, five and three more outputs
matched the annotated number using another program.

On [the new pairs](../../experiments/operation_probes.py) all
answers are unique among legal programs. Of 24 distractor cases,
only 2, 1 and 0 passed. Of eight reversed orders, only 0, 1 and
0 passed. Neither signed pair passed in any fit. Gains/losses
against position were 2/0, 3/1 and 1/2. One seed beat its control
on completed pairs, one tied and one lost. The prediction of a
successful unanimous pair failed. All seven unanimous fresh
decisions were wrong. Internally 81/107 unanimous choices were
correct. This is poor evidence for using agreement as confidence
on other questions.

On [SVAMP](https://aclanthology.org/2021.naacl-main.168/), every
seed exceeded 17 default-chat hits and the constant-one control's
76. These forced proposals gave **798, 759 and 768 wrong numbers**
and refused 25, 75 and 65 invalid divisions. Of 177, 166 and 167
hits, 174, 164 and 165 matched the operation and literal values
in the 762 single-step equations. Three multi-step hits in seed
11 and two other single-step hits in each remaining fit were
incidental. Unanimity gave 70 correct and 155 wrong out of 225
selected. Default chat routes questions and can decline.
This experiment receives the task, ignores units, and never
establishes that one step is sufficient.

The post-hoc fixed subtractions got 125 and 109. Contrary to
prediction neither beat the word readers. **Absolute difference
of the first two hit 234** using magnitude, a signal unavailable
to the masked readers. Of those, 218 matched a single-step
equation. It hit one of 32 new questions and no complete pair.
It is a strong warning against using the public score to infer
understanding. No test labels entered training.

### Losing the referent

A reviewer changed just the two names in the `exchange` pair.
Queries about who gained 26 and who lost 26 then produced
identical inputs in every reader. [Replaying](../../experiments/results/operation_identity.json)
the original, exchanged and novel names gave the same equality
pattern under all renames. Assigning a local ID to every distinct
token preserved the sole contrast at token 16, counting from
zero. This distinguishes the questions. It does not teach the
direction of a transfer. See [the follow-up](0086-exchange-links.md).

### Runtime and verification

On Windows x64, Python 3.13.12, Torch 2.13.0+cu130 on one CPU
thread and Rust 1.100.1, the [raw text test](../../experiments/results/operation_text.json)
included parsing, three inferences and arithmetic. It alternated
in-process Python and one warm Rust process over pipes for each
question. The 1,465 ASCII questions had identical votes, indices
and results. Nineteen non-ASCII questions were explicitly declined.
Thirteen rejection controls, four supported controls and the
truncated-vocabulary check passed. Median and p95 were **0.0757
and 0.1404 ms for Rust**, **1.1342 and 1.3300 ms for Python**.
One export from loaded models took 2.30 ms. Starting Rust through
the first answer took 26.69 ms. Keep it warm. These are arithmetic
proposals only. No answer generation, retrieval, model training
or general chat appears in these request timings.

On [prepared inputs](../../experiments/results/operation_native.json)
all 6 × 1,484 discrete choices matched both Torch comparisons.
Medians over five passes per model after warm-up were 9.94–10.10
microseconds per item in Rust, 257.93–267.41 in eager Torch one
row at a time, 47.81–51.93 in batches of 64. Batching closed more
than half the gap. Rust trims validated padding, ignores illegal
slots and packs weights for contiguous access. PyTorch computes
the padded grid and masks it. Input preparation, packing, startup
and serialization are outside these times. Agreement on argmax
does not imply identical floating point scores. The result concerns
these implementations and this workload.

[Arithmetic benchmark](../../experiments/results/operation_cost.json)
medians in ms for 100,000 calculation and transition pairs with
the same checksum, 27,383,339, and one discarded warm-up:

| Path | Median ms |
|---|---:|
| Native optimized Rust loop, inlining possible | 0.188 |
| Validated Python loop | 51.06 |
| Same loop calling the DLL twice per pair | 102.31 |
| Python, prebuilt text to text | 83.86 |
| Rust subprocess, prebuilt text to text | 14.31 |
| Rust including Python text construction, decoding and sum | 48.35 |

The final path narrowly beat the ordinary Python loop, contrary
to prediction. This margin is too small to guide deployment.
The text paths produced identical bytes. Replacing just the
arithmetic in Python after parsing and model inference moved
the 32-probe single-reader medians by less than 1% in each seed
(160 observations per path and seed).

The [typed reference](../../experiments/operation_program.py)
and wrapped Rust executor agreed in 11,664 host boundary checks,
4,394 of which crossed the ABI. They also agreed on the ordered
programs in the evaluation. On two actual participant-mode relay
scripts both preserved Lina's 21 beads when the speaker reported
34. The speaker and listener swapped between the scripts. An
unconditional write fails both. The stored trace keeps the
source, person, object, amount and prior value. A separate
[AnTT check](0084-antt-check.md) repeated at 80.3 ms cold, 13.6 ms
warm and 16.2 ms secondary recheck. Both corruptions failed again.
Lean checked the prior transfer example. These proofs do not
establish that the Rust implementation or the chosen premise
is correct.

### Reproduce

Use [the source manifest](../../data_sources/README.md) for
`hf-openai-gsm8k`, [the pinned public questions](0080-public-chat.md#reproduce)
and [participant weights](0078-speaker-listener.md#reproduce).
The training command reads only GSM8K main train for fitting.
It loads SVAMP to exclude overlapping masked questions. Restore
the six `operation-readers/{words,blind}-{11,23,47}.pt` files
under `experiments/results/` for exact replay or run training
once into an empty directory. Retain each independently for
the next release. The [Rust guide](../../experiments/rust_executor/README.md)
covers the optional standalone command. No Cargo dependencies
or online inference services are needed.

```powershell
cargo build --manifest-path experiments/rust_executor/Cargo.toml --release --locked --offline --lib --bins --examples
cargo test --manifest-path experiments/rust_executor/Cargo.toml --release --locked --offline
python experiments/operation_trial.py --train
python experiments/operation_trial.py --check
python experiments/operation_trial.py --inspect "Each of 5 teams has 7 players. How many players?"
python experiments/operation_cost.py
python experiments/operation_native.py
python experiments/operation_text.py
python experiments/operation_identity.py
python experiments/check_chat_selection.py
python -m unittest discover -s tests -p "test_operation*.py"
```

Omit `--train` with restored fits. For a separate run use
`--directory` with a new directory on training, then the same
directory and `--record` with a new JSON path for scoring and
as input for the three timing scripts. Identity and exchange
replays use the frozen six only. A four-second score replay
checked model hashes, decisions, retention and executor agreement.
A separate default replay matched all 1,750 earlier outputs.
The focused Python run passed 346 tests in 24.8 s. All 13 Rust
tests passed, plus formatting and Clippy with warnings denied.
These development checks do not replace the full release suite.
