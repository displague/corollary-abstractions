# Learn the definition and the owner of each amount

Start from `689fa68`. The original [conditional study](0032-conditional-relationships.md)
is development data now. Its 25 incomplete dialogues first failed
at the definition (12), relation (5) or report (8). Some reports
never reached the reader because the numeric filter rejected
ordinal words as possible fractions. Others were accepted as lists
in mention order, which cannot represent arbitrary object order.

## Predictions before fitting

Train a small bidirectional reader at seeds 11, 23 and 47. Use
synthetic training only. Let a definition proposal copy its bearer,
unit and capacity. For an observation predict a role for each amount,
distinguishing object count, unindexed contents and positions 1–6.
Keep quantities and the record in chat. Verify units against the
record and require a complete, unique assignment before updating it.
Keep the predicate network frozen. Introduce no new phrase matching
in the interpreter. Keep the previous path independently replayable.

Expect at least eight recoveries out of 25, with all seven original
successes retained, better definition coverage and at least six of
the eight original observation misses resolved. Don't reinterpret a
hypothetical as a fact just to fit a scored case. Report changes to
prior false writes. Compare definition-only and report-only additions
before attributing gains to either. Keep weights fixed during chat.

## Blind evaluation

Two independent authors each supply 16 dialogues with unseen terms
and 16 challenges after a definition. Half of each positive set
gives contents in sequence, half uses explicit ordinals out of order.
Seal the original file hashes before inspecting either. Evaluate
the same live chat with and without the new reader. Also supply the
definition and rule to isolate object assignment. Check exact values,
ordered positions, rule and answer. Count wrong answers separately.
Score the same scripts with a control assigning predicted contents in
mention order. Measure how often this control can succeed even by
chance. Check encoded overlap and score changed inventories. Test
the previous 48 definition conversations, standalone negatives,
active records and known illustrations for retention.

Expect the new reader to improve complete chat in both sets, and
to recover over half the shuffled lists with the setup supplied
at each seed. Expect assignment by mention order to fail on every
shuffled list with a different canonical sequence. Expect some
unsupported inputs to look like teaching. Keep a candidate optional
if it adds false writes or loses protected examples. Do not tune the
reader on the fresh sets. Keep release checks separate from this
development pass.

Sealed E and F file SHA-256 values in order are
`f8c91a2c93e65d2f3d0988e3f0fa68432ff5f4eb52c0b2385806e8b8304ca5a0`
and `00a24f6482b38df5bf187af4a2aa58eb4be58b28de4eac298748900dabe6f9b3`.

## Development ablation

The first joint fit confused a plural name with the contents on an
old success. Three networks all predicted two units for B11. A13
lost its name pointer on two seeds. Test adding two anonymous
markers for literal matches to the stored term and unit in reports,
including negative examples. Use the same rows, seeds, schedule and
network. Expect better report acceptance with the definition and
rule supplied. Pick the variant using old data only. Never signal
the answer, position, predicate or magnitude with a marker.

Add a separately authored set G with 24 interruptions after a
successful rule and observation. Compare any change to records,
rules or inventory. Expect at least one misread. Original SHA-256
`2b0967e9648f5a959e555b2d052477ad2574c5978dc869a81f3c93132ab7207b`.

On development data, try letting three agreeing definition proposals
take precedence over the older reader. It had copied a generic noun
instead of the term. Let two confident negative votes veto a proposed
definition. Also check the scope of a capacity request. After one
recovered definition, a pointer to a singular term returned the total
for eight containers. Resolve a singular pointer to the unit capacity.
These decisions came from inspecting the old cases.

## Scope control before opening new scripts

The bound panel completed 23/32 development scripts and preserved all
seven previous successes. It also accepted “about 6” as exactly six
in an independent review. Try a third fit with extra uncertain,
quoted, planned and unrelated reports as negatives. Predict fewer
unwanted writes in these development probes. Select it only if it
retains all 23, all previously correct definitions and all protected
examples without more wrong answers or unsupported writes, and
reduces these errors. Keep an explicit experimental switch if the
blind test adds false writes. Clear limits on approximate information
are more useful than treating guesses as exact.

The additional fit reduced 5/8 uncertain definition writes to zero
but completed 21 rather than 23 old conversations and regressed on
the earlier definition study. Reject it. Test a much smaller separate
veto trained to distinguish these negatives from the original positive
examples. Require three confident votes to block a proposal. Expect
to retain all 23, suppress at least four of the five writes and
retain every previously correct definition. Apply the same retention
gate to this composition before using any fresh scripts.

Select the guarded reader. It kept the same outcomes as the bound
reader across 48 earlier conversations, the 32 development cases,
the negative challenges and protected tests. It prevented all five
writes on the eight informal development probes. Disable automatic
selection if it introduces new false writes on E/F/G, or loses a
protected sequence. The three original arms are also reported by
seed. The veto can only abstain. The order control uses the same
guarded reader. Measure new-term overlap against the bound vocabulary
and all three arms' training strings.

## Separate validation after opening E/F/G

The candidate completed 14 versus four fresh conversations. Its
one incorrect inventory with setup supplied was F2. Four unit
mentions had only three numeric addresses. Add a structural check
before storing a list. If occurrences of the stored unit exceed
the number of predicted item values, request clarification. The
weights stay fixed and the original result stays recorded. No
word or phrase should be interpreted as an implicit zero here.

Expect to preserve all previous complete conversations and decline
F2. Test on a separate H with 16 new reports after supplying the
correct setup. Half include an implicit absence and half have
numeric values. Expect fewer wrong writes, no new wrong answers
and at least six correct numeric lists. Check old and fresh outcomes
and promotion constraints before activating the composition.

Original H SHA-256
`67eeaf2b84e37800418d4a8764cc5db645cf76606d22083becf993a05099e60f`.

## Separate definition contrast

E/F tied at 28/32 for definitions, much higher than the old starting
point of 20/32. Collect one more independent set I. Half of its 24
definitions give the capacity first and half start with the name.
Pair each with a non-definition using the same facts. Use two new chats
per pair, with no new fits or reader selection. Require exact name,
capacity, unit and provenance plus no write on the contrast. Predict
an improvement on quantity-first pairs and at least one false write
across the 24 contrasts. This targeted test is separate from E/F.

Original I SHA-256
`45a69a86767d673486fa8c5ec6fb26156d9fc788d81df1b6c8b6a00c8900cd29`.
