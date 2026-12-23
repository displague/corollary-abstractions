# v0.29 triage — Who has the tiles after the trade?

[Plan](ROADMAP-v0.29.md) · [Design](DESIGN-whose-box.md) ·
[Analysis](../experiments/ANALYSIS.md) · [Discoveries](DISCOVERIES.md) ·
[Backlog](BACKLOG.md)

**Scope** covers `v0.28.0..591f721`. In [story seven](adr/0163-matched-cues.md)
Rinva traded her 32 tiles for 56. The experimental reader used 32
and answered 12 mosaics instead of 21. Its arithmetic check passed.
**Keep the existing chat readers.**

## What a person can try

* [`python chat.py`](../chat.py) still handles the trip at 20 miles a
  day, `(12-5)*3`, “Why?” and `reset`. The new [formula cache](adr/0117-law-refresh.md)
  rereads all four files, reuses compilation for unchanged bytes and
  declarations, and keeps session state separate. Median reset fell
  71.5–72.6% across six comparisons.
* With [earlier dependencies](CHECKPOINTS-v0.27.0.md),
  `--facts examples/rates.json` supports 16 eggs for 64 cookies and
  24 cookies from six eggs. `--concepts` and `--lessons` remain opt-ins.
  [Qualified Rust](adr/0093-native-people.md) in `--participants --compare`
  cut 2,544 warm replies from 13.42 to 11.43 seconds in total.
  Follow-ups barely moved. Participants gained three report scripts
  and lost three scaling scripts. Optional `--local` replies remain unverified.
