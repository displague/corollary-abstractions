# Does a new question interfere with the previous plan?

## Predictions before scoring

1. Each GRU seed and each order-blind seed will propose at least one
   change on an unrelated, complete question. The symbolic editor will
   propose fewer changes than any neural reader.
2. Among questions fitting the reader, the share triggering a GRU
   proposal will be higher for those with both a rate and a duration cue
   than for the remaining questions, for each seed.
3. At least half of the GSM8K training questions will exceed the model's
   48-token limit. Ignoring this limit could make abstentions look safer
   than they are.

## Fixed controls

Use only the pinned GSM8K main training question column, verified by size,
digest and row count. Count rate and duration cues using
[the coverage patterns](../experiments/word_problem_coverage.py).
Count the whole source and the cue subset before filtering. Exclude empty
or over-limit inputs for every reader. Count tokens with the model's
[own tokenizer](../experiments/rate_grammar.py), including punctuation.
Never truncate a question.

Use the frozen [rate grammar](DESIGN-rate-grammar.md) checkpoints for
both architectures and all three seeds. Start each question from the
same hypothetical 60-day walk, currently 20 miles a day after a change
from 13. For rules, count a proposal when the symbolic reader changes its
history in an isolated copy. For models, count any decoded program.
Also report how often each method produces a different valid schedule.
This tests readers directly, outside the chat router or any confirmation
step. No answer or correctness labels are used.

Standalone questions have no connection to this particular plan by
construction. Proposals are a proxy for unintended edits. They are not
confirmed errors. A reader that never edits would score zero here while
missing every requested change. Interpret alongside positive controls.

## Results on the frozen readers

Of 7,473 prompts, 3,766 fit and 3,707 exceeded the limit. None were
empty. Of the 870 rate-and-duration matches, 384 fit and 486 exceeded
the limit. Every proposal produced a valid schedule different from the
starting schedule in this isolated test.

| Reader | Proposals on all 3,766 | On 384 cue matches | On 3,382 others |
| --- | ---: | ---: | ---: |
| Symbolic | 0 | 0 | 0 |
| GRU 11 | 467 | 39 | 428 |
| GRU 23 | 394 | 23 | 371 |
| GRU 47 | 1,090 | 88 | 1,002 |
| Order-blind 11 | 198 | 9 | 189 |
| Order-blind 23 | 209 | 11 | 198 |
| Order-blind 47 | 239 | 18 | 221 |

1. **Confirmed.** Every neural reader proposed more edits than the
   symbolic editor. The designated GRU preview seed proposed changes on
   12.4% of eligible questions. The three GRU results span 10.5–28.9%.
2. **Refuted.** All GRUs proposed changes less often on the cue matches.
   For seed 11 the rates were 10.2% versus 12.7%, for seed 23 they were
   6.0% versus 11.0%, and for seed 47 they were 22.9% versus 29.6%.
   Rate and duration keywords alone would miss most proposals.
3. **Refuted.** 49.6% exceeded the limit, just under half. The experiment
   gives no evidence about how to handle those longer questions.

A reader can identify an edit's target yet fail to recognize that a new
question starts a different problem. Retain the preview boundary. Test
topic changes and genuine follow-ups together before allowing any reader
to apply an edit automatically. No questions were used for training here.

## Reproduction

With PyTorch, PyArrow, the six frozen checkpoints and pinned GSM8K main
training file installed, run from the repository root.

```text
python experiments/rate_intrusion.py --check
python -m unittest discover -s tests -p test_rate_intrusion.py
```

The first command reproduces the [aggregate report](../experiments/results/rate_intrusion.json).
Use `--weights PATH` for another checkpoint directory or `--write` to
refresh the report. Scoring took 14.80 seconds locally including imports
and verification. No raw examples or per-question predictions are stored.
