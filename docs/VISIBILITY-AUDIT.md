# What could the reader have decided?

Here “current” means the development snapshot at `01083c5`. The
subsequent [regression check](../experiments/check_corrections.py)
measures the A10 fix separately.

**The symbolic binder reached the limit on the current 96 definite
questions.** It got 88 right. Seven stopped before the binder and one
could never produce its intended answer through the shared checker.
Changing only the binder cannot improve that score on these examples.
These are development questions already used for repairs.

## Predictions before measurement

This is a retrospective diagnostic on the three existing, AI-authored
question sets. The earlier row outcomes and the suspected A29/A30 cue
collision were known when writing these working-tree predictions.
The audit measures a finite limit on this interface, with no fitting.

1. On the original A/B reader at `ebbe2d8`, A29 and A30 should reach the
   binder with identical cues. I expect each to have a legal exact answer
   but no single pointer decision to satisfy both. I expect the three CPU
   replays to reproduce the isolated wins by seeds 47 and 23.
2. On the current reader at `01083c5`, I expect the shared scanner to
   resolve the retraction before binding. I expect both intended readings
   to be possible together, even if the visible cues still coincide.
3. I expect at least one solvable question to stop in shared extraction
   and at least one to reach a binder with no legal route to the intended
   reading. A ceiling computed only on individually attainable examples
   would hide both losses. Keep every row, including unclear questions.
4. Substituting external names or factors while preserving the same legal
   solution must cost nothing. Two otherwise identical inputs requiring
   opposite pointers must cost one. Repeated mentions can provide several
   equally good pointers. An unreachable answer alone must never create a
   conflict. The best shared decision must cover every simultaneously
   compatible row, including when pairwise overlap is misleading.

Score a single independent turn per question, with no confirmation or
history. A match requires the exact intended output and input multipliers
and a successful calculation. A correct refusal on an unclear question
counts separately. Evaluate A/B and C on their respective historical
revisions and all three sets together on the current reader. Never pool
different versions into one decision problem.

## The same two prompts, two different limits

A29 and A30 start from tripled mass and doubled speed. One withdraws the
mass change and one the speed change. The intended kinetic energy factors
are 4 and 3, respectively.

| A29 / A30 | Original A/B reader | Current reader |
|---|---|---|
| Visible input | Identical 30 cues on both | Identical `F Q` on both |
| External names | Positions 6, 9 and 16 hold mass, speed and the withdrawn name | Position 1 holds the surviving name |
| Available decisions per row | 16 | 2 |
| Exact decisions for A29 | `[null, 9]` | `[1]` |
| Exact decisions for A30 | `[6, null]` | `[1]` |
| Best score for the pair | 1/2 | 2/2 |

**Predictions 1 and 2 held.** At `ebbe2d8` the original binder placed
its two pointers at operations 5 and 8. Seed 11 and the symbolic rule
always kept both changes. Seed 47 always kept speed, getting A29 right.
Seed 23 always kept mass, getting A30 right. Neither isolated win required
any response to the changed word. At `01083c5` the scanner already
resolves the retraction in [resolve_references](../experiments/natural_language.py).
All six policies pick the only remaining name and get both right. The
inputs look identical in both versions of this pair. Only the original
pair forces a conflict.

## Where the definite answers go

| Reader and sample | Definite | Stopped by scanner | Reached binder | No exact assignment | Individually possible | Lost to conflicts | Best together |
|---|---:|---:|---:|---:|---:|---:|---:|
| [A/B at ebbe2d8](../experiments/results/visibility_ab.json) | 64 | 26 | 38 | 8 | 30 | 4 | 26 |
| [C at 4bad50e](../experiments/results/visibility_c.json) | 32 | 9 | 23 | 8 | 15 | 0 | 15 |
| [A/B/C at 01083c5](../experiments/results/visibility_current.json) | 96 | 7 | 89 | 1 | 88 | 0 | 88 |

**Prediction 3 held in every snapshot.** Four of the original eight
repeated A/B cue groups forced a loss of one each. They were A17/A18,
A27/A28, A29/A30 and B23/B24. No repeated group forced a loss on frozen
C or current A/B/C. The current `F Q` group alone has 22 compatible rows.

The current scanner stops C13 and C25–C30. **A10 gets through.** It asks
whether increasing a rectangle's length by 20% while reducing its width
by 20% leaves the area unchanged. All six policies choose the right
pointers, `[1, 5]`. The final sentence, “If it doesn't, how far off is
it?”, contributes a `NOT` cue. `Question.reading` treats that as contrast
and rejects applying both multipliers. None of the nine assignments
works. In a follow-up check with just that final sentence removed, the
same symbolic links gave the intended 24/25. The saved score uses the
original question.

## Clarification and executed answers

