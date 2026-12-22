> **Closed at [v0.27.0](RELEASE-v0.27.0.md).** The conversation,
> release checks and first transfer pilot are recorded in the
> [audit](TRIAGE-v0.27.md). The [next plan](ROADMAP-v0.28.md)
> carries conversation and question evidence in §§1–2, sources
> and transfer in §3, the unstarted receipt construction and
> reporter in §4, and release time and evidence in §5. Earlier
> parks and their reopening conditions remain in the backlog.

# Roadmap v0.27 — Faster releases and reasoning across domains

[Previous release](RELEASE-v0.26.0.md) · [Audit](TRIAGE-v0.26.md) ·
[Design](DESIGN-corrected-requests.md) · [Outside review record](../reports/design-direction-v0.27.json)

## What a good conversation would look like

The goal is one responsive assistant. Talk normally. It should be
able to say what it understood, which evidence it used and what
it still needs. Keep the vocabulary, source passages, quantities
and logic outside the weights. Train the small reader to connect
what was said to those records.

| Turn | Desired behavior |
|---|---|
| “How many eggs for 64 cookies?” | “16 eggs. Your recipe uses 3 per dozen.” Works today with the [example file](../examples/rates.json). |
| “What if I only have six eggs?” | “That would make 24 cookies.” Works as an immediate follow-up. |
| “Let's say you want eight. How many would be left for me?” | “If we made the smaller batch, you'd have 16 left.” Target. Keep the imagined choice in this scenario. |
| After a detour, “How many eggs do I actually have?” | “I don't know. Six was a what-if.” Target. Keep track of the speaker and the status of the claim. |
| “How long will they take?” | “I have ingredient amounts. Do you have a baking time?” Target. Ask for the missing evidence. |

## Next experiments in order

**Experimental on main.** The [claim reader](DESIGN-claims.md)
recovered all twelve old rule misses. On new conversations, unwanted
writes fell from 19 to 1 of 72 alternatives, while completions fell
from 12 to 10 of 36. It identified both speakers in 7 of 12 pairs.

**Further trials complete, replacement declined.** [Context and
source checks](DESIGN-claim-context.md) improved supplied rules
from 13 to 21/36 and reversed speaker pairs from 2 to 12/16 on
M/N/P. Only four conversations finished. On R/S the source check
recognized 8/36 anonymous reports but still assigned four unsupported
sources versus three for paired. Keep paired in `--concepts`.

**Role and case comparison complete.** [On T/U](DESIGN-speaker-case.md)
the new source reader identified 21/36 named claims without case
and 22 with it. Correct user adoptions fell from 30 for the earlier
source reader to 24 and 22. Keep these candidates in research.

**Definition experiment complete, replacement withheld.** The
[introduction study](DESIGN-introductions.md) followed up the 15
split M/N votes. A replay majority learned 27/36 fresh definitions
versus 14, completed 21 chats versus 11 and made two unsupported
writes versus five on 72 alternatives. It lost two older scripts
and treated observed contents as a capacity. Keep checked active.

**Capacity scope measured, replacement withheld.** On [X/Y](DESIGN-limits.md)
the combined readers with either learned gate reached 22/36
definitions and 11 complete scripts versus 12 and five. They
rejected all 144 alternatives, preserved A6, B6 and the 12 rules
and rejected C/23. Both failed all 24 Z pairs with matched words.
Both reached 17/22 binary pairs when given the relevant sentence.

**Quantity attachment measured, replacement withheld.** The new
[focus reader](DESIGN-focus.md) resolved 27/36 matched permission
pairs versus zero previously. The nominated combination stored
14 exact definitions and completed ten scripts with no contrast
writes. It lost an older term script. A separate paraphrase test
exposed two instances of treating one owner's capacity as universal.

**Individual capacity measured, replacement withheld.** With
[owner and speaker roles](DESIGN-owners.md) supplied, all 12 AD
chats and 18 AE speaker swaps passed. The cased reader completed
two chats and six swaps. Replay retained all 51 earlier completions
and the twelve rule fixes but gave seven stale answers after edits.
Supplying just the corrections removed all seven in a diagnostic.

**Corrections measured, replacement withheld.** On [AF and AG](DESIGN-edits.md)
contrast read all 24 edits correctly, answered 16 edited questions
from text with zero stale answers and finished 55/120 branches
versus replay's 44. On unseen intervention encodings contrast
got 84/112 meanings right versus 36 for example retrieval. But it
finished 51/60 branches from one author and only four from the other.
The marginal loss improved speaker reversals but introduced two
unauthorized edits. Retain all fits and keep checked active.

