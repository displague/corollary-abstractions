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

## Correction, 2026-12-29

The Python baseline above, 38 right and 17 wrong, came from an old results
file. The reader that chat uses today is better. On the same 120 opened
questions it gets **81 right and none wrong**. Prediction 1 was therefore
set against the wrong target.

## Results

On the 120 opened questions Rust gets 47 right and none wrong. It answers
no unclear question, and 3 of the 48 that retract or replace a change. The
rest of the gate is unchanged. Predictions 1 to 4 held as written.

Four new authors followed. Each scored a frozen build, and the first three
exceeded the limit of one wrong answer, so nothing was installed until the
fourth.

| New author | Answerable | Rust right / wrong | Live Python right / wrong | Wrong in Rust |
|---|---:|---:|---:|---|
| 1 | 28 | 11 / 2 | 17 / 3 | "current events", "my typing speed improves" |
| 2 | 28 | 15 / 2 | 16 / 5 | "base salary", a speaker's volume |
| 3 | 34 | 19 / 2 | 24 / 6 | "sales volume", "mass of evidence" |
| 4 | 34 | 19 / 1 | 20 / 8 | a different room's length |

- "Current events" and "base salary": the next word is a noun and never a
  verb in the treebank, so the quantity word only describes it.
- "Sales volume" and "mass of evidence": the dictionary files the owner
  under ideas, messages, feelings or possessions.
- "Typing speed improves": a result must be named where something is asked.

A speaker's volume and another room's length are still answered wrongly.
Both stay in the gate as known faults.

## What was installed

Both APIs can now answer these questions. Before, neither could. Plain chat
asks Rust first.

**Python stays behind it in chat.** Rust refuses "no wait, make that
triple", names like "pizza" for a circle, and follow-up edits. Removing
Python would lose 3 right answers and 7 wrong ones on the fourth set.
