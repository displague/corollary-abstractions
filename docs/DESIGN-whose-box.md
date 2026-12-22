# When does it matter whose box you meant?

**Design only for v0.29.** First establish [what follows under an
assumption](DESIGN-what-follows.md). Keep that design's four assignments,
independent labels and refusal rules intact. This follow-on asks when
the *question* can have two readings even if the evidence is consistent.
[Corrected requests](DESIGN-corrected-requests.md) still require their
own histories, cutoffs and identity controls.

> Amy and Bo each brought a case. How many beads fit in the case?

If both cases hold eight beads, “Either way, eight” is useful. If one
holds five, ask “Whose case did you mean?” If we know only their prices,
say that both capacities are missing. Naming the owner cannot supply a
capacity. All three replies should survive a detour. This is an
illustration. Nobody has measured those conversations yet.

## What changes

[Current memory](../experiments/owned.py) stores one unit under
an owner and term. It keeps an owner with a claim
and can ask about two conflicting limits for **one** subject. The
[two-owner test](../tests/test_owned.py) supplies readings and checks
that changing Amy's entry leaves Bo's alone. The [reference reader](../experiments/reference_reader.py)
can agree on one proposal or decline. Neither operation proves that
a single answer holds for both possible referents. The [new question
test](adr/0091-requested-program.md) saw three unconstrained lexical fits each complete
zero of 24 independent pairs. Take the pressure off choosing a unique
referent for one offline comparison. Leave chat and storage unchanged.

## Why this direction survived

The [review receipt](../reports/design-direction-v0.29.json) binds the
[brief](../reports/design-direction-v0.29-brief.txt), nine prompts and
three separate sessions. The selections and changes below are ours.

1. **Which record mattered?** Finding an old topic under a paraphrase
   and ranking influential facts became a stronger idea under challenge.
   Hide one fact and demand the right answer after each intervention.
   The proposed count of forty trials misses a condition. Ten pairs
   with two questions and three evidence states need sixty trials.
   Even a changed answer could be another error. Borrow the irrelevant
   change check below. Park attribution until answerable pairs survive
   intact. Teaching a principle across fields still needs a structural
   baseline. Outside rewrites converge with our existing test and can
   hide shared mistakes. A learned veto cannot confer permission.
2. **Can both accounts stand?** Flagging a contradiction became a test
   of one person's incompatible commitments versus two people's dispute.
   The narrower proposal balanced names and reporting words but changed
   incompatibility itself, leaving acceptance policy unspecified. Two
   people can endorse the same inconsistent premises. Keep the explicit
   view policy in the earlier design. Marking the step joining two
   sources requires a replay with an independent result. Showing the
   edge of the evidence converges on the earlier open cases. Resisting
   an emphatic challenge needs corrections with and without new evidence.
   Inferring a rule from one example leaves rival rules alive. Enumerate
   a defensible rule set before scoring that.
3. **When should I ask?** Signalling ambiguous language became a test
   of whether different readings change the answer. Choose this one.
   Add equal amounts, absent amounts, both replies and a second question
   on the same evidence. Calibrated hedges need independently judged
   truth. Preserving attributed speech converges with the unfinished
   speaker work. Testing prerequisites in shuffled processes needs
   histories with interchangeable steps. Inferring an unstated principle
   from several examples repeats the second inquiry's induction problem.
   None of these replaces the test below.

## A checkable decision

Use one offline task, two named owners, one container per owner and
two countable items. Ask about a single item at one instant. The only
admissible readings here differ in owner. An explicit question selects
one. A fact supplies an exact nonnegative integer capacity for one
owner and item. No inference from price, physical plausibility or a
reported belief. Each owner has one line per item, either a direct
capacity or a different attribute such as price. Tag each line with a
unique source ID, turn, verbatim span and evidence revision. No
contradictions, defaults, conversions, writes or changes of speaker.
Use a separate table keyed by owner, container and item. Reuse the
claim fields where possible. A new policy and checker are owed.

One `reference_decision/1` per turn contains

* `manifest_sha256`, `episode`, `revision`, `turn`, `query_span` and
  `history_sha256` before and after, with verbatim question and reply,
* `readings`, ordered by the fixed roster, each keyed by `owner`, `item`,
  `container`, `capacity` or null, applicable `source_ids`, `spans`
  and explicit `missing` keys,
* `decision` (answer, ask, missing or refuse), `refusal_reason`
  (one unknown, conflict, third owner, unrecognized reply or
  uncertified split, null otherwise), `value` or null, `follow_up`
  or null, and `partition` mapping the two permissible replies to
  disjoint reading IDs, empty except on ask,
* `parent_turn` and `branch` on a reply, each pointing to the same
  original history restored independently. No branch inherits its sibling.

The manifest fixes an episode per population, scene, state combination,
order, question family and refusal variant. Within a revision, episode,
turn and branch together must be unique. Use the owner and item as
the stable reading ID. Render a follow-up only from an independently
approved literal for that episode. Check the actual question and both
reply mappings. A neutral but unrelated question fails.

Answer with an exact number only when every reading has that same
number. Ask only when the two known values differ. The question must
reveal neither value nor suggest an owner. Both possible replies must
cover all readings exactly once and give distinct checked answers.
Without that witness return unresolved ambiguity and count the miss.
If neither capacity is known, identify both missing keys. One missing
capacity, inconsistent entries and a third possible owner are outside
this slice and must be refused. A reply naming neither owner changes
nothing. A recorded question here gives no authority to mint a question
on another path. Preserve the [partition requirement](BACKLOG.md).