**Uncertain reports diagnosed.** On the [eight failed reversals](DESIGN-uncertain-reports.md)
all three contrast fits found all five word positions on all 16
reports. The joint label was right on only three turns as a panel.
Training contained 1,016 requests with “might” and no labeled
reports with that word. All three panels missed all twelve matched
reversals with “might” inside a plain report.

**Speaker attitude and possibility separated, replacement withheld.**
On [AH/AI](DESIGN-report-scope.md), updating just the label head
gave 28/48 detailed uncertain reversals versus 31 after updating
the whole reader. The latter finished 74/144 branches, but gave
36 stale answers from four repeated edits and made two unsupported
writes on older AF/AG. Five groups of identical inputs require
different readings. At least eight of 128 report turns cannot be
right with those features alone.

**External word meaning works on a subset.** In [offline word
lessons](DESIGN-external-verbs.md), the model learned 15/32
definitions and grounded 16/64 speaker reversals across opposite
assignments. Supplying word positions got 64, storing the
spellings alone got zero. On 24 new unquoted lessons it learned
eight, all on the shorter set. One of 96 unendorsed turns became
a definition. Try `python chat.py --lessons` with the experimental
weights. Keep the standard readers unchanged.

**Dispute handling tested, replacement declined.** On
[AN/AO](DESIGN-disputed-capacities.md) the new policies clarified
16/16 contradictions and completed 72/96 branches versus 59. On
AP/AQ both combined and supported completed 59 branches versus
48 for full. Checking dissent restored an earlier answer in AG12.
Both policies turned a denial into an unsupported dispute on AP5.
The gate kept full. The individual votes and their panel each
failed all 12 one-word
stance pairs. Among 268,224 encoded training inputs, none of
the nine visible positive words occurred in a direct individual
assertion.

**Balanced training tested, replacement declined.** On
[AS/AT](DESIGN-balanced-stance.md), exact endorsement pairs
rose from 1 to 8/24, speaker pairs from 13 to 17 and complete
branches from 47 to 55/96. Both continuations caused unsupported
attributions in 112/120 earlier AL/AM sessions versus one.

**Teacher replay and isolated updates tested.** On [AU/AV](DESIGN-stance-transfer.md),
balanced, distilled and isolated got 9, 5 and 0/24 exact
direct pairs. All panels got the same 18 speaker pairs.
Isolated preserved 103 earlier AL/AM completions, the other
two only eight. Keep full. The intake blocked both direct
AU5 turns and four object names had appeared earlier.

**Optional clarification tested.** On [AW/AX](DESIGN-report-questions.md)
the pointer found both missing words in all 24 pairs. Checking
only its chosen position removed six unnecessary questions.
With short explicit lessons, 23/24 families finished in both
orders and meanings. Five observations became false limits.
Keep the new reader experimental.

