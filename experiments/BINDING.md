# Which pair did the speaker request?

## Before training

Use the [strict MAWPS screen](TURN-OPERANDS.md) with three or four
source amounts and no question operands. At most 98 usable examples,
no division and one four-amount case are known. Keep only cases
whose visible digit positions align with parsed amounts and fit
within 96 tokens. Expect at least 90. Do not use any public test
or independent history for fitting. Preserve all eligible examples
and their measured hash, never the original source text in Git.

Generate 1,440 paired training stories with different requested
pairs under the same operation. Include three and four mentions,
coordinated and competing roles, actions and numerical echoes.
Expect hiding the question to force at least 1,440 errors on the
training rows. Check whether breaking overlap and uncommon-word
identity introduces at least one forced error. Repeated rows may
still conflict after masking. Count actual representation collisions.

Use three seeds per condition. Rank unordered pairs across equally
marked copies of one input. Keep the architecture and vocabulary
fixed, use a secondary six-way ordered calculation loss on the
correct pair, train the same number of updates per seed and
verify the exact label order. Compare full, hidden request, broken
word links, one repeated question per generated story and
class-matched generated replacements for the real examples.
Only the last removes authentic training supervision. All share
vocabulary statistics. Use four draws of each screened row.
Retain and rebuild every fit independently.

## Before public replay

Use the existing four-message selector and ordered admission
vote. Change only memory arithmetic. A two-amount source has one
possible pair. At higher arity rank all unordered pairs before
arithmetic feasibility checking. Restrict the earlier frozen
arithmetic vote to the winning two positions, retaining its
missing option. Compare fixed first and last positions. Also
compare the new model's own calculation head. Keep the original
wide reader, including all incidental mistakes. No new chat flag,
phrase checks or routing by benchmark. The hidden condition
hides the question from the new ranker only.

On all 1,000 two-turn public histories expect full to gain at
least 15 correct against wide (248) and at least ten against
hidden. Expect at least ten new errors and fewer correct than
numeric Qwen (441). Require exact reproduction of the old answers.
On the 56 opened crossings varying the pair at fixed operation,
predict at least eight fully correct, at least three more than
hidden, one more than repeated and one more than broken. A
benefit from authentic examples is uncertain. Expect at least
one loss on earlier writers. Check all 1,750 unmodified public
outputs, all script replies and previous histories. No selection
of a condition after seeing results.

## Before the next writer

After freezing, seek 24 independent same-history pairs. Twelve
change just the unordered pair under a fixed operation, four
change operation on the same pair, and eight change support
for a claim. Include numeric selectors, corrections, unrequested
remarks, conditional or reported information and confusable
entities. Use three or four source quantities. Require legal
distractor calculations. Inspect every user turn. Require exact
source, operand, operation and number for a program match.
Compare the ordinary and frozen readers with all conditions.
Expect at least four complete pair changes, two more than wide,
two more than hidden and one more than repeated. Predict at
least one unsafe answer and one premature one. Expect median
CPU sessions below five milliseconds but fewer supported hits
than the reference instructed to wait. Include shared, numeric
and wait Qwen prompts prospectively and judge every commitment
under both strict parsing and a separate anonymous review. Verify
no-history, altered-assistant, reset and native parity controls.
Measure setup and repeated sessions separately. Expect fewer
than 5% individual native retries and at least 10% lower median
proposal execution time. No expectation of faster entire chat.
