# Did my lesson change the answer?

**Design only for v0.30.** Keep [the owner question](DESIGN-whose-box.md)
open. It is still possible to confuse the number present with the
capacity. Start by testing whether a word that decides the owner even
reaches the reader. This follow-up needs two recoverable owners and
a scoped meaning. It confers no authority to act. [Corrected
requests](DESIGN-corrected-requests.md) have their own evidence.

> Around here we call red “tavin” and blue “sorel”.
> Four tiles make three coasters.
> There are eight tiles in the red box and twenty in the blue box.
> Nia takes the tavin box. Jem takes the sorel box.
> How many coasters can Nia make?

Six. Reverse the lesson alone and Nia can make fifteen. Reverse
the order in which I teach the same two words and the answer
should stay put. Omit the lesson and I owe you a definition.
If I tell you directly that Nia took red, nothing I teach you
about those two words should change the six. This is a worked
illustration, excluded from scoring.

The useful reply would tell me which meaning made a difference.
I could then correct that meaning without retyping the problem.
The first experiment tests dependence in separate sessions.
Editing a live definition comes later.

## Where the evidence ends today

[Two new writers](adr/0163-matched-cues.md) exposed different
failure points. Tracking repeated unfamiliar spellings separated
two color contrasts. It could not tell which of two new words
means “larger.” A correct [arithmetic check](adr/0158-disputed-evidence.md)
could also leave a withdrawn premise in force.

[Chat vocabulary](../experiments/report_vocabulary.py) already
checks proposed equivalences and keeps the teaching text. It lets
the report reader see one replacement. [Opposite lessons](../tests/test_report_vocabulary.py)
can change a reported attitude with a supplied teacher. That test
neither assigns a box nor certifies a quantity. Keep its restrictions.
The [assignment reader](../experiments/assignment_reader.py)
sees one line, two names and two literals. Its unknown words
collapse to a single index. Even a perfect mapping can disappear
at the action vote. [The current frame](../experiments/deferred_state.py)
records amounts and rates. Its [proof](../experiments/revision_chat.py)
does not name a teaching turn. There is no shared lesson-to-owner
path to credit today.

The [current verifier](../experiments/revision_state.py) expects
the amount and owner in the same observation. A successor owes a
separate checked chain. Link the person to the alias use, the use
to an accepted alias and mark in the lesson, that mark to the
original marked amount and that amount to the rate. A direct
observation skips the lesson. Check both people at each original
turn, revision and character span against the independent key.
Never rewrite a pair of messages as an observation that nobody made.
Only arithmetic and address checks are exact. Readings, lesson
approval, explanations and scope remain claims to test.

## Why this direction survived

The [brief](../reports/design-direction-v0.30-brief.txt) and
[receipt](../reports/design-direction-v0.30.json) cover three
independent contexts with three rounds apiece. Later reviewers saw prior
exclusions before proposing their own five directions. The decision
and changes to the proposals are ours.

1. **What follows if I change a condition?** Transferring a causal
   pattern and handing premises to an exact solver became a test
   of eight combinations of three conditions. That independently
   converges with [our two views](../experiments/possibilities/README.md).
   It asks too much of a forced-or-open label when refutation and
   conflict also matter. Keep the demand for independent derivations.
   The alternative of tracking support from multiple accounts needs
   sources with known common ancestry. A paraphrase proves neither
   dependence nor independence. Scope a negotiated choice in the
   owner study. Defer indexing analogies until a retrieved match
   survives a deliberately misleading analogy.
2. **What did teaching change?** Explaining where an answer came
   from became a test with a lesson, a filler and silence. Choose
   this one. Change the content as well as the length control.
   A hand-entered prediction of what the last word would do can
   conveniently miss a real shortcut. Run that rival on the final
   texts. Enforcing a taught exception needs an explicit distinction
   between exclusion and silence. Returning a person's own vocabulary
   needs correct units. Inferring a rule from examples needs alternatives
   that also fit those examples. Asking about the hardest part needs
   evidence that an extra turn helps. Park those until a lesson makes
   a reliable difference in a later answer.
3. **Which step explains my answer?** Retracting a conflicting
   statement and restating the question became a test of changing
   one supposedly decisive step. An edit chosen for one explanation
   need not test a rival explanation. Several steps can be essential.
   Decline attribution until the steps can be varied independently.
   Borrow the distinction between harmless rephrasing and a change
   that matters. Exposing assumptions overlapped the first inquiry.
   Propagating a correction overlapped source revision. Their
   replacement, naming what would disprove a guess, still needs
   an independently checkable observation.

## One record to check

Keep a **lesson comparison** outside the product. Each one binds a
single question to six independent histories. The expected side
and the captured side live in different files. Join them only
after sealing all captures.

