# Which information lets a small reader find the speaker?

Status proposed before generating training data, fitting or
opening BA and BB. The [owner inputs](0057-two-unknown-words.md)
lost the difference between a name and a modifier when both
were unknown and in lower case. Additional training on those
same inputs cannot solve both word orders.

## Compare two sources of information

Hold the existing full owner, concept, grammar, lesson and
question readers fixed. Train an optional pointer that
selects the speaker token in a report or declines. Compare
four matched conditions in a factorial design.

* Masked words, capitalization and the final s bit alone.
* Add a bit per token if it occurs as the owner of a saved fact.
* Instead provide the grammatical tag distribution from the
  earlier frozen common English replay reader at each token.
* Provide both sources of information.

Use the same network shapes, initializations and batch orders.
Zero omitted channels. Three seeds per condition, 11, 23 and
47. Reuse the corresponding frozen English models. Introduce
no matching rules for wording or suffixes. Sample noun and
modifier candidates using the existing training documents of
the pinned spoken corpus. Use invented names as well. Never
store corpus text or a new lexicon in the repository.
Generate 8,000 groups of five examples including both orders,
ordinary reports, final reporting clauses and negatives.
Use generator seed 27183. Include unrelated people and vary
which names have records. Keep conflicting labels under
identical encodings for all arms. Measure those collisions
instead of letting an arm discard its hard examples. Train
six epochs in batches of 192 with AdamW at 0.003, clip at 2.
Accept a word at probability 0.80 with two of three agreeing.
Store each trained pointer separately.

A speaker reader can refine only an existing valid attributed
report. Keep the remaining roles, both flags, amount and text.
Validate the changed address against the original words,
including any vocabulary substitution. If the new reader is
active and does not supply a usable position, decline the
report. It cannot authorize a write. Apply the same check
to resumed and subsequent claims. Leave defaults unchanged.

## Measurements

On the old 48 speaker swaps measure the exact address and
typed meaning separately. On the previous clarification
chats recheck the combined reader, including both information
sources. Count earlier lost completions and mistaken names
even when the net score rises. Keep prior readers. No live
promotion based on a single study.

Two independent authors supply 12 new families each. BA has
compact reports. BB includes an incidental third person in
each report. The authors differ too. All sessions start with
three differently owned quantities for one invented object
or with one speaker's setup omitted. Each speaker is the other
report's owner. Both orders of one modifier are required, with
lowercase messages. Balance names ending in ly against
modifiers that do or do not share that ending. Check the
authored material after opening, including prior term reuse.
Keep even blocked or awkward items.

Compare the first and second word, a suffix shortcut and
selection of the only saved person among the first two tokens.
These optimistic controls know where to look. Also compare
the incumbent, the four learned conditions and each seed.
Score both reports in both word orders in a family (96
reports per condition). Use everyone present, the prior
speaker B absent, no memory and deliberately misplaced
person marks. Masking and corrupting features are diagnostics.
Score declines separately from wrong speakers. Compare
full model inputs to training. Check new questions, denials,
uncertainty and observations for false attributions and
state changes.

Use the offline chat for actual answers. For each order save
the facts, read one report, answer a question about the third
person, read the reverse report with the other attitude, then
answer all three individual questions and one general question.
Require exact sources and visible wording. A missing record
should stay unknown. Also measure a version where the first
report uses a new verb taught explicitly before that report.
Keep the second verb familiar. No generation service. No
test-time updates. Use the existing phrase-independent
structured validators for quantities and identity.

## Forecasts

With the intended three records, expect the combined panel
to identify all four speakers in at least 16/24 families and
beat the masked panel by at least ten. Expect the identity
shortcut to solve at least 20/24 with all names present and
lose at least 16 when B is absent. With no memory expect
English tags to add at least four families over masked.
Expect at least eight complete familiar-verb families in
both word orders through chat with the combined panel and
all three setups, zero report writes, and at least one lost
success in prior clarification chats. Compare people and
grammar even if the simple shortcut ties or wins. Record
giving the wrong person a claim as a separate failure from
an unintended change to a fact.

## Seals

BA and BB in order, SHA-256

`55602f2891288f53b99c158b8c2fe68dd8b8ed7142477e4d778e299e23e2d4c9`
`ae9fd43b1835c6c73e46d606d87b9e7d799c9ffdb67f0848e7edebf8443382fd`

## Fixed design details before opening

Use the two lower-case orders for the first report and the
opposite order for the second. Omit B's setup in the new
speaker sessions. For the stand-alone address comparison
use all intended names, omit B, omit all, or move every mark
one token forward with wraparound. The final intervention is
deliberately misleading. Session scores use only actual
previously saved facts. Ask why after the first report.
Score the taught version with the new word meaning “says”.
The second speaker uses “thinks” throughout. Run the
speaker comparison at each seed and majority, chat at
majority. The two numbers answer different questions.

The training split supplied 1,742 candidate proper nouns
and 281 candidate modifiers from the np and rr tag groups
respectively. Require at least three occurrences and 80%
agreement on that tag. The new networks each have 37,850
parameters. Fitting all twelve including data preparation
took 46.29 seconds on CUDA. Eight thousand of 40,000
examples decline to identify a speaker. Synthetic question
controls end in periods. The 61 tag probabilities come from
the corresponding seed of the existing replay reader.

| Input | Distinct keys | Keys with conflicting labels |
|---|---:|---:|
| Masked | 25,477 | 3,915 |
| Memory | 31,439 | 1,315 |
| Grammar | 34,603 | 1,889 |
| Combined | 36,686 | 573 |

For the English conditions a key includes the upstream
English word IDs. Different keys need not produce distinct
floating-point tag distributions. Conversely those
distributions can convey information about word identity
as well as grammar. Do not attribute gains solely to syntax.

All fresh chat comparisons include the same checked question
reader from ADR 0055. Count any ambiguity in the shift
control caused by a repeated token. Check training overlap
on each address intervention separately.

## Historical replay before opening

On the 48 speaker swaps the masked, memory, grammar and combined
panels got 0, 46, 18 and 46 paired addresses. Exact readings
with the original owner path required were 0, 41, 16 and 41.
No weights changed during evaluation. In previous AY/AZ chats
with both interventions the combined reader raised completions
from 0 to 11/96, or 0 to 70 with verb positions supplied.
Earlier AF/AG completions fell from 53 to 45. This already
rules out promotion. Keep BA and BB as an independent test.

## Adjudication

[All fresh numerical forecasts held](../DESIGN-person-memory.md).
Combined identified 24/24 speaker families with all names
present versus seven for masked. The identity shortcut tied
it and fell to zero without B. With no marks, grammar scored
15 versus seven for masked. Combined completed both chat
orders in 14 families with all setups and made zero report
writes. The predicted loss on prior clarification chats
did not occur on AW/AX or AY/AZ. Instead eight AF/AG edit
chats were lost. A missing speaker must be distinguished
from an unsafe change and from a mistaken attribution.
