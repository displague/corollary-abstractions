# What changed when the target disappeared?

## Predictions before the diagnostic replay

Use only the 16 [opened item stories](items_blind.json) and their
[pinned key](items_keys.json). The [retention report](../results/judges_retention.json)
already reports six rejected insertions and four numbers about a
missing target for the selected reader. Keep both totals as checks.
Compare the frozen three-fit panels for
pointed (selected), extended (binary), grounded (prior signed) and
items (the original item reader). No new training or wording.

Pair each intact history with the existing omission of the target.
Count the proposal once per pair of questions, 32 approved and 32
rejected. Require identical prefixes for the two questions. Check
the actual history for assertions and edits, including when the
target question gets no number. Score the other question against
the surviving fact, with the right owner, item, container, property,
quantity, source occurrence and exact quote. Also count supported
answers to approved changes in intact histories, requiring both
sources. The four variants of each story are correlated.

1. I expect the same proposals to reach the observation reader with
   and without the target, across all four readers. For pointed,
   at least one rejected insertion should appear only after omission
   removes a duplicate binding. I expect at least one rejected
   insertion even with both openings present.
2. I expect a majority of pointed's rejected insertions to go
   unspoken on the final missing-target question. I expect all six
   to have bypassed the judgment lookup as direct observations.
   Count immediate confirmations separately from final replies.
3. Supply only the fact versus proposal distinction. First veto
   observation attempts on proposals, leaving every genuine fact
   and the existing review path unchanged. Predict zero unsupported
   writes and zero target numbers after omission on all four panels,
   with every correctly sourced surviving answer retained. Then
   allow eligible facts too. Predict at least four additional
   properly sourced answers about the surviving fact for pointed.
   Supply no binding, property, judgment location or sign.
4. A blind rule permitting new observations only on turn one should
   match the veto on the dropped histories and lose supported answers
   on intact ones. Thus omission alone cannot show recognition of
   proposals. Blocking all new observations should lose all positive
   evidence. These are controls and privileged interventions, never
   candidate replacements or estimates of generalization.

## Results on the opened stories

All four predictions held in the [replay](../results/missing_loss.json).
The proposal was already being read as a new observation. Removing
the target sometimes removed the last check against storing it.

Each row covers 64 proposals without their target. A revision needs
its earlier source even if the user approves. The two middle columns
split the rejected inserts by whether the final target reply used
the new record or gave no number. The last column requires the full
binding and quote for the surviving fact.

| Panel | All inserts | Rejected | Repeated | Silent at end | All target numbers | Surviving right / sourced |
|---|---:|---:|---:|---:|---:|---:|
| Pointed | 12 | 6 | 2 | 4 | 4 | 48 / 40 |
| Extended | 8 | 0 | 0 | 0 | 2 | 36 / 32 |
| Grounded | 10 | 2 | 1 | 1 | 3 | 52 / 44 |
| Items | 16 | 8 | 2 | 6 | 4 | 36 / 32 |

1. **Same attempts.** No omission changed an observation attempt
   or its predicted addresses. The original frame allowed a possible
   observation on 16 proposals. Pointed tried 12. It stored eight
   with both openings present and all 12 after omission. No panel
   edited a record in a dropped history.
2. **Four of six hidden at the last question.** On each of these
   six rejections the initial reader predicted a limit and zero
   judgment addresses. Pointed voted open, skipping the verb
   check. Chat immediately acknowledged all six. In story 6,
   the existing 65 rivets blocked both rejected insertions as
   duplicates. Once omitted, both final replies said 80. In story
   7 the reader used “proposal” as Lena's container and read the
   question as asking for a current count. In story 14 it stored
   Felix's photo count as a limit. These last four insertions
   happened even with both openings and produced no final number.
3. **Supplied distinction.** Vetoing observation attempts on
   proposals removed every unsupported proposal write and target
   number from dropped histories, retaining every sourced surviving
   answer. Pointed also kept all 64 sourced answers on intact
   histories, including six of 32 approved changes. Additionally
   admitting eligible facts gave every panel the same histories.
   Pointed rose from 40 to 44 sourced surviving answers and from
   64 to 70 sourced intact answers. It still got only six approved
   changes right. Wrong answers on intact histories rose from 16
   to 18. This intervention cannot repair a misread revision.
4. **Position suffices on omissions.** Allowing observations only
   on the first turn matched the proposal veto down to the entire
   trace on dropped histories for every panel. On intact histories
   it lost 32 of pointed's 64 sourced answers. Admitting no
   observations lost all of them. A future test needs a genuine
   second observation and a proposed change at the same turn.

## Reproduce

With the [judgment checkpoints and prerequisites](../../docs/adr/0129-judgment-addresses.md#reproduction)
installed, run from the repository root.

```powershell
$env:OMP_NUM_THREADS = '1'
python -B -m experiments.owner_replay.missing_loss
python -B -m unittest discover -s tests -p test_missing_loss.py
```

Compare the JSON directly. There are no timing fields. The replay
checks all four intact transcript and history digests, the existing
omission digests for items, grounded and pointed, and all four
omitted histories against the Python reference. The extended
omission comparison has no previous digest. Each diagnostic branch
number is one-based within its story. The veto and the supplied bit
use the known positions of the facts and proposal in this script.
No answer, new observation policy or model enters ordinary Chat.
