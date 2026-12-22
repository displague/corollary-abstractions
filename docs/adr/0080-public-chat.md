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
