# 0204. Which noun does a count belong to?

## Before integration

[Distributed events](0203-distributed-events.md) lost a candidate
that the frozen edge reader and even its cheap control already
offered. Build both spans before choosing an action. Bind each
quantity independently, retaining the full expression, head,
grammatical and lexical addresses and the original alternatives.
The noun group, the actor, and the action have different evidentiary
requirements. A distributive licenses a product only with two
grounded quantities. An actorless statement can support a count.
It cannot establish who performed an action.

Predict recovery of 84 for brass pins in cardboard boxes with an
unmodified action and 27 for the actorless cups on trays. Expect
28 apples in lunch bags with matching verbs. Expect the original
verb change and elliptical correction to fail at later stages.
Do not accept 54 holes as the object of packing, identify an
actor from an existential, complete an unrelated noun from the
question or carry a modifier across a conflicting correction.
Retain two distinct events across an intervening question.
Try the same related words on both sides of a rate, and reject
a change of category. Preserve prior batch and object evidence.

Compare first word, longest adjacent span, cheap, frozen seeds
11/23/47 and joint predictions before verification. Expect
high edge scores to miss some supported noun groups. Check the
same proposals under zero and two evidence requests. Measure
the effect of scores separately from access to the longer span.
A successful inverse is evidence about the selected operands only.

Use the live qualified prompt without switches, direct Rust and
both HTTP endpoints with user turns only. Preserve previous positive
and adversarial histories, public prompts and the separate receipt
work. Freeze source before soliciting new independent paraphrases.
Report legacy returns, support, misses, changes, time and remaining
Python separately. Rollback is `3e280ef` with its own build and
qualifications. No release gate credit.

## Decision after review

Freeze `9808ddd`. Both the ordinary reader and the two live HTTP
routes with model `corollary/ordinary` use the Rust session.
No utterance lists, training, supplied premises or outbound
generation. This extends an existing grammatical reader with a
small set of structural constraints. It still requires a very
specific relationship between a quantity, its noun, a case marker
and a distributive. A new English construction can defeat it.

For example, “I placed 7 brass pins in each of 12 cardboard
boxes” offers two possible spans at each count. Keep the single
word and adjacent pair. Require the location and partitive
boundaries on one side and agreement with the question on the
other. The request head can contribute a vote when lexical
evidence is sparse. The edge scores cannot grant permission to
use either span. Reuse the shared rate check and its exact inverse.
The reviewer is given the reader's proposed boundaries. It can
check consistency with those constraints, not whether the
speaker meant the selected premise.

For an actorless count, require an observed EWT expletive with a
finite plural copula, common-noun subject and cardinal modifier.
The cups and buttons traces cite lines 15056–15060 and
38648–38657 respectively in the pinned training file. More
examples occur at 188330–188333 and 239060–239066.
These witnesses support parts of
the analysis, not the proposed whole sentence. Keep the copula
without inferring anyone packed the items. Rust callers now need
to inspect `Distribution.actor: Option<Span>`. The JSON record
has a predicate and a location span when available. Both actor
and action can be null. Rebuild clients and requalify on this cut.

Two full unit names can distinguish red pins from blue pins
across an intervening count. A bare head and a qualified subset
can overlap. An unparsed interruption inhibits reuse. For two
live counts on the same number of trays, ask about the rate.
An unsupported value with the requested unit or the common tray
count keeps both options live. A valid choice can be a written
cardinal. The evidence retains the selected turn. A reply that
doesn't identify the unit can still suspend the dispute.

Independent review prompted a second check. Badges *on* a bag
and *in* a bag can coexist. Withhold the aggregate when those
relations differ, even with equal counts. Preserve the relation
separately from the action. In the tray example an initial
conditional answer becomes direct after “I packed 7 glippets on
each tray instead”. We retained that change because the new
statement explicitly places glippets in the direct object position.
A characteristic alone remains insufficient. The reader still
offers a conditional number for holes on a box. Counting that as
a successful answer to what someone packed would overstate scope.

### A lexical near miss