| Field | Contents |
|---|---|
| `source` | Author, family, source revision, literal turns, UTF-8 LF digest, question and character offsets into each unmodified turn |
| `world` | Two people, two marks, two amounts, input and output units, exact positive rate, both requested and other owner, direct or taught wording |
| `conditions` | Absent lesson, irrelevant lesson, mappings A and B each in two teaching orders. Store every text and its digest |
| `expected` | For each condition, both ownership links or unresolved, the affected alias and mark spans, direction, fraction, unit, exact premise addresses and allowed reason for withholding |
| `observed` | Frozen assembly and checkpoint digests, reset check, replies, interpreted lesson and use spans if available, attempted and accepted links, action, stored observations, claim, proof, timings and peak memory |
| `judgment` | Per-turn disagreements, missing fields, supported answer, wrong number, unresolved answer, clarification, unscored reply and preservation of unrelated evidence |

Only the ordered message strings cross the [worker boundary](../experiments/system_worker.py).
No family, condition, role names, answer key or expected spans.
Randomize the flattened schedule before dispatch using a committed
permutation. Repeat in reverse, resetting even between closely
related histories. Capture actual vocabulary, pending proposals
and references before and after reset. Compare all replies and
state traces across both orders. Inject a stale entry in actual
state to test reset detection. [The present reset check](../experiments/system_worker.py)
needs extending. An absent trace is missing evidence. Keep earlier
hashes comparable.

## Construction comes first

1. Freeze the comparison contract, control algorithms, costs to
   record, supported text limits and prior checkpoints. Use at most
   six messages per history, 56 words or 1,600 characters per
   message, whichever limit comes first. Include a final “Why?”
   in every history. One teaching message contains both clauses.
   No further fitting, chat routing or extra phrase rules for this
   slice. Use two independent writers outside implementation and grading.
   Commit authorship, exclusions and the independent grading protocol.
   If either writer or independent adjudication is missing, report
   the missing arm as untested.
2. Each writer supplies four base situations crossing which of two
   named people gets the first tag and which mark holds the first
   amount. Reversing either dimension alone must reverse the answer
   for the same person under a fixed mapping. Keep person, alias
   and mark order defined by the sealed world, independent of
   mention order. Write quantities and rates as decimal digits.
   Use two distinct positive amounts, exact whole
   outputs different from every input number, two fresh opaque
   aliases, no alternate assignments and no background convention
   for the aliases. Freeze the world, both question targets and
   expected mapping effects before drafting lessons.
3. For each base ask about each person separately. In one version
   give their assignments using the two aliases. In the preservation
   version give the marks directly as under mapping A. Replay both
   versions without teaching, with a filler teaching two unrelated
   aliases and with both assignments of the two meanings, each in
   both clause orders. Keep all later turns byte-identical across
   the six conditions. Match the filler to the lesson's word count
   and turn count. Lessons contain no amounts, owners, arithmetic
   or answer units. Require the same token bag across the four
   relevant lessons. Compare token bags separately for every turn.
   Within each base hold the rate, quantities,
   people and question wording fixed across conditions.
4. Exactly 2 writers × 4 situations × 2 targets × 2 versions =
   **32 comparisons, 192 histories**. These are eight related groups,
   not 192 independent observations. Seal texts apart from keys.
   An independent reader derives both assignments and every expected
   result from the raw histories, blind to the author's labels.
   Resolve disagreements and refreeze before capture. Keep all
   exclusions and hashes. A missing, duplicate, extra or ambiguous
   member refuses construction. Do not shrink the denominator.
5. This first population is diagnostic. Before building a successor,
   run the controls below. Compare
   the [existing scanner](../experiments/deferred_reader.py),
   the frozen encoded inputs, repeated-word identity and retained
   surface forms. Also give an exact control just the two typed
   bindings and source roles. Enumerate the two possible mappings
   independently from the key. Opposite outputs with identical
   candidate inputs rule out that representation for the affected
   pair. A supplied role is privileged information. Never mix
   this ceiling with a reading score.
6. After development, freeze the code, checkpoint and configuration
   hashes, thresholds, controls and grading rules before requesting
   two new writers. Repeat steps 1–4 for a second 192 histories.
   Keep texts and keys with separate custodians. Seal both before
   dispatch. Reveal labels only after sealing every output. No
   model or scorer tuning on that population. Report both populations
   separately. The roster includes the 22 frozen assemblies and at
   most one successor with its three seeds and panel. Run controls
   separately.

## What defeats the test

