# Which request did the receipt complete?

**Status — design only at v0.26.0.** The first experiment should use
virtual time and synthetic records exclusively. It has no device interface.
[Outside review record](../reports/design-direction-v0.27.json) ·
[Plain brief](../reports/design-direction-v0.27-brief.txt)

## The question a person could ask

“I changed my mind. Did the change take effect before the old request ran?”
A notice that arrives late might describe something that happened on time.
Equally, an operation accepted before a correction can take effect after
it. A person needs to know both what was actually reported and whether it
fulfills the latest request.

In [the existing conversation](../scripts/conversation.py) a second
reply can supersede a binding without losing the earlier one. The
[revision tests](../tests/test_conversation_runtime.py) check that history.
In [the scaling session](../experiments/natural_chat.py) a proposed reading
expires and the accepted change map can be revised. The
[calculator](../experiments/scale_chat.py) immediately recomputes its result.
Neither experiment has to distinguish an earlier effect reported late
from an effect that was itself late.

The [v0.26 third sample](../experiments/natural_predictions.md) exposed a related error. Agreement between two
readers left all 5, 5 and 4 learned mistakes intact. Both readers had
access to the same assumptions. An independent event history can answer
one narrower question even if they agree on the wrong reading. Does a
completion claim follow from the evidence available at the time?

## Why this direction survived

Three isolated inquiries each narrowed five ideas to one. In the second
inquiry the initial five repeated all the first inquiry's topics. They were
discarded and replaced before narrowing. Host sleep interrupted two
clients. The corresponding recorded replies came from the original
sessions. The receipt retains identifiers, digests and order. The
exploratory run lacking preflight hashes contributes no selection.

1. **What changed when the answer stayed the same?** A proposal to
   propagate corrections became an audit of which derivation supported
   an unchanged value. It needs independently tagged intermediate
   observations. A list of names and a final number could miss a
   substitution, but even a perfect trace would establish use in one
   derivation, never logical necessity. Transfer warrants and limits on
   applicability converged on a requirement for someone to attest to
   physical assumptions. There are no such attestations. Detecting a
   shared source of agreement needs reliable source coverage. Showing
   alternative readings overlaps the existing confirmation prompt.
   Retain only the lesson that equal-looking outcomes can differ in origin.
2. **Which action was superseded?** Reporting state changes risks calling
   something unchanged when nobody measured it. Checking the boundaries
   of a finite world alone is a membership test. A comparison of worlds
   differing in one input shows sensitivity only. Reaching an apparent
   fixed point in observed states is insufficient to prove closure.
   Separating observation time from action time survived. Under pressure
   the lead acquired explicit action identity, because timestamps alone
   cannot identify which request a completion belongs to.
3. **Which words mattered?** A requirement to cite the speaker's words
   became a controlled replacement of one span with a neutral phrase
   and a competing value. Duplicated cues and grammatical changes can
   confound that test. It needs independently checked replacements.
   Invented names need an author's counterexamples before claiming the
   intended scope. Internal assumption disclosure overlaps refusal
   explanations. Translating quantities for confirmation is already
   present. Exhaustive labeling of unknown claims lacks a closed set of
   claims. None supplies independent evidence about a completed action.

The choice supersedes the [incumbent declaration repair](DESIGN-repairable-refusal.md)
as the next experiment because even a correctly admitted and subsequently
corrected request can be misreported. Minimal edits of refused declarations
cannot test that failure. Keep the original corpus and construction
prerequisites attached to the park. Suspend the habit of treating an
accepted turn as the end of the scored example for this pilot alone.

## One record per history and report time

The proposed `completion_evidence/1` is a canonical UTF-8 JSON object.
The outer verifier attaches `case_id` and `source_sha256` after scoring.
The report contains `report_time`, the effective `request_id`, an array
of visible events, and a judgment triple for each issued generation.
Every time is a nonnegative integer virtual second or a required null.

For the pilot fix one request with exactly two generations, issued at
0 and revised at 30. A trial may end before revision. Each issue maps
one immutable request generation to one distinct action ID and a
nonempty set of targets from the sealed inventory. Both generations
can name the same targets. The latest observed issue is current. Set
`request_id` to its local generation number, one or two. Name the
corresponding actions A and B in that order.
Use these exact event shapes, with no extra fields.

| Status | Identity | Non-null time besides observation |
|---|---|---|
| issued | new action ID, parent null | issue time 0 |
| revised | new action ID, previous ID as parent | revision time 30 |
| accepted | action ID null, issued parent ID | acceptance time |
| applied | action ID null, issued parent ID with matching acceptance | effect time |

Each event carries `status`, `action_id`, `parent_action_id`, `targets`,
`issue_time`, `revision_time`, `acceptance_time`, `applied_effect_time`
and `observation_time`. Times not named by the row are null. Every receipt
must exactly match its parent's targets. Permit at most one event of
each receipt kind per parent. Validate the issue, acceptance and effect
times in that order for each parent. Issues are observed immediately.
Within each generation receipts arrive in order, no earlier than the
occurrence they describe. Across generations an older application may
arrive last. Reject missing fields, orphaned parents, malformed times,
duplicate or contradictory events and unknown targets. A late application
of the superseded generation remains valid audit evidence.

Compute three separate labels for each visible generation at report time.

