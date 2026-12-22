# 0087 — Whole-chat expressions and transfer roles

## Before measuring

Keep the earlier [four public tasks](0080-public-chat.md) and all
1,750 questions in source order. These are now opened diagnostics.
The previous Qwen 0.5B run truncated 823 word problems. Freeze an
additional cached reference, Qwen2.5-1.5B-Instruct revision
989aa7980e4cf806f80c7fef2b1adb7bc71aa306. Run offline, greedy,
FP16, 192 generated tokens. Request a short final answer after
optional reasoning. Allow a bare answer or a final explicitly
marked answer. Also tabulate completed replies' last literals
separately as an intentionally permissive sensitivity check.
Truncations never pass. Measure accuracy in batches of 32.
Time complete single requests separately on the fixed every
50th question per task. No conversion of batch throughput to
interactive latency. Expect this reference to beat the earlier
212 correct overall, with under 15% truncated.

Add an exact, typed interpreter for bounded integer and Boolean
expressions. No Python evaluation of input. Compare independent
native and reference implementations with adversarial and random
expressions before routing. Native execution must be local and
explicitly built, with a fallback and no shell evaluation of
messages. Check precedence, complete consumption, size limits,
types, invalid divisions, deep nesting, no partial matches,
reset, provenance and legacy behaviors. Expect over 95% of each
formal task, no benefit to counting objects or SVAMP, and no
loss on the 16 existing scripts. Do not expose task labels to
the candidate. Separate reference and native cost. A gain on
formal expression parsing says little about ordinary language.

Train a separate token role reader on generated exchanges with
unfamiliar people, transfers, distractors, unsafe statements and
questions. Hold out independently authored conversations, original
names and amounts. No evaluation prompts used in training. Each
utterance proposes an assertion, question or abstention, plus
token addresses. Keep amounts and arithmetic external. Compare
seeds 11, 23, 47 and a position/capitalization control, exact
roles supplied, a fixed direction and agreement. Require both
people's signed net results per conversation. Include detours,
negation, hypothetical, report, ambiguity, missing amounts and
inconsistent units. Test anonymous identity through renaming.
Expect word-aware readers to beat their controls in at least two
seeds on complete conversations, with losses on new verbs or
voice. Require zero false commitments for a promotion. Do not
select a seed on these items.

Run the same fresh conversations with the 1.5B reference, preserving
prior replies. Ask for a signed final answer on question turns,
acknowledgment for observations and Unknown on insufficient
information. Measure all turns, numeric hits, both answers correct,
and false commitments. A refusal and a malformed response are
different. Keep unsafe cases separate. Expect the reference to
solve at least three complete exchanges. Avoid inferring general
LLM superiority from these constructed examples.

### Scoring contract before the first transfer replay

The independently authored turns and manual labels are frozen,
as are the fits. Each question can use all prior utterances.
Apply signed debit and credit to the exact case-folded person.
Decline when unrelated or rejected text still mentions an
existing account or another number, or when objects conflict.
A recognized question must point to an existing person. No
minimum number of transfers and no assumption of opposite
directions. Compare the supplied frames, same frames with
first-mentioned person always giving, and three independent
fits per condition. Require unanimous complete frames in the
ensemble. Report false stored events in addition to unsafe
answers. Predict perfect oracle execution, at least one
failure under fixed direction and loss of coverage with agreement.

## Direct call prediction after trying a process

The Rust worker over a synchronized pipe took about 23 μs versus
5.25 μs in Python on the 500 open formal inputs in a first pass.
Do not install that transport. Both answered all inputs. Test a
bounded by-value C interface with no borrowed pointer lifetime.
Before measuring it predict identical results on the same 6,058
controls and all 500 questions, lower median than the Python stack
over five alternating passes. Report each task separately. Qualify
only an explicit local build and bind the artifact and sources
outside the checkout. Require fallback to Python on missing or
stale approval. Keep Python available without compilers or downloads.

The holdout concerns whole questions, proper names and combinations.
The value range overlaps training. Magnitudes are never read by
the classifier. The 24 conversations and all manual labels predate
the first score. Compare the aggregate against the new Qwen reference
under both marked-final and last-literal scoring. Only score an
answer for the full system when it actually responds.

## Decision and evidence, 22 December

Adopt bounded expressions in plain chat. Keep the learned readers
experimental. Check the [native build and rollback](../../experiments/rust_executor/README.md#expressions).
The library matched the independent stack evaluator and CLI on
6,058 generated and adversarial inputs (including repeats and
3,041 rejections). Both implementations matched the gold labels
on 500 opened inputs. After a warm pass, five alternating passes
gave median direct calls including ctypes of 1.10 μs native and
4.75 μs Python. Boolean medians were 1.0 vs 2.2 and integer
medians 1.3 vs 6.0 μs. These [component times](../../experiments/results/expression_compare.json)
exclude chat, import and build. Only a locally qualified binary
is selected. A clean checkout can answer with Python.

### Whole replies

| System | SVAMP /1000 | Objects /250 | Arithmetic /250 | Boolean /250 | Right /1750 | Wrong | Unscored |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Default](../../experiments/results/expression_default.json) | 17 | 0 | 250 | 250 | 517 | 81 | 1152 |
| [Candidate](../../experiments/results/role_chat.json) | 17 | 171 | 250 | 250 | 688 | 83 | 979 |
| [Qwen 1.5B](../../experiments/results/long_reference.json) | 341 | 17 | 0 | 143 | 501 | 801 | 448 |
| Qwen last literal, diagnostic | 427 | 88 | 2 | 143 | 660 | 1073 | 17 |

