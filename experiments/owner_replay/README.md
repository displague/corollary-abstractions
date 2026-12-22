# Can the same words across statements help?

The earlier [owner study](../../docs/adr/0094-when-to-ask.md)
found much larger gains after supplying all the statements than
after supplying just the replies. That prompted this follow-up.
Use the opened pilot and fresh sets as diagnostics. Freeze two
new sets before assigning their keys or evaluating candidates.

| Population | Source SHA-256 after LF normalization |
|---|---|
| [Household](../owner_choice/household.json) | `607e1afeb230d0b4872ad3ccd8a7594d91d9a85fdf37ddf14aef71a2db32e011` |
| [Technical](../owner_choice/technical.json) | `022e9210f798feb73886e1d0c7b6a72fa7326adc834c6f76867b6e91de20aa17` |

Two additional independent agent writers supplied five scenes
apiece. Two other reviewers independently compared unlabeled
alternative statements with the questions and replies before
checking their judgments. One found a missing owner relation.
The other also found several limits that might describe only
part of a container. The writers revised the evidence. Both
reviewers accepted the final ten. The model developers did not
inspect either new set. Human readability is still untested.

## Predictions

A reader that pools evidence about entity identity across statements
should improve the number of complete pairs over the same sentence
reader on both new sets. Predict the sparse training contrast will
resolve more noncapacity counts than the original intent head.
An external encoder could help with less familiar vocabulary.
Predict a larger time cost. The first study's short input layout
is a serious shortcut risk. Rerun all blind and supplied controls.
Check the original 420, changed 420 and 90 separate refusal probes
in each new population with the original independent generator
and the same 17 corruptions before inference. A perfect shortcut
voids the corresponding distinction. Do not change any wording
after inference. No production routing or writes.

## Independent expectations

After `505d72c` extend only the source pin tables in the original
renderer and oracle. Use exactly the original code to generate
both sets of keys. The two original digests must stay fixed.
Each additional population has 930 distinct keys.

| Population | SHA-256 of the sorted expected records |
|---|---|
| Household | `e2d9771c6d968e75926a1554317f70929f9f69dac85417c54c9604510a9acbd4` |
| Technical | `3246e0b72f6879820c69660c868fb51b5b085ab947bb2400681c3ce1bd08df83` |
