# 0080 — What does fast chat actually solve?

## Registered before running any chat on these tasks

Run two existing offline configurations against the full
[SVAMP](https://github.com/arkilpatel/SVAMP) file and three complete
[BIG-Bench Hard](https://github.com/suzgunmirac/BIG-Bench-Hard) files.
The four data files have been located, hashed and counted. Preserve
the reserved GSM8K test set. Do not use these results for training.

SVAMP tests short word problems (1,000). Use body and question,
separated by a space. Use the original input of each BBH item for
object counting, multistep arithmetic and Boolean expressions
(250 each). No rephrasing, demonstrations, clarification or answer
choices. No network or Ollama. One independent turn at a time.
Benchmark default chat and the optional participant stack with the
same checkpoints in each run. No trace or comparison mode. A separate
reference is the already cached Qwen2.5-0.5B-Instruct, with a format
instruction, greedy decoding, at most 16 tokens, batch one on GPU.
It supplies no input to Corollary. No tuning for any model.

Score numerical equality and Boolean equality. Accept a bare final
answer or the final value in Corollary's existing result templates,
never the last number in a clarification, formula or echoed question.
A correct number does not verify units, rationale or provenance.
Count every unsupported item as a miss and separate unscored replies
from wrong parseable answers. Report a constant and a last-input-number
control. Positive controls check that correct answers can be scored.
Keep source text and model replies outside version control.

Report setup separately and measure elapsed time to an entire reply
after warm-up, including tokenization and decoding. Use a new session
or reset between prompts while reusing read-only models. Exclude reset,
scoring and file I/O. Report p50 and p95 and the latency of correct
answers separately. Include total time per success. An instant refusal
cannot establish an efficiency advantage. CPU and GPU inference have
different costs. The test measures these implementations here.
These are selected zero-shot tasks, not official leaderboard results.
Public data may overlap pretraining or previous material.

Predict less than 5% overall numeric/Boolean accuracy for each
Corollary configuration, no net improvement from participants, and
a majority of replies without a scorable answer. Predict at least
one correct SVAMP result for default chat. Expect its median reply
under 20 ms and lower than the small generative model's. Expect
Qwen to outscore both systems overall. No replacement, retirement,
language migration or release gate follows from the result.

## Diagnostic registered after the initial chat runs

The first SVAMP measurement returned 17 correct in default chat.
Before comparing the systems, narrow the result decoder to exclude
multi-answer text, record paired statuses and per-turn microseconds,
and check for any changed answer digest. Use only bare results for
the separately instructed Qwen reference. Expect unchanged scores.

Separate language errors from missing operations. Enumerate every
legal product and product divided by a third distinct mention in
the current single-turn quantity reader after parsing. Compare
the numeric ceiling with the same literals allowing addition,
ordered subtraction and division as well. Predict fewer than
30% reachable with existing programs, more than 60% with this
extension. Gold numbers are used to measure reachability only.
Count accidental matches. This upper bound concerns one reader,
not all of Corollary.

## Follow-up registered after seeing Qwen's short responses

The 16-token limit truncated 823 of 1,000 SVAMP answers. On the
fixed sample of rows 0, 10, …, 990, repeat with the same prompt,
greedy batch one, 160 tokens. Keep the strict score. Separately,
as a format diagnostic only, count the last numerical literal in
completed replies. This can credit copied or intermediate numbers.
Predict fewer than 40 truncated replies, fewer than ten strict
successes and more last-number hits than strict successes. Retain
the original run and exclude this diagnostic from any speed claim.

## Results on 2026-12-22

All 1,750 independent user turns were attempted in each configuration.
The controls always output 1 or True, or copy the last literal.
The first number in every column counts correct final answers.

| Task | [Default](../../experiments/results/public_default.json) | [Participants](../../experiments/results/public_participants.json) | [Qwen](../../experiments/results/public_qwen.json) | Constant | Last literal |
|---|---:|---:|---:|---:|---:|
| SVAMP / 1,000 | 17 | 16 | 29 | 76 | 20 |
| Object counting / 250 | 0 | 0 | 45 | 0 | 0 |
| Multistep arithmetic / 250 | 0 | 0 | 2 | 0 | 0 |
| Boolean expressions / 250 | 0 | 0 | 136 | 135 | 134 |
| All / 1,750 | 17 | 16 | 212 | 211 | 154 |
| Wrong, parseable | 81 | 70 | 708 | | |
| Unscored | 1,652 | 1,664 | 830 | | |

The registered whole-chat predictions held, including the direction
of the comparison against Qwen. The constant control beat both chat
modes and trailed Qwen by just one. A sum across this mix is a poor
guide to capability. Neither offline chat mode produced a scorable
result on any of the 750 BBH items. The repeated Corollary runs
matched all eight initial answer digests after scoring was tightened.
The files store per-turn `c`, `w` or `u`, rounded microseconds and a digest
of the replies with decisions. Source order identifies each question.

| Warm reply time across all tasks | Default | Participants | Qwen |
|---|---:|---:|---:|
| Setup after importing Torch, seconds | 0.13 | 0.54 | 3.51 |
| Median, ms | 7.92 | 8.09 | 94.86 |
| p95, ms | 8.33 | 14.33 | 311.79 |
| Median on own correct replies, ms | 8.00 | 13.95 | 41.26 |
| Sum of all reply times per correct result, ms | 474 | 839 | 1,416 |

Of 16 successes shared by Corollary modes, median time went from
7.99 to 13.95 ms. The extra modules lost one success and yielded
11 fewer wrong answers overall. There were zero correct items in
common with Qwen. This prevents a matched speed comparison. On
SVAMP alone, medians for all replies were 8.00, 13.77 and 300.41 ms.
Corollary used a Core Ultra 9 275HX with Torch set to one thread,
Qwen a GeForce RTX 5080 Laptop GPU. These are individual observations
on fixed systems. They exclude process startup, session reset and
scoring. Total measured reply times were about 8, 13 and 300 seconds.

The warm-up walking problem scored correctly in both Corollary modes
and failed in Qwen. Qwen received a short-answer instruction. One
counting answer and 823 SVAMP outputs ran out of tokens. In the
[longer check](../../experiments/results/public_format.json) 48/100
still hit the cap, **missing** the prediction of fewer than 40.
Two strict answers were right, the same count as for these rows
before. Taking the last literal from completed replies gave 22
hits. Both remaining format predictions held. Treat that 22 as
evidence of sensitivity to scoring, never a corrected test score.

The [reachability check](../../experiments/public_reach.py)
met both predictions. The [specialist](../../experiments/quantity_reader.py)
can produce a product, possibly divided by a third mention. All
1,000 examples supplied at least two parsed numbers. The correct
value was among the possible programs in just 99. Adding pairwise
sum, ordered difference and ratio brought that to 798. That is
699 extra possible matches, including coincidences. A reader must
still select the operation, arguments, reference and units.
Prioritize this experiment before runtime optimization.

## Reproduce

Use the [v0.27 files](../CHECKPOINTS-v0.27.0.md) for default and
the [development dependencies](0078-speaker-listener.md#reproduce)
for the optional stack. These measurements predate publication of
the participant weights. The separate GPU reference expects cached
[Qwen2.5-0.5B-Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/7ae557604adf67be50417f59c2c2f167def9a775)
in the standard Hugging Face cache. See the model hashes and Python,
Torch and Transformers versions in the respective result files.
Only the fetch step needs network access. Add `--output` with a fresh
path for new measurements. The final command compares committed runs.

```powershell
python -m experiments.public_chat --fetch
python -m experiments.public_chat --mode default
python -m experiments.public_chat --mode participants
python -m experiments.public_chat --mode qwen
python -m experiments.public_chat --mode format
python experiments/public_reach.py
```

These are selected [SVAMP](https://aclanthology.org/2021.naacl-main.168/)
and [BBH](https://arxiv.org/abs/2210.09261) tasks with our own
answer protocol. Future rounds should include a longer, validated
final-answer format, questions without numeric outputs and a
separate multi-turn retention set. Keep a sealed test for promotion.
