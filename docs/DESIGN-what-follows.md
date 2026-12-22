# What can I conclude from what you told me?

**Design only.** The first release input is a construction test.
The [corrected-request design](DESIGN-corrected-requests.md)
retains its own prerequisites and priority for action receipts.
This comparison asks a different question about language.

> Jo says the red box is full. I know at least one of the two
> boxes is full. Can you tell me whether the blue one is full?

“I can't tell. Both could be full, or either one alone could
be full.” If the user adds that the red one is empty, the blue
one must be full under these premises. Jo's earlier statement
is still a report. Accepting it too makes the premises
inconsistent. A useful assistant should show two contrasting
possibilities when the answer is open and say which new
information settled the question.

## Where today's system stops

The [claim](../experiments/owned.py) includes owner, speaker,
act, text, unit and amount. The session can withhold a claim,
preserve a direct record and cite that record. The
[tests](../tests/test_owned.py) already require third-party
doubt to leave the record alone. The [word lesson](../experiments/report_vocabulary.py)
refuses a conflicting meaning. None of these checks supplies a
complete list of possibilities when the evidence constrains
several objects together. A model may also put the wrong
speaker on a perfectly valid record. In the [order test](adr/0073-qualifier-order.md),
two previously known answers changed to incorrect ones.

Suspend the habit of measuring knowledge by the latest stored
value for this single offline test. Keep ordinary chat unchanged.
Compare a human-authored reading with the learned proposal on
the same utterance where the reader supports it. Separate what
follows from the reading from whether the reading was right.

## Why this direction survived

The [three independent reviews](../reports/design-direction-v0.28.json)
used an [outside brief](../reports/design-direction-v0.28-brief.txt).
Each later inquiry excluded every initial proposal of its
predecessors. The following choices are ours.

1. **Correcting a fact or a word.** Executable plans and
   one-shot word storage independently converged on existing
   work. Transferring a bare relation needs to beat the
   written mapping. A logical certificate can certify the
   wrong premise. The proposal to generalize a correction
   narrowed to a preview targeting one observation or one
   interpretation. We declined the alternative of simply
   tagging assertions because source fields already exist.
   A stale-word test still needs rules for how long a term
   lasts. Keep the preview parked until an ambiguous target
   can be refused. Import the requirement to identify the
   exact statement affected by a change.
2. **What remains possible.** Predicting disagreement needs
   fresh questions. A difference between observers needs
   independent observations. Depleting a trust budget after
   a mistake and withdrawing dependent claims both repeated
   correction work. The surviving proposal moved from three
   examples to exhaustive evaluation over a declared small
   universe. This lets a person distinguish a denial from
   ignorance. It can fail on the source, the interpretation
   or the calculation separately. Choose this direction.
3. **Following an unnamed object.** Jointly naming a surprise
   requires a shared observation. Sequence errors need to beat
   a position lookup. Changing a price need not change the
   cheapest plan. A personal timeline requires longitudinal
   evidence and overlaps transfer. Routing by a table of
   phrases repeats an existing task and would constrain what
   a user can say. Tracking two identical objects after an
   obstruction is more interesting. Yet one more anonymous
   position need not identify either object. The [episode
   simulator](../experiments/paired_episodes.py) currently
   follows one body. Park this until there is a two-object
   observation contract. Import the need to preserve multiple
   compatible histories when an observation cannot distinguish
   them.

## One record for each view of a question

Freeze a manifest with exactly two named objects, each either
full or not full, and one named third party. Use all four
truth assignments. A claim concerns the same objects at one
instant. This bound makes every truth table reviewable by hand.
No inventory arithmetic or presumption that people are reliable.

