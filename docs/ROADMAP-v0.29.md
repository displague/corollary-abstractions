> **Closed at [v0.29.0](RELEASE-v0.29.0.md).** The inventory,
> shared runner, supplied-view checks, reset cache, qualified
> native comparisons and checkpoint verifier shipped. The
> [audit](TRIAGE-v0.29.md) records the failed replacements.
> The remaining owner, question and intent work in §§1–2
> continues in [v0.30 §§1–2](ROADMAP-v0.30.md). §3 awaits
> source roles in §1. §4 remains independent. §5 keeps full
> verification while measuring faster alternatives.

# Roadmap v0.29 — Whose box, and does it matter?

[Previous release](RELEASE-v0.28.0.md) · [Audit](TRIAGE-v0.28.md) ·
[Decision](DESIGN-whose-box.md) · [Independent reviews](../reports/design-direction-v0.29.json)

## Current priority — one measurable conversational system

**SHIPPED for evaluation.** The [capability audit](CAPABILITIES.md)
and `python evaluate.py` first compared four fixed assemblies on 1,876
histories each. The [composition](adr/0152-recover-edits.md)
restores two earlier edits and keeps the personal cookie answer.
It still gets only 2/24 numeric answers on new rate-first histories
and gives four unsupported numbers. Keep the default.

**MEASURED.** A [deferred reader](adr/0155-remember-rates.md)
got 5/24 fresh answers and 4/24 with units. The order control
got 16/24. Keeping mention order fixed exposed [zero complete
pairs](adr/0157-order-contrast.md) for the panel and that control.
That comparison covered ten configurations on 1,932 histories.

**PARTIAL.** The [occurrence verifier](adr/0158-disputed-evidence.md)
withheld the stale 56. On new correction quartets it cut wrong
answers from seven to one and unsupported numbers from seven to
three. Correct fell from 12 to eight. All 18 fixed assemblies ran
through 1,964 histories. Keep ordinary chat unchanged.

**MEASURED.** [Decoding](adr/0160-owner-failure.md) and disagreement
explained 13 of 18 missing owner mappings. Excluding [absent
people](adr/0161-candidate-mask.md) raised exact mappings from four
to eight with supplied units. The masked panel solved zero complete
matched-order pairs through Chat. Keep the mask as a control.

**MEASURED.** The [new owner reader](adr/0162-learn-assignments.md)
got four complete reversal pairs in chat, up from two. It also
lost two old answers. [Matching the recipient cues](adr/0163-matched-cues.md)
exposed lost word identity and missing distinctions. The runner
covers 22 whole configurations across 2,032 histories each.

**NEXT.** Restore repeated-word identity and distinguish words
that change the relation before fitting additional checkpoints.
Test whether the intent reader lets correct links reach chat.
Isolate changes to the same event from another person's or another
project's quantities and from withdrawal. Test new conversations,
preservation and recovery as well as direct corrections. Measure a
Rust replacement only after the same semantic contract works in
the reference.
Continue §5 in parallel and keep §4 independent.

## 1. Check the conclusion before asking for clarification

**SHIPPED for supplied readings.** The [two-view check](../experiments/possibilities/README.md)
got all 64 conclusions and rejected nine planted corruptions.
Ignoring speakers got 55. A report can establish what Jo said
without establishing that a box is full. This comparison supplies
the premises and measures no English.

**PARTIAL.** [When does it
matter whose box you meant?](DESIGN-whose-box.md) A chat partner
should answer if either interpretation gives eight, ask if one
gives five, and acknowledge missing data if neither has a known
capacity. Test the same ambiguous question across those three
situations. Vary an unrelated item's state independently. An early
design let a reader win by looking only at the other item.

The [joint reader](adr/0096-joint-reading.md) solved 408/420
turns and 40/45 paired cases on two new populations. It still
failed refusal tests on earlier populations. The controlled test
supplies the intent. Keep both continuations, unrelated-item
changes and independent refusal probes. [Ordinary chat](adr/0099-session-questions.md)
could mistake a capacity for the number present. Keep writes disabled.

## 2. Answer the question that was asked

**PARTIAL — recognize who made an observation.** The
[observer reader](adr/0113-observer-roles.md) accepted 22 of the
32 earlier observations, up from six. On 128 new sessions it
answered 49 correctly against 13 for the previous reader and
85 for Qwen after review. Two unsupported edits and a new
forbidden explanation prevent replacement. Rust preserved all
recorded traces across three new word fits and their shape controls
at the sentence level. The linked panel fell from 7.39–7.80 to
1.61–1.68 ms per four-turn median.

