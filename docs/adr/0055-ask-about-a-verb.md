# Can we ask about a missing word and then finish the original report?

Status measured. Predictions recorded before generating examples, fitting or opening
two new sets. [Four ambiguous inputs](0054-unknown-report-frames.md)
showed a separation between finding the people and knowing
the reporting verb's meaning. Guessing “thinks” for every
unknown verb is unsafe even if the people are right.

## Separate the question from its answer

Keep the original full owner reader, vocabulary teacher, word
addresses and symbolic storage. Add an optional reader with
one output, the position of an unfamiliar reporting word or
no question. Compare these methods on exactly the same turns.

* No question, as in the existing offline lesson reader.
* A cheap position baseline, the first unknown uncapitalized
  word ending in s. Also count the last one and the case
  where only one such word exists.
* Probe the frozen owner panel by substituting each unknown
  alphabetic candidate with the two external equivalents.
  Keep a unique position only if the full typed readings name
  the same participants, quantity and object and only the
  speaker's attitude changes as expected. This uses learned
  language judgments and symbolic comparisons, not an
  independent symbolic parser.
* Train three small bidirectional recurrent pointers with a
  no-question alternative, seeds 11, 23 and 47. Use the same
  frozen vocabulary and masked identifiers, no new lexical
  features. Generate reports with an unknown verb and ordinary
  statements, deliveries, questions, denials, guesses, known
  reports and extraneous modifiers. No evaluation sentences
  enter training. Use seven passes with fixed batch size 192,
  AdamW at 0.003 and a fixed 0.85 acceptance threshold. Measure
  each seed and majority agreement independently.
* Compare the learned pointer checked by the two substitutions
  at its proposed position alone. Measure false questions as
  well as correct ones. Never use a substituted meaning as a
  fact or a real answer.

Each pending question holds only the original message and a
position in that message. No assignment of a speaker or
stance is saved. One pending item at a time, cleared on
reset, superseded by a later question. Require an actual
accepted lesson for the same word. Resolve only to a validated
attributed report with both uncertainty flags, cite the
original statement and lesson, and do not permit a capacity
update from this operation. Test a detour, a denial, a question,
a refusal and a later question about each quantity. Do not add
wording checks to the runtime. Leave defaults and the existing
`--lessons` command unchanged.

## Independently authored evaluation

AW and AX each contain twelve families with two owners,
two quantities, a third reported quantity and a new verb.
AW uses compact wording. AX adds unrelated words and clauses.
The authors also differ, so length is not isolated. Each family
reverses roles with unchanged mention order. Half the reported
limits are possibilities. Check seal hashes, order and term
overlap. Count duplicate encoded inputs, and do not omit
unreadable or misclassified examples.

Primary measure is both correct question positions in a
family, out of 24. A reader that always asks about the first
name or that always declines cannot solve this. Count false
questions across both setup statements and five controls per
family, including observations, physical actions and familiar
reports, out of 168. Check questions separately. Report
latency including the frozen panel when it is used.

Present the identical unknown reports in separate chats in
which the lesson means “says” or “thinks.” Use the short
canonical lesson form to test recovery rather than definition
variation. A conversation starts with two direct facts,
then one report, an intervening question, a lesson, an
explanation and the other report with exchanged roles.
Ask for the two individual values and the unknown general
value. Try both orders. Count both assignments as a pair only
if the roles, flags, quantities, evidence, states and visible
answers are right. Score individual successes separately.
Count unauthorized writes and unsupported reports on negative
replies as well. Supply the true verb position as an upper
control on question selection. The remaining readers are
fallible even in this control.

Predict at least 16/24 complete pointer pairs for the learned
panel and at least four more than the best positional shortcut.
Predict at most five false questions in 168 controls. Expect
the two-substitution check to sacrifice at least two learned
pairs. Expect at least eight complete families in both meanings
and orders with the learned panel. Predict zero unauthorized
capacity writes on the learned report branches. Record each
miss even if aggregate scores improve. This is a new optional
capability and a diagnostic comparison, not promotion of a
replacement. Replay historical cases before any rollout.

## Fixed details

Use generator seed 35791 and 10,000 groups, deduplicated
after encoding. Record any exact overlap at that level.
All arms ask before the owner reader on one-quantity turns
without a vocabulary match. Require a unique alphabetic word
outside the owner vocabulary, distinct from a number and
unclaimed by the session. Preserve the existing intake and
store constraints. The two substitutions must produce valid
ReportReadings with equal five addresses and equal possibility,
neutral then tentative speaker and the corresponding acts.
The proposed verb is outside those addresses.

An attribution before a matching lesson counts as unsupported
even if it guessed right. Resolve only on a newly created
matching entry. A refusal, denial or question cannot resolve
anything and does not erase the pending item. Retain it until
a matching lesson, replacement or reset. Score each negative
reply in a separate chat.

## Training audit before fitting

The audit found 42 distinct encodings with inconsistent
targets. For example a masked time modifier can resemble a
name and verb. Remove all occurrences of those keys only.
Of 52,834 remaining distinct encodings, 19,152 target a
word and 33,682 target no question. Clip gradient norm at 2.

Sealed SHA-256, AW then AX

`862f784e9822982b0f6b711f9f0dd53e88d16fb66a00d6bf00be9533a7bf12c8`
`31f848c2838ec079a707cb001b7211665e371bc7676d06de00b16235209e2098`

## Before opening the two sets

The three 25,946-parameter models trained in 30.71 seconds
on CUDA. The current reader, new panel and checked panel
agree on earlier scored outcomes. The latter two do change
the conversation. Each asks three new questions during the
edit replay and 704 across 188 distinct inputs in the lesson
replay, none on the earlier rules. These counts include
repeated exposures. Scored retention alone would hide them.
The instrumented history took 69.89 seconds.

The synthetic chat checks include the visible acknowledgement
before the resumed answer and distinguish setup facts from
unauthorized writes. The scorer, controls and readers are
frozen before opening AW or AX.

## Adjudication

[AW and AX](../DESIGN-report-questions.md) confirmed the
pair, margin, completed-family and report-write predictions.
The pointer got 24 pairs versus one for each shortcut, 23
complete families and zero unauthorized changes on reports.
The two remaining forecasts missed. The pointer asked six
times on controls, one above the bound. Checking the proposed
position removed all six and cost zero pairs. Both panels
still saved contents as a limit on five separate observations.
Leave the new reader opt-in for research.
