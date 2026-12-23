# Does preserving the original speech label recover missing observations?

The [prior diagnosis](../../docs/adr/0124-item-histories.md)
found the biggest loss at the opening speech act. One training
adapter treats 48 direct assertions and their 48 unconfirmed
counterparts as outside its property classes because those
examples label commitment alone. That mapping makes sense for
a property target. Measure its cost for deciding whether to store
the assertion. These are already opened training examples.
No new templates, phrase tests, lexical entries or test training.

Before fitting, compare three groups of three GRUs with the frozen
joint model, its exact 1,000 examples, token vocabulary, rendering,
mask, optimizer, 24 epochs, architecture and seeds 11, 23 and 47.

1. Collapse the old five acts to direct observation or outside.
   Retain supervision for the original four address heads.
2. Restore the 48 direct labels from the older commitment pairs,
   changing no other targets. **Select this panel before scoring**.
3. Repeat the restoration without training the pointer heads.
   Keep model dimensions for exact initialization and native ABI.
   Ignore pointer outputs for all three new act votes.

Test both the classification and its contribution to Chat. The
original joint reader still interprets proposals. Preserve a
review, split act or any nonzero or unresolved judgment address.
Otherwise let this classifier decide whether to try to read a new
fact. Let the unchanged counted-item reader determine property.
Compare the original opening gate, always allow on eligible turns,
and the existing sparse classifier. Keep the same dictionary,
memory and one Chat interface. Report all three individual selected
fits. Do not switch the selected method in response to scores.

Use the three opened judgment writers for development. Reproduce
the original transcript and trace digests, all strict counts,
approved revisions and hidden insertions. Replay the public and
script tests for the selected combination, including Pavel's denial.
Check the simple controlled pairs for information lost before
classification. Predict at least 12 more correct final answers
summed over 384 sessions versus the same binary training without
restoration. Expect additional mistaken assertions and no clean
promotion. Predict the address loss will help preserve items.

After freezing all fits, ask a new independent writer for 32
paired statements, one direct versus one reported, denied or
hypothetical quantity, plus an ordinary question about it. Keep
owner, item, container and integer constant within pairs. Score
opening declarations, actual insertions and both ordinary Chat
answers. Require more complete pairs than the joint reader and
the sparse decision and at least 16/32 pairs with the right
authority decision on both lines. Include a length baseline and
the all-open control. Use no reference LLM for this component
screen. A blind end-to-end reference is still required before any
successor decision. Preserve the earlier judged sessions.