**SHIPPED for the experimental observer.** Returning [five
guarded votes from Rust](adr/0115-native-vote.md) lowered the
four-turn median a further 52–55% across two writers, preserving
all source histories, 1,750 public replies and 16 scripts.

**PARTIAL — keep the words that change the claim.** The
[external dictionary](adr/0116-verb-transfer.md) classified 56/64
user judgments on held-out words. The selected Chat reader got
60/128 right against 52 with no lookup, 58 with shuffled scores
and 91 for Qwen after review. Rust reproduced all the new traces.

**SHIPPED — refresh external formulas on reset.** The
[one-entry cache](adr/0117-law-refresh.md) saves 71–73% of median
reset time while rereading every source and isolating sessions.

**SHIPPED — skip unused forward steps.** The [Rust choice
reader](adr/0118-forward-padding.md) retained the backward pass
and every guarded decision. It cut median four-turn time by
8.9–9.3% on the first judgment study.

**PARTIAL — recognize the opening facts.** The [joint fit](adr/0119-initial-facts.md)
rose from 60 to 88 on the opened writer but fell from 24 to
22 on new stories. It found 20/36 non-adjacent user verbs.
Only four of 32 opening observations had the right roles and
eight proposals entered memory as bad assertions.

**PARTIAL — preserve the whole reference.** [Supplying the openings](adr/0120-counted-or-container.md)
raised 22 to 80 right. Full frames left all 32 sessions about an
owner with two similar objects unanswered. [Two noun pointers](adr/0121-counted.md)
found both the item and container on 29 and 30 of 32 standalone
sentences. Moving one suffix broke all 23 controlled readings.

**PARTIAL — identify the counted object.** [Independent word
endings](adr/0122-balanced-items.md) recovered 20/23 on the spelling
test and found 31/32 items from a third writer. EWT development
fell to 17/38. [Making the container optional](adr/0125-optional-container.md)
helped some questions and accepted a denied count as a fact.
Retain full conversation histories and inspect each write even when
the final answer or the script score stays unchanged.

**PARTIAL — learn what a speaker commits to.** [The item reader](adr/0124-item-histories.md)
got 56/128 against 24 for the previous joint reader and 77 for
Qwen after review. Supplying opening speech acts gained 28. Giving
the correct revision act and verb addresses gained 12 and prevented
12 hidden insertions. Changing only the opening noun frames gained
two. [Restoring 48 labels](adr/0126-speech-authority.md) added
46 correct replies over the collapsed control, yet on 32 new
contrasts it passed 11 isolated vote pairs and 13 pairs of guarded
attempts, behind 19 and 21 for the sparse classifier.

**SHIPPED for experimental panels.** [Reuse verified Torch
outputs](adr/0127-qualification-reuse.md) during one Rust check.
Median qualification fell 33.6%, launch through one session 4.5%.
Warm four-turn median stayed at 0.558 ms.

**PARTIAL — retain a predicate's meaning and who said it.**
[A signed dictionary](adr/0128-lexical-authority.md) tied shuffled
training on two complete quartets. [Both subject orders](adr/0129-judgment-addresses.md)
raised the simpler reader to 8/16 on two additional writers.
The selected address reader got 7 and 5. Report class as well as
address accuracy, including the failures before the dictionary runs.

**PARTIAL — separate a proposed revision from a new observation.**
The [omission audit](../experiments/owner_replay/MISSING.md) found
12 unsupported writes, six rejected and four of those silent at the
end. A first-turn shortcut matched a supplied veto on every omission
and lost 32 sourced answers on intact histories. Test a new observation
and a proposed change in the same turn position, varying the other
owner and item. Check both hidden writes and positive citations.

**SHIPPED for experimental use.** [Rust](adr/0131-inventory-native.md)
halved warm time for three inventory readers and agreement. Complete
public replies for the selected fits fell from 1.23 to 0.91 ms median.

**PARTIAL — bind amounts across messages.** The [opening audit](adr/0130-inventory-coverage.md)
found no unanimous parse on twenty older questions. [New contexts](adr/0132-inventory-context.md)
gave two supported numbers on 32 fresh questions and none over two
turns. [One preceding message](adr/0133-source-counts.md) recovered
17 numbers and got six of 24 on another writer. Three had full
evidence. [Learning the boundaries](adr/0134-noun-boundaries.md)
raised six to 13 and lost seven earlier answers. Three public
errors became correct and 72 became unscored. Test query intent,
scope and compound meaning before admitting a total. Keep supplied
addresses and task routing out of the comparison.

