# 0168. Keep incompatible readings until the disputed step is checked

## Before implementation

The [lesson diagnostic](0166-lesson-use.md) is open. All 22
assemblies reached zero correct final numbers across the 160
supported rows. Even the better raw literal controls got 40.
The graph got eight. No baseline passed a complete situation.
Twenty-four of the 32 opposite lesson pairs lost the distinction
in the existing frozen input. Repeated identities separated all 32.
That finding justifies testing links across the original turns
before another fit. The assignment specialist cannot propose
two links from the assignment turn alone. Keep it available.

Use a shared Rust decision layer, initially isolated from chat writes.
Use the same proposal pool twice. Preserve alternatives from
different sources and cap duplicate support per lineage. Keep
observation addresses in Unicode character positions. Separate
conditional arithmetic and its inverse from interpretation scores.
Check the [formal specifications](../../experiments/lesson_proof/README.md)
against executable operations including invalid inputs.

Compare immediate resolution to bounded reconsideration. Retain
the nearest local alignment and the competing permutation of two
bindings. Treat a disagreement as consequential if it changes a
binding needed by an answer. Resolve neither branch by its position
or by answer plausibility. The evidence request revisits one
disputed pairing at a time. Seek the separate mentions that justify
one-to-one correspondence. Treat independent mentions of two
quantities, units, identities or marks as evidence. Do not promote
overlapping derivations to independent votes. Try symmetric
monotone matching as a structural reading with a distinct rival
that minimizes the sum of token distances. Record ties, refusals
and the evidence used to settle them. Both can be wrong under a
reordered list, reversed grammar or negation. A proposed reading
remains tentative.

Use only the history through the question for inference. The last
message asks for the reason. Hold this protocol constant across
methods. Derive roles from within-turn structure and repeated
forms, with no phrase triggers, data-set identifiers or supplied
answers. A control supplied roles only bounds what follows from
the given links. Before trying new authors, report results on all
eight open situations and include deliberate competing alignments,
duplicate evidence and failed checks. Stop when supported answers
coincide, evidence is exhausted, a state repeats or the query
budget is consumed. No silent updates from branches.

Predict at least one additional answered group for each writer
after reconsideration, no extra numbers on missing meanings,
and no setting in which the decision stage can write a fact by
itself. Count wrong answers, missing answers, clarifications,
unsupported writes and checks, end-to-end cost and trace coverage.
A correct number with the wrong person fails the warranted-answer
test. This is a developmental comparison. No deployment or fresh
claim until an independently sealed comparison on unseen material.
The earlier 22 chat profiles, their unobserved timings and the
fixed v0.28 public contender remain separate.


### Additional control after the first replay

The first reviewed arm answered 140 histories, the zero-budget
arm none. A separate audit showed that the inspector can only
select a monotone pairing. Minimum absolute distance cannot prefer
a crossing for sorted pairs. A raw mention-order reader using
the same extracted spans, both unit checks and arithmetic should
therefore tie review on all 192 decisions. Test that prediction
directly. A tie rules out attributing these gains to the loop.
Before interpreting a conditional result as an assertion, test
negative quantities, absent ownership and contrary definitions.

### Result and falsification

[Recorded comparison](../../experiments/results/lesson_decisions.json)
on the open eight situations. Rust receives only the raw turns through
the question and renders an immediate answer and explanation together.
It does not handle an intervening follow-up. It searches for two
distinct adjacent quantity and unit pairs, shared word forms and two
title-case names. This already prunes candidate roles, including via
parallel contexts. Within the chosen frame it proposes local order,
nearest-neighbour and minimum total distance mappings. The three
share one lineage. There is no learned proposal or calibrated
probability here. The zero-request arm and review share these exact
proposals. The separate order control uses only the monotone pairing.

| Arm | Correct / wrong / unanswered of 160 | Extra of 32 | Checks | Requests to recheck | Numeric groups A / B |
|---|---:|---:|---:|---:|---:|
| No review | 0 / 0 / 160 | 0 | 416 | 0 | 0 / 0 |
| Review | 140 / 0 / 20 | 0 | 692 | 200 | 3 / 4 |
| Order | 140 / 0 / 20 | 0 | 140 | 0 | 3 / 4 |

The original comparison gained groups for each writer and the order
control **tied every claim**. Both landed 60/80 and 80/80, including
84 direct and 56 alias answers. Group counts use the same numeric
obligations for rivals. A changing meaning alone cannot explain the
choice of binding. The check selects only local monotone pairings.
The loop's added value over order was zero. Its purported evidence
was a different calculation on the same spans.

The extractor withheld on 36 competing readings, including all 20
misses. It requested a definition on 16 other histories. Only eight
requests named the queried person's missing label. **Zero explained
groups** pass when requiring the right clarification. A separate
machine reviewer read shuffled raw histories and the 140 visible
number and explanation pairs, with no labels or system identity.
[Judgments](../../experiments/lesson_use/why_reviews.json) key the
two verdicts and issue text by the digest of history and both replies.
All passed, as did the independent source and inverse checks for
both owners. Identical replies reuse those judgments. No independent
credit for the other endings. Neither arm changed the modeled fact
slot. There is no live persistent store in this worker.

Before adding order, SHA-256 of sorted-key JSON for the first records
without clocks was
`f437889c40c37a4b2fbab3c9abba42780d71d6c3eb678b4a52a924f482112f95`.
Removing the added control reproduced every record. The three-arm
worker in forward and reverse order took 46.6 and 22.2 ms per batch
including process start and transport, 0.333 and 0.158 ms per
supported answer. Within-worker median/p95 for all arms together
was 89.8/468.2 and 33.7/72.6 microseconds per history. Peak working
sets were 5.34 and 5.25 MiB. Clocks include concurrent release work.
The experiment cannot estimate interactive chat speed or model quality.

The [Lean and AnTT checks](../../experiments/lesson_proof/README.md)
covered nine mathematical statements and five semantic properties.
All three intentionally false mutations failed. Rust independently
checked the product relation on 318,565 small tuples via repeated
addition, unique quotient and inverse where representable, full-width
boundaries and each modeled state transition. These are correspondence
tests. Neither checker proves English roles or the compiled program.

### Limits and next experiment

An independent probe showed that `Alice lacks amber` can be treated
like a positive assignment. Even `-6 crates` could yield a positive
amount. Keep this initial implementation as a diagnostic reference.
Do not activate it. Reject unsupported literal syntax at the boundary.
Preserve both bijections and rival roles. Require independent evidence
for a claim about ownership or its negation. Test reversals, scope,
equal totals with changed owners, sham and relevant edits and which
owner a clarification actually mentions. Keep this population open.

Build with `cargo build --release --locked --offline --manifest-path
experiments/rust_executor/Cargo.toml --bin lesson_reasoning` alongside
[the existing workers](0166-lesson-use.md). `python -B evaluate.py
--json` now includes `decisions`. Inspect with `python -B -S evaluate.py
--saved`. The decision digest, excluding cost, is
`5969901bbcb3c0ffdd0feaa3f8b2515f4d75f54cd5907bc9935cc99571c190bd`.
