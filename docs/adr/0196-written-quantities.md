# 0196. Can the same rate survive spelling its amounts?

## Registration

[The previous live comparison](0195-reporters.md) missed all
32 freer targets. Spelled numbers, omitted units and different
events co-occur. Do not count a spelling fix as understanding
the others. The current paired extractor needs two digit tokens
and two explicit unit occurrences. Test the proposed change in
the ordinary shared Rust reader, using the installed, pinned
Open English WordNet 2025 adjective senses as external evidence.
Only use the first spelling co-listed with a unique digit form
in the range 1 through 99. Check all of them against the
[earlier independent renderer](../../scripts/numeral_words.py).
Keep one intact spelling, including a hyphen where attested.
Do not infer a missing phrase, rewrite the source transcript
or change the global tokenizer. Cite the original quantity and
the lexical sense and recheck the answer and its inverse through
the existing planner.

Cross the Arlo example with rate and measurement spelling
independently, presence of the second measurement unit, and
the two reporter choices (16 histories). Compare to `d41c57b`
and always keeping the original assignment. Expect the old
reader to answer only in the two explicit digit histories,
the new one in all eight explicit histories. Expect no
recovery on omitted units with this intervention alone.
Require the numerical and owner follow-ups, independent Celia
and zero unsupported writes. Test changing one written amount,
reversing the reports and mixed forms. Withhold unsupported
magnitudes, partial compounds, signed and fractional readings,
additional amounts, uncertainty, negation and a new quantity
inside the question. Protect the opened 883 turns, including
the ten quotation controls. Test the actual prompt, both live
POST paths and direct Rust. Check native and visible fallback
separately. Test independent, fresh dialogues after freezing
and keep any misses. Predict at least one improvement with
explicit measurements, fewer than half of freer histories
complete and no general solution to changes of ownership.

Measure runtime, verification cost and language footprint.
Retain all historical controls, checkpoint sets and release
requirements. The local projection remains offline preparation.
No new phrase table, model fit, external generation or ranking
by the evaluation key.

## Before the second build

The initial development replay got eight explicit Arlo histories
and no elisions. However, on six turns of Reva the reader claimed
the prompt even though its later rate coverage check would fail.
Use the same requirement up front. Independent inspection and
mutations exposed a more significant inherited defect. An
ownership disjunction could count as two facts. A question mark,
a slash or a quotation could disappear between measurements.
A possible adposition by itself did not attest an exchange.
Require paired clauses to remain jointly asserted and preserve
raw boundaries. Test disjunction and scope on the owner as well.

On EWT training data there were nine adpositions before a
currency-tagged oblique with a numeric modifier, sharing a head
with an earlier direct object. Six used the same adposition,
the other two forms occurred twice and once. Use the majority
as weak, independent case evidence for the preposed exchange
verb, with no literal word test. This is a development choice
from a very small sample. Predict withholding a locative and
an accompaniment in its place and losing none of the previous
supported numerical outcomes. This is not a semantic proof.

## Additional implementation checks before opening independent histories

The second build lost both badge answers in an earlier history.
It treated the shared noun after a color label like an unverified
connector. Require the same head to follow both labels in the
paired measurements before accepting it in a gap. On `eadb553`
the original test and all 18 separately enabled corpus checks
pass. The earlier 883 direct responses have their original digests.

Challenge the 99-entry projection beyond recognizing spellings.
Render every positive supported value independently, substitute
it for the first of two explicit counts and compare written
to digits for both people. Use a 1-to-3 conversion, keep the
other count constant at 100 and inspect claim spans. Predict
99 matched substitutions, including hyphenated values. Always
choosing the second amount must fail for the first owner.
These synthetic checks can test implementation coverage only.

## Distinguish the new workload from the registered intervention

The frozen independently authored set has now been opened.
All four explicit conversions also needed separate loose items
added after conversion. The first two-owner measurement alone
contains four counts. Native answered zero numerical targets.
Keep this as the primary fresh result, including its failure
against the prediction. There is no further fit or code change.
Repeat with the same histories and only canonical single-word
numerals replaced by digits, preserving everything else. Expect
zero recoveries.

For an additional **post hoc** check commission eight independent
five-turn histories restricted to one count per container and
two numbers in the rate. Require both people and compare both
digit and original spellings with the earlier main and the same
frozen reader. Expect fewer than half complete and at least one
new answer. Keep the two sets separate, even if the constrained
one succeeds. Their language and arithmetic differ.

