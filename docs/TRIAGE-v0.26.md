# v0.26 triage — the local reader comparison and the unbuilt repair design

**Decision.** At the maintainer's direction, v0.26 covers the local experiment
comparing tiny and symbolic readers. The [plan](ROADMAP-v0.26.md) made declaration
repair conditional on a separate scheduling decision. That work **did not
start**. The experiment answers a different question. Can a learned reader
identify the intended changes more reliably than rules given the same cues?

This audit covers the experiment through `476670d` relative to `v0.25.0`.
It records the scope decision at rotation. It makes no claim of advance
registration for that decision or of a completed release gate.

## 1. What a person can try

`python experiments/scale_chat.py --compare` opens a local text conversation
with PyTorch. A person can inspect both readings, change an input, ask why,
transfer a change to a compatible formula or reset the session. The default
reader has 19,569 parameters. Exact code evaluates changes against 20
existing formulas. The older 14,405-parameter version is available
with `--legacy`. The first run trains missing weights locally. The optional
`--assist` sends context to a loopback service and requires confirmation.
It contributed no benchmark answers. See [the guide](NATURAL-QUESTIONS.md).

**No repeatable learned advantage.** The score requires the intended
output and the complete map of changes. All questions were AI-authored.
Seeds 11, 23 and 47 reuse the same questions. The
[scaling predictions](../experiments/scale_predictions.md) and
[natural-language predictions](../experiments/natural_predictions.md)
were written in the working tree. The [analysis](../experiments/ANALYSIS.md)
records the sequence of changes.

| Prediction | Result and evidence |
|---|---|
| S1, S5 | The mixed target was met and ordered pairing solved the triples after inspection. A post-hoc grammar solved all 3,086 mixed and 4,387 triple inputs. These splits cannot establish a need for learning. [First run](../experiments/results/scale_first_run.json) and [controls](../experiments/results/scale_reading.json). |
| S2, S6 | Both missed the 15/20 floor. The first scores were 8, 9, 8. The revised strict reader got zero on the second sample in every seed. Unknown wording stopped 23/24 prompts. |
| S3, S4 | Renaming preserved outcomes by construction. The [formula tests](../tests/test_scale_laws.py) and [chat tests](../tests/test_scale_chat.py) cover reciprocal factors and refusing area-to-volume transfer. |
| S7 | [Third sample](../experiments/results/scale_dialogue.json) met the floor. Each seed got 18/20 directly. The local rule got 16 directly and offered two correct readings for confirmation. Nine answerable inputs matched training patterns after masking. The model made one wrong offer per seed. |
| N1–N3 | All missed on [A and B](../experiments/results/natural_first.json). Rules got 23 correct and 10 wrong across 64 solvable and 16 unclear prompts. Learned runs scored 20/14, 19/13 and 21/14 in seed order. Wrong answers include answers to unclear questions. These samples then became practice data. |
| N5 | Partial on [C](../experiments/results/natural_transfer.json). On 32 solvable questions the symbolic rule got 15 correct, 7 wrong and missed 10. Seeds 11 and 23 each got 13, 5 and 14. Seed 47 got 12, 4 and 16. Every reader declined all eight unclear questions. On plain questions, 8, 8 and 7 correct out of 16 missed the target of at least half in every seed. On the ten readable scope questions with unseen masked cues, rules got five right and every seed got three. |
| N6 | Missed. No seed got a C question right that the symbolic rule missed. Requiring agreement retained all 5, 5 and 4 learned errors. [The shared misreading of a distance increase](DISCOVERIES.md) shows why agreement cannot establish intent. |
| N4 | [Integration tests](../tests/test_natural_chat.py) cover corrections, explanations, transfer and reset. After inspection and edits, rules got 25 correct and zero wrong on C. Seed 11 completed 10/12 development dialogues before further edits and 12/12 after. These are regression results. |

