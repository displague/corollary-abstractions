# 0183. Does the reader know which report still applies?

## Before fitting or requesting fresh histories

The [typed frontier](0182-report-frontier.md) needs scope evidence.
Isolate classification before delegating any decisions. Supply two
distinct statements representing incompatible reports. Predict first
current, second current or two live claims needing clarification.
Exclude neither-live and missing-premise cases from this narrow
three-way population. Keep those outcomes in the actual library.
The model sees text and the two report boundaries. No gold roles,
scope words, source ranking or desired quantity are supplied. The
solver has no write authority. No phrase handlers or generative model.

Request 90 training pairs from one independent author, balanced
between the three roles. Freeze code, grading and the three fits
before a different author supplies 24 pairs. Get an independent
second reading without keys. Preserve disagreements. Grade against
the first key and disclose the sensitivity to the second. Include
both orders by reversing text positions, keeping each statement
whole. Explicitly exclude pairs relying on discourse order from
any interpretation of the reversal as a natural new history. This
is a change of presentation of the two records. Temporal reference
within a statement is a known risk.

Measure the earlier ten [open disagreements](0180-source-pairs.md)
separately, splitting the two reports at a sentence or message
boundary. Four warrant questions and six have a current source.
Keep the other 22 outside this conditional denominator. The old
decision remains unmodified. Seeing these examples during design
rules them out as evidence of generalization.

Compare first, last, always ask, nearest training pair, shared
linear and tiny neural readers. Reverse both training orientations
by construction. Include shuffled training labels and the three
individual neural seeds 11, 23 and 47. Use the average of three
probability vectors as the primary probe with a fixed argmax.
Check both orientations, unnecessary questions, unsupported choices,
errors with at least 0.8 confidence, multiclass Brier loss and costs.
We expect the primary reader to recover at least two of the six
opened cases and beat the largest constant class on the independently
written pairs. We expect at least one false confident choice or
unnecessary clarification to block unverified use. A failed learned
probe stays available for ablation. No deployment, retraining on
the challenge, benchmark victory or release follows from this trial.

## Result

**Keep the reader as a proposal source only.** All three predictions
held, but the neural network lost to a linear comparison. On the
ten previously opened disputes it avoided four of six unnecessary
questions. It also chose the wrong report once and settled two
real conflicts without justification. Even a perfectly verified
calculation would give the wrong person the result in such a case.

| Method | Fresh, both orders / 24 | Opened, both orders / 10 | Fresh Brier, lower is better |
|---|---:|---:|---:|
| Neural mean | 13 | 6 | 0.5633 |
| Seed 11 | 12 | 7 | 0.6391 |
| Seed 23 | 13 | 6 | 0.5871 |
| Seed 47 | 13 | 6 | 0.5635 |
| Linear mean | 16 | 6 | 0.5300 |
| Shuffled neural mean | 11 | 4 | 0.6588 |
| Nearest training pair | 9 | 3 | 1.2500 |
| Always ask | 8 | 4 | 1.3333 |
| First or last | 0 each | 0 each | 1.3333 |

The 48 fresh rows are 24 observations with two presentations each.
First and last each got 16 individual rows right and failed the
swap test on all 24 pairs. The neural and linear architectures
enforce swap consistency. That test cannot establish understanding
of chronology. The neural mean gained six and lost four versus
shuffled, and gained one and lost four versus linear. These small
paired differences do not establish a reliable advantage.

| Fresh action | Neural | Linear |
|---|---:|---:|
| Correct source | 8 | 12 |
| Wrong source on a resolvable pair | 2 | 3 |
| Chose a side in a genuine dispute | 3 | 4 |
| Warranted question | 5 | 4 |
| Unnecessary question | 6 | 1 |

One of eight neural decisions with probability at least 0.8 was
wrong. Linear made just two such decisions, both correct. Neither
probability is a verified premise. On the opened cases the neural
reader still asked about a superseded entry and chose a denied
assignment. Of four genuine disputes it recognized two. This
experiment supplies the two conflicting reports. It does not
recover the other 14 construction misses or test the eight
agreements in the earlier 32 histories. No answer or fact enters
chat. Actual user clarification and unsupported writes in chat
remain unmeasured here.

## What was frozen

