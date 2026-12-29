> **Closed at [v0.30.0](RELEASE-v0.30.0.md).** The shared Rust session
> shipped. The [triage](TRIAGE-v0.30.md) says where each item went. The
> lesson test (§2) continues as [v0.31 §3](ROADMAP-v0.31.md) and the open
> owner work (§1) as v0.31 §4. Passage lookup (§3) and corrected requests
> (§4) are parked in the [backlog](BACKLOG.md).

# Roadmap v0.30 — Did my lesson change the answer?

[Release](RELEASE-v0.29.0.md) · [Audit](TRIAGE-v0.29.md) ·
[Design](DESIGN-did-the-lesson-matter.md) · [Review receipt](../reports/design-direction-v0.30.json)

Build the [shared Rust adjudicator](OPERATING-PLAN.md) first.
Use the lesson histories for its first workload. Preserve the v0.28
composition as a fixed contender. Keep one [chat](../chat.py) and
one [evaluation](../evaluate.py).

**Historical replay complete.** [Six configurations](adr/0169-historical-agreement.md)
now have independent receipts and frozen typed answers. Even six
matching answers gave ten wrong language results. Restore the
alternatives suppressed before selecting an action.
The unit of progress is a conversation a person can finish.
Start at [the evidence](CAPABILITIES.md). Of 1,250 public language
questions the default got 17 right, the composed experiment 328
and the frozen reference 358. All 500 typed expressions passed
in the first two systems. On new matched assignments the latest
reader got no complete pair through chat. Keep that loss visible.

## 1. Follow a word to the right owner

**Construction complete.** [ADR 0166](adr/0166-lesson-use.md)
froze eight situations and 192 distinct histories. Two independent
readers agreed with the keyed implications on every history.
The resulting labels are sealed separately from the capture path.
**Diagnostic complete.** Zero correct numbers of 160 in each of
22 assemblies. Across the six frozen vocabularies 24 of 32
opposite-meaning pairs collided. History-wide repeated IDs
separate all 32. Preserve the raw occurrences and test structural
links before fitting another reader.

**Prerequisite for §2.** Before fitting anything else, establish
what can reach an answer. Keep original spans and local identities
across messages. Compare the current input, a repeated-word ID,
literal spelling and an external relation. Test unfamiliar labels
separately from words with opposite meanings. Pair each known
dictionary entry with missing, shuffled and conflicting evidence.
A repeated label can connect two observations. A new ID cannot
choose between “won” and “lost”. Measure what each stage loses
from recognition through the decision to store the observation.

Start with the [opened failures](adr/0163-matched-cues.md).
Qualify each proposed assignment with owner, action, recipient,
observer, amount, item, unit, time and source. Compare unchanged
possession, exchange, cancellation and hypothetical exchange from
the same opening. Audit both people. Separate a revision from a
new event or another project. Test withdrawal, clarification,
recovery and the case where no question was asked. Check all
writes, acknowledgments and explanations after a detour or reset.
Use new authors for a claim of progress.

