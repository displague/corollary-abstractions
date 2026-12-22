# Can a rule survive conversational framing?

## Predictions before the next fits

The [first blind trial](0034-claims.md) found 18/36 exact supplied
rules but 10/36 complete chats. Six prior completions were lost,
including J5, J8 and J10 where at least two seeds declined a reading.
A withdrawal (K11) and a quotation with an attribution after the
rule (L4) became assertions. Treat J, K and L as development now.
Do not change their measurements or the weights they tested.

Keep the same model, optimizer, thresholds, symbolic interpreter and
seeds. Test two changes to training data. First, teach attribution on
both sides of the same clause with name order held fixed. Add examples
of withdrawing, rejecting, doubting and adopting the same conditions
under varied conversational framing. Compare with a second version
adding mismatched units as hard negatives. The aim is a more reliable
decision about whether to adopt a rule. Keep this separate from
definitions and changes to the inventory. No additional language rules
in chat. The paired marked reader stays available as the control.

Expect context training to improve supplied rules by at least four
on J/K, close both unsupported writes and improve attribution on L
to at least nine pairs. Expect the unit negatives to reduce adoption
on qualitative mismatches, possibly at the cost of some true rules.
Measure this cost by swapping only the unit in matched turns. Report
the clean readings too. No credit for just declining every example.

Use two more independent sets M/N of 18 conversations plus two
contrasts each and P with 16 same-order speaker swaps. Freeze the
candidate and hashes before opening them. Score supplied rules,
complete chats, recognized stances, exact reports, writes and strict
pairs as before. Compare seeds. Expect at least two more complete
chats, more strict pairs, fewer than three unsupported writes and
better attribution than order of mention. Preserve the 12 recovered
rules, old complete chats and term results. Compare replacement
evidence on paired outcomes, including retention and cost. Keep
any failed candidate separate from the default.

## Independent files

SHA-256 of the original M, N and P bytes before opening, respectively

`cabdbf3d9cc98484c8dd093d4fbb5781056398f825ceddf21cddc8bdf4915d8f`
`2160e024dde0e4f39d7c49e7c116535a7816914b4891fd94cd29f15b9f288bad`
`cdc849dd9faade0c66cf47290b1b2a98f67e931eb0d15d93dd7255ccd70c6727`

## Decision before opening M, N and P

Nominate the units panel. On J/K the context panel learned 32/36
supplied rules and completed 19 scripts but gave one wrong answer.
Adding competing units yielded 29/36 supplied and 17 complete with
no wrong rule. Both prevented the two observed false writes. On L,
context scored 6/12 speaker pairs and units 9/12. Both preserved all
51 old A/B/E/F successes and all 12 target rule readings. Units
missed K4, previously correct. This is a known development loss.

Use the existing replacement policy, with a budget of 300,000
parameters for three claim readers and 25 ms p95 for warm rule
turns through Chat. Protect the 51 completed A/B/E/F scripts,
12 target rules, prior term outcomes and no new development writes.
On M/N/P compare exact supplied rules and speaker pairs, completed
scripts and unsupported writes. Also require no more wrong live
answers, more strict pairs and more completions before switching.
Keep the original panel available. Report unit errors separately.
Fix the comparison before opening the files.
