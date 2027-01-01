# What can I actually use in Corollary?

Run `python chat.py` to talk. Run `python evaluate.py --saved` to
inspect the most recent assembled comparison with just Python.
Run `python evaluate.py` to measure every listed configuration on
this machine after [installing the research inputs](#replay).

The audit starts from `7ad9884` and covers release families 0.1
through [0.31](RELEASE-v0.31.0.md). A release describes what
was demonstrated at the time. The **route** column says how to
reach it today. The inventory groups capabilities by behavior.
The [reader inventory](READER-STATUS.md) lists individual sets of
weights and the [Rust inventory](../experiments/rust_executor/README.md)
tracks qualification by operation.

## Which route owns each capability?

| Origin | Capability and evidence | Route today | Integration decision or next check |
|---|---|---|---|
| [0.1](RELEASE-v0.1.0.md)–[0.3](RELEASE-v0.3.0.md) | Tiny span pointers, [typed addresses](../experiments/typed_addresses.py), compositional decoding | Experimental | Compare against identity-preserving addresses on new names. A decoder that combines known fragments can still fail at depth. |
| [0.2](RELEASE-v0.2.0.md)–[0.3](RELEASE-v0.3.0.md) | [Structural twins](../scripts/match_signatures.py), [specialization](../scripts/specialize.py), [decomposition](../scripts/decompose.py), proof links | Partially deployed | [Scaling](../experiments/scale_laws.py) uses parsed templates and typed signatures for 20 outputs. General graph traversal and proof checking have no ordinary chat route. Test valid and invalid role transfers. |
| [0.4](RELEASE-v0.4.0.md)–[0.5](RELEASE-v0.5.0.md) | Recurrence, world models, [proposal and verification](../scripts/oracle_controller_demo.py), private belief | Separate experiments | Reuse the separation of reported and accepted claims. Never treat a supplied world as a language test. |
| [0.6](RELEASE-v0.6.0.md)–[0.8](RELEASE-v0.8.0.md) | [Learned proof tactics](../experiments/train_tactic_policy.py), [Lean projects](../prover), open requests | Separate tools | Keep the cheaper syntax-aware comparison. High tactic accuracy did not guarantee cheaper search. |
| [0.9](RELEASE-v0.9.0.md)–[0.12](RELEASE-v0.12.0.md) | [Formal ingestion](../scripts/grammar_coverage.py), [resolver and receipts](../scripts/answer.py) | Partially deployed | [Chat references](../experiments/chat_library.py) use authored entries, excluding bulk ingestion. Compare exact IDs, paraphrases and plausible wrong matches before routing more queries here. |
| [0.13](RELEASE-v0.13.0.md)–[0.14](RELEASE-v0.14.0.md) | Broader question resolver | Rejected | Reaching 24 questions also raised false positives from 3.0% to 3.4%. Preserve negative examples and evaluator repairs. |
| [0.15](RELEASE-v0.15.0.md)–[0.16](RELEASE-v0.16.0.md) | Bounded closure certificates, cross-field veto | Separate tools and a voided claim | Retain the evidence checks. A bounded negative must carry its horizon. |
| [0.17](RELEASE-v0.17.0.md)–[0.20](RELEASE-v0.20.0.md) | [Graph service](../scripts/serve_chat.py), reversible rendering and foreign grammar | Separate interface | The 0.19 control superseded the original interpretation. Keep the 0.20 repair and its remaining limits. Test round trips against the current answer's addresses. |
| [0.21](RELEASE-v0.21.0.md)–[0.23](RELEASE-v0.23.0.md) | [Conditional sessions](../scripts/conversation.py), durable assumptions, handles and receipts | Separate interface | Exercise revision, restart and missing handles before sharing state. Ordinary chat has its own in-process reset boundary. |
| [0.24](RELEASE-v0.24.0.md)–[0.25](RELEASE-v0.25.0.md) | Protocol-sensitive greetings and symbol declarations | Separate interface | Recheck whether an utterance answers a pending question. A declaration result does not establish durable learning. |
| [0.26](RELEASE-v0.26.0.md)–[0.27](RELEASE-v0.27.0.md) | Identity, preferences, trips, scaling, explanations, undo and arithmetic | Deployed | [Ordinary Chat](../experiments/dialogue.py) uses ordered dispatch, session memory, learned readers where installed and exact execution. Runner and pace exchanges are retention checks. |
| [0.27](RELEASE-v0.27.0.md)–[0.28](RELEASE-v0.28.0.md) | File-backed rates, taught concepts, word lessons and participants | Opt-in | `--facts`, `--concepts`, `--lessons`, `--participants` select different surfaces. The participant configuration includes concepts and lessons. It loses scaling turns. |
| [0.28](adr/0089-native-quantity.md) | Expressions and quantity votes | Deployed with optional Rust | Verify local qualification. Python fallback remains available. The participant and other native panels have distinct conditions. |
| [0.28](adr/0091-requested-program.md)–[0.29](adr/0135-typed-requests.md) | Alternative request, inventory, commitment, arithmetic and ownership readers | Experimental | Evaluate whole configurations. Do not choose the highest score for each task or combine incompatible candidate states. |
| [0.29](../experiments/PEOPLE.md) | Anonymous names, full opening plans and share updates | Experimental | The runner compares this assembly with a [composition](adr/0152-recover-edits.md) reusing the earlier edit votes. Neither is selected in chat. |
| [0.29](../experiments/REPEATED-ACTIONS.md) | WordNet links, observer distinctions and [supplied possibilities](../experiments/possibilities/README.md) | Component studies | Measure whether recovered roles reach the final answer. Some studies supply units or premises to the component. |
| [Transfer](TRANSFER-RESULTS.md) and [deferred rates](adr/0153-deferred-rates.md) | Cross-domain identity and exact relationships | Experimental | Keep paired and broken-link controls. Test whether learning saves examples in another domain. |
| [Corrected requests](DESIGN-corrected-requests.md) | Receipts, authority and effective time | Separate design | Conversation edits establish no external completion or permission. |

[Registry replacement](../experiments/reader_registry.py) checks
versions, protected outcomes, costs and rollback on registered
readers. [Default selection](../experiments/chat_profiles.py) pins
a separate whole-session decision. Plain chat selects `reuse` when
the evidence matches and falls back to `standard`. Keeping frozen
weights across a reset does not preserve the user's data. Explicit
participant mode selects `standard`. The earlier [public adapter](../experiments/public_chat.py)
also forced that profile and disabled expressions. Its result
describes that historical run. The new runner calls the actual
constructors. No comparison here grants deployment authority.

## Added in v0.30.0

| Ask | Chat | Both APIs |
|---|---|---|
| Amounts you reported, parts and clearly separate totals | Rust | Rust |
| "If mass doubles, what happens to density?" and "why?" | Rust, then Python | Rust |
| Take back or edit a scaling change | Python, only with messages given as arguments | Declined |
| Taught words, who said what | Python | Declined |

"Python" here means a script of its own: `chat.py` no longer prints those replies. What else went
the same way is in [the review of every release](REVIEW-what-was-lost.md).

## Added in v0.31.0

| Ask | Chat | Both APIs |
|---|---|---|
| "I wash 14 windows an hour. How many in 3 hours?", then a new pace, days off, "go back" and "why?" | Rust, then Python | Rust |
| "I have three pears, a piano and two apples. How many fruits do I have?" | Rust | Rust |
| "I have 3 boxes with 12 eggs each. How many eggs do I have?", then "Actually it was 4 boxes" and "why?" | Rust | Rust |
| Any of these [from Codex](CODEX.md) | | Rust |

### Each surface in detail

| Surface | Supported now | Still withheld or separate |
|---|---|---|
| [Ordinary chat](../chat.py) | A [locally qualified session](adr/0190-live-session.md#replay-and-rollback) handles two-owner conversions with [written amounts](adr/0196-written-quantities.md), [explicit repeated units](adr/0197-requested-head.md), [explicit rates](adr/0198-rate-premises.md), [implicit single units and later amounts](adr/0199-singular-distribution.md), [full quantities and hypothetical portions](adr/0200-argument-links.md), [question-supplied counts and one-turn input clarification](adr/0201-request-amount.md), [source choices](adr/0195-reporters.md), temporary assignments and [short follow-ups](adr/0191-grounded-followups.md). | [Rust chooses the prompt action](adr/0193-session-adapters.md). Python hosts the prompt and serves earlier skills until the first native decision. [New fallback problems](adr/0202-legacy-request.md) require matching amounts, request and roles. HTTP omits this fallback. Reset to switch back or after 12 turns. No general lesson understanding. |
| [Local HTTP](../scripts/serve_chat.py) | Three historical profiles unchanged. When advertised, `corollary/ordinary` uses the same Rust session on both POST paths. | Rust emits the ordinary response extension. No fallback on this profile. Python hosts HTTP. No inbound Ollama support. |
| [Rust v1](../experiments/rust_executor/src/v1.rs) | Inspect [ordered tokens and lexical evidence](adr/0189-ordered-evidence.md), prepare a two-owner lesson, inspect options, request evidence, verify conditional answers and enforce single-slot transitions in a library client. | Broader [report search](adr/0182-report-frontier.md) can [prioritize requests](adr/0185-scope-agenda.md) from text and still needs independently verified scope. No general parser, persistent memory or implicit write authority. |
| [Cumulative runner](../evaluate.py) | The 22 assemblies, fixed [v0.28 contender](adr/0167-prior-contender.md), [six historical streams](adr/0169-historical-agreement.md), and separate studies through [report scope](adr/0183-source-scope.md). | Studies supply different inputs. Their successes cannot be added to chat scores. |
| [Verification experiments](RELEASE-SHADOW.md) | [Native shapes](adr/0165-native-shapes.md), [guarded validation](adr/0170-guarded-validation.md) and [parallel staging](adr/0176-parallel-staging.md). | Shadow measurements only. Full discovery remains required. |

[Lesson diagnosis](adr/0166-lesson-use.md) found zero of 160
warranted numbers across all 22 assemblies. The [Rust decision
study](adr/0168-disputed-bindings.md) obtained 140 on opened
lessons. A simpler control tied it. [Earlier proposals](adr/0171-early-evidence.md),
[separate quantities](adr/0172-split-quantities.md), [neural attachment](adr/0173-attachment.md)
and [owner checks](adr/0174-ownership-evidence.md) exposed losses
before selection. [Independent unit paths](adr/0175-quantity-routes.md)
gave four strict answers in 30 fresh answerable cases. The more
conservative [unit reader](adr/0177-unit-expressions.md) deferred
on all 32 new histories. [Checking claims](adr/0178-mention-claims.md)
recovered 12 of 20 on another fresh set. A direct check tied it.
In the next 32 histories, six of ten proposed questions would
interrupt an already resolved exchange. Measure governing evidence
before promoting any clarification. No contender was retired.

The [source and support inventory](CONSOLIDATION.md) distinguishes
library access, ordinary deployment and retirement. For live
research, follow [the prior setup](adr/0174-ownership-evidence.md#replay-and-cost)
and build all locked library and binary targets. The [attachment
weights](../experiments/attachment_weights.json) and [edge weights](../experiments/unit_edge_weights.txt)
are subsequent research fits, outside the v0.29.0 checkpoint pack.

## Current comparison

The [base runner](../experiments/results/assembled_assignments.json)
compares 22 configurations across 2,032 histories and 2,714
messages each. The [learned ownership scorer](adr/0162-learn-assignments.md)
solves both directions in four of twelve pairs. Masking solves two.
A [second independent writer](adr/0163-matched-cues.md) kept the
recipient cues fixed as well. Check both blocks before drawing
conclusions. The new weights are research candidates. Ordinary
chat is unchanged.

The [preceding runner](../experiments/results/assembled_revisions.json)
compared 18 configurations on 1,964 histories each. The
[source checks](adr/0158-disputed-evidence.md) and [owner mask](adr/0161-candidate-mask.md)
are experimental. Both panels got 8 right, 1 wrong and 15
unscored on 24 answerable revision histories and offered three
numbers on eight unknowns. The prior expanded panel got 12 right,
7 wrong, 5 unscored and seven extras. All three completed zero
quartets. Read the full [case comparison](adr/0158-disputed-evidence.md)
before interpreting an improvement. The new profiles use the
existing expanded weights. No new installation or promotion.

The [earlier runner](../experiments/results/assembled_rates.json)
extends the first four configurations below with the same composed
chat and [two new fits](adr/0155-remember-rates.md). It compares
ten configurations, including individual seeds and a constraint
control, on 1,932 histories each. Each new reader uses exactly the
same session for public tasks and multi-turn histories. All are
experimental. Public language performance stayed at 328/1,250 for
the expanded panel. It got 5/24 new numbers, four with units,
and gave five unsupported numbers. A [second writer](adr/0157-order-contrast.md)
held name and number order fixed. Neither the expanded panel
nor the mention-order control solved any of twelve complete pairs.
Use the normal entry point for chat. No candidate was promoted.

## Initial comparison, fixed configurations

The [recorded run](../experiments/results/assembled.json) exercised
1,876 histories per configuration. These include 1,750 single-turn
questions. Each row below used one configuration throughout. Only
`default` is the ordinary offline experience. The last two assemblies
are research candidates with three-vote panels and qualified Rust
inference. All use the same chat interface. Qwen2.5-1.5B-Instruct
uses [archived outputs](../experiments/results/long_reference.json)
on the four public tasks with one shared prompt. Its scoring and
format differ. There is no new Qwen timing or conversation comparison.

| Configuration | Language right / wrong / unscored | Coverage | Formal right | Earlier scripts | Recipe edits | Personal eggs |
|---|---:|---:|---:|---:|---:|---|
| Default | 17 / 81 / 1,152 | 7.84% | 500/500 | 11/16 | 3/3 | Miss |
| Participants | 16 / 70 / 1,164 | 6.88% | 500/500 | 11/16 | 3/3 | Miss |
| People | 328 / 384 / 538 | 56.96% | 500/500 | 12/16 | 1/3 | 3 eggs |
| Composed | 328 / 384 / 538 | 56.96% | 500/500 | 12/16 | 3/3 | 3 eggs |
| Frozen Qwen | 358 / 521 / 371 | 70.32% | 143/500 | — | — | — |

The eight protected scripts passed everywhere. Participants gained
both relay scripts and a denial, but lost three scripts involving
scaling and missed the density step in the runner exchange. The
experimental readers got nine previously correct SVAMP questions
wrong or unscored. None answered any of 24 personal questions from
the [older writer](../experiments/PEOPLE.md) correctly. See
[the matched comparison](adr/0151-assembled-evaluation.md) and
[the new failure](adr/0152-recover-edits.md). Never sum formal,
language, scripted and supplied-role results into a single victory.

## Replay

```powershell
python -B evaluate.py --saved
python -B evaluate.py
python -B evaluate.py --json > ../assembled-local.json
python -B evaluate.py --reverse --json > ../assembled-reverse.json
```

Start with the [v0.29 installer and earlier dependencies](CHECKPOINTS-v0.29.0.md#replay-whole-conversations).
The live commands require the [earlier weights](CHECKPOINTS-v0.28.0.md),
[research checkpoints](READER-STATUS.md), [pinned public archives](adr/0080-public-chat.md),
the local WordNet and EWT training archives, PyTorch and a
[qualified local build](../experiments/rust_executor/README.md).
See [reproduction](../experiments/PEOPLE.md#reproduction) for the
experimental stack. Missing dependencies can stop the comparison.
The [fixed historical comparison](adr/0167-prior-contender.md)
also needs the v0.28 program and inventory archives, including
the transfer-role readers, and the local GSM8K training split for
the historical loader's identity check. Follow the
[full setup](CHECKPOINTS-v0.29.0.md#replay-whole-conversations).
Its separate `prior_contender.semantic_sha256` covers the four
public tasks in their original order in either direction.
For [report scope](adr/0183-source-scope.md) rebuild all release
binaries, including `report_scope`. The three neural fits got 13/24
fresh pairs right together and the linear control got 16. Neither
can certify a report in the library or make a chat decision.
The archived report needs none of these. No model is trained or
downloaded by the runner. Do not use `--saved` as verification.

The parent sends only ordered groups of user messages through a
pipe to each fresh [worker](../experiments/system_worker.py).
It preserves turn order, resets between histories and checks a
projection of cleared state. The [evaluator](../experiments/system_evaluation.py)
restores canonical order. Use `semantic_sha256` to compare all
scored evidence including reply and problem-state digests.
Timings and environment are outside that digest. The [scorer](../experiments/system_cases.py)
uses c, w and u for correct, wrong and unscored numeric answers.
On unknowns, ! means an extra answer, d an unparsed digit and .
no recognized number. A missing number can still be unhelpful.
Scripts retain their original fragment checks and exclusions.
The runner and pace checks are mentions. The cookie check requires
the result in an answer, including the existing share renderer.
Question marks and explicit fallback counts are visible cues,
not reliable dialogue-act annotations. Transitions count changes
and hash the matching one-based positions. Public texts and
generated answers are excluded from the report.

One CPU thread per worker on this Windows host. Setup includes
imports, validation and warm-up. The peak working set includes the
interpreter, model loading and replay buffers. SVAMP reply time
excludes reset. After reset, standard mode can incur model reloads
during a reply. The four workers ran sequentially. The 53.52 s
measurement includes orchestration from the start of evaluation,
excluding initial interpreter startup. These single timings describe
the replay cost and do not establish a performance advantage.

| Assembly | Worker elapsed | Peak working set | SVAMP median / p95 reply |
|---|---:|---:|---:|
| Default | 3.50 s | 533 MB | 0.63 / 0.70 ms |
| Participants | 35.16 s | 572 MB | 28.94 / 30.32 ms |
| People | 6.61 s | 670 MB | 0.47 / 0.63 ms |
| Composed | 6.58 s | 669 MB | 0.47 / 0.63 ms |

## Next integration decision

Keep [supplied addresses](adr/0153-deferred-rates.md) as a ceiling.
Test which event a correction or withdrawal actually changes.
Track losses on unrelated turns alongside stale answers. Preserve
repeated descriptions and compare known opposites before fitting
another owner reader. Require the correct links to survive the intent
decision, question and final evidence check.

## Distributed counts and action attribution

[Qualified ordinary chat](adr/0203-distributed-events.md) and
`corollary/ordinary` use the Rust session for a bounded subset
of explicit placement, distribution, corrections and references.
Direct objects, located contents and other characteristics have
different support. A batch choice and an object choice can
survive together. Older prompt-only capabilities remain live.
No historical profile is retired. Elliptical corrections,
multiword heads, implicit actors and unrestricted topic changes
remain unsupported in this reader. Its independent set had no
native numerical hits.

[Counted groups](adr/0204-counted-groups.md) extend that reader
to certain two-word units, explicit actorless counts, a choice
between different amounts per group and returns to a fully
named count. For example, try “I placed 7 brass pins in each
of 12 cardboard boxes. How many brass pins did I place?”
and then “I placed 5 brass pins in each cardboard box instead.
How many brass pins?” Expect 84 then 60 with the qualified
reader. A change of verb or an abbreviated edit can still
fail. The fresh set yielded no answers or clarifications.
Rebuild and requalify after updating. The v6 lexicon reserves
material entries for modifiers. Rust callers now handle an
optional actor.

[Counted subjects](adr/0205-counted-arguments.md) support
“Each of the 5 boxes contains 8 red pins. How many red pins?”
then “Each of the 5 boxes contains 9 red pins instead.
How many red pins?” and “How many red pins?” The qualified
ordinary session returns 40, 45 and 45 with assumptions about
actual counts and overlap. Rust callers can use
`Distribution::from_turn` on one message or `Session::reply`
across turns. A placement can now expose optional
`CountedArguments`. Capacity, shared objects, shortened edits
and changes of owner remain unreliable.

[Action complements](adr/0206-complement-evidence.md) add
a conditional reading on the qualified ordinary route.
“I packed four lunch bags with three sandwiches apiece.
How many sandwiches did I pack?” now gives 12 if they were
the contents. Name the bags to withhold the action count or
the sandwiches to confirm it. Use the full offered name.
A box with holes or an unknown item still requires a choice.
No broad handling of food, ownership or transfers. Rebuild
and qualify the new v7 projection. Rust callers should clone
`EventAttachment` when needed and inspect `PossibleContents`
and its optional selection before using the number.

[Partial bindings](adr/0207-partial-bindings.md) are live for
qualified ordinary sessions. `v1::session::PartialPlan` also
runs independently. Preserve possessors and location evidence
across equal-total disputes. Both sides of the owner control
survive correction. 23/23 numbers and 10/10 clarifications there,
11/41 numbers on the wider open controls. Both independent
panels deferred completely. A single-location reading is not
a general inventory or transfer model. The prompt and both
HTTP routes still differ on deferrals. No contender retired.

[Scoped counts](adr/0208-scoped-observations.md) are live in
the shared ordinary Rust path on qualified builds. Preserve the
location of direct counts and an elliptical second quantity,
ask which site or conflicting value, and cite the original
event. The opened location controls reached 18/28. The new
panel had no numerical success. No general inventory, custody
updates or reliable recovery through unrelated interruptions.


[Whole expressions](adr/0210-ordinary-expressions.md) are live
under the shared qualified Rust session. 500/500 public formal
on both HTTP paths, the prompt and native delivery. Language
coverage there is still zero in Rust. The prompt's 7 hits and
24 errors are fallback. [Learned binding](adr/0209-learned-bindings.md)
adds source-checked present counts and container questions.
15 new natural hits and three clarifications on open checks.
0/30 and 0/3 fresh. No reliable multi-object or general reference
capability. Both fits retained. Only the varied one is active.


[Two quantified items](adr/0211-anchored-arguments.md) in a
shared container or with a shared copular location can reach
qualified chat, both ordinary HTTP paths and the library. A short
unit choice can resolve a real ambiguity and retain the other
quantity. `v1::session::Grounding::anchored` exposes unverified
alternatives separately. No automatic totals. 23 new development
answers and 7 clarifications, tied by structure. 0/44 fresh
numbers and 0/4 clarifications. No default activation of any
historical experimental composition. No prior contender retired.

[Role review and site clarification](adr/0212-evidence-recheck.md)
are live on qualified builds through the library, ordinary CLI
and both ordinary HTTP routes. A single checked pair supports
short unit questions and some singular container references.
The first group's location can remain open while the second
is answered. No general category totals or robust discourse
memory. Four earlier blind numbers recovered. 0/47 fresh.
The matched advisory control tied mandatory learned pair checks.
Both controls are retained outside ordinary chat.


[Group questions](adr/0213-group-questions.md) in the qualified
Rust session can retain two restricted groups while their union
is unknown. The ordinary CLI and both ordinary HTTP routes can
ask for their overlap, use a short number, check it and cite the
contributing turns. `v1::cardinality` is available independently.
Limited two-word descriptions, locations and transitive actions.
The new reader missed all 49 numbers and five needed questions on
fresh dialogue. Earlier candidate configurations remain available
for research. No historical promotion or retirement.
