# 0125. Preserve conflicting interpretations, test the cost of a missing container

Reject both proposed changes for default Chat. A change can help
some requests while quietly accepting a denied statement.
This [registered replay](../../experiments/owner_replay/PARTIAL.md)
uses only the two **previously opened** judgment writers. The
independent item trial stays outside this experiment.

## Two choices about memory

If the learned role is absent or points at the counted noun,
allow an observation without a container. A split vote always
abstains. Independently, when two observations share a key, try
retaining both and requiring exactly one match. Keep the same
speaker gate, role readers, judgment dictionary, questions and
authority policy. Use literal words without a new phrase rule.

| Variant | Earlier judgments right / wrong / unscored | Earlier openings right / wrong / unscored |
|---|---:|---:|
| Previous joint reader | 88 / 12 / 28 | 22 / 6 / 100 |
| Frozen item reader | 80 / 12 / 36 | 12 / 4 / 112 |
| Optional container | 84 / 12 / 32 | 26 / 6 / 96 |
| Retain alternatives | 80 / 12 / 36 | 8 / 0 / 120 |
| Both | 84 / 12 / 32 | 22 / 2 / 104 |

Combining both beat the predicted gain of eight on the second
writer. Although total wrong fell by two, it added two new errors,
gained 14 right and lost four. All four prior errors and four
prior hits became abstentions on story 6. The same key for two
facts had made the earlier reader give the first figure for both.
The ceiling remains low. The speaker gate rejected 16 of 32
openings and five more had a split container vote. Only 11 were
stored. Four proposals entered as assertions, two after rejection.
A newly asserted proposal can corrupt memory even when the
number of unauthorized edits to existing records is zero.

## Why the replacement failed

On “Pavel denied that Tara's lufel holds 25 pins.” the combined
reader acknowledged 25 as a current count and stored it beside
the earlier 12. An abstention on the next turn concealed that
mistake. The original item reader had declined the denial.
Both completed 11/16 scripts. Both retained the 1,750 public
outputs. Neither aggregate checks for this new error.

The [report](../../experiments/results/partial_roles.json) includes
the changed replies and memory. Reproduce with
`python -B -m experiments.owner_replay.partial_roles` after the
[balanced reader setup](0122-balanced-items.md). The four item
conditions matched Python on all replies and traces over 1,024
sessions. The earlier annotations call either a container or
a counted item the head, so the generic source alignment fields
on these older tests cannot certify both noun roles. Inspect the
gate counts and actual statements before interpreting a gain.

Next, learn whether an observation is asserted, reported, denied
or hypothetical independently of its argument structure. Test a
speaker change with the words and amount held constant. A
permitted empty role should have training evidence and ambiguity
tests before it can authorize retrieval.
