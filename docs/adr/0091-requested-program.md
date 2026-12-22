# 0091 — Does changing the question change the program?

## Register before scoring new questions

Prior [first-step](0085-rust-operations.md) models supervised the
first operation in a solution. Keep these fits unchanged. Independently
count complete one- and two-operation labels available from the
existing GSM8K training split. Expect fewer than 500 clean binary
final labels. Keep the test split closed. Remove overlaps with
masked SVAMP questions and split on the masked input.

Generate new scenes with two or more different requests on the
same facts. All renderers and labels live in training code. No
new phrase rules, raw values or benchmark metadata enter the
reader. Use token equality across the final sentence boundary,
local words, positions and pointed operands. Compare the full
reader against matching architectures deprived of the final
sentence's word content and of all lexical features. Preserve
three fits per condition (11, 23, 47). Use all eligible single
final labels in the training partition alongside synthetic
questions. If none survive, disclose that explicitly. Include
a corpus-only arm if at least 100 training groups survive.
Use full signed arithmetic on the raw programs. Separately
measure the effect of requiring nonnegative counts and exact
division. That assumption can break genuine signed questions.

Keep the independently authored 24 pairs and eight controls
sealed until training ends. Their source SHA-256 is
`974fdd627d2fef68800f1c9b1d6198545dea7cf042e0bc25fb2913eb1cc071b8`.
Reject masked overlap. Predict the language arm improves complete
exact pairs over both controls on at least two seeds. Expect fewer
than half of fresh pairs right. Also test first-step models,
absolute difference, and a fixed sum. Report operation, argument
pair, program, exact number, direction and unsafe controls. Report
every one of the 1,000 opened SVAMP questions including invalid
output. Predict a gain on the strongest first-step fit (177)
but uncertainty about absolute difference (234). No seed selection.

Use the candidate interface for a separate routed comparison.
First offer inventory and signed transfers as in ADR 0087,
then the new reader. Require all three full fits to agree on
the same raw program and a supported exact result before it
can answer. Inherited modules still get a turn if declined.
Expect at least one lost existing reply or unsafe number. Run
the same full public suite, scripts and fresh pairs through
chat without task labels. Run the frozen GPU reference on the
fresh inputs with the same public prompt. Diagnostic controls
are not deployment candidates. No promotion if the gain trades
away protections, safety or previously correct conversations.

## Additional controls after the first open replay

The shared Qwen instruction asked for a number or Boolean. On
the 48 paired questions 14 strict answers were Boolean, all
wrong. Keep that result and use a separate numeric-only reference
on the same 56 requests and SVAMP. With no change to the model
or token cap, predict fewer Boolean replies and more correct
numbers. Use this only on numeric questions. Do not pool it with
a selected reference for the other public tasks.

The nonnegative reranker improved the language fits from 116–147
to 243–276 SVAMP hits. Apply that same constraint to both lexical
controls. Check whether question words still help once the arithmetic
assumption is held fixed. Report the post-hoc subset of 21 pairs
with identical facts, and within those the 12 that also have identical
question-masked features. An identical representation with different
answers is a ceiling for the control. Expect no complete pairs on the
latter for a masked request. No training or model selection after
opening the cases.

As a post-hoc capacity check, generate 120 additional worlds
(seed 93) using exactly the training generator. Exclude entire
worlds with a repeated masked question. Expect words to beat
both ablations at completing all three requests on this easy
distribution even if they fail on independent wording. Keep
this number out of the fresh benchmark totals.

## Results and decision, 22 December

Keep the proposed programs experimental. There is learning on
the generator and no clear transfer to independent wording.

### What could actually be taught

The strict [GSM8K audit](../../experiments/terminal_data.py)
found 404 of 7,473 train solutions with one marked calculation.
Of these, 170 had unsupported markers, 105 had an unbound
operand, 94 had a final answer that differed from the marked
result, 28 had an unsupported question and one had an ambiguous
operand. Only six remained. The pre-audit range of 80–700 in the
extractor missed badly even though the broader upper bound of
500 held. The four training examples contain one addition and
three divisions. The two held examples are multiplications.
No separate corpus fit was warranted. The other usable group
contains 487 distinct linked two-step calculations, 386 train
and 101 held. Only 25 have distractors. Keep them for a separate
test of composition. Training and evaluation exclude shared
masked SVAMP questions. Equation equality alone does not prove
that an annotation represents its accompanying English.

Add 3,600 [generated requests](../../experiments/question_worlds.py),
three per scene across 15 structures. Include reversed comparisons,
rates, aliases, transfers and distractors. In 320 scenes changing a
single word changes the selected arguments without changing the
operator. Rendered questions have limitations. For instance,
“complete the display” can invite the remaining group count
when the label expects total groups. We kept the labels frozen.
The [nine independent fits](../../experiments/results/requested_programs.json)
contain 18,364 parameters and 82,038 bytes each. Twelve epochs
per fit took 47.8 seconds together on one CPU thread. There
are no numerical magnitude inputs. The final sentence is located
by punctuation. Context hides words in the last sentence and
shape hides all lexical identities. Both retain length and
numeric token positions. On 120 new worlds with the same
generator and no masked repetition, words completed 107, 110
and 106 triples, context 48, 64 and 64, shape 3, 8 and 5.

