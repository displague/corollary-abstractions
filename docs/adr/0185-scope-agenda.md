# 0185. Which interpretation should the verifier check first?

## Registration before requesting new examples

Use [the frozen readers](0183-source-scope.md) to order the same
three competing plans. Keep first alone, second alone and both
live. Each plan identifies both reports in the history, the scope
premises still needed and the reason to ask if they conflict. Keep
"neither" and unknowns in the [actual frontier](0182-report-frontier.md)
even though this narrow retrieval metric excludes them.

Compare fixed order (first, second, both), a cheap structure control
(shorter record first by token count, then longer, then both), the
three-seed neural and linear means, and a shuffled mean. Tie break
in fixed order. No questions, facts or exclusions may follow from
ranking. A separate verifier must provide checked citations. A
failure to find evidence is distinct from a verified contradiction.
A resumable search has separate proposal and check caps. Refuse
unrelated or incomplete evidence. Never infer the remaining plan
just because the others are unsupported. Compare one check to
reconsideration up to three under the same proposal cap.

After freezing the ranking code, request twelve independently
written minimal contrasts. For six, reverse roles or scope within
one or both records without changing the multiset of alphabetic
words per record. For six, change only digits, such as a pair of
revision numbers. Require different correct readings across the
two versions. Ask for first-only, second-only and both-live cases.
Have another session label the 24 cases without keys. Report
disagreements. Compare full-pair success, top-one and top-two
retrieval, mean rank and the cost of constructing the agendas.
Test original and exchanged records separately. Score the first
key and give sensitivity to the second. Keep the old 24 cases as
an open control.

Expect all unchanged feature multisets to yield the same scores
within 1e-8 even where the answer changes. Predict zero complete
top-one contrast pairs from the neural mean, and at least one
missing target at depth two. Retaining all three will necessarily
cover every in-scope key. That is a vacuous upper bound. Rank
coverage simulates access to a perfect external checker. Grade
only after producing the ordered proposals. Never treat this as
selection accuracy after verification. Use separately supplied
typed evidence and mutations to exercise real decisions, including
disagreement with the ranker and honest suspension. Test that
ordered source spans preserve the distinctions for a successor
without pretending that a different string proves understanding.
No new fit or phrase rules.

## Result

**All 12 reversals were invisible to both learned scorers.** The
[24 records](../../experiments/report_priority/input.tsv) contain
six role contrasts and six digit contrasts. The first example
switches the van allocation by swapping who has priority. Another
changes a higher revision from 7 to 3 against a 5. Neither change
moves a single probability. Ordered tokens with source spans
retain every distinction. This is an information loss before
selection. A more expensive search over the same features cannot
supply the missing evidence.

| Ranker | First / 24 | First two / 24 | Mean rank | Pairs at 1 / 12 | Pairs at 2 / 12 |
|---|---:|---:|---:|---:|---:|
| Fixed | 7 | 17 | 2.000 | 0 | 5 |
| Shorter first | 6 | 17 | 2.042 | 0 | 5 |
| Neural | 7 | 15 | 2.083 | 0 | 3 |
| Linear | 5 | 12 | 2.292 | 0 | 0 |
| Shuffled | 7 | 13 | 2.167 | 0 | 1 |

First counts a hit when the first proposed plan is the key.
First two counts it anywhere in the top two. Complete pairs
require both versions. The [independent grader](../../experiments/rust_executor/tests/priority_receipts.rs)
also checked exchanged positions. Only fixed changed any counts,
to 10 and 17 with mean rank 1.875. It still got zero pairs on
the first try. All methods kept all three choices. A perfect
checker could always find the answer at depth three by design.
These are **retrieval ceilings**, with no claim that a checker
can read the records. Neural probabilities had maximum absolute
difference 0 across the contrasts, as did linear and shuffled.
No floating-point tie reversal occurred.

The [author](../../experiments/report_priority/author.txt)
and [second reading](../../experiments/report_priority/second.txt)
agreed on 24/24 labels. The second flagged lines 4, 7, 12, 16,
18, 19 and 24 as ambiguous. These are all seven C cases. We
retained them as conflicts, with neither answer selected. Both
sessions were independent prompts in the same model family.
Every contrast changed the key. On the [previous 24](0183-source-scope.md),
neural hit 13 first and 18 by two. Linear hit 16 and 18. Shuffled
hit 11 and 19. The [grade table](../../experiments/report_priority/grades.tsv)
includes the other baselines and both presentations.

## Execution and controls

The [ranking client](../../experiments/rust_executor/examples/scope_plans.rs)
and [library](../../experiments/rust_executor/src/agenda.rs) froze
at `d6d0e09` before commissioning the new inputs. The client
accepts the checkpoint directory and unlabelled record pairs only.
It uses the three frozen seeds of each kind. A and B refer to
record positions. Exact ties preserve fixed order. An abstaining
encoder leaves all three plans unscored. The shorter control
counts alphanumeric tokens. Each plan retains both source
addresses even when probabilities coincide.

The [external client tests](../../experiments/rust_executor/tests/agenda.rs)
supply typed evidence from one immutable authority snapshot. A
lookup requests up to two certificates, each checked individually.
Plan offers, joint lookup attempts and downstream nodes have
separate cumulative limits. Verified premises survive resumption.
A proposal contradicted by checked evidence costs no further
offer. Evidence can refute the favored plan and support another.
A missing premise can receive a distinct new citation even after
all plans were attempted. Neither report live is a possible result.
An accepted determination transfers to the shared frontier, where
a clarification identifies the disputed assignment even at equal
totals and a later intervention changes the right owner's result.
No accepted facts are written here. After ranking was frozen,
a repeated invalid witness returned by multiple plans was made
ineligible for re-verification in the same snapshot. This change
affects lookup only. No priorities changed.

For a locked offline release build in `experiments/rust_executor`

```text
cargo build --release --locked --offline --example scope_plans
target/release/examples/scope_plans ../authority ../report_priority/input.tsv
target/release/examples/scope_plans ../authority ../authority/fresh-original.tsv
cargo test --release --locked --offline --test priority_receipts --test agenda
```

Compare stdout with [plans](../../experiments/report_priority/plans.tsv)
and [opened](../../experiments/report_priority/opened.tsv) respectively.
The replay test recomputes all rankings and compares learned scores
within 1e-8. Seven Windows process launches per panel matched the
saved bytes with line endings normalized. Across the 48 fresh
presentations the median within-run p50/p95 in microseconds was
0.2/0.2 fixed, 1.8/2.6 shorter, 6.2/9.4 neural, 4.9/6.0 linear and
5.8/7.0 shuffled. Median whole client time including checkpoint
loads, all five rankings and output was 11.314 ms, peak working
set 5.223 MiB. Opened inputs took 11.087 ms and 5.199 MiB.
Evidence acquisition, grading and chat are excluded.

All 205 Rust tests passed in 9.721 s including build. Preserve
`1c4090c` for rollback to the pre-agenda API. Withhold activation.
Next encode ordered source references and exact numbers. Separate
learning which fields to compare from performing a comparison
or checking that it actually governs.