The first projection admitted 2,831 OEWN substance entries as
ordinary nouns. On 1,456 earlier turns the only two direct changes
were the first two turns in the hiking-group dialogue. A chemical
sense of “group” (`14645624-n`) appeared as head evidence and the
state fingerprint changed. The wording stayed the same. The
retention check stopped. We separated the material channel,
allowing it only as modifier evidence. The final v6 projection
is 2,985,436 bytes, SHA-256
`1916f1917243d77ccda167c82704ffdd58c293ea14c30b4b3c3d31b7ae878192`.
All 13 earlier direct hashes now reproduce. No change to any of
the 2,054 open prompt records, including all 1,750 public rows
and 120 scripted turns. SVAMP remains 8 correct, 33 wrong, 959
unscored. Object counting has 250 unscored. All 500 formal rows
stay correct. The separate quantity trace retains 318 votes
and two corrections. The prior public comparison stands.

### Open intervention registered after the blind run

All 46 independent turns deferred. Test whether digit conversion
alone restores any numerical answers. Use a separate copy and
replace standalone English cardinals one through twelve with
decimal notation. Compare native results. This is a diagnostic
intervention outside the reader. It must never be a production
rewrite.

On the two questions from dialogue 3, vary number spelling,
nominal complexity and the predicate frame.
[Ordered controls](../../experiments/live_session/order_controls.json)
give four variants of each nominal pair in fixed order. Predict no
answer for either group-first question even with digits and
simpler nouns. Predict 24 books and 18 tickets on both item-first
simplifications. A change of frame also changes the predicate.
These are probes of where support ends, not semantic equivalence
proofs. No further tuning on this blind set.

### Fresh outcome and first loss

**No generalization shown on the new conversations.** An independent
author supplied [14 histories](../../experiments/live_session/fifteenth.json)
and a separate [key](../../experiments/live_session/fifteenth-key.json)
after the freeze. SHA-256 on LF bytes in that order

- `4279aff02aa27daa1c97e50c7b0e620e4fd1e507d64a5e82081555472e8f6e63`
- `c2952264343890adca895ba6192730e1df970295936ff7edc404a93a226de27e`

Both cuts completed the raw replay before grading. Independent
review confirmed all 31 numerical targets, two genuine ambiguities
and 13 other turns. Both cuts missed all 33 targets. Direct Rust
and each real endpoint deferred 46 times with no reported writes.
Every prompt turn went to the older path, which suggested local
chat 46 times. Ollama was never involved. There were no false
numerical replies. With no answers, selective accuracy and error
calibration on this set are undefined.

Changing written cardinals in 25 messages recovered nothing.
The control multiplying the first two runs of decimal digits in
each message emitted nothing on the raw set. After conversion it
hit five targets, missed one by giving the wrong number, and gave
ten unsolicited products. It beats the reader on hits and loses
on unsupported openings.

The eight group-first variants all deferred. All eight item-first
variants gave the intended number, including **24 ceramic bowls
and 18 raffle tickets** in either spelling. No noun substitution
was needed. For example

> Each of nine envelopes has two raffle tickets. How many raffle tickets?

failed where

> There are two raffle tickets in each of nine envelopes. How many raffle tickets?

gave 18. The first form places the distributive before either
count. The placement reader needs a count before this marker,
and the existing singular-subject reader requires a single
explicit number. Neither builds this plan. The changes jointly
test predicate and order, so we cannot attribute the whole
difference to word order. The key was used only for grading.

### Reach in ordinary chat

[Paired evidence](../../experiments/live_session/counted_live.json)
for `3e280ef` and `9808ddd`. Panels overlap and include deliberate
mutations. Counts measure delivery and include conditional replies.

| Panel | Turns | Rust delivered by prompt | Rust answers | Rust questions |
|---|---:|---:|---:|---:|
| Nine prior panels | 378 | 200 → 202 | 90 → 91 | 28 → 29 |
| Four new open panels | 159 | 39 → 137 | 7 → 76 | 8 → 24 |
| Fresh fifteenth | 46 | 0 → 0 | 0 → 0 | 0 → 0 |
| All replayed | 583 | 239 → 339 | 97 → 167 | 36 → 53 |