The [Lean check](../experiments/scale_proof/README.md) concerns two
positive-rational ratio contracts for density and molarity. It gives no
guarantee about language, the Python implementation or physical applicability.
[BACKLOG](BACKLOG.md) retains the unanswered comparison on independent human
questions with disjoint masked families, equal turn budgets and counts of
clarifications, wrong offers accepted and abandoned conversations.

## 2. Drift audit of the previous two releases

**v0.24** — [plan](ROADMAP-v0.24.md), [notes](RELEASE-v0.24.0.md),
[post](blog/the-question-it-bound-and-would-not-ask.md).
The [registered run](../experiments/protocol_uptake_run.json) supports
R-U1 on `corollary/protocol` with 87 receipts, 32/32 cells and restricted
controls at 21, 21 and 17 of 32. R-U3 remained unlicensed. The separate
[live B7](../experiments/protocol_uptake_b7.json) is **red**. The host
bound the right request to a router refusal and echoed a disallowed
`function_call`. R-U2 remains unlicensed. Text `WAITING` remains the
fallback. Neither the scripted check nor the new local prompt supplies
Codex prompt-tool support. HTTP requests still replay into fresh sessions.

**v0.25** — [plan](ROADMAP-v0.25.md), [notes](RELEASE-v0.25.0.md),
[post](blog/the-checks-that-could-not-have-said-no.md).
The vocabulary proposal became a library and a [second registered
run](../experiments/house_rules_verdicts.json). R-H1 covers 14,063
decisions with zero fall-throughs and all eight refusal codes reached.
R-H2's 0/30 supports no inference about demand. R-H3 remained unlicensed.
The prompt and HTTP sessions attach no symbol ledger. The declaration route still refuses
with `no_symbol_ledger`. Attaching a ledger needs its own design. A local
alias for a known quantity adds no relation, axiom, persistence or export.
The parser still rewrites `sum_total` and records the dropped suffix in
[the report](../reports/signature_matches.json). The declaration prefix
guard applies only at admission. The [formula adapter](../experiments/scale_laws.py)
rejects templates that needed a rewrite.

The [first run](../experiments/superseded/README-house-rules-run1.md)
remains superseded. Run 2's B3 exercised detectors on live material.
The 32 mutants were descriptions. None executed. B5 observed no writes under that
harness. B9's registered control did not separate the verdict and could
never reach its threshold on that half (0.736842 ceiling against 0.784211).
The 13/13 round trips and 16/16 adjacent-name mutants belong to B12.
They cannot establish containment.

## 3. Conditional work in §§1–2

**NEAREST YES stays parked.** The [course receipt](../reports/design-direction-v0.26.json)
selected a design. The comparison needed no declaration repair. Reopening
requires scheduling the [reviewed design](DESIGN-repairable-refusal.md)
on its own terms. No searcher, repair corpus or certificate shipped.
No R-R1 or R-R3 verdict exists and there is no R-R2 distribution to report.
In particular there was no failed draw and no measured zero yield.

| Dependency in order | Requirement retained if scheduled |
|---|---|
| R-PRE and B0–B2 | Freeze the edit algebra before the searcher exists. Seal the corpus in a later commit before the scoring tip, proving both ancestry steps. A new pinned free decoder must reproduce 200 lines byte for byte in two passes. Count distinct normalized lines, publish exclusions and require at least 58 refused and 38 scorable. The machine author supplies no human sample. |
| R-P0 | Implement search, the certificate schema and an import-disjoint checker together with every pin they move. Minimality concerns the frozen algebra and clauses c2–c5 only. A repair is an offer. Unparsed lines stay outside the design. |
| R-P1 and B0–B12 | Require a clean registered run with two declared outputs. Retain every stop in design §9. Freeze the split, control and effective margin at R-PRE. Check B11b's 50% single-edit stop there. Compute B11's family ceiling when labels exist, before reading B3's aggregate. The fitted control voids the result above the held-out majority rate plus ten points. Keep the registered enrichment and the exception for an unreachable ceiling caused by a majority rate above 0.85. An uncontrolled result cannot license R-R1. |
| Containment and reporting | B8 must sweep the committed tree with published exceptions. B12 requires 12 executable attempts across five site types with sealed detector IDs. Report clause counts, yields, ties and exclusions even on a negative run. The algebra itself can favor familiar errors. |

