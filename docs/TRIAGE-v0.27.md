# v0.27 triage — Which facts can a conversation keep?

**Scope at `c6c4e21` relative to `v0.26.0`.** The
[plan](ROADMAP-v0.27.md) grew to include a single chat, faster
verification and transfer between domains. The last experiment
reveals a specific problem. Move an unrelated sentence about a
cat in front of Nora's report. The experimental reader now stores
the reported number as fact. That result argues for testing which
claim a speaker qualifies before changing what chat remembers.

The [previous essay](blog/when-two-readers-agree.md) promised a
different test. Did an earlier request actually take effect after
the speaker corrected it? **That experiment did not start.**
The simulation and the language experiments cannot answer it.
Section 3 keeps its independent construction requirements intact.

## 1. What someone can run

[`python chat.py`](../chat.py) opens the local conversation. The older
`python experiments/scale_chat.py` command still works. A shared interface
does not make every experimental reader active. The
[session](../experiments/dialogue.py) chooses bindings according
to its options. A [replacement](../experiments/reader_registry.py)
uses paired cases, protected behavior, resource limits and a trusted
evaluator. It applies in that process. There is no persistent
selection service.

| Goal in the plan | Evidence at rotation | Decision |
|---|---|---|
| Return to a personal report after a calculation | [The runner](CHAT-RESULTS.md) gets a conditional 60 miles after speed and density examples. Changing the daily distance changes the answer. Starting fresh loses the report. This works offline with no model. | Shipped for those examples. Separate activities, breaks and a reused hypothetical interval remain open. |
| Use an external source | [Local rates](DESIGN-source-rates.md) supply three eggs per dozen. With the weights, `python chat.py --facts examples/rates.json` can answer 16 eggs for 64 cookies, then 24 cookies from six eggs. The challenger cut unsupported calculations from 5 to 1 of 20, losing one of 11 complete dialogues out of 16. | Keep the ordered reader. Ordinary notes, changing passages and questions about missing details remain open. A post-hoc nearest-unit control matched every live direction choice. |
| Learn a new term and a condition in the session | [Terms](DESIGN-concept-chat.md), [conditional labels](DESIGN-conditional-relationships.md) and [object counts](DESIGN-object-quantities.md) are available experimentally with installed weights under `--concepts`. With setup supplied, the reader assigned 14/16 shuffled lists correctly. Mention order got one. | With setup read from text, completions rose from 4 to 14 of 32 new scripts. The distinction between a reversible label and a permanent change remains open. |
| Distinguish assertion, doubt, denial and a report | [Paired training](DESIGN-claims.md) recovered all twelve earlier missed rules. On new scripts it cut unwanted changes from 19 to 1 of 72 and **reduced** completions from 12 to 10 of 36. Both speaker directions passed in 7/12 pairs. | Keep paired inside the experiment. The old twelve are regression cases. The new results leave open when to ask for clarification. |
| Teach a reporting verb | With the required local readers `--lessons` can bind a word to a meaning without fitting weights. [Both assignments](DESIGN-external-verbs.md) succeeded in 16/64 speaker reversals. Eight of 24 unquoted definitions were learned, all in the shorter set. A cousin's usage became an unwanted definition. | Opt-in only. Preserve separate measures of endorsement, attribution, word meaning and retention. Local reproduction depends on the English vocabulary and weights. |
| Hold an open conversation | [Trial two](CHAT-RESULTS.md) reached the last answer in two of six exchanges with optional local generation. Both had grounding errors. On the next six, local history completed two, fresh sessions one and offline chat zero. | Partial. No general chat claim, outside actions or measured human uptake. Correcting known examples after inspection supplies regression coverage only. |

The recipe's imagined share and the later return to the speaker's
actual supply remain distinct requirements. A local model identifying
the requested numbers and exact code computing the product still
leave open whose share it is, whether six eggs ever existed and
whether the source gives a baking time.

## 2. Research decisions and remaining dependencies

Each comparison below has its own authors, denominators and controls.
The [analysis](../experiments/ANALYSIS.md) and [discoveries](DISCOVERIES.md)
record individual experiments. The [backlog](BACKLOG.md) keeps their
failure cases. Adding the scores across studies would count inspected
questions again and mix tasks with different amounts of help.

