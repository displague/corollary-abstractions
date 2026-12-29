# 0221. What became of the Python experiments, and py2many

Status: audit, 2026-12-29. Nothing was deleted or installed.

## Question

Which of the 586 files in `experiments/*.py` does the shared Rust session
replace, which were tested and turned down, which were never tried, and
would [py2many](https://github.com/py2many/py2many) move them faster?

## Result

[One row per file](../experiment-ledger.tsv), written by
[experiment_ledger.py](../../scripts/experiment_ledger.py).

| Verdict | Files | Lines | Meaning |
|---|---:|---:|---|
| session | 4 | 410 | The shared session does this itself |
| live | 59 | 9,727 | Python chat can use it, and the session has no replacement |
| offline | 255 | 36,071 | Rust runs or checks the family, but only in experiments |
| rejected | 33 | 3,735 | A tested reader or its trial, kept out of chat, no Rust |
| study | 156 | 25,578 | Trains or tests a live family's readers |
| untried | 3 | 412 | Never tried in chat |
| early | 31 | 10,836 | Tiny-model research from before the chat |
| tool | 45 | 7,965 | Measurement and release tooling |

- **Only exact expressions are fully in the session.** Later session
  skills (totals, groups, conversions) were written new in Rust. They are
  not ports of these files.
- **`offline` describes the family, not each file.** Rust runs or checks
  that family's readers, but only experiments call that code.
- **Plain chat loaded 37 of these files** while answering 49 lines. The
  options loaded 14 more. Another 11 are imported for cases not reached.
- **No file is certified for retirement.** 59 are imported by no Python
  file, but the docs name 52 of those. The other seven are `profile_wlp`,
  `quantize`, `realsyn`, `run_all`, `syngen`, `train_gen` and
  `train_pgen`.

## What blocks retirement

1. Chat falls back to the older engine when Rust refuses. The live
   files stay until the session covers or deliberately drops each skill.
2. Published results are reproduced by running the rest.

The older word-problem readers are the weakest live part. On SVAMP,
where the session answers nothing, they add 7 right and 24 wrong.

## py2many 0.9

Run locally in a throwaway environment, without its optional LLM mode.

| Test | Result |
|---|---|
| All 586 files | 34 translate without an error |
| Those 34 | 0 compile |
| 191 sampled self-contained functions of 347 | 1 compiles |
| Self-contained functions with full type hints, 50 | 1 compiles |

A hand-written control function compiles, so the harness works. 346 files
use PyTorch, which it does not cover. It also maps Python's unlimited
integers to 32 bits, which would silently break exact arithmetic.

**Not a faster path here.** Most readers were turned down for wrong
answers. A perfect translation would keep those answers.

## Never tried

Most `offline` readers were judged in the older chat. Only some were also
tried beside the session ([0217](0217-everyday-report-forms.md),
[0219](0219-questions-by-elimination.md)), and those failed.

One family was never tried in chat at all: [search by meaning](0081-dictionary-search.md). A small frozen
encoder put the right reference entry first for 15 of 24 reworded
questions, against 6 for word matching. It got 5 of 24 on who did what
to whom, so it can suggest a question but must not decide the answer.

That fits the limit found in [0220](0220-remember-through-questions.md):
the session holds the amounts but cannot read the question. It could
list the questions it is able to answer, and the encoder pick the
closest or none. [0222](0222-questions-by-meaning.md) has since tried
this. It failed, so the ledger now lists the family as rejected.

## Checks

- Loaded files were recorded by exact module name from Python's import
  trace, with the reader weights present.
- 24 random rows were read against their docstrings and the records that name them. One is
  loose: `noun_projection` has no Rust of its own, only its family does.
- Drafts had three errors, now fixed: training files marked as rejected,
  deferred readers marked as having Rust, and PyTorch's `quantize`
  counted as ours. Family and verdict are still judgments.

```powershell
python scripts/experiment_ledger.py
python scripts/experiment_ledger.py --check
```

Run the first again after editing docs, since it records which files
they name.
