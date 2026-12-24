# 0213. Preserve a reported set across questions

## Before implementation

[0212](0212-evidence-recheck.md) missed 47 fresh quantities. Its
fourth speaker reported two qualified groups. A question about
the category erased both before a question about one member.
The towel opening had two full neural proposals and no verified
observation. Investigate that independently.

Represent a count as a sourced restricted set. Derive a shared
head and the evidence for each restriction. Separate an attempted
query from a committed change. Resolve the question against both
groups before selecting a projection. Keep live scope alternatives
when a quantity depends on them. A narrow question can have a
unique answer even with an unknown total. Require an explicit
condition or further evidence before adding possibly overlapping
groups. Reject invented subsets, material substituted for color,
wrong referents and changed, uncertain or hypothetical state.
Use grammatical and lexical evidence, no utterance templates,
caller-supplied bindings, model service or training on examples.

Freeze before independent authorship. Compare the qualified
session at `dd4a2fe`, a cheap first/last count control, the
same structural and neural readers with and without the new
operation, and the existing evidence review control. Keep all
three seeds, raw dialogue only, independent grading afterward.
Check direct Rust, ordinary chat, both HTTP paths, state, prompt
fallback, every previously correct reply and public replay.

Predict recovery of the narrower folder question and at least
one fresh numerical answer. Expect exact matching to lose a
follow-up and position alone to issue unsupported numbers.
Expect no learned advantage on simple color choices, no new
public win or writes. Measure the price in mistaken answers,
clarifications, latency, memory, source size and verification.
Preserve correction and release requirements.


## Result after the freeze

Registration `f2a694a`. Frozen Rust `556ca60`, previous system
`dd4a2fe`. A separate author then wrote [24 new conversations](../../experiments/live_session/twentyfifth.json)
without inspecting the reader, test suite or previous dialogues.
Both builds received only the user turns. The [key](../../experiments/live_session/twentyfifth-key.json)
stayed outside inference. An independent audit of
the responses left the key unchanged. All panels are authored,
with some overlapping conversations, and the focused examples
are development tests.

**The fresh prediction failed.** Zero of 49 numbers and zero
of five clarification opportunities, unchanged on all surfaces.
84 Rust deferrals and one observation. The unflagged prompt
used older handling on 81 turns. The sole observation (14) kept
two counts and their locations but lost the correction swapping
them. The unknown cupboard count (23) elicited a generic
deferral. Its null key gives no credit for that. All four
narrative problems about overlapping groups (9–12) failed before
the overlap could be used. These users supplied the missing
quantity in a sentence. A bare number after an explicit request
is a much simpler task.

**What the tiny model understood.** Inspect `partial.anchors` on
the first turn of history 1. All three frozen seeds 17, 43 and
89 put the number and noun labels on seven wool scarves and
four silk scarves separately. For each amount each seed also
marked both the top drawer and the bottom drawer as the site.
Those spans are discontiguous. `grounding::decode` rejects the
full frame. A shared site would also be wrong. The local
edges remain visible and the runtime made no claim about
either drawer. Of the first eight openings, six had two
anchored proposals, none reached a verified report. This
distinction matters even if the question asks only for a
material. A reported quantity need not depend on assigning
every possible location.

## Operation and limits

The [projection](../../experiments/rust_executor/src/distributed/observed/groups.rs)
first attempts an exact request on a copy of the observations.
For a checked pair of distinct two-word units with one common
head, it can instead keep two source-addressed candidates.
At most two proposals, four evaluations and one request to
recheck a restriction. A verified subset can answer a question
while the union remains unknown. A failed read can suspend
without editing the report. This safeguard covers a limited
grammatical class. Changes, disconnected clauses and unsupported
modal claims can still interrupt the conversation.

When a requested location matters, settle it before asking
about overlap. A shortened address yields a conditional
answer. After selecting a subset, a partitive pronoun can
refer to the subset or the whole group. Ask which. A full
noun question can disambiguate. Some short replies remain
unsupported. The [action reader](../../experiments/rust_executor/src/distributed/observed/actions.rs)
also admits a limited transitive construction with normalized
cardinals, a witnessed verb and an explicit speaker. It checks
subject identity, tense, sense and inflection when the action
is repeated. Buying something does not establish possession
later. The restrictions on word order and argument shape are
handwritten grammar. No utterance lookup, language service,
additional training or new lexical trigger list.

For groups of sizes a and b the attainable union is bounded
by max(a,b) and a+b. Request the intersection i, reject an
impossible value and preserve the groups for another attempt.
Verify that removing a from the proposed union gives b−i and
removing b gives a−i. The Rust [cardinality API](../../experiments/rust_executor/src/cardinality.rs)
checks arithmetic and overflow. Its independent finite-set
test enumerates 26,569 pairs of sets of size at most four in
a universe of eight. This checks implementation correspondence
over those sizes. No new Lean proof or AnTT contract. Lexical
zero is admitted as an intersection with cardinal evidence.
The rate checker now requires distributive evidence on both
reports. This removed an irrelevant question about a rate
when Dana and Eli reported seat counts. The reader still
cannot tell the user what Eli reported there.


## What reached users