**Which relationship did the person mean?** The
[visibility audit](VISIBILITY-AUDIT.md) closes the A29/A30 diagnosis.
The old identical cues required two different pointer decisions.
After resolving the withdrawal, both rows can use the same address
because it names the surviving quantity in each. Fixing A10 raised
the inspected symbolic result to 89/96. All seven remaining misses
occur before assignment. [C8 and D12](FOLLOW-UP-RESULTS.md) each
show two seeds beating the rule on the intended inputs. One correct
number hid a wrong change. The dedicated withdrawal reader still
lost to the contextual rule. Keep clarification cost, accepted errors
and abandonment in the human wording study. That study still needs
independent people, unseen constructions and equal opportunities
to correct a reading.

**Which numbers belong together?** [Overlapping sources](DESIGN-word-problem-coverage.md)
share 7,146 of 7,473 GSM8K training questions verbatim. Keep
duplicates in the same split for the [operand comparison](DESIGN-word-problem-pairs.md).
The [linked reader](DESIGN-quantity-revision.md)
identified 63–65 of 72 turn types across seeds but only 9–12 of
24 exact edits. Every seed proposed something on 19/24 old negatives.
Keep the veto on a proposed edit. Do not give that reader authority
to initiate one. The [grammar preview](DESIGN-rate-intrusion.md)
also proposed changes on unrelated questions.

**Who owns the object, and who said this?** Supplying the readings
solved all [18 owner and speaker swaps](DESIGN-owners.md). The cased
reader solved six. The [correction reader](DESIGN-edits.md) finished
51/60 branches from one writer and 4/60 from another.
[Memory and grammar](DESIGN-person-memory.md)
identified 24/24 speaker families when a shortcut could do the same,
and 20/24 with one person missing against zero for the shortcut.
[Fallback](DESIGN-speaker-fallback.md) restored eight older losses
but doubled fresh wrong speakers from two to four.
[Separate votes](DESIGN-separate-vote.md) gained five chats and
added six bystander mistakes. Requiring the right answer about
each owner after a report is a prerequisite for assessing attribution.

**Should this turn change a record?** The [dispute test](DESIGN-disputed-capacities.md)
found that a denial could create a spurious dispute.
[Continued training](DESIGN-stance-transfer.md) preserved only 8/103
earlier lesson completions in two arms. Isolating updates kept all
103 but gained no direct pairs. That comparison is diagnostic because
four names recurred and a number guard blocked two statements.
[Fixed measurement positions](adr/0065-quantity-positions.md)
exposed identical inputs for opposite readings in 16/24 families.
[Repeating labels](DESIGN-repeated-labels.md) got 78/96 raw decisions
and zero complete chats. [Joint role and permission predictions](DESIGN-label-binding.md)
reached 38/96 at best on new chats, with 22 false saves on 120
controls for that arm. None of the crossed quartets passed.

**Which statement does the qualification modify?** Each pair
requires two successful conversations. One asserts a capacity.
The other qualifies it. Both need the correct memory and reply.

1. On [BU/BV](adr/0071-qualifier-pairs.md) the sentence reader
   completed 64/96 pairs, versus 63 without the boundary feature
   and zero for the earlier frozen reader. Given both alternatives,
   choosing the shorter measurement sentence finds 94 direct
   assertions. Chat sees one at a time.
2. On [BW/BX](adr/0072-equal-length-qualifications.md) all lengths
   tied within pairs. The same sentence reader completed 34/96,
   including 6 denials, 11 uncertainties, 12 hypotheses and 5
   reports out of 24 each. It saved 41 unsupported limits in 120
   controls including the additional speaker swaps.
3. [Reversing the two sentences](adr/0073-qualifier-order.md)
   changed the total to 33. Eighteen pairs were lost, seventeen
   gained. Only 16 passed both orders. Two uncertainties replaced
   known limits and both answers were wrong. This reuses the
   opened examples.