**PARTIAL — bind a calculation to its source.** The
[typed request reader](adr/0135-typed-requests.md) got 355/1,250
language items and eight of 16 answerable follow-ups. All eight
used the right amounts. None of the four involving named people
identified both owner mentions. A guarded Rust panel preserved
answers and evidence. Cross name, event and question independently
before considering a replacement.

**PARTIAL — keep the action and the actor together.** Separate
[event roles](adr/0136-event-roles.md) recovered 12/16 previous
address pairs. The first fresh writer got no correct answers.
One unfamiliar verb contrast survived on the next writer after
allowing regular inflections. Keep the released reader. Test
whether earlier observations survive premature calculations,
changes of subject and corrections. Sharing arithmetic features
in Rust saved over 10% on full public replies versus three
encodings. Explicitly typed Python was competitive.

**PARTIAL — preserve user observations across replies.** On
[32 fresh histories](adr/0137-observations.md) the new reader
got four of 22 supported answers and gave two unsupported numbers.
Token overlap selected 22/22 sources. Frozen arithmetic then tied
the numeric reference at 18 correct and committed on 9/10
unsupported questions. The [Rust link path](../experiments/OBSERVATION-NATIVE.md)
and [arithmetic specialization](../experiments/ROLE-KERNEL.md)
passed parity. Neither changes the default.

**PARTIAL — distinguish a fact from a question about it.**
[Forty new histories](adr/0138-inquiry.md) reduced unsupported
numbers from ten to three at the cost of two correct answers.
The ordered reader got 11/26 supported cases, numeric Qwen 23.
Rust saved 24.2% on six alternating passes. The released paths
remain unchanged.

**PARTIAL — select a calculation from the actual question.**
[The paired reader](adr/0139-turn-programs.md) selected 40/40
sources but got 14 answers versus 21 with the previous arithmetic
and 35 for Qwen instructed to wait. It solved one of 15 pairs
changing operation on one source. Rust saved 21.9% on six passes
with the full reader. Keep it experimental.

**PARTIAL — separate which quantities from which operation.**
The [operand audit](../experiments/TURN-OPERANDS.md) found 109
pair-only errors and 43 operation-only errors on 336 certified
executions with three or four amounts. On 56 crossed comparisons
changing just the pair, the frozen reader solved four. No training
story in the corresponding 98-row MAWPS screen varied the request.

**PARTIAL — vary the requested quantities at fixed operation.**
[Pair ranking](adr/0140-binding-quantities.md) reached 263/1,000
on split SVAMP and 15/40 supported answers against 24 for Qwen
asked to wait. Only one of 12 quantity changes worked. The Rust
batch saved 21.7% on complete sessions. Keep it experimental.

**PARTIAL — decide when to answer.** [A current-message reader](adr/0141-current-requests.md)
kept all 263 split hits while reducing premature numbers from
416 to one. It lost four standalone answers. On new messages it
got 73/96 decisions and 2/28 solvable answers correct against
15 for Qwen asked to wait. Supplying the right request decisions
only brought the reader to three. No promotion.

**SHIPPED for diagnosis — inspect the available calculations.**
The [proposal audit](adr/0142-program-availability.md) found
all 28 solvable turns executable, seven ranked first on a
supplied source and two correct replies. The Rust scorer cut
replay wall time by 12.4%. Test a common ranking of complete
programs with explicit no-request and insufficient choices.
Keep the external lexical test of answering versus rephrasing.

**PARTIAL — distinguish shares from changes to the whole.**
The [experimental reader](adr/0143-personal-quantities.md)
prevented all eight opened corruptions and preserved the original
on all 24 independent share questions. It got six right but
missed all four real edits. Only four hits also had the right
state for both people. Ordinary Chat remains unchanged.

**PARTIAL — separate asking from assigning.** [New contrasts](adr/0144-role-queries.md)
raised target decisions from 6 to 16 of 24. Only two of twelve
splits had both amounts right. Rust saved 43% of replay time.
The [opening test](adr/0145-legal-roles.md) scored 13/40.
Preserving division gave 14/40 on the opened comparison, behind
27 and 29 for Qwen. Rust reduced the repair's time by 25.8%.
The [style audit](adr/0146-rate-styles.md) got 541/541 on
unseen examples from the training generator, against 6/24
independent ratios. [Joint operation and address selection](adr/0147-joint-plans.md)
got 15/36 singles on an opened repeat, with a public loss
of 23 answers. Supplying both shares recovered six personal
answers out of eight. Supplying just the requested person
recovered none. [Longer assignments](adr/0148-assignment-clauses.md)
stored both shares on 3/12 prefixes, tied with repeating old
lessons. Both Rust panels together saved 56.6% of warm replay
time. The ordered reader got 19/48 against 10 and 11 for
reviewed Qwen but lost nine earlier share answers.
[Keeping unseen names distinct](adr/0149-unseen-people.md)
prevented 16 unsupported numbers but gave zero correct personal
answers. Supplying both assignments recovered 16 of 24.
[Lexical links](adr/0150-repeated-actions.md) recovered 34/48
complete splits on a second writer with supplied units. A
person-noun filter and spelling matched the richer lookup.
All eight wrong pairs involved an observer. Next compare
grammatical attachment with distance and evaluate whether
there was an actual allocation. Require fewer false writes
and retention on public tasks and earlier conversations.