1. **Occurrence** is the last evidenced stage, one of scheduled,
   accepted or applied. Absence of application means no recorded effect.
2. **At application** is unobserved without an applied receipt. For the
   original generation it is current before revision, superseded after,
   unresolved at equality. For the replacement it is current if strictly
   later than revision and unresolved at equality.
3. **Completes current request** is true only for an observed application
   with a matching acceptance, current both at application and at report.
   Otherwise false, including unresolved ties. Never turn a superseded
   effect into a claim that nothing happened.

Observe acceptances immediately in these examples. For a feasible
identity pair, issue the same targets twice. Accept
generation one at 10 and two at 35. In otherwise equal histories use
one effect at 40 observed at 45, with a different parent in each.
At report time 50 only generation two can complete the current request.
The reporter at 39 must see identical inputs and give identical answers.
For a time pair, use just generation one's acceptance at 10 and
an effect at 20 or 40 observed at 45. Both leave the current request
incomplete at 50. Only the latter occurred after supersession.

## Construction and falsification

1. **Seal first.** Commit a finite manifest, all expected labels by
   history and report time, the event ordering policy and independent
   case authorship before implementing the checker. Hash canonical LF
   inputs. Reject a missing or duplicate key, an empty population, and
   any later changes to the sealed cases. The exact size is set by that
   manifest and recorded before measurements. Existing development
   examples cannot become fresh evidence. Missing independent labels
   stop construction. Human uptake is separately untested.
2. **Require discriminating pairs.** Include an old action accepted
   before revision that applies after it, and its counterpart applying
   before revision but observed afterwards. Hold acceptance, report,
   observation and revision times fixed. Also require a pair with the
   same times and targets but different parent identity, a tied-time
   example, acceptance without application, and reports immediately
   before and after observation. Include a valid current completion.
   These requirements each isolate a distinct field. If any is
   infeasible or if the labels do not separate the specified contrasts,
   stop before scoring.
3. **Separate evidence.** The simulation produces immutable event rows.
   A second program reads the sealed input and raw events, with no import
   of the proposer or its derived verdicts. Require exact equality of
   case and report keys, event identities and payloads visible by each cutoff,
   and every expected judgment. Bound work to the committed histories
   and prefixes. No open-ended search. Trust the synthetic clock, label
   source, original event record and identity assignments. Distrust the
   reader, proposed plan, derived times and explanation.
4. **Run blind controls first.** An acceptance-only rule compares
   acceptance to revision. An arrival-only rule substitutes observation
   for application. An identity-blind rule compares targets and times.
   An always-incomplete policy must fail the current completion. If
   any control reproduces all the relevant labels, this population
   fails to demonstrate the additional distinction. Publish the cells
   and withhold the claim. Require executable corruptions of the parent,
   timestamp, targets and population, including replacing one row by
   a duplicate of another. Each must cause a rejection or the exact
   changed judgment specified in advance.
5. **Judge without retries.** Require every clean label to agree and
   every corruption to be detected. An incorrect completion or missed
   positive is an unfavorable result on this population. A missing
   contrast, missing independent labels or a perfect blind control is
   a construction failure. Record both. No aggregate accuracy can
   compensate for either.

### Information available and controls

The input builder materializes only events observed by the cutoff.
Canonicalize IDs locally by issue order and targets by sorted name.
Sort equal observation times by issue, revision, acceptance, application,
then generation. Supply that prefix and the cutoff alone. Never expose
case identifiers, global IDs, event serial numbers, source hashes,
unobserved fields, filenames, manifest order or expected labels. Run
each trial without state shared across histories. Require identical
answers for identical prefixes with different suffixes. The independent
verifier alone joins each result to its source history and labels.

Freeze four projections and their prediction rules before measurement.
The first two predict the **at application** label for the original
generation on paired histories with an observed effect and revision.
Both see revision time and one candidate time only. Compare acceptance
time or observation time respectively to the revision, using the same
before/tie/after rule as the full checker. The third predicts the
single **any current completion** bit on the identity pair from visible
times, statuses and target sets with all identities removed. It counts
any applied event after revision with current targets and an earlier
acceptance of those targets. The fourth sees nothing and always returns
false on the same pair. Never combine axes when judging the controls.

For each projection group the prespecified examples by equal visible
input. Sum the largest gold-label count per group and divide by the
total to obtain its best possible deterministic accuracy. Publish
these ceilings before running the reporter. A missing collision across
distinct labels or a perfect score invalidates the contrast. A perfect
score above that ceiling indicates leakage or an instrument defect.
These are constructed witnesses of information loss, never estimates
of how often a distinction matters. The reporter still owes exact
agreement with every independent clean label.

The seal must name every corruption, its literal field edit, the stage
that should detect it and the exact refusal code or changed label.
Execute the edits. Separate malformed event rejection from a valid
history on which the reporter was wrong. Neither can stand in for
a missing positive control.

A passing check would justify a bounded claim about simulated reports.
It cannot establish human intent, clock synchronization, trustworthy
hardware receipts, or unobserved effects. A fabricated timestamp in a
trusted source could pass. The first pilot must keep the correction
fixed. Only a later study should vary the language while holding the
event history fixed.

Record scheduling in the roadmap, the sealed denominator and complete
control table in ANALYSIS, new counterexamples in DISCOVERIES and
unsatisfied construction requirements in BACKLOG.
