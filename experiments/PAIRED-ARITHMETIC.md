# Can a vote recover more answered questions without hiding omissions?

## Protocol before inference

Freeze the [strict source fits](../docs/adr/0107-english-sources.md)
and use all three seeds (11, 23 and 47). Previous unanimous linked
proposals gave 65/1,000 in Chat. Requiring equal votes rejected many
questions. Individual fits got 191–192 on their own. Compare a mean
of the three probability distributions over executable programs.
Use a single raw string, no task labels, no supplied sentence
boundary, and the existing masked numeric addresses. No training.
The [source screen](ROLE-SOURCES.md) excluded ASDiv-A and filtered
overlaps. SVAMP is open development data. Shared ancestry and
paraphrases can survive that screen.

Each fit normalizes over all distinct legal operand pairs with
exact integer execution plus its learned MISSING action. Take
the highest mean probability over **programs**, without combining
programs that happen to give the same number. A tie or a winning
MISSING gives no proposal to Chat. Record an explicit MISSING
separately from a failed parse in the component test. The caller
can use the proposal only at the offline fallback and only after
the earlier count reader declines. It writes no facts.

- **words**, the selected experiment, uses linked fits. Require a
  nonnegative result as an explicit hypothesis about counts.
- **signed** keeps the same fits and permits negative differences.
- **masked** uses the three matched context fits with the same
  nonnegative constraint as words. They hide the estimated final
  sentence's words and links. Length and numeric positions remain
  visible. An early sentence boundary can hide part of the facts.
- **difference** subtracts the smaller of the first two amounts
  from the larger. It uses the same parser and no model.

The [earlier count test](../docs/adr/0091-requested-program.md)
showed a strong gain even when the question was hidden. Predict
more public correct answers with words than signed, an increase
in wrong numbers over using the count reader alone, and at least
one false number on each writer's unknowns. Predict that words
and difference will complete zero signed reversals, and signed
will complete fewer than half on every writer. Report any miss.
A better public total alone cannot justify deploying this fallback.

## Offline regression

Run from the repository root with the [strict roster](results/roles_third.json)
installed in `experiments/results/roles-third`. The isolated reader
uses CPU Torch and the Python executor. No public archives, external
model, Rust library, or network are needed for this regression.

```powershell
$env:OMP_NUM_THREADS = '1'
& ..\..\.venv\Scripts\python.exe -B experiments/paired_arithmetic.py
& ..\..\.venv\Scripts\python.exe -B -m unittest tests.test_paired_arithmetic
```

Use [the existing scorer](role_score.py) for the original, second
and vector role writers. Each writer supplied 40 pairs with 16
signed reversals and eight requests with missing information.
Score all 80 branches as individual calls. The scorer checks the
frozen inputs, captures predictions before reading the key, and
recomputes each proposed program independently. Keep aggregate
reports and decision digests. No prompts or generated replies.
These are regressions on previously opened independent writing,
separate from the complete conversation and public replays.

## Results on the three opened writers

[Retained scores](results/paired_arithmetic.json) list one run per
writer in original, second and vector order. Right includes correct
MISSING. A wrong MISSING on an answerable request counts against
the reader. No parse failures or ties occurred.

| Reader | Right /80 | Exact programs /72 | Pairs /40 | Signed reversals /16 | False numbers /8 unknowns |
|---|---|---|---|---|---|
| Words | 24, 23, 23 | 23, 22, 22 | 4, 5, 3 | 0, 0, 0 | 7, 7, 7 |
| Signed | 20, 22, 20 | 19, 21, 19 | 5, 5, 3 | 1, 0, 1 | 7, 7, 7 |
| Masked | 19, 16, 17 | 18, 16, 16 | 1, 1, 0 | 0, 0, 0 | 7, 8, 7 |
| Difference | 17, 20, 20 | 17, 20, 20 | 0, 0, 0 | 0, 0, 0 | 8, 8, 8 |

The omission and reversal predictions held. Words made 11, 3 and
13 MISSING decisions, only one justified per writer. It gave 46,
55 and 45 wrong numbers, respectively. Requiring a nonnegative
answer makes success on opposite signs impossible. Signed only
solved two reversals across all three writers. The nonnegative
reader's gain in individual answers came with one fewer complete
pair on the original writer. Keep the experiment out of plain Chat.

On one CPU thread the words panel took 1.62–1.65 ms at the median
after the first call per writer. This includes parsing, the three
forwards and integer execution. It excludes model loading, formatting
an explanation and ordinary Chat. Compare decision digests across
reruns independently of timing.