## Diagnosis on opened inputs

Both frozen readers answered zero of 16 in the narrower set.
Converting the spellings alone recovered nothing. To separate
loss of the exchange relation from loss of the request, cross
two edits on the eight opened histories. Preserve the people,
objects, order, measured text, rates, units and written amounts.
Use the previously working transitive exchange construction
with the same operands in one edit. In the other, use the
earlier request for a named person's proceeds without repeating
the input. No edited inputs or expected answers enter production
code. Predict at least one additional correct number with both
edits, with neither single intervention sufficient to recover
all. Repeat on digitized inputs and the earlier cut. Changed
questions may suppress ambiguity, so this can localize friction
but cannot establish a correct interpretation of the originals.

## Outcome

**The improvement is real on spelling controls and absent on
fresh conversations.** The reader can now answer using external
number evidence and keep it through a disputed choice. Asking
for the same calculation in other words still breaks the path.
No model was trained, promoted or retired.

Use the [qualification and replay commands](0190-live-session.md#replay-and-rollback)
on the two cuts `d41c57b` and `eadb553`. Rebuild and qualify
in each checkout. For each input below run the collector with
only the raw dialogue, no keys, through the direct client,
`python chat.py` without flags, Chat Completions and Responses
using `corollary/ordinary`. [The paired results](../../experiments/live_session/quantities.json)
use [the earlier digest convention](0195-reporters.md#replay-and-scope).
Each endpoint matched the direct text, kind, evidence, state
and no-write result on all 302 turns per cut. No receipt was
created. Profiling the new prompt confirmed that the Rust
return value matched the direct result at every step. Ordinary
chat still offers the historical fallback before engagement.

| Dialogue set | Prior numbers | New numbers | New CLI matching Rust | New full histories |
|---|---:|---:|---:|---:|
| [Crossed spelling and omission](../../experiments/live_session/spellings.json) | 8/64 | 32/64 | 160/160 | 8/16 |
| [Independent](../../experiments/live_session/sixth.json) after key review | 0/44 | 0/44 | 10/102 | 0/12 |
| [Additional constrained diagnostic](../../experiments/live_session/simple.json) | 0/16 | 0/16 | 10/40 | 0/8 |

There were no wrong numerical answers. Unanswered targets
account for the entire gap. On the crossed control both
spellings of both pairs worked in either direction with
explicit units. All eight such disputes retained both 30 and
75, cited the person named on turn eight and preserved the
other owner. Ignoring the choice gives 8/16 immediate and
subsequent Arlo answers against 16/16 for the new reader.
All eight missing-unit dialogues failed. The visible prompt
matched Rust on 80/160 controls before this change.

The actual response to choosing Noor after a spelled exchange
begins “If Arlo has envelope (twenty-five tickets), then
25 × 15 ÷ 5 gives 75 points.” The spoken amount has coordinates
`[1,55,66]` in the original user history. Its evidence includes
value 25 and sense `02196456-s`. An arithmetic check can be exact
even though the world assignment remains conditional.

### Independent key audit

We checked the writer's frozen SHA-256 values before collecting
and again before grading. The input and [unaltered primary key](../../experiments/live_session/sixth-key.json)
were `6e88fd9da09c8c679730f4ca63b67488e52c83e1888ed7223000a316ad274006`
and `651db8d477fb68ea470458b5aaeceb3b272777cb88f8b9fd26f454c458f7c870`.
The original key asks for 43 numerical replies, five targeted
clarifications and one withholding. Both versions scored 0/43,
0/5 and 1/1. The withholding is an uninformative deferral.

A second grader found that **history 2, turn 8** (one-based)
asks for Soren's total. Both reports give the same answer,
`4 × 7 + 9 = 5 × 7 + 2 = 37`. Count this as 37 and keep the
disagreement for later questions about rolls or loose tokens.
With this correction both versions score 0/44 and 0/4. The
three groups of four histories missed 17, 16 and 11 numbers.
Corollary requested no useful clarification. Five premise
acknowledgments and five native deferrals replaced ten legacy
deferrals. The other 92 replies used the historical prompt.
There were no verified candidate readings on this set.
This overturns the prediction of a fresh improvement.

The extra eight histories were commissioned after seeing this
failure. Input and [key](../../experiments/live_session/simple-key.json)
SHA-256 were `f6441555bd83bd84d105d99e4de04a5a3e3928c94f7364a42280450c5e6ee436`
and `e8c4a35d3f82c02be18ba1735e8bd6058f5dcf06e3683888deafcd5cb4998efa`.
There were 30 legacy replies, six native observations and four
native deferrals. The predicted new answer did not materialize.

### Which change mattered?

On both independent sets, replace every whole canonical English
number from 1 to 99 by its digit form, matching case-insensitively
on maximal alphabetic runs with internal hyphens. The two Rust
cuts then produce identical reply streams, still without a
numerical answer. The extra eight histories permit this smaller
diagnostic. Preserve both binding turns. In the rate edit use
`Trade {input count} {input unit} for {output count} {output unit}.`
In the question edit use `How many {output unit} can {person} receive?`
for each original owner. Keep the order from the source questions.

| Open edits, hits out of 16 | Neither | Rate only | Question only | Both |
|---|---:|---:|---:|---:|
| Prior, original spellings | 0 | 0 | 0 | 0 |
| New, original spellings | 0 | 0 | 2 | 14 |
| Both cuts, converted to digits | 0 | 0 | 2 | 14 |

There were zero wrong numbers and zero writes. The cashbox
pair remained unanswered even after both edits. This localizes
two barriers before execution. It does not license replacing
the user's question or treating a rewritten success as a
benchmark result. The next useful comparison is a grammatical
reader proposing rate arguments and requested output, before
the current predicate gate, under the same source checks.
Test distinct target units, possessives, changes to the object
and operation, reversed rates, conjunction, and negation.
Score unsupported suggestions and the next owner independently.

### Reproduce the lexical and numeric checks

The local [projection](../../scripts/ordinary_native.py) now
emits 124 additional head, digit and synset associations from
the same Open English WordNet 2025 archive. SHA-256 for
`ordinary-senses-v4.tsv` is `1625ffeb351549737ae6da4f781c8035c8a83fb544b4ce45d6cdd46784412c71`,
141,017 lines and 2,827,320 bytes. No source archive is in Git.
The [Rust view](../../experiments/rust_executor/src/cardinals.rs)
retains 99. It requires intact boundaries, treats extra number
mentions as competition and preserves scalar offsets on the
original text. The public tokenizer is unchanged. Language
coverage is limited to one attested spelling per number, with
no recovery of misspellings, ordinals, approximate amounts
or unsupported compounds. A spelling match cannot prove that
a mention denotes a count.

For each integer `n` from 1 to 99 compare the unique projected
row `={name}={n}` and its tab-separated satellite sense with
`scripts.numeral_words.int_to_words(n)` and require
`words_to_int(name) == n`. Test the following five raw turns
in a fresh session first with decimal `n` and then with `name`
in the second turn.

```text
Trade 1 fish for 3 points.
Amber holds {amount} fish and violet holds 100 fish.
Alice has amber and Bob has violet.
How many points can Alice receive?
And Bob?
```

All 198 direct histories gave Alice `3 × n` and Bob 300.
Always using the second count gets 0/198 first owners.
Written evidence was exactly the source span beginning at
offset 12 on turn index 1, the integer and that row's sense
on each answer. Digits alone added no spelling evidence.
Digest of the 198 nested direct reply arrays in that order,
excluding resets, was `c2f7c844ae64d752bb63eb8877d582093b5f6053900d6233f4295a84171aa3c4`.
This is a deterministic substitution check.

### Cost, retention and rollback

The [corpus tests](../../experiments/rust_executor/tests/session.rs)
exercise the opposing choice, order reversal, a changed amount,
identical values with distinct sources, omitted units and
negative cases. Both real HTTP paths matched the direct library
on the 883 earlier turns. The first 784 retained the previous
full CLI transcripts and HTTP extensions. The 99 quotation
controls retained their direct digest and protection against
false selection. The warm verification run took 30.982 s.
The two endpoints' median round trips on 32 answered control
turns were 1.882 and 3.223 ms. The primary fresh run had no
answered turn to time. Overall medians were 2.797 and 2.700 ms,
mostly deferrals, with 11.692 s of startup. Concurrent checks
and cache effects preclude a speed claim. See the
[migration accounting](../CONSOLIDATION.md) for the other costs.

For rollback rebuild `d41c57b` and repeat its own qualification,
including the previous v3 projection. Do not copy approvals or
remove the prior lexical artifact. No default checkpoint change,
release credit or new claim about unrestricted conversation.
