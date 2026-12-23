# Can a reader put the same quantities in the opposite order?

The [address reader](../docs/adr/0098-question-order.md) distinguished
a change of question in its inputs much more often than in its answers.
Two possible causes are nonnegative examples and losing which word goes
with which amount when a whole question becomes one vector. Test both
operations and arguments. A model that handles only subtraction will
fail the controls.

Freeze the [new writing](role_blind.json) and [independent
annotations](role_keys.json) separately from the training author and
the model developer. Forty histories, 80 requests. Sixteen pairs
change sign. Eight change arguments. Eight change operations. Eight
test whether the second operand is even known. Each branch is a
standalone request. Numbers can be negative. Scores on the opened
1,000 SVAMP problems remain development evidence.

## Matched training

Keep the previous terminal examples and the new
[18 families](role_worlds.py). No public labels. Exclude exact
masked question or statement overlaps with the public, original
signed, new blind and held terminal populations. Measure near
duplicates by token trigrams and exclude rows at Jaccard 0.5 or
higher. Never provide held questions to the reader during fitting.
The synthetic signed pairs have the same bag of words and each
scene has four different program labels. Keep the zero control
on the **same** signed supervision. A gain over the older
unsigned study alone does not isolate an architectural effect.

Use seeds 11, 23 and 47, fixed epochs, CPU and independent weights
for the following four variants. All can see numeric mention
positions. None can see magnitudes or sample IDs. Use the existing
sentence boundary heuristic and symbolic integer executor. Learn
a separate missing action jointly with every legal operation and
ordered pair of distinct mentions. Do not force positive results.

- Whole question with no token-to-quantity links.
- Whole question with the links permuted among mentions by a
  deterministic, input-dependent permutation. Repeated examples of
  the same shape can still partially compensate for broken links.
- Context alone, hiding question words and their links.
- Whole question with exact shared spellings linking words near
  a mention to their appearances elsewhere in the request.

## Expectations before scoring

The real links should beat the zero and broken controls in at least
two matched seeds on the 16 fresh reversal pairs, the older 24
signed pairs and the 63 public direction comparisons. Expect at
least five new reversals per linked seed. Predict no consistent
gain across all 1,000 SVAMP items, fewer than 505 right and at
least one wrong number on missing evidence for every linked fit.
Compare the pinned local Qwen reference with identical signed
number or MISSING instructions throughout. Check all 755 uniquely
bound public programs, 117 complete groups, abstentions, latency,
coverage and time per correct response. A large error count vetoes
promotion. This evaluates a reader on raw questions, not a router
or the entire chat application.