On 231 dialogues both HTTP paths matched the direct record on
583/583 each for status 200, text, kind and evidence including
state, with the native route and empty receipt. The Rust evidence
reported zero writes. Separate profiling of `chat.py` confirmed
the decisions against direct Rust, the older returns and the
complete output of the uninstrumented processes. All 167 Rust
answers reached the no-switch prompt. The prompt still used the
older route 244 times.

Three earlier prompt turns changed. An unmatched tray count gets
another question. In the fourteenth panel 27 cups moved from
Python to Rust and the next deferral changed wording. The prompt
retains two correct numbers there, with 18 buttons still in
Python. No previous Rust answer was lost. Native evidence changes
include the location, explicit predicate and state fingerprint.

On the 159 open turns there were seven conditional numerical
responses, including two about holes as contents. The prompt
withheld three earlier unsupported products of 30 on uncertainty,
a hypothetical action and a per-tray question. It now gives
84 → 60 → 60 brass pins, 27 → 24 → 24 cups and 28 → 42 apples
when the predicate and the full group name agree. It still misses
the question changing “put” to “pack” and the short edit. It can
return to 12 red pins after counting 30 blue ones. Selecting
“five enamel badges” after the nondiscriminating “four bags”
gives 20 and preserves 20 for the next question. These are
opened tests, not independent dialogue successes.

### What did the tiny readers contribute?

The two models answer different questions. First, given a delivered
placement answer, would selecting just one span per quantity have
kept **both** eventual source spans? The adjacent-word models from
[ADR 0177](0177-unit-expressions.md) vote at 5,000 basis points.
The budget columns rerun the same accepted proposal through the
verifier, clearing the prior application, with that many permitted
evidence requests.

| Panel | Answers tested | First | Longest | Cheap | Seed 11 / 23 / 47 | Majority | Budget 0 / 1 / 2 |
|---|---:|---:|---:|---:|---:|---:|---:|
| counted | 32 | 15 | 13 | 17 | 18 / 20 / 18 | 18 | 0 / 19 / 32 |
| distinct_counts | 27 | 8 | 12 | 14 | 14 / 15 / 14 | 14 | 0 / 19 / 27 |
| countercounts | 6 | 4 | 2 | 4 | 4 / 4 / 4 | 4 | 0 / 4 / 6 |
| fourteenth | 1 | 1 | 0 | 1 | 1 / 1 / 1 | 1 | 0 / 1 / 1 |
| fifteenth | 0 | — | — | — | — | — | — |

One more span pair survived majority than cheap on `counted`.
Removing the edge scores while keeping both proposals changed
none of the acceptance decisions at any budget. Having the spans
available mattered. This test selects already answered turns and
supplies the same checked boundaries to each arm. Full recovery
at two requests is a consistency check. It cannot measure error
prevention, discriminate search policies or establish an accuracy
gain. A simple deterministic choice of the entire delimited span
also has access to those boundaries.

Second, what if the request head is accepted solely because it
repeats the candidate noun? On the isolated reader with two
requests, structural support alone gave 15 and 11 numerical
outputs on `counted` and `distinct_counts`. The three frozen
heads gave 18/20/20 and 12/13/13 respectively. Joint and the
repetition control gave identical vectors at 20 and 13. They
also tied on six, one and zero on the other three panels. No
distinctive end-to-end neural benefit established. The isolated
reader omits the session's alternatives, including selection of
an earlier topic. Do not add these numbers to live coverage.

### Replay

Use the [previous build and live replay instructions](0203-distributed-events.md)
with each revision's own projection and qualifications. The nine prior
inputs are listed there. Add `counted`, `countercounts`,
`distinct_counts`, `locations` and `fifteenth` from
[the live inputs](../../experiments/live_session). Keep keys out
of the request path. The two revisions have the same grader.
Compare the user turns, status, answer text, state and evidence
before grading. Changed indices start at zero. Prompt decisions
are N for native and L for older delivery. Reproduce the proposal
table with one UTF-8 message per line, empty line between histories.

```powershell
$manifest = 'experiments/rust_executor/Cargo.toml'
$env:COROLLARY_NOMINAL_PROBE = $path
$env:COROLLARY_DISTRIBUTION_PROBE = $path
cargo test --locked --offline --release --manifest-path $manifest --lib preserve_both_sources -- --ignored --nocapture
cargo test --locked --offline --release --manifest-path $manifest --lib compare_frozen_heads -- --ignored --nocapture
```