Score absent teaching and filler as controls on the same questions.
Run always-withhold, first/last literal, person-to-amount mention
order, nearest name, bag-only and a stronger symbolic baseline.
Give the positional controls the rate, literal locations and
question target in a separate diagnostic. Derive any recency
prediction mechanically from the sealed text. A bag collision
with different required outputs defeats a bag-only deterministic
method. Report its ceiling and the actual cheap predictions.

Use a raw-text rival that can exploit the worked layout. Split at
sentence punctuation and commas. Read case-folded alphabetic and
decimal runs. From all messages before the question, make one
vertex per word type and one per literal occurrence. Within a
clause connect tokens up to three positions apart, with their
distance as cost. A repeated word is the same vertex across
turns. From each question word, find the cheapest path to each
amount by summing edge costs. Exclude the two literals of the
first message with exactly two numbers as the presumed rate.
Use the least-cost reachable remaining amount across all starts.
Withhold on no path or tied amounts. For this rival use the first
rate number as divisor and second as output. Also report its
amount choice alone so direction errors cannot hide a shortcut.
Withhold if the rate is missing. Use the noun after the second
rate number as the predicted output unit. Combine the independent
amount choices from the two owner questions into the rival's
proposed assignments after capture. Do the same for each reader.
Bound traversal by the graph size with positive edge costs.
Score its guesses on the whole set, including filler. This works
without role labels, dictionaries or phrase branches. Report the
typed join with supplied roles separately.

A perfect lesson-blind control on the required *changes* voids the
learning claim, even if it fails on preservation. A perfect
preservation score alone is possible by ignoring the lesson.
If a no-lesson or filler run gives the taught number where the
meaning is missing, flag the whole group. No credit for deciding
to ask after silently recording a guess. Keep every row, including
all unparsed or unsupported answers. A perfect unassisted symbolic
reader ends the case for fitting a model on this set.

Before scoring, require the checker to reject a deleted member,
a duplicated member, a swapped lesson key, a wrong source span,
the right number for the wrong owner, a stale definition after
reset, an invented link on a missing lesson and a changed unit with
a balanced calculation. Derive obligations from the source
population. A checker that agrees only with its own generated
keys fails construction. Exact agreement does not establish the
authors' reading of English.

## Decision rule

Extend [the shared comparison](../experiments/system_evaluation.py)
on every history without exposing the group to any reader. Freeze
each candidate before fresh capture. Report a supplied-role
calculation, any learned proposals, the combined path, the frozen
chat assemblies and their controls separately. Run all three seeds
and their panel where a fit is used. Record which lesson was
accepted, which mention reached which amount, whether the action
permitted storage, what persisted, and which proof reached the
reply. Verify the answer as an assertion about that person now,
then check the inverse against the original amounts independently.
Never promote a supplied label into evidence of reading.

A complete group requires both people, both mappings and orders,
both direct and taught wording, and the right behavior without
the mapping. Require exact unit and answer, the right lesson
when needed, both assignments with their source spans, and the
correct rate and proof. Grade the visible answer and “Why?”
together. Require the selected alias, its mark and teaching
message when used, the owner's amount and the rate in the
explanation. Direct answers must cite the direct assignment
without relying on a lesson. A trace alone cannot pass.
An unresolved case requires an explicit
request for the missing meaning or a statement that it is unknown,
no answer and no invented assignment. Independently grade free
replies after capture. Ambiguous responses stay unscored.
Any unsupported write or number fails that group.

Report complete groups out of four per writer, both target
directions, wrong answers, abstentions, extra questions, proof
coverage and losses on the unchanged runner. Record cold and
warm costs, tail latency, memory and cost per supported answer.
For the comparison with blind rivals use identical obligations
on both sides. Count a group only if every numeric answer, unit,
owner-to-amount assignment inferred from the two targets and
decision to withhold agrees with the key. For this comparison count a reply
that gives no number as withholding. Missing units or assignments on answerable
questions always fail. A rival that solves all such decisions
voids the reading advantage. Compare counts before considering
any proof, explanation or explicit clarification. A rival never
loses this comparison for lacking a trace.

For a follow-up with new authors require a lead of at least one
such group per writer over every unassisted blind rival. Separately
require at least one complete explained group per writer, no new
unsupported writes or numbers and all direct answers preserved.
One is the smallest witness on each side. It cannot justify replacing
chat. A valid population with zero witnesses is a measured negative.
Missing independent labels, a vacuous test or a broken checker is
a construction failure. Stop there and report which condition failed.

If the gate passes, ask whether a correction can change just one
meaning after a detour. A repeated layout across two writers could
still reward a positional shortcut. No claim about new domains,
permanent memory, human ease of use or relative LLM performance.
Put the gate in the roadmap, both outcomes in analysis, falsified
assumptions in discoveries and unresolved causes in the backlog.