Keep these readers experimental. A new test of the link between
a qualification and a proposition needs both orders within each
family, independently varied speakers and owners, and direct
assertions alongside denials, uncertainty, assumptions and reports.
Score exact readings, citations, replies and writes across stores
with missing and known facts. Also count older successes lost.
A system that declines everything cannot pass both halves.

**What transfers?** The [shared episodes](PAIRED-EPISODES.md)
separate the intended intervention from the achieved outcome.
The [six-seed comparison](TRANSFER-RESULTS.md) tested noisy reports
after exact interpretation. At the first budget reaching 80% in
every seed, pairing reduced the required sensor labels from 128
to zero. Text still needed 32 with either method. The likelihood
rule with known reliabilities needs zero labels and attains
86.7355% in expectation.
Hard replay lost up to 22/192 old answers in the first run.
Distillation lost up to 11 in the repeat. Keep independent models.
Before choosing a shared core, require genuinely unfamiliar
relationships, disjoint stories and a control with a frozen random
core. A comparison of a recipe, a ratio and an inventory with
swapped data and new words remains open.

## 3. The review incumbent and the two-release audit

**Corrected requests, [plan §§1–2](ROADMAP-v0.27.md).** Retain
the [reviewed design](DESIGN-corrected-requests.md) separately.
The [timer pilot](DELAYED-CORRECTIONS.md) supplied the initial
plan. Its guard permits proposals in three of 72 simulated worlds.
The six faulty policies all failed. Its example receipts predate
the required independent authorship and seal.

| Requirement | Disposition and consequence |
|---|---|
| §1 independent construction | Unstarted. No sealed histories, labels by cutoff, tied-time and identity pairs, or frozen corruption table. There is no construction verdict. |
| §1 information limits | Unmeasured. Publish the four separate control scores and ceilings before scoring the reporter. A perfect control invalidates its contrast. |
| §2 reporter and independent verifier | Wait for §1. No judgment on application time, parent identity or current completion has been earned. Keep future events hidden and execute the declared corruptions. |
| Later language study | Vary wording with histories fixed only after §2. A successful chat edit cannot establish that the corrected action happened. |

The two other [review finalists](../reports/design-direction-v0.27.json)
remain parked. An unchanged result with a different derivation needs
independently tagged intermediates. A test of which words mattered
needs validated replacements. Neither supplies action identity.

**v0.26.0** — [roadmap](ROADMAP-v0.26.md), [notes](RELEASE-v0.26.0.md),
[essay](blog/when-two-readers-agree.md). On 32 solvable questions
the rules got 15 correct and the learned seeds 13, 13 and 12.
Agreement preserved every learned error. The [regression test](../tests/test_natural_chat.py)
now checks that “the volume only doubles, keeping the revised mass”
preserves the tripled mass. The original comparison stands.
The [ratio check](../experiments/scale_proof/README.md) still covers
two positive-rational contracts. The result says nothing about
the intended reading of a sentence.

**v0.25.0** — [roadmap](ROADMAP-v0.25.md), [notes](RELEASE-v0.25.0.md),
[essay](blog/the-checks-that-could-not-have-said-no.md). The
[second declaration run](../experiments/house_rules_verdicts.json)
decided 14,063 inputs without a fall-through. The registered
control did not separate the verdict. Its ceiling was 0.736842
against a 0.784211 threshold. Each mapped detector was exercised
on live material and fired. The 32 mutants were descriptions.
None executed. The harness observed no writes of admitted names
to its outputs.
The 0/30 inbound result supplies no estimate of demand.
[Run one](../experiments/superseded/README-house-rules-run1.md)
remains superseded. The prompt and HTTP profiles still attach no
symbol ledger. Local word lessons do not admit a formal symbol.
The matcher still rewrites `sum_total` and records the discarded
suffix. The reserved prefix guard operates only at declaration.

**Other obligations reviewed at this rotation.** Keep the detailed
triggers in the [previous audit](TRIAGE-v0.26.md) §§3–4 and
[backlog](BACKLOG.md). These are decisions to defer.

- Declaration repair awaits a funded independent draw with its
  edit algebra committed first, two identical decoding passes,
  separate checker, control ceiling and executable containment
  tests. No yield or failed draw exists. The naming review stays
  negative. A session term gives no new address for the unnamed
  bulk of the library.