In the first summary the array is first, longest, cheap, three
seeds, majority and budgets zero, one and two. In the second
summary zero means no product. Run the opened interventions on
the direct `ordinary` binary with `reset` between conversations.
Use case-insensitive word boundaries for the number conversion.
Hashes of nested lists use sorted, compact, ASCII-escaped JSON.
[Costs and scope](../CONSOLIDATION.md).

Next share a representation for the predicate, group count,
item count, item category and their dependency links across
constructions. Compare grammatical attachment with a nearest-count
control, including cases where a second owner or an exception
breaks the product. Count lost proposals before the exact
operation. Require a fresh set, live routes and correct follow-ups
before attributing generalization to the reader.

### Main checkout and the next grammar decision

Rebuilt `2365039` from the primary checkout and qualified all six
routes. The 51 earlier histories reproduced 201/201 turns with
77 numerical answers. A further 28 selected histories reproduced
all 88 turns including the prompt output and subsequent HTTP
evidence. The prompt served 68 of these through Rust. Direct
counts were 39 answers, 14 clarifications, ten observations and
25 deferrals. Selection by zero-based history index

- counted 0, 3, 5, 6, 10, 11, 15, 16, 18
- countercounts 9, 10, 11, 13, 19
- distinct_counts 1, 3, 9, 12, 19
- locations 0, 1, 2, 5
- fifteenth 0, 1, 2, 3, 7

The 2,054 open prompt records matched byte for byte. A separate
run of the system `python chat.py` reproduced the badge choice,
the 84 → 60 correction and the failed and successful versions
of the raffle-ticket question.

**Is the right object already available?** Before scoring the
opened controls we predicted that the frozen
[object reader](0200-argument-links.md) would give majority
support to at least four of the eight missing object links
and also produce spurious links on existential sentences.

To reproduce this diagnostic in Rust, import the unchanged
[object module](../../experiments/rust_executor/src/object_arc.rs)
into a local client in the same crate with `#[path]`. Initialize
`Reader::default()` and call `observe` on the ten tab fields
of every EWT training row with integer ID. For each of the
16 order controls, lowercase the first sentence up to the first
period. Split on whitespace. Call `scores` on all 1,192 ordered
pairs of distinct indices across the 16 premises. Require a
strictly positive logit for a vote. Only then compare with the
eight links from “holds” to bowls or books and from “has” to
tickets. The existential controls have no direct objects.
This deliberately broad pool differs from the candidates in
the earlier dev study.

| Proposer | All links | Intended links | Links in existential controls |
|---|---:|---:|---:|
| Every adjacent left to right pair | 128 | 0 | 72 |
| Nearest preceding verb or auxiliary to final word | 16 | 8 | 8 |
| Seed 17 | 115 | 8 | 62 |
| Seed 43 | 91 | 8 | 52 |
| Seed 89 | 98 | 8 | 62 |
| Majority | 94 | 8 | 54 |
| Unanimous | 85 | 8 | 50 |

Each intended object was available to all three heads. So
were many unsupported links. The cheap control uses a strict
majority of VERB or AUX on the lowercased form in EWT train.
A post-hoc filter requiring this on the proposed governor and
a strict NOUN or PROPN majority on the dependent retained
40 pairs. Model majority kept 16 with eight hits. Requiring
VERB alone instead cost four hits. “Has” occurs 357 times as
an auxiliary and 162 as a main verb.

A different filter required at least one EWT train governor
with the same form and both an nsubj and a NOUN or PROPN obj
child. There were 111 such object edges for “has”, four for
“holds” and none for “are”. Keeping the noun check above
left 20 pairs. The majority retained precisely the eight
intended ones. **A cheap control tied it** by choosing the
final noun and nearest preceding governor passing the same
test. This panel cannot establish a neural advantage.
Neither filter was installed in chat.

Test the actual contribution on final-word distractors, changed
subjects, predicates with more than one sense, nonasserted clauses
and cases where the object precedes its verb. Keep contrary links
through the shared check. This diagnosis concerns one dependency.
It does not supply the scope of “each”, identify the group, or
license a product.