Preserve both B3 conditions. The floor is a flat 60%, and §3.2 withholds
an aggregate pass if one clause exceeds 70% of the scorable population.
Design §6 still says “registration-time family ceiling” for B11. Use the
explicit timing in §7.1, review S-1 and roadmap §1. The family can be
frozen before the draw is scored. Its ceiling depends on the labels.

The other §2 items stay parked. The reader comparison requires none of them.

| Item | What would reopen it |
|---|---|
| B7 Plan mode | A live run of `scripts/run_b7_roundtrip.py` with rollout evidence. Plan mode remains unmeasured. |
| B7 echoed item | A registered wire test and dated amendment. Accepting the echo alone would still leave an error string and `UNBOUND_ANSWER`. |
| GUEST AXIOM inbound | Commit both the drawing rule and an external correction log before the draw. Non-exhaust targets must be covered under the existing constructor or a dated amendment. First account for exploratory B6 on the 30 hypotheses or document why quarantine B1 must precede it. No person-wrong sample exists. |
| ECHO | A dated amendment must supply an external native adjudicator and disjoint reader or limit the claim to the second voice. The 0/50 and 0/500 remain construction stops. |
| HANDBACK | GUEST AXIOM needs at least 15 restricted cases and a collision or separator result licensing its question. Neither the local prompt nor ECHO supplies that result. |

**Count correction.** [v0.23 §3](ROADMAP-v0.23.md) first parked
HANDBACK. [v0.24 §2](ROADMAP-v0.24.md), [v0.25 §2](ROADMAP-v0.25.md)
and v0.26 §2 retain it. That makes **four** decisions including the first.
[TRIAGE-v0.25 §7](TRIAGE-v0.25.md) called the third the fourth and the
v0.26 draft says fifth. Neither supplies an extra cycle.

## 4. The §1.1 decisions and §3 parks

**STRANGER-GATE was honored for the fourth cycle and remains unrun.**
The four decisions are v0.23 §4.3 and v0.24, v0.25 and v0.26 §1.1.
[The local session](../experiments/natural_chat.py) resolves a proposed
reading to a calculation or a clarification. [The optional helper](../experiments/scale_assist.py)
rejects tool calls and checks proposed inputs and factors. All eight
[mocked helper tests](../tests/test_scale_assist.py) passed at the audited
snapshot, including a tool-call reply and a redirect. Neither path gives
untrusted text a route to the library write gate. Local training can save
weights. This inspection establishes no general containment result.
STRANGER-GATE and HOSTILE DICTATION remain prerequisites before any such
write stream. CHOKE and RECEIPTS → MUTANTS strengthen that work. Mutating
the gate would test the adequacy of the attacks. DEPUTY also needs its
own design checking semantic correspondence and separating execution
authorities.

**The cost ledger takes its tenth deliberate pass-over.** Count v0.17
through v0.26 inclusive from [grounded throughput §10](DESIGN-grounded-throughput.md).
The sequence reaches seven at v0.23 §4.3, eight and nine at the following
two §1.1 decisions. A warm CPU timing supplies neither answers per joule
nor answers per dollar. The course declined METER's budget extension.
TOLL and CEILING still have a denominator of one. They need ORPHAN or a
registered PRICE FIRST calibration probe. ORPHAN needs a design identifying
which pinned dependency frees the most program-dependent receipt kinds.
THIN-VERIFIER suggests a small independent verifier. It makes no such choice.
Ledger-first claims L1–L13 wait for a throughput reading. The scorer changed
after v0.17, so the next reading cannot be compared directly with v0.17.

**The required naming review answered no.** Clause
`c5_collides_with_library_symbol` refuses existing library names.
Teaching a local alias for a recognized input also leaves the unnamed bulk
unreachable. A naming design must specify a mechanism and how to falsify
its usefulness to a person. HANDLE's injectivity alone cannot do that.
HANDLEBAR needs that design and a use for hole terms. COORDINATES separates
exhaustiveness from addressing. The reverse lexicon still needs a benefit
over the handle table.