- This is **decision five** for HANDBACK and **cycle five** honoring
  STRANGER-GATE, counting v0.23–27 inclusive. HANDBACK still needs
  at least 15 restricted guest cases and a result that warrants
  asking. No new chat route leads to the library write gate.
  The prohibition remains and the adversarial test is unrun.
  A false fact in a chat still matters. The test of library
  integrity cannot catch it.
- The cost ledger takes its **eleventh deferral**, v0.17–27
  inclusive. Text latency and test runtime measure neither
  answers per joule nor answers per dollar. The changed scorer
  precludes a direct comparison with v0.17. TOLL still needs
  a denominator or a registered calibration. DIMENSION needs
  a test that exposes unit or rounding errors.
- The live B7 refusal stands. Plan mode requires its own live
  evidence. Admitting an echoed call requires a wire test and
  amendment. GUEST AXIOM awaits an external correction log and
  drawing rule, with exploratory B6 still open. ECHO needs an
  independent adjudicator or a narrower claim. VERDICT, DEBT
  NOTES, COURIER and WORD OF HONOR stay parked under the
  recurring [item-or-park decision](ROADMAP-v0.22.md). None
  feeds this cycle's work.
- The [other recorded parks](TRIAGE-v0.26.md) remain subject to
  their existing population and independence checks. Before an
  admissibility question, require a partition witness. Ordinary
  chat clarifications do not supply one. Before a containment
  claim, execute the sealed attempts. For a control intended
  to void a claim, show that its threshold is reachable.

## 4. Verification, pins and cost

The [release study](RELEASE-SHADOW.md) measured 6 h 13 min 37 s
from the start of the green v0.26 run through public verification.
The 66-test selection reproduced those outcomes but omitted 3,256
tests. [Exact lookup](ANALOGY-COST.md) preserved all 45 module
outcomes. [Single-pass rendering](SHAPE-PROBE.md) kept every
winner on 12,777 trees. The production search fell from 80.70
to 49.50 seconds across separate measurements. On [one staging
test](WRITER-PROFILE.md) the atomic corpus write took about 3 ms.
Repeated matcher loads dominated. Test isolated accepted, refused
and rolled-back changes against the full run before changing
verification policy. **Five to fifteen minutes through publication
remains a target.**

A comparison of `v0.26.0..c6c4e21` found no change to `data/`,
`data_holdout/`, the served grammar or the throughput task file.
The two modified existing test modules cover the natural chat
regressions and transliteration. No scoring guard was repeatedly
weakened and reset.

| Changed input or check | What the comparison requires |
|---|---|
| Relation renderer at `bfb12c3` | The [dated successor](../experiments/single_pass_relations_prereg.json) advances the matcher source from `77b7a07a…` to `f0aee75d…`. The [signature report](../reports/signature_matches.json) changed only its writer digest. The ambiguity and convention pair probes changed only provenance. |
| Two historical censuses | Replacing the originals broke the earlier seals. [Rebuild tests](../tests/test_render_provenance.py) keep both originals and account for the matcher hash in both, plus the erratum writer in the cold registry. The portable check supplies the recorded host observation. There is no new cold reading. |
| Erratum report | [No previous refusal changed to an answer in 410 turns](../experiments/erratum_probe.json). The check detected its one planted example. Three of five capability pins differed from the original journals. The window spans earlier releases. |
| Opt-in transliteration sweeps at `dbd7c14` | [Historical checks](../tests/test_transliteration.py) replay the comparison and the rate at their recorded revisions. A separate current rate checks all 6,414 round trips. The historical outputs remain sealed. Git history and `COROLLARY_SLOW_TESTS=1` are required. |

The registration commits `7a47a8a` and `27d358d` still precede
`32d505a`. For the latest comparison `2fe25a1` precedes
`bf30d57`, which precedes `92e89b5` and then `c6c4e21`. The
first freezes the readers, the second records the equal-length
test and the third predicts the reversal effect on opened cases.

This audit covers the work entering release. The seven ledger
verdicts, pinned WordNet run, complete suite on a frozen revision,
independent design review and public download checks require
their own evidence. No timing or focused replay here closes them.
