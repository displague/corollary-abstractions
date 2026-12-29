# 0225. Move the scaling laws into the Rust session

Status: registered 2026-12-29, before code. First conversion under the
rule that skills live in the runtime.

## Why

"If mass doubles and volume triples, what happens to density?" is answered
from the formula corpus, but only by Python behind plain chat. Neither API
can answer it. On 120 keyed questions by independent authors
(`natural_a.json`, `natural_b.json`, `natural_c.json`) the best Python
reader gets 38 right and 17 wrong. The rest it leaves.

## What will be built

- `laws.tsv`, exported from the corpus by `scripts/export_laws.py`. The
  gate fails if the corpus and the file disagree.
- `scaling.rs`. It finds quantities, exact changes, and what is held
  fixed. The formula itself decides which quantity is the input and which
  is the result. Anything vague, contrastive or left over is refused.
- No neural reader. Follow-up edits stay in Python for now, and chat keeps
  that reader informed so that they still work.

## Predictions

1. At least 38 of 120 right, matching Python, with at most 3 wrong.
2. None of the 24 unclear questions gets a number.
3. Fewer than 8 of the 48 questions that retract or replace a change are
   answered, because those are refused by design.
4. No answer on the session gate changes.

## Rule for installing

At least as many right as Python, at most 3 wrong, none on unclear
questions, and a new author's questions show no more than one wrong.