The remaining rows reconcile [the course](../reports/design-direction-v0.26.json)
with [BACKLOG](BACKLOG.md). Convergent proposals supply evidence.
The comparison schedules none of the following work.

| Item | Decision and prerequisite |
|---|---|
| PREMISE LEDGER | NEEDED, NOT PRESENT became WITNESS. First count recorded turns with two or more assumptions in force against the floor of 20. A necessity design must distinguish a refusal naming a missing lookup from one showing dependence on the premise. The population is unmeasured. |
| BORROWED PREMISES | Reconsidered as [v0.23 §4.3](ROADMAP-v0.23.md) requested. Supposition exists, but editing multipliers does not supply API callers with real premise sets, the need named in [the v0.20 receipt](../reports/design-direction-v0.20.json). |
| CANARY-CURVE and DIMENSION | CANARY-CURVE still needs enumeration. The actual comparison touches evaluation, so DIMENSION became eligible as a rider. Declined here. Relative factors do not exercise dimension mismatches or outward rounding. Any such rider still needs an evaluation task capable of exposing those errors. |
| MIRROR FRAGMENT | PREIMAGE contributes an injectivity probe. The population check still needs 300 renderable entries each with two content lemmas outside the nine boilerplate words and 40 distinct content lemmas overall. The hand-bound formula names do not establish that population. |
| SAMESHAPE → SEPARATOR | First count at least eight published EXACT, SPECIALIZATION or exhaustively enumerable FAMILY claims relying on head aliases or big-operation prefix truncation. SHAPE alone makes no identity claim. The proposed domain may miss the relevant differences. |
| DEVIL'S RANKER, SEEP and CEILING LEDGER | Respectively require 50 recorded turns each with at least two legal alternatives, a fingerprint design that can find sealed values without republishing them, and a held-out defect selected independently of the category list. |
| CARRYOVER → LEDGER | Series 3 reduced this to an offline census. The draft's list omitted it. No scheduled item needs the census and the refusal of persistence stands. |
| SEAM, FRONTIER and EXHIBIT | No open goal object supports splitting or a residual subgoal. Opaque assumptions support no derivation of inconsistency. Revisit with a design for obligations and a test of their usefulness. LAPSE separately needs observations. |
| DEMAND, ONE STEP, STRANGER and C-V3 | Still need a separately sourced question population or human marker. Canonical bracketing waits for C-V3. STRANGERS merged with PREIMAGE into STRANGER-DECODES and was dropped because a pinned grading reader already exists. |
| TWO WITNESSES and independent second reading | Keep the conformance prerequisite in [v0.22 §4.3](ROADMAP-v0.22.md), with TWO JUDGES behind it. CROSSTALK adds `UNCOMPARED` below a registered overlap floor. The local readers share extraction. Their agreement cannot meet an independence claim. |
| HALFLIFE and NO-FLIP | The recorded window had 0/220 regressions to attribute. Reconsider the improvement arm on library growth in a recorded journal window. No corpus change here. |
| VERDICT, DEBT NOTES, COURIER, WORD OF HONOR | Apply the stop rule in [v0.21 §3.5](ROADMAP-v0.21.md), extended to these four by [v0.22 §4.3](ROADMAP-v0.22.md). Park each probe because no scheduled item depends on it. |

**Standing checks.** EARNED ASK requires a partition witness for any
question the admissibility path mints. Otherwise it must return ambiguity.
The local prompts are ordinary clarification text without that witness.
The next containment gate still needs executable attempts and sealed
detector IDs. For a blind control, freeze the family, tie-break and
threshold, check the effective margin and family ceiling, and publish
the fitted class distribution. A threshold that cannot fire is a
construction defect. Direct policy comparisons
do not test that gate. The `name_sweep` positive control still depends on
the checkout. Nested virtual environments and new documents quoting
admitted names still affect the live B5 sweep.