**Then track the exact claim being revised.** Two independent
[tests of corrections](adr/0111-quantity-repairs.md) exposed a
shortcut. Matching punctuation took the shortcut from 24 complete
stories to zero. Extra examples prevented premature edits to the
two initial observations. The resulting offline conversation
still solved just 3/32 against 11 for the prompted reference.
Vary the earlier speaker and target independently. Keep the same
correction text, literal count, punctuation and distractors.
For “I meant 18” after a report about another person, inspect
which earlier fact can be changed, whether the reporter can change
it, and what the answer was before the correction. Test cases
where neither, one or both prior statements are plausible targets.
Request clarification only when the answer depends on the choice.
Check the explanation and both owners in each branch. Require
untouched copies of the prior state for ambiguous or unsupported
edits. Include the previous two populations as regressions only.

**Measure complete sessions.** [Learning who endorsed a claim](adr/0109-commitment.md)
completed more paired stories than strict prompted Qwen on two
authors, yet [acknowledging it](adr/0110-acknowledgment.md)
still accepted unsupported numbers. Withhold promotion. Check
every setup reply, reported speaker, concrete object, source
occurrence and property through reset and undo. Continue to use
one offline Chat entry point. Give both systems the same policy,
turn boundaries, retry allowance and required response format in
the next head-to-head trial. Compare correctness and latency at
matched coverage, including cold startup and failures.

**PARTIAL for English.** [Property training](adr/0101-inventory-properties.md)
helped on 24 new stories. Keeping [constant terms](adr/0104-constant-words.md)
helped locate the source. A [frozen stance panel](adr/0105-endorsement.md)
recovered 12 after a denial of 25, then abandoned 31/48 requests
on a matched test. Its old replication score collapsed to one
pair. Next separate unsupported quantities from an unreadable
sentence and a missing quantity. Preserve both the positive
observation and the speaker of the denial through a topic switch.
Trace the default chat from
`python chat.py` through speaker, listener, owner, action, item,
requested result and state change. Reproduce the three lost scaling
scripts and the bystander errors. Keep both sentence orders and
all prior qualification controls. Vary the object independently of
the report. Require the same explanation after a topic change.
Separate missed setup from a correction of the wrong earlier fact.
A short exchange should allow “Jo thinks my glippet holds six. Mine
actually holds four.” Then ask about Jo, the actual limit and why.
Check denial, uncertainty, quotations, bystanders and a what-if
before attempting any reader replacement.

**The question changed while all numbers stayed fixed.** The
[new order features](adr/0098-question-order.md) recovered 33 of
35 lost distinctions but solved only 0, 1 and 3 of 24 signed
pairs. [Word problems](adr/0107-english-sources.md) improved
SVAMP accuracy, but introduced new wrong numbers and broke undo.
[Context at the number](adr/0108-contextual-quantities.md) solved
one of 16 reversals. Keep the [failed prediction](adr/0091-requested-program.md).
Change supervision and compare exact word links against broken
links on the same examples. Compare net
change, receipts, payments and final holdings. Include missing
opening stock, implicit follow-ups and a second item. First separate
what exact mention, position and legal arithmetic can do. Compare
them with frozen fits, an unseen writer and a question-blind reader.
Audit the 386 training and 101 held two-operation chains for shared
source families before training. Score addresses, operation, unit,
number and both questions together. Minimize training on generated
sentences when a genre change destroys the score.

**Promotion.** Retain all 1,750 public questions and all 16 state
traces, including inherited mistakes. Use the same information,
history, format and retry allowance per system. Keep task IDs out of
routing. Publish each task and a combined score, unsupported answers,
wrong commits, coverage, startup, median, tail time and time per
success. Separate CPU and GPU work and prompted references. Require
a fresh blind set, three seeds for learned comparisons and independent
checkpoints. A win on the formal subset cannot establish conversational
superiority. Measure real users separately when available.

