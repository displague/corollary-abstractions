# 0122. Make the spelling of each noun independent of its role

Keep the weights for comparison. Do not switch the default reader.
The [earlier test](0121-counted.md) fell from 23 to zero correct
when only a modifier ended in “s”. In training we now flip a separate
fair coin for the ending of each generated modifier and item. This
changes a shape feature while preserving the token addresses and
vocabulary IDs. The experiment changes no real corpus words.

The [registration](../../experiments/owner_replay/BALANCE.md) chose
the project vote before seeing this writer. Each pair retained
the owner, container, count and property while changing the item
and the distance from the numeral. There were 32 distinct masked
sentences, 31 encoded inputs and no matches to EWT training under
either check. Six items preceded the number. One writer and an
independent annotator supplied the sentences and keys.

| Counted noun hits | Opened contrasts /32 | Earlier A /32 | Earlier B /32 | New /32 | Both new lines /16 | EWT dev /38 |
|---|---:|---:|---:|---:|---:|---:|
| Project with modifiers | 26 | 32 | 32 | 30 | 14 | 26 |
| Balanced project | 26 | 29 | 28 | 31 | 15 | 17 |
| With EWT and modifiers | 32 | 30 | 30 | 29 | 13 | 31 |
| Balanced with EWT | 30 | 30 | 26 | 31 | 15 | 30 |
| First eligible word after number | 28 | 9 | 12 | 11 | 0 | 32 |
| Second if unknown, else first | 30 | 32 | 14 | 23 | 7 | 25 |

Both balanced votes got 31/32 item and container combinations,
with one wrong item and no abstentions. The selected vote got
30/32 complete readings. Its three independent fits found 31,
31 and 30 items. In “Just 1 brass key lies in Otto's pouch” it
selected *lies*. It called five spotted fish in an aquarium a
limit. The joint vote got 29/32 complete readings. Adding EWT
helped development but did not cost a noun on the new writer.

Under all four assignments of endings, project got 20/23 and
joint 21/23. The 23 lines reduce to 18 encodings per condition.
A rule that always selected the second word after the numeral
got 23/23 on this slice by construction and just 13/32 on the
new writer. Equal totals across conditions do not establish
an invariant representation. Earlier writers and natural prose
lost hits. The new data do not justify replacing a reader.

## Reproduction and cost

Use the [previous sources and environment](0121-counted.md#cost-and-reproduction)
with the new [qualified native library](0123-reverse-states.md).
Run fits into empty directories and compare all file digests
against the [project](../../experiments/results/balanced_project.json)
and [joint](../../experiments/results/balanced_joint.json) ledgers.
The scorer requires the earlier panels and original results.

```powershell
python -B -m experiments.owner_replay.balanced_fit project experiments/results/balanced/project
python -B -m experiments.owner_replay.balanced_fit joint experiments/results/balanced/joint
python -B -m experiments.owner_replay.balanced_score
```

Three one-thread seeds each took a combined 15.38 and 18.56
CPU-worker wall seconds respectively, with both groups running
concurrently. Each of the six independent files reproduced byte
for byte, 270,696 bytes in total. Each contains 9,545 parameters.
The [report](../../experiments/results/balanced_score.json) stores
only the new readers on earlier groups after checking equality
with the [prior results](../../experiments/results/counted_stress.json).
It includes all controls for the new writer. Two 160-call runs
on tokenized inputs took median 61.8 and 63.0 microseconds for
the native vote against 2,260 and 2,255 for one-thread Torch.
Encoding is included. Neither run needed a retry. The
[conversation protocol](../../experiments/owner_replay/ITEM_CHAT.md)
measures an independent question.