| Conversations | Previous numbers | Current numbers | Current keyed clarifications | First / last digit hits |
|---|---:|---:|---:|---:|
| [Previous blind, now open](../../experiments/live_session/twentyfourth.json) | 0 | 2/47 | 0/4 | 8 / 12 |
| [Open development](../../experiments/live_session/groups.json) | 0 | 4/43 | 0/4 | 10 / 12 |
| [Focused regression](../../experiments/live_session/overlap.json) | 0 | 25/25 | 14/14 | 10 / 5 |
| Fresh blind | 0 | 0/49 | 0/5 | 8 / 8 |

First and last return the corresponding preceding digit count
seen in a non-question when the current turn ends in a question
mark. Both made 26 errors and gave six extra numbers on the
fresh histories. Retrieving a prior quantity by position alone can score.
The cheap control has higher fresh coverage and more correct
answers. Neither behavior is useful evidence of general reasoning.

Four grey towels and two blue folders are now reachable after
an unresolved broader question. The [measurements](../../experiments/live_session/groups_live.json)
retain local and Git input hashes, response and state digests,
per-turn control outcomes, timings and route counts. Across
16 overlapping panels, 309 histories, 1,045 cold turns,
116 → 147 of 531 numbers and 25 → 39 of 71 requested
clarifications on the direct session, CLI and both HTTP paths.
All 116 earlier numerical replies survived with identical
evidence. No wrong or extra extracted number, or reported write.
384 numbers and 32 requested clarifications missed. All 31 new
numbers were also available to the structural reader. 25 came
from the narrow regression. No uncertainty calibration result
follows from these selected replies.

**Burden.** Seven Rust questions occurred on turns keyed for
a number, up from one off-key question on a statement. One
earlier pencil total, two previous blind totals and four open
development totals. Some keys assume that different colors,
sizes or materials imply disjoint membership. A location may
also be disputed. The reader asks conservatively even on the
small and large notebooks where people commonly intend separate
groups. We charged every such question as a miss. The focused
key accepts similar questions, including a retry after an
impossible overlap. Keep this design effect visible.

**Controls.** `ExactUnit` disables projection and the action
pair proposal while retaining the location evidence and rate
fix. It gave 116 numbers and 25 needed questions. `NoReview`
disables 0212's role review and gave 138 and 39. `Advisory`
ties the ordinary policy by reply kind and grade on every turn.
`Structural` gave 131 and 36. Its deficit was entirely on the
earlier linked-place and integration studies. No advantage
from requiring a neural vote on these new operations. Do not
retire the older contenders on this evidence.

## Replay and next decision

Rebuild both cuts with [the pinned resources](0206-complement-evidence.md)
and run `python experiments/live_session_check.py INPUT OUTPUT`
on the raw JSON files in the table. Compare saved answers to
the corresponding `-key.json` afterward. Inspect actual units,
source spans and the relevance of each question. Use the
[control executable](../../experiments/rust_executor/examples/question_controls.rs)
with one raw user message per line and `reset` between histories.
Its `Joint` packets matched the live direct session throughout.
Repeat with `--public OUTPUT`. See [cost and protection scope](../CONSOLIDATION.md).
Rebuild and qualify `dd4a2fe` to roll back.

Three consecutive fresh panels without a number warrant a
change in approach. Measure which independently supported
bindings survive each gate before expanding the grammar again.
Use a shared graph of partial, source-addressed claims. Compare
local and whole-frame validation, separating named properties
from roles needed only for a location question. Seek evidence
for disputed links, retain incompatible readings and test what
changes when locations, predicates or sources are exchanged.
Evaluate whole histories with the same held-out authorship.
No credit for recognizing an opening and losing its correction.


## Post-hoc check on the frozen build

A [matched comparison](../../experiments/live_session/binding_sites.json)
after opening the blind set separates four changes. Cross bought
or packed, digits or words, wool and silk scarves or paper and
metal cups, and no sites or two sites in either order. Keep the
two property questions and quantities fixed within each item
pair. This is a diagnostic. The fixed first and second positions
alone would solve all 48 questions.

Read `anchors` under `partial` or `observations.pairs[0]`.
Score each seed separately. Gather source tokens in order at
labels 1, 2, 3 and 4. Compare the first two to the quantity
and full modified noun phrase. Also compare the other two to
the single site noun (empty if absent) and the finite verb.
This is a label check. Decoding a complete frame separately
requires a site. The [measurements](../../experiments/live_session/binding_sites_results.json)
record both checks per history and seed. Use the same live
runner. Each history asks for seven and then four.

* Each seed got all 48 quantity and item pairs. With no sites
  all 16 also had the expected verb and no spurious place.
  With two sites each seed attached both places to every
  quantity, 0/32 correct location links, even after reversal.
* Only buying cups without locations produced answers, both
  as words and digits. Four answers in 48, all correct, none
  with sites. The ordinary prompt used Rust on six of 72 turns.
  Both ordinary HTTP routes matched Rust on all 72. No writes.
  Cold replay 63.85 s. Converting words to digits again would
  miss the problem. Even perfect local proposals can be lost
  in the absence of a competing site.

Vary property order and quantities independently in the next
comparison. Check for the right reason to accept an event,
including negation, tense and who performed it. No blanket
acceptance of an isolated noun or a seed majority.