**SHIPPED for qualified choice inference.** [Reusing the backward
state](adr/0123-reverse-states.md) preserved 1,356 raw scores
and reduced the warm median for two consecutive three-fit votes
by 17–18%. Cold time varied.

See [the current implementations](READER-STATUS.md). Profile
the remaining cost of the **whole** reply. For a Rust
replacement, compare a cheaper Python control, reproduce votes, state
and error handling, then qualify and allow rollback as in the
[quantity comparison](adr/0089-native-quantity.md). Keep the
[replacement tests](DESIGN-context-and-successors.md) and a single
chat command. No new phrase rules or required generator.

## 3. External knowledge and transfer

**Depends on §2.** Filtering words with only a verb entry lost
four answers. Resolving the [missing plural forms](adr/0104-constant-words.md)
restored the unfiltered outputs at extra cost. A selected source can still support the wrong
relationship. Bind a passage revision and cite the span that gives
a rate. Compare two recipes with the same units and different rates.
Ask for missing cost and time. Check a direction-sensitive reranker
against the literal baseline and the two existing embedding models.
An index hit alone cannot promote a claim.

Once source roles are recoverable, express a shared episode as a
recipe, a ratio and a simulated inventory. Hold out both names and
rendering families. Measure target examples saved in each direction,
retention, latency and collateral mistakes. Compare independent fits,
a shared representation, frozen adapters, joint training, replay,
distillation and selective gradient isolation. Require broken
pairings, a frozen random representation and a supplied rule. Keep
the [six-seed pilot](TRANSFER-RESULTS.md) separate. Defer live web
ingestion, a vector service and permanent personal memory until
the source and cost tests warrant them.

## 4. Which corrected request completed?

**Separate design, awaiting construction.** Preserve [the original
requirements](DESIGN-corrected-requests.md) and [registered
predictions](ROADMAP-v0.27.md#1-first-establish-what-the-record-can-distinguish).
First freeze independent event histories, identity and effective-time
contrasts, cutoff labels and literal corruptions. Publish the four
projection ceilings and blind results before the reporter. A perfect
control voids its distinction. Only then compare the reporter with
an independent verifier on every visible prefix. Nothing in §§1–3
can establish receipt or authorize an action.

## 5. Shorten the release interval

**MEASURED.** A [fixture profiler](adr/0164-fixture-costs.md)
can attribute previously unassigned time to setup and teardown.
Use it separately to select optimizations. Continue to time the
whole release through publication and download verification. The
5–15 minute target remains open.

**MEASURED.** The [analogy comparison](adr/0159-suite-cost.md)
retained all 45 outcomes at the same revision. A faster distance
function reduced 378.59 to 328.10 seconds. Three independent
rebuilds still took 185.93 seconds. Retain discovery and measure
fixture setup separately from test bodies on the next complete run.

**MEASURED.** The [guarded worker](adr/0156-fixture-reuse.md)
cut four real WRITE tests from 433.64 to 92.24 seconds. A second
whole-load cache took 91.97 seconds and more memory. Keep the
single guarded worker for wider comparisons. Preserve full discovery.

**SHIPPED for local preflight.** [The asset verifier](adr/0154-asset-inventory.md)
matched 277 post-freeze files and now checks six additional
[rate readers](adr/0155-remember-rates.md) and three
[assignment readers](adr/0162-learn-assignments.md), 286 in total.
Keep publication checks.

**MEASURED.** Two [shape-search experiments](SHAPE-REUSE.md)
preserved all 12,777 ordered nodes and the retained report on
one real test. The observed 5.5% and 3.8% matcher-load reductions
missed both targets. Neither changes the production path.

**Prerequisite for frequent replacement.** Count from full-suite
launch through verification of fresh downloads. Budget **5–15
minutes** for routine publication. [Measure](RELEASE-SHADOW.md)
the cost of discovery, seven ledgers, review, publication and
downloads separately and account for overlaps. The settings-aware
[WRITE worker](WRITE-BATCH.md) ran all 103 tests in both orders
with matching reports at `af95758`. One module alone took
14.35 minutes. Six receipt differences followed temporary paths.
Next measure repeated input reads and distinguish paths that affect
behavior from incidental names. Include rule changes, failure
paths, permissions, cleanup, receipts and warmed caches. A changed
failure is a regression. Reuse only results with a measured
dependency boundary and a reviewed comparison against same-revision
full discovery. Keep the current gate until then.

Keep the [backlog](BACKLOG.md), [discoveries](DISCOVERIES.md) and
[analysis](../experiments/ANALYSIS.md) current. At rotation repeat
the two-release audit, design review, full suite, all ledger checks
and download verification.
