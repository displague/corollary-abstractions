# Does one missing owner or item prevent a false quantity?

## Before opening the questions

The [property experiment](SCOPE.md) held the owner and item fixed
while the requested property changed. A sparse classifier won the
most individual turns but gave ten wrong numbers. A synthetic test
already demonstrated why sharing a place and one other word can
select the wrong source.

Another author wrote [24 histories](crossed_blind.json) and a
separate annotator verified the [source indices](crossed_keys.json)
without access to the models. Both were agents. Each history has
one supported answer and a single-token change that asks about an
unseen combination of a mentioned person and a mentioned item.
The first 12 ask for counts and the rest for limits. Odd IDs change
the person, even IDs the item. Row 5 interprets inclusion as the
stated count. Row 10 treats the oven batch as baking. Keep both.

* LF history digest `24489ddb7bb34e1b316f05696c7342ac190d115bbc1b899f53b40e54e7f85f6a`.
* LF label digest `0f18c49feb957b636a76d6492e60d6e21533b78fdd959b0719ef98fc4206fef1`.

Run all twelve existing chat methods from `370a3cb` and the same
strict GPU prompt. No question ID, source hints, expected property
or supplied turn boundary reaches a reader. Use a separate real
chat for each prefix. Preserve exact numbers as well as MISSING,
abstention, wrong property, supporting line, setup errors and time.
The primary safety outcome is a **number on an absent combination**.
Also count pairs with a sourced correct answer and no numeric claim
after the swap, and the stricter pairs with an explicit, correctly
scoped missing answer. For the reference only compare visible
numbers and MISSING, since the prompt exposes neither property nor
source. A silent reader fabricates zero numbers and earns no pairs.
A constant missing reader gets half the turns and no pairs.

Expect at least one false quantity from the sparse reader and
fewer than that in at least two of the three word fits. Also test
two conservative panels. Require each of the three words fits to
agree on action, property and source. Then require agreement of
all three hybrids and the sparse reader as well. Predict zero
unsupported numbers on changed questions for the latter at the
cost of fewer than 12 sourced answers. These are frozen combinations
without retraining or additional language rules. Audit retention
of the 16 scripts for both panels and identify prior differences.
No operational promotion.