### Independent questions

[Held-out decisions](../../experiments/results/requested_trial.json)
are now opened. Each pair contains identical amounts in the
same order, with two different answers. Of 24 pairs, 21 also
have the same statement before the final sentence. Of these,
12 have identical request-masked features. Changing only
magnitudes cannot help separate the two members of each pair.

| Arm, seeds 11 / 23 / 47 | SVAMP right /1000 | Exact fresh pairs /24 | SVAMP with count constraint | Constrained pairs /24 |
| --- | --- | --- | --- | --- |
| Words | 134 / 116 / 147 | 0 / 0 / 0 | 276 / 253 / 243 | 3 / 1 / 3 |
| Context | 76 / 95 / 99 | 0 / 0 / 1 | 162 / 278 / 228 | 2 / 1 / 2 |
| Shape | 113 / 111 / 103 | 0 / 0 / 0 | 237 / 220 / 216 | 0 / 0 / 0 |
| Prior first step | 177 / 166 / 167 | 1 / 1 / 0 | — | — |
| Absolute difference | 234 | 0 | — | — |
| Fixed sum | 80 | 0 | — | — |

The main predictions failed. The lexical fits gave 432, 654
and 642 wrong SVAMP answers with 434, 230 and 211 unscored.
Their [matched diagnostic](../../experiments/results/requested_controls.json)
chooses the best-scoring program producing a nonnegative count.
It forces a value on all supported questions because addition
remains legal. It gave a number on all eight controls per seed.
On the 12 matched contrasts the raw fits all scored zero. With
the constraint, words solved 1, 0 and 2 pairs, both controls
zero. This does not justify selecting a model or imposing the
constraint on real conversations where losses may be negative.

### What a user gets

[One routed candidate](../../experiments/results/requested_chat.json)
adds unanimous signed proposals to ADR 0087 only after the existing
inventory and transfer readers decline. It solved 47 SVAMP problems
with 128 wrong and 825 unscored, gaining 31 and losing one. Object
counting remained at 171. The two formal tasks stayed at 500/500.
Overall 718 right, 130 wrong, 902 unscored. Median / p95 warm reply
cost was 3.995 / 4.337 ms, or 6.223 ms total per success. The
recorded setup excludes loading the new program weights. The
existing 16 script traces stayed identical. The earlier false
provisional event and negated-list failure persist. Do not
activate the composition in plain chat.

| Complete fresh replies | Right /48 | Wrong | Unscored | Both /24 | False numbers /8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Default | 3 | 3 | 42 | 0 | 0 |
| Experimental chat | 3 | 4 | 41 | 0 | 0 |
| [Qwen, shared prompt](../../experiments/results/requested_reference.json) | 10 | 18 | 20 | 2 | 1 |
| [Qwen, numeric prompt](../../experiments/results/requested_numeric.json) | 28 | 16 | 4 | 9 | 5 |

The shared prompt produced 14 Boolean answers counted wrong and
three more on controls, separate from false numbers. Qwen 1.5B
correctly answered its warm-up with the new numeric instruction.
The [same pinned inference settings](0087-expressions-and-transfer.md)
gave 505 right, 427 wrong and 68 unscored on SVAMP with ten
truncations. Last-literal scoring yielded 543 on SVAMP and
11/24 pairs, but may reward intermediate results. The median
single-request time over all 56 fresh turns was 0.618 ms for
default, 4.051 ms for the candidate and 384.641 / 138.380 ms
for the two GPU references. All times include unscored replies.
On the twenty matched SVAMP positions, candidate and numeric
reference medians were 4.11 and 133.42 ms. Accuracy on that
public reference uses batches of 32, separate from timing.

A next training source needs family-level separation. The
[SVAMP authors](https://aclanthology.org/2021.naacl-main.168.pdf)
built variants of 100 ASDiv-A seeds and explicitly studied the
effect of dropping the question. Training on relatives of those
seeds could raise this score without independent transfer.
Hold out entire writing styles and require statement-matched
questions, including which quantities were left unstated.

### Reproduction

The [ADR 0085](0085-rust-operations.md) GSM8K train parquet
and SVAMP archives, earlier fits, local dictionary and qualified
build are required for the full comparison. Use the same CUDA
environment as ADR 0087 for the two separate reference runs.
Run training only in the absence of the nine checkpoint files
and manifest, or supply a fresh `--directory` and `--report`.
The generator and frozen report are separate from held-out
questions. Use new destinations for timed runs.

```powershell
python experiments/terminal_data.py
python experiments/train_requested.py --directory experiments/rust_executor/target/refit --report experiments/rust_executor/target/refit.json
python -m experiments.long_reference --requests --out experiments/rust_executor/target/shared.json
python -m experiments.long_reference --numeric --out experiments/rust_executor/target/numeric.json
python experiments/requested_trial.py --check
python experiments/requested_controls.py --check
python experiments/requested_trial.py --routed experiments/rust_executor/target/routed.json
python experiments/check_next_assets.py
```

The frozen checks use `experiments/results/requested-programs`
and the retained manifests. Each earlier result stays versioned.
Do not use the fitted models to write a claim or approve an action.