**Word position tested.** [AY/AZ](DESIGN-report-questions.md#separating-case-from-word-order)
preserved 23/24 learned pairs with lower case alone. With a
modifier alone the score fell to zero. Combining both
changes made the modifier the speaker in 85 of 86 wrong
attributions even with the verb position provided.

**Input collision established.** [Swapping two unknown words](adr/0057-two-unknown-words.md)
left the owner reader's inputs identical in all 48 pairs.
Prior owner membership would distinguish 46. A suffix bit
separates all 48, exposing another shortcut.

**Person memory and grammar compared.** On [BA/BB](DESIGN-person-memory.md)
the new reader got 24/24 speaker families with records, tying
a shortcut. With one person missing it got 20 versus zero for
the shortcut. Complete chats in both orders rose from 2/24 to
14 with all records and 12 with one missing. Eight earlier
AF/AG chats were lost. Keep the strict reader experimental.

**Fallback rejected.** Keeping a known speaker when the
pointer declined restored the eight losses on replay.
On [BC/BD](DESIGN-speaker-fallback.md) it raised exact fresh reports from
98 to 107/192 but doubled wrong speakers from two to four.
Both methods finished 27/96 chats. Correct speaker labels
before voting reached 42, compared with 28 after voting.
All 48 BC chats still failed the final class question.

**Separate voting tested.** On [BE/BF](DESIGN-separate-vote.md),
leaving the speaker to an independent vote gained thirteen
exact reports and five chats over late strict, with six new
bystander mistakes. In five direct controls observations became
false capacities and the assistant repeated them as answers.
No change to defaults.

**Personal write checks rejected.** On [BG/BH and BI/BJ](DESIGN-personal-writes.md)
the ordered reader prevented six false saves from observations
but lost seven valid statements. Checking corrections too
gave 16 stale answers on 24 new corrections. Exempting
corrections restored all 16 but allowed six false edits.

**Experimental.** [Quantity targets](DESIGN-quantity-target.md)
preserved twelve old fixes but lost 122 previous edit and
lesson completions. On BK/BL matched prevented twelve
false edits under comparable setup and lost eleven good
edited answers. It classified both members of three pairs
in isolation and completed zero pairs in chat.

**Measured.** [Fixed noun positions](adr/0065-quantity-positions.md)
revealed opposite claims with identical inputs in 16/24
families. No complete quartet, even among the eight separable
ones. The same nonexistent speaker appeared in all five systems.

**Measured.** [Word identity](adr/0066-quantity-vocabulary.md)
plus the replay vocabulary raised the input ceiling from
64 to 92/96. Exact spelling preserved every distinction.

**Experimental.** [Repeated labels](DESIGN-repeated-labels.md)
raised raw classification from zero to 78/96. Combined
with frozen English features it got 71 and kept all 22
earlier BK/BL edited answers. Supplied tags let an order
shortcut solve all 24 new quartets. Chat declined every item.

**Measured.** [Supplied permission](adr/0068-label-addresses.md)
recovered 31 repeat conversations but allowed 19 unsafe writes.
With correct addresses, all 78 raw successes survived and ten
counts became false writes.

**Experimental.** [Learning the positions and permission](DESIGN-label-binding.md)
raised complete BQ/BR chats from 2 to 38/96 for independent
training, 37 with a frozen encoder and 32 with fine-tuning.
The three made 22, 14 and 18 false saves on 120 separate
controls with empty records. No crossed quartet passed.

**Experimental.** [Moving the qualification](adr/0070-measurement-scope.md)
in training raised BS direct completions from 12 to 13
of 48 and cut empty control writes from eight to six.
The earlier frozen reader made three. All three systems
missed all twelve BT capacities with unrelated background.

**Experimental.** [Matched qualifications](adr/0071-qualifier-pairs.md)
raised complete paired chats from 0 to 64/96 with the
sentence feature versus 63 without. Eight BT capacities
were recovered but 26 nonassertions became facts. Keep
the old readers. A shorter measurement sentence identifies
94 direct members if both statements are supplied.
With [fixed sentence lengths](adr/0072-equal-length-qualifications.md)
34/96 pairs passed. [Changing the order](adr/0073-qualifier-order.md)
alone changed which pairs passed in 35/96 cases and caused
two overwrites of known limits. Track both orders per
family when testing the link between claims and modifiers.

**Next.** Keep counts, claims from other people and
assumptions out of durable capacity records. Keep checking
speaker swaps and every stored object on both empty and
preloaded conversations.
Test question references across a wider range of modifiers
and known and unknown objects. Require exact answers and
unchanged records on questions and attributed reports.
Keep AZ10's negation error in the safety tests.
Then vary context length independently of attribution on longer
lessons. Separate what fits from an exact capacity.

**Shipped on main as an experiment.** [Object and definition
readers](DESIGN-object-quantities.md) recovered 16 of the 25
misses and retained the seven original successes. On fresh scripts
completion went from 4 to 14 of 32. With setup provided, the reader
assigned 14/16 shuffled lists correctly versus 1/16 for mention
order. The two systems acquired the same 28/32 new definitions.
A separate matched definition comparison rose from 9 to 11 of 24.

**Still open.** Test permanent versus reversible state on fresh examples.
Score the benefit of asking before committing a questionable term
or condition. Compare corrections to one position with a full
replacement of the list. Keep the existing predicates and receipts
as independent controls.

**Shipped on main as an experiment.** In the [conditional rule
trial](DESIGN-conditional-relationships.md) the ordered reader learned
15/32 rules in chat and completed 7/32 exchanges. All seven survived
a change to the inventory. Supplying the initial record took completion
to 13/32. Frozen English features improved direction pairs from 6 to
9 out of 20 but left chat completion at seven. Keep the ordered reader
and the earlier definition reader in `--concepts`.

**Follow-up complete for explicit amounts.** The separate object
study above covers interleaved counts, ordinal references and
negated reports. Implicit absence still needs clarification.

**Shipped on main as an experiment.** The [reader registry and
concept trial](DESIGN-concept-chat.md) bind readers for source rates
and new terms to the existing chat. Paired tests rejected a rate
replacement and accepted reuse of explicit session references for
concepts. On 24 fresh scripts that took complete conversations from
one to three. All three came from the same set. Separate specialists
remain available. Further work should test whether the system asks
for the right clarification when an initial definition is missed.

1. **Check the question against the evidence.** Distinguish finding
   a row from knowing what the user wants. Contrast plausible counts
   with time, price, color and ambiguous references, including after
   a good first answer. Score unsupported answers alongside coverage.
2. **Carry a conversation across topics.** Give every report, quoted
   claim and assumption its own identity, speaker and source. Test
   returning to a scenario, correcting it and leaving it. Include
   small talk and refusals. Score the whole exchange and how often
   a clarification resolves the next turn. Check for false memories.
3. **Broaden sources and test transfer.** Retrieve passages from
   user-selected notes with citations and revisions. Test the same
   relation as a recipe, a ratio and a simulated inventory. Swap
   source values and unfamiliar nouns without fitting. Compare against
   nearest-unit selection and separate specialists before sharing
   weights. Measure retention, labels needed and warm and cold latency.

## Active priorities after v0.26.0

1. **Release latency, partial.** Target 5–15 minutes through verified
   publication. The [release study](RELEASE-SHADOW.md) measured over
   six hours for the green attempt. Sixty-six matching outcomes give
   rapid feedback. The [exact analogy lookup](ANALOGY-COST.md) matched
   the full reference for all 45 tests in the affected module. A
   [real WRITE](WRITER-PROFILE.md) exposed duplicate matcher loads.
   [Single-pass rendering](SHAPE-PROBE.md) preserved every selected
   tree. [Reusing a small report](REUSE-PROBE.md) saved only 42 ms
   per hit. Next price a batch of isolated writer tests with side
   effects, including refusals and rollback. Use same-revision comparisons
   and require the complete gate until a separate policy review.
2. **One conversation with external knowledge, partial.** `python chat.py`
   keeps edits to a hypothetical trip separate from reports. The
   [source experiment](DESIGN-source-rates.md) adds an opt-in local
   file. The candidate reduced unsupported calculations from 5/20 to
   1/20 but completed 10/16 dialogues versus 11/16. Keep the original
   reader for `--facts`. The
   [tiny edit reader](DESIGN-rate-grammar.md) solved 11–12 of 24
   contrasts versus zero for both controls. Preview only. Five new
   dialogues still failed end to end. [GSM8K and Goedel overlap](DESIGN-word-problem-coverage.md)
   heavily. The [first operand trial](DESIGN-word-problem-pairs.md)
   had a small, variable advantage over position. The
   [conversation study](DESIGN-quantity-revision.md) used 675 of
   those problems with derived edits. A separate scorer recognized
   63–65 of 72 turn types and resolved 9–12 of 24 edits. It can veto
   an edit. Keep it out of personal records. Local chat completed
   four new whole-and-share examples, all with local interpretation.
   On eight other conversations it completed three and two across
   two seeds. The [offline reference comparison](DESIGN-reference-context.md)
   gave 14 fully correct references across 44 live targets. The
   recurrent arm got both scopes right on 2–4 of 12 paired setups
   against zero without memory, but lost on new user scripts. Use the
   earlier reader only for tentative offline comparison. Next separate
   finding the relevant passage from checking whether it contains the
   requested detail. Test more than one candidate speaker and quoted
   speech before personal memory changes.
   The same session holds a personal report across a scaling example and a transfer
   question. The [new replay](CHAT-RESULTS.md) shows the limit. On six
   fresh exchanges, two reached the final answer with local generation.
   Both had grounding errors. Three inspected cases now work offline,
   including restating a calculation. On the
   next six conversations, local history completed two exchanges and
   fresh sessions one. Offline chat missed all six. Next give
   statements, corrections and
   hypothetical intervals explicit references that a reply can cite.
   Check a generated claim against the facts before presenting it.
   Evaluate on fresh wording before changing the learned core.
   The [input audit](VISIBILITY-AUDIT.md) located the old A29/A30 collision.
   Shared code now solves both. The A10 fix leaves seven definite
   scanner misses out of 96. Keep entity identity, vocabulary, formulas
   and exact verification outside the learned core. The [new study](FOLLOW-UP-RESULTS.md)
   found two seed-dependent wins for the released binder. A tiny
   withdrawal reader lost to the contextual rule. On another writer,
   the guard tied its control at four of eight definite edits. Next
   separate failures of reference, edit scope and arithmetic. Measure
   second-turn recovery when a clarification uses the speaker's words.
   Freeze unseen constructions before further fitting.
3. **Transfer, first pilot complete.** [Shared episodes](PAIRED-EPISODES.md)
   distinguish intended from achieved state. [Bidirectional trials](TRANSFER-RESULTS.md)
   favor pairing over broken correspondences at zero target labels.
   The rule still wins in expectation. No shared trunk is justified for
   chat. Next test a genuinely uncertain relationship on new formulas,
   aliases and simulated layouts before pooling weights. Preserve independent
   checkpoints, measure retention in both directions and include a frozen
   random control. See [related research](TRANSFER-EVIDENCE.md).

## Independent track — Did my correction take effect?

Keep the receipt experiment separate. Neither the timer pilot nor a
correct simulation prediction fulfills the requirements below.

In the [scaling conversation](NATURAL-QUESTIONS.md) two readers could
agree and still reverse the direction of a change. A person can fix the
question and the calculator immediately replaces its answer. What if the
original request can still take effect? A message that arrives after the
correction can describe an earlier event, or the old request really can
run late. We need a way to tell a person which occurred.

## 1. First establish what the record can distinguish

**Related development work.** The [simulated timer](DELAYED-CORRECTIONS.md)
separates a speaker's room exception from a fixed plan. Its 72 worlds
check the conditions at the deadline. Its receipt examples predate
this construction. Neither supplies the independent histories, paired
observation times or sealed labels required here. §§1–2 remain open.

**Scheduled prerequisite for §2.** Use synthetic events and a fixed,
unambiguous correction. Choose the exact population and freeze it in a
reviewable commit before writing the reporter. Require independent case
authorship and labels. Publish the event rules, every report cutoff and
the expected outcome for each generation. Include all required contrasts
in the [construction plan](DESIGN-corrected-requests.md), with at least
one true completion, one tie and a report on each side of an observation.
Reserve development cases for illustration.

**Prediction.** One pair with identical observation times but different
effect times should separate two answers to “Was it already superseded?”
Another with identical times and targets but different parents should
separate two answers to “Did the current request complete?” An earlier
report must be identical for identical visible histories. An impossible
pair or missing label stops construction.

Before running the reporter, publish the class counts and best possible
scores from the information each control receives. Run the four fixed
controls, two on each question. A control with enough information to
get everything right cannot test the need for the hidden distinction.
Freeze the exact corruptions, detection stages and expected results.
Keep the first failed construction visible if any control needs repair.

## 2. Report just what was visible

**Scheduled only after §1.** Build the bounded offline reporter and a
separate verifier. Check the event history, identifiers, payloads and
three judgments per generation against the sealed labels at every cutoff.
Record what stage the action reached, whether the request was current at
application and whether it completes the request current at report time.
The verifier must work from the original events without trusting the
reporter's intermediate conclusions or seeing a future event at a cutoff.

**Prediction.** Exact agreement on every case, including a late report
of a superseded effect and a tie that licenses no claim of completion.
Execute every registered corruption and check the specified response.
One missing or extra report, one wrong label, or one undetected edit
defeats the corresponding claim. Publish the full table including misses.
A pass licenses a claim only about the synthetic records under the stated
clock and identity assumptions. No devices, actuation or speech.

## 3. Other work and previous commitments

**Local chat maintenance.** The [session](NATURAL-QUESTIONS.md)
preserves a named prior multiplier across a correction with “only”.
The comparison now shows isolated wins and reversals. These checks
use existing data and do not answer the human wording question.

The [audit](TRIAGE-v0.26.md) §§2–4 and [backlog](BACKLOG.md) retain the
individual reasons and reopening conditions. No older proposal is a
prerequisite of §§1–2.

- The active human wording comparison needs independent speakers,
  unseen grammatical families and a common budget for corrections.
  Measure accepted wrong answers and abandonment. A later study can vary
  the speaker's wording against fixed histories once §2 has a result.
- [Declaration repair](DESIGN-repairable-refusal.md) awaits a funded
  corpus and edit rules frozen before construction. HANDBACK has four
  recorded decisions through v0.26. The naming review answered **no**.
  A local alias still leaves the broader library unnamed.
- STRANGER-GATE's ban on untrusted routes into the library write gate
  continues after four cycles. No proposed input here can write to it.
  The cost ledger was deferred ten times through v0.26, counting from
  v0.17. There is no throughput or energy reading in this plan.
  DIMENSION remains parked until an evaluation could expose a units error.
- The other two finalists from the [review](DESIGN-corrected-requests.md)
  need independent intermediate traces or validated word replacements.
  Neither can identify the action that a receipt belongs to.

## 4. Release evidence

Record the manifest, controls, denominators and outcomes in
[ANALYSIS](../experiments/ANALYSIS.md), discoveries in
[DISCOVERIES](DISCOVERIES.md) and construction failures in
[BACKLOG](BACKLOG.md). Require a complete green suite at a frozen
revision with retained evidence, the seven ledger checks with explicit
verdicts, the two-release audit and the next independent design review.
Report any unmet §1 or §2 condition with its effect on the claim.