| Sample | Unclear | Decline before binding | Decline on every assignment after extraction | Could depend on the policy | Joint maximum including declines |
|---|---:|---:|---:|---:|---:|
| Original A/B | 16 | 11 | 0 | 5 | 42/80 |
| Frozen C | 8 | 7 | 1 | 0 | 23/40 |
| Current A/B/C | 24 | 23 | 1 | 0 | 112/120 |

C37 supplies one factor for two changed inputs. Null and both available
pointers lead to a clarification. All 24 current declines were therefore
forced. This sample cannot test the binder's discretion on unclear input.

Each cell below lists **correct direct answers / wrong direct answers /
missed definite questions / correctly declined unclear questions**. Wrong
direct answers include guesses on unclear questions. There were no
confirmations, retries or conversations in this comparison.

| Policy | Original A/B | Frozen C | Current A/B/C |
|---|---:|---:|---:|
| Nearest | 15 / 16 / 38 / 11 | 13 / 5 / 14 / 8 | 73 / 2 / 21 / 24 |
| Local order | 18 / 16 / 35 / 11 | 10 / 5 / 17 / 8 | 72 / 1 / 23 / 24 |
| Symbolic | 23 / 10 / 33 / 14 | 15 / 7 / 10 / 8 | 88 / 0 / 8 / 24 |
| Tiny 11 | 20 / 14 / 33 / 13 | 13 / 5 / 14 / 8 | 81 / 0 / 15 / 24 |
| Tiny 23 | 19 / 13 / 35 / 13 | 13 / 5 / 14 / 8 | 77 / 0 / 19 / 24 |
| Tiny 47 | 21 / 14 / 34 / 11 | 12 / 4 / 16 / 8 | 77 / 0 / 19 / 24 |

The symbolic binder also reached the ceiling on frozen C for **correct
answers**. Seven wrong direct answers still mattered. Maximizing matches
places no cost on answering incorrectly instead of declining.

## How to check the bound

The [audit](../experiments/visibility_audit.py) uses the exact ordered
cue tuple. Its token IDs are one-to-one within each version. The binder
sees no side tables, earlier turns, output name, formula or answer key.
In the reports, indices start at zero. Each operation in token order can
point to any `Q` position or to null. For each joint choice the audit
calls that revision's `Question.reading` and `calculate`. It counts an
unclear row as satisfied only if the reader declines. Every definite
reference plan was separately executable.

Within a group each row votes once for **every** decision that satisfies
it. The highest vote count is attainable by one shared choice. Sum these
maxima across groups and add forced correct declines before binding.
A row with no solution cannot cause a conflict. The loss to conflict is
the difference between the individually attainable count and the maximum
shared count. Recompute the joint maximum over all labels because
separate maxima for definite and unclear rows may demand different
decisions. This is an in-sample upper bound for any deterministic mapping
of these cues, with the rest of the pipeline fixed. It assumes access to
the labels to find the best mapping. It measures neither generalization
nor what a particular network could learn.

**Prediction 4 held in the [construction tests](../tests/test_visibility_audit.py).**
A shared choice survives different names and multipliers. Opposite
required pointers force one loss. A repeated name allows multiple legal
solutions. Three pairwise overlaps with no common choice score two.
A missing amount forces every choice to decline. An impossible row
changes the denominator without adding a conflict.

Each report contains the original wording, intended plan, external
name and factor maps, formula inputs and types, all satisfying choices,
individual policy decisions, rejection stages and executed results.
`repeated` gives one maximizing decision per repeated group. Ties use
the first maximizer encountered in row and enumeration order. Rows
stopped by extraction never reached a policy.

## Reproduce without training

Use the [nine release assets and two historical worktrees](CHECKPOINTS-v0.26.0.md)
with the names and paths given there. Run at the audited revision with
this diagnostic present, using CPU PyTorch. Each command runs in its own
process so imports cannot mix versions.

```powershell
python -B experiments/visibility_audit.py ab --source .worktrees/replay-ab
python -B experiments/visibility_audit.py c --source .worktrees/replay-c
git worktree add --detach .worktrees/replay-current 01083c5
python -B experiments/visibility_audit.py current --source .worktrees/replay-current
python -B experiments/check_corrections.py
python -B -m unittest tests.test_visibility_audit
```

Use `--assets PATH` for an alternate checkpoint directory. The default
checks the saved report. `--write` creates a missing report. The audit
checks release file hashes and never trains missing weights. It rebuilds
the synthetic inputs used for overlap and replay. The historical runs
matched all 80 and 40 recorded rows per policy, including their errors.
The current run reuses the three v2 weights and separately verified the
three legacy checkpoints against `scale_dialogue.json`, including the
synthetic counts and challenge statistics. The older role-and-pointer
reader has a different decision space and contributes no rows to these
bounds. Seeds 23 and 47 are release rebuilds for all three readers.
