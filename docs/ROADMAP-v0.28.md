> **Closed at [v0.28.0](RELEASE-v0.28.0.md).** See the
> [two-release audit](TRIAGE-v0.28.md). §1 shipped reader reuse
> and measured attribution failures. Its remaining controls precede
> [§2](ROADMAP-v0.29.md#2-answer-the-question-that-was-asked).
> §2 carries to [§1](ROADMAP-v0.29.md#1-check-the-conclusion-before-asking-for-clarification).
> §3 shipped expressions and qualified native quantity inference.
> Its language and transfer questions continue in §§2–3.
> §4 carries independently to §4. §5 shipped checkpoints and
> timing evidence. The release target remains open in §5 of the
> [next roadmap](ROADMAP-v0.29.md).

# Roadmap v0.28 — Whose claim is it, and what follows?

[Previous release](RELEASE-v0.27.0.md) · [Audit](TRIAGE-v0.27.md) ·
[Design](DESIGN-what-follows.md) · [Outside review](../reports/design-direction-v0.28.json)

## 1. A conversation that keeps the right facts

**First whole-chat selection.** [Paired replay](adr/0083-whole-chat.md)
kept 11/16 scripts and all 1,750 public replies unchanged while
cutting reset, recalculation and explanation from about 33 to 10 ms.
Plain chat now keeps the loaded readers. Participants gained three
report scripts and lost three scaling scripts. Reordering restored
all three and lost a separate report in both directions. Test
clause selection before trying to promote that composition again.

**Four comparisons measured after the freeze.** With
[attention to the amount](adr/0074-amount-attention.md),
11 of 96 new pairs passed both sentence orders, up from
five and tied with a sentence crop. All three failed every
named report pair across both orders. The crop and attention
both saved a claim after “The following statement is false.”
The [speaker intervention](adr/0075-speaker-handoff.md)
on opened examples raised 11 to 17 but attributed a claim
to a person called Evidence. [Training on linked claims](adr/0076-linked-claims.md)
raised completed pairs from 2 to 10/96 on new wording, lost
20 direct replies and changed five known records incorrectly.
The [third-person comparison](adr/0077-report-direction.md)
raised complete families from zero to 9/24 but a shortcut
with supplied names picked the source on all 24. Keep all
twelve new fits separate. Exchanging the verbs with words,
prepositions and names fixed reduced both systems to zero
complete families. [Two role labels](adr/0078-speaker-listener.md)
recovered both people on all 48 earlier reversals. Only 20/48
new reversals passed with the external lexicon and none without.
[Learning the verb locations](adr/0079-verb-alignment.md) tied
the earlier reader at 12/48 on another 40 new verbs. Both
identified the people in 26/48 under a separate vote. All
14 remaining pairs missed the object. Next separate the
measurement from its surrounding report and test both on
competing nouns without losing who said what.

**First prerequisite.** Test which statement a modifier belongs
to. Changing sentence order altered 35 of 96 [paired results](adr/0073-qualifier-order.md).
Compare a complete message with a structural control that
can see only the sentence containing the amount. Require both
orders to succeed. Include a separate instruction that changes
how to read the next statement. Hold word counts, punctuation
and number positions fixed within pairs. Require control of
owner, speaker, doubt, denial, hypothesis and actual storage.

**Second prerequisite.** Follow every candidate speaker through
the whole session. Check the same report with names exchanged,
a bystander present and one person missing from earlier records.
Compare exact role proposals, arbitration, memory and answers.
An extra record can hide a wrong refusal. Retest with empty
and conflicting records, earlier term lessons and corrections.

**Product goal.** Keep `python chat.py` the entry point. A
person should be able to say “Jo thinks my glippet holds
six. Mine actually holds four.” After a detour, ask what
Jo thought, what we know and why. Check source and status
on both replies. Measure whether a clarification repairs the
next turn after an ambiguous correction. Include unsupported
questions, quotations, ordinary conversation, stale claims,
a change to an unrelated topic and returning to a what-if.
Use a blind comparison with equal correction budgets, new
constructions and independent authors. Mark human usability
untested until people participate. Check costs, losses and
new writes before promoting a pluggable reader.

## 2. What follows under an assumption?

**Design only.** [What can I conclude?](DESIGN-what-follows.md)
sets a separate limit for reasoning with explicit premises.
First commit the two-object grammar and ordered query manifest,
then independent truth tables and the exact controls. Compare
what follows from the user's commitments with what would follow
if a particular report were accepted. The table must contain
forced positives, forced negatives, genuine alternatives and
inconsistency. Check every compatible assignment. A direct
answer without a valid premise is a failure.

Only after that construction passes, implement the evaluator
and independent checker. Execute all registered corruptions.
Score language separately using the readings from §1 where
supported. No claim of reading ordinary language follows from
a perfect table. A model that supports no cases is untested.

## 3. External knowledge and transfer

**Larger encoder measured.** [EmbeddingGemma 2](adr/0082-embeddinggemma.md)
improved the top result on balance from 15 to 17 of 24. MiniLM
still found more targets in five in much less time. Neither solved
a complete role pair. Next test whether a reranker helps on
ambiguous references with explicit source and role constraints.

**Measured.** [Ordered arithmetic](adr/0085-rust-operations.md)
improved exact first steps on all three seeds, but the gain came
from choosing operations. No seed improved unordered arguments.
All seven unanimous decisions on fresh questions were wrong.
Rust reproduced 8,904 prepared choices. Three-reader proposals
from raw text took 0.076 ms warm versus 1.134 ms for Python on
1,465 supported inputs. Keep the experiment outside chat.
[Anonymous links](adr/0086-exchange-links.md) completed 3/12
paired exchanges. Twenty-four of 64 demonstration orientations
tied or beat that score. The [signed ledger](adr/0087-expressions-and-transfer.md)
completed 4/18 new conversations in chat. All seven answered
first questions kept their old answer when the requested unit
changed. With supplied roles [simple mention matching](adr/0090-requested-units.md)
solved 12/12 new contrasts versus two with learned regular
plural handling. Test net change, gross receipts and current
holdings with identical person and item names, plus implicit
questions and distracting mentions. Preserve an exact baseline.

**Selected on qualified builds.** [Native quantity inference](adr/0089-native-quantity.md)
reduced warm median chat latency from 8.04 to 0.62 ms across
1,750 public replies and repeated at 0.62 ms. All replies
matched. Only two labelled edits changed stored problems on
a separate 120-turn replay. Next measure why others are missed.

**Default now.** Typed expressions add 500 correct replies without
changing the other 1,250. The experimental [category reader](adr/0088-counted-classes.md)
adds 171 but solved no fresh pair. Even that composition trails
the longer Qwen reference 188 to 358 on the language tasks.
Keep the four tasks together and require fresh contrast pairs.

**Latest question test.** [Changing the request](adr/0091-requested-program.md)
helped complete over 100 of 120 in-generator triples per seed.
No raw word-aware reader solved both questions on a fresh pair.
The combined pilot gets 47 SVAMP answers right and loses one
existing answer. The same reference with a numeric prompt gets
505. Test new language from outside each renderer. Preserve
the 24 opened pairs as regression evidence. Compare a question
with the same words but swapped actors, a reversed request and
a matched-length control. Audit related source problems before
claiming independence. Verify the 386 available training chains
against the 101 held out, with both operation and operand checks.

**Measured.** [Public questions](adr/0080-public-chat.md) exposed a
limit in the available operations. Default chat answered 17/1,000
SVAMP questions correctly and none of 750 BIG-Bench Hard items.
Keep these opened tasks as diagnostics. Replay the existing whole chat
before making any [reader change](DESIGN-context-and-successors.md).

**Measured.** [Dictionary retrieval](adr/0081-dictionary-search.md)
found the intended entry among five on 22/24 paraphrases with a
small encoder. It passed zero of twelve role reversal pairs. Keep
it separate from chat. The participant comparison now shows its
WordNet inputs. Next test whether retrieved evidence improves a
downstream answer under ambiguity, corrections and missing sources.
The [AnTT pilot](adr/0084-antt-check.md) rechecked the distributivity
mapping and a one-slot policy. Preserve the elaborated statements.
Next connect source spans and roles to the transition contract.
Track extraction failures separately from proof failures.

To test whether a retrieved source answers a question, first
bind a specific revision of a user-selected passage. Require
citation and a declared missing detail. Try two recipes with
identical units and different ratios. Include a price or time
question with only quantities provided. Then compare a rule,
independent specialists and shared representations on a
matched recipe, ratio and simulated inventory. Vary aliases,
wording, formula and layout. Measure target labels required,
retention, latency and new mistakes in both directions.
Preserve independent weights and use broken pairings and
frozen random representations as controls. Keep the [prior
pilot](TRANSFER-RESULTS.md) separate. Public web access and
automatic personal memory remain out of scope for the pilot.

## 4. Which request actually completed?

The [corrected-request design](DESIGN-corrected-requests.md)
remains the incumbent for action evidence. Preserve the
[original construction and predictions](ROADMAP-v0.27.md#1-first-establish-what-the-record-can-distinguish).
Freeze independently authored histories, per-cutoff labels,
identity and timing contrasts, and literal corruptions.
Before a reporter, publish four projection ceilings and
their controls. Stop on a vacuous comparison. Then require
the independent verifier to agree at every cutoff, including
late and tied events, and catch every registered corruption.
The timer and the conversation trials supply neither gate.

## 5. Release time and evidence

**Checkpoint preparation.** `python experiments/check_next_assets.py`
checks 57 candidate fits (7,764,810 bytes) across ten folders
against the prior results. `--manifest` emits paths and hashes.
Preserve paths when packing, include applicable notices and
verify downloads separately. The existing quantity models can
be restored from v0.27. Keep local approvals and external archives
out of checkpoint packages.

The [verified v0.27.0 interval](RELEASE-SHADOW.md) took
3 hours 11 minutes 25 seconds from suite launch to checked downloads.
[Reusing unchanged parser inputs](WRITE-BATCH.md) shortened
three real cases from 504 to 97 seconds. Logical writes did
not change. [Selective restore](RESTORE-PROBE.md) changed
error behavior. All 103 isolated WRITE outcomes matched full
discovery in 810 seconds. Changing a parser rule exposed stale
results. A separate settings check passed small controls only.
The 5–15 minute target remains open. A change
to release requirements needs its own evidence and review.

Record predictions and denominators in [analysis](../experiments/ANALYSIS.md),
surprises in [discoveries](DISCOVERIES.md), unresolved work
and parked proposals in the [backlog](BACKLOG.md). Preserve
the [historical decisions](TRIAGE-v0.27.md) and the prohibition
on untrusted library writes. Require all seven ledger verdicts,
a complete frozen suite, independent forward review, two-release
audit and verified model assets at rotation.