## Freeze in this order

1. **Build the contrasts before code.** Commit five independently worded
   scenes, fixed by the review's pilot size. Each has the same question
   across three evidence states (equal, different, both missing). Use
   both source orders. Keep mentions, line counts and numeric slots
   fixed. On the *same* evidence, a second question changes only the
   item. Its states rotate different, missing, equal respectively.
   Rotate which owner comes first. Keep every case, including the
   hard ones. A scene scores only if both orders pass. This gives 15
   primary cases, 15 companion cases, 60 initial turns. For each of
   the ten ask cases, replay two owner replies and two explicit
   single-owner questions in each order, 40 turns of each kind.
   Start explicit questions before the ambiguous ask. Include the
   same neutral detour before each question in a scene. Never
   supply the roster index, ID or generator state as reader input.

   **Break the rotation.** Knowing the other item's state predicts
   the decision in that block. Require both other rotations too
   (missing, equal, different and equal, different, missing). Use
   the same three frozen line pairs for each item in every block.
   Each target pair of lines is now identical across three different
   other-item states. This is the full three by three crossing
   per scene. Freeze 420 scored turns across the three blocks.
   Report all blocks separately and together. No choice of block.

   **Separate refusals.** Per scene, mutate the first block's
   primary different, companion missing case by deleting one
   primary capacity, by adding an incompatible primary capacity
   and by introducing a third owner, one change at a time. Both
   orders give 30 refusals. For each of the 60 required asks
   start from a separately frozen valid pending snapshot and replay
   one reply identifying neither owner. These supplied snapshots can
   never earn credit on the dialogue test. Require all 90
   refusals, exact reason, empty partition, no value or question
   and unchanged original evidence and pending state. Keep these
   out of the success denominator.
2. **Freeze the source separately from expectations.** Two independent
   readers, blind to labels and system answers, must confirm both
   references and the neutral follow-up for every scene. Record
   provenance and disagreement. Obtain independent expected readings,
   values, source spans, decisions, reply partitions and both conditional
   answers for every turn. No outsider means outside readability is
   untested. An authored mechanical fixture can still run separately.
   Trust reviewed evidence, the finite policy and labels for this
   test only. Predictions, generated records and citations are untrusted.
   Commit all digests, mappings, supported turns, model pins, score rules,
   literal corruptions and their expected rejection stages before runs.
   Missing coverage, unmatched states or missing independent keys stop
   the corresponding claim at construction.
3. **Try to defeat the test.** Score always ask, first owner, last
   number, count visible slots, and an exact lookup that receives the
   item and both owners. The latter should solve the supplied-reading
   policy. It cannot earn a language result. Give another lookup all
   evidence but mask the item in the question. It must give the same
   decision across a paired question. Also hide both target lines
   while preserving the requested item, remaining state and layout.
   Score the fixed rotation shortcut and the best possible decision
   per indistinguishable input class. Report decision-only hits
   separately from correct citations and answers. A perfect shortcut
   on one block voids its isolated decision claim. If a blind control solves every
   pair, the distinction it ignores is void. Always asking already
   voids ask frequency alone. If a fixed literal item match solves
   every language case, stop any claim of learned advantage.
4. **Score the policy first.** Require all 420 turns exactly correct
   given readings. The independent checker reconstructs keys and values
   from the frozen source tables without using the evaluator. Match
   the complete record population and every field, including branches and memory.
   The harness must itself snapshot evidence and pending state
   around each turn, including refusals. Compare with the frozen
   transition for that branch. A self-reported digest cannot suffice.
   Repeat the 420 base turns as 420 separate interventions after
   replacing only the other item's quantities with fresh
   ones, preserving their equality pattern and updating revision and
   citations. Require unchanged target decisions and values. Reject
   missing or duplicated cases, a switched owner, stale span, changed
   value, omitted reading, wrong item, an empty or overlapping partition,
   swapped branches and a mutated history. A missed corruption invalidates
   the check. A well-formed wrong decision is a measured failure.
5. **Score language separately.** Before inference, freeze a second
   independently written population with the same counts, interventions,
   keys, mappings, labels, review and scoring. The reader gets only
   the conversation text through the current turn. In each block require
   at least four of five scenes per state per question, counting a
   scene only on both orders and, when asking, both correct replies
   from the actual checked ask in each order. Require at least nine
   of ten explicit owner questions per question family per block
   correct in both orders. Require a strict
   gain in complete paired decisions over the best blind control
   across all three blocks. Count one pair per scene and evidence
   state combination (45 pairs), requiring both items in both
   orders and every dependent reply. A missing or incorrect ask
   fails both dependent reply turns. Keep
   explicit questions independently scorable. Require all 90 refusals.
   Charge every abstention, wrong answer and unnecessary question.
   No incorrect writes. Keep every seed, time per complete success,
   cold and warm costs and regressions. A missing reader or outside
   set leaves this claim untested. Five scenes are a construction
   pilot. They cannot measure ordinary conversational reliability.

A lookup can exploit the layout, or both reviewers can miss the same
natural interpretation. Passing this test certifies neither the truth
of what the user said nor general language understanding. If it works,
test whether a later correction changes which question needs asking.
Record construction on the roadmap, counts in analysis, surviving
shortcuts in discoveries and absent contrasts in the backlog.
