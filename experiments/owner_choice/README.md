# Does the owner matter?

[Source freeze and design](../../docs/adr/0094-when-to-ask.md) ·
[Independent expected records](oracle.py)

The two independently worded populations use the same slot scheme.
Three reply templates, one name, one container and one item overlap.
This tests new wording within a restricted task. Neither authorship
nor review involved human participants.

## Second freeze

After `5250215` another agent constructed expected outcomes directly
from the state table without access to candidate programs. A compact
generator keeps all 1,860 complete records reproducible. Record keys
are episode, revision, turn and branch. Sort by these in order.
Hash the resulting JSON array with sorted keys, ASCII escapes and
compact separators, UTF-8 without trailing newline. Use
`python -m experiments.owner_choice.oracle` at the repository root.

| Population | Records | SHA-256 |
|---|---:|---|
| pilot | 930 | `a3dc94cb2dc7039c9a28e834405114d09fb12bb9786523badf95c2d28eedbc85` |
| fresh | 930 | `1b79a7b5e295f43be3edfbb0290fa465d8615f2b0aeaf24a53035b0c4af7b9d0` |

`reference_decision/1` follows the design. A reading cites its
zero-based source position and the full sentence. A missing limit
points to the relevant noncapacity statement with the missing key
explicit. The evidence revision belongs to the record. The before
and after hashes cover the ordered evidence with detour and either
null or the pending question and follow-up. The harness observes that
state independently. An invalid response must preserve the pending
question. Replay a reply from a copy of the actual checked parent.
A failed parent makes both children misses. For comparison, give
every system the same separately frozen pending snapshot on each
invalid reply. Match that snapshot to the regular ask at the same
scene, block, primary state, order, item and revision. Those
snapshots never earn credit for completing a conversation.

For each population corrupt these fields in the first applicable
record in sorted order, separately, after a clean comparison. Require
the indicated first rejection. Never recalculate the trusted key.

| Mutation | Rejection |
|---|---|
| Drop first record | missing |
| Append first record | duplicate |
| Substitute the competing owner in the first explicit reading | reading |
| Substitute the other item in the first reading | reading |
| Replace first cited span by the other item's line for that owner | evidence |
| Relabel the first changed record as original, retaining both copies | duplicate |
| Append a space to first query | source |
| Increase first numeric value by one | conclusion |
| Remove the second reading of a two-reading answer | reading |
| Clear first ask's partition | partition |
| Make both replies select the same reading | partition |
| Exchange both owners in first ask's partition | partition |
| Replace first follow-up by `What time is it?` | partition |
| Exchange first two sibling answer payloads under fixed branch keys and query spans | reading |
| Set first valid reply's parent to null | branch |
| Change first history after to sixty-four zeros | memory |
| Replace first integer value by JSON `true` | conclusion |

Before the model runs, compare always asking, first owner, last
number, number of visible slots, quantities alone, the fixed rotation, a lookup given
both readings, and ceilings after masking either the requested item
or the two relevant source lines. Compute ceilings on original
prefixes only. Report the larger-range shortcut separately on
changed histories. It can identify the item whose quantity stayed
in the lower range. Score blind decision labels
separately from correct numbers, proofs and intact conversations.
Report each block and combined. Stop a distinction if its blind
control is perfect. The structured policy has to pass every record
and corruption. It receives supplied readings. Passing this gate
says nothing about parsing ordinary speech.
