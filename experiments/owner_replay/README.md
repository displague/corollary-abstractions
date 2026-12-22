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

Both independent typed sets pass. The pooled blind initial
bound is 20/45 on each set. Literal matching with supplied
attribute types got 25/45 initial pairs on each.

## Third freeze

Use the same [trial and timing rules](../owner_choice/PROTOCOL.md)
on both new populations. Preserve the two failed original
populations in [ADR 0095](../../docs/adr/0095-reading-the-owner.md).
No tuning or selection. All methods receive text only after
inference starts. No training on these populations.

1. Retain the unchanged task-informed Qwen instruction, strict
   single-action output and actual continuations. Retain all three
   frozen words seeds in their original sentence mode.
2. Fit one sparse contrast to differences of unigram counts in
   the 3,600 training pairs. Use ridge penalty one and the training
   midpoint as threshold. After decimal masking, also compare
   maximum cosine per class against a frozen MiniLM index of the
   same distinct training sentences. This is an association.
   Neither lookup supplies a trusted fact.
3. The new task-specific decoder assumes the final user message
   is a capacity question, or an owner selection after ASK.
   Consider the three to five single-count statements, one
   container common to all and the question, two items and
   two owners. Allow a third for the refusal probe. Choose a
   consistent token for each role by maximizing the sum of the
   pointer logits for statements and query. Require the question
   to name one item and at most one owner. Read only a unique
   owner token on each continuation. The raw number is copied
   separately. No list of known names, objects or English phrase
   rules. Bound sentences at 31 tokens, decimals at 12 digits
   and the combined evidence vocabulary at 32 alphabetic types.
4. Compare a version with the GRU's own capacity versus other
   score and versions with the sparse and external contrasts for each seed.
   Compare two alternatives without neural role pointers, using
   word rarity in the training draws for assignment, with sparse
   or external attribute scoring. Enumeration breaks score ties
   deterministically. For a tie in the model's statement scores
   choose other. The sparse classifier's learned offset can call a
   wholly unfamiliar statement a capacity. Keep wrong numbers.
5. Reverse the evidence lines, retaining the detour at the end
   and require identical actions on
   all original regular queries. This is a permutation check,
   separate from the two frozen source orders. Never credit
   it as new conversation evidence. Measure all paired outcomes,
   probes, stable answers, resource costs and per-seed gains
   and losses. Do not promote a decoder that assumes this
   scene structure into general chat, even on a perfect score.

6. Use the same frozen Python roles backend for all three new
   combinations to allow the external arm on the same stack as
   the sparse arm. Measure Rust separately on every GRU method
   with no external encoder. Require matching actions, traces,
   errors and refusals. Compare changed readings against the
   original task-informed GPU reference using strict actions.
   No combining task-specific scores with public chat scores.

Count capacity versus other accuracy independently in a separate
untimed call on the distinct original statements of each population
for the joint and ridge arms. No query, owner or target fields are
given to that classifier. `load_s` for the new arms includes local
receipt checks or encoder verification and in-memory index building.
The additional `replay_passed` check requires the original gate
and zero reversals of the action under the line permutation.