* **Shipped for evaluation.** [`python evaluate.py --saved`](../evaluate.py)
  displays [recorded results](../experiments/results/assembled_assignments.json).
  [Live replay](CAPABILITIES.md#replay) needs research inputs. Each of
  22 fixed configurations saw 2,032 histories and 2,714 messages.
  Plain chat got 17 right, 81 wrong and 1,152 unscored on 1,250
  language questions, plus 500/500 expressions and 11/16 scripts.
  The learned ownership panel got 328, 384 and 538, plus 500/500
  and 12/16. [Archived shared-prompt Qwen](adr/0151-assembled-evaluation.md)
  got 358 language answers. There is no matched Qwen trial on the
  new ownership conversations. No task-specific selection or overall win.
* The [formal prompt](../scripts/harness.py), [HTTP service](../scripts/serve_chat.py)
  and [conditional sessions](../scripts/conversation.py) remain separate.
  Exact graph references, restart, missing handles and question-to-assertion
  round trips still need joint replay before sharing state.

## Current priority — one measurable conversation

The [runner](../experiments/system_evaluation.py) grew from
[four configurations](adr/0151-assembled-evaluation.md)
on 1,876 histories to [ten](adr/0155-remember-rates.md) on 1,932,
[eighteen](adr/0158-disputed-evidence.md) on 1,964 and finally 22.

| Question | Outcome and decision |
|---|---|
| Does a share overwrite the recipe? | [Reusing earlier edit votes](adr/0152-recover-edits.md) raised correct edits from 1/3 to 3/3 and kept the three-egg answer. On 32 new histories the share panel never ran. Both experimental configurations got two right, 20 wrong and two unscored, plus four extras on eight unknowns. [Supplying roles](adr/0153-deferred-rates.md) gave 22/24. Reversing the rate gave zero. |
| Can a rate arrive before a question? | The [expanded reader](adr/0155-remember-rates.md) got 5/24, four with units, and missed all eight corrections. Mention order got 16/24 and all eight reversal pairs. [Holding order fixed](adr/0157-order-contrast.md) left both methods at zero of twelve pairs. |
| Does a correction affect this claim? | [Checking occurrences](adr/0158-disputed-evidence.md) withheld the stale 56. Across eight new quartets, wrong answers fell from seven to one and numbers after withdrawals from seven to three. Correct fell from 12 to eight. Five unchanged answers were lost and one repair gained. Neither panel completed a quartet. Seed 11 completed one when run separately. |
| Does excluding absent owners suffice? | Of [18 omissions](adr/0160-owner-failure.md), five lacked action votes, eight failed decoding and five split the vote. [Masking](adr/0161-candidate-mask.md) raised exact mappings from four to eight of 24 with units supplied, doubled wrong mappings to four and solved zero complete pairs in chat. Retain as a control. |
| Did the new reader learn ownership? | On the [first writer](adr/0162-learn-assignments.md) the learned panel got 12/24 right and four complete pairs with units in chat against two pairs for masking. Two earlier answers were lost. With supplied units, uniqueness tied learning at 9/12 and a later preposition rule solved 12/12. [Another writer](adr/0163-matched-cues.md) held those cues fixed. The scorer alone got 3/12 pairs. Restoring the action decision removed all three. Chat got zero right, one wrong, 23 unscored and no extras on twelve unknowns. The second writer also introduced harder stories. |

**Prerequisites for replacement.** Before more fitting, preserve repeated
descriptions and test words that reverse a relation. With supplied units,
local word IDs separated two of four collisions. Spelling separated
all four without deciding their meaning. Follow each link through
intent and storage. To defend a revised answer, separate
another person's or project's event from a correction, trade, withdrawal
and recovery. Check preservation and both owners on new histories.

## §1 — When would the owner change the answer?

**Shipped for supplied readings.** The [two views](../experiments/possibilities/README.md)
settle the [earlier question](DESIGN-what-follows.md). Enumeration matched
all ten masks and 64 records. The checker caught nine corruptions.
Chat state stayed intact. Always open got 29, last mention 39 and
accepting Jo as the user 55. That last control got all 32 assumed
answers. Only the endorsed view exposed its error. Zero English readings were inferred.

**Policy shipped, English partial.** The [first two populations](adr/0095-reading-the-owner.md)
passed 930 records each with supplied readings, including 420 changes
to the other item and 90 refusal probes. All 17 corruptions per set
were caught. The rotation shortcut got 60/60 decisions in one block
and zero in each other block. The changed number range revealed the
target. Count those revisions only for invariance. The first readers
failed to beat the 20/45 blind ceiling or pass all refusals. Plain
chat gave zero numeric hits on 360 answerable questions.

On each of [two more populations](adr/0096-joint-reading.md) all three
joint fits got 408/420 actions and 40/45 pairs, including both orders
and both real continuations where required. Only seed 23 cleared both
evidence tests. All six replays on the first populations missed refusals.
The grid assumes a capacity question. On [ordinary messages](adr/0099-session-questions.md)
plain chat abstained on all 24 and a unanimous candidate gave a capacity
on six present-count questions. Retain the refusal probes.
Keep writes disabled for this study. Human readability is untested.

## §2 — What still blocks a reliable answer?

**Partial.** Each comparison here tests a candidate or control.
None met the requirements for replacing the ordinary reader.

| Question | Findings that limit the claim |
|---|---|
| Can the source support a count? | [Property training](adr/0101-inventory-properties.md) completed 9, 12 and 7 of 24 pairs. No method completed a [missing-combination pair](adr/0102-missing-combinations.md) with an explicit missing answer. [Keeping shared words](adr/0104-constant-words.md) raised six to twelve pairs. [Checking endorsement](adr/0105-endorsement.md) restored 12 after a denial of 25 but kept only one old pair. Distinguish denial, missing evidence and unreadable input before acknowledging a claim. |
| Who authorized an edit? | [Commitment](adr/0109-commitment.md) beat strict Qwen on pairs but [acknowledgments](adr/0110-acknowledgment.md) endorsed unsupported facts. [Matching punctuation](adr/0111-quantity-repairs.md) dropped a shortcut from 24 stories to zero. Chat solved 3/32 against 11. [Identical turns](adr/0112-live-corrections.md) gave 20/128 against 86 strict and 111 reviewed. Vary speaker and eligible targets independently, preserve ambiguous state and inspect both explanations. |
| Which object was observed? | [Observer roles](adr/0113-observer-roles.md) accepted 22/32 openings. On fresh sessions they raised 13 to 49 correct of 128 but allowed two unsupported edits. The earlier encoding lost [sixteen contrasts](adr/0114-observer-vocabulary.md). [External scores](adr/0116-verb-transfer.md) gave 60/128 against 58 shuffled. [Joint training](adr/0119-initial-facts.md) gained 28 on opened material and lost two on fresh stories. [Supplied frames](adr/0120-counted-or-container.md) still left all 32 similar-object sessions unanswered. |
| Did the right fact change? | [A suffix change](adr/0121-counted.md) broke 23/23 readings. [Balanced endings](adr/0122-balanced-items.md) recovered 20 but lost nine EWT development hits. [Item histories](adr/0124-item-histories.md) gave 56/128 against 24 previously and 77 for reviewed Qwen. [Optional containers](adr/0125-optional-container.md) admitted a denial. [Omissions](../experiments/owner_replay/MISSING.md) exposed twelve insertions. Test a new fact and proposed edit in the same position, including hidden writes. |
| Who endorsed the amount? | [Restored labels](adr/0126-speech-authority.md) gained 46 earlier answers but lost to sparse classification on fresh pairs. A [signed dictionary](adr/0128-lexical-authority.md) tied shuffled training at two quartets. [Both subject orders](adr/0129-judgment-addresses.md) gave the simpler reader 8/16 twice against seven and five. Check the speaker and act before lookup. |
| Which terms belong together? | [No unanimous parse](adr/0130-inventory-coverage.md) on twenty old questions. [Context training](adr/0132-inventory-context.md) gave zero split answers. [One prior message](adr/0133-source-counts.md) recovered 17, then six of 24 on a new writer. [Noun boundaries](adr/0134-noun-boundaries.md) raised six to 13 on replay but lost seven earlier answers. Require the whole compound, owner, unit and an assertion. |
| Which event supplies the quantities? | [Typed requests](adr/0135-typed-requests.md) got 355/1,250. None of four correct named answers identified both owner mentions. [Event roles](adr/0136-event-roles.md) recovered 12/16 old address pairs and zero new answers on the first writer. [Overlap](adr/0137-observations.md) selected 22/22 sources but yielded nine unsupported numbers on ten other questions. [Inquiry detection](adr/0138-inquiry.md) cut unsupported numbers from ten to three at a cost of two correct answers. |
| Which calculation applies? | [40/40 sources](adr/0139-turn-programs.md) yielded 14 correct answers. [Pair-only errors](../experiments/TURN-OPERANDS.md) outnumbered operation-only errors 109 to 43. [Pair training](adr/0140-binding-quantities.md) solved 1/12 changes. [Request detection](adr/0141-current-requests.md) cut premature numbers from 416 to one but lost four standalone answers. [All 28 answers](adr/0142-program-availability.md) were executable. Two reached chat. Keep missing evidence and no request separate. |
| Whose share was requested? | [Share handling](adr/0143-personal-quantities.md) protected 24 originals and missed four edits. [Target decisions](adr/0144-role-queries.md) rose from six to 16 of 24 with two complete splits. [Legal choices](adr/0145-legal-roles.md) still missed eight divisor-first questions. [Generated rates](adr/0146-rate-styles.md) gave 541/541 versus 6/24 independently phrased. [Corrected joint plans](adr/0147-joint-plans.md) lost 23 public answers. |
| Who actually received it? | [Longer clauses](adr/0148-assignment-clauses.md) tied repetition at 3/12 splits and lost nine earlier answers. [Distinct names](adr/0149-unseen-people.md) removed 16 unsupported numbers with zero correct personal answers. [Lexical links](adr/0150-repeated-actions.md) got 34/48 with supplied units, tied filtered spelling and included an observer in all eight wrong splits. Test real allocation against observation, denial and proposal. |

**Shipped for research.** [Guarded voting](adr/0115-native-vote.md)
saved 52–55% on four-turn medians. [Skipping unused forward states](adr/0118-forward-padding.md)
saved about 9% in another test. [Backward reuse](adr/0123-reverse-states.md)
saved 17–18% on two votes. [Qualification reuse](adr/0127-qualification-reuse.md)
saved 33.6% on qualification, 4.5% through one conversation.
[Inventory votes](adr/0131-inventory-native.md) matched 278 decisions.
Keep the [native comparisons](../experiments/rust_executor/README.md)
separate. Promotion requires a working reference, cheaper Python control,
state and error parity, whole-reply costs, qualification and rollback.

## Drift across two releases

* [v0.27 plan](ROADMAP-v0.27.md) and [release](RELEASE-v0.27.0.md).
  §1 answers the [two-box question](blog/the-cat-on-the-sofa.md)
  with supplied readings.
  The cookie dialogue still lacks the joint test of imagined division,
  actual supplies after a detour and missing baking time. Keep term
  lessons, one-position versus whole-list corrections, implicit absence
  and reversible state as prerequisites for claiming durable learning.
  Retain [A29/A30 and seven scanner misses](VISIBILITY-AUDIT.md).
* [v0.28 plan](ROADMAP-v0.28.md) and [release](RELEASE-v0.28.0.md).
  The [two baskets](blog/the-second-basket.md) still test direction.
  [Order](adr/0098-question-order.md) recovered 33/35 distinctions but
  only 0, 1 and 3 of 24 signed pairs. [English training](adr/0107-english-sources.md)
  added 73 wrong numbers and broke undo. [Contextual vectors](adr/0108-contextual-quantities.md)
  solved 1/16 reversals. Before claiming composition, audit the 386
  training and 101 held chains for shared families. Retain receipts,
  payments, net and stock on identical names, missing opening stock,
  a second item, implicit requests and question-blind controls.
* **Product gap in both plans.** Jo's belief, the actual limit and
  why after a detour still require one supported session. Retain both
  sentence orders, bystanders, competing nouns, AZ10's denial, quotations,
  what-ifs, empty and conflicting memories, reset and undo. Require all
  1,750 public outcomes and 16 traces, fresh writers, three independent
  fits, matched information and retries, failures, coverage and cold,
  median, tail and per-success costs by device. Clarification recovery,
  abandonment and general conversation with real users remain unmeasured.
* **§3 partial and parked pending source roles.** [Plural repair](adr/0104-constant-words.md)
  restored four answers, tying unfiltered lookup. Passage answers still
  need a revision, cited span, competing recipes, missing price or time
  and a directional comparison with literal lookup and [both encoders](adr/0082-embeddinggemma.md).
  The [six-seed pilot](TRANSFER-RESULTS.md) reduced sensor labels
  from 128 to zero at 80% accuracy. Text still needed 32. Before sharing
  weights compare independent fits, frozen adapters, joint training,
  replay, distillation and selective isolation on paired recipe, ratio
  and simulated inventory. Require new names and forms, broken pairs,
  random and rule controls, bidirectional label savings and retention.
  Park web ingestion, a vector service and permanent memory pending need
  and cost. [AnTT](adr/0084-antt-check.md) still needs a link from source
  to transition before a chat proof claim. Compiler migration stays parked.
* **§4 unstarted and independent.** [Corrected requests](DESIGN-corrected-requests.md)
  still owe the [original construction](ROADMAP-v0.27.md#1-first-establish-what-the-record-can-distinguish).
  Freeze independent event histories, parent and effect-time contrasts,
  ties, cutoff labels and literal corruptions. Publish ceilings and results
  for acceptance, arrival, hidden identity and always-incomplete controls.
  A perfect control voids its contrast. Only then compare reporter and
  independent verifier on every visible prefix. Neither [timers](DELAYED-CORRECTIONS.md)
  nor chat edits prove completion or authorize action.
* **Earlier parks** retain the [recorded triggers](TRIAGE-v0.26.md)
  and [prior decisions](TRIAGE-v0.28.md). No new library write route.
  STRANGER-GATE remains unrun and HANDBACK still lacks 15 restricted
  cases and grounds to ask, the seventh decision since v0.23. The local
  partition proves no general EARNED ASK claim. Keep declaration repair,
  naming, B7, GUEST AXIOM, ECHO, VERDICT, DEBT NOTES, COURIER and
  WORD OF HONOR parked under their existing triggers.
  Correction previews need refusal of ambiguous word or fact targets.
  Unnamed tracking needs indistinguishable visible histories. The
  cost ledger takes its thirteenth deferral since v0.17. TOLL needs calibration
  or a denominator. DIMENSION needs a scale and rounding test.

## §5 — Release cost and guard audit

**Partial.** [Launch through verified downloads](RELEASE-SHADOW.md)
took 3 h 11 min 25 s at v0.27 and 4 h 00 min 22 s at v0.28
(3 h 17 min 29 s from the retry). The 5–15 minute target covers
discovery, all seven ledgers, review, publication and download checks,
accounting for overlaps.

* [Guarded WRITE](WRITE-BATCH.md) matched 103 outcomes and 117 reports
  in both orders at `af95758`. Changing temporary paths explained six
  receipt differences. [Four methods](adr/0156-fixture-reuse.md) took
  433.64 seconds ordinarily, 92.24 guarded and 91.97 with another cache.
  Both [shape trials](SHAPE-REUSE.md) missed their speed targets.
* [Analogy](adr/0159-suite-cost.md) kept 45 outcomes and saved 50.49
  seconds. Three rebuilds still took 185.93 seconds. A separate
  [profile](adr/0164-fixture-costs.md) attributed 160.38 seconds to
  shared setup. Keep independent rebuilds and poisoning tests. No shortcut
  until same-revision discovery, invalidation, rollback, permissions,
  failures, cleanup and receipt behavior agree under review.
* **No repeated weakening of a guard found.** The cycle added 147 test modules.
  Only [one existing test module](../tests/test_write_batch.py) changed,
  with 167 lines added and none removed relative to the tag.
  Corpora, holdouts, formal scripts, protocol and reports stayed fixed.
  The [source manifest](../data_sources/manifest.json) added six pins
  for MAWPS, ASDiv-A exclusions and EWT. Keep [155 contaminated prompts](../experiments/OBSERVATIONS.md)
  as a separate control and the flawed [first plan fit](../experiments/PLANS.md)
  distinct from its repeat on opened data.
* **Scoring changes.** [Zero share calls](adr/0152-recover-edits.md)
  became a recorded routing failure when the original assertion stopped
  capture. [Unit scoring](adr/0155-remember-rates.md) accepted four
  renderings without changing scores. [Compound units](adr/0162-learn-assignments.md)
  and [exact occurrence checks](adr/0163-matched-cues.md) followed
  sealing. Replays preserved outputs and numeric outcomes. The analogy
  timing predates stronger mismatch and call-count checks.
* **Local asset checks.** The [roster](../experiments/check_assembled_assets.py)
  grew from [277 paths](adr/0154-asset-inventory.md) to 283 with rates
  and 286 with assignments, 20,069,136 bytes and 283 distinct hashes.
  Preserve all three duplicate control pairs and [earlier dependencies](READER-STATUS.md).
  Earlier preflight hashes apply only to their own rosters.

This audit records candidate evidence. A complete frozen run, seven
ledger verdicts including pinned WordNet, independent forward review
and verified downloads require separate evidence.