One independent Codex session wrote [90 training pairs](../../experiments/authority/train.tsv),
30 per class. The [Rust implementation](../../experiments/rust_executor/src/source_scope.rs)
shares a 512-dimensional signed hash of words and within-word byte
four-grams across reports. The contrast changes sign when the
two reports trade places. The score for a conflict sums both
contributions and adds a bias. The reader uses eight tanh units
and 4,113 parameters. Linear uses 1,025. Each of seeds 11, 23 and
47 ran 45 epochs with step 0.065, including a separate shuffled
fit. Symmetry covers the other orientation without a second
training example. Nine independent text checkpoints in the
[directory](../../experiments/authority) preserve exact float bits.
The fits took 27.872 ms together. A 29.129 ms repeat reproduced
all nine on this machine.

Freeze `31e4c95`, tree `85bb6e45fd5d62aa8864bedbf83c1b1578f77938`,
preceded the request for [24 new pairs](../../experiments/authority/fresh-original.tsv)
from another session. A third session saw only those pairs for
its reading. Both keys agreed on 24/24, eight per class. Both
[author](../../experiments/authority/fresh-author-all-scores.tsv) and
[second](../../experiments/authority/fresh-second-all-scores.tsv)
results are identical. These are separately prompted authors in
one model family. This is neither human validation nor a sample
of live requests. All 124 unordered pairs across the three
populations were distinct. Related wording can still recur.

For [the ten opened pairs](../../experiments/authority/opened.tsv)
take zero-based histories 1, 3, 7, 17, 19, 23, 25, 27, 29 and 31
from [the original inputs](../../experiments/lesson_use/reports_inputs.jsonl).
Take turns `[3:-2]`. For a single turn, split at the first period
followed by a space and keep the period. The two original keys
agree on the current assignment. Encode first as A, second as B
and no unique current report as C. Append a copy with fields
exchanged and A/B inverted for each population. See the separate
[opened scores](../../experiments/authority/opened-scores.tsv).

## Reproduction and cost

From the repository root, using a fresh output directory for refitting

```powershell
$cargo = 'experiments/rust_executor/Cargo.toml'
$a = 'experiments/authority'
cargo build --release --locked --offline --manifest-path $cargo --lib --bins
$worker = 'experiments/rust_executor/target/release/report_scope.exe'
& $worker fit "$a/train.tsv" ../scope-refit
& $worker predict $a "$a/fresh.tsv" > ../fresh-replay.tsv
rustc --edition 2024 -O "$a/grade.rs" -o ../scope-grade.exe
& ../scope-grade.exe "$a/fresh.tsv" "$a/fresh-author-all.txt" ../fresh-replay.tsv
cargo test --release --locked --offline --manifest-path $cargo --test scope_receipts
python -B -S evaluate.py --saved
```

Use UTF-8 redirection. Substitute `fresh-second-all.txt` for the
second key and `opened.tsv` with `opened.txt` for the opened panel.
The [worker](../../experiments/rust_executor/src/bin/report_scope.rs)
moved unchanged from examples into the standard binary build.
It reads only the input, fits and training data for the nearest
control in prediction mode. The [grader](../../experiments/authority/grade.rs)
is separate. The [Rust tests](../../experiments/rust_executor/tests/scope_receipts.rs)
check the rosters, swaps, keys, all learned predictions to 1e-8
and all grades from saved predictions. The live cumulative runner
compares the installed worker's full text output including baselines
with pinned predictions. Build from source first. The saved view
checks a digest over 23 normalized data and checkpoint files, then
displays the author scores. It does not run the models.

Seven fresh Windows process launches per population reproduced
every prediction. Median of the runs' within-process p50/p95 for
encoding plus the three primary readers was 9.3/12.3 microseconds
on fresh data and 6.3/12.3 on opened data. Median launch through
exit including file reads, all methods and captured output was
20.709 ms for 48 rows and 16.618 ms for 20. Median peak process
working sets were 5.359 and 5.285 MiB. These clocks exclude
grading and the rest of the conversational system.

The representation ignores digits and within-report word order.
Test same-word changes that reverse who cancels whose report
before fitting a successor. Separate the value of ordering the
search from permission to resolve it. Keep these checkpoints for
comparison. Restore `c4b0d70` for the previous cumulative runner.

## Integration check

A full `evaluate.py --reverse --json` took 586.006 seconds here.
All 14 semantic digests matched the saved comparison. This includes
the earlier 13 and the new scope digest
`f1e8ba029ec74159b31e4669224dd9054ef311c4b5cf26ddcc4f7bb0fb069f20`.
All 194 Rust tests and 195 focused Python tests passed, the latter
in 35.677 seconds. Five native qualifications passed before the
unchanged worker moved into the binary build. The ordinary chat
smoke retained the 60-mile answer, reset and arithmetic explanation.
These are development checks. The full release gate remains separate.