A `possibility_record/1` contains the source manifest digest,
case ID, ordered source IDs and verbatim spans, view, query
object, accepted source IDs, deferred IDs with reasons, four
compatibility bits in manifest order, status, answer and witness
assignment IDs. The two views are what the user endorses and
what would follow if one designated report were added. No view
writes a fact. Keep each source's actual speaker, polarity and
force separate from its formula. A user assertion may contribute
a positive or negative literal, an inclusive disjunction or
an implication. A doubt constrains neither object. A named
report is deferred in the first view. The second view adds
only that report, visibly as an assumption. Each case has zero or
one report. With none, both views have identical results
under distinct view keys. Changing the source of one
assertion between the user and the named speaker leaves
its formula fixed. A denial of a
claim's credibility is outside the language. Refuse unsupported
or ambiguous acts before computing the table.

For each surviving assignment evaluate the query. Require one
of true, false or open. With no survivors return inconsistent
and no answer. Show two witnesses of opposite value for open,
all surviving IDs for a forced answer and no witnesses for
inconsistency. Use the first witness of each polarity in fixed
order. A second record cannot silently replace the first.

## Construction before code

1. Commit the source grammar, truth assignment order, view
   policy, case and query roster, expected examples and negative
   controls before implementing the checker. Separately author
   each source's four permitted bits and each expected view,
   answer and witness. Require independent review of wording
   against those labels. Freeze the resulting exact population
   and digests in a second commit before running a reader.
   Separate the evaluator input of source readings, questions
   and policy from the checker's private truth tables, expected
   views, records and witnesses. Freeze model hashes, the
   mapping into this grammar, supported source IDs and scoring
   before any inference. Existing single-amount readers do
   not establish support for a sentence about fullness with
   no number. Zero coverage or lack of independent labels
   leaves language interpretation untested. A missing source
   label also blocks the corresponding construction.
2. Require both queries in both views for every case. Include
   a forced positive, explicit negative, bare doubt, a report
   and its speaker change, a disjunction alone, a disjunction
   resolved by a negative, a contradiction and a two-way
   implication resolved by one literal. Include indistinguishable
   word inventories with different speakers and answers. An
   identical source without the report must also occur.
   Publish counts by outcome and view. No post-result omission.
3. Before scoring, run three controls. Always open, take the
   last mention, and treat all speakers as the user. A perfect
   control voids the need for the corresponding distinction.
   Require at least one separating case per control and at
   least one open case with identical words but different
   source assignments producing distinct view answers. Stop
   construction if any required contrast cannot be authored.
4. Only then build a finite evaluator and separate checker.
   Evaluate the supplied formulas by enumerating four rows.
   The checker intersects the independently authored bit sets
   and compares with the frozen labels. First compare every
   source's four bits before intersection. A second constraint
   could otherwise hide the mistake. Match the entire record
   keyed by case, view and query including both source lists,
   deferral reasons, bits, status, answer and witnesses.
   Require unchanged chat memory before and after every view. Check
   unique IDs, no missing or extra records and identical
   canonical replay. A self-computed digest alone is insufficient.
5. Before running either program freeze the literal corruptions
   and expected rejection stages. Cover dropping and duplicating
   a case, changing speaker, changing an explicit negative to
   doubt, accepting a deferred source, flipping one compatible
   bit, an incompatible witness, swapping views and returning a
   forced answer for inconsistent premises. Require every
   registered check to fire. A valid but wrong result is a
   failed experiment. A malformed input is a refusal.

Trust the manifest, independently reviewed readings and finite
rules only within this test. Treat model proposals and generated
reports as untrusted. No model gets expected bits, witness IDs,
case identity or future turns. Score proposed readings separately
on the declared supported subset with full denominator, errors,
declines and any unauthorized memory change. Keep an illustrative
dialogue outside the score. No claim about human intent, factual
truth beyond premises, open language, real devices or arbitrary
logical inference follows. A shared error in both authored
views can survive all mechanical checks.

Record construction status on the roadmap, the manifest and
control counts in the analysis, counterexamples in discoveries
and any missing contrasts or review in the backlog. Passing
would let us ask which clarification eliminates a real
alternative without changing an unrelated answer.
