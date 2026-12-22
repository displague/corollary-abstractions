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