**Older parks.** The triggers in [v0.23 §4.3](ROADMAP-v0.23.md) and the
design receipts `reports/design-direction-v0.19.json` through
`reports/design-direction-v0.26.json` remain in force.

- The resolver needs its own registration, blind control and K measurement.
  The `conform` route must consume the advertised bindings under test or
  correct its advertising. G5 still requires scoring conditional answers,
  questions and exhaustion against registered outcomes with a reachable
  bar when the served proposer is revisited.
- SELF-SEED needs proof-gated corpus growth. UPSTREAM-PATCH awaits outside
  participation and FOREIGN-SEAM remains a feasibility study. Realization
  parameters need a demonstrated gain over grammar. The `mathlib_head`
  budget is a resource decision.
- CROSSING needs 20 real corrections. LONG CON retains its planted
  adversarial sequence and write prohibition. BITROT stops on any
  undetected changed answer. UNSAY/RECALL, ATLAS, ABSENCE, RATCHET,
  GRAFT, IF, TRANSPLANT and the remaining earlier probes retain their
  [recorded conditions](ROADMAP-v0.22.md). No local reader result
  supplies those prerequisites.

## 5. Pins and release gate

Between `v0.25.0` and `476670d` there are no edits to existing tests,
corpora, served scripts, protocol files or throughput tasks. Both earlier registration orders still verify by
`git merge-base --is-ancestor` (`d954114` before `4d44b43`, and
`7a47a8a` and `27d358d` before `32d505a`). All six question sets match
the LF digests in the five reports. The earlier perfect
grammar control and all missed predictions remain visible. No scoring
guard was repeatedly relaxed or repinned.

`python scripts/cold_registry_census.py --check experiments/cold_registry_census.json`
matched seal `a4f38d5520dc148f…` at the experiment snapshot. The registry
still covers 196 scripts, 47 marked sites and 24 kinds. The grammar and
capabilities digests remain `6cf86f0c…` and `79a0f6dc…`. This checks the
registry only. The previous cold reading retains its clean-PATH subprocess
scope. No new cold reading follows from an unchanged seal.

[Roadmap §4](ROADMAP-v0.26.md) requires the decision in the plan itself.
The repair-specific construction, two-pass, B8, B11 and B12 clauses are
conditional and unexercised. The experiment's misses are reported in §1.
The release still requires the following evidence independently of this audit.

- Record the report regeneration verdicts in the notes. Keep the declared
  pre-scale decomposition snapshot. Run `ingest_wold.py reach` with the
  pinned archive. A refusal means **cannot verify** and blocks tagging
  under the release procedure.
- Record the v0.27 design inquiry with its receipt before drafting the
  next roadmap. The v0.26 receipt cannot discharge it.
- Resolve `[SUITE-GATE-V26]` with a complete green suite at a frozen tip
  and retained receipts. Neither prior suite nor a focused test run can
  close that gate.

### After the initial audit

The [reviewed design](DESIGN-corrected-requests.md) and
[inquiry receipt](../reports/design-direction-v0.27.json) preceded the
next plan. Both passes of the seven ledger checks reproduced the live
reports and preserved the declared snapshot. See the
[release notes](RELEASE-v0.26.0.md).

Two failures in the full suite required action. At `f3b13e4` the
three scaling question sets moved unchanged into
[`scale_samples`](../experiments/scale_samples). Their own test now
requires all three splits and all three original digests. This preserves
the older census prohibition on sealing a question set and prevents a
file search with no matches from passing the scaling test. At `03f4ef0`
three WordNet environment tests began mocking only the module lookup.
Restoring the entire environment had lost empty values for subsequent
Git subprocesses on Windows. No release check was disabled, no file
content changed in the samples and no benchmark was rescored.

The [complete suite receipt](../reports/test_gate_v026/runs.md) closes
`[SUITE-GATE-V26]` at `03f4ef0`. The two earlier runs and all five
remaining skip reasons are recorded there.