**Still open.** Keep [the owner decision](DESIGN-whose-box.md).
When either box gives eight, answer. When the answer depends
on which one, ask and try both replies. When neither capacity is
known, say what is missing. Require both statement orders, both
properties, independent changes to the other item and the original
refusal probes. Preserve [Jo's two views](../experiments/possibilities/README.md)
and the distinction between a report, an endorsement and an
assumption. Count a quantity stored under a denial as an error
even if no answer reveals it. No live write privileges follow.

## 2. Test a lesson inside a conversation

**First open comparison complete.** [ADR 0168](adr/0168-disputed-bindings.md)
got 140/160 with the shared Rust adjudicator. Immediate monotone
pairing tied every answer with fewer checks. Zero explained groups
once the question must concern the right owner. No live activation.
Next require evidence capable of distinguishing reversed links.

**Early role scores measured.** [ADR 0171](adr/0171-early-evidence.md)
found all 160 numbers when the neural tagger broke ties. The length
control tied it. External grammar identified 24 of 32 relevant
questions. All arms missed ten new answerable questions spanning
separate messages and mixed units. Preserve transfers and individual
occurrences across those messages before collecting new authors.

**Design only.** [Did my lesson change the answer?](DESIGN-did-the-lesson-matter.md)
is the next test of §1. Teach two new names for colored marks.
Swap the meanings, swap clause order, leave the lesson out or
teach something unrelated. Ask each person’s question again with
the assignment given directly. Require the answer to change only
when the actual mapping matters. A correct “Why?” should cite
the lesson, assignment and rate that the reply used.

Freeze construction before collecting the 192 diagnostic histories.
Test equal-information shortcuts, the supplied-role ceiling and
the existing assemblies before building a successor. If the text
control wins, keep it and record what the model still has to learn.
A broken population cannot support a language score. Use the
separate locked population for a later comparison. Report every
group and preservation failure. A hidden trace cannot substitute
for a correct visible explanation.

**Acceptance in chat.** Keep ordinary conversation available
alongside calculations. Try “Jo thinks my glippet holds six. Mine
actually holds four.” After a topic change ask what Jo thinks,
what the limit is and how the assistant knows. Include listener
reversals, bystanders, quotations, uncertainty, denial, competing
objects, missing evidence, undo and reset. Repeat the cookie
conversation with an imagined share, real supplies and missing
baking time. Preserve friendly first-person replies without
inventing facts or preferences. Measure whether people recover
from a clarification, how many turns it costs and where they give
up. Human performance remains untested.

**Before changing a default.** Keep all 1,750 public questions,
16 scripts and [the conversation suites](CAPABILITIES.md#replay).
Seal inputs, checkpoints and scorer before fresh blinded trials.
No task-specific routing, required generator or added phrase rules.
Compare symbolic, neural and combined outcomes, each seed and
the complete assembly. Count correct and wrong replies, unsupported
writes, abstentions, unscored outputs, coverage, regressions,
memory, training cost and cold, median, tail and per-success time
on each device. Match information, format and retries for the
language model. Report each task and whole groups separately.
Keep a reference, reproducible weights and rollback. Require
three seeds for learned claims. Ordinary chat remains the baseline.

## 3. External knowledge and transfer

**Dependent on §1.** Require a selected passage, revision and
supporting span before using a retrieved relationship in §2.
Test two recipes with identical units and different rates, a
missing price and a missing time. Compare literal lookup, the
[two encoders](adr/0082-embeddinggemma.md) and a reranker that
distinguishes direction. An associated word only suggests a reading.
Keep a session lesson separate from externally verified information.

**Parked until the same roles survive.** Use a recipe, a mathematical
ratio and a simulated inventory to express one episode. Require
independent and broken pairings, random and exact controls, target
labels saved in both directions and retention on earlier tasks.
Compare separate fits, shared features, frozen adapters, joint
training, replay, distillation and selective isolation. Preserve
the [earlier measurements](TRANSFER-RESULTS.md). Reopen document
collection, a vector service or permanent memory only with source
authority and measured need. Keep the formal prompt and HTTP
experiments separate until they pass joint state and restart tests.

## 4. Which corrected request completed?

**Independent and awaiting construction.** Keep the [design](DESIGN-corrected-requests.md)
and [original controls and predictions](ROADMAP-v0.27.md#1-first-establish-what-the-record-can-distinguish).
Freeze independent event histories, identity and effect-time
contrasts, ties, cutoff labels and literal corruptions. Publish
the four projection ceilings before a reporter. A perfect blind
control voids its distinction. Compare the reporter and an
independent verifier on every visible prefix. Conversation edits
and timing alone establish neither receipt nor authority to act.

## 5. Shorten verification and qualify Rust replacements

**Parallel prerequisite for frequent iteration on §2.** Measure
from launch through publication and fresh download verification.
Target 5–15 minutes. Keep full discovery, seven ledger checks,
review and asset verification. Account for overlaps, retries and
skips. The [fixture measurements](adr/0164-fixture-costs.md)
point at repeated corpus construction. Isolate the shape search
and retain the original order, ties, numeric types, budget fallback,
poison checks and deterministic rebuilds. Compare the cost of
a complete operation including the Python boundary.

For [staging](WRITE-BATCH.md), attribute the time outside matcher
loads to validation, digests, cloning, subprocesses and cleanup.
Measure filesystem work separately from CPU. Compare isolated
workers with ordinary same-revision discovery in both orders.
Check dependencies by changing each one, including rule settings,
permissions, failures, fixture paths, rollback and receipts.
Reject a shortcut on an unexplained difference. Require evidence
and review before a gate change.

Apply the [replacement contract](DESIGN-context-and-successors.md)
to [native inference](READER-STATUS.md). Profile whole replies,
compare a cheaper Python control and require numerical, behavioral,
fallback, state and error parity. Keep source pins, qualification
and an immediate rollback. Neither a faster inner loop nor a
formal encoding establishes a better conversation.

[Backlog](BACKLOG.md) holds the deferred question-direction,
source-family audit, older parks and their triggers. Record
results in [analysis](../experiments/ANALYSIS.md), surprises in
[discoveries](DISCOVERIES.md) and actual integration in the inventory.

## Split measurements and ownership

[ADR 0172](adr/0172-split-quantities.md) recovered seven of ten
open answers including both alias and equal-value reversals.
None of 19 answerable questions survived on 24 fresh histories.
Reopen number attachment and scope before proposing another
whole-session contender. Measure the unchanged assemblies too.

[The train-only attachment study](adr/0173-attachment.md)
linked 72/72 numbers on the 24 opened misses and recovered
22/24 full unit links. Keep its ten checkpoints separate from
the v0.29 cut. The next hurdle is binding actions and authority.

[Ownership evidence](adr/0174-ownership-evidence.md) recovered
nine of 19 on those opened cases but none of 28 on fresh ones.
The graph silently required a direct amount. Let every amount
find its own conversion path. Retain the more conservative
decision, the earlier alias reader and both inquiry panels.

[Separate unit paths](adr/0175-quantity-routes.md) recovered
4/30 strict answers on fresh histories and two complete pairs.
Five more correct numbers lost part of the requested unit.
Keep the decision outside chat. Test full referring expressions
and distinguish current from proposed assignments.

[Full units](adr/0177-unit-expressions.md) recovered five earlier
fragments with shared text. All 32 new cases went to clarification
in the primary. Preserve the control that gave 20 strict answers
and test whether grammatical role evidence can distinguish an
introductory list from a competing assignment.

[Reviewing ownership claims](adr/0178-mention-claims.md)
gave 12/20 strict answers on fresh histories and preserved
zero wrong answers there. The direct check tied the bounded
request. Filtering got 16 but still failed on earlier conflicts.
All ten new conflicts hit the proposal limit. Test whether
the reader can distinguish opposing claims from repetitions
before the frame limit. Keep conditional output outside chat.

[Comparing two reports](adr/0180-source-pairs.md) before
the full assignment product found eight of the ten older
oppositions. It reconstructed both readings on 18/32 new
histories. Six of ten proposed questions ignored an existing
resolution. Test scope and source authority independently of
word order, with the conditional readings frozen.

## Share the working operations

[ADR 0181](adr/0181-shared-kernel.md) exposes the lesson and
historical decisions in a Rust library. Four streams preserve
observed output sets, with 1,358 changed multiplicities. Keep all
six until live contributions are measured. Track [Python migration](CONSOLIDATION.md)
and use the [operating plan](OPERATING-PLAN.md#handoff-after-the-shared-library-extraction)
for the interface and disputed-source trials.

## Verification in parallel

The [two-worker trial](adr/0176-parallel-staging.md) cut the
guarded staging module observation to 399.296 seconds on the
earlier cut. Native requests nearly doubled. The [corrected
release](adr/0179-discovery-intervals.md) took 12,266.004 seconds
through verified download. Over 46 minutes preceded that module.
Time the earlier census and analogy groups in isolation next.
Preserve ordinary discovery, review and ledger requirements.

## Which source governs?

[ADR 0182](adr/0182-report-frontier.md) implemented a resumable
typed dispute. Checking scope first used 136 calculations versus
160 with the same outcomes in 288 constructed cases. Four needed
clarification. A change in assignment alone flagged 144. Learn
which report is live from independent evidence before allowing
the experiment to interrupt a real conversation.

**English probe complete, use withheld.** [ADR 0183](adr/0183-source-scope.md)
resolved four of six needless questions on the opened cases but
silently picked a side in two genuine disputes. With supplied
boundaries the neural reader got 13/24 fresh pairs and the linear
comparison 16. Test which evidence to look for first without
letting a priority score establish a fact.

**Search implemented, ranking failed on reversals.** [ADR 0185](adr/0185-scope-agenda.md)
uses a bounded Rust inquiry and an independent evidence verifier.
All five orders missed all twelve complete contrasts at rank one.
Keep source positions and numeric fields before interpreting a rule.
[The fixture audit](adr/0184-fixture-costs.md) recovered all 44
release outcomes. Time retrieval against the unchanged baseline.

**Retrieval shadow complete.** [ADR 0186](adr/0186-exact-retrieval.md)
preserved all 40 selected source indices and distances. Correcting
summation restored the last two floating-point steps of the mean.
Next test the entire module and rollback, keeping corpus generation
and independent specializer verification live.


**Next milestone — one live conversation.** [The operating plan](OPERATING-PLAN.md)
now requires ordinary chat and both HTTP transports to reach the
same Rust session, from words to verified consequences and the
following turn. [Ordered evidence](adr/0189-ordered-evidence.md)
preserves all twelve source contrasts, with selection unresolved.
The [qualification change](adr/0188-qualification-bridges.md)
preserved all 14 live fingerprints. The [analogy trial](adr/0187-analogy-module.md)
saved 124.695 s on one module. Keep the full gate in force.


**Live route implemented, generalization failed.** [ADR 0190](adr/0190-live-session.md)
connected plain chat and both live HTTP routes to the shared session.
Twelve opened calculations worked. All 32 blind ones and three needed
clarifications failed. Keep the milestone open. Expand grounding in
this same session and test again on independently authored turns.


## Live conversation through both user interfaces

**Partial.** [One Rust operation](adr/0190-live-session.md) now
runs from raw dialogue through checked conditional answers on the
qualified prompt, Chat Completions and Responses. The [first repair](adr/0191-grounded-followups.md)
recovered 4/32 opened numbers and missed all 33 new ones. Resolve
unit references in the same session, revisit unsupported links,
and move the remaining Python adapter decisions into Rust. Require
fresh conversation successes before extending the claim.


**One fresh owner switch.** [Quantity references](adr/0192-quantity-references.md)
recovered two opened pairs, 3/19 fresh parallel answers and
0/16 unrestricted. Keep the failed source dispute and the
unanswered corrections in the next live comparison.


**Adapter decisions integrated.** [Direct and hosted clients](adr/0193-session-adapters.md)
kept all 325 earlier outcomes across 51 sessions. The next
language test must follow the disputed source through clarification
and on to the other owner. Recheck every answered pair.


**Source choices integrated, broad goal open.**
[Same-turn alternatives](adr/0194-owner-claims.md) now distinguish
Lina's reports and leave Oscar independent. The first new set
exposed a stale numerical coincidence. [Reporter selection](adr/0195-reporters.md)
fixed that and finished 1/12 independently authored histories,
5/48 numerical targets and 1/9 genuine ambiguities. Zero of
32 freer numerical targets. Keep all cases in the shared evaluation.
Next trace the rate, missing repeated units, changed quantities
and custody through ordinary conversation, including the next
turn, with each rejected hypothesis still inspectable.

**Partial.** [Written amounts](adr/0196-written-quantities.md)
now survive in confirmed frames, including a second person's
follow-up. Replaying 99 spellings did not predict success in
independent conversations. Zero of 44 numerical targets after
key review and zero of 16 in a separate narrower diagnostic.
Next compare rate and request interpretation jointly on the
ordinary route. Measure results before and after each gate,
including how many correct candidates were lost.

**Partial.** [Joint grounding](adr/0197-requested-head.md)
at `ca67d52` recovered 14/16 opened answers with and without
the neural check. Both earlier cuts and the new one deferred
all 28 new numerical questions. Next protect the ordinary
prompt from multiplying a statement of rates and recover
complete nominal alternatives before choosing the relation.
Keep the independently measured fallback separate.


**Partial.** [Distributive evidence](adr/0198-rate-premises.md)
prevented ten unsupported prompt replies and supported eight
opened calculations. No success on 17 fresh numerical targets.
Next ground an implicit single unit and preserve competing
quantities before multiplying. Carry the same extraction into
the multi-clause batch, rate and portion request. Preserve
full-batch questions after hypothetical portions.


**Partial.** [Implicit units](adr/0199-singular-distribution.md)
recovers a three-turn request, clarification and changed
amount on opened material. No numbers in either independent
round. Stop extending fixed positions. Test learned relations
between quantities, their governing predicate and the requested
output across clause and turn boundaries. Use the same
ordinary session for the batch, the portion and the whole
again. Protect prior fallback answers.


**Partial.** [Argument links](adr/0200-argument-links.md)
recover 16 → 3 → 16 eggs across the prompt and both APIs.
Three intervening social replies still defer. Fresh 0/27.
Next retain an unfilled activity and allow the question
to bind its quantity. Check both the decision to calculate
and the requested object before legacy execution.


**Partial.** [Request amounts](adr/0201-request-amount.md)
restore all three moved inputs and four split-turn answers.
Only one opened miss recovered, zero of 26 new numbers.
Measure which quantities, predicates, complements and requests
survive on natural single-clause rates before choosing a plan.
Prevent a deferred statement from opening a legacy calculation.
Keep the first question and subsequent corrections under test.

**Partial.** [Legacy openings](adr/0202-legacy-request.md)
withhold four wrong and one unsolicited calculation. Preserve
both correction controls. Lose 54 tarts on fresh wording
and miss all 20 numerical targets. Bring single-clause rates
and their corrections into the native session before selection.

**Partial.** [Distributed events](adr/0203-distributed-events.md)
recover 54 → 63 on the opened bakery dialogue and 30 versus
45 after batch selection. Still 0/29 fresh numbers, including
multiword units and existential quantities. Compare a learned
noun group and quantity proposal with cheap alternatives before
the action test. Keep sentence scope, prior choices, correction
sources and ordinary prompt delivery visible in that comparison.

**Partial.** [Counted groups](adr/0204-counted-groups.md)
retain a second noun, distinguish item categories and keep the
quantity separate from the actor. All 31 fresh numerical targets
and two ambiguities missed. Move the next comparison upstream
to grammatical relations across sentence frames. Test whether
the same plan survives changing which noun comes first. Separate
the predicate change from number spelling, keep multiple
possible subjects, and measure follow-up losses in ordinary chat
and both real HTTP paths.

**Partial.** [Counted arguments](adr/0205-counted-arguments.md)
recover the order comparison, leave every fresh number
unanswered and cost three earlier hits in the legacy path.
Prioritize the link between an action and its contents. A
question can identify what to count while leaving the action
itself uncertain. Check a second source of evidence before
asking the speaker. Test what survives the next transfer,
correction, owner change and hypothetical. Keep all three
interfaces in the measurement.

**Partial.** [Conditional contents](adr/0206-complement-evidence.md)
restore the sandwich answer and allow the speaker to resolve
either reading. Zero of 45 new numerical questions and six
required clarifications. Test shared partial representations
of both premise and request before another lexical extension.
Keep the evidence of who owns the container, where an object
is located and whether an action was asserted.

**Partial.** [Quantity and location anchors](adr/0207-partial-bindings.md)
retain distinct owners and three more earlier numerical answers.
Both independent sets still gave zero. Make direct observation
independent of the eventual operation. Recall a single count by
location, contrast with a second place, then aggregate only if
the two sets are independent. Test the same raw inputs against
both the distribution and direct-count interpretations.

**Partial.** [Reports by place](adr/0208-scoped-observations.md)
recover the two lemon counts but none of 38 fresh targets.
Prioritize learned joint attachment over adding more complete
sentence forms. Measure how often all required edges survive,
including conflict, uncertainty and correction, on histories
that neither the trainer nor the implementer supplied.


**Live on qualified builds.** [Standalone arithmetic and logic](adr/0210-ordinary-expressions.md)
now reach all four surfaces. [Joint span training](adr/0209-learned-bindings.md)
helped on controls but all 24 fresh openings lacked a complete
whole-turn proposal. Move from one tuple per clause to typed
argument links, preserving independent and unresolved evidence.
Require a new blind comparison including short single nouns,
coordination, corrections and relative modifiers. Retain prior
checkpoints, standalone expression parity and public language scores.


**Partial.** [Anchored arguments](adr/0211-anchored-arguments.md)
are live on qualified builds. 47/48 independent local edges,
23 new open answers and seven needed clarifications. No fresh
dialogue answers or clarifications. Trace the first failed check
for shared locations and restricted noun phrases. Keep both
attachments until independent evidence distinguishes them.

**Partial.** [Rechecked attachments](adr/0212-evidence-recheck.md)
recover four earlier answers. The narrower site can be confirmed
or changed while retaining the other count. No fresh answers.
Next test continuity from qualified items to a category question
and back to a restricted item. Distinguish overlap, independent
reports and actual changes. Measure the whole history.


**Partial.** [Group questions](adr/0213-group-questions.md)
recovered two earlier numbers and four on an open development
panel. Zero fresh. Disentangle the evidence needed to count by
property from that needed to count by site. Trace lost bindings
from the three readers through the shared adjudicator, then
check reversals and the following turn on all four surfaces.

## Recover the earlier wins

**Open.** Bring the best Python readers into the one Rust session
as proposers whose suggestions are checked against the conversation.
The [milestone](OPERATING-PLAN.md#milestone--recover-earlier-wins-through-the-shared-adjudicator)
has the rules for measuring, installing and retiring each one.
Start with [totals](adr/0215-checked-totals.md).

**Partial.** Totals across sentences and turns are live on qualified
builds, and an unread question no longer erases earlier reports.
Zero of 47 fresh numbers. 32 of 33 fresh reports are refused before
the question arrives.

[One claim per amount](adr/0216-claims-per-amount.md) keeps 20 of 42
statements from a new author and answers 4 of 37 numbers, none wrong.

[More report and question forms](adr/0217-everyday-report-forms.md)
reach only 4 of 33 with another author. Older assemblies tested as
checked proposers add 2 right and 8 wrong, so none is installed.

[Keeping amounts beside unread words](adr/0218-keep-what-was-read.md)
gains 5 of 117 and lets a wrong answer through, so it is not installed.

[Matching a question to held amounts by elimination](adr/0219-questions-by-elimination.md)
is installed: 40 of 117 on opened sets (was 30), and 3 of 35 from a new
author (was 1), none wrong. Older readers fail as choosers too.

[Keeping amounts through unread questions](adr/0220-remember-through-questions.md)
gains 0 of 152, so it is not installed. The limit is reading free
questions, not memory. It exposed 3 wrong answers, now fixed.

[Every experiment file is now sorted](adr/0221-experiment-audit.md).
Four of 586 are replaced by the session. py2many is not a faster path.

[Matching questions by meaning](adr/0222-questions-by-meaning.md) with a
small encoder does no better than taking the latest amount. Not ported.

[Lost reports are sorted by cause](adr/0223-why-reports-are-lost.md).
Next: decide each word's role from its sentence, which both the report
and question readers need.

[Word roles from the sentence](adr/0224-word-roles-in-the-session.md) are
in the live session: 45 of 152 opened numbers, none wrong.
[Scaling questions](adr/0225-scaling-laws-in-the-session.md) now work in
both APIs.
