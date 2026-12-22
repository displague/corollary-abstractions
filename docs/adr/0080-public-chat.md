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