The same offline chat saw each raw question after reset. No task
ID or choice of a specialist from the answer key. Default kept
every previous SVAMP and object reply. Neither run lost a correct
answer or changed a prior 16-script trace (11 passed). The candidate
adds three transfer readers, three [inventory readers](0088-counted-classes.md)
and a local dictionary. Neither learned route is selected in plain
chat. All 171 extra correct answers come from the opened object task.
Formal interpretation supplies 500 of 688. On the two language tasks
alone the candidate trails Qwen 188 to 358. No claim of general
superiority, including for this small reference.

The [reference](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/tree/989aa7980e4cf806f80c7fef2b1adb7bc71aa306)
used its native template on an RTX 5080 Laptop GPU. The arithmetic
warm-up failed strict decoding. Its text was not retained, so we
cannot separate reasoning from format on that example. Only 14
public completions hit the limit (11 SVAMP, three arithmetic).
Unscored includes missing or malformed final answers. Crediting
the last literal of completed replies can reward intermediate work.
Keep both readings. No reroll or prompt selection on the results.

After loading the modules, setup took 0.035 / 0.595 s for default
and candidate on one CPU thread. Median / p95 warm reply times in
ms were 7.973 / 8.454 and 10.014 / 10.512, including abstentions.
Total elapsed reply time divided by correct count was 15.744 /
15.205 ms. For the same 35 individual requests, median times
were 7.944 / 9.963 / 340.824 ms for default, candidate and Qwen
respectively. Just five of these got a correct single reply from
all three, all Boolean. Medians there were 0.020 / 0.020 / 49.582 ms.
Qwen loaded in 5.105 s. CPU and GPU are different budgets. The
repeated GPU sample is separate from batched accuracy. One local
run cannot establish stable latency across systems.

### Who gained what?

Train six 27,960-parameter readers from 1,400 transfers, 650
questions and 950 other examples. Ten epochs took about 52 s total
on CPU. Each 119,030-byte fit has an independent [hash and frozen
replay](../../experiments/results/transfer_roles.json). No full
training utterance repeats, though templates, magnitudes and some
feature vectors overlap. Giving the ledger human pointers solves
all 18 two-answer conversations. Forcing the first mention to give,
keeping all other labels, solves six.

| Reader | Both /18 | Correct /36 | Wrong | Unscored | Both after interruption /9 | Incorrect events | Unsafe numbers /6 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Words 11 | 10 | 26 | 2 | 8 | 5 | 3 | 0 |
| Words 23 | 9 | 24 | 1 | 11 | 5 | 4 | 0 |
| Words 47 | 5 | 17 | 3 | 16 | 2 | 3 | 1 |
| Agreement in chat | 4 | 11 | 0 | 25 | 2 | 1 | 0 |
| Default chat | 0 | 0 | 0 | 36 | 0 | 0 | 0 |
| [Qwen](../../experiments/results/transfer_reference.json) | 1 | 5 | 26 | 5 | 0 | — | 5 |

All three shape controls scored zero complete pairs. Renaming
the people changed no script outcomes. The routed candidate
kept one wrong provisional event, picking “individual” as the
unit of “57 individual laces”. It produced no explicit Unknown
on the six controls. A nonnumeric reply alone does not demonstrate
understanding. Across all 99 turns the candidate median / p95
was 1.391 / 2.018 ms versus Qwen's 100.832 / 439.382 ms. Qwen
had the task instruction and its own prior replies. Its last-literal
diagnostic got six questions right and one complete pair.

**Post-hoc falsification.** Replace just the requested unit in
each first question with “dollars”, including singular and plural
forms. All seven originally answered still got the old balance.
The other eleven remained unscored. A target person alone cannot
represent this distinction. Test an explicit question unit against
a matched identity control on fresh data. Do not add a phrase rule.

### Reproduce

Use the pinned [public inputs](0080-public-chat.md), Python 3.13,
Torch 2.13 CPU and existing checkpoints. Training writes only
to a new directory. Skip training when replaying frozen fits.
Use new file paths for measurements. Run reference commands
in a local CUDA environment (here Python 3.12, Torch 2.10,
Transformers 5.2) with the pinned model already cached.

```powershell
python experiments/expression_compare.py
python experiments/train_transfer_roles.py
python experiments/transfer_role_trial.py --check
python experiments/role_chat.py --out experiments/rust_executor/target/default.json
python experiments/role_chat.py --candidate --out experiments/rust_executor/target/pilot.json
python experiments/transfer_unit_probe.py
python -m experiments.long_reference --out experiments/rust_executor/target/reference.json
python -m experiments.long_reference --dialogues --out experiments/rust_executor/target/exchanges.json
python -m unittest tests.test_role_chat
```

Candidate replay also needs the ADR 0088 assets. Use a new
`--out` instead of `--check` to evaluate newly trained nonidentical
weights. Keep historical hashes and files unchanged.
