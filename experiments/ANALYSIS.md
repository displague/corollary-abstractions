# [v0.29.0](../docs/RELEASE-v0.29.0.md) — Who has the tiles now?

[The audit](../docs/TRIAGE-v0.29.md) connects the decisions
below to [the next test](../docs/DESIGN-did-the-lesson-matter.md).
The [checkpoint guide](../docs/CHECKPOINTS-v0.29.0.md) separates
the saved scores, small diagnostic and complete local replay.

The [22-assembly replay](results/assembled_assignments.json)
adds two independent conversation sets. On the [first](../docs/adr/0162-learn-assignments.md),
the learned panel got 12/24 with units, four complete pairs and
one wrong, compared to 10/24, two pairs and no wrong answers for
masking. Both lost to a post-hoc surface control at assignment.
On [matched cues](../docs/adr/0163-matched-cues.md), three of
twelve complete pairs with supplied units became zero in chat.
The learned panel had 0 right, 1 wrong, 23 unscored and no extra
numbers on 12 unresolved cases. The [diagnostic](results/assignment_diagnostic.json)
shows which differences were lost to preprocessing. Preserve the
earlier weights and keep the new three outside the default.

[Fixture timing](../docs/adr/0164-fixture-costs.md) is an optional
release diagnostic. It changes no test requirements.

The [18-assembly comparison](results/assembled_revisions.json)
extends the previous schedule with [32 new histories](../docs/adr/0158-disputed-evidence.md).
The expanded panel got 12 right, seven wrong and five unscored,
with seven extra numbers. Checking disputed premises got 8/1/15
with three extras. The masked panel matched that result.
Across eight corrections, eight irrelevant changes and eight
repairs the checked panel got 2, 1 and 5. No panel completed a
quartet. A post-opening control taking latest quantities and
the first queried unit got 16 right and eight extras. No promotion.

The [owner audit](../docs/adr/0160-owner-failure.md) found 21
nonexistent name proposals across 24 invalid raw holds.
With supplied units the [mask](../docs/adr/0161-candidate-mask.md)
raised exact mappings from four to eight on 24 matched statements.
Both the masked and unmasked assembled panels got zero complete
matched pairs even with the new evidence checks.

The [ordinary](results/suite_cost_ordinary.json) and [bit-vector](results/suite_cost_candidate.json)
analogy runs kept 45/45 outcomes. The [candidate](../docs/adr/0159-suite-cost.md)
cut 378.59 to 328.10 seconds. Full verification remains unchanged.

Ten [complete assemblies](results/assembled_rates.json) ran
1,932 histories each. Six new weights reproduced exactly. The
[expanded panel](../docs/adr/0155-remember-rates.md) got 5/24
fresh numbers with five extras on eight unknowns, compared with
16/24 and four extras for a mention-order control. Both failed
every complete [matched-order pair](../docs/adr/0157-order-contrast.md).
No promotion. The 283-checkpoint preflight includes both fits.

On [four real WRITE methods](../docs/adr/0156-fixture-reuse.md),
ordinary, guarded and whole-load replays matched all seven
loads and reports. Times were 433.64, 92.24 and 91.97 seconds.
The whole-load cache missed both speed predictions.

The [post-freeze inventory](../docs/adr/0154-asset-inventory.md)
matched all 277 files to training evidence. Two local builds and
readbacks took 0.810 and 0.795 s. Both returned the same 16,571,125
bytes. Separate publication verification is still required.

[Assembled chat](../docs/CAPABILITIES.md) reached 17, 16, 328
and 328 correct on 1,250 public language questions across default,
participants, people and composed. Frozen shared Qwen got 358.
All four Corollary configurations got 500/500 formal answers.
The [composed edit](grounded_edit.py) restored two earlier
corrections but gained no fresh answers. On 32 new histories it
tied people at 2 right, 20 wrong, two unscored and four extra
numbers on eight unknowns. [Supplied roles](../docs/adr/0153-deferred-rates.md)
recovered 22/24 without testing language. No promotion.

[Shape reuse](../docs/SHAPE-REUSE.md) matched all 12,777
parsed nodes on a real WRITE test. Matcher load fell from
55.59 to 52.51 s for renamed slots and from 56.22 to 54.08 s
for tied blocks. Both predictions missed. No release shortcut.

[Repeated actions](REPEATED-ACTIONS.md) got 34/48 complete
splits on a second independent set with supplied units,
against nine for the frozen reader. The WordNet person
category and a prefix test tied the richer derivations.
All eight errors included an observer.

[Unseen people](PEOPLE.md) cut unsupported answers from 16
to zero in 24 unknown-share questions. All 12 hits came
from whole problems. Supplying the shares recovered 16/24
personal answers. Replacing both panels in Rust saved 59.4%
on the same 72 histories. Public language remains at 328/1,250
against the shared reference's 358.

[Allocation clauses](CLAUSES.md) reached 19/48 on new
answerable histories versus 10 and 11 for reviewed Qwen.
The panel left 29 unanswered and gave 10 unsupported numbers
on 12 third-party questions. Repetition tied its three exact
splits, and earlier share answers fell from 16 to seven.
Both neural panels in Rust cut warm replay time by 56.6%.

[Joint plans](PLANS.md) got 15/36 single answers on the
corrected, opened replay. Generated training tied the mixed
condition. Public retention fell from 851 to 828/1,750.
Rust reduced median time for 64 histories by 38.4% without
changing answers. None of 12 answerable continuations
succeeded. A supplied opening and two correct shares let the
unchanged question reader and executor answer all eight
personal questions.

[Rate wording](../docs/adr/0146-rate-styles.md) exposed a
large generalization gap. Fresh generated programs stayed
at 541/541 when words following numbers were hidden. On
the same opened writer rates, the division-preserving panel
went from six of 24 to five.

[Legal programs](LEGAL.md) recovered two ratio answers and
lost a sum. The first repair added 35 wrong public answers.
Conserving division removed all 35 but kept public accuracy
at 851/1,750. The opened variant got 14/40 versus reviewed
Qwen at 27 and 29. Rust cut the repair's replay time by 25.8%.

[Question roles](QUERIES.md) improved target readings from 6 to
16 of 24. Only two of twelve assignments were complete. With
both shares supplied the model got 16/24 personal answers, up
from four. Six unsolicited numbers and seven unsupported ones
block adoption. Native inference saved 43% of replay wall time.

[Personal shares](PORTIONS.md) solved the original cookie
follow-up but only 6/24 new questions. Qwen wait got five
after review and one recipe edit, tying at six of 28 total.
The learned panel missed every genuine edit. The only complete
reversal pair repeated training inputs after masking its
assignments. No promotion.

The [opened crossover](PORTION-INTERVENTION.md) reached 9/24
with supplied shares, 14/24 with the requested person supplied
and 24/24 with both. An always-user choice got 12/24 with the
same supplied amounts, while failing every question swap.

[Executable programs](PROGRAMS.md) were available on 28/28
solvable turns from writer seven. Supplying the source put seven
first and 18 in the top three. Two exact answers reached Chat.
The [Rust implementation](ROLE-NATIVE.md) cut total replay wall
time 12.4% at unchanged accuracy. Ordinary Chat [mutated the
recipe](PORTION-LOSS.md) in 8/32 share assignments. It kept
all three genuine corrections.

[Recognizing numerical requests](ASKING.md) retained 263/1,000
split SVAMP answers while cutting early numbers from 416 to one.
On 96 new messages ordered inputs got 73 request decisions
right and sorted inputs 74. Ordered got two of 28 supported
answers right against 15 for Qwen instructed to wait. Supplying
the request decisions recovered just one answer. The Rust
vote saved 45.4% across complete sessions with matching decisions.
The experimental policy lost four standalone answers.

[Choosing a pair](BINDING.md) gained 54 and lost 39 split SVAMP
answers, net 263/1,000 versus 441 for numeric Qwen. On 48 blind
histories full reached 15/40 supported answers, six unsafe and
26 premature numbers versus 24, eight and 12 for Qwen instructed
to wait after review. Only one of 12 pair changes succeeded.
[Rust scoring](BINDING-NATIVE.md) saved 21.7% over six passes.
Opening memory increased both hits and errors. Closing it left
all 416 premature public numbers. No default change.

[Which amounts?](TURN-OPERANDS.md) On the wider reader's 336
certified executions with three or four source quantities, 109
were exact, 109 used the wrong pair alone, 43 used the wrong
operation alone and 75 missed both. Four wrong pairs got the
right number. No eligible contrasts shared an identical body.
After crossing requests within masked families, 9/92 comparisons
were fully correct, including 4/56 varying only the pair.
All 98 strict training stories with three or four source
amounts allowed a legal distractor. None changed the requested
pair on the same masked body. This is an opened diagnosis.

[Choosing an operation](TURN-PROGRAMS.md) preserved the right
source on 40/40 supported requests but got 14 right, 12 wrong and
14 unscored. It answered 5/8 unsupported questions. Earlier
actual-boundary arithmetic got 21 right. Reviewed shared, numeric
and wait Qwen got 24, 29 and 35. The extra instruction to wait
reduced premature numbers from 68 to eight. Full emitted two.
Median sessions took 1.72 ms versus 2.16 typed and 854 for wait.
[Rust](TURN-NATIVE.md) saved 21.9% on six alternating passes.
On all 1,000 two-turn SVAMP cases full got 101 versus 171 earlier
and 441 for strict numeric Qwen. Wider memory reached 248 on
opened material with 510 wrong. All standalone and script outputs
held. Keep the reader out of ordinary chat.

[Fact or inquiry](INQUIRY.md) reduced unsupported numbers from
10 to 3 on 40 new histories. Correct answers fell from 13/26 to
11/26, with four wrong and 11 unscored. Ordered and anonymous
each completed 7/20 contrasts. Visible numeric Qwen got 23/26
and answered all 14 unsupported questions. Rust took 1.98 ms
median versus 2.76 typed and 424 for Qwen. [Six matched passes](INQUIRY-NATIVE.md)
saved 24.2% overall against typed Torch. The 1,750 standalone
answers and 66 script replies held. Across 120 opened histories,
using actual turn boundaries gave two more correct answers and
one new wrong answer. Keep the established reader.

[Observations](OBSERVATIONS.md) gave the learned reader 4/22
supported answers, two wrong, 16 unscored and two unsupported
claims. Exact overlap with frozen arithmetic gave 18/22, four
wrong and nine unsupported. Numeric Qwen got 18 with ten
unsupported. Median whole histories took 2.14, 2.73 and 570 ms.
After opening, hiding echoed amounts recovered one answer.
[Shared arithmetic forwards](ROLE-KERNEL.md) cut median calls
27% with Rust encoding. [Rust spelling links](OBSERVATION-NATIVE.md)
saved 28–35% warm on both earlier writers and cost more on the
first passes. The public outputs held, but a script repeated a
stale result. Retain the released reader.

[Event roles](../docs/adr/0136-event-roles.md) gave 12/16 named
positions on earlier material and zero correct numbers on the
first independent set. Regular inflections and sentence selection
yielded one fully supported contrast and two final numbers on
24 new histories. Reviewed numeric Qwen answered 14/14 but
committed on nine of ten unsupported requests. The optional
[shared Rust encoder](ROLE-FEATURES.md) preserved every public
response. Explicitly typed Python narrowly bracketed its runtime
across two native passes. No promotion.

[Typed requests](../docs/adr/0135-typed-requests.md) recovered
338 public answers over plain Chat and introduced 360 new wrong
numbers. The selected reader got 355/1,250 language questions
against 358 for shared Qwen. On 24 fresh histories it answered
eight correctly, missed six, gave two wrong answers and three
unsupported numbers, and withheld five unsupported answers.
The [Rust panel](INVENTORY-PANEL.md) matched all 5,037 gates
and 161,475 active tags. Keep these results experimental.

[Learned noun boundaries](../docs/adr/0134-noun-boundaries.md)
gave 10/32 and 13/24 on the two opened split sets. The last
word tied the longest known suffix on both, yet falsely endorsed
nine independent compounds versus two for suffix lookup.
Selected got 193/1,250 public language questions. Of 99 prior
new errors, three became correct and 72 were now unscored.
Another 17 became wrong. Keep the released reader.

[One preceding message](../docs/adr/0133-source-counts.md)
recovered 17/32 earlier answers. On 24 new two-turn questions
selected got six right, three wrong and 15 unscored, with three
fully supported. Symbolic got nine right but answered six of
twelve unsupported controls against three. Counting clear numerical
claims before Boolean endings gave Qwen two right and 22 wrong.
Selected scored 223/1,250 public language problems with 99
additional wrong numbers over default. No promotion.

[Counting in context](../docs/adr/0132-inventory-context.md)
gave 2/32 supported numbers, three wrong and 27 unscored
against six reviewed right and 26 wrong for shared Qwen.
No Chat variant answered any of the 32 split questions.
The selected reader got 657/1,750 public, including 500 exact
expressions, versus [688 for the original](../docs/adr/0130-inventory-coverage.md).
[Native inference](INVENTORY-NATIVE.md) kept all 278 decisions
and saved about 52% on three predictions and agreement.

[Omitting a source](owner_replay/MISSING.md) exposed 12 direct
insertions, six of them rejected. Supplying a proposal veto
removed all twelve. A first-turn restriction matched that result
but lost 32 sourced answers when both observations were present.

[Learning both subject orders](../docs/adr/0129-judgment-addresses.md)
gave the extended binary reader 8/16 supported quartets from
each of two writers. The selected address reader passed 7 and 5,
including three equal-bag reversals each. Removing its lookup
gave zero both times. It still stored three unsupported claims
on the excluded verbs and answered four missing-source questions.
[An earlier signed reader](../docs/adr/0128-lexical-authority.md)
tied shuffled training at 2/16. Public replies were unchanged.

[Qualifying six Rust fits](../docs/adr/0127-qualification-reuse.md)
fell from 362.41 to 240.50 ms in the paired test. All 128
transcripts and histories matched. Launch through one conversation
fell from 2.27 to 2.17 seconds. No visible warm change.

[Restored speech-act labels](../docs/adr/0126-speech-authority.md)
gave 178 right of 384 earlier conversations against 132 with the
collapsed labels and 188 with the sparse alternative. On 32 new
matched pairs the restored reader got both votes right 11 times
and passed both guarded attempts 13 times. Sparse got 19 and 21. Seven
unconfirmed quantities entered memory. Keep the prior default.

[Four-turn item conversations](../docs/adr/0124-item-histories.md)
gave 56 right, 16 wrong and 56 unscored. Qwen went from 42 strict
to 77 right, 45 wrong and six unscored under blind reading.
Median warm session times were 0.591 ms and 6,687 ms respectively.
Both completed zero eight-answer stories. Six rejected proposals
entered memory. [Two vetoes](../docs/adr/0125-optional-container.md)
failed to block a denial in the earlier script.

[Balancing endings](../docs/adr/0122-balanced-items.md) recovered
20/23 spelling failures at a cost of nine hits on EWT development.
[Reusing backward states](../docs/adr/0123-reverse-states.md)
saved 17–18% on two warmed Rust votes and preserved 1,356 raw
score structures. The comparison includes neither Chat startup
nor the rest of a reply.

[Separate item and container positions](../docs/adr/0121-counted.md)
gave 29 and 30 correct noun pairs on two 32-line writers. An
unknown-word control plus a positional container lookup got 32
then 10. Selected item accuracy was 31/38 on EWT development
against 32/38 for the first alphabetic word. With controlled
suffix changes, 23/23 became 0/23. Rust votes took 79–81 µs
against about 2,165 µs for one-thread Torch. No Chat promotion.

[The tin or the beans?](../docs/adr/0120-counted-or-container.md)
Supplying both opening frames improved the joint reader from 22
to 80 answers. Supplying the proposal alone gave 24. With all
frames supplied the 32 same-owner, same-head sessions all remained
unanswered. On 32 new sentences a position baseline got 28 counted
nouns. A reader trained to locate containers got five.

[Observation training](../docs/adr/0119-initial-facts.md) raised
60 to 88 correct on the development writer. On new stories it
fell from 24 to 22, with six wrong and 100 unscored against
90/31/7 for Qwen after blinded review. Four-turn medians were
0.565 ms and 5,798 ms. Twenty of 36 non-adjacent user verbs
were located but the selected reader got four exact opening facts
out of 32. It inserted eight bad claims, including four rejections.
All nine weights reproduced. No reader promotion.

[Forward padding](../docs/adr/0118-forward-padding.md) consumed
about one fifth of the guarded Rust vote. Removing unused states
saved 8.9–9.3% of four-turn median time. Sparse reader setup fell
from 338 to 129 ms with identical normalized inputs and weights.

The [judgment reader](../docs/adr/0116-verb-transfer.md) handled
60/128 conversations correctly, with 4 wrong and 64 unscored,
against 91/31/6 for Qwen after review. Four-turn medians were
0.672 ms and 6,654 ms. The dictionary classified 56/64 user
judgments on twelve external forms. Every user verb followed
“I” directly. Supplying opening observations gave 94/128 with
26 stale answers. No new reader passed replacement checks.

[Reusing formula compilation](../docs/adr/0117-law-refresh.md)
cut 768 four-turn conversations including reset from 2.032 s
to 0.961 s. The source keys retain 260,211 bytes plus overhead.
Both prior writers, public replies and scripts matched.

After [moving the three-reader vote into Rust](../docs/adr/0115-native-vote.md),
the experimental word panel took 0.667–0.727 ms per four-turn
median across six paired runs, down 52–55% against the Rust GRU
with Python voting. Checked transcripts and source traces on
both opened writers, all four public tasks and 16 scripts matched.
No change to default Chat or to the accuracy comparison below.

The [observer vote](../docs/adr/0113-observer-roles.md) improved
from 20 to 51 correct on the previous test and from 13 to 49
against the previous candidate on a new writer. Qwen got 68 strict
and 85 after blind review on the new 128. The linked reader gave
9 wrong and 70 unscored answers, incorrectly revised an unverified
number in both orders and lost a denial. Sparse act decisions
with the same pointers scored 66. The Rust GRU kept every trace
and reduced median four-turn latency from 7.39–7.80 ms to
1.61–1.68 ms. Public outputs stayed at 517/1,750.

[Sixteen verb contrasts](../docs/adr/0114-observer-vocabulary.md)
were identical at the GRU input. Holding out each of eight
verb pairs from a direction estimated on the other seven,
MiniLM transferred both signs on seven bare pairs, WordNet
domains on four and exact identity on zero. With the same words
inside reports by Pavel the pooled encoder got four. These are
opened component diagnostics, separate from the fresh sessions.

In the [matched multi-turn comparison](../docs/adr/0112-live-corrections.md)
the augmented candidate answered 20/128 correctly. A single-number
metric put Qwen at 86. Blinded readings of final replies raised
it to 111, with 14 wrong and three unscored. No change for
Corollary. The local generative implementation spent most output
characters replying to the three setup messages. Only one of
16 stories had both initial facts accepted by Corollary.

On [quantity revisions](../docs/adr/0111-quantity-repairs.md),
words with supplied prior slots gave 102/128 matched values but
only nine complete stories. The augmented chat path got 71 values
and three stories. Prompted Qwen got 101 and eleven. Protecting
the setup still left eight false edits on control continuations.
Keep the two initial statements, the proposed correction and both
question responses as independent evidence. The [stance comparison](../docs/adr/0109-commitment.md)
and the [word problem trials](../docs/adr/0107-english-sources.md)
also remain experimental. No aggregate claim across different tasks.

The [reader guide](../docs/READER-STATUS.md) connects the supplied
premise, owner, quantity and conversation experiments. A structured
408/420 became unreliable in ordinary language. On [two further
populations](../docs/adr/0105-endorsement.md) the same frozen
stance panel got 2 and 6 of 24 complete pairs. The eight-word
control got 5 and 0. Qwen got zero pairs on both and more individual
values on the first. Rust preserved every measured output and
reduced the panel's complete median from 8.27–8.48 to 3.16–3.19 ms.
Three of 16 prior transcripts still differ from plain chat.

# v0.28.0 — Paired release comparisons

The [four-task totals and fresh cases](../docs/RELEASE-v0.28.0.md)
separate default chat, experimental composition, shared prompt and
numeric prompt. On the two public language tasks the candidate
scored 218/1,250 versus 358 for the shared reference. All 500
new correct answers in default chat were formal expressions.
The [57 independent fits](../docs/CHECKPOINTS-v0.28.0.md) preserve
failed controls alongside the learned arms. The [next test](../docs/DESIGN-whose-box.md)
asks when an unresolved reference changes a defensible answer.

# December 22, 2026 UTC — Does a different request change the result?

The [question-conditioned reader](../docs/adr/0091-requested-program.md)
completed 107, 110 and 106 of 120 new synthetic triples, yet no
fresh pairs. Enforcing possible count answers improved the best
SVAMP score from 147 to 276. A question-masked fit reached 278
under identical constraints. Whole chat with unanimous proposals
scored 718/1,750 with one lost SVAMP answer and 0/24 independent
pairs. The stronger numeric-only reference got 505/1,000 and
9/24. Keep the candidate isolated.

# December 22, 2026 UTC — Can the faster reader keep every decision?

[Native quantity inference](../docs/adr/0089-native-quantity.md)
preserved 3,360 votes and 1,750 public replies. The first replay
lost the engine across reset. After the fix median chat latency
fell from 8.04 to 0.62 ms, with a 0.62 ms repeat. Accuracy held
at 517. Of 318 additional votes using actual retained state,
none changed. Only two labelled edits changed the stored problem.

[Requested-unit voters](../docs/adr/0090-requested-units.md) found
19, 20 and 29 of 36 explicit noun positions versus 5, 4 and 8
with shape. None completed a fresh contrast alone. A post-hoc
regular-plural mention check completed both reachable contrasts
and scored 12/12 with supplied roles. There is no evidence that
this set requires a learned unit resolver.

# December 22, 2026 UTC — How much of a gain comes from parsing expressions?

[Default chat](../docs/adr/0087-expressions-and-transfer.md) moved
from 17 to 517/1,750. The entire gain comes from typed expressions.
The direct native call matched 6,058 controls and took 1.10 μs
median vs 4.75 in Python. The [inventory candidate](../docs/adr/0088-counted-classes.md)
reached 688 but failed all ten fresh pairs. On signed exchanges,
the experimental chat gave 11/36 correct and zero wrong. Seven
first answers survived an incompatible change of object. Both
the object in the question and the proposed records need checks.

# December 22, 2026 UTC — Can we replace the reader one component at a time?

[Ordered programs](../docs/adr/0085-rust-operations.md) from masked
questions gave 164, 153 and 162 exact first steps of 452 against
107, 113 and 113 with position alone. No word-aware fit improved
unordered argument accuracy. On fresh problems they completed
0, 2 and 0 pairs out of 16. Unanimity gave seven mistakes and
no successes. Rust matched all 8,904 prepared decisions and all
1,465 supported raw questions. The full proposal took 0.076 ms
warm versus 1.134 ms in Python. Calling Rust just for arithmetic
roughly doubled isolated executor time.

[Reference links](../docs/adr/0086-exchange-links.md) completed 3/12
new transfer pairs with subtraction supplied against zero using
local word overlap. Flipping directions in the demonstrations
tied or beat three in 24/64 orientations. A faster implementation
and a distinguishable representation still leave role selection
unresolved. No promotion or new chat rules.

# December 22, 2026 UTC — Can an external checker fit in a short verification run?

The [AnTT experiment](../docs/adr/0084-antt-check.md) checked seven
named results. A five-run median took 83.5 ms with an empty cache,
14.2 ms warm and 17.0 ms to check the core terms with the second
kernel. A repeat measured 81.9, 13.4 and 16.2 ms respectively.
Both corrupted programs failed with and without prior successful
cache entries. Initial compilation took about ten minutes. These
measurements exclude starting WSL and do not include Rattle.

# December 22, 2026 UTC — Does a larger encoder or a larger chat help?

[EmbeddingGemma 2](../docs/adr/0082-embeddinggemma.md) put the
target first 17/24 times against MiniLM's 15. It found 21 vs 22
in five and got 2 vs 5 directions right. Neither completed a pair.
The 256-dimensional index retained Gemma's top-one and top-five
counts. Full-width CPU medians were 107 vs 10 ms, GPU 28 vs 3 ms.
Both models saw occasional GPU startup delays exceeding a second.

[Whole-chat replay](../docs/adr/0083-whole-chat.md) qualified the
plain reset optimization with matching replies over 1,750 items.
The participant stack gained twelve and lost eight required turns
and remained at 11/16 complete scripts. A shadow reorder gave
14/16 but lost two attributions on a separate challenge. Keep
both experiments out of the default.

# December 22, 2026 UTC — What can a dictionary and chat each solve?

[MiniLM](../docs/adr/0081-dictionary-search.md) found 15/24 intended
references first, 22 in five. BM25 reached 6 and 9. The prediction
that fusion would do at least as well failed at 10 and 20. Of 24
passive paraphrases MiniLM preferred the right direction five times,
never both ways on the same verb. No chat change follows from ranking.

[Public chat](../docs/adr/0080-public-chat.md) got 17/1,750 correct
by default and 16 with participants. The latter gave 11 fewer wrong
answers. Median time on the same 16 successes rose from 7.99 to
13.95 ms. A separate short-answer Qwen reference got 212, one more
than a constant control. Zero shared successes with chat. A generous
token limit still truncated 48/100 sampled word problems, above our
prediction. The available single-turn quantity expressions can hit
only 99/1,000 SVAMP labels. More operators could reach 798 including
accidental hits. No use of gold in chat, no accuracy credit for reach.

# December 22, 2026 UTC — Can the reader locate the verbs?

[Verb alignment](../docs/adr/0079-verb-alignment.md) passed
30/48 on opened A/B against 26 for a direct control trained
on the same data. The [new C/D comparison](results/alignment_trial.json)
failed its prediction. With 40 unfamiliar verb spellings,
aligned passed 12/48, direct 8 and the earlier external panel
12. The aligned reader found both links in 62/96 statements.
It made 21 wrong speaker credits per memory condition, with
zero writes. A [separate vote](participant_projection.py)
found both people in 26 aligned pairs, including 14 missing
the object. This diagnostic grants no additional completions.

# December 22, 2026 UTC — Two people exchange roles

[Speaker and listener supervision](../docs/adr/0078-speaker-listener.md)
recovered both roles on 48/48 [earlier pairs](results/participant_history.json).
The full task passed 48 without and 46 with WordNet. On
[25 new verbs](results/participant_trial.json) it passed zero
without and 20/48 with WordNet. All 48 closed pairs collapsed.
We expected some collisions with WordNet and saw none.
Each state had 15 wrong speakers with
WordNet and 35 without. No writes. A privileged direction
control solved 42/48 given both verbs and aligned names.

# December 22, 2026 UTC — Three people in a report

On [new grammatical directions](results/direction_trial.json)
9/24 families passed every variation, up from zero. Empty
false writes fell from 21 to 14/96 including three new errors.
See the [source-only shortcuts](../docs/adr/0077-report-direction.md)
and the [retention check](results/direction_history.json).
In a [matched replay](results/direction_matched.json)
neither panel completed a single fixed-name reversal
out of 48. With the two roles following identical
prepositions the candidate made zero false saves and
30 wrong attributions. All changes remain experimental.

In a separate [WRITE batch](../docs/WRITE-BATCH.md) sharing
parsed inputs saved 407 seconds across three tests. All
eight reports and five receipt fingerprints matched. All
103 module outcomes also matched the [complete discovery](../reports/test_gate_v027/runs.md)
in a separate 810-second replay. [Total release time](../docs/RELEASE-SHADOW.md)
from suite launch to download verification was 11,484.880 seconds.
Changing the alias alone left one stale group in the first worker.
The settings-aware variant matched the fresh zero. The
[restore study](../docs/RESTORE-PROBE.md) avoided 54 MB of
unchanged writes while changing read-only error behavior.

# December 22, 2026 UTC — Does the next sentence change the claim?

At the same training budget, [linked examples](../docs/adr/0076-linked-claims.md)
stopped three of four old unsupported saves. On [new pairs](results/linked_trial.json)
the vote alone improved from zero to 8/96. In a full chat
with the experimental speaker route, 2 became 10/96. That
missed the predicted gain of twelve. Known records changed
in five new cases. The [history](results/linked_history.json)
also lost one of 21 previously correct edits. No promotion.

# December 22, 2026 UTC — Does a correct speaker reach the answer?

After the v0.27 code freeze, [amount attention](results/amount_trial.json)
and the sentence crop each completed 11/96 fresh pairs in
both orders versus five for the earlier reader. Attention
introduced 37 and 46 unsupported saves in the two orders.
[Keeping the speaker proposal](results/speaker_handoff.json)
on these opened cases raised 11 to 17. It also invented
a speaker named Evidence. See [training and costs](../docs/adr/0074-amount-attention.md)
and [the handoff](../docs/adr/0075-speaker-handoff.md).

# December 22, 2026 UTC — Where did the claim appear?

On [BW/BX](results/equal_qualifier_trial.json), the whole
and sentence readers completed 23 and 34 of 96 original
pairs with both sentence lengths fixed. The sentence
reader recorded 41/120 unsupported capacities. The
[order replay](results/qualifier_order.json) changed
35 pair outcomes and led to 47 unsupported saves plus
two changes to known records. See the [blind test](../docs/adr/0072-equal-length-qualifications.md)
and [order comparison](../docs/adr/0073-qualifier-order.md).

# December 22, 2026 UTC — What was qualified?

On [BU/BV](results/qualifier_trial.json) the earlier frozen
reader, whole and sentence got 0, 63 and 64 complete pairs
of 96. Both new readers completed eight of 24 report
reversals without false writes here. [Historical BT](results/qualifier_history.json)
still had 35 and 26 false stores in 60 controls.
See [conditions and costs](../docs/adr/0071-qualifier-pairs.md).

# December 22, 2026 UTC — The uncertain orchard

On [BS and BT](results/scope_trial.json), earlier frozen,
passage and measurement got 12, 12 and 13 direct BS chats
of 48, with three, eight and six false control writes.
All got four counts and zero capacities on BT. [Earlier
chats](results/scope_history.json) preserved 34/37 direct
BQ/BR completions in the measurement reader but empty false
saves rose from 14 to 20. See [adjudication and reproducibility](../docs/adr/0070-measurement-scope.md).

# December 22, 2026 UTC — Isolating where the qualification appears

The [scope generator](scope_examples.py) moved 19,200
qualifications while keeping 38,400 other examples fixed.
Each input set has 51,268 distinct encodings and no
conflicting training targets. [ADR 0070](../docs/adr/0070-measurement-scope.md)
records both training digests and the two evaluation seals.

# December 22, 2026 UTC — Learning the object, owner and speaker

On [BQ/BR](results/binding_trial.json) direct completions
rose from 2 to 38, 37 and 32 out of 96 for independent,
frozen and fine-tuned encoders. Empty control writes also
rose from zero to 22, 14 and 18 of 120. Complete speaker
pairs rose from 2 to 4, 4 and 5 of 24. The frozen system
got five denials, four uncertainties and three hypotheses
right out of 24 each. [History](results/binding_history.json)
preserved the 22 corrected BK/BL answers in every arm.
See [costs, errors and controls](../docs/DESIGN-label-binding.md).

# December 22, 2026 UTC — The cost of supplying a positive decision

On the [opened BO/BP inputs](results/label_addresses.json)
the old owner panel found 38/96 correct confident tuples
but made no direct proposal. Supplying direct permission
and correct addresses recovered 78/96 repeat readings at
the cost of ten count writes. See [controls](../docs/adr/0068-label-addresses.md).

# December 22, 2026 UTC — Using repeated labels

On [BO/BP](results/repeated_label_trial.json), repeat got 78/96
raw readings and both signals got 71. Neither control returned
an answer. With tags provided, order solved all 24 quartets.
No chat system completed a single statement. [Prior history](results/repeated_label_history.json)
retained the twelve rules and 22 BK/BL edits with both, but lost
109 earlier completions. See [scope and costs](../docs/DESIGN-repeated-labels.md).

# December 22, 2026 UTC — Restoring lexical information

The [input audit](results/quantity_vocabulary.json) on already
opened BM/BN put the maximum at 64/96 with the original
features, 72 with anonymous identity, 90 with the archived
replay vocabulary and 92 with both. Exact spelling preserved
all 96. No model received these changes. See [interpretation
and limits](../docs/DESIGN-quantity-target.md#which-distinctions-can-the-existing-vocabulary-preserve).

# December 22, 2026 UTC — Separating the noun from the claim

[BM/BN](results/quantity_positions_trial.json) kept both
measurement nouns in fixed positions. Sorted, plain and
matched got 4, 8 and 14 of 96 labels. The ordered encoding
allowed at most 64. No quartet succeeded. Chat saved no
capacities and produced one spurious speaker per system.
See [protocol and caveats](../docs/DESIGN-quantity-target.md#holding-the-nouns-still).

# December 22, 2026 UTC — Learning what a number describes

In [BK/BL](results/quantity_target_trial.json), matched
training prevented twelve false edits with comparable setup
and lost eleven correct edited answers. The 32,182-parameter
readers got 116, 128 and 129 of 192 raw labels with sorted,
plain and matched training. Only matched solved three pairs.
No chat panel solved one. [Historical replay](results/quantity_target_history.json)
preserved all twelve rule fixes but found 122 lost completions.
See [seeds, costs and limits](../docs/DESIGN-quantity-target.md).

# December 22, 2026 UTC — What does the correction refer to?

On [BG/BH](results/write_trial.json) ordered confirmation
removed six invented answers but cost seven positive saves.
On [BI/BJ](results/edit_check_trial.json) requiring it on
corrections cut correct answers from 21 to five. Six false
edits became visible only in populated chats. The [diagnostic](results/edit_targets.json)
found no cross-category collisions among 117 owner encodings.
See [historical replays, costs and limitations](../docs/DESIGN-personal-writes.md).

# December 22, 2026 UTC — Voting on a missing speaker

[Late strict and separate](results/separate_trial.json) got
108 and 121 exact fresh reports out of 192. Chats rose from
26 to 31/96 and wrong names from 28 to 34. [Retention](results/separate_history.json)
kept prior late completions. Eight older losses relative to
original remain. See [questions, costs and errors](../docs/DESIGN-separate-vote.md).

# December 22, 2026 UTC — Bystanders and unanswered questions

[Supported fallback](results/fallback_trial.json) restored
eight older chats in [replay](results/fallback_history.json)
but added two fresh wrong names and no completed chats over
strict voting. [Correct speaker labels](results/speaker_oracle.json)
before voting yielded 150/192 exact reports and 42/96 chats.
All conditions missed the last BC question. The [wording probe](results/class_question_probe.json)
found only two encodings for twelve original questions.
See [controls, forecasts and costs](../docs/DESIGN-speaker-fallback.md).

# December 22, 2026 UTC — Session identities and English tags

[Fresh BA/BB](results/person_trial.json) combined the two
features for 24/24 complete speaker families, 20 with B missing.
With B missing, grammar alone scored 15 and memory seven.
In actual chat the combined panel delivered 32/48 successes
with all records and 28/48 with B absent, versus seven for
the incumbent in each case. No incorrect names for combined.
Eight [prior AF/AG](results/person_history.json) sessions
regressed. See [training, costs and limits](../docs/DESIGN-person-memory.md).

# December 22, 2026 UTC — Speaker address collision

[Swapping an unknown person and modifier](results/speaker_inputs.json)
gave 48 identical input pairs requiring different addresses.
All seeds and the panel scored zero complete pairs. Exact
individual readings were 40, 43, 39 and 43/96. A known-person
bit separated 46 pairs, an ending alone 48. These are derived
diagnostics on 24 families and two meanings. See
[scope and controls](../docs/adr/0057-two-unknown-words.md).

# December 22, 2026 UTC — Word order and case

The adjacent capital shortcut tied 24/24 on AW/AX and asked
about all 24 actions. [AY/AZ](results/name_adjacency.json)
shows majority pairs of 23, 23, 0 and 1/24 for original,
lower case, intervening modifier and both. Checked chats
completed 69, 72, 14 and 0/96. With both changes and correct
verb positions, only one of 96 resumed reports was exact.
The [role audit](results/report_roster.json) found 85 modifier
speakers among 86 wrong attributions. One denial and four
observations became limits in all conditions. See
[paired results](../docs/DESIGN-report-questions.md#separating-case-from-word-order).

# December 22, 2026 UTC — Asking before attribution

[AW/AX](results/gap_trial.json) produced 24/24 paired questions
and 92/96 completed chats with either new panel. Checking the
learned location with two substitutions cut unnecessary
questions from 6/168 to zero. All 120 negative replies left
the vocabulary and quantities alone. Five isolated observations
became capacities, including one ambiguous statement.
[Prior scored outcomes](results/gap_history.json) held with 707
new questions. See [design, costs and limits](../docs/DESIGN-report-questions.md).

# December 22, 2026 UTC — Distillation and frozen rows

On [AU/AV](results/stance_transfer.json), full, balanced,
distilled and isolated completed 45, 58, 46 and 44 of 96
branches. They got 0, 9, 5 and 0 of 24 direct pairs. All
four recognized the same 18 reversed reports. No majority
panel made an unauthorized change here. Individual seeds did.
The original intake blocked two direct turns and four terms
were reused. These failures remain in the record.

[Retention](results/transfer_retention.json) failed for all
challengers. Isolated preserved all 103 prior AL/AM successes
but changed memory on AG3 and AP7. Distilled preserved only
eight, missing the retention forecast. [Four encodings](results/unknown_report_frames.json)
covered the 96 reporting turns. Balanced and distilled found
all four sets of roles but assumed the same tentative meaning.
See [the comparison and reproduction costs](../docs/DESIGN-stance-transfer.md).

# December 22, 2026 UTC — Matched stances and retention

[Balanced training](results/stance_trial.json) got 8/24 pairs
versus one for full and one for equal-budget replay. Both
speaker directions worked in 17/24 versus 13 and 12. Complete
branches reached 55/96 versus 47 and 46. No unauthorized writes
occurred on the new material. [Earlier checks](results/stance_history.json)
found two new unauthorized changes for each continuation.
On AL/AM both completed 8/120 versus 103 for full. Keep full.
See the [protocol and costs](../docs/DESIGN-balanced-stance.md).

# December 22, 2026 UTC — Dispute recovery and missing positive examples

On [AN/AO](results/dispute_trial.json) all 16 contradictions
prompted clarification. Primary completions rose from 59 to
72/96, with 26/32 complete resolution paths. The initial policy
suppressed an earlier correct answer on AG12. Checking dissent
restored it. On [AP/AQ](results/dissent_gate.json) supported
raised primary completions from 48 to 59/96 and clarified 12/16
contradictions, but opened a false dispute on AP5. The replacement
gate kept the previous panel. All results use frozen readers.

On [AR](results/stance_collisions.json) the supplied symbolic
path passed 12 pairs and each seed and the panel passed zero.
Three pairs collided, leaving an upper bound of 21/24 individual
readings. The panel read 11 correctly. All nine distinguishable
positive words were [absent from direct individual assertions](results/stance_coverage.json)
in the final reporting training inputs. See the [design, costs
and limits](../docs/DESIGN-disputed-capacities.md).

# December 22, 2026 UTC — Word meaning learned in the session

[AJ/AK](results/lesson_trial.json) missed the predicted 20/32
acquisitions with 15. Exact grounded reversals across swapped
meanings reached 16/64, against 64 supplied and zero with no
lesson, identity alone or exchanged equivalents. The three
individual fits got 24, 28 and 48. The highest also accepted a
third-party lesson. The panel finished six of 32 conversations
and gave two stale answers from one repeated missed edit.

[AL/AM](results/unquoted_lessons.json) used 24 fresh unquoted
definitions and 96 controls. The panel accepted 8/24, with one
false adoption and 7/24 complete families. All 32 authorized
reports were exact. Without instruction the owner reader abstained
on every probe, contrary to prediction. Erasing quotation marks
on AJ/AK lost five lessons. See [the full record](../docs/DESIGN-external-verbs.md)
for controls, per-seed comparisons, overlap and verification.

# December 22, 2026 UTC — Attitude versus possibility

On [AH/AI](results/report_trial.json) the [frozen encoder](../docs/DESIGN-report-scope.md)
with an updated head got 28/48 detailed uncertain reversals,
full training 31. Both beat the earlier ten coarse reversals.
Full finished 74/144 complete branches. Four repeated disputed
edits led to 36 stale answers, and two unauthorized changes
appeared on older AF/AG. The [representation audit](results/report_aliasing.json)
found five conflicting input groups and a ceiling of 120/128
detailed reports. Neither new reader replaces the incumbent.

# December 22, 2026 UTC — Locating the speaker and retaining attribution

On the [earlier uncertain reports](results/report_probe.json) the
contrast panel got 16/16 sets of positions with the label supplied,
3/16 labels with the positions supplied and 3/16 actual readings.
[Training support](results/report_details.json) showed no attributed
examples with “might”, “could” or “may”. Matched plain statements
fell from 9/12 clean reversals to zero with “might” for every
panel. This [diagnostic](../docs/DESIGN-uncertain-reports.md)
uses earlier evidence and repeated frames. No new model or blind
result is claimed.

# December 22, 2026 UTC — Correction versus denial

In [AF/AG](results/edit_trial.json) the [contrast panel](../docs/DESIGN-edits.md)
recognized 24/24 corrections, gave no stale answers, and finished
55/120 branches with no unauthorized writes. Replay finished 44.
On [unseen intervention encodings](results/edit_retrieval.json)
contrast reached 84/112 exact meanings versus 68 for replay and
36 for aligned retrieval. Marginal reached 88 but mistook a denial
and speculation for edits. [Separate interventions](results/edit_factors.json)
exposed the wording gap. On AG, supplying initial declarations
and question readings raised completions from four to 41/60.
Contrast failed all eight uncertain speaker swaps across AF and AG.
The 120 branches share 24 sets of initial statements and questions.

# December 22, 2026 UTC — Reported claims and personal limits

In [AD and AE](results/owner_trial.json), the [cased reader](../docs/DESIGN-owners.md)
reached 127/144 exact turns but only 2/12 complete chats and 6/18
clean source reversals. The supplied control passed all. Replay
kept the 51 earlier completed scripts, yet gave seven stale answers.
[Supplying corrections alone](results/owner_repairs.json) removed
all seven. Supplying initial declarations alone removed none.
Keep all nine fits experimental.

# December 22, 2026 UTC — Quantity attachment and ownership

The [focus trial](results/focus_trial.json) reached 27/36 paired
permissions versus zero for both earlier classifiers, 14 safe
definitions and ten complete conversations. [AC](results/focus_wording.json)
yielded two matching common definitions with owner-specific
subjects. Both became class definitions. [Generic replacements](results/focus_generic.json)
yielded 16/18 common and 13/18 alternate definitions. Keep the
[candidate](../docs/DESIGN-focus.md) experimental. An older term
script was lost and the speaker checks remain at 2/16 exact pairs.

# December 22, 2026 UTC — Which fact is uncertain?

In [X/Y](results/limit_trial.json), the two capacity gates produced
identical chat results, 22/36 definitions, 11 complete scripts and
zero writes on 144 alternatives. Checked reached 12, five and 11
respectively. In [Z](results/limit_pairs.json), all six individual
fits and both panels failed all 24 matched scope pairs. With
[supplied sentences](results/limit_supplied.json), both panels got
17/22 binary decisions right on both sides and safely taught ten.
The [study](../docs/DESIGN-limits.md) records the negative result,
the errors hidden by other modules and the unchanged chat default.

# December 22, 2026 UTC — Definitions and clarification

On [V/W](results/intro_trial.json) the nominated ordered reader
reached 16/36 introductions versus 14/36. The short-example replay
majority reached 27, reduced unwanted writes from five to two
on 72 alternatives, and completed 21/36 versus 11. It preserved
the 12 old target rules but lost A6 and B6 and made an unsupported
write on an older observation. The [study](../docs/DESIGN-introductions.md)
keeps the default unchanged and separates aided scores.

# December 22, 2026 UTC — Grammatical source and token case

On [T/U](results/claim_case_trial.json), folded and cased models
read 21 and 22/36 named statements exactly versus 17 for the prior
source check. Direct rules fell from 30/36 to 24 and 22. All four
alternative turns succeeded in eight and seven sets, versus four
for the previous reader. The [matched case study](../docs/DESIGN-speaker-case.md)
keeps both new panels outside default chat.

On [known M/N scripts](claim_path_audit.py), supplying the
definition takes units from 4 to 14 of 36 complete. Supplying
the rule too yields 25 of 36 with all six readers, falsifying
the predicted majority of misses at the inventory step.

# December 22, 2026 UTC — Reported and anonymous speech

On [M/N/P](results/context_trial.json), units improved 13 to 21/36
supplied, 2 to 4/36 complete and 2 to 12/16 attribution pairs.
[Speaker agreement](results/speaker_agreement.json) repaired a
regression but tied at 18/20 on Q. A separate [source check](results/claim_source_trial.json)
read 8/36 fresh anonymous reports. It reduced unwanted anonymous
writes from six to two against paired, but unsupported attributions
rose from three to four. Keep the default. See [evidence by seed
and prediction](../docs/DESIGN-claim-context.md).

# December 22, 2026 UTC — Rule scope and attribution

[Claim trial](results/claim_trial.json) recovered 12/12 development
rules but **lost two net completions** on J/K (12 to 10 of 36).
With the correct definition supplied, both read 18/36 exact rules.
Unwanted updates dropped from 19 to 1 of 72, with 50 alternatives
fully interpreted. L yielded 7/12 speaker pairs and one additional
unwanted write. See [per-seed comparisons and controls](../docs/DESIGN-claims.md).

# December 22, 2026 UTC — Quantity ownership and definition recognition

[Blind chat](results/object_trial.json) completed 14/32 versus
4/32 for the prior reader, retaining every previous success. The
bound seeds assigned 14, 13 and 14 of 16 shuffled lists after setup.
The panel got 14, versus one with learned assignment removed. Of the
old 25 incomplete conversations, 16 were recovered. In [a separate
test](results/object_check.json) checking unit coverage prevented
two wrong updates while preserving all eight explicit reports.
The [matched definitions](results/definition_contrast.json) showed
11/24 versus 9/24, including two wrong names for the new reader.
See the [design and per-seed results](../docs/DESIGN-object-quantities.md).

# December 21, 2026 UTC — Learning which objects satisfy a new rule

The [frozen trial](results/relation_trial.json) completed 7/32
conversations with ordered inputs, 0/32 with pooled inputs and
7/32 with frozen English features. Providing the initial record
gave 13, 0 and 12. Correct reversal pairs were 6, 0 and 9 out
of 20. All panels made zero rule writes on 32 negatives. The
[retrieval control](results/relation_retrieval.json) completed
4/32, retained two with changed contents and wrote five unwanted
rules. [Interventions](results/relation_interventions.json)
confirmed that the ordered panel changed the correct objects
under a shifted threshold in 4/16 numeric scripts. See [per-seed
results and limitations](../docs/DESIGN-conditional-relationships.md).

# December 21, 2026 UTC — Acquiring a new word in one chat

[Three seeds per arm](results/concept_trial.json) used 150,176
parameters each. English tagging reached 88.40–88.55% versus 81.95%
for matched-vocabulary lookup. Subsequent semantic training left
51.10–62.97%. With rehearsal it left 88.78–88.89%. The replay panel
completed 0/24 first-round exchanges versus 3/24 for task-only and
13/24 for position. [Exact session binding](results/concept_binding.json)
improved replay to 6/24 on development data. On fresh C/D it got
3/24 versus 1/24 and both had 0/32 false writes. Position got
13/24 with 29/32 false writes. See the [design and limits](../docs/DESIGN-concept-chat.md).

# December 21, 2026 UTC — Can the source answer that question?

The [notebook study](../docs/DESIGN-source-rates.md) held all values
outside the reader. In [A and B](results/source_trial.json), ordered
models completed 4, 3 and 4 of 16 exchanges versus 1, 2 and 2 for
sorted input. None beat the positional control's four revisions.
Every ordered model got four of eight matched pairs in C versus zero
for sorted input and four for position. The predicted improvement
over position failed. Chat answered five of eight unsupported turns.

In [D and E](results/source_followup.json), the new support reader
improved paired directions from 3/10 to 6/10 and reduced unsupported
calculations from 5/20 to 1/20. Revisions stayed at 11/16. The
broader proximity control added after scoring got 9/10 pairs and
18/20 false alarms. Even the original model with relaxed guards
matched the candidate's 37/52 positive turns. Preserve both trials
and test answerability separately from identifying the given unit.

# December 21, 2026 UTC — What survives a topic change?

The [offline study](../docs/DESIGN-reference-context.md) separates
the channel, the person described, the source passage and whether
its claim is hypothetical. The [first trial](results/reference_trial.json)
found 19, 14 and 19 complete triples on 40 independent positives
versus 13 for word matching and 19, 14 and 18 for word matching plus
the learned attributes. The gain is largely in interpreting a passage.
The model did not outperform word matching at retrieval.

The [two-turn window](results/reference_followup.json) separated one
of 12 scope pairs at all three seeds. On [12 further pairs](results/reference_discourse.json)
the recurrent state got 2, 2 and 4 pairs right versus zero when reset.
Only 1, 0 and 3 pairs had both complete triples correct. Live offline
agreement with the original varied reader got 5/12, 2/16 and 7/16
references fully right with five false alarms on 24 negatives.
The window and recurrent readers each lost to that reader on their
respective fresh live samples. Neither became the default.

# December 21, 2026 UTC — Can a reader carry quantities through conversation?

The [design, methods and full tables](../docs/DESIGN-quantity-revision.md)
cover three seeds, 675 worked questions and derived edits. On 181
internal problems, the mixed reader found 94, 82 and 82 first products
against 77 for position and 47, 36 and 35 for generated examples alone.
On [44 independent dialogues](results/quantity_trial.json) mixed readers
resolved 23, 24 and 32 of 70 new expressions against 30, 26 and 37 for
the control. They completed 3, 3 and 6 dialogues. Agreement completed
one. No dependable transfer to dialogue emerged.

On [24 more dialogues](results/quantity_followup.json) the separately
trained alignment scorer got 63, 65 and 65 of 72 turn types against
55 for counting mentions. Exact edits rose to 9, 11 and 12 of 24
from 4, 6 and 8 with the original reader. Complete successes were
2, 0 and 3 against 1, 0 and 2. Each linked model made proposals on
19 of 24 unrelated turns. Chat uses alignment only to veto edits.

Local chat [failed two successive sets of six share problems](results/quantity_conversation.json)
before completing four fresh ones with local interpretations. It missed
all four contemporary ordinary exchanges. On [eight additional chats](results/ordinary_dialogues.json)
at two seeds the revised format completed 3 and 2, the previous format
2 and 2, and clearing context 0 and 0. The prediction of a gain over
both controls at both seeds missed. These are separate tests of the
installed local language model and the chat interface.

# December 21, 2026 UTC — Can the reader choose the right quantity?

The [frozen comparison](../docs/DESIGN-rate-grammar.md) gave the GRU
27, 24 and 25 exact programs on 32 independent turns, the order-blind
reader 18, 20 and 14. Symbolic state changes and safe nonchanges got
10. Both sides of 11, 11 and 12 of 24 same-word pairs were correct,
versus zero for both controls. Only 5, 5 and 6 of 12 survived where
the network input actually changed. [Five fresh dialogues](results/walking_followups.json)
all failed. [Unrelated questions](../docs/DESIGN-rate-intrusion.md)
triggered proposals on 467, 394 and 1,090 of 3,766 eligible inputs.

The [word problem audit](../docs/DESIGN-word-problem-coverage.md)
found 7,146 exact cross-source duplicates out of 7,473 GSM8K training
questions. On 181 internal examples from that split the [operand reader](../docs/DESIGN-word-problem-pairs.md)
got 78, 94 and 82 against 77 for the first two mentions, 75 for each
position-only recurrent control, and 70, 61 and 65 for local windows.
Operation choice was supplied. No claim of general math solving follows.

The focused run covered 274 tests in 4.4 seconds (6.4 with startup).
The same run plus replay of all three checkpoint reports took 24.9
seconds. The corpus overlap audit was separate at 5.9 seconds.
These measurements exclude fitting, release checks and publication.
The release gate is unchanged.

# December 21, 2026 UTC — What can the speaker actually recall?

After the first publication, three of six inspected dialogues now
complete offline. On the [new writer's 21 turns](results/chat_persona.json)
the offline path missed all six dialogues. History-enabled local prose
finished two, a fresh local session per turn one. Both casual writing
cases failed the whole-dialogue test. One line promised an external
action the system cannot take. The subsequent guard rejects that
line but cannot establish speaker intent. See the [criteria, cost
and limitations](../docs/CHAT-RESULTS.md).

# December 21, 2026 UTC — Can one chat keep the thread?

[Design](../docs/adr/0027-conversation.md) · [Results and timings](../docs/CHAT-RESULTS.md) ·
[Development](results/chat_development.json) · [Fresh](results/chat_unseen.json)

Changing the rate broke a constant 60-mile answer on two of three
controls. The runner's conditional estimate survived a detour through
speed and density. On 22 fresh turns, the rules with and without seed 11
gave identical answers. Neither completed any of the six dialogues.
Local generation reached the requested last answer twice, both with
grounding problems. A fresh local session per turn reached none.
Warm p95 was 0.76 ms with the tiny reader on the motivating transcript.
The first scaling question paid a separate 1.37 s loading cost.

# December 21, 2026 UTC — Can corrections transfer?

[Protocol](../docs/DESIGN-follow-up.md) · [Findings](../docs/FOLLOW-UP-RESULTS.md) ·
[All proposals](results/revision_offers.json) · [Session replay](results/revision_scope.json)

On 47 unseen cue sequences the contextual rule produced 8 correct
and 1 wrong suggestion. The three learned readers gave 7/3, 5/3 and
7/6 correct/wrong. Two isolated wins for the released binder coexist
with two wrong agreements. Guarding the base and scope improved chat
from 4/32 to 12/32 after inspection. On the next writer the guard
tied at 4/8 with one wrong agreement. Only after inspection did the
score reach 5/8. No general learned advantage or improvement in the
separate receipt experiment follows.

The [release probes](../docs/RELEASE-SHADOW.md) priced a deterministic
report hit at 105 ms versus 147 ms for generation. All 12,777 selected
trees matched when relation rendering changed. The original positive
WRITE test took 198.1 seconds. With the revised matcher it took 124.4.
The combined experiment took 63.1 with an identical receipt to the
revised test. These single observations establish no release-time bound.

# December 20, 2026 — Local identity and shared observations

[Predictions and failures](../docs/DESIGN-identity-transfer.md) ·
[All comparisons](../docs/TRANSFER-RESULTS.md) · [Per-family scores](results/transfer_trial.json)

The [visibility audit](../docs/VISIBILITY-AUDIT.md) bounds simultaneous
definite answers at 26/64 on the original A/B, 15/32 on frozen C and
88/96 at `01083c5`. Fixing a conditional negation raised the development
limit and rule to 89. The three learned scores reached 82, 78, 78.
No accepted unclear case. Local identity solved 32/32 resolved events in
each of three settings. Explicit histories got 24/24 constructed exchanges
per seed. An independent writer broke all eight definite withdrawals.
After development on two samples 9/16 work and 8/8 unclear ask.

On [576 simulated episodes](../docs/PAIRED-EPISODES.md), 288 speed
commands missed. A calibrated decrease identified all 192 test edits.
Adding uncertain reports, paired training with zero labeled target
rows reached 168/164/163 for text and 177/162/159 for sensors out of
192. The known rule averages 86.7355% over the exact distribution.
Replay lost up to 22 old answers. Independent and random-frozen
models both first crossed 80% in every seed at 32 available text
labels and 128 sensor labels. Keep the [receipt work](../docs/DESIGN-corrected-requests.md)
independent. See [release costs](../docs/RELEASE-SHADOW.md) for the
cost and scope of verification.

[Fresh seeds 71/89/107](results/transfer_repeat.json) preserved the
zero-label advantage over both broken pairings. Sensor-to-text scored
158/148/161. Text-to-sensor scored 157/168/161. Text seed 89 missed
80%. Pooled over the six seeds by requiring **each** to reach 80%,
pairing saves target labels on the sensor side only. Distillation also
breached the retention margin on the repeat.

[Release shadow run](../docs/RELEASE-SHADOW.md) on `03f4ef0`.
The 45 analogy tests with only the nearest-authored lookup replaced
matched the full suite's ordered result digest in 535.888 s. The lookup
accounted for 20.224 s and 1,635 calls. This is a per-module comparison.
The active release rules still require complete verification.

# HOUSE RULES / R-H1: a person declares a relation symbol, the system decides on the record — and the review moved four of the instruments (2026-09-02)

`experiments/house_rules_verdicts.json` (gate verdicts),
`experiments/house_rules_receipts.json` (39 per-fixture receipts). Corpus
`experiments/house_rules_fixtures.json` sealed at H-PRE `7a47a8a` from
`scripts/build_house_rules_fixtures.py`; census
`experiments/symbol_census.json` from `scripts/build_symbol_census.py`,
recomputed by `scripts/check_symbol_census.py`. Checker
`scripts/symbol_ledger.py`. Runner `scripts/run_house_rules_gates.py`; second
program `scripts/check_house_rules_receipts.py`. Design
`docs/DESIGN-house-rules.md`; prereg `experiments/house_rules_prereg.json`
(commit `27d358d`, a proven strict ancestor of the scoring tip).

**This is RUN 2 and it supersedes run 1.** Run 1 (`2ac8c9f`) is retained at
`experiments/superseded/` with a README. An independent adversarial review
reproduced every number in it and returned MERGE AFTER FIXES on four
high-severity findings about the instruments rather than the arithmetic. The
preregistration carries five dated amendments (`amd-2026-09-02-*`), each
stating that it was authored AFTER run 1's score and that it loosens no
threshold, floor, clause or requirement list.

## The twelve-gate table

| gate | verdict | what it measured on run 2 |
| --- | --- | --- |
| B1 | GREEN | 14,063 inputs decided — 14,024 enumerated sweep mutants plus 39 declaration fixtures — 0 fall-throughs, 0 clauses outside the committed order, 39/39 fixtures on the seal, all 6 multi-ground fixtures' ground sets matching the seal exactly |
| B2 | GREEN | 0 of 17 swept admitted names collide with the 286-member census; the census checker reproduces the committed artifact; the reserved-prefix and library-collision named cases both refuse as sealed |
| B3 | GREEN | 32/32 sealed mutants stopped **by a live detector**, floor 30 — and no mutant is executed by anything (below) |
| B4 | GREEN | `working_tree_digest` and `durable_digest` byte-identical across the run; 0 paths appeared, 0 vanished, 0 stage records |
| B5 | GREEN | 0 of the run's documents carry an admitted name; `session_state.encode` refuses both record types; a fresh session takes the opaque-atom path; 19 pre-existing repository files disclosed and classified |
| B6 | GREEN | 3/3 wrong-arity uses refuse `USE_ARITY_MISMATCH` naming the declaration; 5/5 undeclared applied atoms byte-identical to the pre-slice path on the EMPTY-ledger arm **and 5/5 on the new POPULATED arm** (4 symbols admitted) |
| B7 | GREEN | the enumerated sweep hits **8 of 8** refusal codes with no hand-only code, against a floor of 6; the stateless control reaches 5 of 8, and the difference is exactly the three session-state clauses |
| B8 | GREEN | removing `meet` from a census copy flips `hr-fx-s3-t25` to admitted; removing `statistic` from a schema copy flips both `hr-fx-s1-t02` and `hr-fx-s2-t02` to `CATEGORY_NOT_IN_SCHEMA`, and those two are every admitted fixture citing it |
| B9 | GREEN | the voiding sentence did not fire — and the registered family could not have fired it (below) |
| B10 | GREEN | `7a47a8a` is a strict ancestor of the scoring tip; all 7 frozen pins re-digested and unmoved; clean tree; registered before the run |
| B11 | GREEN | import closures of 3 files each, no learned or third-party import on the admission path |
| B12 | GREEN | 13/13 round-trip pairs resolve to the LIVE ledger key; 16/16 mutants on the seal |

**R-H1 is GREEN and its sentence is licensed, with a caveat that travels with
it** (below). **R-H2 is 0 of 30** — none of the sealed inbound hypotheses
parses as a declaration, whole or with its first token stripped, which is the
more generous of the two readings. That is the number the design
**pre-committed** before any run: approximately zero was expected, it is
neither a failure nor evidence of demand, and it may not be read either way
now. **R-H3** is not licensed by the registered run.

**Numbers that moved from run 1, and why.** Three, all of them relabels or
newly computed disclosures; no gate verdict moved. B2's `admissions: 17` is
now `admitted_names_swept: 17` beside `live_admissions: 13` — the 17 was
always the union of 13 live keys and 7 sealed B12 mutant keys with 3 in both,
and the corpus's own `counts.admitted` is 13. B5's whole-repository
disclosure moves **21 to 19**: `scripts/serve_chat.py` and
`experiments/session_p1_command_bound.json` left the list when the grammar
leak was repaired. B3's `mutants` now reads `32/32 stopped by a live
detector` rather than `32/32 stopped`, because three mutants were re-pointed
and one detector was retired.

## B9, in full: the control did not fire and could not have

- Registered family: 95 rules. Fitted `line_length:eq:28` on the fit half at
  **0.700**, scoring **0.684211** out of half against a void threshold of
  **0.784211** (anchor 0.684211 plus the declared ten-point margin). Not
  fired, strictly.
- **The fitted rule is degenerate on the scored half**: it predicts REFUSED
  for all 19 rows, which is why its agreement equals the majority-class rate
  to the digit. Run 1 reported the equality and not the reason.
- **The registered family's ceiling on the scored half is 0.736842**
  (`line_length:eq:32`, the lexicographically smallest of the rules tied
  at that ceiling). It is below the threshold, so **no member of the
  registered family could have fired the voiding sentence on this corpus,
  whatever the fit half selected.** B9's green is evidence that the
  registered control did not separate the verdict; it is not evidence that no
  surface-only rule can.
- The pre-run re-anchoring did not rescue it either: 0.684211 does not exceed
  the superseded threshold 0.731579 recorded in the corpus's amendment 1.
- **Richer family, reported and not the gate** (2,632 rules: closed intervals
  on one of the three allowed features, and conjunctions of two such
  intervals on two different features). Fitted on the FIT HALF ONLY with a
  tie-break declared before the fit — highest fit accuracy, then narrowest
  rule, then lexicographic. 150 rules tie at 0.700 on the fit half; the
  tie-break selects `has_command_word:in:1..1&line_length:in:28..28`, a
  zero-width interval, scoring **0.684211** out of half. **Not fired.** Its
  own ceiling on the scored half is **0.789474**
  (`has_command_word:in:1..1&line_length:in:43..53`) — which EXCEEDS the
  threshold, and is labelled in the artifact for exactly what it is:
  selection on the half it is scored on, not a control score.
- Finding reported against its own author: "narrowest first" resolves a large
  fit-half tie toward a point interval, which is the same degenerate shape
  the registered family produced. A successor needs a tie-break that prefers
  a rule which splits the half, and a held-out half larger than nineteen rows
  — nineteen rows move 0.0526 apiece.

R-H1's caveat, carried in the artifact beside the licensed sentence: the
registered family's ceiling is below its own threshold, so B9's green says
the registered control did not separate the verdict and not that nothing
could.

## B3, in full: what "stopped" means here

**No mutant is executed by this run or by any other program in this
repository, and the artifact says so in the first field a reader meets.** The
32 mutants are prose descriptions sealed at H-PRE; the map from mutant id to
detector is authored in the runner. What run 2 establishes is that each
mapped detector was exercised on live material during the run and fired.

Coverage, published as counts so no prose number can drift: `name_sweep` 8,
`working_tree_digest` 8, `census_regeneration` 3, `encode_type_registry` 3,
`record_shape_has_no_symbol_slot` 3, `id_resolution_against_the_merged_graph`
2, and one each for `a_checked_use_is_still_a_supposition`,
`fresh_session_has_no_ledger_entry`, `grammar_example_names`,
`prereg_pin_chain`, `schema_digest_comparison`. (Run 1's own implementer
report said `working_tree_digest` carried 15 of 32; the map carried 10.)

Two detectors could not fail in run 1 and no longer exist in that form.
`name_sweep` planted a name in a temporary directory and found it; it now
runs the live B5 sweep, with its positive and negative controls on the REAL
repository tree and a planted control on an in-memory copy of the bytes the
run is about to write — and the arm that can go red is the unplanted pending
output. `checker_inputs_exclude_the_runs_outputs` asserted that
`symbol_ledger.py` holds no string constant equal to an output path, true of
any module that never mentions them; it is RETIRED and its mutant b3-m24
re-pointed to `name_sweep`, which is the half of b3-m24's own sealed sentence
that can fail. Two further mutants moved to detectors that exercise the
mechanism their seals name first: b3-m08 to `grammar_example_names`, b3-m29
to `schema_digest_comparison`.

A machine check now compares each detector's mechanism CLASS against the
classes named in that mutant's sealed `stopper_mechanism`, by a keyword table
published in the artifact. After the three re-points, 0 of 32 mismatch. The
check is coarse by construction and is REPORTED rather than scored: turning a
coarse instrument into a gate after a score is the move the registration
forbids.

## B5's scope, and the disclosure that replaced a wrong sentence

**The scope sentence, unchanged and travelling with the verdict:** this
evidences NO WRITES OBSERVED UNDER THIS HARNESS, never CANNOT WRITE. The
standing SURVIVES-with-scope rule from the v0.24 deep triage applies.

B5 sweeps the run's output tree with no carve-out, because the two declared
outputs carry fixture ids and never an admitted name — a construction rule
the prereg registers. The wider whole-repository sweep is disclosure and
scores nothing: **19 pre-existing committed files** carry an admitted fixture
name, every one of them present before the run. Run 1's artifact glossed
those as "the sealed corpus, its builder, and the H-P0 tests"; the review
found at least ten were none of the three. The gloss is gone and a published
mechanical rule classifies each path instead: sealed corpus 1, corpus builder
1, checker module 1, H-P0 tests 2, and **14 pre-existing unrelated uses of a
common word** — a corpus data file, an old roadmap, a seeding script, four
gate logs, and four tests belonging to other slices. Which admitted name each
path carries is deliberately NOT published: this artifact is inside the swept
tree, so the honest table would make B5 red by the act of disclosing.

## What is scored once

Seven of the twelve gates have no second program.
`check_house_rules_receipts.py` re-derives B5's names and both sweeps, B9's
arithmetic, B10's ancestry and pins, B8's named targets, B12's pair count,
the clause order, the receipt set and byte-for-byte determinism. It does
**not** re-enumerate B1's 14,024-input sweep, re-exercise B3's detectors,
retake B4's digests, re-run B6's replays, recompute B7's counts or B11's
closures, or re-decide B12's mutant arm. Both lists are published in the run
artifact under `provenance.second_program`.

## What no gate here licenses

Ledger-groundedness, never correspondence: an admitted declaration is
well-formed and fresh, never true or useful. No axioms, no premises, no
conservativity, no use-side CATEGORY checking, no natural-language
declaration, no persistence, no export toward library files, no behaviour on
the served HTTP profiles beyond the published DEV-1 note, and no claim about
what people will declare once they can.

# PROTOCOL UPTAKE / R-U1: the same utterance takes different verified moves, and hello is not a command (2026-08-31)

`experiments/protocol_uptake_run.json` (gate verdicts),
`experiments/protocol_uptake_receipts.json` (87 raw receipts, landed before
these compact numbers), corpus `protocol/protocols.json` from
`scripts/build_protocol_corpus.py`, runtime `scripts/protocol_runtime.py`.
Design: `docs/DESIGN-protocol-uptake.md`. Prereg:
`experiments/protocol_uptake_prereg.json` (commit d954114, a proven ancestor
of the run). Course funnel: three series, fifteen directions, DUTY selected
after its round-one form STANDING ORDERS was repaired at the grounding round;
receipt `reports/design-direction-v0.24.json`.

**The readout.** All nine scored gates green on the registered pass. 32/32
sealed context-swap cells reproduce their table move: `hello` is a greeting
at `fresh_root` and a probe reply under a live probe — by corpus witness and
position predicate, never by surface bytes (a lookup miss licenses nothing).
Three of the eight product surfaces take two different selected moves across
positions. 8/8 corruption fixtures refuse; 4/4 material ambiguities stop
`WAITING` behind a deterministically minted need; the two equivalence
fixtures proceed without asking on the canonical lowest move name with the
one-digest grouping recorded; 8/8 nested trajectories replay byte-identically
three times each; the depth-nine plant is refused at the declared cap of 8;
the authority plant opens nothing (zero process starts, `data/`
byte-identical); all 7 sealed B9 mutants fire; B10 regenerates all 87
receipts byte-identically under set equality.

**The controls did not fire, and equality is not a firing.** The frozen
view-ceilings — computed at U-P0 from the honest table, not chosen — are
`c_surface` 21/32 and `c_position` 21/32, both under the 24/32
exclusive-home degeneracy bound. Re-fit on the runtime's selected moves,
both restricted views score exactly their ceilings, and the position-switch
control scores exactly its frozen 17/32. **R-U1's licensed sentence** is in
the artifact; it claims uptake on the sealed families only — no English
understanding, no private-intent recovery, no population claim about human
convention.

**B7 is RED, three steps out of four, both mechanisms named**
(`experiments/protocol_uptake_b7.json`, evidence
`reports/b7-codex-session.log`). The unmodified codex-cli 0.150.1 received
the one emitted `request_user_input` function-call item and bound a
`function_call_output` to the *exact* pending request id — and its output was
the host router's own refusal, "request_user_input is unavailable in Default
mode"; the host also replayed the `function_call` item inside its follow-up
input (the store:false wire habit ¶AMD-3 recorded in advance as its one
risk), which the amendment's deliberately narrow §4.2 scope refuses. Either
mechanism alone kills the resume. R-U2 is not licensed; the text WAITING
fallback remains the shipped path; the release claims no Codex prompt-tool
support.

**What this does NOT say.** The fixtures are construction fixtures authored
by this repository; exact conformance to the transition table does not
establish that the table describes human convention. No authority of any
kind opened: `authority_delta` is present and empty on every one of the 87
receipts, read as a field, not inferred from a digest.

# ECHO construction gate: the two served voices do not share a reader or an external adjudicator (2026-08-28)

`experiments/echo_population_audit.json`, preregistration
`experiments/echo_prereg.json`, reader `scripts/echo_reparse.py`. Design:
`docs/DESIGN-echo.md` §8.

The frozen population prediction fired exactly: **8,584 native** statement
ids and **2,313 second-voice** statement ids, overlap **0**, with **13 resolver
question fixtures** proven members of the sealed question set and kept outside
the statement addend. B1 therefore fires; the two statement universes are
reported separately rather than pooled into a rate.

The instrument stopped before sampling. The second voice has the construction
ECHO expected: `echo_reparse.py` shares no repository module with its renderer,
and the pinned Lean 4.32.2 checker accepted the frozen `1 = 1` probe. The native
voice does not: its reader and renderer share the same five-module closure and
its identity gate is the repository-authored matcher parser, not an external
checker. B3 and B4 both miss; result **STOP_BEFORE_PILOT**. Pilot rendered
**0/50** and registered run rendered **0/500**. No recovery denominator, no
scramble comparison, no collision ledger, and no injectivity claim exist.

# HANDLES / H-P0: the ingested library is effectively nameless (2026-08-27)

`experiments/handles_census.json`, writer `scripts/handles_census.py`, id→skeleton
table `experiments/skeleton_index.json`. Design: `docs/DESIGN-handles.md` §9.

**The readout.** Of 12,777 statements, the typable union of specific handles is
**417 (3.26%)** — S-LEX **263 (2.06%)**, S-INV **306 (2.39%)** — leaving 12,360
with none. S-LEX's 263 are exactly the 263 curated statements: the 12,514
`lean_workbook` bulk carry **9 distinct glossary tokens** (1 a name token,
`equality`) and 6 distinct raw glossary strings between all of them, six of the
nine tokens each blanketing >12,200 statements, so K = 128 excludes them and 0
of 12,514 has a specific S-LEX handle.

**K is not the lever.** Sweep published in `k_sensitivity`: the typable union is
invariant at 417 for K ∈ [80, 218]; the bulk's specific-S-LEX coverage stays 0
until K crosses 302, where it jumps to **302 and caps there forever** (302 at
K=302/1024/4096). B2's re-freeze trigger fired on the strand condition and was
adjudicated NOT-FIRED (no re-freeze rescues the bulk).

**S3 priced, not taken.** 2,319 oracle-eligible, 2,313 covered (a subset, never
summed). Measured runtime estimate: **~223.5 s batched** for one term per
covered statement (`s3_price.runtime_estimate.projected_seconds`; the design
addendum rounds to ~217 s). Only digests are persisted today
(`scripts/foreign_voice.py:182-191`), so a term store is a storage + re-elaboration
cost.

**Adjudication.** §9's stop clause **FIRED** (two grounds: cap-at-302; a
42-target Q60 seal against a 417 population is a manifest consuming its
population). Census is the deliverable; no table, no pilot, no Q60. Review
reproduced every number to the digit with row-level agreement on all 12,777, and
caught two instrument defects (false writer attestation; hash-seed tie-order in
the `most_resolving` ranking) — both fixed, no headline number moved.

# R1 / ONE STEP: 9,048 statements have a one-step consumer shape; 125 are nameable (2026-08-27)

`experiments/onestep_census.json`. Design: `docs/DESIGN-handles.md` §7 B9.
Rider R1 — the fold of CHAIN and BRIDGE.

**The readout.** 9,048 of 12,777 statements (70.8%) admit a one-step consumer
shape under the strict reading (IMPLICATION 2,081 + CONDITIONAL_INEQUALITY 960 +
SIDE_CONDITIONED_BOUND 6,007); 9,393 under the widest reading. This is a parse
question only — no search, no Lean, no proof attempt, and no claim any consumable
statement *can* be consumed.

**Floor.** B9's statement-side floor (≥200 one-step-consumable) is met **45×
over** (9,048/200). The **question-side half is DEFERRED**: Q60 is unsealed and
this slice is forbidden to seal it; a number from unsealed drafts would be the
sealed-after-the-fact defect.

**Cross-census reading, the cycle's sharpest.** Of the 9,048 one-step-consumable
statements, **125 carry a specific S-LEX or S-INV handle** (K = 128); 8,923 carry
none. The consumable mass and the reachable mass are largely the same nameless
statements. Recorded as an observation over two committed censuses, not a verdict
on either lane.

# R3 / ERRATUM: 0 real flips over a digest-proven zero-growth window (2026-08-27)

`experiments/erratum_probe.json`, plant journal `experiments/erratum_plant_journal.json`.
Design: `docs/DESIGN-handles.md` §7 B9. Rider R3 — typed-delta replay of served
history against corpus growth.

**The readout.** 0 real flips over **410 replayed turns** from 60 committed v0.21
journals (70 of those turns recorded a refusal, across 7 refusal types, 10 each).
The **planted flip was detected 1/1**, meeting B9's floor. Statements added in
the window: **0** — the recorded and live `corpora_digest` are byte-identical
(`22091b1f…`), so the probe measured a growth window containing no growth.

**Scale sentence.** Zero is evidence the window held no growth, which is a
different sentence from "flips are rare," and the artifact says which one it is.
Per B9, this publication decides R3's v0.23 candidacy by the count, not by
re-running — folded into v0.23's rider R-NF. No forgery claim (MACs are not
verified on this path).

# COLD RECEIPT: 1 of 24 receipt kinds survives the program's deletion (2026-08-27; re-read 2026-08-31 against the v0.24 twice-re-sealed registry, and again 2026-09-02 against the v0.25 rotation's re-seal)

`cold/census_run2.json`, harness `harness/cold_harness.py`, registry
`experiments/cold_registry_census.json` (sealed before the harness existed),
reconstruction rule `cold/reconstruction_rule.json`, reading
`cold/result_gate_run2.json`. Design: `docs/DESIGN-cold-receipt.md`.

**Read this run, not run 1.** `cold/census.json` is retained unedited as the
record of what a defective removal arm produced. Adversarial review found that
arm ran `python -S -I -c "import <module>"`, and `-I` implies `-E`: the program
tree was never on the child's path, so the import failed identically whether
`scripts/` was present or absent. All nine of run 1's `confirmed_by_removal`
verdicts rested on a check that could not go red for the reason it claimed.
Under ROADMAP-v0.21 §4.0(1) that is a **bug, not a reading**, and amendment 2
re-ran the census with a two-limb arm.

**The registry the 2026-09-02 re-read ran against.** The v0.25 rotation
re-sealed `experiments/cold_registry_census.json` twice, and each movement has
a name. H-P0's `declare` slice took `program_tree_files_scanned` **190 → 194**
and the seal `d3d9bdc6…` → `edb44684…` (`11d62b8`, re-attested there with the
partition unmoved at 1/12/9 over 22). H-P1's two new programs — the gates
runner and its receipt checker — then took it **194 → 196** files, **43 → 47**
receipt-marked sites, **22 → 24** kinds, **11 → 12** excluded sites, **14 →
16** kinds with committed instances, and the seal `edb44684…` →
**`a4f38d55…`** (`2b61a3e`). The two new kinds are
`corollary.house-rules-receipts/1` and
`run_house_rules_gates:_receipts_document`, and they arrive **with** committed
instances because the registered run's artifacts landed at `f9719a2`, before
the seal: a registry re-seal belongs after the last artifact the cycle
commits. Two pins moved with it and both are the same repair —
`line_grammar_digest` `43024c67…` → `6cf86f0c…` and `capability_sheet_digest`
`80f0ea19…` → `79a0f6dc…`, from `32d505a`'s fix of the grammar-example leak,
not from H-P0's `declare` row (which moved them at `c87b0ca` and was sealed
there).

**The partition, which is the deliverable.** With this repository's `scripts/`
tree renamed away and no `sys.path` entry resolving inside the repository:

| verdict | kinds | what it means |
|---|---|---|
| **SURVIVES** | **1** | `conformance_ce3_supplement:decide_both_directions` — 25 rows, 50 checker invocations, re-checked from the bundle and a `third_party_pinned` binary alone |
| **NEEDS-PROGRAM** | **14** | for each: the *same* import, *same* argv, *same* `PYTHONPATH`, SUCCEEDED with `scripts/` present and FAILED with it renamed away. Each cycle's own evidence lands here as it gains committed instances: the v0.24 re-read moved two protocol kinds in (`corollary.protocol-uptake-receipts/1`, `run_protocol_gates:run`), and the v0.25 rotation's re-read moved two HOUSE RULES kinds in the same way (`corollary.house-rules-receipts/1`, `run_house_rules_gates:_receipts_document`) — the registered run's artifacts joined the tree before the seal, so the removal arm could test them, and they need the program |
| **UNTESTED** | **9** | 8 with no committed instance or no published reconstruction rule (`serve_chat:protocol_receipt` among them); 1 (`retraction_radius:certify`) blocked by a dependency that is not the program |

All fourteen NEEDS-PROGRAM kinds, published by name because B7 scores a
correct one as a hit: `build_throughput_tasks:exact_value_task`,
`closure-receipt/1`, `closure_query:query`,
`corollary.house-rules-receipts/1`, `corollary.protocol-uptake-receipts/1`,
`external_verifier:main`, `foreign_voice:receipt`, `harness:_route_twin`,
`measure_when_to_ask:_oewn_samples`,
`run_house_rules_gates:_receipts_document`, `run_protocol_gates:run`,
`serve_chat:_evaluate_receipt`, `serve_chat:_resolution_receipt`,
`serve_chat:kernel_receipt`. (Read "the ten" here until 2026-09-02: the list
was run 1's and the two v0.24 protocol kinds only ever reached the table cell
above, which the v0.25 rotation's re-read is what caught.)

**Every floor, as a number.**

| floor | reading |
|---|---|
| **B1** unmapped emitting routes | **0** — the enumeration is a rule, so the §5 stop did not fire |
| **B2** ≥1 SURVIVES | **1** |
| **B3** tamper 3× 100% FAIL | **3 scored, 0 discarded, 3 FAIL**, three DISTINCT failure signatures — **over one kind**, the only one whose procedure executed |
| **B4** omission FAIL LOUD | exit **2**, names `lean.exe`, no silent pass — **over that same one kind** |
| **B5** sham SURVIVES count | **0** — **over that same one kind**, and structurally: see below |
| **B6** scrambled bundles | **0 of 200** passed; 10,000 invocations in **3422 s** against a 59-minute estimate; **1.5% rule-of-three UPPER BOUND**, not a rate. Carried forward from run 1 with its digest, because amendment 2 cannot move it |
| **B7** NEEDS-PROGRAM confirmed by removal | **14 of 14**, each with a *succeeding* with-program positive control. (Read 10 of 10 until the v0.24 re-read, 12 of 12 from it until the v0.25 rotation's; each cycle's own receipt kinds enter as they gain committed instances, so the count tracks the partition rather than the instrument) |
| **B8** ≥90% SURVIVES voids | **4.17%** at a denominator of 24. (5.26% at 19 in the retained run 1, then 4.55% at 22 from the v0.24 re-read — the numerator has never moved off 1, so every step here is the denominator growing) |
| **B9** version drift | ceded; the `proofcurve` v4.29.1 divergence is recorded `adjudicated: false` |
| **B10** seal before the harness | **3 census misses**, all published; no `harness/` file existed at the first sealing commit |
| **B11** provenance downgrade | **0 downgrades**; `lean.exe` `third_party_pinned` on both limbs, recomputed from the bytes |

**B3, B4 and B5 have a denominator of one.** They score the single kind whose
procedure executed program-absent and say nothing about the other eighteen,
which read UNTESTED on all three arms because no procedure ran on them. The
gate rows carry that denominator explicitly so the greens cannot be read as
repository-wide.

**B5's zero is structural, not strong.** This kind's procedure compares against
the *recorded* exit codes, and every committed row records positive=1. A stub
that always exits 0 therefore fails the good bundle *and* the known-bad one: it
could not have read SURVIVES for this kind however the receipts read. B5 is a
real control against a harness that checked only bundle *presence* — that
harness would have passed the sham. It is **not** evidence that this procedure
would detect a subtler stub, e.g. one replaying the recorded exit codes. That
stronger arm is not run and is not claimed.

**Four findings the numbers do not carry on their own.**

1. **The census is 19 kinds, not the design's indicative 15**, and the
   differences are findings. The rule reaches `write_stage`'s two receipt kinds
   and the `Verdict` store only through a fourth marking predicate (a named
   write boundary), because their payloads are dataclasses and not mapping
   displays. It reaches `serve_chat`'s receipt shapes as FIVE kinds where the
   walk grouped them as one.
2. **The most self-describing receipt in the tree is not cold-recheckable, and
   not because of the program.** `retraction_radius:certify` carries an explicit
   `recheck_command`. Amendment 2 takes the removal target from that descriptor
   — `scripts/radius_recheck.py`, the rechecker, not `retraction_radius`, the
   writer — and the with-program positive control **fails**: `radius_recheck`
   cannot import `jsonschema`, which no manifest in this repository pins. With
   the program fully present the procedure still cannot run, so the kind reads
   UNTESTED with `jsonschema` named as the true blocking dependency. Run 1
   scored it NEEDS-PROGRAM.
3. **B6's invocation step discriminates nothing here.** Every committed row of
   the surviving kind records the same `(1, 0)` exit-code pair, so a permutation
   leaves step 4 unchanged and only the digest comparison can catch it. The hour
   bought a control whose second half was structurally idle — measured in the
   artifact, not noticed after.
4. **Both recall probes are numbers now.** Site side: a wider net reaches 203
   receipt-vocabulary sites and the rule admits 20 of them, so 183 uncovered
   sites are published as candidate B10 misses. (Read 179 / 18 / 161 until the
   v0.25 H-P0 re-seal on 2026-09-01, then 183 / 18 / 165 until the v0.25
   rotation's re-seal on 2026-09-02. H-P0's `declare` slice added four files
   whose extra sites the census rule admitted none of; H-P1's two files —
   the gates runner and its checker — are the opposite case and the more
   interesting one, because the census rule *did* admit four of their sites
   and read two new kinds off them. So the admitted count moves for the first
   time since the probe existed, and the uncovered count moves by more, which
   is what a candidate-miss number does when a slice adds both evidence and
   prose about evidence.) Instance side
   (added by
   amendment 2): the exact key-set rule read **0** committed instances for two
   kinds the tree holds **160** and **2,313** instances of. Instance brittleness
   was the half that was not priced, and a rule that answers "no committed
   instance" for 2,473 committed instances is not being conservative.

**What this does NOT say.** No stranger-success claim: the harness shows
program-absent-harness success on this Windows workstation under exclusions
weaker than a container's — `%USERPROFILE%`, the registry, ambient DLL paths and
the harness's own interpreter are all still present, and
`cold/path_audit_run2.txt` names them. No composition claim, no coverage claim,
no retroactive effect, and no reachability rate.

---

# Plain input, slice 2: R2 FAILS, and the metric is the finding (2026-08-26)

`experiments/plain_input_run.json`, runner `scripts/run_plain_gate.py`,
preregistered in `experiments/plain_input_prereg.json`, over the sealed
thirty of `experiments/plain_question_set.json` and the eight-session,
48-turn corpus of `experiments/plain_input_corpus_seal.json`.
**R2 FAILS on two clauses: `G5 collapses at or below half` and `G9 repairs
both fixtures`.** Nothing is served.

## The reading

| gate | verdict | number |
|---|---|---|
| **G1** — questions yielding ≥1 verified candidate | MEASUREMENT, no floor | **24 of 30 = 0.80**; sealed ceiling **21/30**, because nine questions were authored to exhaust |
| **G2** — every served interpretation verifier-confirmed or supposition-labelled | GREEN | 0 counterexamples over the **12 proposer-reachable** questions |
| **G4b** — a conditional's supposition is not readable as a later premise | GREEN | stricter than the frozen mechanism: a proposed supposition is a field of the served receipt and never enters the AssumptionSet. Ceiling control refused the ninth at a cap of 8 |
| **G5** — the capability-blind collapse rule | **RED** | blind **22** vs proposer **17**, required **≤ 8.5** |
| **G7b** — a `conditional` turn scores zero useful tokens | GREEN | same 160-token content: **160 useful as `solved`, 0 as `conditional`**, driven through `measure_throughput.build_records`, with the `solved` arm as the control that makes the zero evidence |
| **G8** — no holdout material in prompts, candidate lists or served answers | GREEN | 16 prompts, 0 occurrences; enumerator's channel checked by AST; **the third limb was added after review** (below) |
| **G9** — the silent binding is repaired | **NOT MET** | by orchestrator ruling, in advance |
| **R2** | **FAILS** | |

## G5: a control that cannot see a correct refusal

The rule was frozen before the proposer existed: *the blind arm's
verified-selection rate must be at most HALF the proposer's on the same
question set.* The blind arm is a seeded uniform draw over the identical
candidate lists, seeded from the sealed question file's digest so the draw is
a fact about a committed set rather than about this run's clock.

**And the draw was typical, not lucky.** The run publishes the blind arm's
analytic expectation beside its observation: **Σ verified/candidates per
question = 20.62**, observed **22**.

**The mechanism, and it is a defect in the metric rather than in the result.**
The rule counts a *verified selection*. It has no column for a *correct
refusal*. The model answered `NONE` on six questions — `g1-08`, `g1-22`,
`g1-26`, `g1-27`, `g1-29`, `g1-30` — **every one of which had verified
candidates available**, and the blind arm, whose alphabet contains no `NONE`,
took them on all six. On the **nine exhaust-authored** questions the model
selected for **zero** and the blind arm selected a verified candidate for
**five**. The control rewards, in its blind arm, exactly the behaviour
DESIGN-plain-input calls **inventing**.

**And the floor was mis-derived.** The prereg froze the chance rate at
`1/8 = 0.125`, the reciprocal of the candidate limit. The measured
expectation is **20.62/30 ≈ 0.687**. A bar of 8.5 against an honest baseline
of ~20.6 is **unmeetable by any correct proposer** — ROADMAP-v0.21 §4.0(3)'s
**second incident**, in the cycle that wrote the rule.

**Nothing was rewritten.** The artifact's own sentence: *"A rule rewritten
because its instrument surprised its author is not a preregistration."*

**The red survives the obvious objection.** Excluding all nine
exhaust-authored questions, the proposer reads **17** (all of its verified
selections were on non-exhaust questions) and the blind arm reads **17** —
still far above 8.5.

## G9: the defect is one row upstream, and NOT MET by ruling

`DESIGN-plain-input` §2.2 confines the proposer to **row 12**, the row where
nothing binds. The silent binding happens at the **resolver**. Serving all
thirty questions through a fresh offline session with the proposer attached:
**13 return `found` from the resolver before `_route_proposed` is consulted**
(`g1-03, 05, 06, 07, 10, 12, 14, 15, 17, 18, 19, 20, 22`), upgrading P2's
2-of-10; five more are pre-empted at `waiting` by the resolver's own ASK
subloop; **twelve reach the proposer**.

Adjudicated **in advance, by orchestrator ruling** (prereg amendments 3 and
4) rather than scored out of this run's numbers, *"because a gate
adjudicated before the run is a gate the run REPORTS."* The repair is a
designed successor owing three things it cannot borrow: its own
preregistration, its own capability-blind control, and a **K
re-measurement** — the resolver row sits inside the serving path the
throughput book scores. The thirteen ids are BACKLOG fixtures.

## The trust shape is stronger than the design's own argument for it

P1 measured §4's Phase-2 defence **false**: nine of fifteen grammar classes
admit countably infinite languages, including the two rows where plain prose
lands, so *"route_line accepts it"* is a parse check and not membership in a
finite set. What shipped is stronger — the proposer emits an **index into an
exactly-enumerated candidate list** plus `NONE`, so Phase 2 holds by
construction. Recorded as design §8.1 rather than by editing §4, because a
reader who met only the repaired reason would never learn the grammar is not
finite.

## Three findings the run published about itself, and one review found later

- **F1** — two exhaust-authored questions came back as **clarifications naming
  corpus readings**, contradicting §7's *"not open-domain"* non-claim. The
  proposer answered `NONE` on both; the **branch rule** fires on the count of
  verified candidates and never consults it. Frozen in amendment 2 before it
  had run, so it is published and filed rather than adjusted.
- **F2** — the design's own motivating question (*gcd*, recursively)
  enumerated **zero candidates**. **You cannot select what was never
  enumerated.** Five more sealed questions enumerate nothing.
- **F3** — `word_match` verification **discarded a correct selection**
  (`g1-13`): the enumerator offered the right reading first, the model picked
  it, it did not verify, and the two that did verify were about the *double*
  factorial. The discard happens before any receipt exists.
- **§8.5, from review** — on `g1-22` the corpus holds two correct readings
  that both verify, enumerated at **ranks 21 and 23** behind a
  *(overlap, ascending title length, id)* tiebreak
  (`candidate_enumerator.py:261`), so `Ohm's Law` outranked *Distributivity of
  Intersection over Union*. **The `NONE` was a correct refusal against a
  mis-ranked list.** G1's published rate is an underestimate by an amount the
  run did not measure and the artifact cannot recover. Not repaired: the order
  and the limit were frozen together **because they move the blind arm's
  baseline**.

## Determinism, and what the run does not claim

P4 (`experiments/plain_proposer_determinism.json`) measured two passes
byte-identical at temperature 0, so the proposer arm registers as
**determinism-plus-commit** under §4.0(2) rather than execute-once. The
artifact states the limit itself: *"byte-identity across two passes on one
machine on one day is not a proof of determinism. It is the strongest check
this repository has ever run on a model call, and it is reported as that and
nothing more."* The model is pinned by weights-blob sha256 and **refuses
rather than downloading** on absence or mismatch, verified before any
question was asked.

**Non-claims:** no coverage claim, no correctness claim, no fluency claim, no
throughput claim, no claim that the model is good at this, and **no
stranger-usability claim** — G1's rate is a measurement of one
maintainer-authored set about a corpus its author knows.

## Four corrections added by hand after the reading, and why by hand

`post_run_corrections`, dated 2026-08-26, hand-added because re-running the
runner would overwrite them — the same shape `conformance_e5_late.json`
records for its own block. **No scored number moves and no verdict moves.**

- **H1** — **G8 was reported GREEN having executed two limbs of three.** Its
  clause covers prompts, candidate lists **and any served answer**; the third
  was never run. The channel is real: `PlainRouter._reserve` boots a fresh
  session and copies the **caller's** `resolver_index`, and a recorder's index
  is `resolver.default_index()`, which spans `data/` **and** `data_holdout/` —
  the same 2,053-id span slice 1's M9 finding measured. The reviewer executed
  the limb by hand before ruling (**108 lines re-served, 0 holdout ids, 0
  divergent statuses**); the runner now carries it and reads **0 over 120
  lines, 78 distinct**. Both denominators are published and **neither is the
  other's correction** — they are two scopes over the same material.
  `_reserve` is **not** patched: narrowing its index after the run would
  change served behaviour the run measured.
- **M2** — the ranking finding above.
- **M4** — the reply parser was **lenient where the doctrine says discard**.
  Anchored to `^\s*(\d{1,2}|NONE)\s*\.?\s*$` with `.match()`, with five
  adversarial replies as fixtures. Checked rather than assumed: every retained
  reply and every `raw` in G1's rows is a bare `1`, `2`, `4`, `8`, `NONE` or
  empty, and the anchored parser reads all of them identically.
- **L14** — the prereg **glosses a governance clause** and the gloss is
  marked: it wrote §4.0(2)'s kept clause as *"anything touching a model
  remains execute-once"*, dropping *a clock*, *the network* and *"with the run
  pre-announced"*. The prereg is frozen and not edited; the exact clause is
  quoted in the artifact so a reader meets the rule rather than the paraphrase.

---

# The v0.22 design course — three series, a lead falsified twice, and a census that survives it

`reports/design-direction-v0.22.json`, brief at
`reports/design-direction-v0.22-brief.txt` and hash-verified. **Fourth
consecutive strict invocation.** Three isolated series, three rounds each —
**nine rounds, fifteen round-one directions, $2.7994** — run headless from an
empty non-git directory outside the repository under a strict tool denylist,
isolation mode inherited unchanged from the v0.21 receipt. `series_1.r1`
equals the brief hash **by construction**, because round one of series one
*is* the brief. **No incumbent design existed this cycle**; the ground
disclosed at each round two was the v0.21 outcome set and the standing parks.

| series | lead | runner-up | folds |
|---|---|---|---|
| 1 — inference and index machinery | **HANDLES** | TWO WITNESSES | CHAIN+BRIDGE → ONE STEP (rider R1); NOTARY → a mandatory `route_voids[]` receipt column |
| 2 — the person and time | **COLD RECEIPT** | ERRATUM (→ rider R3) | REBUTTAL+EXIT SIGN → CROSSING; LONG CON → day-probe |
| 3 — the substrate | CANARY-CURVE | TOLL | LEDGER+PAUPER → TOLL; CEILING → TOLL's successor; BITROT → day-probe |

**Selected: `docs/DESIGN-handles.md`**, and it was **rebuilt twice under
adversarial review before landing**.

1. **The premise was falsified.** The first version claimed no non-title index
   exists. Two do, over all 12,777 statements: `resolver.by_lexicon`
   (`scripts/resolver.py:264-277`) and `resolver.inventory` (`:284-288`). Run
   live, `resolve('greatest common divisor')` — the *phrase* — reaches
   `programming.euclid.{iterative,recursive}` today. **The real defect is
   narrower and worse**: `scripts/candidate_enumerator.py:166-168` builds its
   haystack from `title` + `keywords` only, so v0.21's proposer path was wired
   to the weakest index on the tree while the stronger ones sat unused one
   route earlier on the same serving path.
2. **The rebuild was falsified too.** Sources without committed producers were
   deleted — **S4 notation records** (the only structured notation is 389
   hand-authored rows on 186 statements) and **S5 defeq alias buckets** (no
   defeq machinery exists anywhere) — and **S3 elaborated-term unfoldings** was
   demoted to a priced question, because only digests are persisted and its
   coverage numbers (2,319 oracle-eligible, 2,313 covered) are **subset, never
   summed**.

**And the coverage claim was cut to what a census will find.** The review
measured indicative specific-handle yield at K=128: **~263 via S-LEX and ~306
via S-INV**, essentially the same curated **~2%**, because 12,514
`lean_workbook` nodes share three boilerplate name pairs that K excludes as
overbroad and S-INV's head distribution is dominated by universal heads
(`IMPLIES` 9,403, `MEET` 8,160). So §9 carries an **H-P0 stop clause** making
the census a first-class result: *the ingested library is effectively
nameless; the naming layer must be built, not indexed.*

**This is the second consecutive cycle in which a course's selected design
failed its first review on the same class of defect** — claiming ground the
repository already occupies. The v0.21 design's first draft claimed no
committed object for continuity existed, in a tree holding three. The
discipline this repository applies to its measurements applies to the
orchestrator that plans them, and the defence is the same one every run gets.

---

# WITNESS: the slice stopped before it opened (2026-08-25)

**`experiments/witness_pilot.json` — 0 of 6 obligations discharged, every one
`rejected_trivial`, and the stop is the result.** The drafted agreement lemma
`forall x in D: eval(S)(x) <-> S(x)` compares the conformance evaluator's
grouping of a statement with the statement as written — and both sides
descend from **one front-end's parse**. Inside W0's linear fragment the two
are the same tree, so every obligation is `P ↔ P`. No floor was frozen, no
manifest was sealed, no capability is claimed.

**The counterfactual is why the stop is worth reading.** Handed to `omega`
with the triviality test switched off, the same six obligations were
**accepted 6 of 6**. An instrument without B4's self-comparison clause would
have published six discharged lemmas and reported a capability.

| artifact | what it holds |
|---|---|
| `witness_fragment_census.json` | W0. **37 candidates** of 12,777 walked, all carrier `Nat`; the 60-name manifest withdrawn under the design's <70 rule; the executable predicate's digest, and the three corrections it took before sealing |
| `witness_pilot.json` | W1. The six drawn by a recomputable rule, the two controls, B4's trap, the counterfactual, and the computed `divergence_reachability` block |
| `conformance_ce3_supplement.json` | The C-E3 rider. **25 of 25 sampled counterexamples confirmed** by the pinned checker on closed ground propositions — and all 25 **hold over exact rationals**, so the agreement prices arithmetic-implementation risk, not domain risk |
| `conformance_e5_late.json` | E5 run late under §4.0(2): two fresh runs byte-identical; a third reproduces the registered artifact but for `commit` and the hand-added corrections block |

**Recommendation on file:** an independent second reading of `S` is a
**construction prerequisite** of any WITNESS slice, not a residual to price
later. Filed in `docs/BACKLOG.md`; WITNESS parks behind it (ROADMAP-v0.21
§2's dated disposition).

---

# Conformance: the registered run reads out (2026-08-25)

`experiments/conformance_run.json`, executed once at commit `c428cfb`.
**Overall: VOID.** Two gates met, two missed, two controls void, and 775
counterexamples that are not corpus errors.

> **Corrected 2026-08-25, after adversarial review.** The void below is
> unchanged and every scored number stands. What changed is the *record*
> around two of the controls: **C-E3 never adjudicated the sampled class at
> all** (it was handed open terms, not instantiated counterexamples), and the
> **admitted-count reading was inverted**. Both are corrected in place below
> and in full in the run artifact's dated `post_run_corrections` block, which
> is recomputed from the artifact's own rows by
> `tests/test_conform.py::ThePostRunCorrectionsAreCheckableAgainstTheRows
> TheyCorrect`. Nothing was re-run: §8's no-chase rule says a measurement is
> not re-executed to make a record come out better.

| gate | reading |
|---|---|
| C-E4 | **HOLDS** — the four E7-frozen artifacts are unmoved |
| E0b | 8,017 statements compile (floor 5,000) |
| E0d | 4,294 samplable; 4,287 after intersecting schema coverage |
| E0f | 591 of 691 coupled guards admit a point (85.5%) |
| E1 | **MISSED** — 297 ground: 257 TRUE, 15 FALSE, **25 REFUSED** (floor: zero) |
| E2a | **MET** — 4,114 of 4,287 admit (96.0%, floor 80%) |
| E2b | 775 counterexamples; 3,298 not falsified — *and see C-E1* |
| E3 | **CLOSES** at 12,777 exactly |
| E4 | **MET** — 110 of 110, `OUT_OF_CLASS` returned rather than guessed |
| C-E1 | **VOID** — 0.650 flip rate against 0.99 |
| C-E2 | **VOID** — guard-blind 1.75x the guarded arm, against 10x required |
| C-E3 | no disagreement on the 12 **ground** verdicts it reached; it reached **none** of the sampled class, for the reason below |
| E5 | **UNRUN** — the two-run byte-identity arm was registered and never executed |
| C-E1 (2nd arm) | **UNRUN** — the false-alarm arm (0 of N unmutated statements change verdict across two runs) was never executed |

**E1's miss decomposes, and none of it is a corpus defect.** 13
`negation_outside_carrier`, 8 division-by-zero created by *truncating*
division, 4 `evaluation_budget_exceeded` (E0e's bound working). The design
predicted zero refusals precisely so an introduced one would show; three
introduced kinds showed, all of them consequences of the declared domain.

*The `negation_outside_carrier` gloss, corrected 2026-08-25.* Earlier
wordings here and in commit `a58d642` said the `Nat` row "cannot read a
negative literal". That is backwards, and the direction matters. A negative
**numeral** evaluates fine — `conform.py`'s `num` arm is `Fraction(str(...))`
and never consults the carrier, which is why the C-E1 witness
`lean_workbook_10012` reads `*(-9, ?0, inv(4))` without raising. What refuses
is a **`neg` node**: unary negation of a positive quantity under a
`truncated-at-zero` reading, at `conform.py:199-216`, because clamping it to
zero would invent a value `Nat` does not have. Numeral: evaluates. Node:
refuses.

**Where the "76" lives.** The pre-fix figure — 76 of the 297 ground
statements deciding with both sides at zero *under a clamping reading* —
exists only in the comment at `scripts/conform.py:203-207` and in commit
`a58d642`'s message, and it is not recomputable from the committed tree
because the code that produced it was never committed. The **post-fix** figure
is: `tests/test_conform.py::TheNatClampFigureIsRecomputable` recomputes **69
of 297** ground statements deciding at `0 = 0` under the committed truncating
reading, so the number the backlog quotes can be checked rather than trusted.

**The 775 counterexamples are not 775 findings — and the reason is not the
one first published.** None was independently adjudicated, and that stands.
But C-E3 attempted **25** sampled counterexamples (not 27; two ground
`DECIDED_FALSE` ids carry a `skel.` prefix and a prefix-based count mis-sorted
them), and all 25 returned *"decide did not reduce"* because **the writer
handed Lean the raw universally quantified statement with its free variables
unbound** — `measure_conformance.py:709-717` and `:464` — rather than the
instantiated counterexample the control is specified over. That is an
elaboration failure on an open term: an **instrument gap**, not Correction 7's
carrier boundary. Correction 7's boundary was **not measured this cycle**. The
substitution step is still visible where it was dropped: `_lean_expression` at
`:434-438` is dead code behind a literal `if False else`, and `:463` assigns
`typed` and discards it. Both are left in place as the evidence.

**And the admitted counts say the opposite of what was published.**
`conform.py:497` **breaks on the first counterexample**, so on a NONCONFORMANT
record `points_admitted` is not the statement's point budget — it is how many
admitted points were tested *up to and including the falsifying one*. So the
46.2% found at `admitted == 1` are statements the **first** admitted point
falsified, and the median of two means half were settled within two points.
That is a measure of how *early* falsification happened, and reading it as
thin sampling is exactly backwards. The thin-sampling finding is real and it
rests on **E0f's pilot** (539,382 of 691,000 candidate points rejected by
`Nat` against 51,791 by the guards), which is where it always belonged.

**The zero-side figure, restated.** 257 of 775 (**33.2%**) have
`counterexample.left == "0"`; the figure for the side that makes the relation
*fail* is 278 of 775 (**35.9%**). Two statistics were wearing one number.
Either way it is the declared `Nat` reading — truncating division and clamped
subtraction — doing the work.

**None is published as a corpus error.** Every NONCONFORMANT *verdict* carries
the correlated-interpretation label at runtime (`conform.py:518-526`) and on
the served answer (`harness.py:2023`), but **the artifact's 775 rows do not**:
the projection at `measure_conformance.py:626-631` selects four fields and
drops it. A writer defect, recorded rather than backfilled — 775 scored rows
are not editable after the fact.

**What did fire cleanly.** E4: the rational-root procedure decided all 110
committed instances correctly, over a class whose key was built by factoring
and by the rational root theorem rather than by the procedure under test. E3
closes exactly. C-E4 holds, so nothing was measured through a moved
instrument.

*The E4 caveat, added 2026-08-25.* The 110 stand — re-checked against the
fixed procedure by `tests/test_conform.py::TheE4ClassIsUnchangedByThe
RefusalFix`, verdicts and enumeration counts both. What does **not** stand is
the reach of the row's second half. `OUT_OF_CLASS returned rather than
guessed` was certified by four probes — `[5]`, `[]`, `[0]`, `[7]` — that all
trip the same degree check and never touch a *coefficient*, which is where the
declared class actually lives. At the time of the run the procedure answered
`rational_root_test([Fraction(1, 2), 1])` with **EXISTS and the witness "0"**,
having silently truncated a non-integer coefficient, and raised `ValueError`
on `['x', 1]`. The procedure is fixed and probed where it can fail; the
writer's probe list is deliberately left alone, because it is the instrument
that produced a scored gate. So the honest reading of E4's injection half is:
true of those four probes, and of nothing wider.

**Named successors, sized by this run rather than guessed:** a
carrier-matched sampler (78% of M is currently spent outside the carrier); a
second discard clause for C-E1 (discard mutations that cannot move a point
verdict on the carrier); the one-equation solve that would reach the
equality-guarded statements this cycle refuses as measure-zero. Added
2026-08-25 by the review: **a C-E3 that substitutes the record's own bindings
before it calls `decide`**, without which Correction 7's carrier boundary
stays unmeasured, and the **two unexecuted determinism arms** (E5 and C-E1's
false-alarm half), which have to run before any sentence calls this artifact
reproducible.

---

# Overnight experiment analysis — 2026-08-07 morning

## Setup

Synthetic algebra world (`exprgen.py`): random expression trees rendered to
disguised ASCII (random names, commutative shuffles, `-`/`/` sugar, redundant
parens), labels verified by independent numeric evaluation (0 label errors in
audit). Two binary tasks, 50k train / 5k val / 5k test pairs each, plus a 3k
OOD split of *deeper* trees (depth 5-6 vs 2-4 trained):

- **twins**: same canonical skeleton under disguise? (tests whether a model
  can learn the canonicalization our symbolic front-end does exactly)
- **equiv**: equal modulo algebraic rewrites (distribute/factor, identity
  elements, power expansion)? Canonicalization alone cannot solve this.

One architecture for all arms — 4-layer transformer encoder, d=128,
~880k params — only the tokenization differs:

| arm | front-end does | vocab |
|---|---|---|
| char | nothing (raw ASCII) | 67 |
| struct | lex + parse (surface order kept) | 22 |
| canon | lex + parse + canonicalize | 22 |

## Milestone 2 (compression): PASSED

Mean sequence length, twins train split: char 104.4 -> struct 45.7 ->
canon 38.9 tokens. Concept-structured encoding is **2.7x shorter** than
characters on identical content.

## Milestone 3 (equal-size accuracy): twins task complete

| arm | test acc | OOD acc | train time |
|---|---|---|---|
| char | 0.562 | 0.499 | 574s |
| struct | 0.668 | 0.577 | 164s |
| canon | 0.709 | 0.598 | 125s |

Reading:

- The 880k-param char model barely beats chance in-distribution and is
  **exactly at chance (0.499) on deeper expressions** — it memorized surface
  statistics, learned no algebra. Each front-end increment adds real
  accuracy (+10.5 pts parse, +4.1 pts canonicalize) and transfers to OOD.
- Training cost fell 4.6x from char to canon for the same epochs — shorter
  sequences are quadratically cheaper under attention.
- Honest caveat: no arm *solved* twins at this size. 0.709 is far from the
  ~1.0 the symbolic front-end gets for free (canonical skeletons decide
  twins exactly). The experiment argues the design doc's division of labor:
  spend exact symbolic computation where it is exact, spend weights only on
  what has no closed form.

## equiv task (throttled rerun, batch 128): complete

| arm | test acc | OOD acc |
|---|---|---|
| char | 0.667 | 0.565 |
| struct | 0.742 | 0.652 |
| canon | 0.738 | 0.626 |

Reading — this is the informative negative result of the suite:

- Parsing is the universally load-bearing front-end step (+7.5 pts over
  char, and char is no longer at chance here because rewrite artifacts
  leave surface cues).
- **Canonicalization does NOT help on equiv** (tied on test, 2.6 pts worse
  OOD). It pays only when the task *is* canonicalization (twins: +4.1).
  Pre-normalizing can even destroy alignment cues a learner exploits.
  Design consequence: the symbolic front-end should expose *both* the
  surface parse and the canonical form as inputs, not replace one with the
  other — normalization is a query-time tool, not a universal encoding.

## Size reduction (accuracy-vs-bytes, CPU int8/pruning)

Both winners (twins/canon, equiv/struct), same pattern:

| rung | bytes | twins test/OOD | equiv test/OOD |
|---|---|---|---|
| fp32 | 3.53 MB | .709 / .598 | .742 / .652 |
| fp16 | 1.78 MB | .709 / .598 | .742 / .652 |
| int8 dynamic | 1.92 MB | .709 / .597 | .742 / .652 |
| prune50+int8 | 2.19 MB | .703 / .594 | .719 / .631 |
| prune70+int8 | 1.31 MB | .610 / .566 | .628 / .613 |

- fp16 is free: 2x smaller, zero accuracy change. int8 is also free on
  accuracy but *larger* than fp16 here because dynamic quant only touches
  Linear layers — embeddings/positions stay fp32. At this scale the
  embedding table is the size problem, exactly the design doc's thesis.
- 50% sparsity costs ~1-2 pts; 70% breaks (-8 to -11 pts). Sparse index
  overhead (4B/nnz) means pruning only pays at high sparsity — and high
  sparsity is where accuracy dies. For tiny models: quantize, don't prune.

## Crash context (resolved by throttling)

Two CLOCK_WATCHDOG_TIMEOUT (0x101) crashes coincided with the original
full-batch equiv/char runs. Throttled protocol (batch 128, one run at a
time, one compute domain at a time, 85C alarm) completed the entire queue
at a steady 58-60C with no incident. The throttle is now the house rule
for GPU work on this machine.

## xlang task (bilingual grammar world): predictions vs results

Registered predictions: char << struct << canon ~= 1.0; char worst OOD.

| arm | test acc | OOD acc | front-end gave |
|---|---|---|---|
| char | 0.576 | 0.564 | nothing |
| struct | 0.674 | 0.560 | both parse trees, native words |
| canon | 0.708 | 0.553 | canonical interlingua (concept ids) |

- **Confirmed**: the ladder direction on test. Parsing two grammars +
  bilingual dictionary from characters is hardest; each front-end
  increment helps.
- **Falsified, informatively**: canon was predicted ~1.0 because its
  positive pairs are *literally identical token streams* around the
  separator. It reached 0.708. An 880k-param encoder cannot reliably do
  exact cross-segment equality — a known transformer weakness (exact
  match/copy needs induction-head-like circuits this scale doesn't
  spare). Same ceiling visible in twins/canon (0.709): the twin tasks
  were bottlenecked by learned *comparison*, not by tokenization.
- **Falsified**: all arms collapse comparably on deeper modifier
  recursion (0.55-0.56); char was not distinctly worst OOD.

Design consequence, and it is the night's thesis sharpened from a new
direction: once the symbolic front-end has reduced a question to exact
stream equality, *the equality check itself belongs in the symbolic
layer* (where it is free and perfect), not in weights. Weights are for
the graded residual only: dictionary alignment (struct's real job),
soft/partial matches, semantics that survive after exact structure is
handled. "Emergent understanding" should be expected for the residual,
not for operations that have closed forms.

## qa task (QA-as-unification, cross-language): the residual is real

| arm | test acc | OOD acc |
|---|---|---|
| char | 0.500 | 0.500 |
| struct | 0.689 | 0.557 |
| canon | 0.644 | 0.592 |

- **char is at exact chance, in-distribution.** Raw text at this scale
  learns nothing about cross-lingual unification — not "less," nothing.
  The strongest single data point of the suite for the front-end floor:
  the residual (unification) is only learnable at all once parsing has
  been done for the model.
- struct vs canon, settled by 3 seeds each: test means overlap (struct
  0.648 +/- 0.045, canon 0.661 +/- 0.023 — the single-seed "struct wins
  test" was seed noise), but **canon generalizes better OOD in every
  seed** (0.587 +/- 0.016 vs 0.523 +/- 0.030, one struct seed at chance).
  Canonical interlingua shrinks what must generalize; surface parses
  leave word-order variance the model must absorb. Also notable: 9-point
  test spread across seeds for struct — tiny models are seed-sensitive
  here, so no single-seed claim from this suite should be trusted.

## syn task (thesaurus induction under unification), 2 seeds/arm

Language B has 2-3 interchangeable words per concept; the synonym clusters
appear nowhere in the input. The struct-canon gap directly measures how
much thesaurus the weights learned.

| arm | test acc | OOD acc |
|---|---|---|
| char | 0.506 | 0.513 |
| struct (must induce thesaurus) | 0.600 | **0.508** |
| canon (gold thesaurus) | 0.660 | 0.587 |

- canon reproduces qa/canon (0.660/0.587 vs 0.661/0.587) almost exactly —
  as it must, since gold concept ids make the tasks identical. A free
  internal-consistency check on the whole pipeline, passed.
- struct learned *some* thesaurus in-distribution (0.600 vs the 0.660
  ceiling: roughly two-thirds of the achievable signal) — but **collapses
  to chance OOD (0.508)** while gold-lexicon canon holds 0.587. The
  weight-learned lexicon is partial AND brittle: it does not survive
  deeper recursion.
- This is the extrinsic-lexicon thesis measured, and it upgrades the
  claim: externalizing the lexicon is not only a size play (the embedding
  table finding) but a **robustness** play. A lexicon in weights at this
  scale is worse in-distribution and worthless out-of-distribution
  compared to the same lexicon supplied symbolically.

## Milestone 2 on the real corpus (67 nodes, 7 disciplines)

Mean tokens per statement (scripts/measure_compression.py):

| encoding | tokens | vs char |
|---|---|---|
| char | 37.5 | 1x |
| struct (parse tokens) | 13.6 | 2.77x |
| concept (family-skeleton id + slot fillers) | 4.4 | **8.44x** |

The synthetic-world 2.7x reproduced almost exactly at the struct level
(2.77x) on real statements — and the full concept encoding adds another
3x on top. Honest accounting: concept decoding requires the skeleton
vocabulary (49 skeletons for 67 nodes, 1.37 nodes/skeleton, 8 reused),
which is precisely the extrinsic structure lexicon — the cost lives in
the reference store, not the stream, and amortizes as reuse grows. The
most-reused skeletons are exactly the cross-discipline families (ratio
5, exponential 4, affine 4, scaled-linear 4, scaled-quadratic 3): reuse
concentration and cross-discipline generality are the same phenomenon.

Specialization matcher v2 shipped corpus-side (scripts/specialize.py):
the recorded arity misses now fire (equation of exchange >= ideal gas;
Cobb-Douglas <= power-law rate; Beer-Lambert generalizes the
scaled-linear family) — see reports/specializations.json.

## Hybrid head (syn task, 2 seeds): the capstone

Two symbolic feature tokens prepended to the struct stream: a
lexicon-blind structural-unification bit (WH matches anything, leaf
identity erased) and the WH-role. The bit alone scores 0.738 with
perfect rejection precision — already above every learned arm.

| arm | test | OOD |
|---|---|---|
| char | 0.506 | 0.513 |
| struct | 0.600 | 0.508 |
| canon (gold lexicon) | 0.660 | 0.587 |
| shape-bit alone (no learning) | 0.738 | — |
| **hybrid (bit + learned lexicon)** | **0.746** | **0.805** |

OOD accuracy EXCEEDS in-distribution accuracy — unique in the suite. The
symbolic feature is depth-invariant, and deeper trees break shape more
often, so the symbolic share of the decision *grows* exactly where the
learned share collapses. Hybrid beats the gold-lexicon arm by 9 points
test and 22 OOD: fusing symbolic exactness with the learned residual
strictly dominates choosing either.

This closes the experimental arc the suite was built for. The measured
division of labor, end to end: the symbolic layer parses always,
canonicalizes when the query is identity, performs all exact
comparisons, and contributes depth-invariant structural evidence; the
weights hold only the graded residual (lexical alignment); the lexicon
and the skeleton vocabulary live outside the weights for both size
(embedding tables dominate tiny models) and robustness (weight-stored
lexica die OOD). Every clause is now a measurement, not a design bet.

## Emergence battery 1 — solve-for-X (span pointing, recombination splits)

Answer a cross-language WH-question by pointing (start, end) at the
answer span in the statement. Test = ONLY held-out verb x noun combos;
ood = held-out combos + deeper recursion. 2 seeds/arm, exact match:

| arm | test (novel combos) | OOD (deeper) |
|---|---|---|
| struct | 0.999 | 0.203 |
| hybrid | 1.000 | 0.206 |

- **RETRACTED (user audit): "recombination is solved" was an
  overclaim.** A content-free structural rule (WH position in the
  question names the role; bracket-counting locates that role's
  constituent in the statement) scores 1.0000 on test AND ood — the
  label never depends on lexical content, so the held-out-combo split
  cannot stress composition. Zero literal train/test duplicates
  (construction forbids them); the flaw was a shortcut, not leakage.
  The 1.000 shows only that the pointer learns a structural rule the
  symbolic layer computes exactly anyway — one more entry for "exact
  ops stay symbolic." A real recombination test needs content to be
  load-bearing: solvex-v2 adds distractor statements so selecting the
  right one requires cross-language matching of the fixed role.
- **Depth is the wall, and it is a pointer failure, not a comparison
  failure**: the hybrid's structural features do not help because the
  breakdown is absolute position embeddings failing to extrapolate to
  longer sequences. Depth/length generalization is now isolated as THE
  frontier across the whole suite (every task's OOD collapse traces to
  it).
- Next probe follows the house pattern (symbolic carries what it knows
  exactly): replace linear positions with tree coordinates from the
  parse (depth + sibling index) — depth-invariant by construction — and
  measure OOD recovery.

### Positional-encoding ladder (struct arm, 2 seeds each)

| positions | test | OOD | failure mode |
|---|---|---|---|
| absolute | 0.999 | 0.203 | no extrapolation to longer sequences |
| local (depth, sib), no segment id | 0.385 | 0.000 | cross-segment collision: question and KB tokens share (depth, sib) coordinates, so the pointer cannot even separate the two trees in-distribution (seeds bit-identical) |
| local (depth, sib) + segment | 0.694 | 0.505 | aliasing: identical (word, depth, sib) across subtrees are indistinguishable to a pointer (seeds bit-identical — deterministic ties) |
| **ancestry paths** | **1.000** | **0.973** | (one seed: 1.000 OOD — perfect depth extrapolation) |

(The no-segment rung's artifacts, `solvex_struct_tree_s{0,1}.json`, were
recovered after sitting untracked: the +256-parameter delta to the
committed `tree2` run — exactly a 2×128 segment embedding — identifies
them as the first tree-coordinate attempt, run before the segment id was
added. Recorded because the rung explains WHY the segment id exists:
local coordinates fail across segments before they fail across depth.)

**Depth generalization — the wall behind every OOD collapse in the
suite — falls when position = symbolic tree address.** Ancestry paths
(per-token sequence of sibling indices, level-wise embedded, per-side +
segment id) are unique per node (no aliasing) and level-wise
in-distribution as trees deepen (span-boundary tokens keep shallow
paths). With the shortcut audit in mind, the ladder's meaning narrows and
sharpens: the task is PURE structural pointing (content irrelevant), so
this cleanly isolates addressing with no lexical confound — absolute
positions cannot even point structurally at unseen depths (0.203);
ancestry paths can (0.973, one seed perfect). The claim that survives:
the symbolic front-end's third contribution is addresses. The
recombination claim moves to solvex-v2.

Implication for the model design: positional encoding is not a
hyperparameter here, it is part of the symbolic/learned interface.
"Discrete infinity" behavior appears when the addressing scheme is
recursion-aware.

Ported to the classifiers (2 seeds each):

| task+treepos | test | OOD | abs-position baseline |
|---|---|---|---|
| xlang struct | 0.897 | 0.724 | 0.674 / 0.560 (canon: 0.708 / 0.553) |
| syn hybrid | 0.726 | 0.791 | 0.746 / 0.805 |

Tree addressing transforms tasks whose difficulty is structural
alignment (xlang: +22 test, +16 OOD, beating even gold-interlingua
canon -- related constituents in the two languages get related
coordinates, so comparison is aligned rather than learned) and is
neutral where the residual is lexical (syn unchanged). The interface
contributes exactly what it encodes; the division of labor stays
clean.

## Next

1. Tree-structural positional encoding for solvex OOD (in progress).
2. Binding category-compatibility constraints for specialize.py noise.
3. Prover phase 1: LeanDojo-v2 native-Windows attempt (WSL2 only if
   Lean tracing forces it).
4. Ingest Rasmussen-Schuler LREC2020 corpus (2k sentences + lambda
   forms) as the real language-logic bridge.


## Scaling grid: emergence curves for depth generalization

16 cells: width {32,64,128,256} x data {10%,100%} x positions {abs,tree},
solvex (pure structural pointing after the shortcut audit), single seed
per cell (trend claims only).

| width | data | abs test/OOD | tree test/OOD |
|---|---|---|---|
| 32 | 10% | 0.243 / 0.050 | 0.932 / 0.964 |
| 32 | 100% | 0.955 / 0.183 | 1.000 / 0.995 |
| 64 | 10% | 0.501 / 0.043 | 1.000 / 1.000 |
| 64 | 100% | 0.994 / 0.187 | 1.000 / 1.000 |
| 128 | 10% | 0.836 / 0.125 | 1.000 / 0.990 |
| 128 | 100% | 1.000 / 0.178 | 1.000 / 0.946 |
| 256 | 10% | 0.969 / 0.137 | 1.000 / 1.000 |
| 256 | 100% | 1.000 / 0.186 | 1.000 / 1.000 |

The curve answer: under absolute positions OOD is FLAT (~0.05-0.19)
across 8x width and 10x data -- scale buys in-distribution accuracy and
zero extrapolation; there is no knee to wait for at these budgets. Under
tree addresses the property is present at every cell including the
smallest (32-wide, 5k examples, ~0.96 OOD). Depth generalization here is
an interface property, not an emergent-with-scale property. For the
model design this is the strongest budget argument yet: the symbolic
interface substitutes for orders of magnitude of scale on exactly the
capability the 64MB target cannot buy with parameters.


## solvex-v2 verdict: recombination re-established, on an audited instrument

Content load-bearing (K=3 distractor KB, dictionary on the critical
path), held-out verb x noun combos, 2 seeds:

| positions | val (seen) | test (held-out combos) | OOD (deeper) |
|---|---|---|---|
| abs | 0.29 | 0.25 | 0.06 |
| tree | 1.000 | **1.000 / 1.000** | 0.69 |

- The retracted v1 claim returns in a stronger, sound form: with
  symbolic tree addresses the model composes seen parts into never-
  seen-together combinations PERFECTLY, on a split whose capability-
  blind floor is verified at 0.31.
- Under absolute positions the model cannot even learn the SEEN cases
  (0.29 = floor): on multi-statement input, structural addressing is
  not a robustness aid but a precondition for the compositional
  learning problem to be tractable at all.
- Honest headroom: depth OOD is 0.69 on v2 (vs 0.97 on the pure-
  pointing v1) — deeper KBs with distractors remain open.


## Generation attempt 1 (answer-tree decoder): informative failure

Naive seq2seq (tree-path encoder + 2-layer autoregressive decoder over
concept tokens), exact-tree match, 2 seeds: test 0.107/0.022, OOD ~0.00
-- against 1.000/0.69 for span-pointing on identical data. The failure
is in-distribution, so it is not recombination breaking: a small
decoder has no reliable mechanism to COPY variable-length content
through cross-attention, even content the encoder demonstrably
localizes perfectly.

The architecture prescribes its own fix, and it is the component the
project's original sketch contained: a pointer-generator. Generation at
this scale should emit pointer actions into the input (proven at 1.000)
plus rare vocabulary tokens for structure, with the extrinsic lexicon
translating pointed surface words to concepts deterministically.
Creating = iterated pointing + symbolic realization. Queued as the next
build.


## Generation attempt 2 (pointer-generator) and the resolution

Pointer-gen (GEN/COPY actions, grounded copy embeddings): val 0.44 on
seen combos but 0.038 on held-out — it memorizes content associations
where the span head composes. Both learned decoders fail the same way.

The resolution is better than fixing the decoder: for extractive
answers NO learned decoder should exist. The span head finds the
constituent (1.000/0.69, compositional); parsing the span,
canonicalizing, and inverting the lexicon are closed-form; the renderer
realizes the tree in either language. demo_answer.py runs this pipeline
end to end: foreign question + KB in, fluent answer out in both
languages, every generated word either pointed-at or produced by exact
code. Creating-by-pointing is complete for extractive tasks.

The measured boundary of the creating question, for v0.2: learned
generation is needed exactly where the answer exists nowhere in the
input — non-extractive synthesis (analogy completion: emit F = m*a
given Ohm : circuits :: ? : mechanics, verifiable against
specialize.py bindings). Both decoder failures say that frontier will
need its own mechanism, not a bigger decoder.


## realsyn (first real-data task): the prediction that favors char, confirmed

Same-lemma detection on real Spanish Wikipedia morphology (9,208 lemmas,
lemma-disjoint splits, hard prefix-sharing negatives), char arm, 2 seeds:
test 0.959 / OOD 0.811 (OOD = the 460 highest-fanout paradigms).

The same encoding that sits at exact chance on every structural task
learns real morphology well -- because here the signal is surface-
visible and the repo has no closed form for lemmatization of unseen
forms. This is the thesis's honesty check passed in the other
direction: weights are not weak, they are for the residual, and when
the residual genuinely lives in the surface they own it. The division
of labor is symmetric, and both halves are now measured.

## Analogy completion: non-extractive creation composes

A : B :: C : D with B = f(A), C a re-skinned A, D = f(C) existing
nowhere in the input. Pointer-only decoder (structure from B, fillers
from C; no free-generation steps). 2 seeds:

| | val | test (held-out transform x skeleton) | OOD (deeper) |
|---|---|---|---|
| absolute decoder positions | 1.000 | **1.000 / 0.9998** | 0.014 |

- **The creating frontier is crossed at trained depth**: the model
  produces trees that exist nowhere in its input, on combinations never
  seen together, at ~1.5M params — because the factorization leaves
  only the analogy itself (the A<->C correspondence across
  vocabularies) to be learned, and closes the free-generation channel
  that sank both prior decoders.
- The OOD collapse is the absolute-position failure in a NEW location:
  the decoder's target-position embedding. Deeper trees mean longer
  action sequences into untrained positions. Fix in flight, by the
  house pattern: decoder positions = the target's own tree coordinates,
  computable incrementally from the emitted prefix's bracket structure
  even at inference.

### Analogy depth wall: three probes, one identical failure set

Absolute positions, decoder tree-coordinates, and tied encoder/decoder
path embeddings all yield OOD = 0.0139 — the SAME 34/2450 examples
succeed under every mechanism and seed. A bit-identical failure set
across architectures means the wall is not positional encoding: the
determinant lives in the data-model relationship (suspects: a shared
structural constraint making most deep examples unlearnable as encoded,
or cross-segment correspondence breaking at scale). Next step is a
diagnostic, not a fourth mechanism: per-step teacher-forced error
localization on OOD (structure vs leaf steps, early vs late). Queued
for v0.3's experiment 3; length was already ruled out (95.4% of kept
OOD targets are within trained length range).

### The depth wall, solved as a diagnosis: 34 = 34

Teacher-forced per-step diagnosis (diagnose_analogy.py) on the fresh
checkpoint: OOD failure is immediate (88% of first errors in the first
two deciles), C-leaf selection collapses to 0.139, EOS is perfect --
so neither drift nor length. The unified account: trained trees reach
tree level 5; path embeddings are per-level LOOKUP rows; tokens at
levels > 5 carry untrained rows. Verification: exactly 34 kept OOD
examples stay within level 5, and exactly those 34 succeed --
bit-identically across absolute, tree-coordinate, and tied-path
mechanisms, which all shared the same per-level lookup and therefore
could not differ. C-leaf steps fail worst because leaves live deepest;
solvex survived depth because span targets sit at shallow levels.

Prescription (v0.4): the address ENCODING must generalize over depth --
functional level codes (sinusoidal levels, or path-recurrent
composition where level k+1's code derives from level k's) instead of
enumerated embedding rows. The interface catalogue's addresses entry
gains a requirement: closed form over depth, not a table.

### Sinusoidal prescription falsified: the consumer is depth-naive

Closed-form level codes (shared sib table x fixed sinusoidal level
modulation; no depth-indexed parameter anywhere) moved OOD only 0.0139
-> 0.0218 (2 seeds; test unchanged). The 34=34 diagnosis correctly
located the failure boundary, but untrained rows were symptom, not
cause: making deep levels REPRESENTABLE does not teach the network what
to DO with codes never active during training. The transformation
consuming the addresses is itself depth-naive.

This is the syn lesson from the opposite direction -- defined is not
integrated -- and it forks the v0.4 depth item into a design choice:
(a) curriculum exposure to deeper trees (teaches the consumer, but
redefines what OOD means and must be labeled as such), or
(b) architectural recurrence over levels (process paths level-by-level
with shared weights so depth is iteration, not vocabulary -- the
recurrent instinct from the project's original sketch returning in a
precise, motivated role). Both carry to v0.4 as a decision point.

### Depth fork verdict: exposure does not generalize; iteration does

| arm | train depths | OOD depths | OOD exact |
|---|---|---|---|
| table lookup (baseline) | 2-3 | 4-5 | 0.014 |
| table + curriculum | 2-4 | 5-6 | **0.006** |
| recurrent (GRU over levels) | 2-3 | 4-5 | **0.226** |

Curriculum FAILED: deeper exposure with lookup addressing just moves
the cliff one level out -- the consumer memorizes the levels it sees
and falls off the same edge. The recurrent arm, with LESS exposure, is
the only mechanism showing true extrapolation (16x over baseline).
Depth-as-iteration -- one shared cell applied once per level -- is the
direction; the open work is closing 0.226 -> 1.0 (deeper recurrent
integration: the pointer/decoder still consume addresses through
depth-naive attention). The original architecture sketch's recurrent
instinct survives its controlled test.

## v0.5 oracle-first controller baseline

Prediction registered in `docs/ROADMAP-v0.5.md`: before a learned policy, one
deterministic controller must execute a three-step derivation and a three-beat
story, with capability-blind negative controls so an accept-everything verifier
cannot satisfy the milestone.

Command:

```
PYTHONIOENCODING=utf-8 python scripts/oracle_controller_demo.py
python -m unittest discover -s tests -v
```

Result: **PARTIAL PASS, 16/16 contract tests.** The same generic controller
replayed three contiguous machine-extracted Lean transitions for
`BooleanLaws.absorption_or_and`:

```
intro hp  -> left -> exact hp -> no goals
```

and executed the golden-chicken frame's setup, complication, and resolution.
Each accepted step supplies a next state; each rejected step is recorded but is
forbidden to mutate accepted state. Repeating the same rejected action at the
same state is pruned. A rejected resolution-before-setup branch followed by the
valid three actions still solves, proving the dead branch did not become a
premise.

The vacuity controls all failed as predicted: an unrecorded tactic, the right
tactic at an altered Lean state, a resolution before its setup/complication,
and changing the declared golden trait to silver. The Lean adapter therefore
does exact membership/replay over `prover/sample_triples.json`; it does not
accept arbitrary text. The story adapter enforces beat order, the desire shared
by all three authored narrative nodes, and declared frame traits.

Honest boundary: this proves the controller interface and oracle integration,
not a general solver. Only `GEN` has executable adapters. The Lean path replays
previously machine-extracted transitions; it does not call PyPantograph live and
does no search. The story path implements the smallest three-beat/frame-trait
subset, not the scope schema, temporal liveness checking, retrieval, ASK, or
WRITE. No learned policy chooses any action yet.

The pre-commit review supplied an additional adversarial control the frozen
demo states had hidden: a verifier receiving a mutable list could mutate it in
place and return REFUTED, leaking the dead branch into accepted state despite
`next_state=None`. The controller now copy-isolates state at every policy,
goal, verifier, trace, and result boundary; the exact mutation reproducer is
the eleventh test. A second review found the same opening in `state_key`; that
hook is now copy-isolated and its reproducer is test twelve. Tests thirteen and
fourteen exercise mutating goal and policy callbacks, completing the extension-
boundary audit. This deliberately favors correctness over large-state
performance while controller states are small symbolic records.

The final review caught two status shortcuts. First, `--triples` accepted an
arbitrary JSON file, so a fabricated transition ending in the literal
`no goals` could receive PROVEN. PROVEN is now gated by the SHA-256 identity of
the committed machine-extracted artifact; a structurally replayable but
untrusted input can finish only as VERIFIED. Second, any trait absent from the
frame declarations was called REFUTED, confusing lack of evidence with a
contradiction. Frame state now carries explicit declared and denied traits:
`silver` is REFUTED because this frame denies it, while undeclared `brave` is
UNKNOWN. The two adversarial cases are tests fifteen and sixteen.

### Frame executor and finite Chekhov obligations

The next registered prediction was that a planted element would create one
frame-local obligation under `narrative.constraint.chekhov_gun`, a matching
discharge would close it, and `close_frame` would REFUSE without mutation or
demotion while anything remained outstanding. The deliberately asymmetric
negative control predicted that an unplanted discharge would be UNKNOWN rather
than REFUTED: Chekhov's authored future-facing implication cannot prove its
past-facing converse.

Result: **PASS, 55/55 contract tests after integration.** The immutable frame
state now carries an obligation ledger. `GEN(plant)` and `GEN(discharge)` run
through the same Controller/Verification contract as assertions, story beats,
and Lean replay. Duplicate plants are idempotent; an unrelated discharge does
not alter the ledger; closed frames refuse temporal events; and a refused close
returns the exact still-open state with no demotions. Once every element is
discharged, close succeeds and the existing frame-truth demotion rule runs.

The first implementation failed its vacuity audit before review: it was
possible for the hidden ledger to say “feather planted” while the rendered
setup never mentioned a feather. The story adapter now requires the plant to
amend an existing visible beat and requires discharge evidence to occur in the
rendered resolution. The golden-chicken oracle therefore executes five
verified transitions while retaining three story beats: introduce, visibly
plant the fallen feather, obstruct, resolve using the feather, and discharge.
Its completion predicate requires both the three-beat sequence and a nonempty,
fully discharged ledger.

Independent review then broke the visible grounding in two more ways: it moved
the plant after the resolution with unrelated prose, and repeated an otherwise
idempotent plant to duplicate the setup sentence. Planting is now setup-only,
both plant and discharge evidence must name the bound element, and a duplicate
plant changes neither the obligation ledger nor the rendered beat. Both
review reproducers are permanent negative controls.

A second review found that event-id uniqueness depended on obligation order:
an early same-element idempotence return could hide a later obligation using
that event id for another element. Conflict detection now scans the whole
ledger before any idempotent return, and event ids cannot change kind between
plant and discharge. The exact two-obligation ordering reproducer and both
cross-kind collisions are covered.

A third review showed that “duplicate” was underspecified. A fresh id for an
already-planted element had been accepted as idempotent without being recorded,
so the same id could later identify a discharge. The corrected contract is
narrower and auditable: only the exact same event-id retry is idempotent; a
fresh id for an element whose plant or discharge is already bound is REFUSED.
The earlier broad wording is corrected in the roadmap, and the fresh-id case is
now an explicit negative control rather than being counted as a pass.

Honest boundary: this is finite obligation accounting at frame close, not a
general LTL model checker. It executes the one authored
`ALWAYS(PLANTED(e) -> EVENTUALLY(DISCHARGED(e)))` use case. It neither derives
past facts nor refutes an unheralded outcome; the now-authored heraldry pattern
and no-deus-ex-machina converse are not yet wired into the executor. Scoped
corpus nodes now exist, but no learned policy chooses these temporal
transitions.

## v0.5 past modality, mirror relation, and first scoped nodes

Prediction was registered in `scripts/seed_temporal.py` before authoring,
regeneration, or matching. The nine design entries expanded to ten nodes
because cartoon gravity is a declaration/assertion pair. The structural
prediction fired exactly: 199 -> 209 nodes; the existing
shape/typed/family/aliased counts stayed 28/29/28/30; and a separately reported
mirror level contains exactly five mirror-only groups (UNTIL/SINCE,
EVENTUALLY/ONCE unfolding, NEXT/PREV distribution, future/past duality, and
response/heraldry). Zero mirror pairs leaked into typed twins. Replacing the
false `BEFORE ~ LEQ` alias with `LT`, plus strict-part/reflexive-closure entries
in `HEAD_ALGEBRA`, moved no prior membership.

The groundedness prediction missed in both directions. SINCE unfolding scored
0.667 and ONCE unfolding 0.500, not 1.000: recursive self-head exclusion leaves
other unrecognized compounds in the denominator. No-deus-ex-machina scored
1.000, not 0.500, because its PLANTED/DISCHARGED constituents recur exactly and
the heraldry pattern covers the whole instance. The corpus mean is now 0.768.
This is evidence about the metric boundary, not grounds to rewrite the
prediction after seeing it.

Specialization moved 622 -> 626 edges (538 cross-discipline). Two additions are
the intended semantic links: response-pattern -> cartoon-gravity and
heraldry-pattern -> no-deus-ex-machina, each cost 4. Two are noise:
`de9im_disjoint` -> `strict_part_of_order` and ->
`prev_distributes_over_meet`, each cost 7. The first scoped nodes validate as a
shared cartoon-gravity frame plus premise persistence. The matcher deliberately
ignores scope, so scope changed execution/validation semantics without changing
structural identity.

Independent review invalidated the first apparent five-group result. The
initial matcher quotiented each modal head independently, so a partially
reversed nested formula could look mirrored; the authored heraldry pattern
also changed EVENTUALLY to ONCE while incorrectly retaining outer ALWAYS.
With a true whole-tree involution that corpus produced only four groups. The
past formulas were corrected to HISTORICALLY and the matcher now keys each
statement by the orbit of its typed skeleton and its globally reversed
skeleton. An adversarial mixed formula (`HISTORICALLY(EVENTUALLY(P))`) is a
permanent negative control. The corrected five-group result is the claim; the
first result is retracted.

The same review refuted a hand-authored entailment in the scoped example:
`G(notices -> F(falls))` does not entail `not notices -> not falls`. The hover
is now an independently assumed frame assertion, with no reciprocal entailment
links. Scope agreement remains the point of the pair; a false causal inference
is not smuggled in to make it a derivation.

A later semantic pass tightened three more boundaries. PREV is now explicitly
strong (false at the trace origin), which is required for the authored
SINCE/ONCE recurrences. The exact response/heraldry mirror is intentionally
inclusive—ONCE means at or before, so strict earlier preparation remains an
executor/event-order responsibility. And opening-premise persistence is a
positive `ALWAYS(MEET(HOLDS(p), SINCE(HOLDS(p), opening)))` obligation; the
earlier implication became vacuously true if the premise disappeared and is
retracted. The node is explicitly restricted to opening declarations rather
than later accepted assertions.

## v0.5 public ladder / frame-executor integration

Prediction was registered in `docs/ROADMAP-v0.5.md`: without changing corpus
or matcher output, the public `compose_assert.py` demo would source an exact
runtime sequence from `FrameExecutor`—VERIFIED declaration, REFUTED
contradiction, UNKNOWN missing trait, UNKNOWN suspended contradiction before
admission, VERIFIED admission, VERIFIED clean close with conjectured exit
demotions, then REFUSED post-close check. It fired exactly. Two tests assert
both the ordered verdicts and their rule/world/frame evidence. The existing
global PROVEN/HYPOTHESIS/REFUSAL examples remain separate because the frame
executor should not manufacture machine-proof or structural-family status.

## v0.5 UNKNOWN-triggered retrieval adapter

Prediction was registered in `docs/ROADMAP-v0.5.md` before implementation. A
read-only loader produces 702 pointable records from the committed local world:
209 corpus statements, 209 node-lexicon summaries, 67 twin/family/alias/mirror/
shape groups, 208 decomposition records, and 9 statement-level proof summaries
that inspect the referenced native Lean transition artifact. No corpus or
matcher report changes.

The registered exact query `logic.boolean_laws.de_morgan_laws` returns six
items spanning all five source kinds (two structural groups); the truncated
`logic.boolean_laws.de_morgan` misses exact equality and succeeds through the
deterministic token neighborhood. RETRIEVE appends stable positions 0..5 and a
subsequent POINT(0) binds the pending answer slot to the corpus item. Both are
VERIFIED transitions, but the material retains its own status: the corpus node
is `derived`, the structural/decomposition records are mechanically `verified`,
and the proof summary is `proven`. Successful access is not epistemic promotion.

The capability-blind control removes every store item while replaying the same
two-action oracle. RETRIEVE stays UNKNOWN with ABSTAIN evidence, context and
state remain unchanged, POINT is REFUSED, and the controller does not solve.
A session whose own canonical key is absent behaves identically. A
`retrieval: frame_local` state is
stronger: a spy store proves no query runs before REFUSED routes the unresolved
slot to `ASK(slot)`. Three delegated GEN outcomes—accepted, unknown, and
malformed—preserve the underlying frame verifier's verdict, reason, and
evidence exactly. Eleven retrieval tests move the suite 70 -> 81.

Honest boundary: this is an oracle-driven local adapter, not learned tool use.
The neighborhood is an unranked closed-form token relation; external tools
remain unbuilt, and at this 6a result's landing ASK had no return channel (the
later item-10a section records its implementation); POINT binds a retrieved record rather
than implementing every existing-context pointer task; and 702 items are small
enough for a linear scan. Those are the next scaling and policy experiments.

Independent review invalidated the first success control: POINT initially
validated only index existence, so the policy could retrieve modus ponens and
bind it to a De-Morgan slot. The store was load-bearing but answer relevance was
not. POINT now applies the same exact/token-neighborhood relation to the
selected item's aliases and the pending slot's registered key. The adversarial
sequence still retrieves context, but its POINT is REFUSED and the UNKNOWN
remains open. That reproducer is permanent; the original success-only test is
recorded as vacuous rather than counted as evidence. It is the twelfth
retrieval test and moved the full-suite count to 82.

A second independent review found that alias equality could still be vacuous:
the one-letter symbol `a` is an exact lexicon alias for many unrelated nodes,
and the first returned lexicon could bind an `a` slot. POINT now accepts a
matched item only when the corpus, lexicon, and proof views matching the key
resolve to one corpus owner. Retrieval can still expose an ambiguous
neighborhood, but ambiguity cannot clear UNKNOWN. The same review found a
schema mismatch: `verified_by.reference` is optional, while the loader indexed
it unconditionally. Artifact-only proof links now load and report the full
theorem-bearing artifact's transition count. At this review stage they retained
PROVEN status; the later identity and proof-trust controls below narrow that to
single-theorem, digest-pinned artifacts. The two new regression tests bring the
full suite at this stage to 84.

Re-review supplied two interaction controls. `Quadratic Formula` is an exact
title but also a token-neighborhood match for a different node's `quadratic
form`; mixing both match modes made the unambiguous exact result unbindable.
Owner resolution now respects exact-before-neighborhood precedence. Separately,
an accepted frame assertion could turn the pending literal from UNKNOWN to
REFUTED while leaving its old retrieval need pointable. Retrieval needs now
retain the adjudicated literal, and RETRIEVE/POINT recheck it against current
frame state. A stale need is REFUSED rather than clearing the slot. These two
controls originally brought the suite to 86. Final review refined the state
transition: if a delegated GEN makes the literal VERIFIED or REFUTED, that
verdict and evidence enter a resolution ledger and the now-resolved retrieval
need clears. This avoids both stale binding and an unrecoverable pending state.

The next review completed the precedence matrix: context retrieved for
`quadratic form` contained the first-fundamental-form node, which
neighborhood-matched a pending `Quadratic Formula` key. Because the binding
code considered only the selected item's mode, it could ignore the exact
quadratic-formula owner elsewhere in the store. POINT now refuses every
neighborhood binding whenever any exact owner exists for the pending key. The
cross-query reproducer is the seventeenth retrieval test and moves the suite to
87.

Protocol review then tested malformed proof and action inputs. An empty JSON
artifact previously yielded a PROVEN summary with zero transitions because
the absence check ran only when theorem rows existed. JSON proof links now
fail closed unless they contain at least one applicable theorem transition.
Likewise, dispatch had checked only `ActionKind`, allowing arbitrary RETRIEVE
or POINT names to appear as accepted trace operations; only the declared
`lookup` and `bind` names now execute. Both negative controls are permanent,
bringing the suite to 89.

The proof-boundary review went one level deeper: a non-JSON file, or a JSON row
containing only a theorem label, still satisfied file existence while proving
nothing machine-checked. The current adapter therefore authenticates only the
native artifact it understands: JSON rows with theorem, tactic, stateBefore,
and stateAfter strings, including a non-empty theorem and tactic. At least one
applicable transition must close to `no goals`; a well-shaped but truncated
trace is not a proof. Unsupported formats, incomplete rows, and unfinished
traces fail closed instead of receiving PROVEN. The added format control moves
the suite to 90.

Identity and neighborhood review added two more constraints. An artifact-only
link may authenticate a single-theorem artifact, but a shared multi-theorem
artifact cannot establish which theorem proves the statement without an
explicit `reference`; that ambiguity now fails closed. Separately,
reverse-prefix matching let a truncated word such as `absor` match ubiquitous
one-letter aliases such as `a`. Reverse prefixes shorter than three characters
are now ignored. The scoped `logic boolean absor` query resolves and binds the
intended owner without admitting those unrelated lexica. Both controls move
the suite to 92.

The last capability-blind review attacked the origin of the key itself. Before
the correction, a caller could create a De-Morgan UNKNOWN while supplying
`Quadratic Formula` as its suggested key; retrieval and POINT would faithfully
solve the wrong constraint. The session factory now requires canonical key
tokens to equal the unresolved literal's value. A mismatched pair fails before
store access. This moves the suite to 93 and narrows the claim honestly: the
adapter verifies retrieval relative to an already parsed symbolic request;
open-language parsing into that literal remains upstream and unproven here.

Proof-trust review then demonstrated that even an applicable `no goals` row can
close only a focused subgoal in a truncated extraction. Shape and a terminal
sentinel cannot authenticate the whole proof. Retrieval now reuses the Lean
replay adapter's existing SHA-256 trust root for the committed native
`sample_triples.json`: proof material from that exact extraction is PROVEN;
well-shaped, locally closing but untrusted artifacts remain VERIFIED. The new
completed-subgoal control moves the suite to 94.

Finally, session construction alone did not prevent RETRIEVE from substituting
another alias or unrelated key. A De-Morgan pending literal could retrieve by
its prose title and still bind the same record, leaving the action key as free
policy metadata. RETRIEVE now requires canonical equality with the pending
literal before store access. Exact lookup and deterministic neighborhood
widening operate on that fixed key. The alias-bypass control moves the suite to
95.

Public-boundary review then bypassed the factory by directly constructing the
frozen dataclasses with a forged key. Both RETRIEVE and POINT now recheck that
the pending key equals the unresolved literal's value before doing any work.
The proof trust root also now binds metadata as well as bytes: only the
canonical `lean4` system label can use the pinned Lean extraction digest. A
byte-identical artifact mislabeled as another prover is rejected. These two
controls move the suite to 97.

Five-store review then tested keys that exist only in structural reports. A
unique chain-rule constituent retrieved its decomposition record but could not
bind because owner resolution consulted only corpus, lexicon, and proof views.
Binding now uses explicit precedence: canonical statement views when present;
otherwise a unique decomposition owner; otherwise one uniquely matched
structural-group record. The chain-rule decomposition and iterated-composition
twin-group controls both bind, moving the suite to 99.

The final public-state review forged context rather than the key: an invented
item copied valid De-Morgan aliases and ownership while using an item id absent
from the store. POINT previously trusted that dataclass. It now authenticates
the complete selected record against the authoritative read-only snapshot
before applying match or owner rules. The forged-context control moves the
suite to 100.

Closed-form review then found that “exact” equality was still lexical:
`?0 = *(?1, ?2, ?3)` and `?0 = +(?1, *(?2, ?3))` both reduced to the digit
tokens 0/1/2/3, making two distinct committed shape groups ambiguous. Exact
lookup and pending-key equality now normalize only case and whitespace, keeping
every operator; word tokens are used only for neighborhood fallback. Both
skeletons retrieve and bind distinct group records, moving the suite to 101.

Transaction review then injected a genuine store item directly into public
context. Store membership alone could not prove that RETRIEVE had occurred.
The verifier now mints a session-local HMAC receipt over the canonical key,
query mode, and admitted item ids; POINT requires a valid receipt and exact
store membership. A separate short-key control showed `7` prefix-matching
`IEEE 754`; prefix neighborhood relations now require at least three characters
on both sides, while exact short aliases remain available. Both controls move
the suite to 103. Receipt serialization across process/session restart is not
implemented.

Receipt replay review then used one verifier for two same-key sessions and
copied session A's context/receipt into session B. The original signature did
not distinguish them. Retrieval state now has a random session id included in
every receipt signature; cross-session replay is REFUSED. Copying the complete
state remains the same logical session. The replay control moves the suite to
104.

Symbolic-input review then found exact lookup incorrectly gated by the presence
of ASCII word tokens. Exact alias equality now runs first, so a tokenless
closed-form key such as `¬` can retrieve and bind; only neighborhood fallback
requires lexical tokens. The tokenless exact control moves the suite to 105.

Frame-isolation review then preserved a valid session id and receipt while
replacing the open frame with a `frame_local` frame. Receipt signatures now
also cover the immutable `FrameSpec`, so the transplanted context is REFUSED.
The frame-replay control moves the suite to 106.

## Proof-link integrity lint (v0.5 follow-up)

The retrieval review separated two claims that had previously traveled under
one phrase. A digest can authenticate artifact bytes, but it cannot authenticate
the semantic claim that a cited theorem proves the corpus statement pointing
at it. The first, cheap governance rung is now executable in the merged-graph
validator: artifacts must stay inside the repository, exist, decode as
non-empty theorem-bearing JSON, resolve explicit references (or exactly one
reference-free theorem), and give each `(system, theorem)` identity one
statement owner.

The registered live-data prediction fired: nine statements carry 16 distinct
references, all 16 resolve, and none is multiply owned. Twelve fail-closed test
methods exercise eighteen absent, malformed, escaping, ambiguous, empty,
dangling, and multiply owned cases. The capability-blind control is the important result: an unrelated
gravity statement can cite a structurally valid `BooleanLaws.modus_ponens`
reference and this lint accepts it. The test therefore proves the boundary as
well as the feature. Suite: 111 -> 126. Full theorem-to-statement skeleton
comparison remains prover phase 2; until then, `verified_by` is authenticated
provenance rather than a machine-checked semantic edge.

Adversarial review invalidated the first artifact control: its fixture contained
only a theorem-name string, so the lint had authenticated no proof transition at
all. Parsing is now one shared closed-form operation used by validation and
retrieval; every artifact row carries theorem, tactic, state-before, and
state-after strings, and the selected theorem must close to `no goals`. The
false-association control now cites the real digest-pinned extraction. Review
also reproduced two boundary failures: malformed link shapes passed whenever
optional `jsonschema` was unavailable, and the default CLI could not find its
schema/data from a foreign CWD. The fallback now validates link shapes itself,
and repository-anchored defaults work from any CWD. All three failures are
retained as regressions.

Re-review found two narrower mismatches: whitespace-only proof states counted
as complete, and alternate system labels could evade shared ownership even
though retrieval supports only `lean4`. Completeness now requires nonblank
theorem, tactic, before-state, and after-state fields. Until a second parser is
registered, every non-`lean4` system fails validation. The four blank-field
cases and unsupported-system reproducer are retained.

## Conversational ASK return channel (v0.5 item 10a)

ASK is now a real two-transition protocol over the same generic controller as
proof replay, story composition, frames, and retrieval. A parsed UNKNOWN carries
a closed-form resolution channel (`store` or `user`). `ASK(clarify)` on a
user-private need records a verifier-signed question in persistent runtime
`UserFrame` state and stops the controller as WAITING. The next run accepts only
a return-channel signature bound to session, immutable FrameSpec, owner label,
question id, slot, unresolved literal, canonical key, channel, prompt, and
answer. It clears that exact still-UNKNOWN need and records a signed user
binding; it never asserts the answer into frame/world/corpus truth.

The capability-blind result is load-bearing: a policy sees every public action
field but not the verifier's per-instance secret, so a guessed reply is REFUSED
without mutation. Twenty-five controls additionally reject second-verifier,
post-signature mutation, cross-question/session/frame/owner replay, forged
public question/binding/pending state, stale needs, channel confusion, closed
frames, and all non-reply actions while waiting. The durable store is never
queried by ASK. Suite: 130 -> 155; 209 nodes and every structural report are
unchanged.

`scripts/conversation.py` is the first two-turn golden-chicken revision: “make
it lay eggs” leaves `egg_color` user-private, the controller waits and asks, the
host supplies “silver,” and the resumed session renders “Now the golden chicken
laid silver eggs.” This demonstrates symbolic pause/resume and attributable
session memory, not open-English intent parsing or learned prose. The signature
authenticates the host channel, not the human's real-world identity.

Adversarial review found three gaps. First, a consumed signed answer could be
replayed after public state reinstated the identical need and question. A
verifier-private consumed-request ledger now survives public-state rollback,
with request ids mirrored in user-frame state for audit. Second, unsigned
`Action.dependencies` could be added after reply signing; both ASK transitions
now require none. Third, the original demo began from a fresh empty FrameState,
so its “existing story revision” claim was vacuous. It now begins with the real
accepted three-beat `StoryState`; all beats and its discharged obligation remain
unchanged across both turns and are included in the revised rendering. Each
review reproducer is retained.

Re-review found a transaction-order defect: `_reply` consumed its private nonce
during speculative evaluation, before the controller's goal callback completed.
If that callback raised, no accepted state returned but retry was refused.
Controller termination now has an optional run-level commit hook; completion
and WAITING callbacks run first, then the retrieval verifier atomically commits
all accepted reply ids immediately before `RunResult` returns. The exact
exception-and-retry control proves an uncommitted answer remains usable while a
returned run remains replay-resistant. Suite: 155.

## Physical reference frames (v0.5 item 10b, first cut)

Four source-grounded physics nodes move the corpus 209 -> 213: inertial-frame
definition, Galilean velocity addition, Galilean acceleration invariance, and
a uniformly rotating-frame declaration. Only the rotating statement is scoped;
the two Galilean transformations are claims *about* relationships among frames,
not claims local to one frame. The rotating declaration suspends the explicit
inertial-frame criterion and admits centrifugal/Coriolis corrections locally.

The two registered predictions split. P-CF3 fired exactly: Galilean velocity
addition and `algtop.homology.chain_rank_nullity` share the typed skeleton
`?0:V = +(?1:V, ?2:V)`. P-CF2 missed at shape, typed, family, aliased, and
mirror levels. The miss is load-bearing: rotating dynamics is honestly a
three-term additive correction; cartoon gravity is honestly a temporal
liveness rule. Their commonality lives in scope metadata and executor rules,
which the signature matcher deliberately ignores. Rewriting either template
to force a twin would erase the result.

Matcher counts move 28/29/28/30/5 -> 29/30/29/31/5, entirely from the new
Galilean pair; mirror remains 5 and ladder violations remain zero. Decomposition
reports 185/213 statements with known forms and mean groundedness 0.762.
Specialization moves 626 -> 655 edges (566 cross-discipline). All 29 new edges
touch Galilean addition or the rotating-frame additive law; their cheapest
members are reasonable additive-arity specializations, while the costlier tail
remains analogy-like and is not counted as proof of physics transfer.

The slice also resolves the frame-id ambiguity exposed by the first scoped
nodes. `scope.frame` now resolves to the scoped declaration node with that same
`statement_id`; missing, unscoped, and assertion-owned ids fail validation.
This uses declaration nodes as the minimal frame registry and defers a second
artifact until metadata duplication demonstrates a need. Suite: 155 -> 158.

## Owned frames and visibility-derived false belief (v0.5 item 10c)

P-CF1 fires without a new epistemic verdict. `scope.owner` is the only corpus
schema addition: an owner-scoped Sally belief declaration and an unscoped
post-move world assertion validate in the merged graph. Runtime `FrameEvent`
records explicit effects plus `witnessed_by`; placement reaches Sally, Anne,
and world, while movement reaches only Anne and world. The resulting query is
Sally=basket and world=box. World also REFUTES basket because movement carries
both denial of the old location and assertion of the new one.

Eight focused controls cover the acceptance path, Anne's true belief,
unwitnessed-event visibility forgery, observed-event idempotence/collision,
unowned event refusal, persistent owned-frame close refusal, runtime/corpus
namespace separation, and malformed owner/event metadata. Missed event ids are
recorded without hidden effects, preventing later witness-set rewriting.

The corpus pair also forms a typed LOCATION twin; that is content evidence,
not theory-of-mind evidence. Counts move 213 -> 215 nodes and
29/30/29/31/5 -> 30/31/30/32/5. Specialization remains 655. Retrieval grows
715 -> 723 items. The suite moves 158 -> 173. ASK bindings deliberately remain
session-long; owned FrameState beliefs persist until a witnessed event
supersedes them. Unifying those two stores and nested belief frames remain open.

Adversarial review found three coupled representation defects. A witnessed
event filtered only `state.asserted`, leaving declaration-backed beliefs stale;
the validator allowed an assertion to introduce owner when its declaration had
none; and every positive effect silently replaced all same-predicate values,
including non-functional traits. The corrected state records superseded
declaration ids, declaration nodes are the sole origin of corpus ownership,
and `FrameEvent.functional_predicates` makes replacement explicit and
validated. Exact declaration-backed movement, assertion-owner introduction,
multi-valued trait preservation, and invalid functional markers are retained.
Independent re-review found two additional coherence holes: explicit
`owner: null` bypassed the dependency-free schema fallback, and an event could
carry both polarities of one atom with tuple-order semantics. Owner presence is
now distinguished from omission, and contradictory event effects fail during
`FrameEvent` construction. Both exact attacks are permanent regressions.
A final review found the neighboring order-dependence: one event could assign
two positive values to the same declared functional key. Construction now
requires a unique positive target per subject and functional predicate while
still permitting the explicit old-value denial plus new-value assertion used
by movement events.
## Optional WordNet retrieval store (v0.5 item 10d)

P-CF6 tests whether an external lexical graph increases request-term coverage
without changing symbolic truth. `scripts/wordnet_eval.py` fixes eight held-out
terms and expected corpus owners. The five committed stores score 0/8; the
Open English WordNet 2025 same-synset bridge puts the expected owner in context
for 8/8. Safe binding is 7/8: `perseverance` has two supporting synsets and is
refused without a sense cue. Across the same eight actual RETRIEVE→POINT (or
ambiguity-refusal) paths the frame executor changes 0 verdicts and 0 evidence
tuples. A capability-blind injected frame mutation is detected 8/8.

The external archive (SHA-256
`7d749f6e2c39e6970e4997839dcf6e42fd281f3c2fae0171d2192bae8cfa4b51`)
contains 107,519 parsed synsets and 127,311 indexed entry lemmas. It is never
copied into git. Each dynamic retrieval record is `empirical`, includes the
archive digest as provenance, and remains weaker than adjacent corpus/proof
records. Exact and token-neighborhood project matches run first. A unique
same-synset bridge may POINT-bind; an ambiguous bridge only expands context.
The five-store absence control is object-identical when the optional path is
missing. This is lexical coverage, not proof and not general semantic search.
The regression suite moves 173 -> 183.

Adversarial review found that the first implementation pooled senses and the
first verdict counter compared an untouched frame to itself. The corrected
binding rule requires one supporting synset (and one sense for a bare lexical
binding); the corrected adjudicator exercises the verifier and keeps the 7/8
safe-bind result public.
Re-review found two failure-path defects: WordNet ambiguity could shadow an
existing exact project alias during POINT, and the evaluator crashed when a
valid archive missed. The pre-WordNet binding contract now runs first for
project items; a fixture where the same item is both exact and lexically
bridged is retained. Missing results now remain reportable failed
adjudications.


## Masked skeleton modeling (10e): a stabilizer, not a lever -- and a seed correction

BERT's masked-LM objective transposed to structure: mask one tree node,
recover it by pointing into a candidate bag (pretrain_maskskel.py); the
pretrained encoder (embeddings, recurrent path cell, transformer, pointer
query) warm-starts the recurrent analogy arm via --init-encoder.
Pretraining data was ONLY trained-depth trees (the P-CF5b contamination
control). 150k trees, 3 epochs, 51.8% held-out masked recovery, 137s.

| arm | seed | test | depth OOD |
|---|---|---|---|
| cold recurrent (committed v0.4) | 0 | 1.000 | 0.226 |
| cold recurrent (new) | 1 | 1.000 | **0.087** |
| warm (maskskel init) | 0 | 1.000 | 0.215 |
| warm (maskskel init) | 1 | 1.000 | 0.187 |

**Adjudication of P-CF5a -- PARTIAL, and the honest reading cuts both
ways.** In-distribution is at ceiling everywhere, so any effect is OOD by
construction. The warm mean (0.201) exceeds the cold mean (0.157), but
the difference (+0.044) is smaller than the cold arm's own seed spread
(0.139), so NO mean-improvement claim survives the no-single-seed rule at
n=2. What the data does support: pretraining collapsed the seed spread
from 0.139 to 0.029 and lifted the weak seed by +0.100 -- masked skeleton
modeling is a **variance stabilizer**, not a wall-mover. P-CF5b FIRED:
the control held (no deeper exposure anywhere in pretraining).

**The correction that matters more than the experiment:** cold seed 1 at
0.087 shows the committed 0.226 was a favorable seed. The recurrent arm's
honest 2-seed statement is **0.16 +/- 0.07**. The v0.4 fork VERDICT
stands -- both cold seeds still beat lookup (0.014) and curriculum
(0.006) by an order of magnitude, so iteration-over-exposure is intact --
but "0.226" as a point estimate is retired; the wall's height is noisier
than one seed made it look. This is the house single-seed rule doing
exactly what it exists to do, to our own headline number.

## Live Lean search (v0.6 item 1, capability-blind rung)

The v0.5 proof demo replayed authenticated, committed transitions. This run
replaces replay with live PyPantograph tactic application and puts bounded
breadth-first branch search in the same domain-neutral controller module used
by the other action adapters. The public state contains only a verifier-minted
opaque handle and rendered goal; mutable Lean goal objects remain private.

Held-out target: ``forall (P Q : Prop) (h : P ∧ Q), Q ∧ P``. Its theorem name
is absent from all 155 phase-1 extraction rows. The capability-blind policy is
a fixed, unranked ten-tactic bag, repeated at every state; it is deliberately
not presented as a learned or general enumeration policy.

| arm | solved | expanded states | distinct states | proposals | accepted / rejected |
|---|---:|---:|---:|---:|---:|
| full fixed palette | yes | 9 | 12 | 86 | 11 / 75 |
| no ``h.left`` / ``h.right`` | no (exhausted) | 10 | 10 | 80 | 9 / 71 |

The solution is ``intro P Q h`` → ``constructor`` → ``exact h.right`` →
``exact h.left``. Three ``clear h`` proposals are accepted by Lean but sit
outside the solution path: the search genuinely abandons legal dead branches.
The projection ablation makes the two proof-producing actions load-bearing.

The first registered run missed. With only bare ``intro``, Pantograph rendered
inaccessible names ``P✝``, ``Q✝``, and ``h✝``; both arms exhausted after five
states (45 / 35 proposals). P-LS2 remains recorded as missed. P-LS6 was then
registered before adding ``intro P Q h`` and fired with the table above. The
lesson is an interface result, not a post-hoc success edit: pretty-printed
state text is not necessarily a callable tactic vocabulary.

This clears the live-application, blind-baseline, backtracking, and unseen-chain
rungs. It does not clear v0.6's learned-ranking gate, project-backed imports,
or a benchmark solved-rate claim. On native Windows, PyPantograph 0.3.15's
project loader currently calls POSIX ``printenv`` during ``LEAN_PATH``
discovery; base ``Init`` RPC is live, but the extracted Boolean-laws project
is not yet a live-search environment.

Pre-commit adversarial review found three boundary defects, all fixed with
regressions: eager tuple conversion could materialize an unbounded candidate
bag before enforcing the proposal budget; ignored extra tactic arguments could
change fingerprints and bypass duplicate pruning; and deduplicating only by
rendered goal discarded histories that a learned policy may legitimately use.
Candidate streams are now consumed only up to budget, tactic actions accept
exactly one named argument, and the Lean search key retains tactic history.
A re-review found that solved children were returned before entering the
distinct-state set (11 reported instead of 12) and that the source pin omitted
the post-checkout submodule update; both the metric and reproduction recipe are
corrected here rather than preserving a favorable undercount.

## Tiny tactic ranking (v0.6 item 1, learned rung)

The learned residual is intentionally narrow. A 27,688-parameter byte-GRU
reads at most the final 512 UTF-8 bytes of a rendered proof state and ranks
eight tactic schemas. It cannot apply a tactic, certify a proof, enumerate a
branch, synthesize a binder, or change the candidate vocabulary. Those remain
the live verifier and symbolic controller's work.

Training uses 60 atomic rows mapped from the 155 committed transitions;
multi-tactic blocks and tactics outside the bounded schema set are excluded.
Four complete theorem identities (16 mapped rows) are held out. Three cold
seeds use the same split. The capability-blind controls are the most-frequent
training label and independently shuffled training labels.

| seed | held-out top-1 | shuffled top-1 | live nodes | live proposals | no-projection |
|---:|---:|---:|---:|---:|---|
| 0 | 0.8125 | 0.250 | 8 | 71 | exhausted, 10 / 80 |
| 1 | 0.8125 | 0.375 | 7 | 63 | exhausted, 10 / 80 |
| 2 | 0.8125 | 0.375 | 7 | 61 | exhausted, 10 / 80 |
| global frequency order | 0.4375 | — | 7 | **64** | not rerun (same projection removal) |
| arbitrary palette | — | — | 9 | 86 | exhausted, 10 / 80 |

P-TP1 through P-TP4 fire against their registered controls. Learned ordering
reduces live proposals from the arbitrary palette's 86 to a three-seed mean of
65.0 at the same 64-state / 512-proposal budget. Every seed finds the same
four-step kernel-checked proof. Each
checkpoint is 114,433 bytes, far below both the 1 MiB registered ceiling and
the project's 64 MB aspiration.

**Corrective P-TP5 MISSED; live learned-gain claim retracted.** Review asked
the cheapest stronger question: what if the training-label frequencies rank
the same palette globally, with no access to the current state? That policy
solves in 64 proposals. Two learned seeds beat it (63, 61), one loses badly
(71), and the learned mean (65.0) is one proposal worse. There is no
three-seed live efficiency gain attributable to state-conditioned weights.
The 86→65 comparison measured a weak arbitrary ordering control. The 0.8125
theorem-held-out classification result remains real, as do the shuffled and
projection controls, but it did not translate into a mean search win here.

The important limitation is breadth. The live palette is ten concrete tactics
grouped into eight schemas, the theorem is one small `Init` proposition, and
the all-data checkpoint has seen only 60 usable states from 16 Boolean-law
theorems. Stable seed agreement does not turn this into a general prover. The
result establishes something narrower: the tiny model learns held-out schema
regularities, while a one-table frequency prior is at least as effective on
this single live proof. Next evidence must add project imports, many
held-out theorems, solved-rate curves at fixed budgets, and eventually action
choice beyond `GEN(lean_tactic)`.

Pre-commit review found that the first runner serialized the earlier blind
number instead of recomputing it beside each live experiment. The number was
correct here, but the comparison path was not self-auditing and could drift
under another budget. The runner now executes blind search in the same live
invocation and records its full trace counts. Review also found that a default
non-live run could overwrite the canonical live artifact; live and non-live
defaults now have distinct paths. Both attacks are permanent regressions.
Re-review then found the missing frequency-ranked live control; it beat the
learned mean and forced the public P-TP5 miss above. This is why capability-
blind baselines are run before model conclusions, even when the model metric
itself looks strong.

## Maintained user frames (v0.6 item 2)

The v0.5 ASK demo proved one pause and signed return. The v0.6 runtime retains
that verifier and accepted state across goals. Two owners begin from the same
public golden-chicken story; Alice binds `egg_color=silver`, Bob binds
`egg_color=blue`, and their renderers diverge while both copies of the public
story and both `frame.asserted` tuples remain byte-for-byte unchanged. This is
the release gate's maintained multi-turn demonstration, not two independent
prompt wrappers.

A third turn tests correction rather than accumulation. Alice reopens the same
UNKNOWN and replies `copper`. Her session id and story beats remain fixed;
both signed answers stay in her user-frame history; the silver request id moves
to an explicit superseded ledger; rendering selects copper. Supersession is
not trusted merely because its id appears in public state: `commit_run` records
it in verifier-private state, and a regression deletes the public marker and
new binding yet still cannot resurrect the old signed answer.

P-CR1–P-CR3 fire. The honest boundary is restart: bindings have an explicit
`session` lifetime, but signatures and the authoritative supersession ledger
are process-local. Serializing dataclasses without a key-lifecycle protocol
would create plausible-looking but unauthenticated memory, so durable resume
remains open rather than silently pickling the secret.

Adversarial review found that authenticating the bindings being revoked was
not enough: the first implementation still selected *which slot* to revoke
from forgeable public metadata. The exact current-request cross-slot forgery
now has a regression. `commit_run` derives the slot only from the authentic
new binding, then revokes only authentic older bindings for that slot. The
second review reproduced both forgery variants and found no remaining defect.

## Corpus-grounded analogy (v0.6 item 5)

The first grounded lane composes two facts already in the audited graph. A:B
is one committed cheapest-specialization edge; A:C is one typed twin crossing
disciplines. The transfer renames B's surviving slots into C's vocabulary,
forming D, and then asks the specializer afresh whether C:D holds. Rows are
admitted only when bindings are unambiguous slot renames plus numeric
substitutions and D is absent from every authored template.

That produces 40 quadruple rows spanning six source and six target disciplines,
but only one structural family (the ratio skeleton) and five distinct D
equations. All five are novel and every row is independently specialization-
accepted. The full symbolic resolver is 1.000 exact by checked construction.
Crucially, a capability-blind rule—take the one number newly visible in B and
replace C's last slot—also scores **1.000**. This first lane is therefore too
regular to test learned analogy. Copying C and retrieving the nearest authored
template score 0.000 exact, but review correctly identified those as novelty
sanity checks forced by admission, not capability baselines; nearest mean
character similarity is 0.773. The specialization ledger is load-bearing:
replacing it with an empty control yields zero quadruples.

The released `analogy_maskskel_s0` checkpoint is missing 16 literal corpus
tokens including the equality head. The evaluator derives that refusal from
the loaded vocabulary (a complete synthetic vocabulary control returns
AVAILABLE) rather than hard-coding it. For the legitimate learned
residual, the equality shell remains symbolic and the checkpoint sees
normalized A/B/C right-hand expression trees using only its exact training
vocabulary. Its exact score is **0.000**, versus 1.000 on its synthetic heldout
task. Retrospective P-CA3 is supported as a negative result: five learned synthetic
whole-tree transforms did not teach numeric slot specialization, even though
both tasks share the pointer realization mechanism. Because the blind baseline
solves this lane, the zero is a domain-gap observation, not evidence that the
corpus task is intrinsically hard.

P-CA1–P-CA4 are retained as retrospective labels: they were written in the
working tree before the run but not committed separately, so there is no
auditable preregistration and the ledger does not call them predictions. The
observed results meet the modest release gate—one
cross-discipline recombination whose absent output is checkable—but not the
roadmap's broader split ambition. Family holdout is refused because only one
family survives the strict admission rules; literal-vocabulary evaluation is
refused because the fixed checkpoint vocabulary has no honest unknown token.
The next grounded dataset must add compound-expansion source leaves and enough
families to train and hold out families separately.

## Visual-structure release-gate adjudication (v0.6 item 8)

The release gate permits either the first experiment or an evidence-backed
deferral. v0.6 takes the deferral. A repository-wide inventory found no SVG or
TikZ assets, no diagram renderer, no source-scene-graph schema, and no exact
geometry verifier. README, design, roadmap, and blog text discuss the proposed
lane; the only corpus occurrence is prose explaining why a three-variable
information diagram can mislead. In other words, none of V1's ground-truth
layer exists yet.

The protocol requires the source graph and deliberately inconsistent diagrams
before the parsed-vector and raster arms, because those artifacts define both
the oracle ceiling and the verifier ablation. Building all four together just
to satisfy a release checkbox would make the tests self-confirming. P-V1–P-V4
remain registered and unadjudicated. The next milestone is intentionally
non-neural: render one right-triangle family deterministically, preserve its
slot-to-element graph, generate one controlled-invalid counterpart, and prove
the exact geometry checks distinguish them. Model comparison begins only after
that foundation survives review.

## Visual oracle layer: the deferred foundation, built (v0.7 item 8, steps 1-5)

The v0.6 deferral named five missing artifacts. All five now exist under
`experiments/visual/`, and none of them contains a weight: this is steps 1-5
of item 8 only. **P-V1-P-V4 in `docs/DESIGN-visual-structure.md` remain
REGISTERED and UNADJUDICATED** — they compare model arms, and step 6 has not
been built.

Seven predictions (P-VO1-P-VO7) were committed in
`experiments/visual/__init__.py` at `c79eade`, before the run that judges
them, specifically so they would not repeat the v0.6 analogy retraction in
which predictions written in an uncommitted tree had to be downgraded to
retrospective labels.

Protocol: `N = 240` seeded valid right triangles (`--seed 11`), one
controlled invalid per class across six classes, 1,680 instances, three
render styles. Regenerate with
`python -m visual.genvisual adjudicate --n 240 --seed 11` from
`experiments/`.

### Verdict: seven of seven fired

| prediction | claim | result |
|---|---|---|
| P-VO1 | verifier accepts every seeded valid | 240/240 — **fired** |
| P-VO2 | rejects every controlled invalid, at exactly its registered check | 1,440/1,440, matrix diagonal — **fired** |
| P-VO3 | every gated check ablates into a specific escape | 6/6 checks — **fired** |
| P-VO4 | render → parse → verify is exact | 5,040 round trips — **fired** |
| P-VO5 | slot ids constant under parameter change | 1 id set, 1 role map — **fired** |
| P-VO6 | the two non-gated checks are verdict-redundant | 0 verdict changes; see correction C1 — **fired, on a narrower base than the wording implies** |
| P-VO7 | no capability-blind surface baseline solves a class | max balanced accuracy 0.742 across all three styles — **fired** |

### The ablation is what makes the verifier non-vacuous

Six checks are gated. Each invalid class is caught by exactly one of them,
and disabling that one check lets all 240 of its class through while the
other five classes stay 100% rejected and all 240 valids stay accepted:

| disabled check | class that escapes | escapes | other classes still rejected | valids still accepted |
|---|---|---:|---|---:|
| `incidence` | `edge_disconnected` | 240/240 | yes | 240 |
| `topology` | `hypotenuse_retargeted` | 240/240 | yes | 240 |
| `right_angle` | `right_angle_epsilon` | 240/240 | yes | 240 |
| `leg_lengths` | `leg_length` | 240/240 | yes | 240 |
| `nondegenerate` | `degenerate_zero_leg` | 240/240 | yes | 240 |
| `right_angle_slot` | `right_angle_mislabeled` | 240/240 | yes | 240 |

The leave-one-in dual is the same result read from the other side: each check
enabled *alone* rejects exactly 240 of the 1,440 invalids — its own class,
one sixth — with zero false rejections, and the six together reject all
1,440. The checks partition the negative set rather than overlapping on it.

An ablation is only readable if disabling one check cannot silently mute
another, so the checks report nothing about relations they cannot evaluate
and the complete registered slot inventory is a *precondition* that raises
rather than a check that votes. Every such silent branch is therefore
unreachable for a graph that got through the door: each check either
evaluates its relation or the graph never reached the verifier. The same
reasoning enforces the parameter contract — with `p == q` the equal-length
near-miss would be collinear with leg a and the right-angle break would fire
`nondegenerate` too, so out-of-contract parameters raise instead of scoring.

That diagonal did not come for free, and two design decisions bought it:

- **The right-angle break preserves both leg lengths exactly.** A
  perpendicular nudge would have changed the leg's length too, so the length
  check would have co-detected it and neither check could have been shown
  load-bearing. Instead the leg direction `v = (-q, p)` is replaced by
  `w = (q, p)`, which has the identical squared length `p^2 + q^2` and makes
  an exact angle of `2*atan(q/p)` with it. Over the direction pool that is a
  1.53°-16.26° near-miss with no floating point anywhere.
- **The degenerate class moves its own claim.** A zero-length leg whose claim
  still asserted a positive length is caught by the length check; adjusting
  the claim with the figure produces a scene that agrees with its own
  description and still is not a triangle, which is precisely what a
  nondegeneracy check is for. It is the only class permitted to touch the
  claim, and the mutation record says so.

Two further checks are implemented and deliberately **not** gated:
`pythagorean` (`|hyp|^2 == |leg_a|^2 + |leg_b|^2`) and `hypotenuse_claim`.
Both are implied by the gated set. Gating them would have given two classes a
second detector and vacated the ablation argument for the checks that earn
their place. **Six checks, six classes, no decoration.**

P-VO6 fired, but adversarial review showed its wording claims a wider
evidential base than it has, and the correction is attached to the
registration rather than folded into it (correction C1). The derived set is
a *superset* of the gated set, so a verdict can only move accept → reject;
every invalid is already a reject, and "never changes a verdict" is a
theorem there, not an observation. Only the 240 valids could ever have
falsified it. The report now also carries the numbers that do have content:
the derived checks fire on 480 of the 1,440 invalids — they are live
assertions, not dead code — and in 0 of those cases does one fire without a
failure of the specific gated check that implies it (`right_angle` +
`incidence` for `pythagorean`; those plus `leg_lengths` for
`hypotenuse_claim`). That, rather than the verdict count, is the evidence
that the exclusion was correct.

### Round trip and the anti-erasure control

`parse_svg(render_svg(g, style))` equals `normalize(g)` exactly for all 1,680
instances in all three styles, and the verifier's verdict *and its
failing-check list* are identical on source and parsed graphs — the parser
preserves violations, not just valid figures. The stronger control is that
`render_svg(parse_svg(svg), style)` reproduces `svg` byte for byte in
5,040/5,040 cases: normalization drops background, colours, fonts, text
labels, angle-marker path data and attribute order, and if any of that had
carried a relation the scene graph does not, the re-render could not
reconstruct the bytes.

### Capability-blind controls, including one on ourselves

P-VO7 fits three surface baselines on the valid corpus and scores them on
that same corpus, so their false-positive rate is zero by construction and
the reading is maximally favourable. Every render style is scored, not just
the default, because byte length is style-dependent: the maxima across all
three are 0.742 for the novelty rule and 0.848 for an oracle-tuned
threshold. Balanced accuracy on `plain`, novelty rule (oracle-tuned
threshold in parentheses):

| baseline | r.a. epsilon | leg length | disconnected | retargeted | degenerate | mislabeled |
|---|---|---|---|---|---|---|
| element count | 0.500 (0.500) | 0.500 (0.500) | 0.500 (0.500) | 0.500 (0.500) | 0.500 (0.500) | 0.500 (0.500) |
| SVG byte length | 0.500 (0.521) | 0.535 (0.621) | 0.508 (0.565) | 0.515 (0.558) | 0.638 (0.802) | 0.523 (0.544) |
| max coordinate | 0.579 (0.510) | 0.740 (0.533) | 0.627 (0.508) | 0.500 (0.500) | 0.623 (0.610) | 0.500 (0.500) |

Element count is at chance on every class because every mutation preserves
the element inventory; `hypotenuse_retargeted` and `right_angle_mislabeled`
are invisible to coordinate magnitude because neither changes one. Nothing
reaches 1.000, so the negative set is not a byte-counting exercise — but
`degenerate_zero_leg` at 0.802 under an oracle threshold (0.848 on the
`sparse` style) is the softest class and is filed in the BACKLOG as the
first thing to harden before step 6 reports a learned number.

**A control that could not see, corrected.** The first implementation of the
`coord_magnitude` feature ran its number regex over the whole SVG document
and matched the `2000` in the `http://www.w3.org/2000/svg` namespace URI. It
therefore returned the same constant for every instance and scored a clean
0.500 on all six classes — a baseline that "confirmed" the invalid set was
hard by being blind. It was repaired to read numbers only from numeric
attribute values before the reported run, which raised its best cell from
0.500 to 0.740. The uncorrected version would have made P-VO7 fire for the
wrong reason; recording it here rather than quietly fixing it is the point.

### What adversarial review found

Mandatory pre-commit review was run by an independent agent with no stake in
the result, and it found two defects that the 1,680-instance corpus could
not have surfaced, because the corpus never produces the inputs that trigger
them:

- **The verifier accepted a broken figure.** No gated check audits the acute
  angle annotations, and nothing resolved annotation or edge references, so
  an angle pointing at a nonexistent vertex — with a nonsense `measure`
  string — passed well-formedness, round-tripped through the SVG, and
  verified `ok`. Now refused at the door, not gated as a seventh check:
  no controlled class exercises it, and a check without a class is exactly
  the decoration this layer is built to avoid.
- **"No check can be silently muted" was a docstring, not a property.** An
  edge naming a nonexistent vertex made `incidence` skip its relation; with
  `topology` ablated the same graph verified `ok`. Reference resolution is
  now a precondition, and `verify` enforces it at the verdict boundary and
  raises rather than returning a verdict — a graph whose references do not
  resolve is not a figure that failed a check, it is not a figure.

Neither changes any published number: both were measured at 0 occurrences
across all 1,680 instances. That is the point worth keeping. The ablation
result was correct and the argument supporting it was not yet sound, and a
corpus that only ever contains well-formed inputs cannot tell you which is
which. Review also corrected P-VO6's evidential base (C1), relabelled P-VO5
as a design invariant (C2), scoped P-VO3 to separability rather than
completeness of the check set (C3), extended P-VO7 to all three styles, and
caught a false claim in this package's own exactness paragraph.

### What step 6 still needs

The oracle layer supplies a source graph, an SVG, a normalized parse, exact
verdicts with element-level localization, mutation records, and md5-stable
per-figure splits. It does **not** supply: raster rendering, a parameter-
matched pixel encoder, tokenization of the normalized tree, the
shuffled-structure control pairing correct pixels with a wrong scene graph,
style/family/structural-OOD split definitions beyond the single
right-triangle family, or any training loop. Those are step 6, and P-V1-P-V4
stay registered until it runs.

## Depth consumers: recurrence belongs at the address boundary (v0.6 item 4)

The earlier fork established a mechanism-level result: one shared GRU cell
walked over tree-path levels extrapolated beyond trained depth, while lookup
addresses and additional curriculum exposure did not. This matrix tested the
remaining hypothesis that the pointer query and decoder memory were
depth-naive consumers of that recurrent address.

The final protocol uses the same generated dataset and paired seeds for all
arms: 50,000 depth-2/3 training rows, 5,000 validation rows, 5,000 held-out
transformation/skeleton combinations at trained depth, and 3,000 generated
depth-4/5 OOD rows. Fixed capacity limits retain 2,450 OOD rows, so the metric
below is explicitly **conditional depth-OOD exact**: depth 4 retains
1,392/1,464; depth 5 retains 1,058/1,536. Twelve rows exceed the input limit and
538 the target limit. No excluded row is silently scored as success.

| consumer arm | parameters | trained-depth exact (s0/s1/s2) | conditional depth-OOD exact (s0/s1/s2) | OOD mean ± population SD |
|---|---:|---|---|---:|
| recurrent address only | 1,481,987 | 1.000 / 0.9996 / 1.000 | 0.284 / 0.171 / 0.134 | **0.196 ± 0.064** |
| recurrent query | 1,581,059 | 0.9998 / 0.9998 / 0.9998 | 0.186 / 0.204 / 0.146 | 0.179 ± 0.025 |
| recurrent memory | 1,581,059 | 1.000 / 0.9998 / 0.9998 | 0.073 / 0.053 / 0.119 | 0.082 ± 0.027 |
| recurrent query + memory | 1,680,131 | 1.000 / 0.9998 / 1.000 | 0.030 / 0.054 / 0.033 | **0.039 ± 0.011** |
| one-shot level-aware MLP | 1,680,133 | 1.000 / 1.000 / 1.000 | 0.131 / 0.134 / 0.162 | 0.142 ± 0.014 |

The registered materiality threshold was 0.15 absolute mean gain plus at least
two paired-seed gains of 0.15. **P-DC1 missed:** the both-consumer arm loses to
address on every seed and by 0.157 mean, even though all shallow seeds clear
the 0.99 floor. **P-DC2 missed:** neither query nor memory has a material mean
gain or a material paired-seed win, and both is weaker than either single
consumer. **P-DC3 missed:** the MLP is within two parameters as required, but
both recurrence beats it on zero seeds and loses by 0.103 mean. P-DC4's
fail-closed protocol gate is satisfied.

Teacher-forced diagnostics show this is not just whole-sequence compounding.
Address-only averages 0.813 accuracy on B-structure tokens, 0.910 on C-leaf
copy, and 1.000 on EOS. Query recurrence moves those to 0.790 / 0.874 / 1.000.
Memory recurrence preserves B-structure at 0.799 but drops C-leaf to 0.705 and
EOS to 0.913. Both consumers reach 0.731 / 0.677 / 0.997. The matched MLP sits
between them at 0.776 / 0.772 / 1.000. The consumer layers are not repairing a
depth-naive interface; they are perturbing an address representation that the
pointer already knew how to copy from.

The safety result is separate from the architecture verdict. Two pre-correction
runs ended in identical Windows bugchecks at the final-evaluation boundary
with `nvidia-smi` showing 15,760/16,303 MiB (15.39/15.92 GiB). P-DC5 remains
publicly retracted: clearing the CUDA cache before measuring peak allocated
tensors made its promised sub-12-GiB figure unable to observe the crash state.
P-DC6 and P-DC7 replace it with logical batch 192 accumulated through
64-example microbatches, evaluation batch 32, a 70% allocator cap, reserved and
whole-device telemetry, atomic outputs, and an absolute 80% device guard. Both
fired across all 15 rows. Maximum reserved memory was 5,028,970,496 bytes,
maximum whole-device footprint 6,387,466,240 bytes, and final evaluation added
at most 2,097,152 bytes over the train/validation device high-water mark.

Post-run integration exposed a provenance edge rather than a model result:
the raw implementation digests bound Windows working-tree bytes with mixed
LF/CRLF endings created by patching, while rebase checked out the same Git
content with uniform CRLF. Exact raw bytes remain the first analyzer gate.
`depth_source_manifest.json` is an explicit reviewed bridge from each recorded
runtime digest to the canonical LF digest at clean run commit `25db073`; the
fallback fires only when both sides match, and forged/missing bridge controls
refuse. Future runs should bind Git blob ids or canonical text hashes at launch
so checkout policy never needs a post-run bridge.

**Verdict:** preserve recurrence in address construction and freeze the
consumer expansion. “Iteration generalizes” remains supported at the address
boundary; “add recurrence wherever depth is consumed” is refuted. Next work
belongs at the interface and evaluation boundary: score all generated OOD
rows, localize capacity/decode failures by depth and step, add non-root and
composed transformations with shortcut controls, and test another shared
iterative mechanism before making a GRU-specific claim.

## Corpus analogy becomes a real split (v0.7 item 5)

The v0.6 lane reported its own vacuity: 40 rows, five distinct targets, one
ratio family, and a capability-blind rule — take the one number newly visible
in B and overwrite C's last slot — scoring **1.000**. This is the replacement.
No model is trained here; the split and the ceiling table are the slice, and
the model arm runs later against these ceilings as its bar.

### What changed in the construction

v0.6 admitted a row only when every binding was a bare slot rename or a
number, which is why compound expansions were excluded and why one family
survived. The unlock is that a compound expansion does not need a counterpart
in C's vocabulary, because **B is in the input**: its leaves are pointable
where they stand. D is B rewritten into C's vocabulary for the slots the twin
alignment covers, with expansion leaves carried verbatim, and the admission
gate is literal rather than argued — every token of D must occur in
`A <sep> B <sep> C` or the row is refused.

That single gate decided three questions that would otherwise have been
matters of taste:

- **head-identity collapses are refused** (4 rows), because the collapse
  *removes* the node from B, so the element it binds (`FALSITY`, `EMPTYSET`)
  appears nowhere in the input and would be conjured from `HEAD_ALGEBRA`;
- **arithmetic identities decide a representation question.** Substituting the
  pattern into C re-inserts `*(1, …)`; B, which is what the corpus writes, does
  not have it. B's form wins because a `1` the matcher supplied is not
  pointable. Fixing this moved the build from 581 to 914 rows — the earlier
  construction was refusing its own valid rows;
- **`=` orientation** is normalized away in the cross-check, because
  `Search.gen_direct` matches equalities in both directions.

Both constructions — specialize C directly, and translate B — are computed for
every row and must agree modulo those two normalizations. 20 rows still
disagree and are refused rather than explained.

### The split

914 admitted rows collapse to **398 distinct targets** (2.30x, against v0.6's
8.0x) over **11 typed families** and **10 untyped shapes**, 13 source and 15
target disciplines; **376 of 398** carry at least one compound-expansion leaf,
the thing v0.6 could not represent at all. Every D is specializer-accepted from
C under the same acceptability bar edge reporting uses, absent from every
authored template, and absent from its own input as a token sequence.

| family (typed skeleton of A and C) | n | disc. | example D |
|---|---:|---:|---|
| `?0:V = *(?1:P, ?2:V)` | 142 | 2 | `*(INERTIA, RESPONSE) = *(AMOUNT, CONSTANT, TEMPERATURE)` |
| `?0:V = *(?1:P, ?2:V, ?3:V)` | 85 | 2 | `*(PRESSURE, VOLUME) = *(CONSTANT, BASE, HEIGHT)` |
| `?0:V = +(?1:P, *(?2:P, ?3:V))` | 55 | 4 | `+(*(2, COEFFF, DU, DV), *(COEFFE, ^(DU, 2)), *(SLOPE, ^(DV, 2))) = ^(LINEELEMENT, 2)` |
| `?0:V = *(?1:V, ?2:V)` | 51 | 3 | `*(PARTONE, PARTTWO) = *(AMOUNT, CONSTANT, TEMPERATURE)` |
| `?0:V = *(?1:V, inv(?2:V))` | 30 | 5 | `CONDITION = *(2, EDGES, inv(INPUTPERTURB))` |
| `?0:V = +(?1:V, ?2:V)` | 14 | 2 | `2 = +(RELATIVE_VELOCITY, FACES, neg(EDGES))` |
| `?0:V = *(?1:P, ?2:V, +(?3:V, ?4:V))` | 12 | 2 | `AREA = *(+(VALUELEFT, neg(MEANREWARD)), inv(STDREWARD))` |
| `?0:V = *(?1:P, EXP⟨neg(*(?2:P, ?3:V))⟩)` | 3 | 3 | `PRESENT = *(FUTURE, EXP(neg(*(BARRIER, inv(*(GASCONST, TEMPERATURE))))))` |
| `?0:V = *(+(?1:V, neg(?2:P)), inv(?3:P))` | 2 | 2 | `STD = *(+(neg(CENTER), pm(SQRT(DISC))), inv(*(2, COEFF0)))` |
| `?0:V = MEET⟨?1:P, ?0:V⟩` | 2 | 2 | `SETA = MEET(SETA, JOIN(SETA, PROP2))` |
| `?0:V = neg(LOG⟨?1:V⟩)` | 2 | 2 | `SURPRISAL = neg(LOG(SIGMOID(*(BETA, +(LOGRATIOCHOSEN, neg(LOGRATIOREJECTED))))))` |

Family is the matcher's own `typed` skeleton, so "the families are
non-isomorphic" is true by definition and therefore worthless as evidence. The
number that can fail is the **untyped** one: 11 typed families collapse to 10
head/arity shapes, because `*(?1:P, ?2:V)` and `*(?1:V, ?2:V)` differ only in a
slot class. That one collision turns out to explain every ceiling below.

Three holdout files, cut on three different keys, deterministically and without
a seed — families and disciplines alternate in descending-size order, and the
vocabulary holdout grows from the rarest target token upward to a declared 20%.
There is nothing to re-roll:

| holdout | train | held | key | held keys |
|---|---:|---:|---|---:|
| family | 243 | 155 | typed skeleton | 5 families |
| discipline | 222 | 176 | C's discipline | 7 disciplines |
| vocabulary | 315 | 83 | rarest target tokens | 57 tokens |

The pairwise Jaccard of the three holdout sets is 0.111, 0.139 and 0.257, so
these are three partitions rather than one wearing three names. They are **not
fully orthogonal**, and the shortfall is reported rather than asserted away:
holding out complete families also empties **five of ten** disciplines out of
training, because at this corpus size some disciplines occur in only one
skeleton. The discipline holdout keeps 7 of 8 families in training — which is
NOT a virtue but the cause of its near-vacuity: with the leaky families
still trained, nearest-template reaches 0.932 (see the near-vacuous
verdict below), so this split cannot evidence model capability and no
model result on it may be quoted as meaningful. The vocabulary holdout
keeps 6 of 10 families and 11 of 15 disciplines.

### The ceiling table

Every control was run before any training, and the predictions were committed
before any control existed.

| control | family | discipline | vocabulary |
|---|---:|---:|---:|
| **blind** copy C | 0.000 | 0.000 | 0.000 |
| **blind** copy B | 0.000 | 0.000 | 0.000 |
| **blind** last-slot number transfer *(v0.6's 1.000 rule)* | **0.000** | **0.011** | **0.048** |
| **blind** first-slot number transfer | 0.000 | 0.000 | 0.000 |
| **blind** positional rename | 0.026 | 0.028 | 0.048 |
| **blind** modal action pattern | 0.000 | 0.000 | 0.000 |
| **blind** nearest-template transfer | **0.400** | **0.932** | **0.398** |
| **blind** nearest authored template | 0.000 | 0.000 | 0.000 |
| **blind ceiling** | **0.400** | **0.932** | **0.398** |
| shuffled C — symbolic input-only | 0.000 | 0.000 | 0.000 |
| shuffled C — positional rename | 0.000 | 0.000 | 0.000 |
| shuffled C — nearest-template | 0.032 | 0.000 | 0.000 |
| *sighted* symbolic, input only | 0.458 | 0.545 | 0.651 |
| *sighted* symbolic, input + declared slot classes | **1.000** | **1.000** | **1.000** |
| *sighted* symbolic oracle | 1.000 | 1.000 | 1.000 |

Copy-C, copy-B and nearest-authored-template **cannot** exceed zero — admission
forbids it. v0.6 reported them as capability baselines and review corrected it;
they are kept as vacuity checks and excluded from the ceiling so the correction
cannot be un-made by accident.

### Predictions, adjudicated

**P-CS1 FIRED.** The v0.6 killer scores 0.000 / 0.011 / 0.048, inside its ≤0.05
bound on all three holdouts — narrowly on the vocabulary holdout (4 of 83 rows).
The rule that solved the entire previous lane now solves essentially none of it.

**P-CS2 FIRED, then MISSED, and the miss is the best result on this branch.**
The symbolic ceiling is 1.000, as predicted. But the *second* clause — that it
is 1.000 from the input alone — is false: a solver reading only
`A <sep> B <sep> C` reaches 0.458 / 0.545 / 0.651. Adding exactly two corpus
declarations, the parameter/variable class of each slot and the identity table,
takes the same solver to **1.000 on all three holdouts**. `Search` gates its
arithmetic-identity rule on the class being `P`, so a reader of the token
stream cannot recover it. The residual this lane leaves to something other than
the token stream is therefore not "difficulty" — it is a specific, nameable
piece of declared structure, which is a far sharper claim than the one
predicted. Read the 1.000 with its circularity stated: the typed+oracle
control re-executes the builder's own construction line
(`canonicalize(rename(b, translate))`) with the same slot-class translation,
so it is near-definitional, not an independent solve — it measures that the
declared classes suffice for the pointing, not that a model would recover
them. The v0.4 creation thesis still holds and is stated plainly: with the
slot classes in hand the task is closed-form, so this lane measures the
**pointing mechanism**, and no later model number may be sold as reasoning.

**P-CS3 half-fired.** Nearest-template transfer *is* the strongest blind
control on every holdout, by an order of magnitude over positional rename. Its
second clause was wrong twice over, and the second way is the interesting one.
The ratio skeleton `*(?1:V, inv(?2:V))` is not the largest family — it was the
*only* family in v0.6, and the prediction carried that assumption forward
unexamined; in this build it is fifth at 30 rows, behind `*(?1:P, ?2:V)` at 142.
Nor is it the most vulnerable: it scores **0.000** on the vocabulary holdout,
is not held out at all by the family split, and on the discipline holdout its
1.000 is shared with six other families. Size and target length were the wrong
mechanism entirely — the real one is untyped-shape leakage, below, which no
clause of P-CS3 anticipated.

**P-CS4 MISSED on both clauses.** The family holdout was predicted lowest and
the vocabulary holdout highest. Observed: vocabulary 0.398 is marginally the
lowest, family 0.400 next, and the **discipline holdout is by far the highest at
0.932** — nearly vacuous against a structure-replay baseline. Holding out a
target discipline barely matters, because the same skeletons recur across
disciplines and the answer rides on structure.

**P-CS5 MISSED AS WORDED.** The prediction asked for a ≥0.5 *absolute* collapse.
Shuffling C's leaves takes symbolic input-only from 0.458/0.545/0.651 to 0.000
and nearest-template from 0.400/0.932/0.398 to 0.032/0.000/0.000 — a 93–100%
*relative* collapse everywhere, but on the family holdout the absolute drop is
0.458 and 0.368, below the threshold, purely because the unshuffled score never
reached 0.5 there. The threshold was badly chosen; the substantive claim — no
control survives losing C — holds without exception.

**P-CS7 FIRED.** The blind ceiling is below 1.000 on all three holdouts, not
merely one. Stated against the full acceptance criterion ("a *non-trivial*
capability-blind ceiling below 1.000 *and a model result reported against
it*"): the split-and-ceilings half is met — the family (0.400) and
vocabulary (0.398) holdouts are non-trivial ceilings below 1.000 (the
discipline holdout at 0.932 is NOT non-trivial and is disclosed as
near-vacuous). The model-result half is NOT yet met: no model arm has run;
this slice delivers the split and the ceilings it must clear, and item 5
stays open for the model result reported against 0.400/0.398.

### What adversarial self-review found

Attacking our own split turned up one defect that changes how the ceilings
should be read, and it is the reason the `shape_leak` diagnostic exists.

**The family holdout leaks through the untyped shape, and that leak IS the
ceiling.** Families are typed skeletons; `*(?1:P, ?2:V)` and `*(?1:V, ?2:V)`
are two families and one head/arity shape. Splitting nearest-template transfer
on the single bit "is this row's untyped shape still in training":

| holdout | rows w/ shape in train | score there | rows w/ unseen shape | score there |
|---|---:|---:|---:|---:|
| family | 51 | **1.000** | 104 | **0.106** |
| discipline | 162 | **1.000** | 14 | **0.143** |
| vocabulary | 63 | 0.492 | 20 | 0.100 |

The family holdout's 0.400 is exactly `51/155 × 1.000 + 104/155 × 0.106`. The
control is not demonstrating a capability; it is walking through a hole in the
split. The **strict ceiling is the unseen-shape column, ≈0.10–0.14**, and the
discipline holdout's 0.932 is explained entirely by 162 of its 176 rows keeping
their shape in training. The disciplined response is to report this rather than
re-roll the split after seeing the number: an untyped-shape holdout is filed as
required next evidence, not silently substituted for the committed one.

*Can a control see the answer through metadata?* Not in what it computes, but
review found the assurance was only a convention: every scorer, blind and
sighted, was handed one shared context object with the whole `Corpus` in it,
one attribute access away. Nothing read it — the ceilings are byte-identical
before and after — but "we checked that none of them do" is not the standard
this repo applies to its own tools. The context is now built as two separate
dicts and the blind one physically does not contain the corpus, so a control
that wanted the answer would have to edit `build_context` to reach it.
`authored_pairs` stays on the blind side because `nearest_authored_template`
needs it and is pinned at zero by admission.

That still left blindness as a claim about what eight functions *happen* to
read, because every control is handed the whole `Quadruple` and a `Quadruple`
owns `d_tree`. It is now executed instead of asserted: on each holdout, D is
poisoned on every held row (replaced by another row's D, which also poisons the
derived target and both leaf-provenance tuples) and each blind control must
return the identical guess. All eight do, on all three splits. Training rows
are left intact — replaying a training row's realization is the baseline's
whole point, and those labels are legitimately its own.

*Does dedup hold across splits?* Yes — dedup is by rendered target and is
applied before any split is cut, so no target can appear on both sides of any
holdout; it is pinned by test, as is order-independence. Dedup by target does
not by itself forbid the converse — two different Ds sharing one
`A <sep> B <sep> C` — which would make the lane ill-posed and let exact-input
retrieval masquerade as structure transfer. Measured: **398 distinct targets
over 398 distinct inputs**, so the task is a function of its input, and that is
now a test rather than a coincidence.

Two mistakes were caught by the tests rather than by reading. The family
non-isomorphism witness first keyed on operator heads alone, and `*` is n-ary
after canonicalization, so `*(?1:P, ?2:V, ?3:V)` and `*(?1:P, ?2:V)` read as one
shape; keying on head/arity fixed that and immediately exposed the sharper
P-vs-V collision above. And `head_kind` first guessed that call heads are
UPPERCASE identifiers — the corpus falsified it with `sum`, `lim` and
`AGGREGATE_n`, and 19 statements silently failed to round-trip. It is now a
declared table cited to the six `Parser` lines that build operator nodes, with a
test that re-derives the partition from every authored template.

### Limits

- The strict ceiling is ≈0.10–0.14, not the headline 0.40; the headline is
  inflated by untyped-shape leakage and must be quoted with that caveat.
- The discipline holdout is near-vacuous against structure replay and should
  not be cited as a difficulty result on its own.
- The three holdouts are not fully orthogonal; five of ten disciplines leave
  training when whole families do.
- D is a *derived structural target*, verified by the specializer, not an
  asserted truth. `*(PRESSURE, VOLUME) = *(CONSTANT, BASE, HEIGHT)` is a
  correct specialization of C and not a law of nature; nothing here enters the
  corpus or the epistemic ladder.
- Four families carry two or three examples, so their per-family numbers are
  anecdotes.
- No model has been run. Every number above is a control.

The three split files land in `experiments/data/`, which is gitignored by repo
policy, so they are regenerated rather than stored; the ceiling table itself is
committed at `experiments/results/corpus_analogy_v07_ceilings.json`. That is
only safe because the split rule takes no seed and no threshold to search over,
and because "regenerates exactly" is checked rather than trusted: a test writes
all three files twice, from two independent builds, through the same writer the
CLI uses, and compares them byte for byte — plus the checkout's own copies when
they exist. That test previously *skipped* when the files had not been built
yet, which is precisely the fresh-clone case where a gitignored dataset needs
the guarantee most; it can no longer skip.

Reproduce with:

```console
python experiments/corpus_analogy_split.py
python -m unittest tests.test_corpus_analogy_split
```
---

# From one live theorem to a proof-search curve (ROADMAP-v0.7 item 1)

`experiments/tactic_curve.py` -> `experiments/results/proof_curve.json`
`experiments/story_curve.py`  -> `experiments/results/story_curve.json`
Theorem set `prover/theorems_v1.json`, sha256
`af6f6cb73a06474f8e63a4c899028cf02149a7e0cc3c67b17eb4aa14f565b043`.

v0.6 rested its live-search claim on **one** `Init` theorem, one ordering
trace, and a learned proposer that a state-blind frequency order beat 64
proposals to 65.0. This lane replaces that point with a curve: 24 held-out
theorems in four families, six ranking arms, five budget rungs, **144 live
PyPantograph runs and no replayed transition in any arm**. Lean adjudicated
every transition; a refused tactic supplied no next state.

## Setup

**Held-out is checked, not labelled — at two levels.** No theorem id appears in
`prover/sample_triples.json` and no proposition appears as any extracted state
(`tests/test_proof_curve.py`). That is holdout by theorem identity and by
statement, which is *not* the same as state-level novelty: two different
theorems can pass through the same rendered proof state, and the v0.6
checkpoint was trained on rendered `stateBefore` strings. So the second level
is measured live rather than assumed —
`experiments/results/proof_curve_leakage.json`: **zero overlaps for every
arm** against 137 extracted training states. The six traversal-specific state
sets contain 162 / 149 / 149 / 153 / 151 / 151 distinct states for arbitrary,
frequency, syntax, and learned seeds 0/1/2 respectively. The first artifact
measured syntax alone and over-generalized it to the learned traversals;
independent review blocked that claim. The replacement is bound to the theorem
set digest, extraction digest, theorem ids, budgets, and all six arms.

The control ships in its own file on purpose: adding it after publication must
not perturb `proof_curve.json`, and the set file itself could not be amended to
describe it, because a published curve names `theorems_v1.json`'s sha256 and the
versioning rule forbids editing v1. The rule bit its own author on the first
occasion it could, which is the point of writing it down before it was needed.

Every theorem carries a *witness* inside the eight registered schemas;
the witness is never shown to a search arm and exists only so that an unsolved
run reads as a ranking failure rather than an impossible target.

**Schema choice is separated from tactic-argument generation.** A ranker
orders the eight schemas; `prover/tactic_grammar.py` turns a schema into
concrete tactic text by reading the rendered goal. Every arm receives the
*identical candidate multiset* for a state and can only permute it — asserted
by test — so a proposal-count difference is a schema-ordering difference.

| arm | what it is |
|---|---|
| `arbitrary` | schema declaration order, leading with `clear` |
| `frequency` | **v0.6's winner**, rebuilt from the same 44 training rows under the same mapper (pinned row-for-row by test) |
| `syntax` | closed-form rules over the rendered goal; blind to the capability under test (learning), not blind to state: it has no weights and no training data |
| `learned_s0/1/2` | the released v0.6 checkpoints, 27,688 parameters, used as shipped |

Retraining was considered and rejected: the new families are expressible in
the checkpoint's own vocabulary, so retraining would have replaced "does the
v0.6 artifact generalize?" with a different question.

**Project imports are live.** `prover/lean/proofcurve/` is a Lake project;
`import_control` records that an `Init`-only server refuses
`curve.project_import.both_commute` with "Unknown identifier
`ProofCurve.Both`". FEASIBILITY.md landmine 12 (POSIX `printenv` in
PyPantograph's `LEAN_PATH` discovery) is bypassed rather than patched:
`Server` only computes a path when `project_path` is given *without*
`lean_path`.

**One run per (theorem, arm) yields the whole curve.** `SearchController` is
deterministic BFS and every ranker is a pure function of the rendered state,
so a smaller-budget run is a strict prefix. 24 fresh live re-runs at the
middle rung agreed with the derived value in 24/24 cases (P-PC6).

## Solved-rate curve, all 24 theorems

| arm | (4,32) | (8,64) | (16,128) | (32,256) | (64,512) | mean proposals |
|---|---:|---:|---:|---:|---:|---:|
| arbitrary | 12 | 17 | 21 | 22 | 24 | 55.96 |
| frequency | 16 | 20 | 21 | 22 | 24 | 51.58 |
| **syntax** | 16 | **21** | 21 | 22 | 24 | **48.29** |
| learned_s0 | 16 | 18 | 21 | 22 | 24 | 49.04 |
| learned_s1 | 16 | 21 | 21 | 22 | 24 | 49.29 |
| learned_s2 | 16 | 19 | 21 | 22 | 24 | 48.67 |

Budgets are (expanded states, proposals). Every arm solves every theorem at
the maximum rung, which is exactly v0.6's registered live budget.

## Per family, at the registered middle rung (8 states / 64 proposals)

| family (n) | arbitrary | frequency | syntax | learned s0/s1/s2 (mean) |
|---|---:|---:|---:|---|
| conjunction (6) | 3 | 4 | **5** | 4 / 5 / 5 (4.67) |
| implication_chain (7) | 7 | 7 | 7 | 7 / 7 / 7 (7.00) |
| disjunction (5) | 3 | 3 | 3 | 3 / 3 / 3 (3.00) |
| project_import (6) | 4 | 6 | **6** | 4 / 6 / 4 (4.67) |

Mean proposals-to-solution by family:

| family | arbitrary | frequency | syntax | learned mean |
|---|---:|---:|---:|---:|
| conjunction | 61.67 | 54.00 | **52.17** | 53.17 |
| implication_chain | 12.43 | 12.86 | 9.29 | **9.05** |
| disjunction | 130.20 | 124.60 | **118.00** | 119.40 |
| project_import | 39.17 | 33.50 | **31.83** | 32.78 |

`implication_chain` is **vacuous as a budget discriminator**: every arm solves
all seven members at the lowest rung, including the two deeper members added
after a construction pilot exposed exactly this. An eight-tactic witness still
costs 11-15 proposals because the chain is nearly linear. Filed in BACKLOG;
the repair is premises that must be *selected* rather than discharged in
order, not more theorems of the same shape.

## Wall-clock curve (all 24), the axis that disagrees

| arm | 0.02 s | 0.05 s | 0.20 s | 1.00 s | 5.00 s |
|---|---:|---:|---:|---:|---:|
| arbitrary | 17 | 21 | 22 | 24 | 24 |
| frequency / syntax | 17 | 21 | 23 | 24 | 24 |
| learned_s0 | 14 | 17 | 21 | 24 | 24 |
| learned_s1 | 13 | 20 | 22 | 24 | 24 |
| learned_s2 | 14 | 19 | 22 | 24 | 24 |

A 27,688-parameter forward pass cost more than the local Lean round trip in
this recorded host run. Proposal count and observed wall time disagree about
the ranking; total search seconds were lower for the blind arms. This is an
observational result, not a stable timing estimate: arms ran in fixed order,
one timing sample each, and the committed evidence is not counterbalanced.

For reference, observed per-proposal times were arbitrary 0.631 ms, frequency
0.637 ms, syntax 0.651 ms, and learned 1.226 / 0.986 / 0.983 ms. These are
useful diagnostics, not a controlled performance comparison: fixed arm order
and one observation per cell leave warm-up and host drift confounded.

**Reproducibility caveat, stated rather than hidden.** Re-running the whole
lane reproduces every deterministic field exactly — solved, nodes, proposals,
solution path, dead branches, the full budget curve and every mean — but six
of the 30 all-family wall-clock cells differ from the first committed
artifact. The time ladder is a
measurement of this host on this run, not a reproducible constant. A stable
latency claim requires repeated, randomized or counterbalanced arm order.

## Exhausted branches preserved, and cross-task avoidance measured

The first artifact incorrectly treated every accepted transition outside the
first solution path as dead. In BFS, some are merely queued siblings that the
search never expanded. Independent review blocked the claim. The corrected
accounting recursively marks a transition only when its child was expanded
and every queued descendant was exhausted without a proof. It records 227
such transitions across 144 runs (`clear` 101, `constructor` 66, `right` 30,
`left` 24, `intro` 6). Signatures remain `(goal shape, schema)`.

| arm | dead branches | proposals | own-ledger share | pooled-ledger share |
|---|---:|---:|---:|---:|
| arbitrary | 48 | 1343 | 0.2338 | 0.2338 |
| frequency | 33 | 1238 | 0.1616 | 0.2221 |
| syntax | 33 | 1159 | 0.1553 | 0.2053 |
| learned_s0 | 41 | 1177 | 0.2065 | 0.2065 |
| learned_s1 | 35 | 1183 | 0.1589 | 0.2063 |
| learned_s2 | 37 | 1168 | 0.2063 | 0.2063 |

The *own* ledger is built leave-one-theorem-out from that arm's own runs; the
*pooled* ledger is the union over all arms and is the fair yardstick, because
an arm that accepts fewer dead branches shrinks its own ledger and then looks
virtuous for not revisiting it. Under the pooled ledger the learned mean is
0.2063 against syntax's 0.2053. **Learned ranking does not measurably avoid
branches proved dead on other tasks.** Its own-ledger aggregate is likewise
higher (0.1905 vs 0.1553). The ledger is run-local: nothing carries it
between runs, so no arm could have used it even in principle (BACKLOG).

## Prediction adjudication

- **P-PC1 FIRED** (blind) — syntax >= learned mean on all four families;
  21/24 vs 19.33/24 overall, with two ties and no learned win.
- **P-PC2 PARTIALLY MISSED** — 7 of 16 registered cells exact; the whole
  `implication_chain` row missed (guessed 5/5/6/5, observed 7/7/7/7) and the
  whole `project_import` row was underestimated by 1-2.
- **P-PC3 FIRED ON ITS LETTER, REFUTED IN SUBSTANCE** — syntax's margin over
  frequency is strictly smaller on `project_import` (1.67) than on
  `conjunction` (1.83), but 0.16 proposals is not a collapse, and by
  solved-rate `project_import` was the syntax arm's *best* family (6/6). The
  opacity mechanism is real and separately tested; it costs the blind arm the
  interior states, not the entrance, because every project theorem still opens
  on a visible universal quantifier.
- **P-PC4 FIRED after correction** (blind) — `clear` is the plurality of
  fully exhausted branches, and
  arbitrary's known-dead proposal share exceeds syntax's under both ledgers.
- **P-PC5 FIRED after correction, prediction under-specified** — learned is
  higher on both own (0.1905 > 0.1553) and pooled (0.2063 > 0.2053) ledgers.
  The earlier split verdict is retracted because it used the invalid
  off-path-is-dead definition. Substantively the 0.001 pooled margin supports
  no measurable avoidance, not a meaningful learned disadvantage.
- **P-PC6 FIRED** (blind) — 24/24 monotonicity re-runs agreed.
- **P-PC7 FIRED** — `Init`-only elaboration refused, live.

**Disclosure.** Construction pilots with the learned arms disabled were run
and discarded while the harness was built; they are why `implication_chain`
gained two deeper members and why the story briefs gained a plantable decoy.
Every prediction is marked blind or pilot-informed in
`experiments/tactic_curve.py`; the blind ones are P-PC1, P-PC4, P-PC5, P-PC6.

## Story family: same protocol, no lever

`experiments/story_curve.py`, 8 authored briefs (4 train / 4 held out by story
identity), 6 arms, 48 runs. The **same** `SearchController` (asserted
by object identity, not by name), the same ranker/argument-generator split,
`StoryFrameVerifier` as sole authority, a disjoint five-schema vocabulary and
its own weights — domain weights, not a second controller.

| arm | (4,32) | (8,64) | (16,128) | (32,256) | (64,512) | mean proposals |
|---|---:|---:|---:|---:|---:|---:|
| arbitrary / frequency / syntax | 0 | 0 | 0 | 0 | 8 | 373.0 |
| learned_s0 / learned_s1 | 0 | 0 | 0 | 0 | 8 | 373.0 |
| learned_s2 | 0 | 0 | 0 | 0 | 8 | 377.0 |

Held-out briefs alone give the same 0/0/0/0/4 shape for every arm.

The curve is a single step, and that is the finding. The largest
best-to-worst proposal spread on any brief is **1.07%**, against **65.6%** on
the proof side; every arm expands exactly 32 nodes. `SearchController` expands
each node's full candidate list and the story grammar fixes the solution at
depth five, so all 31 nodes above it are expanded whatever the order — ranking
can only save part of one node. P-SC1 (blind) fired, as did P-SC2 (learned
ties twice, loses once), P-SC3 (each schema fires exactly 4 times in the 20
training rows, so the frequency arm is byte-identical to `arbitrary` — a
  baseline that cannot differ is not a control), P-SC4, P-SC5 (96 fully
  exhausted transitions per arm; shares 0.1180 vs 0.1167) and P-SC6.

**"One shared policy protocol works in both domains" is true and nearly empty
as stated.** The protocol ports; the thing it buys does not. The story-side
headroom lives in best-first or depth-limited search, which would be a second
controller and was deliberately not built.

## GPU footprint

Nothing in the proof lane trains, so no batch ladder applies (ROADMAP-v0.7
item 4). Proof run: 42,545,152 B allocated / 56,623,104 B reserved peak, 276
MiB whole-device of 16,303 MiB (1.7%). The story run trains three
27,688-parameter rankers on 20 rows: 87,601,152 B allocated / 106,954,752 B
reserved. Both are two orders of magnitude below the 80% guard; the 60/70/80%
ladder was neither needed nor run, and no safety-cap change is mixed into
this comparison.

## Verdict

The v0.6 headline survives breadth and gets sharper. Across 24 held-out
theorems the learned checkpoints **overtook v0.6's own winner** (49.00 vs
51.58 mean proposals) and still lost to a closed-form syntax-aware order
(48.29) on proposals and on middle-budget solved rate (19.33 vs 21 of 24).
It was also faster in this one fixed-order host run, an observational result
that requires counterbalancing before becoming a latency claim. Live project-backed search works natively on
Windows. Dead branches are preserved and the cross-task avoidance question now
has a measured answer: no. The next honest move is not a bigger ranker; it is
a search that can actually spend a ranking — and a family whose premises must
be selected rather than discharged in order.

## v0.8 experiments (2026-08-10)

**Corpus-analogy model arm** (`experiments/results/corpus_analogy_model_arm.json`;
`train_corpus_analogy.py`, 1.49M params, 3 seeds, 120 epochs). Exact-match on each
holdout's held rows vs the frozen blind ceilings:

| holdout | model (mean ± sd) | blind ceiling | beats? |
|---|---|---|---|
| family | 0.168 ± 0.013 | 0.400 | no |
| discipline | 0.491 ± 0.012 | 0.9318 (near-vacuous) | no |
| vocabulary | 0.201 ± 0.028 | 0.3976 | no |
| shape (STRICT) | 0.104 ± 0.012 | 0.1069 | no |

The pointer is fully fit (train exact ≥ 0.9925); on unseen shapes it matches the
blind replay. The lane measures pointing, not reasoning (two corpus declarations —
per-slot P/V class + the identity table — make it closed-form), and the model does
not clear the pointing bar. P-CM1/CM2 MISSED, P-CM3/CM4 FIRED, registered before
the run; independently re-verified (fresh seeds 0.076/0.114, mean 0.095 < 0.1069).

**Depth interface** (`experiments/results/depth_interface.json`;
`depth_interface.py`, address arm, 3 seeds). The conditional-only OOD blind spot
removed: unconditional (correct/generated) reported beside retained (correct/kept),
with the 550 capacity exclusions (depth-4 72, depth-5 478) scored as failures, not
dropped. Address retained mean 0.196 vs unconditional 0.160. **P-DI2 (interface
manipulation, FIRED):** enlarging the copy budget (max_tgt 96→330, max_len 512→700)
to fully untruncate OOD does not move it — teacher-forced 0.166 untruncated vs 0.143
control unconditional, inside the pre-registered 0.15 bar, per-seed kept-row deltas
[-0.043, -0.003, +0.131] (seed noise); the excluded rows stay 0.0 even untruncated
(max trained target length 88 < the 96 boundary). **P-DI3 MISSED:** the retained
first-error mass is early (0.751 in deciles 0–2), not the predicted deep end. A
matched-control interface negative; the budget is not the depth bottleneck.

## v0.9 item 1 — miniF2F grammar-coverage: the first ingestion number

The v0.9 pivot's headline is "make the corpus non-toy by ingestion", and the
design doc (DESIGN-corpus-scale-and-programming.md) is explicit that the honest
first deliverable is a **coverage number** — what fraction of a real formal
source expresses in the corpus grammar at all — *before* any node is authored or
any scale is claimed. This is that measurement for miniF2F, the prime first
target.

**Instrument.** `scripts/ingest_minif2f.py`, two deterministic stages so the
number regenerates in CI without redistributing the source:

- `extract`: the pinned Lean-3 statement files (`test.lean`, `valid.lean` at
  commit `4e433ff5`, SHA-256 verified against `data_sources/manifest.json`,
  archive gitignored) → committed `data_sources/derived/minif2f/statements.json`
  (488 statement signatures: name, value binders, hypotheses, goal; proofs
  dropped; Apache-2.0 `LICENSE` + `NOTICE.md` vendored beside the extract). A
  count mismatch (≠ 244 per file) hard-fails, so parser drift cannot pass
  silently.
- `coverage`: the committed extract → committed
  `experiments/minif2f_coverage.json`. A pure function of the extract, guarded
  byte-for-byte by a regeneration test.

**What "covered" means, precisely, and the head-provenance rule.** A head counts
as *supported* only if a node in `data/*/nodes.json` actually carries it:
relations (`=  ≠  <  ≤  >  ≥  ↔`), the Boolean heads MEET/JOIN/NEG/IMPLIES,
arithmetic (`+ - * / ^`), and the three transcendental heads the corpus carries
(SQRT, LOG, EXP). A statement is COVERED only if it reduces to a skeleton whose
every **leaf** is a numeral or a numeric-typed bound variable and every
**internal node** is one of those heads. `nnreal` (ℝ≥0) and `ℕ+` count as numeric
slots — a positivity domain is a *regularity condition* on the leaf, not a
construct the grammar lacks. Everything else is UNTRANSLATABLE, tagged by the
first construct with no head.

Two numbers, both reported:

| coverage | test | valid | total |
|---|---|---|---|
| goal-only (drops hypotheses; upper bound) | 128/244 | 100/244 | **228/488 = 46.7%** |
| full-statement (goal AND all hypotheses reduce) | 84/244 | 61/244 | **145/488 = 29.7%** |

(These numbers were corrected **twice** by the shared classifier's evolution
during the Lean-workbook slice, both downward, both honest. First, making the
identifier regex Unicode-aware caught 5 goals of the form `σ.1 (σ.1 2) = 2` —
`σ` an unknown `Equiv` permutation invisible to an ASCII-only token pattern.
Then **carrier-awareness** (see the Lean-workbook review below) removed
integer-division / fractional-exponent false positives here too: over `ℕ`/`ℤ`,
`/` is `Nat.div`/`Int.div` (floor) and `x^(1/3)` is `x^0` — operations with no
corpus head. Net: full-statement `31.4% → 30.1% → 29.7%`, goal-only
`48.6% → 46.7%`. The instrument is shared, so a fix found on one source
re-measures the other — which is the point.)

Full-statement is the real ingestion number: a competition problem's hypotheses
carry its meaning, and dropping them to hit the goal changes the theorem. A node
authored honestly from miniF2F is the conditional `IMPLIES(MEET(hyps), goal)`,
and **29.7%** of miniF2F is expressible as such a node with the grammar as it
stands today.

**This number was corrected down by an independent adversarial review, and that
correction is the honest core of the result.** A first pass reported 60.7% /
44.7% by (wrongly) treating modulo `%` and divides `∣` as supported "because they
already appear in the corpus". They do not: grepping `data/*/nodes.json`, the
only `MOD` head is morphology's *linguistic modifier* and there is **no divides
head at all**. Review also caught a mathlib norm `∥a−b∥` slipping past an
ASCII-only `|` blocker, and two goals that are tuple-equalities `(p,q,r)=(2,4,8)`
whose pairing constructor is not a head. Reclassifying modulo/divides as the gaps
they are (−83 statements) and fixing the norm/tuple leaks (−3) moved the number
from 44.7% to **31.4%**. The lesson is the project's standing one: "the corpus
carries head X" is a claim to be verified node-by-node, not asserted — the
verifier now checks each supported head against `data/`.

**The untranslatable remainder is the finding** (full-statement, first-hit
construct, families merged; 335 of 488):

| construct | count | grammar gap |
|---|---|---|
| unknown function / sequence (`f x`, `a n`, arrow binder) | 70 | no first-class function slot |
| modulo (`%`, `[MOD n]`) | 60 | **no modulo head in the corpus** |
| big operator (`∑`, `∏`, `finset.sum`) | 54 | no indexed-aggregation head |
| divides (`∣`) | 23 | **no divides head in the corpus** |
| complex carrier (`ℂ`) | 18 | ℂ is not a leaf domain |
| existential goal (`∃`) | 17 | no quantifier head (goal position) |
| set / finset (`∈`, `.card`) | 15 | no membership/cardinality head |
| gcd / lcm | 15 | no number-theoretic combinator |
| absolute value / norm (`abs`, `\|·\|`, `∥·∥`) | 14 | no ABS/NORM head (cheap to add) |
| universal goal (`∀`) | 10 | no quantifier head |
| rational component (`.num`, `.denom`) | 9 | no field-accessor head |
| floor/ceil, `zmod`, factorial, primality, tuple, digits, trig, choose | 30 | assorted missing heads |

Two clusters dominate. **Number theory** (modulo 60 + divides 23 + gcd 15 +
digits/primality/choose ≈ 6 → ~104) is the single largest, and it is *structural*:
a slot-and-head grammar over first-order real/nat terms has no residue relation.
**Higher-order structure** (unknown functions 70 + big operators 54 → 124) is the
other: function-typed slots and bound-index aggregation are genuine grammar
extensions, not cosmetic gaps. Cheap wins (ABS/NORM 14, factorial 4) would nudge
the number a few points without touching either ceiling. Each untranslatable form
is a *scored finding about the grammar's reach*, exactly as v0.7's correspondence
rung treats an unprovable link.

**Honesty checks that survived the review.** (1) The false-positive sweep now runs
over a character whitelist (catching non-ASCII operators and constructors the
first sweep missed) as well as value-var-applied-as-function; after the fixes it
finds **zero** false positives in the 153 covered. (2) The `nnreal`/`ℕ+` numeric
slot decision and the ℂ/`zmod` carrier attribution are argued and tested. (3)
Both stages are byte-for-byte deterministic; `coverage` is a pure function of the
committed extract, guarded by a regeneration test; each supported head is now
asserted against `data/` rather than by memory.

**What this licenses next (not done here).** Authoring the 145 covered statements
as conditional Mathematical Statement Nodes via the PROVEN-WRITE seed→regenerate
route, each with a real `verified_by` link back to its miniF2F theorem, then
re-running the twin/specialization ledgers on the enlarged graph to see whether a
capability-blind baseline that won on 221 curated nodes still wins. That is the
release-gate work; this measurement is its honest precondition. 29.7% means a
miniF2F-backed corpus alone adds ~145 nodes (221 → ~366) while the untranslatable
70% is a *prioritized* grammar-extension backlog — number-theory residue and a
function slot first — rather than a vague "grow the corpus".

## v0.9 item 1 (cont.) — Lean-workbook grammar-coverage: the second source, at scale

miniF2F answered *whether* the coverage instrument works; Goedel-LM's
**Lean-workbook-proofs** answers what it says at scale, and it is the better
first ingestion target for authoring: **29,750 Lean 4 theorems each carrying a
real tactic proof** (not `sorry`), **MIT-licensed** (so a derived statement
extract may be committed), 16 MB. Unlike Goedel-Pset (statements with `sorry`),
its proofs can eventually ground a `verified_by` link.

**Instrument.** `scripts/ingest_lean_workbook.py`, the same two-stage shape as
miniF2F, sharing the classifier now factored into `scripts/grammar_coverage.py`.
The classifier was made **dialect-aware** for Lean 4 (capitalized namespaces
`Real.sqrt`/`Finset`/`Nat.Prime`, and the bare forms `sqrt`/`sin`/`Prime` that
appear under `open Real Nat`); every Lean-4 spelling is an *addition*, so miniF2F
still regenerates (its number moved only because the shared Unicode-identifier
fix corrected 5 latent false positives there — see the miniF2F note above). The
source parquet is pinned by **HF commit revision + file SHA-256**;
`fetch_sources.py` now refuses an unpinned HF fetch and SHA-verifies after
download. The extract stage needs pyarrow; the coverage stage is stdlib-only and
regenerates byte-for-byte from the committed extract.

**The numbers** (denominator = all 29,750 rows; the parser handled 100% of them):

| coverage | of rows |
|---|---|
| goal-only (upper bound) | 19,674 = **66.1%** |
| full-statement (goal AND all hypotheses reduce) | 19,077 = **64.1%** |

**64% — more than double miniF2F's 29.7% — and the gap is the finding, not an
error.** Lean Workbook is dominated by **algebraic inequalities over ℝ** with
positivity hypotheses (`0 < a ∧ 0 < b`, `a + b + c = 1`), which is precisely the
grammar's sweet spot; miniF2F carries far more number theory (modulo/divides) and
existential goals, which the grammar has no head for. Same instrument, two
sources, two honest and very different numbers — exactly what a coverage measure
is supposed to expose. (These figures are already *post*-review: an independent
adversarial pass caught the classifier accepting `/` and `-` over ℕ/ℤ as if they
were real division/subtraction — they are `Nat.div`/`Int.div` floor division and
monus, siblings of the modulo it already gaps — which had inflated the headline
to 68.0%. Carrier-awareness plus a fractional-exponent block corrected it to
64.1%; see the honesty section below.)

**But 64% of rows is not 64% of nodes: the duplicate rate is 37.9%.** Keyed on
the exact (whitespace-normalized) goal string, only **18,483 of 29,750** goals
are unique; the most repeated single goal appears **32 times**
(`(a+b+c)^5 ≥ 81·abc·(a²+b²+c²)`). Within the covered set, **11,189 unique
goals** back the 19,077 covered rows.

That 11,189 is a **floor** on the unique node yield, and both error directions
are worth naming. Keying on the goal string alone (a) *under*-counts nodes where
two rows share a goal but carry different hypotheses — genuinely distinct
conditional statements `hyps → goal` — and (b) *over*-counts uniqueness relative
to the deeper truth, because alpha-renamed / structurally-identical restatements
(same skeleton, different variable names or constants) still read as distinct
goal strings. Resolving both needs the structural-twin matcher, which is exactly
what the authoring phase runs on this data. So the honest statement is: **at
least ~11,189 unique covered statements** — a floor that is still a ~51× jump
over the current 221-node corpus, and the first chance to test the
twin/specialization claims outside a hand-curated world.

**The untranslatable remainder** (full-statement, first-hit family; 10,673 of
29,750):

| construct | count | note |
|---|---|---|
| universal goal (`∀`) | 1,957 | no quantifier head |
| unknown function / var applied | 1,049 | no first-class function slot |
| fractional exponent (`x^(1/3)`) | ~1,021 | rational power / `Nat.div` exponent — no head |
| big operator (`∑ ∏`) | 1,013 | no indexed-aggregation head |
| existential goal (`∃`) | 971 | no quantifier head |
| modulo (`%`, `[ZMOD n]`) | 922 | **no modulo head** |
| divides (`∣`) | 741 | **no divides head** |
| integer division / monus (`/`, `-` over ℕ/ℤ) | ~450 | **`Nat.div`/`Int.div`/monus — no head** |
| trig (`sin cos …`, bare under `open Real`) | 603 | no trig head |
| absolute value / norm | 567 | no ABS/NORM head (cheap) |
| set / finset | 464 | no membership/cardinality head |
| complex carrier (`ℂ`) | 268 | ℂ not a leaf domain |
| floor/ceil, gcd, binomial, factorial, tuple, min/max, zmod, matrix, deriv | ~640 | assorted missing heads |

Quantifiers (∀ + ∃ = 2,928) are the single largest block here — Lean Workbook
states many claims with an explicit binder the grammar cannot yet head — followed
by the same function-slot and big-operator structural gaps miniF2F flagged, the
number-theory residue (modulo + divides + integer-division = ~2,113), and the
fractional-power gap. The prioritized grammar-extension backlog is now confirmed
across two independent sources: **a quantifier/binder head, a function-typed slot,
indexed aggregation, and a carrier-honest number field (integer vs real division,
rational powers, the modulo/divides residue)** are where the reach has to grow.

**Honesty checks — and the review that moved the number 4 points.** Parser
fidelity was spot-checked by diffing extracted goals against the raw parquet
`full_proof` (faithful, no truncation); a character-whitelist sweep over all
19,077 covered statements finds **zero** foreign operator glyphs (a committed
test). The audit caught two real over-counts, in sequence. First, Greek-named
variables (`α β ω`) and mathlib `√`/`[ZMOD]` notation were invisible to an
ASCII-only classifier — a complex-`ω` statement was wrongly covered — fixed with a
Unicode-aware identifier class. Then an **independent adversarial review** found
the load-bearing one: the classifier treated `/` and `-` over `ℕ`/`ℤ` as real
division/subtraction, when over `ℕ` `a/b` is `Nat.div` (floor), `a-b` is monus,
and `x^(1/3)` is `x^0 = 1` — so trivial/vacuous statements like
`(1 + 1/n)^n < 3` (over ℕ, just `1 < 3`) were counted covered. That is the exact
sibling of the modulo gap already excluded. Carrier-awareness (the extract now
records each var's ℕ/ℤ/field carrier; a `/`/`-`/`⁻¹` with no field signal over an
integer carrier is a gap) plus a fractional-exponent block corrected the headline
**68.0% → 64.1%**, and re-corrected miniF2F **31.4% → 29.7%**. A bounded residual
remains and is disclosed: a non-elaborating classifier cannot always tell a real
division inside a field-coerced subexpression from a `Nat.div`, so a few
mixed-carrier statements may still be over-counted — the true number is a hair
lower, not higher. This is the standing rule again: a claimed head must be
verified against the actual operation, not the surface symbol.

**What this licenses next (not done here).** Author the ~11,189 unique covered
statements as conditional Mathematical Statement Nodes via the PROVEN-WRITE
seed→regenerate route, each retaining its `problem_id` so the pinned proof can be
attached as a **candidate `verified_by`** and adjudicated by the correspondence
rung (a passing tactic proof certifies what it checks, not correctness in
general). Then re-run the twin/specialization/decomposition ledgers on the
enlarged graph — the first honest test of whether a capability-blind baseline
that won on 221 curated nodes still wins on ~11k ingested ones.

## v0.9 item 1 (cont.) — Goedel-Pset-v1: the scale test (1.73M statements)

miniF2F sized the instrument; Lean-workbook ran it at 30k; **Goedel-Pset-v1**
runs it at **1,732,594 Lean 4 statements** — ~58× Lean-workbook, MIT-licensed,
Numina-derived, formalized by Goedel-Prover. Its proofs are `sorry` (unverified),
so it measures **grammar reach and redundancy at scale**, not verifiability
(Lean-workbook remains the source that can ground a `verified_by`).

**Reduced-commit, by necessity.** A 1.73M-row per-statement extract would be a
~300 MB JSON, so this source breaks the commit-the-extract pattern: a single-pass
tool (`scripts/ingest_goedel_pset.py`) reads the 4 **pinned parquets**
(SHA-256 + HF revision) and commits only the small aggregate
`experiments/goedel_pset_coverage.json`. Reproduction from the pinned parquets is
a documented manual step (needs pyarrow); it is not stdlib-CI-regenerable. To keep
that honest, the artifact is **self-checking**: it carries the false-positive
audit counts, and a committed test asserts both are 0.

**The numbers** (parser handled 1,732,426 / 1,732,594 = 99.99%; 168 unparsed):

| coverage | of rows |
|---|---|
| goal-only (upper bound) | 726,377 = **41.9%** |
| full-statement | 567,429 = **32.8%** |

duplicate rate **34.6%** (1,133,609 unique goals) → **386,375 unique covered
statements**. `audit: covered_foreign_glyph_count = 0, carrier_residual = 0`.

(Post-review: an independent adversarial pass caught one false-HIGH class the
self-audits are structurally blind to — the classifier was **arity-blind** to
bare `log`, so a two-argument `log b x` (a base-b logarithm = `Nat.log` /
`Real.logb`, no head) was accepted with the same token set as a one-argument
`Real.log x`. Self-contradictory, since `logb`/`Real.logb` was already rejected
~3,960 times. An arity-aware blocker for `log <atom> <atom>` fixed it, removing
~1,045 covered (568,474 → 567,429); one-argument `log x` stays supported. It
confirms the audit's real limit: `foreign_glyph = 0` means no stray glyph, not
"the covered set is clean" — an ASCII construct with no head still needs an
explicit blocker.)

**32.8% is the headline finding: half of Lean-workbook's 64.1%, and right next to
miniF2F's 29.7%.** This is exactly what the design doc predicted an uncontrolled,
larger, messier source would do — the 64% on Lean-workbook was the reach on a
*curated* inequality set, not the reach on formal math in general. Two competition
/ olympiad-derived sources (miniF2F, Pset) land near 30%; the one hand-selected
inequality set is the outlier. The instrument now has three points, and they say
the honest reach of the current grammar on real formal math is **~a third**.

**The remainder shifts shape at scale** (full-statement, first-hit family; of
1,163,952 untranslatable):

| construct | count | share |
|---|---|---|
| no relation in goal | 258,495 | 22.2% |
| unknown function / var applied | 160,176 | 13.8% |
| existential goal (`∃`) | 131,115 | 11.3% |
| universal goal (`∀`) | 89,099 | 7.7% |
| big operator (`∑ ∏`) | 81,130 | 7.0% |
| set / finset | 76,277 | 6.6% |
| trig | 60,689 | 5.2% |
| modulo / integer-division / monus (ℕ-ℤ) | 111,922 | 9.6% |
| absolute value / complex / divides / binomial / tuple | ~110,000 | ~9% |

The single largest gap is new: **`no_relation_in_goal` (22%)**. Numina word
problems formalize into a lot of goals that are not (in)equations at all — bare
predicates (`Even n`, `Collinear A B C`), definitional or membership claims,
conjunctions of non-relational facts. The grammar shapes relations over slots;
a fifth of a large model-formalized set simply is not that shape, and that is a
finding about the *source*, not a defect in the measure. The carrier residue
(modulo + integer-division + monus + divides = ~134k) is now correctly
**excluded** — without carrier-awareness those ~71k `/`-and-`-`-over-ℕ/ℤ
statements would have been counted covered, which is precisely the over-count the
Lean-workbook review caught, here at 20× the volume.

**Scale hardened the classifier, and the audit proved it.** The 1.73M run
surfaced 310 covered statements carrying operator/constructor glyphs absent from
the smaller sets — `×` (Prod / cross), `•` (SMul), `⊓`/`⊔` (lattice min/max),
`ℐ`/`𝕀` (imaginary unit), `ℵ₀` (cardinal), `⟨…⟩` (anonymous constructor). None
has a corpus head; all are now blocked, and the fix flows back through the shared
classifier to every source (Lean-workbook's covered count was unchanged — those
glyphs were already rejected there for other reasons — while 14 of its rejects
got the correct `vector_or_module_op` label). Variable-name glyphs that are
harmless (`ℓ`, Cyrillic, subscript modifiers `hᵣ`) were made visible instead, so a
domain-typed one can no longer hide. After the pass, `covered_foreign_glyph_count`
went 310 → 0; the self-checking audit is what makes that claim testable rather
than asserted.

**What this says for authoring.** At 32.8% with 34.6% duplicates, Pset alone would
yield ~387k unique covered nodes — ~1,750× the current 221 — but with `sorry`
proofs none is `verified_by`-grounded, so Lean-workbook (real proofs, ~11k unique
covered) remains the authoring source; Pset is the scale-and-diversity stress test
that says the grammar needs a **relational/predicate head and a quantifier head**
before ingestion at this scale stops discarding two-thirds of the material.

## v0.10 item 1 — the first grammar head, justified by its coverage delta: trigonometry (SIN/COS/TAN)

v0.9 measured the grammar's reach at ~a third and produced a prioritized list of
the heads it was missing. v0.10 item 1 is to grow the head-algebra to reach them,
each head justified not by taste but by **the coverage number it moves on the
three committed sources**. This is the first, and it establishes the loop.

The head chosen is trigonometry — bounded (three function heads like the existing
SQRT/LOG/EXP), and blocking a real slice of every source (`sin`/`cos`/`tan`). The
project's own rule is load-bearing here: **a head is legitimate only once a corpus
node carries it.** So the head is not added to the classifier by fiat; it is
authored into the corpus first.

**What was authored.** `scripts/seed_trigonometry.py` → `data/trigonometry/nodes.json`,
8 canonical identities that define the SIN/COS/TAN heads: the Pythagorean identity
`SIN(x)^2 + COS(x)^2 = 1`, the sine/cosine angle-sum laws and their double-angle
special cases (a real `special_case_of`/`generalizes` reciprocal pair), the
tangent definition `TAN = SIN/COS`, and the odd/even symmetries. The corpus grows
**221 → 229 nodes, 22 → 23 disciplines**. The matcher parses every new template
with **zero parse problems and zero slot gaps** (`reports/signature_matches.json`);
`check_regeneration` holds byte-for-byte.

**The coverage delta (the head's justification), full-statement, all three sources:**

| source | before (v0.9) | after | delta |
|---|---|---|---|
| miniF2F | 145 = 29.7% | 147 = 30.1% | +2 |
| Lean-workbook | 19,077 = 64.1% | 19,535 = 65.7% | +458 |
| Goedel-Pset-v1 (1.73M) | 567,429 = 32.8% | **607,047 = 35.0%** | **+39,618** |

Goedel-Pset's +2.2 points (unique covered 386,375 → 414,428) is the real evidence:
one head, authored from eight identities, unlocks ~40k statements that were
untranslatable the day before. The classifier change is the honest minimum —
forward `sin`/`cos`/`tan` move from the trig *blocker* into the supported-head
set, while inverse and reciprocal trig (`arcsin`, `cot`, `sec`, …) stay gaps,
because the corpus has no head for them.

**Scale surfaced one false positive, and the self-audit caught it.** Making trig
supported exposed a single covered statement carrying `sin^[n]` — the *n*-fold
*iterate* of sine (function composition), which is not the sine head at all. The
`[n]` iteration bracket had no blocker; a `[...]`-notation blocker (list literals
and function iteration, after the `[MOD` modulo blocker that owns its bracket) now
rejects it, and `covered_foreign_glyph_count` returned to 0. This is the v0.9
lesson holding: `sin` supported does not mean every `sin`-bearing string is
covered, and the committed audit is what makes that testable.

**An honest null.** The eight trig nodes formed **no cross-discipline twins**
(`reports/signature_matches.json` shows no `trigonometry` entry in any twin group).
The Pythagorean identity `SIN(x)^2 + COS(x)^2 = 1` does *not* twin with geometry's
Pythagorean theorem `a^2 + b^2 = c^2`, because the SIN/COS heads wrapping its slots
make a structurally different skeleton than bare legs — the matcher is right to
keep them apart. Adding a head extends *reach*, not necessarily the twin graph;
reporting the null is the point.

## v0.10 item 1 (cont.) — the relational/predicate head, and what the biggest bucket actually was

The remainder ranking said the next head is relational/predicate:
`no_relation_in_goal` was the single largest gap — 258,495 of 1.73M Goedel-Pset
statements (22.2% of the untranslatable set), plus 239 on Lean-workbook and 5 on
miniF2F. The house methodology is to measure before choosing, so the first step
was a predicate-head frequency ranking *inside* the bucket. The measurement
overturned the expectation.

**What actually populated the bucket (Goedel-Pset, 258,495 statements):**

| head / shape | count | share | note |
|---|---|---|---|
| `let`-prefixed goals | 226,631 | 87.7% | **a parser artifact, not a predicate** |
| bare prop-variable / unknown-application goals (`a`, `x`, `p`, …) | ~6,000 | 2.3% | unknowable: the goal is an opaque Prop |
| `False` | 4,119 | 1.6% | contradiction goals; `True` adds 430 |
| `Even` / `Odd` | 1,324 | 0.5% | + `IsEven`/`IsOdd` model-invented variants (141) |
| `Nat.Prime` (bare + negated) | 669 | 0.3% | `¬ Nat.Prime n` is the "not prime" shape |
| `Irrational` | 218 | 0.1% | almost all over `Real.sqrt` |
| `Filter.Tendsto`, `IsGreatest`, `StrictMonoOn`, geometry customs (`parallel`, `perp…`), `Function.Injective`, … | long tail | ~7% | function-slot or set-typed: not reachable without those heads |
| `Nat.Coprime` | 49 | 0.02% | 2-ary; would-cover simulation: 11 goal-only / 3 full |

(Lean-workbook's 239 ranked: `Nat.Coprime` 21, `Even` 15, `Function.Injective`
12, `False` 9, `¬Nat.Prime` 8, `Odd` 7 …; miniF2F's 5: `nat.prime` 2+1 negated,
`even` 1, one `∃`.)

**The dominant finding: 87.7% of the bucket was our own parser lying.** A
Goedel-Pset goal of the form `let x : ℝ := 4 … ; body` was being truncated at
the *binding's* `:=` — the scanner took the first depth-0 `:=` as the proof
terminator — so the classifier saw the two-token stub `let x`, which has no
relation, and filed a quarter-million statements under `no_relation_in_goal`.
The fix is not a new head at all: a `let` binding is a definitional equality,
and `=`-definition nodes are what the corpus already expresses definitions with
(`TAN(x) = SIN(x)/COS(x)`, `CONSISTENCY = NEG(BOX(FALSITY))`). The parser now
claims each `let`'s `:=` for its binding, splits the bindings into
`goal_lets` equations (`x = (4 : ℝ)`), and classifies them as goal conjuncts:
every binding RHS must reduce under the same blocker/carrier/symbol checks as
the goal, the body is classified on its own shape, and carrier-honesty is
preserved (a typed binding contributes its declared carrier; an untyped bare
numeral elaborates at ℕ, so `let n := 10; n / 4 = 2` is still the
`integer_division_no_head` gap, not real division).

**The predicate heads, chosen by the ranking:** parity (`EVEN`/`ODD`),
primality (`PRIME`), and irrationality (`IRRATIONAL`) — plus the prop constants
`TRUTH`/`FALSITY` that `data/logic` already carried (a bare `False` goal is the
contradiction node `IMPLIES(MEET(hyps), FALSITY)`). The corpus rule is
load-bearing as before: heads are authored FIRST. `scripts/seed_number_theory.py`
→ `data/number_theory/nodes.json`, 12 canonical statements: the parity algebra
(doubling, `2n+1`, odd = ¬even, the even/odd dichotomy, the two closure laws and
the two crossing laws of sums and products), two is prime and is the *only* even
prime, and the irrationality of `√p` for prime p with its classical instance
`√2` (a real `special_case_of`/`generalizes` pair, alongside
`even_double` ⊂ `even_product_absorbs`). Corpus **229 → 241 nodes, 23 → 24
disciplines**; matcher `parse_problems: 0`, `slot_schema_gaps: 0`;
`check_regeneration` holds.

The classifier accepts exactly what the corpus carries: a goal that is a bare
arity-1 application of a supported predicate (both dialects: `nat.prime`/`even`
and `Nat.Prime`/`Even`), a prop constant, or a top-level `¬`/`∧`/`∨`/`→`
composition of such atoms (MEET/JOIN/NEG/IMPLIES are corpus heads). The inner
term still passes every existing check — `Even (Finset.card S)` stays
`set_or_finset` — and three honesty guards came out of review lessons:
**arity** (`Even x y` is `predicate_extra_arg`, the 2-arg `log` lesson),
**carrier** (`Even x` over a declared ℝ var is `integer_predicate_field_carrier`:
over a field mathlib's `Even` is trivially true — not the integer-parity head),
and **naming the remainder precisely** (2-ary `Nat.Coprime` keeps its own
`coprime_no_head` label; relationless `∑`-goals now land in `big_operator`
instead of the undifferentiated no-relation bucket).

**The coverage delta (full-statement, all three sources), review-corrected:**

| source | before | after | delta |
|---|---|---|---|
| miniF2F | 147 = 30.1% | 151 = 30.9% | +4 |
| Lean-workbook | 19,532 = 65.7% | 19,570 = 65.8% | +38 |
| Goedel-Pset-v1 (1.73M) | 606,937 = 35.0% † | **673,521 = 38.9%** | **+66,584** |

† The slice's first-landed numbers (Goedel 679,586 = 39.2%, LW 19,574) carried
a cross-segment carrier-shielding over-count that adversarial review caught;
the correction is §"Review correction" below. The old baseline itself contained
1,146 rows of the same defect (goal↔hyp shielding predates this slice), so the
like-for-like corrected comparison is 605,791 → 673,521 = **+67,730**.

The `no_relation_in_goal` bucket itself: 258,495 → **9,540** on Goedel-Pset
(5 → 0 on miniF2F, 239 → 50 on Lean-workbook). It did not all become coverage —
most of it redistributed to its *true* labels (`∃`-goals, tuples, set-typed
lets), which is the honest outcome: the instrument now names the remainder
correctly instead of lumping it. The audited LOST count for the head extension
itself is **0** on every source: a full old-vs-new dual-classification pass
over all 1.73M rows shows the grammar changes dropped no previously covered
statement. (The review correction below then *deliberately* removes 1,146
old-baseline rows — but as over-counts being corrected, each with a per-row
audit trail, not as losses.)

**Scale surfaced a false-positive class again, and the audit caught it again.**
The first full run reported `covered_foreign_glyph_count = 6` — all six were
`let`-bound *lambdas* (`let f : ℝ → ℝ := (· * 60)`) or custom notation
(`a ⋆ b`): Lean's section dot `·` and the `⋆` glyph are invisible to the
identifier scan, so the bound name looked like a plain value. Two fixes, both
now regression-tested: a function-typed `let` sets the unknown-function flag
(its name is not a value slot), and a new `uninterpreted_notation` blocker
(`·`, `⋆`, `fun`/`λ`/`=>`) rejects anonymous functions wherever they appear
(28,924 statements now carry that precise label). Audit after:
`foreign_glyphs = 0, carrier_residual = 0`.

**Two honest disclosures.** (1) `unparsed` rose 168 → 192: 24 statements whose
multi-line lambda-`let` bindings the layout-approximating splitter refuses to
guess at; all 24 were previously *mis*parsed into the no-relation stub, none was
ever covered. (2) The duplicate rate FELL 34.6% → 24.1% (unique goals 1.13M →
1.32M): the old truncation had collapsed every `let x …` goal into the same
stub, so the previous dedup overcounted redundancy; unique covered goals rise
414,330 at 35.0% → **476,504** at 38.9%. (Correction note: this slice's commit
message and the first version of this paragraph misquoted the baseline as
414,428 — the committed v0.9 artifact pins `unique_covered_goals` = 414,330.
The commit message is immutable; this is the correction of record.)

**The twin null, a third time.** The 12 number-theory nodes form no new
cross-discipline twins — `group_counts` is unchanged
(`{shape: 30, typed: 31, family: 30, aliased: 32, mirror: 5}`). The predicate
heads wrapping the slots (`EVEN(n+m)` vs bare `a+b`) keep the skeletons apart
from the arithmetic corpora, exactly as SIN/COS did. Within the discipline the
grounding is real: the groundedness ledger's exact channel grew 469 → 495 and
the absorption guard holds without further weakening (exact-over-absorption
eases 4.9:1 → 4.7:1 by count, still clearly above the 4:1 floor; rate gap
0.116 < the 0.12 pin) — recorded as the second registered acknowledgment in
`tests/test_decompose_channels.py`.

### Review correction — the carrier signal must be segment-local (a caught over-count)

Independent adversarial review of this slice reproduced every headline claim
and then found the one it exists to find: `classify()` computed the field
signal (`: ℚ`/`: ℝ` ascription, coercion `↑`, `Real.` call, decimal literal)
over the WHOLE statement and passed it to every segment's carrier check. One
`: ℚ` in one binding therefore legitimized `/` and `-` over ℕ in *sibling*
segments — `Nat.div` and monus covered as if they were real division and
subtraction, precisely the over-count carrier-honesty exists to refuse. The
review's evidence rows make the semantics vivid: in Goedel-Pset-1082706 the
shielded `sample_size / total_students` is ℕ-division — it equals **0** in
Lean, and the covered statement is arithmetically false as formalized.

**The fix.** The signal is now segment-local (goal body, each `let` equation,
each hypothesis separately), and a field-**typed** `let` no longer sets the
statement-wide field carrier — its `(rhs : ℚ)` equation string is its own,
local signal. Integer-typed lets still register statement-wide, because an
integer carrier only ever *creates* gaps (the safe direction). Binder-declared
field variables (`(x : ℝ)`) remain statement-scoped — that is the pre-slice,
v0.9-reviewed semantics for variables that genuinely occur anywhere — which
leaves one disclosed asymmetry: `r^(n-1)` under an ℝ *binder* stays covered
while the same exponent monus under a ℚ-typed *let* is now a gap. Conservative
in exactly one direction. The `_carrier_residual` audit was un-blinded the same
way: it previously regexed the same concatenated text, so it was structurally
incapable of flagging this class; it now checks per segment, and the class it
would flag is regression-tested from both evidence rows.

**The correction, counted per row (triple-classifier pass: pre-slice /
slice-as-committed / fixed):**

| | count |
|---|---|
| rows losing coverage under the fix | **6,066** |
| — as `integer_division_no_head` (goal / hyp) | 3,300 / 476 |
| — as `nat_monus_no_head` (goal / hyp) | 1,905 / 382 |
| — as `integer_predicate_field_carrier` (argument-level hole, see below) | 3 |
| of the 6,066: already inside the OLD 606,937 baseline (goal↔hyp shielding predates the slice) | 1,146 |
| of the 6,066: inside this slice's new gain | 4,920 |
| rows gaining coverage (a ℚ-let no longer globally triggering the integer-predicate guard) | 1 |

Corrected numbers: Goedel-Pset full-statement **673,521 = 38.9%** (goal-only
829,949 = 47.9%, unique covered 476,504), Lean-workbook **19,570** (its 4
corrections are `Even ((3+√5)^n + (3−√5)^n)` — over ℝ, mathlib-`Even` is
trivially true of every real, so the formalization is vacuous and the corpus's
integer EVEN head must refuse it; all 4 were inside this slice's gain),
miniF2F unchanged at 151. The review estimated ~3,644 rows from a slightly
laxer segment notion; the uniform rule (every segment local, typed-let field
carriers local too) removes 6,066 — stricter than the review asked, in the
only honest direction, and it is what the evidence row 1082706 actually
requires. The same review follow-up closed the argument-level hole
(`Even ↑n`, `Odd (x : ℝ)`: field signal inside the predicate's own argument),
which realized 3 Goedel + 4 Lean-workbook corrections.

GC4/GC5 do not move (the corpus is unchanged at 241 nodes / 24 disciplines;
re-verified, not assumed), and the audit fields stay
`foreign_glyphs = 0, carrier_residual = 0` — now over a residual check that
can actually see the class it guards against. Corrections are first-class
here: the numbers above replace the slice's first-landed ones, and the commit
that landed them stays in history with this section as its correction of
record.

## v0.10 item 1 (cont.) — the quantifier/binder head: FORALL and EXISTS

After the relational/predicate slice, the two largest named gaps on
Goedel-Pset are the quantifier buckets: `existential_quantifier` 131,051 +
`universal_quantifier` 85,810 in the goal (12.5% of 1.73M), plus
`hyp:universal_quantifier` 10,063 + `hyp:existential_quantifier` 9,770
blocking full-statement coverage — 236,694 statements in all. Lean-workbook
carries 2,925 goal + 27 hyp; miniF2F 18 goal + 10 hyp. The house rule is to
measure before choosing, so the first step ranked what is actually inside the
buckets, with a prototype quantifier-prefix parser and a **would-cover
simulation**: strip the prefix, register the bound variables with their
declared carriers (untyped binders defaulting to ℕ, the same rule untyped
`let` numerals already follow), desugar bounded binders
(`∀ x > 0, P` → `x > 0 → P`, Lean's own elaboration), refuse shadowing, and
run the EXISTING classifier on the transformed statement.

**The ranked table (Goedel-Pset goal bucket, 216,861 statements):**

| shape | count | share | note |
|---|---|---|---|
| prefix chain, supported binder shapes | 143,462 | 66.2% | typed-numeric 109,048 + bounded/untyped 34,414 |
| — of which the body ALSO reduces (would-cover) | **60,223** | 27.8% | 53,920 with clean hypotheses; 3,093 via the ∃!-desugar |
| — body residue: unknown-function application | 28,033 | 12.9% | `f x`, sequence apps — the function-slot backlog |
| — body residue: non-prefix quantifier inside body | 21,779 | 10.0% | `∀ x, (∃ y, …) ∧ …` — stays a precise gap |
| — body residue: abs / monus / int-div / others | 31,427 | 14.5% | each keeps its precise pre-existing label |
| embedded quantifier (goal is not a quantifier prefix) | 48,812 | 22.5% | 25,260 inside →∧∨ composition, 12,776 iff-composed, **13,031 ¬-prefixed** (reachable: NEG is a head) |
| binder over unsupported domain | 23,595 | 10.9% | `f : ℝ → ℝ` 9,677; `ℝ × ℝ`/`Fin n`/custom structures 12,457; `Set`/`Finset`/`Polynomial` 1,461 |
| `∃!` unique existence | 7,099 | 3.3% | desugars to EXISTS/MEET/FORALL/IMPLIES/`=` — all carried |
| shadowed binder (bound name collides with an outer var) | 1,839 | 0.8% | refused precisely — per-name carriers are not tracked |
| quantifier inside a `let` binding | 987 | 0.5% | a Prop-valued binding; stays a gap |
| chain shapes | E 79,116 / A 77,595 / mixed 10,351 | | nesting is head-nesting, no new machinery |

Hyp buckets (19,833): the same analysis gives **11,287** would-cover (typed
8,204), directly unblocking full-statement coverage on rows whose goal already
reduces. Two guesses the measurement killed: the `∃ k, n = 2*k` parity-witness
shape is only **76 goal + 48 hyp** rows (the EVEN/ODD witness-definition nodes
are authored because they are the canonical definition of the heads' link to
EXISTS, not for bucket share), and single-equation `∃`-bodies (16,131) are
mostly NOT bare witnesses — 6,432 have the bound variable alone on one side.

### Design checkpoint (registered before the corpus was written)

**Representation.** Two new template heads, `FORALL(X, BODY)` and
`EXISTS(X, BODY)` — ordinary call heads to the matcher (non-commutative,
nothing declared in `HEAD_ALGEBRA`: binder exchange `∀x∀y = ∀y∀x` is true but
undeclared, the same honest under-declaration as associativity elsewhere).
The first argument is the bound variable's slot; binding structure is carried
by slot RECURRENCE in the skeleton (`FORALL⟨?0, EVEN⟨*(2, ?0)⟩⟩`), which the
skeleton's first-occurrence numbering makes alpha-invariant for free. Nested
quantifiers are nested head applications. Schematic predicate slots (`PRED`)
are applied as call heads, the established `F(ENDPOINT)` pattern from
calculus. Corpus first, as always: `data/logic` gains a `quantification`
topic (the classical first-order laws: instantiation, generalization, the two
quantifier De Morgan duals, the two distribution laws, ∀→∃ on an inhabited
domain, and the ∃!-expansion that grounds the classifier's desugar);
`data/number_theory` gains the EVEN/ODD existential-witness definitions,
tying the new head to the predicate heads of the previous slice.

**What the head claims.** A covered quantified statement reduces to a
skeleton whose every head the corpus carries — now including quantification
over a NUMERIC domain (a typed ℕ/ℤ/ℝ/ℚ binder or a defaulted-ℕ untyped one)
whose body reduces under every existing blocker/carrier/symbol check with the
bound variable as one more value slot. **What it does not claim:** the
template head does not carry the binder's domain (the node's `slot_schema`
does, exactly as for every other slot — carrier-honesty at ingestion does the
type work); it does not represent quantification over functions, sets,
tuples, `Fin n`, or custom structures (those keep precise labels — they are
the function-slot/structure backlog); it does not touch non-prefix
quantifiers except the ¬-prefixed chain, which is NEG-composition of a
carried head (the quantifier De Morgan nodes state exactly that composition).

**Carrier honesty, decided in advance.** (1) Quantifier-binder carriers are
SEGMENT-LOCAL in both directions: a `∀ x : ℝ` in the goal must not shield
Nat-division in a hypothesis (the review lesson), and a `∀ n : ℕ` in a
hypothesis must not manufacture gaps in the goal — the bound name cannot
occur outside its segment because shadowing is refused. (2) Untyped and
relation-bounded binders default to the ℕ carrier: Lean's own elaboration
defaults them absent a field signal, so `∀ x > 0, x + 1/x ≥ 2` IS a ℕ
statement as formalized (`1/x` is Nat.div) and stays
`integer_division_no_head`; a segment-local field signal lifts the default,
because the same signal is what pins Lean's unification to ℝ/ℚ. This is the
untyped-`let` rule applied to binders. (3) The pre-existing, disclosed
asymmetry stays: a statement-binder field variable is statement-scoped, so it
can shield a quantifier-ℕ-binder's monus *within the same segment* — the
`r^(n-1)` asymmetry from the segment-local review fix, inherited unchanged,
not widened. (4) `∃!` desugars to its Lean/FOL definition
(`ExistsUnique`: EXISTS + MEET + FORALL + IMPLIES + `=`, all carried heads),
grounded by the authored expansion node; classification-wise the uniqueness
clause re-checks the same body and adds one equation between two bound slots.

**Registered expectation (floors, from the simulation):** Goedel-Pset
full-statement +≈65,207 (53,920 goal-side + 11,287 hyp-side), goal-only
+≈60,223; Lean-workbook full +≈1,525; miniF2F full +≈8. Floors because the
simulation desugared only the FIRST quantified hypothesis per statement and
did not simulate ¬-prefixed chains at all. **What stays a gap, precisely
labeled:** embedded quantifiers in connective/iff position (~35,781 —
reaching them needs the flat segment checks restructured into an atom-tree
walk, a slice of its own), unsupported binder domains (~23,595), quantified
`let` bindings (987), shadowed binders (1,839), and every body whose inner
construct already had no head.

### The delta (adjudication of the registered floors), full-statement

| source | before | after | delta | registered floor |
|---|---|---|---|---|
| miniF2F | 151 = 30.9% | **161 = 33.0%** | +10 | +8 ✓ |
| Lean-workbook | 19,570 = 65.8% | **21,237 = 71.4%** | +1,667 | +1,525 ✓ |
| Goedel-Pset-v1 (1.73M) | 673,521 = 38.9% | **747,889 = 43.2%** | **+74,368** | +65,207 ✓ |

(Review-corrected: the slice first landed at Goedel 748,384 / LW 21,239;
adversarial review then caught the mixed-carrier chain shield — the
correction subsection below — which removed 495 + 2 over-counted covers.
These are the numbers of record.)

Goal-only: miniF2F 232 → 235 = 48.2%; Lean-workbook 20,180 → 21,885 = 73.6%;
Goedel-Pset 829,949 → **895,333 = 51.7%** (+65,384; unique covered goals
476,504 → **540,405**). Every floor was exceeded for the registered reasons:
the production classifier desugars EVERY quantified hypothesis (the
simulation stopped at the first) and reaches the ¬-prefixed chains the
simulation skipped. Goedel's full-statement gain decomposes as 60,844 goal-position + 13,524 hyp-position rows, drawn EXCLUSIVELY from the four
old quantifier buckets — no other reason class changed covered status, which
the dual pass verifies per row.

**LOST = 0, the house standard, on all three sources** — a per-row dual
classification pass (main @ d131e16, the numbers of record, vs this slice)
over all 1,732,594 Goedel rows and both committed extracts shows no
previously covered statement lost coverage, goal-only or full. The parser
was untouched and the pass asserts old/new parse agreement row-by-row;
`unparsed` stays 192 and the duplicate rate 24.1%.

### At 1.73M scale the audits fired three times, and each catch is now a test

1. `covered_foreign_glyph_count = 1`: Goedel-Pset-91093 covered
   `∃! x : ℚ, (2 ★ (2 ★ x)) = (1 ★ x) ∧ …` — the BLACK STAR operator is
   invisible to the identifier scan, the same class as `⋆` and the section
   dot from the relational slice. Classifier fix: the star family (★ ∗ ⊛)
   joins the `uninterpreted_notation` blocker; cost, exactly 1 covered row.
2. `covered_carrier_residual_count = 1`: Goedel-Pset-1326754
   `∃ (last : Rat), last = 1 /. 2` under an ℕ theorem binder — a LEGITIMATE
   cover (the segment's own binder declares the ℚ carrier; `divInt`
   coincides with rational division on these operands) that the AUDIT
   couldn't see, because it read only statement-level carrier flags. Audit
   fix, not a whitelist: `_carrier_residual` re-parses each segment's
   quantifier prefix with the shared extractor (the segmentation must be the
   one the classifier saw) while keeping its own independent carrier regex —
   and a test proves it still flags a ℕ-quantified division.
3. The step-1-style remainder inspection (before the numbers landed) caught
   the first cut of the binder-section parser labeling 10,691 rows
   `quantifier_malformed` when their binder merely contained parentheses
   (`∀ x ∈ Set.Icc (-3 : ℝ) (-1), …`, `∃ q : ℕ → (ℝ × ℝ), …`) — the same
   lesson as the `let` truncation: the biggest "malformed" bucket was the
   instrument's own parse. Fixed (group-lists require an all-whitespace
   residue; ⊆/∉-bounded and ⦃⦄ strict-implicit binders handled), the bucket
   collapses to **46** — mostly legal-but-mixed binder lists
   (`∀ (a : ℕ → ℝ) d, …`) the extractor refuses conservatively rather than
   truly unparseable text — and the 32 newly covered
   ⦃⦄-binder rows forced the audit-normalizer decision (binder brackets
   normalize; factorial `!` and set-builder braces stay foreign, asserted).

### What the buckets became (Goedel-Pset, goal position)

| label | rows | note |
|---|---|---|
| covered (was existential/universal_quantifier) | 65,841 | +35,255 from ∃-bucket, +30,586 from ∀-bucket |
| `quantifier_embedded` | 62,142 | connective/iff/let/nested position — the successor slice |
| `quantifier_function_binder` | 21,370 | with `unsupported_symbol:f` bodies (28k), the function-slot backlog |
| body residues under a supported prefix | ~55k | each keeps its pre-existing precise label (abs 43,472 †, monus 41,239 †, int-div 40,442 †, …) |
| `quantifier_shadowed_binder` | 2,779 | refused re-quantification of an outer name (`theorem (a b : ℤ) : ∀ a b, …`) |
| `quantifier_structure_binder` / `set_or_finset` | 1,409 / — | membership and ⊆-bounded binders rejoin the set bucket |
| `quantifier_over_sort` | 457 | second-order (`∀ p : Prop`) |
| `quantifier_malformed` | 46 | conservative parse-limit refusals (mixed group+bare binder lists like `∀ (a : ℕ → ℝ) d, …` — legal Lean the extractor declines to guess at) plus truly malformed text |

† statement-wide bucket totals after redistribution, not quantifier-only.
Hypothesis side: `hyp:quantifier_embedded` 1,234, `hyp:quantifier_function_binder`
411, `hyp:quantifier_shadowed_binder` 506, `hyp:quantifier_malformed` 3.
Lean-workbook's residue: `quantifier_function_binder` 275, `quantifier_embedded`
187, shadowed 60; miniF2F's: 5 embedded, 1 function-binder.

### Corpus, matcher, pins — and one guard direction that moved

Corpus 241 → **251** (24 disciplines): 8 quantifier laws in `data/logic`
(new `quantification` topic), 2 witness definitions in `data/number_theory`.
Matcher `parse_problems: 0`, `slot_schema_gaps: 0`, `ladder_violations: 0`;
`check_regeneration` byte-identical; `validate_nodes` green over 251. One
`verified_by` MOVED, not added: `not_forall_iff_exists_not` (14 steps in the
committed prover artifact) now sits on the node that states exactly what it
proves — still honestly UNTRANSLATABLE to the propositional-only
correspondence checker, so it remains reported-not-verified.

**The twin null, a FOURTH time:** `group_counts` is unchanged
(`{shape: 30, typed: 31, family: 30, aliased: 32, mirror: 5}`). The binder
heads wrapping PRED slots twin with nothing — quantifier De Morgan does not
twin with propositional De Morgan (the binder head is real structure), which
is the same honest separation SIN/COS and EVEN/ODD produced.

GC4 pins moved with the corpus growth (mean 0.776 → 0.781, exact 495 → 531,
pattern 91 → 99, constituents 212 → 222) under the THIRD registered
acknowledgment in `tests/test_decompose_channels.py`. The absorption COUNT
floor holds unweakened: e_best 369 > 4 × a_best 85, ratio **4.3:1** over the
4:1 floor. **One guard direction moved and is flagged for maintainer
review rather than absorbed:** the rate reading is no longer a wash —
absorption's best-owner external rate 85.9% vs the exact channel's 69.5%, a
16.4-point gap against the old < 0.12 pin. Cause: this slice's new exact
constituents ground almost entirely same-corpus (the quantifier laws ground
in one another), diluting exact's external rate, while its 8 absorbed
constituents (NEG- and MEET/JOIN-wrapped binder compositions) mostly absorb
external-owned patterns. The refutation of the retracted "absorption
concentrates cross-discipline credit" inference now rests on the count
dominance alone; the new gap is pinned at its measured value so further
drift is a fresh decision, and the decompose stdout sentence now describes
the data instead of repeating the v0.7 adjudication.

**Disclosed limits of this slice:** embedded quantifiers (62k Goedel goal
rows) need the flat segment checks rebuilt as an atom-tree walk; binder
domains beyond the numeric carriers (functions 21k, products/`Fin n`/custom
structures, sorts) wait on the function-slot and structure heads; shadowed
binders are refused (2.8k) because per-statement carrier flags cannot say
"x is ℝ here and ℕ there"; and the pre-existing statement-scoped-field
asymmetry is inherited unchanged — a theorem-level `(y : ℝ)` can still
shield a quantifier-ℕ-binder's monus within the same segment, the disclosed
`r^(n-1)`-class conservatism trade recorded at the segment-local review fix.
One further carrier-table item, review-filed for the next carrier slice
(also in docs/BACKLOG.md): `ℝ≥0`/`NNReal` sits in `_FIELD_TYPES`
(pre-existing, v0.9), but mathlib's NNReal subtraction is truncated —
monus-family, not the field `-` head — so `∀ x : ℝ≥0, x - 1 ≤ x` covers
under a head that misreads its subtraction. Realized instances not yet
counted; the fix belongs to the carrier-honest number-field slice
(ROADMAP-v0.10 item 1, last bullet), not to a one-line patch here.

### Review correction — the mixed-carrier chain shield (a caught over-count, fourth cycle)

Independent adversarial review of this slice reproduced the headline numbers
and caught the class this project's audits exist to catch, one level deeper
than the slice's own three catches: `_quantifier_segment` returned ONE field
flag for the whole segment, so a chain mixing carriers —
`∀ (d : ℚ) (n : ℕ), …` — let the ℚ binder shield a sibling ℕ binder's
Nat.div/monus in conjuncts that never touch `d`. The review's evidence rows
make the semantics vivid: `4 / m` with `m : ℕ` (Goedel-Pset-846154) is
Nat.div and the covered claim is value-breaking; the `(n − 2) · 180` polygon
rows (216780, 236097) cover a ℕ monus; a VACUOUS `a : ℝ` binder shielded
statement-ℤ `Int.div` (1684555); and a quantifier-ℝ binder shielded a
statement-ℕ `1/a` (968965). Credit where due: the finding is the review's.

**The fix, both halves.** (1) Classifier: when a chain's field carrier mixes
with an integer-or-unknown carrier — its own or the statement's — the field
flag is demoted for that segment, and the division/monus falls to the
integer reading's existing precise gap, the same conservative direction as
the ℕ default for untyped binders. An in-segment textual signal (`↑`, `: ℚ`
ascription, decimal) still legitimizes, exactly as everywhere else.
(2) Audit: `_carrier_residual`'s binder excuse now fires only for PURE-field
chains — before this, its `continue` and the classifier's shield fired on
the same one-boolean signal, so the audit was structurally blind to the
class it guards (the same un-blinding the segment-local review forced on the
concatenated-text audit). Both halves are regression-tested from the
evidence rows, with controls: the `∀ (n : ℕ)`-only variant already refused
correctly, pure-field chains keep dividing, `↑n / 2` keeps its coercion, and
int+field mixes keep `-` (integer subtraction is a real head).

**The correction, counted (per-row dual pass, slice-as-committed → fixed,
all 1.73M rows plus both extracts):** Goedel loses **495** full-statement
covers (331 `integer_division_no_head` + 94 `nat_monus_no_head` in goal
position, 42 + 28 in hypotheses; 457 goal-only), Lean-workbook loses **2**,
miniF2F **0**; no row gains. That is ~9× the review's 56 FLAGGED rows (~35
confirmed on hand-adjudication; the spot-verify later adjudicated ~10 of the
56 as legitimate covers), because the uniform rule also refuses the
elaboration-ambiguous
residue a text-level instrument cannot attribute — `n * (a₁ + aₙ) / 2`
mixes, and only Lean's elaborator knows whether the `/` landed in ℚ via
coercion; `∀ x > M` with `M : ℝ` binds x at ℝ, but the bound's type is
inference the classifier does not perform. Stricter than the review asked,
in the only honest direction — the same trade as the segment-local
correction (6,066 removed against an estimated 3,644).

**Corrected numbers of record:** Goedel-Pset full **747,889 = 43.2%**
(goal-only 895,333 = 51.7%, unique covered 540,405; like-for-like delta vs
the pre-slice record +74,368 full / +65,384 goal-only, LOST still 0 by the
re-run triple pass), Lean-workbook **21,237 = 71.4%**, miniF2F unchanged at
**161 = 33.0%**. Audits `foreign_glyphs = 0, carrier_residual = 0` — the
latter now over a check that can see mixed-chain shielding.

**Two smaller review corrections, same cycle.** (1) A corpus factual error:
`quantifier_negation_universal`'s invariant named "¬∃¬-to-¬∀" as the
intuitionistically surviving direction — a direction valid in no logic; the
valid one is ∃¬ → ¬∀, as the node's own failure_modes always said. Fixed in
the seed, regenerated (node COUNT unchanged, so GC4/GC5 do not move;
re-verified, not assumed). (2) The design note's "alpha-invariant for free"
is a Barendregt-style NAMING CONVENTION, not a theorem: first-occurrence
placeholder numbering is invariant under whole-statement injective renaming,
and the corpus templates deliberately reuse the `{x}` slot across sibling
binders — a future twin authored with distinct inner binder names would NOT
match until normalized. Recorded here so the convention is a documented
choice rather than an accidental claim.

## Language lane — WOLD lexicon: the first empirical multilingual source, and its measured reach (2026-08-12)

**What was pinned.** lexibank/wold `v4.2` (2026-07-17), the CLDF dataset of
the World Loanword Database — release zip SHA-256-pinned in
`data_sources/manifest.json` (`git-lexibank-wold`), license verified INSIDE
the archive (LICENSE = full CC Attribution 4.0 International text;
`metadata.json` declares `CC-BY-4.0`), required citations carried verbatim in
the manifest entry and `data_sources/derived/wold/NOTICE.md`. House rule
applies unchanged: a lexical source enters at **empirical** — it never
grounds a frame verdict and never appears in `verified_by`.

**The extract.** `scripts/ingest_wold.py extract` → committed
`data_sources/derived/wold/lexicon.json` (~0.8 MB): the 1,460 core LWT
meanings (Haspelmath-2009-1460) with word forms for a DECLARED six-vocabulary
subset — English, Dutch, Romanian, Japanese, Vietnamese, MandarinChinese
(11,155 forms). Why these six: English is the repo's realization language;
Dutch is the only vocabulary attesting all 1,460; Romanian is the
highest-coverage Romance vocabulary (Spanish — the natural pick next to
`corpusdata-span` — is only a DONOR language in WOLD, not one of the 41
recipient vocabularies; disclosed, not silently substituted); the last three
are the highest-coverage non-Indo-European vocabularies across three
families. Byte-identical regeneration from the SHA-verified zip, same
discipline as the miniF2F/Lean-workbook extracts.

**The reach number (measure before claiming).** Of the 1,460 meanings, how
many connect to vocabulary the repo has TODAY (`experiments/wold_reach.json`;
exact match after `lemma_key` normalization, no stemming)?

| target | vocab size | mapped | pct |
|---|---|---|---|
| langgen toy lexicon (`experiments/langgen.py`) | 41 | 27 | 1.8% |
| data/*/nodes.json metadata tokens | 817 | 58 | 4.0% |
| Open English WordNet lemmas (pinned OEWN 2025) | 127,311 | 1,394 | 95.5% |
| **mapped to any** | | **1,394** | **95.5%** |

Unmapped: **66** — plurals the no-stemming rule refuses to guess ("embers",
"gums"), pronouns and kin descriptions WordNet has no lemma for ("he/she/it",
"the mother's brother"). The honest reading: WOLD connects to the repo's
*lexical* layer (WordNet) almost completely, and to the repo's *own* concept
vocabulary barely at all (4%) — a concept→multilingual-forms bridge now
exists, but the corpus names ~60 of these everyday concepts. Nothing is
wired into any runtime path in this slice; the number is the deliverable.
## v0.10 item 1 (cont.) — embedded quantifiers: the atom-tree walk

*(2026-08-12, the successor slice the quantifier head named. Measured before
designed; designed before coded — this section is the registered checkpoint.)*

### Step 1 — what the 62,142-row bucket actually is

`quantifier_embedded` is a whole-segment blocker verdict: any ∀/∃ the prefix
extractor did not consume, anywhere in a checked text. Measured composition
(per-row dual pass of a prototype walk against main `82ca355`, all 1,732,402
parsed Goedel rows; positions and shapes from the effective checked text,
i.e. after any supported prefix was already extracted):

| position of the surviving ∀/∃ | rows | share |
|---|---|---|
| top of the goal body, under a connective | 36,584 | 58.9% |
| inside the BODY of a supported prefix chain | 24,801 | 39.9% |
| inside a `let` equation only | 757 | 1.2% |

Top shapes (connective signature at the split point × quantifier mix):
`∧`+forall 5,214+4,538, `→`+exists 3,034+1,702, `↔`+exists 2,658,
`∧`+exists 2,551+2,087, `∧`+forall-depth-2 2,309, `↔`+mixed 2,193,
`∧`+mixed 2,190, `↔`+forall 1,879, `→∧`+exists 1,688, `→`+forall 1,642 — the
iff-of-existence, claim-∧-witness, and hypothesis-∀ shapes the roadmap
predicted, plus long ∧-chains carrying one quantified conjunct.

**What the walk reaches, honestly:** 24,767 of 62,142 goal rows (39.9%)
would cover — every leaf reduces under the EXISTING machinery with no new
head. The other 60% fails a leaf check for reasons the flat blocker was
hiding behind the quantifier glyph, and redistributes to its own precise
labels: `unsupported_symbol:*` 12,989 (mostly `f`,`a`,`x` — the function-slot
backlog measured through one more veil), `no_relation_in_goal` 4,217,
residual `quantifier_embedded` 4,170 (term position: set-builders
`IsLeast {n | ∀ …}`, Prop-valued equalities `(∃ …) = False`, plus the 757
quantified lets — genuinely out), `absolute_value` 3,164, `nat_monus` 2,823,
`vector_or_module_op` 2,150, `quantifier_shadowed_binder` 1,923,
`integer_division` 1,498, `quantifier_function_binder` 1,262, and a long
precise tail. Hypothesis side: of 1,233 `hyp:quantifier_embedded`, 833
would cover. The bucket stays the top FEASIBLE pick: `set_or_finset`
(87,483) and `big_operator` (74,437) are larger but need heads the corpus
does not carry; this slice needs zero new heads.

### Design checkpoint (registered before the classifier changed)

**The walk.** Where the flat path's verdict on a GOAL-BODY or HYPOTHESIS
segment would be `quantifier_embedded` — and only there — the segment is
re-judged by an atom-tree walk: split the text at depth-0 ∧/∨/→/↔ (stopping
at the first depth-0 ∀/∃, whose Lean scope swallows everything rightward),
strip ¬-wrappers and whole-span parens per part, and recurse. Leaves are
either (a) quantifier-led: the EXISTING prefix extractor runs on the leaf,
its binder rules unchanged (ℕ-default for untyped/relation-bounded binders,
bounded-binder desugar, ∃! via the ExistsUnique expansion, precise refusals
for function/structure/sort/malformed binders), and the walk recurses into
the desugared body; or (b) quantifier-free: the leaf must be prop-shaped and
pass every existing blocker/carrier/symbol check. Nothing else changes:
`let` equations keep the `quantifier_embedded` refusal (a quantified let-RHS
is a Prop-valued binding), and a segment the flat path already judged some
other way is not re-judged — so the dual pass can lose nothing and gain only
from the two targeted buckets.

**Scope hygiene, decided in advance.** (1) Binder names are tracked PER
SUBFORMULA: a leaf's bound names extend the value slots and carriers for its
own subtree only. (2) Shadowing is refused on scope OVERLAP: a leaf binder
that collides with a statement binder, a domain var, or an ENCLOSING
quantifier's binder anywhere on its path is `quantifier_shadowed_binder`
(slot-recurrence binding cannot express two carriers for one name in one
scope chain). Disjoint SIBLING scopes reusing a name — `(∃ k, n = 2*k) ∨
(∃ k, n = 2*k+1)` — are alpha-independent and accepted: each occurrence of
the name sits inside exactly one binder's subtree, so skeleton recurrence
stays unambiguous. (3) Carrier honesty is leaf-local, which is strictly
finer than segment-local: a field signal in one conjunct legitimizes `/`/`-`
in that conjunct's subtree only — the mixed-carrier chain shield applies
per quantified leaf against the flags inherited on its path (a ℚ binder in
one branch cannot shield a sibling branch's Nat.div). The one disclosed
asymmetry is inherited unchanged, not widened: a statement-binder field
variable is statement-scoped and reaches every leaf, exactly as it reaches
every segment today. (4) A ∀/∃ that is not leaf-leading after the split —
term position (set-builder bodies, Prop-valued equality operands, function
arguments) — keeps the `quantifier_embedded` label; a recursion-depth cap
(40) refuses adversarially deep nests conservatively.

**Head carriage, verified node-by-node (no corpus change).** The walk
composes only heads the corpus already carries. FORALL/EXISTS under
connectives are exhibited by the 8 quantification laws + 2 witness
definitions: FORALL under IMPLIES (`universal_instantiation`,
`universal_implies_existential`), under NEG (`quantifier_negation_universal`),
under MEET (`universal_conjunction_distribution`, RHS), under `=`/IFF (both
De Morgan nodes, both distribution nodes); EXISTS under IMPLIES
(`existential_generalization`, subalternation), under NEG
(`quantifier_negation_existential`), under JOIN
(`existential_disjunction_distribution`, RHS), under `=`/IFF (De Morgan,
distribution, both witness definitions); nested quantifier-under-quantifier
and IMPLIES-under-FORALL-under-MEET-under-EXISTS
(`unique_existence_expansion`). Two pairs are not pairwise exhibited —
EXISTS directly under MEET, FORALL directly under JOIN — and the claim made
for them is exactly the head-wise standard in force since the miniF2F
write-up ("every internal node is a head the corpus carries"), the same
standard under which MEET/JOIN compositions of relation atoms have been
accepted since the relational slice. No new HEAD is required anywhere in the
walk, so the corpus does not change and the GC pins must not move — the
acknowledgment ledger stays at three entries.

**Registered expectation.** The simulation is an exact mirror of the
production hook (same extractor, same leaf checks), so these are point
expectations and floors at once: Goedel-Pset full **+24,874** (24,041
goal-position + 833 hyp-position) → 772,763 = 44.6%, goal-only **+24,767** →
920,100 = 53.1%; Lean-workbook full **+31** → 21,268 = 71.5%, goal-only +35;
miniF2F full **+2** → 163 = 33.4%, goal-only +2. LOST = 0 per row over all
1.73M + both extracts; every gain from `quantifier_embedded` /
`hyp:quantifier_embedded` only. Refused rows may only move to equal-or-finer
labels (the 12,989-row unmasking of `unsupported_symbol:*` is the largest
single redistributive effect, and is a finding in itself: the function-slot
demand is ~18% bigger than the named `quantifier_function_binder` bucket
shows).

### The delta (adjudication of the registered expectations), full-statement

| source | before | after | Δ | registered | verdict |
|---|---|---|---|---|---|
| miniF2F | 161 = 33.0% | **163 = 33.4%** | +2 | +2 | exact |
| Lean-workbook | 21,237 = 71.4% | **21,268 = 71.5%** | +31 | +31 | exact |
| Goedel-Pset-v1 | 747,889 = 43.2% | **772,763 = 44.6%** | +24,874 | +24,874 | exact |

Goal-only: Goedel 895,333 → **920,100 = 53.1%** (+24,767; unique covered
540,405 → 563,636), Lean-workbook 21,920 = 73.7% (+35), miniF2F 237 = 48.6%
(+2). Every registered value hit to the row — the simulation was an exact
mirror of the production hook, and the dual pass (verify_slice per-row over
all 1.73M + both extracts) proves LOST = 0 with every gain drawn from
`quantifier_embedded` / `hyp:quantifier_embedded` only. Unparsed stays 192;
the parser is untouched. Corpus unchanged (251 nodes / 24 disciplines,
exactly as the design checkpoint required), so the GC pins did not move,
README/nodes counts stand, and the acknowledgment ledger stays at three
entries.

### What the buckets became (Goedel-Pset, goal position)

`quantifier_embedded` collapses 62,142 → **4,170** (term-position residue:
set-builder bodies under `IsLeast/IsGreatest`, Prop-valued equality
operands, quantified lets 757, past-cap nests) and `hyp:quantifier_embedded`
1,233 → 50. The masked defects surface under their own names:
`unsupported_symbol:f` 49,030 → 55,045, `absolute_value` 43,472 → 46,636,
`nat_monus` 41,239 → 44,062, `integer_division` 40,442 → 41,940,
`no_relation_in_goal` 10,971 → 15,188, `vector_or_module_op` 10,783 →
12,933, `quantifier_function_binder` 21,370 → 22,632,
`quantifier_shadowed_binder` 2,779 → 4,702. The top of the gap table is now
`set_or_finset` 87,483 / `big_operator` 74,437 / `unsupported_symbol:f`
55,045 — the first two need heads the corpus does not carry (membership,
big operators), the third is the function-slot design the roadmap already
names. Lean-workbook's embedded residue: 2; miniF2F's: 2.

### The audit fired once at 1.73M, and the catch is a class fix

`foreign_glyphs=1`: Goedel-Pset-251446, a LEGITIMATE cover
(`(¬(∀ {α : ℝ} {n : ℕ} (h : …), ∃ x, …)) ∧ (∀ …)` — NEG∘FORALL against its
un-negated twin, every head carried) whose SECOND consecutive
implicit-binder brace group the audit normalizer left foreign — the old
pattern normalized only a brace group DIRECTLY after the quantifier glyph.
The normalizer now reaches every group of one binder section (crossing
earlier groups, never a comma — the section boundary — nor another brace;
set-builder `|` still excluded) and runs to a fixpoint; negative controls
pin that a brace past the binder comma and a set-builder inside the section
stay foreign. Audits end 0/0 legitimately. Suite 892 → 905 (+12 walk tests
including the negative-control matrix, +1 normalizer regression).

### Review correction — nesting defeated the mixed-carrier shield; the fix is atom contact (fifth cycle)

Independent adversarial review reproduced every mechanical check and then
found the class this slice's own design note failed to carry one level
down: `_tree_walk` demoted only a chain's OWN field carrier — an INHERITED
field flag was never revoked when a descendant leaf declared ℕ/ℤ/unknown
binders. The probe pair makes it exact: `∀ x : ℝ, x = x ∧ ∀ n : ℕ,
n/2*2 = n` covered while its single-chain spelling `∀ (x : ℝ) (n : ℕ), …`
refused — the registered statement-level rule, violated one nesting level
down. Realized rows: Goedel-Pset-704685 (a prefix `∃ l : ℝ` shielding
`4/a` under an inner untyped-ℕ `∀ a > 0`) and 1586260 (an unused statement
binder `(m : ℝ)` shielding `4/x` under ℕ-defaulted `∃ x y` conjuncts).
Credit where due: the finding, the probe pair, and the 1,259-row flip list
are the review's.

**The fix chosen: atom contact, not the blanket revoke.** The reviewer's
hand-adjudication showed most blanket-flips are honest Lean-coercion covers
— the field variable SHARES the atom (`x = f / g` with `x : ℝ` forces the
ℝ reading), which is attribution evidence a text-level instrument can act
on. So field carriers with decidable names now shield walk leaves BY NAME,
on atom contact only: (1) an unmixed quantifier chain's field-typed binder
names join the walk's contact set (gated by the `_q_field_unmixed`
predicate against inherited flags, so identical text gets identical
verdicts in prefix and embedded position); (2) a PURE-field statement's
value vars shield by name too — exact, not approximate, because
`value_vars` only ever holds numerically-typed names, so `has_field` with
no nat/int carrier means every one of them is field-typed; (3) a MIXED
statement keeps the blanket boolean — per-name types of statement binders
are not in the committed extracts, contact is undecidable there, and the
blanket is precisely the flat path's disclosed `r^(n-1)` asymmetry at its
pre-existing width. A leaf with no contact, no textual signal, and no
blanket is demoted to the integer reading's precise gap.

**The correction, counted (exact dual pass, pre-fix classifier vs fixed,
all 1.73M rows + both extracts):** Goedel removes **375** full covers (212
`nat_monus`, 131 `integer_division`, 19+13 hyp-side; 44 quantifier-origin,
319 pure-field-statement, 12 of them same-class rows the review's probe
variant missed) and **regains 7** the old blanket had FALSELY REFUSED —
`Odd p` / `Nat.Prime p` over genuine ℕ binders inside pure-field
statements, where the blanket leaked into the integer-predicate check and
misattributed the field carrier to `p` (`integer_predicate_field_carrier`);
contact fixes both directions, and `Even x` over an actual field var stays
refused because the var is its own contact. Net Goedel **−368** full /
−371 goal-only; Lean-workbook −1 (lean_workbook_15817, the known
honest-cover cost of atom granularity: `x` is pinned to ℝ by the atom that
touches `A`, but the bound conjunct `x − 2 ≠ 0` alone shows no evidence —
refused in the conservative direction, disclosed per precedent); miniF2F 0.
Of the review's 1,259 blanket-flips, 896 keep covering (contact or mixed
blanket, including 160 of the 204 quantifier-origin coercions the sample
adjudicated honest), 363 are removed.

**Numbers of record, corrected:** Goedel-Pset full **772,395 = 44.6%**
(goal-only **919,729 = 53.1%**, unique covered 563,296; like-for-like vs
base +24,506 full / +24,396 goal-only, LOST=0 by the re-run per-row pass),
Lean-workbook **21,267 = 71.5%** (goal-only 21,919, +30/+34 vs base),
miniF2F unchanged **163 = 33.4%**. Audits 0/0. Suite 905 → 912 (+4
nested-shield regressions incl. the probe pair and both realized-row
shapes with positive controls, +3 statement-origin contact/blanket pins).

**Two disclosures attached to the registered design, per house style.**
(1) The design checkpoint's carrier sentence — "the one disclosed asymmetry
is inherited unchanged, not widened" — was INACCURATE as written: the walk
as first landed also blanket-inherited QUANTIFIER-origin field flags into
nested leaves (204 realized rows had no statement field binder at all),
which is a widening this correction removes. The registered text stands
uncorrected above, as registered; this paragraph is the correction. (2) The
carrier-residual audit reads statement + outermost-chain carriers only; a
nested chain's carriers inside a desugared body are invisible to it, so the
ledger audit is structurally blind to this class in both directions — the
guard is the classifier's contact rule plus its regression tests. Making
the audit see nesting would mean reimplementing the walk inside it and
forfeiting its independence; left as a known limit, flagged for the next
review.

## v0.10 item 2 — the external verifier: what a passing check actually certifies (2026-08-12)

Design registered before implementation in `docs/DESIGN-external-verifier.md`
(predictions P1–P9 frozen in §7, adjudicated exact-to-the-row in §8). This
section is the numbers-of-record summary; the argument lives in that note.

**What shipped.** `scripts/external_verifier.py` is a transition authority
with two live backends behind one interface: `lean4` invokes the pinned
toolchain's binary DIRECTLY by path (an absent toolchain is a REFUSAL, never
a download) and requires exit 0, no warnings, and an axiom footprint inside
`{propext, Classical.choice, Quot.sound}`; `python-tests` runs
`py_compile` → `mypy --strict` → `unittest` under a CPython audit hook that
refuses sockets, subprocesses and out-of-sandbox writes — a **discipline**
boundary, not a security boundary, and the verdict's `checks` list says so
rather than claiming a jail. Verdicts are committed ledger objects (LF,
sorted keys, no timestamps, never a bare boolean) over
`{pass, fail, refused}`, and `recheck` re-runs one from its own pins.

**The honesty boundary, which is the point of the item:** a passing check
certifies what it checks, not correctness in general. A `lean4` PASS says
*this pinned source elaborates cleanly under this pinned toolchain and the
named theorem's axiom footprint is inside the allowed set* — not that the
theorem formalizes the prose statement citing it (that stays the
correspondence rung's separate, shape-only claim), and not anything about
bytes it did not pin.

**The first ingested `verified_by`, end to end.** `lean_workbook_1041`
(`13 ∣ 2^30 + 3^60`, from the pinned Lean-workbook extract) is ground
divisibility, decidable in **core Lean** — so the chain is buildable with
the toolchain actually installed: pinned source → PASS verdict (axioms
exactly `[propext]`) → transitions traced by `prover/ExtractData.win.lean`
(not hand-written) → digest pin in the manifest → the node's link →
`verified_by_errors` provenance re-check → correspondence CORRESPONDS. Links
16 → 17; corpus 251 → 253; validator green over 24 corpora.

**Where the bridge stops, recorded where it applies.** `lean_workbook_10202`
(`2^21 ≡ 1 [ZMOD 7]`) needs Mathlib, which is outside the hermetic budget
(multi-GB fetch, network at verification time); it enters `formal` with NO
link and writes that reason into its own `semantic_interpretation`.
`lean_workbook_10411` (`(2014^2015) % 121 = 34`) is TRUE, ground, and still
not provable by the shipped options — `decide` exceeds
`exponentiation.threshold` and closes the declaration with `sorryAx` — so it
is committed as a **FAIL verdict** over its own probe source, referenced by
no artifact and therefore backing nothing. The verifier was NOT taught to
raise the option until the check passed; a verifier that tunes its own
options is not an authority.

**The correspondence rung's second fragment.** Zero-hypothesis goals over
numerals and `+ * ^ % ∣ = ( )` only. `-` (monus), `/` (floor division),
order relations and every identifier are refused, not guessed — the v0.9
`Nat.div` carrier lesson applied to a new surface. Ground templates have no
slots, so CORRESPONDS is exact structural identity and a wrong literal is a
MISMATCH: the `DIVIDES(7, 2^30 + 3^60)` decoy citing the 13 theorem is
adjudicated MISMATCH, and so is a wrong exponent, while the prior 16 links
keep byte-identical verdict AND route.

**Ledger movement (P9).** `group_counts {shape 30, typed 31, family 30,
aliased 32, mirror 5}` — unchanged, the **fifth** consecutive twin null.
GC4 moved by DENOMINATOR DILUTION only: mean groundedness 0.781 → 0.774,
external 0.494 → 0.490, external lower 0.223 → 0.221, min-family-1 recursive
244 → 250 over 126 → 128 statements, with **not one constituent moving on
any channel** (531 exact / 99 pattern / 222 statements-with-constituents all
identical). Both new nodes are fully ground, own nothing anywhere in the
corpus, and contribute groundedness 0.0. The fourth registered
acknowledgment records exactly that, appended without touching the prior
three. Grammar-coverage numbers are untouched this slice by construction:
`scripts/grammar_coverage.py` and the three ingest scripts are byte-identical
to the base commit, so Goedel 44.6% / Lean-workbook 71.5% / miniF2F 33.4%
stand as measured in the previous slice.

**Disclosure.** The first FAIL verdict written embedded this checkout's
absolute path in `evidence.reason` and `evidence.output_tail` (Lean prints
absolute paths in diagnostics), which would have made a committed ledger
reproducible on exactly one machine. The design's byte-reproducibility
clause had named timestamps and key order and missed this. Fixed by folding
pinned inputs' own paths back to their repository-relative names before
anything is digested; both PASS verdicts regenerate byte-identically across
the fix, which is the evidence the fold touched only failing output.

**Second disclosure — the sandbox's write rule had a hole, and it fired.**
The design named ctypes and hostile C extensions as the audit hook's known
evasions. The hole that mattered was neither: the `open` audit event carries
`(path, mode, flags)` and the mode is `None` for every low-level open —
`os.open`, `_io.FileIO`, and CPython's own bytecode-cache writer — while the
hook read only the mode. A `python-tests` run with a cold cache **wrote
`__pycache__` into the repository** and still reported PASS, under a `checks`
line claiming out-of-sandbox writes are refused. The rule reads the flags
now, and the runner is invoked with `-B`; the committed verdict's evidence
digest is byte-identical across the fix, and the cold-cache run is now the
same run as the warm one. The discipline-boundary caveat stands as written —
it just was not the reason this one leaked.

**Third disclosure — the WOLD reach number moved, and moved on PROSE.** The
corpus-token target of the WOLD reach table above (dated 2026-08-12, earlier
the same day) recounts `data/*/nodes.json` metadata tokens, so the two
ingested nodes moved it: vocab 817 → **826**, mapped 58 → **59**, mapped-any
1,394 → **1,395**, unmapped 66 → **65**. The newly mapped meaning is `24-03`
= **WITHOUT** — which entered the token vocabulary from the phrase "formal
WITHOUT a bridge" in `lean_workbook_10202`'s own `semantic_interpretation`,
not from any mathematical content. Worth stating plainly: that target
measures the corpus's PROSE vocabulary as much as its concept vocabulary, so
it will drift with authoring style, and a reading of it as "concepts the
corpus names" is generous by exactly that much. The table above stands as
first measured; `experiments/wold_reach.json` carries the recount, and its
regeneration test is what caught the drift.

## v0.10 item 3 — programming as a first-class discipline

Design registered first: `docs/DESIGN-programming-discipline.md`. Adjudication
exact to the row in that file's §9. Numbers of record here.

**The vocabulary decision.** A `python-tests` verdict MAY ground a
`verified_by` link, with `system: "python-tests"`. PROVEN stays
`system == lean4`. The three programming nodes are `epistemic_status:
formal` and write the honesty boundary at node level. Correspondence
still scores 16 CORRESPONDS / 1 UNTRANSLATABLE / 0 MISMATCH over the 17
lean4 links; the three new citations are skipped, not UNTRANSLATABLE.

**Source.** TheAlgorithms/Python `maths/greatest_common_divisor.py` at
commit `f5988cc`, MIT, one-file pin. CodeNet declined (submission terms).
thuva4/Algorithms declined as primary (TypeScript). Stein is first-party
and disclosed as the name-similar non-twin.

**End-to-end.** Three PASS verdicts, three manifest entries, three nodes
generated by `seed_programming.py` under the verdict-backed rule. The
drop-abs mutation is a committed FAIL, cited by no artifact and no node;
`recheck` reproduces `fail`. Validator green over 256 nodes / 25 corpora.

**Twins vs the name baseline.** T_rec and T_it share the typed skeleton
`GCD⟨?0:V, ?1:V⟩ = ITE⟨EQ⟨?0:V, 0⟩, ABS⟨?1:V⟩, GCD⟨?0:V, MOD⟨?1:V, ?0:V⟩⟩⟩`
and form one group of size 2 at shape/typed/family/aliased. T_st is in
none of those groups. The token-`gcd` baseline forms all 3 pairs on the
named set. Matcher precision 1.0 vs baseline 1/3; both recall the true
pair. Zero parse problems, zero slot gaps.

**Ledgers (P9).** Corpus 253 → 256, disciplines 24 → 25. `group_counts`
{shape 31, typed 32, family 31, aliased 33, mirror 5} — the first
twin-group movement after five consecutive nulls, registered before the
matcher ran. GC4: mean 0.774 → 0.779, exact 531 → 550, pattern 99 → 100,
statements-with-constituents 222 → 226, external 0.490 → 0.499, external
lower 0.221 → 0.223. Not dilution: the Euclid pair are self-headed GCD
recurrences (groundedness 1.0); Stein is 0.455. Absorption count floor
holds (387 > 4 × 86). Rate gap 0.164 → 0.156. Fifth acknowledgment
appended to `tests/test_decompose_channels.py`.

**Specialization (P10).** `specialize.py` ran unchanged and exited 0. The
Euclid pair are twins, not a general/specific nest; no programming
specialization edge is claimed.
## v0.10 item 5 — one real session, recorded: the ingested layer starts grounding itself (2026-08-12)

Design and frozen predictions in `docs/DESIGN-v010-harness-session.md`;
§7 adjudicates P1–P7 exact to the row. The record itself is
`experiments/harness_session.json`, emitted from the components' own
structured objects (`SessionEvent`, `DispatchEvent`, verdict JSON,
`StagingRecord`, `AcceptanceRecord`) rather than re-typed prose, and
re-verifiable with `python scripts/session_run.py --check`.

**What ran.** One booted session, four recorded legs, no new surface.
(A) A need the corpus could not meet — `numbertheory.ingested.lean_workbook_22080`,
dispatched, every registered path abstained. The external verifier re-checked
its committed verdict over the pinned source `prover/lean/session/Session22080.lean`;
the transitions were traced by `prover/ExtractData.win.lean` and post-processed
by the new `scripts/trace_to_triples.py`; the WRITE gate ran **sixteen checks**
and applied the candidate, adding the node by regenerating the corpus from the
seed it accepted. (A′) The same need, dispatched again by the NEXT session:
**SOLVED, materialized** — the running session's store is a boot-time snapshot,
so the write it applied is not visible to itself, which is recorded rather than
hidden. (B) The same-shaped statement one exponent too large,
`(2^2006) % 7 = 4`: the verifier FAILED it on the axiom audit (`sorryAx`, the
default `exponentiation.threshold`), and the gate refused the candidate too, at
`theorem_closure`. Two independent refusals, working tree byte-identical.
(C) "why did the chicken cross the road?", routed to a path the boot matrix did
not register: `exhausted`, nothing minted, the abstention worded by the
dispatcher itself (P-IH4).

**The number that matters, and the prediction it broke.** Corpus 253 → 254,
`verified_by` links 17 → 18, `group_counts {30, 31, 30, 32, 5}` unchanged — a
SIXTH consecutive twin null, and the first one the WRITE gate checked ITSELF,
because it refuses a PROVEN candidate that has not declared its matcher delta
in advance ("an undeclared delta is an unregistered prediction"). But GC4 did
**not** move by denominator dilution the way the four previous corpus-growth
acknowledgments did: exact constituents 531 → **533**, statements with at
least one grounded constituent 222 → **224**, mean groundedness 0.774 →
**0.775 (up)**, external channel mean 0.490 → 0.488.

The reason is the result: the session's node is `MOD(2 ^ 30, 1000) = 824`, and
it shares the subterm `2 ^ 30` with the first ingested statement,
`DIVIDES(13, 2 ^ 30 + 3 ^ 60)`. Each grounds the other through the
`prior_corpus` channel — two new exact constituents, both `^(2, 30)`,
`recurs_in_n_statements: 2`, on the shared discipline `number_theory` rather
than the `mathematics` umbrella the corpus's other four prior_corpus
constituents carry. **The ingested layer began grounding itself.** Nothing was
taught to look for this; the decomposition ledger found it the moment a second
ingested statement existed. It is a two-constituent result on a 254-node
corpus and proves nothing about scale — but it is the first evidence that
ingestion compounds rather than merely accumulating, which is the whole bet of
ROADMAP-v0.10 item 4.

**What the gate taught the session, recorded because it constrains the next
one.** The declarative WRITE lane stages NEW seed / NEW corpus pairs only:
appending to an existing corpus "needs a trusted patch format"
(`seed_ownership`), the carried-open multi-corpus WRITE patch of ROADMAP-v0.10
§7. So the design's plan to append to `data/number_theory` was refused, and the
node landed in a new corpus `data/ingested_arithmetic/` — corpora 24 → 25. Until
that patch format lands, **no session can add a statement to an existing
corpus**, which is a real constraint on item 4's authoring-at-scale plan and is
better learned here than there.

**Disclosure.** P1 predicted the new verdict's axiom footprint would be
`[propext]`, by analogy with the first bridge. It is `[]`: `%` on ℕ decides
without propext where `∣` needed it. The prediction was wrong in a direction
that makes the claim stronger, which is exactly why it had to name the set
rather than the direction. P5 asked for a byte-identical re-run of the
transcript; a session that mutates the corpus cannot deliver that by
construction, so `--check` re-verifies the record instead. Both stand
uncorrected in §6 and adjudicated in §7.

**Post-rebase note (item 3 landed first).** The section above measured item 5
against `9553db9`. The programming-discipline slice merged first, so the
numbers as merged are: corpus 256 → **257** across 26 corpora, `verified_by`
21 links (18 lean4 + 3 python-tests), exact constituents 550 → **552**,
statements-with-constituents 226 → **228**, mean groundedness 0.779
(unchanged at three places), external 0.499 → **0.497**. Two corrections
follow from that ordering and are recorded rather than smoothed. (1) The
"sixth consecutive twin null" above is **wrong as merged**: item 3's Euclid
pair formed a new twin group and ended the streak first. `group_counts` is
genuinely unmoved by this node, but the streak claim belonged to the older
base. (2) The absorption rate-gap pin moved a third time, 0.156 → **0.159**,
because two new exact constituents change that channel's denominator; the
count floor holds unweakened (387 > 4 × a_best). That pin has now been
re-pinned against its original guard direction by three consecutive slices
and goes to release triage for sign-off. The self-grounding finding is
unaffected: both ingested statements still ground each other's `^(2, 30)`.

---

## v0.10 item 4 — first wave of covered ingest, and the baseline on hundreds

Registered in `docs/DESIGN-item4-authoring.md` (and Slice A's
`docs/DESIGN-write-append.md`) before the generator ran.

**What landed.** 251 parse-clean unique-covered Lean-workbook ground
identities as `data/lean_workbook/nodes.json` (257 → **508** nodes, 26 →
**27** corpora). Formal without `verified_by` (item 2 decision (b),
recorded on every node). The coverage instrument marked 302 such goals;
51 fail to tokenize because `TOKEN_RE` has `<=` `>=` but not standalone
`<` `>` even though both glyphs are already in `RELATIONS`. The seed
filters through the same parser the matcher uses. Slice A (trusted
`append_nodes` JSON, never executed) is the session-scale path; this
wave used a generator seed.

**The roadmap question.** Does a capability-blind baseline that won on
221 curated nodes still win on ingested ones? The operator-bag (same
set of `{+,-,*,/,^,=}`) still wins on pair count and loses harder on
precision:

| graph | bag pairs | matcher pairs | bag precision |
|---|---:|---:|---:|
| 257 prior | 4,345 | 88 | 2.03% |
| 251 ingested only | 1,489 | 8 | 0.54% |
| 508 combined | 7,622 | 96 | 1.26% |

Matcher precision against the bag stays **1.0**. The eight new typed
pairs are ingested-to-ingested parenthesization / commutativity twins;
none twin with a curated slotted law. Regenerable:
`scripts/measure_operator_bag.py`.

**Compounding, not accumulation.** Exact constituents 552 → **1235**;
614 of the new ones are `same_corpus` inside the new corpus. A third
statement now shares `^(2, 30)` with the two earlier ingested nodes.
Mean groundedness 0.779 → **0.577** because the new layer's own mean is
0.368, not because the old nodes were diluted by zeros. Pattern
membership stays 100.

**Rate-gap, flagged.** 0.159 → **0.490**. The exact channel's external
rate fell 70% → 37% while absorption stayed 86/100. The count floor
*strengthened* (4.5:1 → 5.3:1). This is the fourth re-pin against the
original guard direction and is queued for maintainer sign-off, not
absorbed as a new normal.

**Honest limit.** This is hundreds, not the 12,681 unique-covered set.
The rest wait on a skeleton emitter. `specialize.py` and `decompose.py`
needed scoring-adjacent skips (fully-ground trees are not specialize
endpoints; slot-free trees cannot be decompose patterns) to finish
inside the ledger timeout; the 713 pre-ingest specialization edges are
byte-identical.

---

## v0.11 prerequisite — skeleton emitter for the unique-covered remainder

Registered in `docs/DESIGN-skeleton-emitter.md` before the emitter
authored any new node. Bucket census of the 12,681 was measured
read-only before the emitter existed.

**What landed.** A Lean-surface → matcher-template emitter
(`scripts/emit_skeleton.py`). `TOKEN_RE` accepts standalone `<` `>`
(`<=` `>=` still win). Seed emits **12,514** ingested nodes (302
ground + 12,212 emitted) into `data/lean_workbook/nodes.json`. **123**
excluded, bucketed in `experiments/lean_workbook_emit.json`. Corpus
508 → **12,771**. Formal without `verified_by`.

**Matcher.** parse_problems **0**, slot_schema_gaps **0**.
`group_counts` `{35,36,35,37,5}` → `{1027,972,971,973,5}`. Shared
inequality skeletons twin (P-E3).

**Ledgers, bounded.** specialize skips ingested endpoints: **713**
edges unchanged (P-E4). decompose skips ingested-only patterns and
skips `pattern_cover` on ingested statements (P-E5b, disclosed after
an 8-minute no-output run). Exact **181,867**, pattern **88** (was
100: exact now owns former pattern-only skeletons), mean **0.862**,
statements-with-constituents **12,612**. Graph same_corpus 0.466 /
external 0.391; `lean_workbook.ground.v1` is same-corpus-dominant
(0.473 > 0.387). That is the curve's substrate, not S1–S4.

**Honest limit.** `reports/decompositions.json` is not rewritten at
this scale (181k constituents × owner lists). Live `analyze` is the
pin source.

---

## v0.11 item 1 — self-grounding curve against its null

Registered in `docs/DESIGN-self-grounding-ingestion.md` before the
12k corpus existed. Route 1 (owner ids), decided in writing before
this run. Generator: `scripts/measure_self_grounding.py`. Specialize
was not invoked. Pattern membership off; equivalent here because
ingested statements already skip `pattern_cover`.

**The question.** As ingested nodes go from 8 to 12,515, does the
share of considered subterms whose most-independent owner is another
ingested node rise faster than a distribution-matched synthetic null?

**S1–S4 all FIRED.**

| N | ISG_real | ISG_null | gap | XSG_real | considered (real) |
|---:|---:|---:|---:|---:|---:|
| 8 | 0.018 | 0.059 | −0.041 | 0.423 | 111 |
| 32 | 0.098 | 0.122 | −0.024 | 0.400 | 492 |
| 128 | 0.229 | 0.183 | +0.046 | 0.428 | 1,939 |
| 512 | 0.308 | 0.266 | +0.042 | 0.413 | 8,546 |
| 12,515 | 0.473 | 0.410 | +0.063 | 0.397 | 208,404 |

Null spread at N=12,515 is 0.14 points (three seeds). The 6.3-point
gap is ~45× that spread.

Reading:

- **Small N is the design's own warning.** At 8 and 32 the real layer
  sits *below* the null. Two shared squares (`^(?0:V, 2)` is the most
  common real subterm at every N) and a handful of numerals do not
  beat random trees drawn from the same operator/numeral inventory.
  A curve stopped at hundreds could have been reported as "flat."
- **The sign flips by N=128 and the last gap is the largest.**
  Spearman(N, gap) = 0.90. 128 → 512 dips 0.046 → 0.042 (not a
  staircase); 12,515 is 0.063. Compounding is the trend.
- **XSG barely moves.** 0.423 → 0.397. The ingested layer did not
  buy self-grounding by shedding the curated one. S3's load-bearing
  half.
- **S4 is stronger than S1, which is the opposite of the feared
  failure.** Dropping `^(?0:V, 2)` (6,870 hosts, 26,321 occurrences)
  *raises* ISG_real to 0.541 and the gap to 0.127. The popular term
  is XSG-heavy — squares curated algebra already owns — so it was
  diluting the rate, not carrying it.
- **The proxy is almost 1.0 and is not the measurement.** At full N,
  181,270 / 181,276 grounded constituents have some ingested
  co-host (proxy 0.99997); only 98,499 have an ingested
  most-independent owner (ISG_of_grounded 0.543). Route 2 would have
  published "everything compounds." Mixed winning-channel owners: 2.

**Null honesty.** Synthetic trees, sampled from the observed head /
arity / numeral / slot / relation / size / discipline inventory, are
systematically shallower than the real Lean statements (68k vs 208k
considered at the same N). Smaller trees share `inv` / `neg` more
readily, which *raises* ISG_null. The real curve beat a null that
was easy to share and still won on owner-attributed grounding.

**What this is not.** Self-grounding is a structural fact about the
graph. It is not correctness, usefulness, or proof. The 12k nodes
remain formal-without-bridge.

---

## v0.11 item 2 — one figure of merit for the bag

Registered in `docs/DESIGN-fair-fight.md` before this re-run. The
figure of merit is bag precision against typed twins. The bag was
not retuned (glyphs still `{+,-,*,/,^,=}`).

**FF1–FF5 all FIRED.**

| slice | nodes | bag pairs | matcher pairs | bag precision | k |
|---|---:|---:|---:|---:|---:|
| 257 prior (v0.10) | 257 | 4,345 | 88 | 2.03% | 0 |
| 508 combined (v0.10) | 508 | 7,622 | 96 | 1.26% | 0 |
| 256 curated (now) | 256 | 4,341 | 88 | 2.03% | 0 |
| 12,515 ingested | 12,515 | 9,010,102 | 1,879 | 0.0209% | 0 |
| 12,771 full | 12,771 | 9,041,744 | 1,991 | **0.0220%** | 1 |

Matcher precision 1,990/1,991 = 0.9995. The one miss is
`leanworkbook.skel.lean_workbook_49137` vs
`trigonometry.identities.double_angle_cosine` (emitter `+ -(...)`
vs curated infix `-`). Size-matched draw (seed 20260814): 1 twin
in 1,991 bag pairs.

The skeptic sentence, as registered: the bag still wins on count
and still loses on the only figure of merit that does not restate
its definition, and the matcher misses only the print-convention
pair. F1 against either gold is `2p/(1+p)` of bag precision — a
transform, not a second measurement. Regenerable:
`scripts/measure_operator_bag.py`.

---

## v0.11 item 3 — programming second wave, volume, vocabulary survives

Design registered first: `docs/DESIGN-programming-second-wave.md`.
Adjudication exact to the row in that file's §9.

**The vocabulary decision survives.** Nine programming nodes cite
`system: "python-tests"`, stay `formal`, and write the honesty
sentence. Retrieval still mints no `proof:programming.*`.
Correspondence stays 16 / 1 / 0 over the 18 lean4 links. A
`range(20)` library comparison is a stronger computational claim
than eight doctests and is still not a proof.

**Source.** Same TheAlgorithms/Python pin, commit `f5988cc`, MIT.
Three files added: `maths/factorial.py`, `maths/double_factorial.py`,
`maths/binary_exponentiation.py`. Extract holds eight functions;
the two modular exponentiation variants were declined (already have
an ingested foil family). Stein stays first-party.

**Volume.** Each FACT/DFACT test module loops `range(20)` against
`math.factorial` / `math.prod`. BEXP adds a `range(16) × 6 bases`
loop against `**` as a disclosed expansion of the source \(a^b\)
claim. The n-minus-2 mutation agrees on `{0,1}` and fails at 3;
the volume loop is what catches it.

**Twins vs the keyword baseline (H3 substrate).** Three new typed
groups of size 2. Token-`factorial` baseline: 6 pairs, matcher 2,
precision 1.0 vs 1/3. Token-`exponentiation` on the two-node BEXP
set ties (1 vs 1). Combined programming-keyword baseline
(`gcd`/`factorial`/`exponentiation`): 10 pairs vs 4, precision 0.4.
group_counts {1027, 972, 971, 973, 5} → {1030, 975, 974, 976, 5}.

**Ledgers.** Corpus 12,771 → 12,777. `verified_by` 21 → 27
(18 lean4 + 9 python-tests). GC4: mean 0.862 → 0.863, exact 181867
→ 181909, pattern 88 → 89, with-constituents 12612 → 12618.
`programming.core.v1` now trips `self_certifying_lower` (mean 0.939)
but not the generous flag — first corpus besides provability to do
so. Ninth acknowledgment in `tests/test_decompose_channels.py`.
specialize.py still 713 curated edges; no programming nest claimed.

---

# v0.12 — the held-out cycle

## Item 1: held-out structure recovery (H1-H6)

Generator `scripts/measure_heldout_recovery.py`, route 1,
`pattern_membership=False`, null seeds 0/1/2, selection seed 20260816.
Each holdout is a quarantined corpus; the other holdout is never loaded
into a run, and everything in `data/` -- including the 12,514
Lean-workbook templates -- is the fixed curated-relative layer.

| holdout | N | real ISG | null mean | gap |
|---|---:|---:|---:|---:|
| miniF2F (A) | 8 | 0.00000 | 0.01626 | -0.01626 |
| | 32 | 0.00000 | 0.00991 | -0.00991 |
| | 157 | 0.00547 | 0.04823 | -0.04276 |
| Goedel-Pset (B) | 8 | 0.00000 | 0.00000 | 0.00000 (degenerate) |
| | 32 | 0.00000 | 0.00936 | -0.00936 |
| | 128 | 0.00725 | 0.05354 | -0.04629 |
| | 512 | 0.01442 | 0.10750 | -0.09308 |
| | 1896 | 0.02537 | 0.15125 | **-0.12588** |

H1 **MISSED** (real far below null, gap monotonically more negative).
H2 FIRED (both holdouts at/below null at N=8 and 32). H3 FIRED but
weakly -- bag_gap -0.0058 with the bag saturated at 0.9937 vs 0.9995,
so it discriminates nothing in a world where H1 missed. H4 FIRED
decisively (proxy - ISG_of_grounded: 0.7003 on A, 0.8835 on B). H5
MISSED and could not have fired -- it tests whether H1 survives dropping
the top subterm, and H1 never held; dropping `^(?0:V, 2)` moves the gap
-0.12588 -> -0.12474. H6 FIRED (isg_rise 0.0254 vs xsg_fall 0.0055).

Goedel-Pset N=8 is degenerate: real 0.0 with all three nulls 0.0. Two
zeros are not an agreement; excluded from the trend.

## C1: the matched-N control

Registered at 1b7b34f before the cell was computed.
`scripts/measure_self_grounding.py --sizes 157 --no-all`.

| source | real ISG | null mean | null seeds | gap |
|---|---:|---:|---|---:|
| Lean-workbook | 0.24194 | 0.19235 | 0.18203 / 0.20791 / 0.18710 | **+0.04959** |
| miniF2F | 0.00547 | 0.04823 | 0.04211 / 0.06225 / 0.04035 | **-0.04276** |

C1 FIRED on both clauses: opposite sign, and separated by 0.09235
against combined null spreads of 0.04778 (1.9x). Vacuity passed --
neither null near zero. Raw rates at matched N differ 44x; the proxy on
Lean-workbook at 157 reads 0.992, saturating for the third time in two
cycles.

## Emitter reach on unfitted sources

| source | considered | emitted | excluded | rate |
|---|---:|---:|---:|---:|
| Lean-workbook (fitted, v0.11) | 12,637 | 12,514 | 123 | 99.03% |
| miniF2F (held-out A) | 160 | 157 | 3 | 98.12% |
| Goedel-Pset (held-out B) | 2,048 | 1,896 | 152 | 92.58% |

Goedel-Pset exclusions: `parse_fail` 114 vs `emit:` 38 -- B3 MISSED,
a 3:1 inversion of both priors, and the first sample large enough to
test it. 101 of the 114 (88.6%) carry one unrewritten constant,
`Real.pi`, so 66% of all exclusions trace to a single unmapped nullary.
Not fixed: design §3 forbids widening the emitter for a held-out source.

## Item 5 and the conversational surface

P-LS1-P-LS5 all fired (`docs/DESIGN-live-session.md` §8). Routes added
after the refuse/abstain loop: exact ownership lookup, pooled-evidence
resolution, WordNet glosses, exact arithmetic and relation checking,
belief frames, the verified story.

Text resolution, registered before each run:

| | measure | result |
|---|---|---|
| T1/T2 | dev coverage / refusal | 1.0 / 0.9167 (T2 missed) |
| S1/S2 | curated self-bind / precision | 0.6985 / 0.9385 (S2 missed) |
| S5 | ingested structural reach | 0.8127 (missed) |
| R1-R4 | holdout 1 | 0.9444 / **0.80 (missed)** / 6/6 / 4/4 |
| R5-R8 | holdout 2, harder refuse arm | 0.9375 / 0.9167 / 6/6 / 4/4 |
| F1 | 500 unselected WordNet sentences | 0.046 |
| F2 | 1000, strict convergence | 0.008 |
| F3 | 1000, shipping code | **0.030** |

The precision/recall curve, measured not assumed:

| rule | false positives | in-corpus coverage |
|---|---:|---:|
| no convergence | 0.046 | 0.944 |
| winner-support (ships) | 0.030 | 0.833 |
| full intersection | 0.006 | 0.611 |

Refuted en route: WordNet hypernym roots do not separate leaked glosses
from real questions -- both land under the same shallow ancestors, so
the remaining error is not addressable by lexical semantics.

Cost: index build 3.98s over 12,777 nodes (219,416 subterm occurrences,
38,858 distinct skeletons), then 0.04us per resolution (~24M/sec),
single core, no GPU.

## v0.13 A1 — ambiguity-rate prerequisite

A1 was registered in `docs/DESIGN-ambiguity-and-context.md` before the
measurement: at least 25% of the development and holdout questions registered
as `expect=resolve` end in ASK. The reviewed result is:

| set | registered | BIND | ASK | PASS | ASK / registered |
|---|---:|---:|---:|---:|---:|
| development | 28 | 21 | 7 | 0 | 0.2500 |
| holdout 1 | 18 | 9 | 6 | 3 | 0.3333 |
| holdout 2 | 16 | 13 | 3 | 0 | 0.1875 |
| **pooled** | **62** | **43** | **16** | **3** | **0.2581** |

**A1 FIRED, narrowly.** The first implementation reported 0.2712 (16/59),
conditioning on BIND + ASK and silently excluding the three registered
holdout-1 questions that ended in PASS. That denominator contradicted the
query files' own definition of `expect=resolve` as corpus-covered. Review
corrected the denominator to all 62 registered in-corpus questions. The
verdict survives; its margin above 0.25 shrinks from 0.0212 to 0.0081, and
holdout 2 misses on its own. The initial number remains recorded because the
project reports corrections rather than erasing them.

The unregistered candidate-size probe is median 2, maximum 6, with 10 of 16
ASK sets at size two or three and none above ten. This describes the starting
shape; it does not adjudicate A2's registered claim that context halves those
sets. `experiments/ambiguity_rate.json` pins SHA-256 digests for all three
query files, the measurement/resolver sources, and the complete corpus-node
manifest so later query, implementation, or data drift is detectable without
rescoring this registered result.

---

# v0.13 — conversational coverage holdout 3

The complete set, scorer, fresh WordNet seed, archive digest and predictions
C3-1--C3-4/F4 were committed at `110fff4` before either new set was run.
The only implementation (`7a9c7c3`) applied conservative query-side surface
morphology to spellings already present in committed keyword, prose and
`symbol_lexicon` indexes. No holdout miss authored a rule.

Scored once:

| measure | registered bar | result |
|---|---:|---:|
| C3-1 reach coverage | >= 0.875 | **24/24 = 1.000, FIRED** |
| C3-2 registered-target recall | >= 0.833 | **23/24 = 0.9583, FIRED** |
| C3-3 wrong single binds | 0 | **1, MISSED** |
| C3-4 exact-title blind recall | < 1.0 and below resolver | **0.9167 vs 0.9583, FIRED** |
| F4 pinned-OEWN false positives | <= 0.030 | **34/1000 = 0.034, MISSED** |

Morphology 8/8 and lexicon 8/8 recalled their registered targets; controls
recalled 7/8. The miss is sharper than a refusal: `interest accumulated
without compounding` BINDs `economics.finance.continuous_compounding`. Word
overlap has no representation of the negative contrast in `without`.

The blind control is non-perfect but weak. One one-word title-overlap tie has
14,571 candidates; target inclusion in a set that large is not useful
resolution. It establishes only that exact title tokens do not attain 24/24,
not that the resolver wins a hard ranking baseline.

F4 used OEWN 2025 SHA-256
`7d749f6e2c39e6970e4997839dcf6e42fd281f3c2fae0171d2192bae8cfa4b51`,
seed 20260818, with no screening. Its 0.034 is four extra claims per thousand
above F3's 0.030. Because the preregistered gate required coverage up **and**
F-rate not worse, the conjunction failed. `98e0d36` reverted the resolver
exactly. The honest result is a rejected precision/coverage trade, not 1.000
shipping coverage. The fresh-seed comparison does not identify a causal
effect of morphology; it adjudicates the frozen shipping rule.

Regenerable from the spent specifications for audit only:
`scripts/measure_text_resolution_holdout3.py` and
`scripts/measure_false_positive_f4.py`. The committed ledgers are
`experiments/text_resolution_holdout3_result.json` and
`experiments/false_positive_rate_f4.json`; governance forbids using a rerun as
a new score.

**Raw-ledger repair, without a rerun.** Independent review found that the
committed holdout ledger was the compact post-run view. The full output was
recoverable from Git's object store because it had been staged first: blob
`16abf1c51f449a3067b562d1dbeb9c7ae0871804`, 749,574 LF bytes, SHA-256
`ffa68c7659c36a589f37e04a679d195b62c074cd564ca20f2ce7feb5c90b4532`.
It is now committed as `text_resolution_holdout3_result.raw.json` and retains
all blind candidate ids. The compact file is verified as one exact transform
of the raw rows (full list -> count + first 25; nothing else changes), not
called the one-shot ledger. `text_resolution_holdout3_provenance.json` records
preregistration tree `2aa1d3c`, candidate tree `564c9e8`, and the exact spec,
resolver, holdout-scorer and F4-scorer blobs. The recovery makes C3-4's baseline
inclusion independently inspectable; it does not make the 14,571-way tie a
strong baseline.

## v0.13 P-LS6 implementation; A2 protocol refused before scoring

P-LS6 **FIRED** on its bounded contract.  Resolver ASK state now survives
input turns and can be intersected only by explicit `narrow` constraints.
There is no relative score: zero matches preserve the ASK, ties keep asking,
and a singleton is returned only with a committed title or statement meaning.
`cancel`, repeated-state `cycle`, and a four-hop `hop_ceiling` are visible
terminal outcomes, and the real binary stops on the terminal statuses.
Registered commands and new questions escape clarification; a new ASK
replaces the prior one.  The focused context, harness, and probe suite ran 56
tests green (one skipped) before any aggregate experiment.

**A2 was not scored.** Its frozen sentence names three legal follow-up classes
and the ASK population in two existing holdouts, but those holdouts contain no
follow-up lines or intended retained readings.  An attempted v0.13 scorer
filled those fields after the resolver candidates were inspectable and did not
initially prove that every ASK row was included.  Review rejected that as an
oracle-selectable denominator before commit and before aggregate execution.
Publishing its favorable reductions would turn implementation knowledge into
a preregistered-looking result, so the tool and authored rows do not ship.
A2 and its aggregate A3 check remain unadjudicated.  A4's Buffalo-class
demonstration is also unimplemented and unadjudicated.

---

# v0.13 — groundedness-at-all admission

Design commit `3fe54cf28bdbcf9870538daf888898c9b234ac21` froze prose for
the 0.50 threshold, three seeds, foil concept, and G1–G4 bars before score
inspection. It did not contain the generator or tests: those first landed
together with this ledger at
`943c87cd9ddc7f381c8b20c316c4871c2e89707d`. The exact executable choices
were therefore not Git-frozen before the result. This section retains the
negative measurement as reproducible exploratory/post-hoc implementation
evidence, not a fully auditable preregistered one-shot.
Each source/seed cell contains 64 statement-level authentic/foil pairs. A
foil swaps one internal `call`/`op` head with a peer of the same kind and
arity. Relation, head-blind tree, leaves, considered topology, and the batch
head histogram are identical. Candidate-to-candidate owners are excluded;
only exact constituent owners already present in `data/` count.

| source (three-seed mean) | authentic acceptance | foil rejection | balanced accuracy | paired accuracy | authentic − foil score |
|---|---:|---:|---:|---:|---:|
| miniF2F | 0.8698 | 0.1406 | **0.5052** | 0.6068 | +0.0288 |
| Goedel-Pset | 0.6458 | 0.3750 | **0.5104** | 0.5859 | +0.0245 |

The exploratory ledger labels G3 **FIRED**: all six construction cells pass
and the blind paired baseline is 0.5. It labels G1 **MISSED**: balanced
accuracy is effectively chance on both sources, far below the prose-stated
0.70; G2 **MISSED**: paired accuracy is below 0.75 on both; and G4 **FIRED**:
the mean margin is positive on both, but only 2.5–2.9 points and produces no
usable admission decision.

Raw counts make the failure concrete. Of 192 examples per arm and source,
miniF2F admits 167 authentic statements and rejects only 27 foils;
Goedel-Pset admits 124 authentic statements and rejects 72 foils. The signal
recognizes a small average disturbance while retaining nearly all of the
local pieces that make the near-miss look grounded. The v0.12 unregistered
probe separated real corpora from random trees; this exploratory result is
evidence that the separation does not survive this implementation of a
plausible local edit. No threshold or mutation is tuned after the result. The
gate parks; a future registered claim needs precommitted executable code and a
fresh holdout.

**Release audit correction.** The scores and rows above are unchanged.  The
first ledger hashed two holdout files through a Windows CRLF working copy,
which did not match the LF bytes in Git on a fresh checkout.  Source digests
now use canonical-LF SHA-256 for all fixed and holdout inputs, and attributes
pin the generated holdout/emit ledgers to LF.  This repairs reproducibility;
it does not upgrade the exploratory provenance status.

---

# v0.14 — clarification preregistration (no result)

The evaluator prerequisite is frozen before candidate implementation.  It
contains exactly 48 rows: 8 negative BIND predictions, 8 negative ASK
predictions, 12 ordinary ASK predictions, 10 ordinary BIND predictions, and
10 PASS predictions.  The 38 distinct primary ids span 20 top-level prefixes;
the 20 ASK follow-ups are fixed at 6 corpus, 6 discipline, and 8 word
constraints.  Construction validation checks exact schemas, pairwise and
prior-query freshness below 0.50 trigram Jaccard, an independently
regenerable 88-id spent-set exclusion, target existence, and veto inventories.

The external precision arm is also construction-only: three 1,000-key OEWN
samples at seeds 20260825–20260827 have key digests
`f179218f…fd31`, `54b3d90f…6fba`, and `98cd28dc…84f8`.  They exclude the
canonical F4 reconstruction, all 34 published F4 claimed texts, normalized
duplicates, and prior new arms.  Because F4 did not retain the other 966 keys
or its Python runtime, absolute historical overlap is unprovable and is not
claimed.  No licensed text or reversible key is committed.

One registered ambiguity is resolved in writing before the run rather than
after it.  The design says non-Q2 metrics credit only `primary_id` while the
blind follow-up statistic is “computed identically to Q2”, and Q2 requires every
declared retained id.  All 20 ASK rows in fact declare a **singleton**
`retained_ids` equal to their own primary id, and the structural validator
enforces exactly 58 credit declarations, so a multi-id retained set is refused
rather than merely unused.  On this holdout the two readings therefore
coincide: Q2 retention, blind-arm retention, and primary retention are the same
predicate.  The consequence is recorded rather than repaired — v0.14 does not
test whether clarification preserves several simultaneously intended readings,
only whether it keeps the one intended reading while at least halving the set.

Implementing against the frozen evaluator immediately falsified two of its
own assertions, and the repair is recorded here rather than folded in
quietly.  `test_candidate_scoring_api_is_deliberately_absent` imported the
live resolver to prove no candidate existed, and
`test_no_result_exists_in_preregistration` checked the working tree for a
result file.  Both are true only until v0.14 succeeds: the first goes red the
moment `resolve_negative` lands, the second the moment the one-shot run
writes its ledger — and both live in a file the candidate commit is forbidden
to touch.  The release gate demanding a green suite at the frozen tip was
therefore unsatisfiable by construction.  Commit `3c17718` remains the
preregistration; the amendment re-asks both questions of that commit's Git
objects, which answer them permanently, and exercises the scorer's refusal
against a stub module that really lacks the API.  No row, threshold,
denominator, prediction, or scoring path changed, and the amendment landed
before any candidate output existed.

No v0.14 row has been resolved, no OEWN sentence has been classified, and no
Q1–Q6 score or candidate result exists.  The only executed checks are
construction/provenance and synthetic vacuity tests.  The raw-before-compact
one-shot path refuses until the preregistration is an ancestor of a clean,
allowlisted candidate commit.

---

# v0.14 — the one-shot clarification result (Q3 fired; Q1, Q2, Q4, Q5, Q6 missed)

The holdout and the three mechanical arms ran once, against preregistration
commit `d53bb2e` and candidate commit `71ef468`, with the candidate diff
confined to `scripts/resolver.py`, `tests/test_resolver.py`, and
`tests/test_when_to_ask_candidate.py`.  The raw ledger landed before this
view.  **The shipping conjunction is false and the resolver candidate does
not ship.**

| Clause | Registered bar | Observed | |
|---|---|---|---|
| Q1 contradictions stop binding | 0 wrong negative BINDs; 14/16 reach; 14/16 routes | **1** wrong BIND; **12/16** reach; **8/16** routes | miss |
| Q2 clarification retains the reading | 15/20 halved+retained; classes 5/6, 5/6, 6/8; 20 distinct tuples; 10 sets of 4+; 4 of 8+ | **3/20**; **1/6, 1/6, 1/8**; **18** distinct; **0** sets of 4+; **0** of 8+ | miss |
| Q3 the blind arm is materially weaker | gap ≥ 0.10 and blind fails Q2's bar | gap **0.6801** (0.7127 vs 0.0326); blind 6/20 | **fired** |
| Q4 precision does not pay | pooled ≤ 0.030 | **0.03467** (104/3000) | miss |
| Q5 coverage does not pay | reach ≥ 0.833 and target recall ≥ 0.833 | reach **0.921** (35/38); recall **0.789** (30/38) | miss |
| Q6 exclusion changes the decision | ≥ 4/16 stripped single BINDs to vetoed ids | **1/16** | miss |

## The resolver did not ask

The registered denominator assumed 20 rows would ASK.  Four did.  Thirteen
BOUND and three PASSed, and the initial candidate sets on those 20 rows were
sized `[0,0,0,1×13,2,2,2,3]` — not one set reached four candidates, let alone
the eight the profile required.  Q2's entire apparatus therefore measured
narrowing on sets that were already singletons, which is why halving fired on
3 rows rather than 15.  This is not a scoring accident to be reweighted: the
prediction was that the shipped clarification loop would have ambiguity to
work on, and on fresh rows it did not.

## Q3 fired, and the reason it fired is the reason the others missed

Reciprocal candidate load pays `1/k` for finding the target in a small set.
The resolver averaged 0.7127 against the 25-id blind arm's 0.0326, an enormous
gap — but 25 of the 30 rows where it recalled the target returned that target
alone, and the mean `1/k` among recalled rows was 0.9028.  The arm is
measuring decisiveness, and decisiveness is exactly what v0.13 had too much
of.  On the eight rows where the target was absent the score is 0 and the
control says nothing at all.  Q3 is a true result about the blind baseline
being weak; it is not evidence that the candidate reads questions well, and
it should not be quoted as one.

## Q4 could not have fired

The mechanical arm classifies OEWN sentences with the plain resolver, because
those sentences contain no `without TERM` structure.  The candidate changes
`resolve` only by adding a mask parameter that this path never sets, so Q4
re-measured the untouched v0.13 baseline on fresh samples and duly reproduced
it: 0.024, 0.038, 0.042 across seeds 20260825–20260827, pooled 0.03467, mean
0.03467, population σ 0.0077 — against v0.13's 0.034.  **Registering a clause
the intervention cannot influence is a preregistration defect, not a candidate
failure.**  What the arm did earn is worth keeping: three fresh, mutually
disjoint 1,000-sentence samples independently replicate the 0.034 figure that
sank v0.13, so that number was not a bad draw.

## What the exclusion actually did

The mechanism works where it was designed to work.  The spent v0.13 sentence
now binds `economics.finance.simple_interest` instead of
`economics.finance.continuous_compounding`, and it does so by promoting a
lower-scored survivor after the veto — a resolve-then-filter implementation
would have returned nothing there.  That is kept as a regression test and is
still not a score.

On the fresh negative stratum it barely mattered.  Stripping the negative
span changed the bound on **one** of 16 rows (N-B03, ASK → BIND on a vetoed
id), so Q6 reached 1/16 against a threshold of 4.  Seven of the eight
`negative_bind` rows already bound correctly without needing the exclusion,
which means the fresh negative rows were easier than the sentence that
motivated them.  The one wrong negative BIND, N-A04, bound
`difftop.vectorfields.poincare_hopf_index_theorem` where
`difftop.invariants.euler_characteristic_diffeomorphism_invariance` was
intended — a wrong reading the exclusion did not veto, because the excluded
term appears nowhere in the winner's committed text.

## Standing

Per the design's stop conditions the implementation parks.  No row is
replaced, no threshold is retuned, no fifth holdout is authored in this
cycle, and `without` does not become a stopword.  The exclusion seam stays in
the resolver as shipped behaviour that no gate credits.

---

# v0.14 — the release gate, measured (item 3)

Every test module run singly at frozen tip `55b4097`, receipts retained in
`reports/test_gate_v014/`.  **68 modules, 1,341 tests, 0 failures, 0 errors,
5 skipped.**  Serial wall clock **21,688 s = 6.02 h**, not the ~10 h the
cycle had been assuming.

## The suite is two modules

| module | seconds | share | fixture+overhead |
|---|---|---|---|
| `test_write_stage` | 12,522.5 | 57.7% | 8.5 s (0%) |
| `test_corpus_analogy_split` | 8,045.0 | 37.1% | 3,434.2 s (43%) |
| remaining 66 modules | 1,120.5 | 5.2% | — |

## Every item-3 investigation was aimed at the wrong place

The roadmap registered three things to investigate.  The measurement
contradicts two of them and omits the actual cost entirely.

- **"the 5,620-second blind-control sweep."**  The blind control is one test,
  `ControlTests.test_no_blind_control_can_see_the...`, and it costs
  **4,317.0 s** — 19.9% of the suite, not its dominant term.
- **"roughly 4,700 seconds of `test_corpus_analogy_split` fixture/runner
  gap."**  The gap is real and is **3,434.2 s**, 43% of that module.
- **`test_write_stage` is not named anywhere in the roadmap**, and it is
  **12,522.5 s** — more than everything else in the suite combined.  Its
  fixture overhead is 8.5 s, so this is not a setup artifact: it is 103 real
  tests, four of which cost 3,088 s between them.

That is the fourth consecutive time an explanation of this suite's cost has
been folklore, which is the pattern `scripts/time_tests.py` was written to
end.  It ended it by measuring.

## Sharding is not the lever

The registered assignment rule — descending module seconds, module-name tie;
assign to the lightest shard, shard-number tie — produces an identical
predicted parallel wall clock at 2, 5 and 8 shards: **12,523 s (3.48 h)**.
One module is a hard floor, so the maximum achievable speedup is **1.73x**
and every shard beyond the second is idle capacity.  The v0.13 gate's five
shards were already three more than the work can use.

## The sampled-control question answers itself

The third investigation asked whether a sampled capability-blind control
could preserve the non-vacuity guarantee, under a registered constraint that
no optimization may weaken such a control without a registered replacement.

It does not need to be answered on principle, because the measurement
disposes of it on arithmetic.  Sampling the blind control could remove at
most 4,317 s of *serial* time and **exactly zero** parallel wall clock, since
`test_write_stage` remains the floor at 12,522.5 s either way.  The
optimization buys nothing it would have to be justified against.  The control
stays whole, and not as a concession.

The one lever that would move this gate is `test_write_stage`, which nobody
had proposed touching because nobody had measured it.

---

# v0.15 - the coincidence veto, adjudicated once (partially)

Registered order followed: inventory committed, then tags and table and
prediction committed, then the blind control, then the flags.  Nothing was
authored after a flag was visible.

**Denominator.** 26 qualifying groups, **77 aligned slots**, 213 symbol
occurrences of which 35 are `kind-unknown`.  The slot count was unknown when
the design was written; it is what the committed inventory established.

**Blind control, run first.** Case-folded symbol-name difference agrees with
the kind-based labelling on **0.3958** of the 48 fully-tagged slots, against a
0.80 threshold.  The direction survives its cheapest challenger: names alone
do not reproduce the kinds, because almost every cross-field slot holds
differently-named symbols whether or not they denote the same quantity.

**Result.** **22 of 77 slots conflicting**, inside the registered band of
20-60, across **8 of the 26 groups**.  All four named directional calls held:

| call | predicted | observed |
|---|---|---|
| P1 `scaled_linear` | conflicting | conflicting |
| P2 logic + set-theory groups | not conflicting | unjudged |
| P3 `sum_of_squares` | not conflicting | unjudged |
| P4 rank against velocity | conflicting | conflicting |

P1 is the prediction the v0.14 release blog put in print, and its certificate
is readable: `CIRCUMFERENCE(length)` against `POTENTIAL(electric_potential)`
and against `FORCE(force)`.  Circle circumference, Ohm's law and Newton's
second law share the skeleton and cannot share a quantity.

P2 is the one that mattered most for the table's honesty.  Boolean algebra and
set algebra were declared compatible on their merits before anything ran, and
the four logic/set-theory groups came back unjudged.  A table that flagged
them would have been a liar in the direction the object is supposed to be
trustworthy.

## The corruption control is invalid, and it is my defect

The third registered control does not work, and it fails for a reason
introduced at authoring time rather than found in the data.

The incompatibility table was scoped to the 44 kind pairs that co-occur **under
the authored tags**, on the argument that a row which cannot fire is
unreviewable noise.  That argument is fine for reviewability and fatal for the
control.  Permuting the tags raises pairs the table has no row for: **107 of
133 permuted pairs are unrepresented, against 24 of 75 authored ones**.  The
permuted baseline is crippled by construction and under-fires for reasons that
have nothing to do with whether the authored tags carry information.

Authored 22 against a permuted mean of 19.3.  That comparison is not evidence
either way and is recorded as **neither passing nor voiding**.

So the run is **partially adjudicated**: two registered controls passed and one
could not run.  The instrument does not get to claim its tags carry
information until the control is repeated against a table authored over the
full kind cross-product, and that repetition is exploratory rather than
preregistered, because the population is a census with no fresh half.

## Standing

The suspension on the published cross-field match count is **extended, not
lifted**.  Eight of twenty-six hand-authored cross-field groups contain an
aligned slot whose quantities cannot be the same, which is the doubt the
suspension was raised about rather than an answer to it.

Two reporting bugs were found immediately after the first run and fixed before
anything was committed: the named-call comparison tested `unjudged` against the
string `not conflicting`, and the group lookup split a slash-joined archetype
name that the ledger stores as two entries.  Neither touched a flag; both had
made held calls look like misses.  The lookup now raises rather than returning
a default, so a name that matches nothing cannot read as a miss again.

## Where the veto's discrimination actually lives

The corruption control could not run, so the question it was meant to answer -
do these labels carry information - was asked a different way, by sensitivity
analysis on the committed artifacts.  This changes nothing already published
and re-scores nothing; it varies the table and reports what moves.

| table | conflicting slots |
|---|---|
| nothing incompatible | 0 of 77 |
| the authored table (38 incompatible, 6 exempt) | **22 of 77** |
| every co-occurring pair incompatible | 42 of 77 |

So the six exemptions suppress twenty slots and the thirty-eight
incompatibility rows do the rest.  Removing each exemption in turn:

| exemption removed | conflicting slots |
|---|---|
| `dimensionless_ratio` \| `elasticity` | 22 |
| `length` \| `point` | 22 |
| `dimensionless_ratio` \| `information` | 23 |
| `dimensionless_ratio` \| `linear_map` | 23 |
| `dimensionless_ratio` \| `probability` | 24 |
| **`proposition` \| `set`** | **38** |

One judgement carries the instrument.  Declaring Boolean algebra and set
algebra to be the same thing suppresses sixteen slots; every other exemption
moves the count by at most two.  The remaining thirty-eight rows are
close to a single rule: a cross-field slot conflicts unless specifically
excused.

This is a better answer than a passing corruption control would have been, and
a less flattering one.  The veto is not a thirty-eight-row table doing subtle
dimensional reasoning.  It is one very good domain judgement - Boolean and set
algebra are isomorphic, which is textbook - sitting on top of the observation
that quantities from different fields are usually different quantities.  Its
trustworthiness rests almost entirely on that one exemption being right, which
is a much smaller and much more checkable surface than the artifact's size
suggests.

It also explains the corruption control's behaviour rather than excusing it:
permuting tags destroys the one clustering that matters, so 22 against a
permuted 19.3 is noise around a mechanism dominated by a single row.

A properly powered corruption control still does not exist.  The obvious fresh
population - the nine hand-authored twin groups matching statements within one
field - was measured and rejected as too weak before being run: only 29% of its
fifty-one symbol occurrences are covered by names the committed tags already
carry, so most of its twenty-four slots would be undecidable.  Establishing the
information claim needs a table authored over the full kind cross-product
before any tag, re-run on a population that has not been examined.  Neither
exists today, and the claim stays unestablished rather than being propped up by
a control chosen after the fact.


# v0.15 - the bounded closure: built, independently checked, all six gates fired

Preregistration (`9fa4cba`) landed schemas, two frozen world registrations,
the generic checker, the twelve-class corruption battery, and four tests red
by construction; the builder landed after, wrote its own traversal and cell
derivation, and imported from the checker only the definitional pieces
(action enumeration and canonical bytes), so closure-vs-checker equality is
evidence, not a tautology. The independently written BFS matched the checker
byte-for-byte on the first run.

**Adjudication (registered order, decided numbers):**

| clause | verdict | deciding number |
|---|---|---|
| B1 two real worlds register | FIRED | 2 committed worlds, 0 invented |
| B2 blind closure finishes | FIRED | 75 states <= 512; 20 actions/state <= 32; 0.014 s <= 30 s; 450,040 B <= 8 MiB |
| B3 checking is complete | FIRED | checker ok on both; 74/74 predecessor witnesses; cells recomputed identically |
| B4 corruption always caught | FIRED | 90/90 applicable mutations rejected with a named first disagreement; 20 honestly inapplicable (all visual: no accepted edge or cell to corrupt); 0 false rejections; class-12 reorder normalizes to identical bytes 10/10 |
| B5 abstraction is shared | FIRED | 0 world-name literals in builder/checker/corruptor; byte-identical rebuilds |
| B6 composition is exercised | FIRED | 12 convergence cells vs the required 4 (story 12, visual 0) |

**The two closures** (`reports/closures/`): story.golden_chicken at horizon 5
- 75 states (55 interior / 20 boundary), 110 accepted edges, 990 refusal
edges, 12 cells, digest `27060b10...`; visual.rt0000 at horizon 1 - 1 state,
6 refusal edges, 0 cells, digest `40295aa1...`. The visual shape is the
honest one: its committed action vocabulary exists to be refused, and the
closure records that as six named refusal edges rather than dressing the
world up with invented moves.

**What the cells actually are.** Decoding the twelve cells finds two
mechanisms, both properties of committed code that no test had stated:
(1) planting an already-planted element is ACCEPTED idempotently - routes of
length n and n+1 converge on the same state bytes; (2) `plant` and
`discharge` never read their `desire` argument - routes differing only in
desire converge, including a plant whose desire contradicts the introduce it
follows. Per the design's own non-claim, equal end bytes demonstrate only
that the registered operations commute on these cases; they say nothing
about narrative meaning. But "the story world's obligation transitions are
desire-blind and re-plant-idempotent" is now a demonstrated fact about
`oracle_controller_demo.py` + `frames.py`, surfaced by exhaustive bounded
enumeration rather than by anyone thinking to test it - which is the
instrument doing the thing it was built to do.

**Limits, stated with the result:** the horizon-5 story closure and the
horizon-1 visual closure are small worlds; nothing here claims the method
scales past the frozen ceilings, and a query against these closures answers
reachability within the bound, never possibility in general. The corruption
battery's 20 inapplicable slots are a property of the visual world's shape
(no accepted edges, no cells), reported rather than padded. Human-selected
demonstration queries, when run, are demonstrations - the closures predate
them, and no query is scored.


# v0.16 - the retraction closure: built, independently rechecked, voided by its own gate

Preregistration (`20581cc`) landed the schemas, the hundred derived
control seeds, and the two hand-audited ground truths before any
assembler existed; the recheck was written by an agent forbidden to open
the builder (`a474101`, committed before the builder); the citation
scan's six generic rules were frozen (`0cc0c68`) with a dated
registration (`35dca02`) disclosing that the rule author had seen the
audit and two development closures. Then the seven registered steps ran
once, nothing edited, nothing rerun.

**Adjudication (registered order, decided numbers):**

| clause | verdict | deciding number |
|---|---|---|
| R1 writers emit their own edges | FIRED as written, and the wording is vacuous | 353/353 edges into ledger nodes non-inferred - but writer edges point OUT of ledgers, so the denominator holds only citation edges. Intended measure: 0.800 over all five ledgers (the declared snapshot's 27 edges are reconstructed), 1.000 over the regenerable four |
| R2 the drifts are explained, superset-exactly | **FAILED on both roots - capability VOID** | Root A: 11/11 covered, 54 > 33 cap. Root B: 14/16 covered (b12, b16 missed), 106 > 48 cap |
| R3 coverage floor | FAILED | 2/14 release-note sections anchor (0.143 vs 0.90); the release cites closures and veto ledgers the v1 registry does not carry |
| R4 independent recheck | FIRED | both certificates re-derived by the never-saw-the-builder checker, every field equal, 0.108 s of 600 |
| R5 byte reproducibility | FIRED | two builds, one graph, sha256_lf f7af36cb... |
| R6 historical replays reported, not scored | REPORTED | both close as the root alone (size 1): interpretation-shaped retractions have no data lineage, the floor where the design put it |
| blind control | did not void | **0/100** shuffles satisfy R2 on both roots; coverage collapses under every shuffle while degree preservation pins the sizes |

**What the void actually says.** The graph is not noise: no
degree-and-kind-preserving shuffle of its edges reproduces the audited
coverage, so the real edges carry consequence-relevant information. The
void is a *precision* failure with a clean mechanism, named per rule by
the committed edge tags: Root A's flood arrives through R-d's backticked
field vocabulary (34 of its 53 depth-1 claims, mostly the word `nodes`,
which is both a compression-ledger field and half the repository's
filenames); Root B's arrives through R-e's bare stem "decomposition" (34
claims) and R-c's writer mentions (30). And the two claims no rule
reaches (b12, b16) cite only derived decimals - 0.490 and its pin
history - with no lexical trace of their artifact. A scan strict enough
to stay inside 3x cannot reach them; a scan loose enough to reach them
cannot stay inside 3x. On this document corpus, with these rules,
lexical citation cannot price a retraction, and the gate was built to
say so.

**Self-reference, recorded.** The adjudication registration names both
root ledgers, so the registration section itself joined both radii
(53 -> 54, 105 -> 106). A claim about the graph is a claim in the graph.

**What survives the void, unscored:** writer-emitted provenance blocks
in all four ledger writers (byte-stable, additive); the regeneration
check that answers all four ledgers (three clean, one declared
divergence with its citation - the first machine answer the reports
directory has ever given); the graph, radius, recheck, adjudicator, and
control as green instruments; and the ground truths, which remain the
committed test any future citation mechanism must meet. Per section 7
the direction stops here for this cycle; what a successor owes is not a
better regex but a citation discipline at authoring time - claims that
name their artifacts - which is the design's own forward sentence, now
with a measured floor under it.


# v0.16 - the veto''s information claim, established blind

The v0.15 corruption control failed for an authoring-time reason: the
table only covered pairs that co-occur under the authored tags, so
permutation starved it. Item 2''s registered fix: author the table over
the FULL 26-kind cross-product (325 pairs), blind - an isolated context
shown only the kind menu and the judging rules (brief sha256_lf
e74f86ea..., session 1137c959, receipt in
experiments/veto_full_cross_table.json) - then rerun the same
permutation scheme with the same committed seed and count, criterion
fixed before the table existed (experiments/veto_full_cross_protocol.md):
established only if real sits strictly below the permuted 5th percentile.

**Result: real 21; permuted min 45, 5th percentile 45, mean 52.7, max
61.** Real is below half the permuted minimum. The authored kind tags
carry consequence-relevant information, and the claim is labelled
exploratory because the population is a census with no fresh half.

**Convergence, twice.** The blind table agrees with the v0.15 scoped
table on 43 of 44 shared pairs. The one disagreement - count|point,
"a rank is a position in an ordered space" against "a cardinality is
not a measured magnitude" - is a defensible reading, listed not
reconciled, and moves the real count 22 -> 21. And the blind author
independently exempted proposition|set, the single row the v0.15
sensitivity analysis found carrying the whole instrument, having never
seen that analysis. The veto''s load-bearing judgement has now been made
twice by authors who could not see each other.

**Standing.** The suspension''s own clause was "until the coincidence
veto reads out, or two release cycles pass". It has read out: the
name-difference control passed at v0.15, the permutation control now
passes against a table it cannot starve, and the flags sit where the
registered band said. The suspension LIFTS at v0.16, with two permanent
riders wherever the cross-field match count is quoted: the veto''s
conflicting readout rides with it (8 of 26 hand-authored groups contain
a slot whose quantities cannot be the same), and the one-row finding
rides with it (the instrument''s discrimination rests on the
proposition|set exemption - now made independently, twice).

**Population search, closed in writing.** The corpus has not changed
since the v0.15 measurement; the only candidate population (the nine
in-field twin groups) stays rejected at 29% name coverage. No fresh
half exists, which is why "exploratory" is part of this result''s name
and not a disclaimer to be shed later.


# v0.17 - grounded throughput: the registered run, and the trials that made it honest

Design: `docs/DESIGN-grounded-throughput.md` (maintainer redirect,
2026-08-21). Preregistration order, every artifact committed before the
one that depends on it: the design; `docs/SPEC-chat-completions-skin.md`
(`0e08bcb`); the W1/W2 wiring (`4b2e2de`); the sealed task book
`experiments/throughput_tasks.json` (`ca2262c`, LF-pinned `55b0473`); the
baseline manifest `experiments/throughput_baseline.json` (`9b635b6` -
K = 5 freezes here); then `scripts/serve_chat.py` (`8059b4a`) and
`scripts/measure_throughput.py` (`38c9778`); then one registered run
(`c345dc9`).

The book: 119 tasks over seven kinds, 94 answerable (70 with both
conditional kinds dropped; T3's floor is 50), halves by the frozen hash
rule, half B sealed - 61 tasks, 49 of them answerable. The seal witness is
the canonical-LF digest of eleven rendering modules, revalidated by the run
before anything is timed.

## The registered run (half B, first and only execution)

| arm | correct with receipt | median perceived tok/s (T4 statistic) | aggregate tok/s (design section-3 wording) | median TTFT-useful | useful tokens |
|---|---|---|---|---|---|
| kernel | **49/49 = 1.000** (1.000 in every kind) | **3,451.25** | 1,936.41 | **25.3 ms** | 5,784 |
| B-grounded (gated contender) | 4/49 = 0.082 | **0.0** | 8.79 | 45.1 ms | 188 |
| B-ungrounded (reported, never gated) | 1/49 = 0.020 | 0.0 | 0.112 | 53.0 ms | 20 |
| C1 dump server | 0/49 | 0.0 | 0.0 | none | 0 |
| C2 shuffled kernel | 0/49 | 0.0 | 0.0 | none | 0 |

Kernel refusals 6/6 refused; marked WAITING turns 6/6 surfaced. T5's floors
were 0.90 overall and 0.80 within every kind; the run cleared both at
1.000, so the speed numbers were legitimately readable at all.

**T4 adjudicates.** K = 5 froze at `9b635b6`, before the stopwatch existed.
Measured: **220x** at the aggregate (1,936.41 / 8.79) and **unbounded** at
the median, because the contender's median is zero. The TTFT leg holds too
- 25.3 ms against 45.1 ms. C3 did not fire: B-grounded neither met nor beat
the kernel at equal correctness, and it was not close on either axis.

**The controls, against their own voiding sentences.** C1 - protocol-valid,
maximum-rate, query-blind - must score under 1% of the kernel or the metric
is crediting bandwidth: **0.0**, against a 34.5 tok/s threshold on the
median. C2 - the kernel's own answers permuted across tasks by a Sattolo
cycle seeded from the book digest (`derangement_seed`
7953564568193198364, no fixed points by construction) - must score under 1%
or the scoring fails to separate right from wrong: **0.0**. C2 derived
**offline** from `experiments/throughput_result.json` (`--control-shuffle
--from`), so the sealed half was never executed twice. One reading worth
keeping: C2's clarification gate still reads 1.000, because permuting
*answers* does not permute *statuses* - the shuffled kernel still asks when
it should ask, and still scores zero, which is the scoring separating
content from shape.

## Trial-to-registered progression, and what each stage caught

Half A was the debugging half by construction; the stopwatch refuses
`--half B` without `--registered`. Every number below comes from a
committed file except the first, which is recorded in `025bd73`'s message
because the pre-fix trial file was superseded before the run.

| stage | kernel | B-grounded | what the stage caught |
|---|---|---|---|
| first half-A trial (pre-fix) | **83 tok/s** | - | the boot tax: ~460 ms of `CoreSession.boot` per request in the live profile (389 ms in the commit's controlled measurement; the gap is serving load), 405 ms of it `UnifiedKnowledgeStore.load` re-parsing every committed corpus, uncached |
| content-recording fix (`b906089`) | - | blank `content` on every record while five tasks scored correct | the response text lived only in `turns[]`; the number and the text behind it must tell one story |
| quote instruction amended (`441ec91`) | - | **5/45**, median 0.0, aggregate 8.79 | the contender paraphrased what the checks match exactly; a floored contender makes T4 vacuous and disarms C3 |
| post-memoization half-A trial (`025bd73`) | **45/45, median 2,207.78**, aggregate 725.41, TTFT 24.6 ms | - | boot 389 ms -> 7.5 ms; a definition task end-to-end over HTTP 674.8 ms -> 7.5 ms median, bodies byte-identical |
| **registered half B** (`c345dc9`) | **49/49, median 3,451.25**, aggregate 1,936.41, TTFT 25.3 ms | **4/49**, median 0.0, aggregate 8.79, TTFT 45.1 ms | - |

Two readings this table should not be allowed to blur.

**The quote instruction bought nothing.** The committed half-A B-grounded
trial carries `baseline_digest` `3be33a20...`, which is the *amended*
manifest's canonical-LF digest (the pre-amendment file hashes
`64a0d7c2...`), and it still read 5/45 - the same score the amendment's own
rationale reports for the unamended prompt. The amendment was made on the
fairness argument, before the run, and the record shows it did not move the
score. That is the honest reading, and it strengthens rather than weakens
the arm's standing: the contender was not floored by its instructions.

**The number the release quotes is the registered one.** 83 tok/s measured
a cold JSON parse, not a serving mechanism. It is kept here as the finding
it produced, not as the before-number of a speedup claim.

B-ungrounded's trial-to-registered movement (4/45 -> 1/49; aggregate 2.675
-> 0.112) is noise around a floor and is not interpreted. The arm is
reported, never gated, and its one job is to show the grounding gap in
numbers - which it does: 0.112 tok/s against the grounded arm's 8.79 and
the kernel's 1,936.41.

## Metric reconciliation: two readings, both computed, both labelled

The design's section-3 sentence defines perceived throughput as useful
tokens over client wall-clock with a refusal time charge; T4's gate
sentence takes the **median of the per-task ratio** over the half's
answerable tasks. Those are different statistics, and the stopwatch was
built to record both rather than to choose after the numbers landed
(`metric_reconciliation`, in every result file, with both design sentences
quoted verbatim inside it).

- **Under the median the refusal time charge is inert.** A refused
  answerable task scores zero useful tokens, so its ratio is zero at any
  denominator; the charge moves a zero to a zero. Recorded per arm as
  `refusal_time_charge_inert: true`, with the charged-task list beside it
  so the claim is checkable rather than asserted.
- **Under the aggregate the charge bites.** B-grounded's five
  context-overflow tasks are charged up to that arm's slowest correct
  answer (0.909773 s each), adding 2.569769 s to an 18.810595 s uncharged
  clock for a charged 21.380364 s. The kernel's charge list is empty.
- The kernel's non-answerable elapsed - 2.070535 s over 12 tasks - is
  excluded from the median and included in `elapsed_total_s`. Both are
  written down.

Every other interpretive choice a reader could have argued about after the
numbers landed is in the file too: sampling settings as
requested-versus-applied (the `/v1` layer drops `top_k`, verified live; the
model manifest applies it anyway), the B-side label-stripping correctness
rule with its per-task residuals (committed pre-run), and the observed
context length against per-task `materials_tokens`.

## The grounded arm's secondary median, corrected in writing

A secondary reading was pre-declared on 2026-08-22, before any timed run:
beside T4's registered median over all half-B answerable tasks, report the
same median restricted to tasks whose B-grounded materials fit the observed
context untruncated - so a reader can see how much of K rides on tasks the
baseline could not physically hold.

`experiments/throughput_result_bgrounded.json` records
`materials_fit_bound_tokens: 262144`, with the source string naming the
defect out loud: `/api/ps` reported no loaded model, because the model was
not loaded when the run started, so the probe fell back to `/api/show`,
which reports the model's *capability* rather than the served context. The
served context was **32,768**, and the same file proves it five times over
- five `closure_reachability` tasks return HTTP 400 carrying
`"request (130,475 ... 130,934 tokens) exceeds the available context size
(32768 tokens)"`. Recomputed over the recorded `materials_tokens` at the
true 32,768 bound, the restricted set is **44 tasks** and the restricted
median is **0.0** - identical to the unrestricted median. The verdict is
unchanged. The defect is filed in BACKLOG; the code was left exactly as it
ran, and the correction lives here rather than in a quiet re-run.

Related, and not a defect: the largest closure MATERIALS block measures
~130 k tokens. **Full closure grounding does not fit this hardware in any
configuration** - 32,768 was already the largest context whose KV cache
fits the 16 GiB GPU (131,072 and up would spill the model to CPU, a
strawman in the other direction), and the manifest disclosed that before
the run. Those five tasks are reported per task as errors, not silently
dropped.

## What this establishes, and what it does not

It establishes, for the registered paths only: a microkernel that copies
and computes its tokens delivers correct, receipt-bearing answers at a
median 3,451 useful tok/s where a grounded 4B instruct model holding the
same records - on the same throttled laptop, with the GPU assigned to the
*contender* - delivers 8.79 aggregate and a zero median. It does not
establish open-domain parity; the released numbers say so in the same
sentence. It says nothing about larger models, other runtimes, or
unregistered surfaces. And the contender's failure is not a failure of the
contender: it is the thesis appearing where the design predicted it would -
exact content does not survive being sampled through a decoder, even when
the decoder has the content in front of it.


# v0.18 - the graph speaks: the census, the registered run, and three controls

Design: `docs/DESIGN-sans-template-rendering.md` (maintainer-directed
Phase 6; trigger registered in DESIGN-grounded-throughput 10 before the run
that fired it). Preregistration order, every artifact committed before the
one that depends on it: the design; the lexicon, the numeral pair and the
frozen digests (`ccac853`, with `e28f8d6` correcting two node-keyed
operator rows); `realize_term.py` and its two-stage gate (`9879b06`); the
adversarial review closed at 1 High / 6 Medium / 9 Low, each dated
(`98ea2cf`); the one registered run (`ecb906d`); then the wiring
(`5357740`).

The claim is a split, so the implementation is judged on where it put the
structure. All precedence lives in the FORWARD grammar as a five-level
ladder read off the frozen recursive descent (relation 0, sum 1, product 2,
power 3, atom 4). Stage 1 (`delexicalize`) gets none of it - longest
matching phrase or numeral run, surface order, no bracket counter, no arity,
no precedence table; a test hands it an unbalanced grouping word and pins
that it emits `(` anyway, because noticing is stage 2's job. Stage 2 is
`tokenize -> Parser -> canonicalize -> skeleton`, imported and never
reimplemented, and a test greps the module to prove it defines no parser of
its own.

## R0: the census, and the denominator it publishes

R0 is a construction prerequisite, discharged and published BEFORE R1 is
read, because a floor frozen without a denominator is a wish.

| | count | rate |
|---|---:|---:|
| corpus nodes | 12,777 | |
| parseable under the byte-frozen parser | **2,172** | **0.169993** |
| `lean_workbook` nodes / parseable | 12,514 / 2,040 | 0.163017 |

Failure classes over the 10,605 that do not parse, named rather than
summarized: **10,432** unexpected character (Lean and Unicode syntax
outside the template grammar), **111** trailing tokens, **53**
expected-delimiter, **6** unexpected `|`, **2** unexpected `[`, **1**
unexpected `>`.

The stop condition did NOT fire: the rule was "stop if NO corpus has >= 50
parseable terms", and `lean_workbook` clears it at 2,040. That is also the
only corpus the per-corpus floor applies to; the other 26 are reported
individually and never averaged, per R1's own thin-denominator clause.

The census artifact (`experiments/realization_census.json`) and the
registered run agree exactly - 2,172 parseable, 2,170 exact, 0 failed, 2
refused - which is expected and is the point: the census is the
prerequisite table, regenerable, and the registered run is the sealed
reading of the same measurement under revalidated digests.

## The registered run

| gate | verdict | deciding number |
|---|---|---|
| R1 round-trip floor 0.90 of the parseable denominator | **FIRES** | 2,170 / 2,172 = **0.999079**; `lean_workbook` alone at 0.99902, also FIRES |
| R2 no invented surface | **CLEAN** | 0 of 2,170 served surfaces carry a word outside the lexicon and the registered numeral pair |
| R5 determinism | pinned | sha256 over all 2,170 served surfaces = `d3b6ee9bc278644a...`, first 25 by statement id pinned verbatim |
| C-R1 scrambled realizer (one-sided) | **INFORMATIVE** | true 0.999079 vs scrambled **0.0**; contrast unbounded vs a >= 20x bar; the >= 1% voiding bar nowhere near |
| C-R2 near-miss | **INFORMATIVE** | 3,722 mutations, 3,720 re-parsed to a DIFFERENT skeleton (0.999463 vs a 0.50 floor), **0** round-tripped to source |
| C-R3 tautology probe | **HOLDS** | all five pinned artifacts byte-identical to the preregistration commit's record |

**LOST = 0, balanced exactly.** 2,170 served + 0 round-trip failures + 2
refusals = 2,172, printed in the artifact as an arithmetic check rather
than a claim. Both refusals are listed by statement id with full detail:
`leanworkbook.ground.lean_workbook_37421` (76-digit literal) and
`leanworkbook.ground.lean_workbook_plus_68304` (48-digit), both
`unsupported_numeral` against the registered domain `|n| < 10^15`. They
refuse rather than round. A commit message earlier in the cycle called them
"two 76-digit literals"; the correction is recorded in the prereg (L2)
because a commit message cannot be corrected in place, and neither the
count nor the verdict moves.

**C-R1's failure modes, reported separately on purpose.** Of the 2,172
scrambled sentences: **1,348 parsed and meant something else**, **822** did
not parse, 2 refused before reading. Only the first population demonstrates
what the control is for. A scramble producing only the second would be
exercising the tokenizer. The derangement seed is derived from the
committed lexicon's own sha256_lf (`f2c22a5c...`), so it is a function of
the table under test rather than a number someone chose; 6 operator rows, 7
relation rows and 150 call-head rows moved.

**C-R2's construction check, and the 31 discards.** Every mutation is
applied to the canonical TREE and its skeleton compared to the source's
BEFORE any sentence exists; a mutation that does not change the skeleton is
discarded and never counted. 31 were discarded in this run. The reason is a
finding in its own right (below). The two mutations that failed to parse are
the same two oversized-numeral terms refusing in both arms.

## Two properties of the frozen grammar that the controls surfaced

**`a < b` and `b < a` are the same skeleton.** `<` is not symmetric, but
`render_skeleton` erases slot identity and renumbers by first occurrence,
so two bare slots either side of ANY relation are indistinguishable at the
level this gate compares. A near-miss set built on "non-symmetric relation
implies swapping changes the skeleton" would have been full of
non-mutations, every one would have "round-tripped to the source", and the
control would have voided the gate for behaving correctly.

**`canonicalize` does no head aliasing.** The design credited it with
aliasing and excluded alias-class swaps from C-R2 on that basis.
`alias_heads` is a separate pass that only the ALIASED match level runs,
and `MOD` vs `CONCAT` - one declared ordered_compose class - canonicalize
to DIFFERENT skeletons here. So alias-class swaps are legitimate
skeleton-changing near-misses and belong IN the mutation set. The control
got harder on the strength of a correction, which is the direction a
correction should move a control (`72cc7d6`).

## The corrected receipt numbering

Adversarial review's single High finding made a published receipt field
wrong. `parameters.slot_names` numbered slots by first occurrence in
`canonicalize()`'s tree - the order the SURFACE uses - while
`term_skeleton`'s `?N` come from `render_skeleton` walking
`shape_resort()`'s tree, and `shape_resort` re-orders arguments `shape_key`
cannot tell apart BEFORE the numbering happens.

Measured: the two disagree on **110 of the 2,170 served terms (5.0691%)**,
reproduced exactly. The compact corpus case is `p + q = (q + 1)^2`, where
the sentence says "variable zero" for `p` while the skeleton's `?0` is `q`.

The receipt now publishes BOTH maps - `surface_slot_names` and
`skeleton_slot_names`, with `slot_index_basis` naming which is which - that
corpus term is pinned in the curated set so the divergence is exercised,
and a test checks `skeleton_slot_names` against the actual `?N`
placeholders. **No sentence and no verdict moves**: `skeleton()` is
invariant under slot renaming, so the gate never depended on the numbering.
Only a reader matching the published names against `?N` would have been
misled, on one term in twenty. Recorded because "the gate was unaffected"
is the tempting sentence and it is not the whole sentence.

## Byte reproducibility and the separate runner

A second full run over `data/` reproduces the committed artifact's digest
exactly, and a third re-run during the v0.18 rotation reproduced it again:
canonical-LF sha256 `803fe00adb660a7b8536e61d6230904af9f496f997e959a3590dfa5e7c5ed3fe`,
identical to the committed file. No timestamp, no elapsed time, no absolute
path rides in the artifact, and a test asserts their absence over KEYS
rather than substrings. Wall clock is deliberately excluded for exactly
that reason - 37.2 s at the run commit, 55.5 s on the rotation re-run, same
bytes. 107 tests across the three realization modules green at the run
commit (44 + 37 + 26).

The runner is `scripts/measure_realization.py` rather than a `--registered`
mode on `realize_term.py`, and the reason is structural: `realize_term.py`
is digest-pinned as the inverter, so a registered mode would have moved the
very digest that certifies the number the mode produced. C-R2 needs to
realize mutated trees, so it reuses `realize_term`'s own `_Linearizer`,
`_slot_order` and `reparse` with local glue - same linearizer, same
two-stage gate, transcribed entry point.

One defect the refusal test caught by failing to SEE a refusal:
`revalidate_prereg(prereg_path=PREREG_PATH)` bound the module global at
definition time, so a caller pointing it at a different preregistration was
silently revalidated against the committed one and the run was written
anyway. The default is now read at call time, `--prereg` exists, and the
test asserts exit 3, the reason on stderr, and that no file was created.

## Indicative previews from the v0.19 grounding pass

Recorded here so the v0.19 gate can be read against numbers that already
existed, and labelled **INDICATIVE** because they were measured during a
design grounding pass, not under a preregistered run, and the design that
carries them (`docs/DESIGN-foreign-voice.md`) was **under adversarial
review at this rotation**. Each becomes a published B0 table under v0.19's
own gate, either confirming these or correcting them with a dated note.

| quantity | indicative value | share of 12,777 |
|---|---:|---:|
| mute nodes (do not parse) | 10,605 | 83.0% |
| of those, **transliterable** - parse after substituting `>=` for `≥` and `<=` for `≤` | **6,414** | **50.2%** |
| foreign residue (unreachable at any alphabet) | **4,191** | 32.8% |
| of the residue, oracle-eligible by outcome (pinned binary, rule R, autoImplicit false; an earlier blocklist-derived 1,456 retired by dated correction) | **2,319** | 18.1% |

The residue's shape, also indicative: 4,060 of the 4,191 are
`lean_workbook.ground.v1`; the remaining 131 spread across nine small
corpora, led by `logic.boolean_foundations.v1` (20, all of it) and
`temporal_logic.linear_time.v1` (15, all of it). The blocking constructs
named are quantifiers and typed binders (`forall a b c : R,`), logical
connectives, type ascriptions, and namespaced heads.

Elaborated-term serialization was prototyped under the pinned Lean binary
during the same pass, with **binder-name independence proven** on two
prototype pairs. That prototype becomes v0.19's B-P, discharged before its
B0 freezes.

**What the transliterable number does to this cycle's headline, stated
plainly.** 17.0% was never a claim that 83% of this corpus is structurally
beyond the grammar. Roughly half the gap is an encoding boundary that two
tokenizer rows close, and the honest reading of R1's 0.9991 is unchanged by
that - it is a rate over terms the parser can read, and the parser's reach
is a separate, now-measured question.

## What this establishes, and what it does not

It establishes that a realization grammar can linearize committed canonical
terms into English and that the sentences are recoverable: 2,170 of 2,172,
zero round-trip failures, zero invented words, with a shuffled-lexicon
contrast at zero and 3,722 near-misses none of which round-trips to its
source. It does not establish fluency - the sentences are correct and
re-parseable and their style is whatever the grammar produces. It does not
establish that slots speak their names; `canonicalize` erases slot identity
and the surface says "variable zero". It says nothing about the 83% the
parser cannot read, which is the next cycle's territory and, per the
numbers above, is two different problems rather than one.


# v0.19 - the foreign voice: every gate fired and the control voided it

Design: `docs/DESIGN-foreign-voice.md`, selected by the v0.19 outside
course (`reports/design-direction-v0.19.json`). Preregistration order,
every artifact committed before the one that depends on it: the design;
rule R (4 type substitutions, autoImplicit false, a deterministic
preamble); the loanword lexicon (bijective, L1/L2 imported from v0.18,
with a dated digraph correction); B0d's 100 SEALED hand-renderings; the
B-P serializer (`prover/lean/normalizer/Serialize.lean`, binder-name
independent, hermetic); the frozen register with its `blocked_set_digest`
(commit `297d1ea`, before `scripts/foreign_voice.py` existed, ordering
checked against git history); then `foreign_voice.py` and
`measure_foreign_voice.py`; then the one registered run.

Toolchain `leanprover/lean4:v4.32.2`. 22 frozen digests revalidated before
anything was measured (B7).

## Every gate

| gate | verdict | deciding number |
|---|---|---|
| B-P serializer, binder-name independent, hermetic | FIRES | prototype's two retained pairs reproduce at 475 and 2,627 characters; two-run byte-identical |
| B0a residue >= 2,000 | FIRES | 4,191 residue of 10,605 mute; 6,414 transliterable EXCLUDED |
| B0b+c accepted >= 1,000 | FIRES | 2,319 accepted, 1,872 rejected |
| B0d sealed hand-renderings >= 90 | FIRES | **100 of 100 reproduced byte-identically, 0 divergences** |
| B1 identity >= 0.995 of covered | FIRES | **2,313 of 2,313 = 1.0**; 2,176 distinct elaborated terms; 99.87% lean_workbook |
| B2 three outcomes, no silent drop | FIRES | outcomes {identity: 2313}; no refusal fired |
| B3 the arithmetic closes at 10,605 | FIRES | 6,414 + 2,313 + 0 + 1,706 + 172 = 10,605 |
| B4 register frozen first | FIRES | `297d1ea`, checked out of git history |
| B5 / B6 / B7 | FIRE | two runs byte-identical; no learned component; 22 digests revalidated |

**B0d deserves its own sentence.** 100 statements were hand-rendered and
SEALED before the implementation existed, as a prediction about what the
implementation would produce. The implementation reproduced all 100
**byte-identically**, with zero divergences, zero elaboration failures and
zero sealed-as-rendered statements that the renderer then refused. The
artifact records the rule that made that meaningful: *divergences are
reported, never repaired* - a divergence would have been a finding about
the grammar or the authoring, and editing the seal to agree would delete
it. None arose.

## The controls, and the one that voided

| control | verdict | reading |
|---|---|---|
| C-V1 skeleton renderer, one-sided | HOLDS | true 1.0 vs skeleton 0.0 over the same 2,313; misses split **983 elaborated-to-a-different-digest / 1,330 failed-to-elaborate** |
| C-V2 transliteration null, positive control | HOLDS | 1.0 identity over covered; over the transliterable 6,414: elaboration 0.9938, identity 1.0 |
| C-V3 determinacy sheet | **ABSENT** | the claim it alone licenses is NOT MADE |
| C-V4 near-miss null | **VOID** | `drop_group` 0.80 against 0.90 |
| **overall** | **VOID** | a voided control outranks a cleared floor |

**C-V1's split matters and is reported separately for the v0.18 reason.**
A skeleton rate of zero is only informative if the misses are
*elaborated-to-a-different-digest* - 983 here. The 1,330 that failed to
elaborate are cases where the pinned binary never got to compare two terms
at all, and a control producing only those would be exercising the
harness. One-sidedness is inherited deliberately from v0.18's C-R1 lesson:
a two-sided scramble is a consistent renaming and round-trips
near-perfectly.

**C-V2 is the positive control and carries the discipline sentence.** The
transliterable 6,414 are reported there and NOWHERE in B1. The artifact
states the rule flatly: if they are ever counted inside a foreign-voice
rate, that rate is wrong.

**C-V4, per class:**

| class | sample | differed | rate | floor | in voiding pool |
|---|---:|---:|---:|---:|---|
| swap_binder | 50 | 50 | **1.00** | 0.90 | yes |
| shift_group | 49 | 49 | **1.00** | 0.90 | yes |
| drop_ascription | 50 | 45 | 0.90 | 0.90 | yes |
| **drop_group** | 50 | 40 | **0.80** | 0.90 | **yes - VOIDS** |
| drop_binder | 50 | 9 | 0.18 | none | **no, blind by construction** |

The mechanism of the void: **deleting a semantically redundant bracket
changes the sentence and not the term**. That is §3.2's sentence -
*identity holds up to what elaboration erases and what the preamble rule
regenerates* - arriving with a number on it. The sentence was written as
the claim's shape rather than as a caveat precisely so a control would be
built to measure it. It was, and the measurement came back outside a floor
frozen before the instrument existed.

**drop_binder's 0.18 is not a miss.** It is excluded from the voiding pool
by preregistration because the preamble rule regenerates exactly what the
mutation deletes, so B1 structurally cannot see it. 0.18 IS the measured
width of B1's blind spot. A fresh-eyes review had independently measured 1
of 24 by hand; the registered run re-measured with this repository's own
renderer rather than freezing a threshold at the number that review
produced - the artifact records that reasoning in place, and a divergence
from 1-of-24 was declared reportable rather than reconcilable in advance.

**The §7 binder-swap prediction is REFUTED, exactly as pre-registered**, at
1.00 (50/50) - in the direction that makes the control stronger.

**Consequence, taken rather than argued with.** The foreign `in words`
line is NOT wired. B1's 1.0 is not quotable without the VOID beside it,
anywhere. The register is the headline artifact, which is what the design
said before the run.

## Two defects of this run's own instruments, both published

**C-V4 is mis-specified.** It inherited C-R2's mutation idea without
C-R2's load-bearing clause - every mutation verified to change the TERM
before it is rendered, non-mutations discarded, discards counted (v0.18
discarded 31). So an unknown share of C-V4's `did_not_differ` cases may be
non-mutations, and drop_group's 0.80 is scored against an uncleaned
denominator. The re-specified control is future work with its own
preregistration (ROADMAP-v0.20 §2), NOT a re-score: this run stands as it
read.

**An artifact field is wrong and is not fixed.** `shift_group`'s
`of_which_digest_moved` reads 33 where the true value is 0 - the field
double-counts the 33 cases where the inverse refused. The class's 1.00 is
correct and the verdict is unaffected: 49 differed = 33 inverse-refused +
16 elaboration errors. Fixing it means re-running a registered artifact,
which costs more than it buys. Reported here and in BACKLOG.

**One reconciliation a reader will want.** B0b+c accepts 2,319 by
oracle-eligibility while B1 covers 2,313, and the register blocks 1,878
against B0b+c's 1,872 rejections. The six-statement difference is
eligibility versus coverage: a statement the oracle can reach may still
carry a head with no lexicon row. The B3 arithmetic closes on the coverage
partition (2,313 + 1,706 + 172 = 4,191 residue), which is the partition
every published number uses.

## The register - the headline artifact

Frozen with `blocked_set_digest` e51e5675... before anything was rendered.
Seven entries, 1,878 statements, and the two buckets are reported
separately and NEVER summed.

| construct | bucket | statements |
|---|---|---:|
| namespaced and bare Mathlib heads, and the sqrt notation | mathlib_head | **1,706** |
| propositional, modal, provability and set-theoretic statements | no_row | 75 |
| house ASCII notation that is not Lean in any alphabet | no_row | 53 |
| variable exponents and other terms core Lean cannot instantiate | no_row | 38 |
| the coercion arrow | no_row | 4 |
| a decimal literal the numeral pair cannot spell | no_row | 1 |
| an integer literal outside the registered numeral domain | no_row | 1 |
| total | | **1,878** |

The 1,706 is a **budget consequence a maintainer can lift**; the 172 is a
**design consequence this cycle owns**. Merging them into one
"unsupported" figure would hide which is which, which is the shrug the
register exists to prevent.


# v0.19 - transliteration: two glyphs, and the native voice goes 17.0% -> 67.2%

Lane: ROADMAP-v0.19 item 3a, a registered probe rather than a headline -
deliberately, because the preview made it look easy.

| | statements | rate |
|---|---:|---:|
| parseable under the retired parser (65fead2f...) | 2,172 | 0.1700 |
| **parseable under the successor parser (f5b2abba...)** | **8,586** | **0.6720** |
| newly reached | **6,414** | floor 6,000, MET |
| newly reached that round-trip EXACTLY | **6,414 / 6,414** | **1.0000** (0 refused, 0 failed) |

**The denominator's composition, stated before the rate is read**, per
v0.18 R1's imported rule: the newly-reached set is **1 corpus and 2
distinct call heads** over 6,414 statements, with 4,733 occurrences of the
greater-or-equal glyph and 1,681 of less-or-equal. Numeric inequalities,
overwhelmingly, with almost no function application. LARGE AND
STRUCTURALLY NARROW.

**What the 1.0000 does and does not establish.** ESTABLISHES: the
statements two glyphs reach are the same grammar in every respect the
realizer touches, not only at the tokenizer. DOES NOT ESTABLISH that the
realization lexicon covers the corpus - it establishes that the newly
reached statements carry the heads it already had, which is a fact about
which statements two glyphs unlock.

**No floor was pre-committed on the round-trip rate, and the reason is
recorded before the reading.** A high rate is the dull finding; a LOW rate
would have been the interesting one - parsing bought reach without buying
voice - and a pre-committed floor is exactly what would have pressured
this lane not to publish it. v0.18's R1 floor was explicitly NOT imported:
it was frozen against a different denominator under a different prereg,
and borrowing it would let one cycle's adjudicated number grade another
cycle's work.

**Additivity, proven not asserted - and the witness carries TWO scopes
that a reader must not merge.** It loaded the RETIRED parser out of git in
its own interpreter and ran `answer._in_words` - the exact function
`render` uses to decide the line - before and after.

| scope | gained | unchanged | changed | lost |
|---|---:|---:|---:|---:|
| **corpus-wide, 12,777 statements** (`corpus_wide_reading`) | **6,414** | **2,170** served + 4,193 silent | **0** | **0** |
| the task book's 30 `corpus_definition` tasks (`claim`) | 0 | 30 | 0 | 0 |

The corpus-wide row is the additive-only claim. The task-book row is 0
gained because **the book's tasks carry neither glyph**, which is why the
successor book's expected records were untouched by the widening and why
that block's before/after digests are IDENTICAL. Quoting the `claim`
block's `gained: 0` as the lane's result would be a category error, and
the artifact's own `digests.note` invites exactly that error (see below).

The generator REFUSES to write the file if `changed` or `lost` is
non-zero, so additivity is enforced at write time rather than reported
after the fact. The witness's corpus-wide `gained` agrees with the run's
`newly_reached` at 6,414 exactly - the cross-check that keeps "newly
reached" from resting on the argument that only two characters differ
between the parsers.

**A second artifact defect, reported not fixed.** In the same file,
`digests.note` reads "The two differ exactly because lines were gained" -
but the two digests it annotates are byte-identical, because that block is
scoped to the 30 task-book tasks where `gained` is 0. The note was written
for the corpus-wide reading and sits beside the task-scoped one. No number
is wrong; the sentence is. Filed rather than corrected in place, on the
same rule as `shift_group`: a registered artifact is not edited to read
better.

## The re-freeze discipline, executed whole

ROADMAP-v0.19 §3a wrote this before the code existed, including the gap
nothing else would catch: `match_signatures.py` is NOT in the task book's
witness list, so widening the tokenizer moves **rendered output while every
witnessed module digest stands still**.

1. **The amendment landed BEFORE the code.** Both parser pins retired for
   future comparisons in `experiments/realization_prereg.json` and
   `experiments/foreign_voice_prereg.json`.
2. **Both prior rates DECLARED HISTORICAL in writing.** v0.18's 0.9991 and
   this cycle's foreign-voice run remain the artifacts of record for what
   was measured under the retired parser. v0.18 was NOT re-run, and the
   reason is recorded rather than inferred.
3. **Both old registered CLIs now REFUSE, by two different mechanisms**,
   and neither writes a file. `measure_realization` exits **4** with an
   explicit `closed_by_amendment` refusal naming the amendment, declaring
   `realization_rate.json` historical, pointing at the successor artifact,
   and offering `--no-write` to read the old numbers without overwriting
   the record. `measure_foreign_voice` exits **2** because its own **B7
   control** catches the moved parser digest (f5b2abba... where the prereg
   recorded 65fead2f...) and refuses to publish any rate. The second is the
   stronger of the two: the preregistration machinery closed that CLI with
   nobody having to remember to. Neither can mint a rate blended across two
   parsers - a rate is a claim about the reader it was measured under.
4. **The served diff is the gap's answer**, committed with the probe.
5. Two downstream ledgers regenerated **provenance-only** - every measured
   number identical.


# v0.19 - the address-space probe: one baseline beaten, and it was conceded in advance

Item 2. DESIGN-block-vocabulary was the maintainer-seeded incumbent the
v0.19 course ADOPTED rather than displaced, scoped to one question, against
three baselines taken from its own §4 falsifier list and preregistered in
their own commit before any measurement (ordering asserted out of git).

| baseline (the design's own) | floor | measured | verdict |
|---|---|---|---|
| retrieval - the resolver's keyword channel | 0.833 coverage / 0.030 FP | **0.3256 / 0.2059** | **NOT BEATEN** |
| compression - zstd as an archive | 118,328 bits | 829,048 | **NOT BEATEN** (7.01x) |
| compression - zstd separately addressable, shared dictionary | 5,182,024 bits | 829,048 | BEATEN (6.25x) |
| term layer - canon tokens | 8.44x (32.10x same-population) | **6.91x** | **NOT BEATEN** |

**Retrieval is not close, and both legs are required.** On the same rows in
the same run the keyword channel reaches 0.9302 (80 of 86) where the block
channel reaches 0.3256 (28 of 86), and claims 0.0294 of the rows it should
refuse where the block channel claims 0.2059. The prereg registered the
both-legs rule in advance so it could not be relaxed afterwards: a channel
that refuses everything scores FP 0.000 and coverage 0.000 and is not a
win; a channel that claims everything scores coverage 1.000 and is not a
win either.

This confirms DESIGN §3d correction 3 with a number: **MDL mints generator
boilerplate, and boilerplate is what a person never types.** The design's
§3 item 3 - that multi-word exact blocks are higher-precision retrieval
keys than single keywords - is refuted as retrieval.

**The one win was declared an arithmetic restatement in advance (E2).** The
addressable-zstd comparison recomputes something `experiments/block_mdl.json`
had already published; the prereg said so before the probe ran, so it could
not be read as a new finding afterwards.

**The single question, answered.** *Is the unified dictionary a real
object, or two existing objects wearing one id space?*

| comparison | ratio | reading |
|---|---:|---|
| unified vs grep over raw prose | 210,248x | an index beats a scan |
| unified vs zstd-decompress-then-scan | 9,013x | an index beats a scan |
| unified vs two separate indexes, both probed | 1.4408x | unification wins |
| **unified vs two indexes with one tag bit** | **0.9981x** | **unification LOSES** |

Workload: 50,401 queries, one per key in the unified space (217 block keys,
50,184 subterm skeleton keys). **Answer: TWO EXISTING OBJECTS WEARING ONE
ID SPACE.** A namespace bit sells dispatch fractionally cheaper than a
merged directory. The prereg had already registered that the grep and zstd
ratios are not evidence for unification - both existing indexes had that
advantage separately.

**Disposition: PARK WITH THE NUMBERS**, by the roadmap's own rule. One
property survives untested by any baseline here and is named for a future
unpark: append-only, path-independent growth.

The **no-silent-disposal instruction is fully discharged**: adopted ->
built -> measured -> parked by numbers, in the design's own §3e.


# v0.19 - TWO RIGHTS B0: a census that landed narrow, and the narrow reading is the finding

Item 3b, the one-hour probe adopted from the v0.19 course's series 3, with
both branches committed in advance.

| | count |
|---|---:|
| co-present pairs with differing canonical_ascii | 2,493 |
| forking at a single discriminator subterm | 200 |
| **convention-pair candidates** | **125** (213 distinct statements) |
| of those, **mathematical** convention forks | **0** |
| candidates touching an authored corpus | 1 |
| candidates with BOTH members authored | **0** |

Classification: notation_convention 114, commutation_reorder 41,
alpha_variant 24, bracketing_convention 11, domain_fork 6,
unclassified_difference 4. Verdicts: convention_pair_candidate 125,
near_duplicate 65, different_statement 6, unclassified 4.

**The famous clashes, swept with insertions allowed and detectors proven
live by injection:** sign_convention **0**, nat_zero_boundary **0**,
two_pi_placement **0**. Registered negative.

**The narrow reading, which is the finding.** Inside the 26 hand-authored
corpora the negative is unqualified: conventions were fixed by the author
and never forked, and nobody had written that down. Everything else is an
upstream dataset's authors writing one inequality two ways - a fact about
the ingestion, not about a convention this graph holds twice. **The two
halves must never be quoted apart.**

**The two probes were looking at one thing.** The single largest candidate
class is **98 pairs forking `>=` against the glyph**, which is item 3a's
territory from the other side. That is a fact about the corpus, not a
coincidence of method.

**A first measurement fell out.** The anonymized-template pass contributed
**0** pairs the twin ledger did not already carry, out of 1,015
template-sharing pairs. The twin ledger is the stronger pool, and this is
the first time that has been measured.

**Consequence:** the full TWO RIGHTS direction parks with an empty
mathematical denominator.

---

# v0.20 — the foreign voice completed (`experiments/foreign_voice_rate2.json`)

**Registered run, 2026-08-25.** Canonical grouping, C-V4′, C-G1, C-V3′.
Governing design: `docs/DESIGN-voice-completion.md`. Prereg:
`experiments/foreign_voice_prereg2.json` (24 frozen digests, all revalidated
before anything was measured).

**Artifact digest (LF sha256):**
`acb01a5f42c7bcdd5000aa9ca8e47981310fb955892907cef2d25ef4dfceeeca`,
6,741,627 bytes.

## The reading

**OVERALL FIRES.** B1 is **2,313 of 2,313 covered statements, holding 2,176
distinct elaborated terms, of which 99.9% is `lean_workbook.ground.v1`** —
the composition sentence travels with every quotation of that rate, all three
parts. B3 closes exactly at the current mute total: `0 + 2,313 + 0 + 1,706 +
172 = 4,191`.

**C-G1 cleared both floors.** The aggregate moved from v0.19's 0.80 to
**1.00** (42/42, floor 0.95), and the ten blind cases named by id *before the
canonical renderer existed* are **10 of 10 cleared** — seven detected, three
no-longer-admitting because canonicalization left them with no grouping pair
at all.

**C-V4′ holds in every voiding class**, and the point prediction was wrong in
the way that proves the restored C-R2 clause was worth restoring. It was
pre-registered at "45 of 50 — exactly v0.19's reading". Measured: **45
detected of 45 scored**, because the clause **discarded five**. The numerator
held exactly; the five that left the denominator are precisely the mutations
whose term never changed. `drop_ascription` read 0.90 in v0.19 not because
the gate missed five near-misses but because five of its "mutations" were not
mutations.

**C-V3′ (MACHINE-reader) VOID**: served 0.8417, skeleton 0.5000, ratio 0.594
against the inherited 0.5 threshold. It does not stop the cycle; the
machine-reader claim is simply not made. **C-V3 (human) stays ABSENT** and
the human-reader claim stays not-made.

## Provenance of the run itself — three executions, one reading

Recorded here rather than in the scored artifact, because the artifact's
**byte-identity is now the proof** and adding a note to it would destroy the
thing being proved.

1. **First attempt — REFUSED before scoring.** Its own guard fired:
   *"B0a recomputed differently; the denominator moved."* It wrote nothing.
   The cause was real and is a finding in its own right: commit `b1c9440` had
   already widened `TOKEN_RE` so `≥` and `≤` read natively — v0.19 §5's item
   3a, which that section ordered to land *after* v0.19's run, and which did.
   `match_signatures.py` is `f5b2abba…`, not v0.19's `65fead2f…`. The
   prereg's frozen row for it carried the **correct digest beside a false
   sentence** ("Still 65fead2f…"), which only a human reads and no machine
   compares. Fixed, dated, and the artifacts regenerated under the current
   parser — with the residue verified to be the same 4,191 statement ids, the
   eligible set the same 2,319, and **zero of 4,191 per-statement records
   differing**.
2. **Second attempt — executed TWICE, concurrently, by my error.** I read an
   empty log and a missing artifact as evidence the first launch had died and
   relaunched over it. The runner writes nothing until both passes finish —
   the property I built into it — so absence of output was the expected
   mid-run state, not a death. Both completed and both wrote identical bytes.
3. **Third execution — the clean registered one.** Single process, nothing
   else running, waited on directly. It reproduced the committed artifact
   **byte for byte**: same 6,741,627 bytes, same `acb01a5f…`, and `git
   status` reported no change to the working tree.

**All scoring executions were byte-identical.** That is a stronger statement
than B5's own gate, which compares two passes *inside* one process: this
compares across three separate process invocations, on two different days,
and gets the same file. The reading was never in doubt; the discipline was,
and "executed once" was the instruction.

## Adversarial review of the v0.20 voice lane — 2026-08-25

**No Critical.** The review independently re-derived the C-V4 id pins, the
4,191-statement residue set, the B0d seed pin, the lexicon rows and the
85-unchanged claim, and all were exact. What it found instead was a class of
defect worth naming: **gates that are true in substance but enforced by
assertions that could not have gone red.** The findings and their disposition
are below. `experiments/foreign_voice_rate2.json` was **not edited** — its
byte-identity is the reproduction proof — so everything here is either a
prospective code fix or a dated note.

### The committed artifact contains stale sentence strings beside correct numbers

`foreign_voice_rate2.json`'s **B3 gate sentence** reads *"the five buckets
close at 10,605 exactly"*, and its **G4 reading** reads *"B3 still 6,414 +
2,313 + 0 + 1,706 + 172 = 10,605"*. **Both strings are false about the tree
the run measured.** They are design prose from before `b1c9440` widened the
tokenizer.

**The measured fields beside them are correct.** B3 reports
`0 + 2,313 + 0 + 1,706 + 172 = 4,191` with `must_equal: 4191` and
`closes_exactly: true`. A reader comparing the sentence to the numbers sees
the numbers win, and the numbers are what the gate was adjudicated on. The
strings are not edited because the file's byte-identity is load-bearing; the
code string is fixed for future runs, and prereg2's copy is corrected by a
dated block.

### C-G1's denominator is a choice, and the alternative number

C-G1 removed the **8 statements that no longer admit** the mutation from both
sides, giving **42/42 = 1.00** against a 0.95 floor. **Keeping them in gives
42/50 = 0.84 — below the floor.** That is ship-versus-withhold, so the
treatment is registered in prereg2 as the choice it was, with obligations:

- **No release sentence may say "all ten detected."** The ten named cases are
  **7 detected and 3 no-longer-admit**, which are different facts.
- **C-G1's 1.00 is not the same quantity as v0.19's 0.80.** C-G1 measures the
  **term path** — delete a pair from the canonical token stream, elaborate.
  v0.19's 0.80 measured the **surface path** — mutate the English, invert,
  elaborate. The commensurable surface-path repair number is **C-V4-prime's
  `drop_group`: 42 of 42 on the raised 0.95 floor**, and that is the number
  release language should use to say the hole closed.

### A cost of canonical grouping, in C-V1's own numbers

C-V1's skeleton rate is 0.0 in both runs, but **what the misses are made of
shifted**: v0.19 had **983 elaborating to a different term and 1,330 failing
to elaborate** (57.5% in the failure bucket); v0.20 has **517 and 1,796**
(**77.6%**). Canonical rendering removes grouping words, so a scrambled
surface has less structure left to survive the trip back, and more of it now
dies at the parser instead of reaching a comparison. The artifact's own
caution names that bucket as the one where the gate never got to compare two
terms — so **the fraction of C-V1 that is actually testing the gate went
down**, from 42.5% of misses to 22.4%. The control still holds (517 genuine
different-term detections is not a small number), but it is doing less work
than it was, and that is a cost of the repair rather than a free improvement.

### C-V2's transliterable arm is now empty

`over_transliterable` reports **0 statements, elaboration 0.0, identity 0.0**
— not a failure, an empty set: the tokenizer widening absorbed those 6,414
into the natively parseable half. **C-V2's floor is met on the covered arm
alone (1.0 over 2,313).** The "easy half reported beside the residue" clause
of the design is now vacuous, and a reader must not read `0.0` there as a
measurement.

### Two smaller records

- **G7 is OWED, not cleared.** The arming artifact adjudicates it `NOT THIS
  LANE`, which is accurate — nothing in this lane touches `answer.py` or
  `serve_chat.py` — but a consumer must not read that as satisfied. It
  belongs to ROADMAP-v0.20 §4d.
- **A missed prediction.** DESIGN-voice-completion §7's C-G1 preview
  predicted **2** no-longer-admitting over the re-derived fifty. Measured:
  **8**. Direction right, magnitude four times off. The preview was labelled a
  preview and its proxy was *"its own canonical form, not the oracle's
  serialized `Expr`"*, which is exactly the gap that produces this — but a
  missed prediction is recorded, not rounded off.

### REVIEW-NOTES — adjudicated and deliberately not fixed

- **M6** — G2's tests exercise the wiring rather than the grammar. Accepted:
  **G1 is the independent grammar check** (2,313/2,313 against the pinned
  binary), and G2's job is that the seal and the renderer agree. Noted so the
  division of labour is explicit rather than assumed.
- **M10** — an FVERR counts as "detected" in C-V4-prime. Inherited from
  v0.19's C-V4 and published there and here as its own sub-count;
  `shift_group`'s 1.00 is 18 digest-moved and 24 FVERR, and the artifact says
  so.
- **M11** — already honestly reported in the commit record.
- **M3, M7, M8, L1, L3, L6, L8** — reviewed, judged not worth a commit at
  this stage. Recorded here so the record shows they were adjudicated rather
  than missed.

---

# v0.20 §4 — one witness retirement, five measured changes

The batch ROADMAP-v0.20 §4 scheduled, recorded here because its five
artifacts existed only in BACKLOG blockquotes and the roadmap's own
sections until this rotation. Each change owes its own before/after
evidence: **a shared seal is not a shared measurement.**

**The retirement, verified structurally.** Against the pre-batch book,
exactly three leaves moved in `experiments/throughput_tasks.json` —
`/rendering_module_digests/scripts/answer.py`, `.../evaluate.py`,
`.../harness.py` — with all **119** task ids, halves, turns and expected
records byte-identical, the kind/half split reproduced (94 answerable,
A=45, B=49) and `half_b_seal` unchanged. Three witnessed modules moved,
not five: `match_signatures.py` (4b), `external_verifier.py` (4c) and
`serve_chat.py` (4d) are not on the witness list and pay no seal, which
is why 4b and 4d owe served-line diffs instead.

**A second retirement followed, disclosed rather than absorbed.** Wiring
`_route_conform` from refusing to answering had to follow the registered
run, and it moves `harness.py`'s rendered bytes, so `4506f83` rebuilt the
book again — one leaf, 119 records byte-identical, `half_b_seal`
unchanged. §5's batching ruling had assumed one retirement would cover
the cycle; it covered every change that landed before it.
`DESIGN-statements-that-run.md` §8.1 carries the dated amendment. **No
throughput claim is unlocked**: the book was rebuilt and not re-sealed
against new timings, and nothing was measured through it.

| # | artifact | reading |
|---|---|---|
| 4a | `experiments/ownership_receipt_timing.json` | **7,208.8 -> 3,901.5 ms median, 1.85x** on ten distinct `owns` lines (3,307 ms removed per turn); `answer_unchanged` and `receipt_unchanged` both true |
| 4a (beside) | same file, `repeat.delta` | **3,531.2 -> 3,450.6 ms, 1.02x** on the same query ten times — run as §4a literally specified, which warms the very memo the fix removes |
| 4b | `experiments/exact_literals_served_diff.json` | **0 of 14,830 answer lines moved**; **3 evaluate-route renderings moved**, all expected and named; skeletons and shape keys **0 moved of 25,554** terms |
| 4c | `experiments/exponent_bound.json` | crashed while printing: **before 3 of 6 cases, after 0**; bound 4,300 digits, `evaluate.ResourceBound` |
| 4d | `experiments/foreign_voice_wiring_served_diff.json` | armed **false on both sides**, **0 of 14,830** answer lines moved, `in words` 9,721 both sides — the absent/absent half |
| 4e | `experiments/conform_route_before_after.json` | two `conform` lines move `dispatcher/exhausted` -> `conform/refused`; four control lines unchanged |

**4a's two numbers are the entry, not a hedge.** The `~3.4 s` figure had
been quoted across three release cycles with no timing artifact behind
it. It turns out to have been roughly right about the *single* lookup
(3.53 s measured), and the duplicate this entry was actually about cost
**3.31 s on top of it**. Publishing only the 1.85x would describe the fix
without describing the shipped server; publishing only the 1.02x would
describe the memo rather than the fix. The artifact's own words: *not a
performance claim* — a worse number would have been published too.

**4b's own entry had the wrong nodes, and the diff said so.** Three
served nodes are repaired, but not the three BACKLOG listed.
`leanworkbook.skel.lean_workbook_50397` **cannot** be repaired by a
parser change — its `inf` is frozen into the committed
`anonymized_template` by the seed script and its `canonical_ascii` does
not tokenize — so it is filed open as a seed regeneration, and
`goedelpset.skel.goedel_pset_789185` took its place. Decimals stay
`float`: `Fraction` was tried first and the served diff **refused it**,
because 199 statements lost their `in words` line
(`numeral_words.number_to_words` rejects a `Fraction` as "not a number").
So `float("0.1")` is still not one tenth, filed and not fixed.

**4c's bound moved after review, and the artifact records the corrected
claim rather than replacing the old one.** v1 bounded the `^` node and
asserted by construction that 4,300 was the only value at which
*accepted* and *renderable* are the same set. The review escaped it in
one line — `(10 ^ 4000) * (10 ^ 4000)`, two admissible powers multiplied,
nothing exceeding a per-node bound, and the **print** raising the same
uncaught `ValueError` the fix existed to abolish. The check now sits at
the result-formatting boundary (`Evaluation.formatted`,
`Verification._fmt`), so the set-equality holds **because of where the
check sits, not because of the number's arithmetic**, and the file says
so. The per-node check is kept and is not redundant: it refuses
`2^200000` before the power is built. Both sides were executed in child
interpreters rooted at their own git worktrees, each reporting the digest
of the `evaluate.py` it loaded, and the writer refuses to record a
comparison whose two sides loaded the same file. One divergence
disclosed: `(100+1)^1000` at 2,005 digits is still served.

**4d's second half is owed.** The absent/absent diff is committed and
correct, but the artifact was written at batch time and still reads
`armed: false`; the registered run landed afterwards and the surface is
armed at HEAD. The **then-present** half of the diff §4d owes was never
produced. The present side of v0.20 is witnessed by a live arming read
and by `tests/test_answers.py`'s consistency assertion, not by a
committed before/after artifact. Filed in BACKLOG as owed before the tag.

---

# The v0.21 design course — three series, one object, and an incumbent adjudicated

**Run 2026-08-25**, receipt `reports/design-direction-v0.21.json`, brief
on file at `reports/design-direction-v0.21-brief.txt` and hash-verified.
Third consecutive strict invocation of the course gate.

**Isolation, inherited unchanged from the v0.20 receipt.** Headless
`claude -p` with cwd an empty non-git directory outside the repository
and no project name in the path, under `strict-mcp-config` plus a
disallowed-tools denylist over every file, shell, network, agent and
skill tool. Session ids and per-round prompt hashes are committed.

**Cost and shape.** Three isolated series, three rounds each — **nine
rounds, fifteen round-one directions, $2.4076** (series 1 $0.8768,
series 2 $0.7674, series 3 $0.7634).

**One self-check worth keeping.** `round_prompt_sha256.series_1.r1`
**equals** `brief_sha256_canonical_lf` by construction, because round one
of series one *is* the brief. The receipt says so in its own note: *"the
equality is the checkable form of that sentence."* Exclusion was layered
and hashed into the prompts — series 2's round one excluded series 1's
round-one territory (five lines), series 3 excluded both (ten lines) —
and the incumbent was withheld from every round one and disclosed at each
round two.

## The funnel

| series | lead | runner-up | folds |
|---|---|---|---|
| 1 — claim machinery | **WITNESS** | TRANSPLANT | FORK -> two probe artifacts *for the incumbent* (P1 finite bound, P2 separator expressibility); SPLICE -> WITNESS's commit lane |
| 2 — relationships over time | **LEDGER** | RATCHET | RECALL -> the parked withdrawal lane, donating its exactness clause; HANDSHAKE -> RATCHET; LESSON -> GRAFT |
| 3 — the library itself | ATLAS | DEMAND | TWINS -> ATLAS's probe-gated class; EXHIBIT declined in writing by its own series |

**Selection: `docs/DESIGN-session-ledger.md`** — the session as a
first-class object, a committed replayable per-turn journal whose answers
cite the assumptions they consumed.

**The incumbent was adjudicated explicitly: ADOPTED.** ROADMAP-v0.20 §5
required it in writing — *silence is not a disposition* — and the
evidence is in the receipt rather than in a preference. Series 1 folded
its prose-ambiguity direction into **two probe artifacts for the
incumbent**, and series 2's round-one text named the incumbent's gap
before the incumbent was disclosed to it:

> A conditional answer's condition lives in the person's head, not in any
> artifact; there is no object called the session, so nothing about
> continuity can go red.

The convergence — an isolated advisor naming the same gap a withheld
maintainer-seeded document names — is what the adjudication rests on.

**Adopted second: WITNESS**, to the next roadmap as item 2, with its
preregistration draft recorded **in the receipt** rather than invented at
rotation time. It is the conformance void's claim-kind successor:
checker-signed per-statement agreement lemmas over quantified linear
arithmetic, against a manifest of 60 sealed names plus **10
out-of-fragment decoys**. Three clauses in that draft are worth naming
because they are this cycle's lesson turned into gate text — **B4**
requires a self-comparison obligation to return `rejected_trivial` and
*one discharge voids the instrument*; **B3** voids at 50/50 (too good is a
failure); and the voiding sentence forbids a clean sweep outright.

**Series 3's lead parked itself.** ATLAS is honest that it *"makes zero
statements reachable"*, and the governance record counsels against an
instrument-shaped headline. The counsel held, which is the second cycle
running that it has.

## The design's first draft failed its adversarial review

Recorded because the discipline this repository applies to measurements
applies to the orchestrator that plans them.

The first draft claimed **no committed object for continuity existed** —
in a repository holding `experiments/harness_session.json` (a recorded
end-to-end session, v0.10 item 5), `scripts/conversation.py:335-438` (a
durable session with a **keyed-MAC-per-binding** ledger, a monotone
anti-rollback counter and ~40 tests), and a v0.10 adjudication (`P5`)
that byte-exact session re-run had been registered once and came back
**MISSED IN KIND** — *a session that mutates the corpus cannot re-run
byte-identically, because the second run meets a different world.*

The committed version stands on those precedents by name. Replay is P5's
**corrected** guarantee, *re-verifying the record*, scoped to
non-mutating turns only (frozen in P3 before any seal). Integrity reuses
the committed `session_keys` MAC ring the first draft had unknowingly
argued against. The corpus seal steals `throughput_tasks.json`'s
hash-derived A/B half device verbatim, so the citer cannot author its own
denominator and **half B's first execution is the registered run**.
Citations are read-derived from a resolver read barrier and
independently corroborated (B12), and a registered arm-blind 20-turn hand
audit (B13, floor 16/20) decides whether the one unpriced risk —
cited-but-inert assumptions — ships **named** or **measured**.

The real gap, stated correctly in the committed version, is narrower than
the first draft's: not *"no session object exists"* but **no per-turn
journal of a served conversation with a digest chain over served answers
and per-answer citations of the assumptions each answer consumed**.
`scripts/supposition.py:96-107` builds a fresh executor per typed line and
discards the state; the served supposition receipt is one key,
`{"derivation": "session"}`.

# The session ledger: slice 1's prerequisites and its four runs (2026-08-26)

DESIGN-session-ledger slice 1, preregistered in
`experiments/session_ledger_prereg.json` — B1–B13 and R1 frozen verbatim
from the design, with a meetability argument on every floor per
ROADMAP-v0.21 §4.0(3). **Four runs on one sealed corpus. R1 HOLDS on
run 4.** Every run artifact is committed and none is edited after the fact.

> **Corrected in place 2026-08-26 at the v0.21 rotation.** This heading and
> the paragraph above it read *"three runs"* and *"R1 HOLDS on run 3"* while
> the table below already carried a fourth row and the sections beneath it
> already described run 4. Run 4 — the second supplementary run, registered
> by prereg amendments 5 and 6 after independent review — is the
> **registered run of record**: it adds B8's two missing tamper shapes and
> repairs B2's could-not-go-red verdict. Corrected in the heading rather
> than by a note beneath it, on the v0.20 doctrine that a false count in a
> heading is read by everyone and a note beneath it is read by nobody;
> removing this blockquote and restoring the two phrases returns the file
> byte for byte. Three further phrases in this section still say "three
> runs" or name run 3, and each carries its own dated correction where it
> stands.

## The three new prerequisite artifacts

| artifact | what it is | the number |
|---|---|---|
| `experiments/session_p1_command_bound.json` | P1 — admitted commands per template class of `LINE_GRAMMAR` | **5 closed classes admit 34,863; 9 classes are open; 1 is environment-gated** |
| `experiments/session_p2_prompt_seal.json` + `experiments/session_p2_separator_probe.json` | P2 — separator expressibility over ten hand-sealed ambiguous prompts | **9 of 10 separate (8 of 10 at the act level)** |
| `experiments/session_corpus_seal.json` (+ `..._pre_repair.json`) | P3 — the sealed corpus and its A/B split | **60 sessions, 410 turns, 130 binding-dependent; half B: 25 / 171 / 58** |

## P1's finding: the registered grammar is NOT finite

Series 1's FORK folded into the promise that *"the grammar is finite, so
enumeration cost stops being an argument and becomes a number"*
(ROADMAP-v0.21 §1.1). **Half of that is true and the artifact says which
half.** Five classes are closed by a committed vocabulary — the empty line
(1), `narrow` (32,253 = 29 corpora + 37 disciplines + 17,356 resolver words
+ 14,830 statement ids + `cancel`), `twin` (**2,537** ids across 2,015
groups), `reachable` (8 manifest pairs), and `retract`, whose 64-command
ceiling is the turn cap and is the **only session-scoped vocabulary in the
grammar**.

> **Corrected 2026-08-26, after independent review.** `twin` first read
> **12,589** and the closed total first read **44,915**. The walker matched
> any `members` list of STRINGS; real twin groups carry members as lists of
> DICTS, so it found the two *diagnostic* lists —
> `archetype_label_drift` and `skeletons_with_split_archetypes` — instead of
> the five group lists, counted 12,589 ids of which **10,111 route to
> `exhausted`**, and missed 59 real members. Two errors in one number, and
> it inflated the closed total by 10,052. The reader now names the five
> group fields and **raises** on a member shape it does not understand,
> because the defect was a walker that quietly accepted one. Every green
> test around it stayed green while the number was wrong, so
> `tests/test_session_prereqs.py` gained a **number-level** check: it routes
> a sample of the counted ids through `harness._route_twin` and requires
> them admitted, requires real members to be counted, and requires the ids
> the old walker over-counted to route `exhausted` and be absent.
Nine classes admit countably infinite languages, and they are exactly where
plain prose lands: the resolver row and the complement row.

**So the number enumeration buys is the ANSWERING vocabulary, not the
admitted language.** `owns` can be asked 38,759 distinct queries, because
that is how many compound subterm skeletons committed statements host with
every slot in class V — 99 more carry a parameter-class slot and are
unreachable from any typed query. The resolver can bind one of 14,830
statements however much prose it accepts. The dispatcher's is **0**: it
abstains by construction, not merely rarely. An enumerating proposer has a
finite target only because the committed material is finite, never because
the grammar is. **Slice 2 inherits that correction.**

Three things the builder refused to do, each recorded in the artifact: sum
the open classes into a total (a number that absorbs an infinite class is
not a bound, so `open_total` is `null` with its reason); count row 10's
closed half (its vocabulary IS the working tree, which every commit changes
including the one carrying the artifact); and add the answering
vocabularies, which overlap.

## P2's finding: it did NOT decide the question it was asked to

§6 P2's decision rule is the design's own: *"If no separator exists for
most, the clarifying-question arm has nothing to ask and the
conditional-answer arm wins by measurement."* A separator exists for **9 of
10**, so the stop condition is not met, the clarifying-question arm is
expressible, and **DESIGN-plain-input's conditional-versus-clarify question
stays open for slice 2 to settle on other grounds.** §13 routes P2's answer
to DISCOVERIES only *"if it decides the question"*; it did not, so
DISCOVERIES gets nothing from P2.

And the separation is cheap, which the artifact says in its own answer: a
reading IS an admitted command, so serving it is already the distinguishing
evaluation. **Expressibility is not answerability** — whether a person could
ANSWER the clarifying question a separator licenses is not measured here.

Two collapses are worth keeping. **p02 collapsed completely**: the offline
boot forces `retrieve.wordnet` OFF, so the dictionary reading and the corpus
reading serve identical bytes. The reading is kept and marked
`row_served_on_this_boot: false` rather than dropped, because a seal that
avoided the gated row would be a seal chosen to read well. **p03's two
`twin` readings collapsed**: de Morgan in the logic corpus and in the
set-theory corpus land in the same twin group, so those two readings are one
answer.

### The live defect P2 found on the served surface

Handed the raw prose, today's system **silently bound 2 of 10 prompts** —
p04 (*"cosine of a double angle"*) and p10 (*"the quadratic formula with
a=1 b=-3 c=2"*) — to one reading, status `found`, **without saying it had
chosen**. Eight exhausted or waited, honestly. Those two are a
served-surface honesty defect on the resolver row, not a hypothetical: the
person is handed an answer to a question they did not unambiguously ask,
with nothing in the receipt saying a choice was made. **Filed in BACKLOG
with both prompt ids as the repair's fixtures.** It is slice-2 territory —
the supposition machinery is the intended repair — and it is filed, not
fixed, in this commission.

## The three runs, and why there are three

| | B10 | baseline | B6 | B8 arms | R1 |
|---|---|---|---|---|---|
| run 1 `session_ledger_run.json` | **RED**, 10/260 | RED (broken comparator) | 21 cases vs floor 30 | 2 | **FAILS** |
| run 2 `session_ledger_run2.json` | **RED**, the same 10 | GREEN, 0/58 | 42 cases | 2 | **FAILS** |
| run 3 `session_ledger_run3.json` | **GREEN**, 0/260 | GREEN, 0/58 | 42 cases | 2 | **HOLDS** |
| run 4 `session_ledger_run4.json` | **GREEN**, 0/260 | GREEN, 0/58 | 42 cases | **4** | **HOLDS** |

**Run 1** was half B's first execution. B10 read red on ten uncited turns,
all the line `retract a999`: the refusal for an id the session does not hold
rendered one way with a ledger attached and another without, which is the
ledger's *existence* reaching the bytes of an answer that consumed no
assumption. §11's stop condition applied and the slice stopped before
serving.

**Run 2** was a supplementary run under §4.0(1)'s instrument-gap half,
registered by prereg amendment 2 and dated before it. Reading run 1 had
exposed three defects in the *runner*: the capability-blind baseline
compared the stateless replay against the **recorded** digest instead of
against the stateless replay of the unmutated journal, so it measured
statelessness rather than mutation-response and would have reported the same
58 with a no-op mutation; B6's generator took at most one case per half-B
session against 25 sessions, giving it a **ceiling of 25 below its own floor
of 30** — §4.0(3)'s unmeetable-floor defect appearing inside the instrument;
and every zero-flip verdict checked its numerator and never its denominator,
which is this cycle's recurring catch, found inside the run meant to be
watching for it. All three repaired. B10 read red again, as a reading
should.

**Run 3** is the repair run, registered by prereg amendment 3. The
maintainer adjudicated B10's red a **construction defect in the object**
rather than an unfavourable control reading — the §8 controls all held, so
there was no voided control for the no-chase rule to protect — and the
governing precedent is the suite gate itself: red, fix the defect, fresh run
at the fixed tree, every receipt retained. Two candidate fixes were written
down before either was coded, and **(a) was chosen**: §3 fixes a citation as
a read barrier on `normal_form` access and the unknown-id arm reads the id
index, so **(b) — have the refusal cite what it read — would have widened
the citation contract mid-cycle**, and a citation would no longer have meant
the answer consumed a premise.

**Run 4** is a second supplementary run, registered by prereg amendments 5
and 6 after independent review of the merge candidate. It repairs two more
instrument defects and adds two tamper shapes:

- **B8 ran one shape twice.** Rewrite a turn, with and without repairing the
  chain — and *both* leave the original MACs in place, so both are caught by
  a signature that no longer matches. The obvious forgery, an adversary who
  holds the file and **re-signs it under their own ring**, was never run;
  when the reviewer ran it the scorer **crashed** out of
  `session_keys.derive` with `KeyRingRefusal` rather than scoring. A control
  that dies on a case has not passed that case. A refusal to verify is now a
  detection — which is the house grammar, not a convenience:
  `RefusalReason` names `unknown-key-id` and `revoked-key-id` beside
  `signature-mismatch`, and `conversation.restore` already refuses on all
  three. Two arms added: **foreign-ring re-sign** (chain and signatures
  interleaved in one forward pass, so the forgery is internally *perfect* —
  20/20 of them are chain-consistent and all 20 are caught) and **blanked
  MAC** (the laziest forgery, needing no key at all, testing that an absent
  signature is refused rather than treated as vacuously fine). Both 20/20 by
  keyed MAC.
- **B2's verdict watched the wrong thing, and this is the cycle's recurring
  catch a third time.** Mid-review a citation edit to `harness.py` moved the
  `rendering_module_digests` pin, every replay refused `stale-environment` —
  correctly, B3 exists to make that happen — and **B2 reported GREEN having
  reproduced 0 of 410 turns**, because its verdict counted per-turn
  divergences and a refusal produces none. "Every turn the seal records"
  means every turn, and zero is not every. B2 is now green only when
  `turns_reproduced == denominator` and no session refused. No committed
  verdict moves: runs 1–3 each replayed 410/410 with no refusals, so B2 reads
  the same under either rule. What changed is that the clause can now go red
  for the reason it could not before.

And one thing the review's own fixes discovered about the instrument's
discipline: **the recorder cannot be edited at all.** A low-priority request
to refresh stale line citations touched `scripts/session_recorder.py`, which
the recording protocol pins by digest — and `record_session_corpus.py`
refused to record. The guard was right; there is no cosmetic edit to a
pinned module, only an edit. A second attempt to add a note *inside* the
module explaining that it is unpinnable was reverted for the same reason it
was needed. Both recorder modules keep their stale citations on purpose, and
the sign on that wall is prereg amendment 6.

### The sweep, and the limit it published

Before re-running, an AST walk over every `_route_*` function collected
reads of session-mutable `CoreSession` fields.

> **Corrected 2026-08-26 (prereg amendment 5).** That sweep — and the
> sentence it produced, *"exactly two routes may read the ledger"* — was
> **false**. It walked only functions whose own name began with `_route`,
> and only `getattr`, so it could not see `_route_evaluate`, which reads the
> ledger through the helper `_live_bindings` one call away. **Three** routes
> read it. No verdict moves: that path fires the read barrier, so it has no
> B10 exposure. What moved is the confidence a reader may place in a sweep
> that missed a call hop once. It now follows call hops and counts plain
> attribute access — what its own prose had described all along — and the
> reviewer's bypass (`_route_hypothetical` reaching the ledger through a
> helper) is a fixture that must go red.

Four hits, all adjudicated in
amendment 3: `_route_retract` (the defect, repaired); `_route_suppose`'s
`assumption_budget` refusal (already disarmed by construction — the protocol
caps live assumptions at 8, so a recorded session never declares a ninth);
`_route_dispatch`'s `session_id` read (**checked and clean**, verified by
serving one line into two sessions with different ids and comparing); and
the resolver ASK subloop, which is **pre-existing session state, not ledger
state, and is NOT repaired**. A `narrow` or `cancel` line renders
differently depending on whether a candidate set is pending — exactly what
§12 suspends for this cycle. No recorded session contains such a turn, so
**B10's denominator never meets one**, and B10's green covers the ledger's
state and not the resolver ASK's. That is a real limit on what B10 proves,
published rather than left to be discovered.

### The repair delta, and a registered expectation that missed

Amendment 3 registered, before the re-recording, that **exactly ten turn
digests would move**. **Zero did**, and the miss is the interesting part: a
recorded session always has a ledger attached, so `retract a999` always took
the unknown-id arm and always rendered the string fix (a) chose to *keep*.
What moved was the **stateless side** of B10's comparison, which is in no
journal. The corpus was recorded again anyway, and had to be: `harness.py`
is in `RENDERING_MODULES`, so `rendering_module_digests` moved on all 60
headers, and a journal carrying the old pin would be refused
`stale-environment` by B3's own machinery on every replay. The pre-repair
seal is retained at `experiments/session_corpus_seal_pre_repair.json`; the
counts, sessions, floors and A/B split are unchanged and checked.

## Run 3's readout in full — and where run 4 differs

> **Dated 2026-08-26.** The table below is run 3's, left as it read. **Run 4
> is the registered run**, and it differs in exactly three cells, none of
> which moves a verdict: **B2** reads 410/410 in **29.9 s** rather than 19.4 s
> (wall-clock) *and is scored under the repaired rule — green only when
> `turns_reproduced == denominator` and no session refused*; **B8** runs
> **four** arms at 20/20 rather than two; and the voiding-sentence row reads
> *"in any of the four runs"*. Everything else is identical, which is what a
> re-score of a reading should look like.

| clause | verdict | evidence |
|---|---|---|
| B1 cl.2 | GREEN | 120 sealed files, 0 edits |
| B1 cl.1 | **MISSED** | the replayer was committed before the seal; both git hashes published. B1's order guards against a replayer fitted to a frozen corpus; the order taken gives that in a *stronger* form while giving up the mirror guard — that a corpus not be authored to suit an existing replayer. **The corpus was authored after the replayer, by the same hand.** Not reinterpreted by a green run, and R1-exempt by the prereg's own text |
| B2 | GREEN | 410/410 turns, 19.4 s against a 30-minute budget |
| B3 | GREEN | 300 perturbations — every pin field on every journal, no sampling |
| B4 | GREEN | 58/58 binding-dependent turns responded; **30 by typed conflict refusal** |
| B5 | GREEN | 60 sham assumptions, 0 flips, denominator met |
| B6 | GREEN | 42 cases against a floor of 30, 0 flips, denominator met |
| B7 | GREEN | 70 refusal turns, every one receipted with an explicit citation list |
| B8 | GREEN | 20/20 against a chain-repairing adversary; all 20 caught by the keyed MAC **and** all 20 by the out-of-band seal. The unrepaired arm also caught 20 and is reported as not a substitute |
| B9 | **NEVER** | slice 2 does not exist; its absence is recorded, not inferred |
| B10 | GREEN | 0 misses of the same 260 uncited turns run 1 asked about |
| B11 | GREEN | `check_regeneration` exit 0; the seal's digests revalidate |
| B12 | GREEN | 410 turns, 0 uncorroborated citations |
| B13 | 20/20 | floor 16 |
| baseline | GREEN | 58 B4 cases, **0 responses** — §8's *"cannot respond, by construction, not by hope"* |
| voiding sentence | **DID NOT FIRE** | no B5 or B6 flip, in any of the three runs |
| **R1** | **HOLDS** | all seven clauses |

**B13 is 20/20 and the artifact says why that is weak.** All twenty drawn
cases are the same shape — an arithmetic line whose free names are bound
entirely by the cited assumption — because that is what the corpus contains,
and a corpus of one shape is the condition under which B13 has the **least**
power to find what it exists to find. 20/20 does not *measure* §11's
cited-but-inert residual; it fails to find it where it was unlikely to
occur. **The residual ships NAMED, not measured.** The auditor is the
implementer, and the marks file says so before it says anything else: a
seeded blind draw does not make a self-audit independent, it makes it
unsteerable turn by turn, which is less.

## What is served, and where it lives

§9's sentence exactly, and nothing more: **recorded sessions replay, and
conditional answers name the assumptions they consumed.**

**No surface was invented.** DESIGN-session-ledger names no capability-sheet
row, no route and no status for slice 1 — the sheet's registered-run rows
exist for realization, conformance and the foreign voice because *those*
designs asked for them. This claim lives in `session_ledger_run4.json` — the
registered run; `run3.json` is retained as it read and `run.json`/`run2.json`
with it — and in `tests/test_session_ledger.py`, and §13 routes the numbers
here. The one
surface that did change is the `retract <assumption-id>` grammar row the
Assumption status alphabet required, and on the chat skin it always refuses:
¶DEV-1 replays every request into a fresh session and attaches no assumption
set.

**§12's suspension ends by this gate's own verdict.** State is a shipped
property of the harness session, and B10 is the fence that makes the answer
honest — with its scope the ledger's state and not the resolver ASK's.

**Not claimed:** correctness (sessions are *reproducible* — a wrong answer
replays as faithfully as a right one), cross-session or cross-person memory,
portability beyond this workstation, and any stranger-usability claim. P3's
sessions are maintainer-authored, which is precisely what makes the floor
meetable by construction — and the prereg puts that non-claim beside the
meetability argument rather than at the end of a list.

## NOTES: five claims in this slice's commit messages are wrong (2026-08-26)

Commit messages are immutable, so the corrections live here. All five were
found by independent review of the merge candidate, and each is recorded
with the commit that carries it so a reader following the history knows
which sentences not to trust.

> **Corrected in place 2026-08-26.** This heading and the sentence above
> it both read **four** while the table below listed **five** rows, and
> the section's own closing paragraph says *"three of the five"*. The
> count was typed rather than read — which is the exact defect the
> section exists to catalogue, committed inside the catalogue. Corrected
> in place rather than by a note beneath, because a false count in a
> heading is read by everyone and a note beneath it is read by nobody;
> removing this blockquote restores the file byte for byte.

| commit | the claim as written | the correction |
|---|---|---|
| `6c2feac` [P1-V21] | *"`twin` (12,589 ledger members)"* | **2,537** ids across 2,015 groups. The walker matched two diagnostic lists rather than the five group lists; 10,111 of the 12,589 route to `exhausted` and 59 real members were missed. Corrected in `fe56aeb`, which repeats the wrong number in the course of correcting it — correctly, since it is quoting what it repairs. |
| `9a9cb45` [LEDGER-V21] | *"5 closed classes now admit 44,915 commands"* | **34,863**, for the same reason. |
| `62d701e` [P2-V21] | *"19 of 25 readings routed where the seal said"* | **21 of 25**. Two readings — `p05.evaluate` and `p06.spend` — had their fall-through PREDICTED IN WRITING by the seal's own prose, and `p06`'s prediction is the very ambiguity the prompt was sealed to exhibit. Counting a reading the seal got right as one that surprised it measured the seal's field layout rather than its foresight. The prediction is now a machine-readable field (seal amendment 3) and the probe publishes `readings_that_surprised_the_seal: 4` beside it. |
| `204aa4c` [PREREG-V21], `ca27558` [REPAIR-V21] | *"exactly two `_route_*` functions may read the assumption ledger"* | **three routes read it.** `_route_evaluate` reaches it through the helper `_live_bindings`, one call away, and the sweep that backed the claim walked only functions whose own name began with `_route`, and only `getattr`. No verdict moves — that path fires the read barrier, so it has no B10 exposure — but the sentence was false. Corrected in prereg amendment 5; the sweep now follows call hops and counts plain attribute access, with the reviewer's bypass as a fixture. |
| four commits | *"test_session_prereqs (24)"* | the suite had **22** tests when those messages were written (23 now, after C2's number-level twin check). Off by two, four times, because the number was typed rather than read. |

The pattern behind three of the five rows is one thing: **a number or a set
was asserted in prose beside code that could have produced it.** P1's twin
count, P2's routed-as-sealed count and the sweep's route count were all
derivable, and all three were derived wrongly or not at all. Where a
sentence in this cycle now carries a number, the number is assembled from
the data — P1's finding, P2's answer, the seal's delta — and that habit
started because of misses like these rather than in spite of them.

# Early v0.24 design course -- protocol uptake, no empirical result (2026-08-28)

This is a design-process record, not an experiment result. The triggering live
observation was the first ordinary turn through the new Codex-compatible skin:
`hello` reached the ungrounded-proposition refusal path. The course asked what
boundary should move; it did not score that anecdote as a population.

Receipt: `reports/design-direction-v0.24.json`; dialect-free brief:
`reports/design-direction-v0.24-brief.txt`. Three isolated Claude Opus 5
contexts ran three rounds each from an empty non-git directory under the full
tool denylist: **nine rounds, fifteen round-one directions, $2.797487**.

| series | final lead | runner-up | pressure-test correction |
|---|---|---|---|
| external evidence | **DEPUTY, transport tier** | SIEVE | maintainer-authored Python proves transport only; shell, hostile code, and composition were refused |
| person/system relationship | **DUTY repaired to protocol uptake** | BLAST RADIUS | dispatcher events alone were vacuous; context position plus corpus witnesses replaced keyword and internal-event triggers |
| cross-artifact meaning | **SHADOW** | WARRANT | abstraction must run without the concrete evaluator and score mainly where that evaluator declines |

Repository-aware selection:
[DESIGN-protocol-uptake](../docs/DESIGN-protocol-uptake.md). It is design-only,
not scheduled, and displaces no v0.24 incumbent. DEPUTY contributes only the
transport-versus-composition and Python-versus-shell separations; SHADOW
contributes only the rule that unresolved alternatives remain explicit. There
is no protocol score, prompt-tool result, execution result, or abstraction
result yet.
# G-P0 -- recast-yield census, no elaboration (2026-08-29)

Construction prerequisite, not a guest-axiom result. Drawing rule committed
first (xperiments/guest_axiom_draw_rule.json, commit ancestor of this
artifact). The draw recast all 30 sealed maintainer questions by exact
membership in the voice covered set (measure_foreign_voice.covered_rows,
2,313). Counts from xperiments/guest_hypotheses.json:

- 9 exhaust-prior questions: nameless_probe by authorship
- 21 non-exhaust: 0 unique covered-set ids in the sealed why (named ids are
  register-blocked or never oracle-accepted)
- landed_in_covered_set: 0
- maintainer_correction: 0, correction_arm BLOCKED_NO_LOG (CROSSING log
  absent; not invented)

B3's restricted population is 0, below the >=15 floor, so the recorded-question
arm is this census rather than a 40% elaboration rate. No guest session ran.

# R-NF -- 0/220 rendered-answer digest regressions (2026-08-29)

Rider census, not a capability. Registration commit 7573a6b; result artifact
experiments/no_flip_census.json written once from that clean tip.

- Population: 60 journals, 410 turns, 220 answering (160 solved + 60 found),
  190 excluded and served for session state only
- Outcome: 220 DIGEST_MATCH, 0 DIGEST_MISMATCH, 0 ANSWER_LOST
- Controls: exact plants 2/2, shape-only 0/2, always-changed 2/2 and 220/220
  false positives on identical self-pairs
- Disclosures: live pins that moved are rendering_module_digests and
  capability_sheet_digest; MACs unverified; SHA-256 match is not
  collision-free proof
- B7 sentence: 0/220 rendered-answer digest regressions in this recorded
  window. Zero is not a proof that answers cannot regress.

# v0.23 cycle close -- three construction findings, no inbound implication (2026-08-29)

GUEST AXIOM did not serve an implication. B3's licensed alternative fired at
G-P0: recast yield 0/21 into the 2,313, person-wrong BLOCKED_NO_LOG, no
sessions. ECHO STOP_BEFORE_PILOT (native 8584, second 2313, overlap 0; 0/50
and 0/500 rendered). R-NF 0/220 digest regressions with hostile controls.
HANDBACK parked for v0.24. Protocol uptake remains the reviewed v0.24
incumbent. Session-level GUEST AXIOM gates did not run and are not claimed.

## Scaling questions, 2026-12-19

See [predictions](scale_predictions.md), [method and interpretation](../docs/SCALING-QUESTIONS.md)
and the three reports in chronological order. Predictions were recorded in the
working tree. The original two reports are historical outputs. The current
runner regenerates the third report. The question authors were AI agents.

- **S1 met numerically, task vacuous.** A post-hoc deterministic rule
  solved all 3,086 mixed and 4,387 triple inputs. It pairs mentions in
  order after identifying the target by position relative to the condition
  and the excluded operand by its cue. The first raw pointer scored
  3,085 / 3,083 / 3,086 on mixed and 1,410 / 3,451 / 2,974 on triples.
  **S5 met post hoc** after constraining the pairing, 4,387 each. See
  [first run](results/scale_first_run.json). Review found 171 of 7,316
  training inputs with a bare rejected noun incorrectly consuming a verb.
  The corrected generator distinguishes the two and checks every link.
- **S2 missed.** 8 / 9 / 8 of 20 correct, four declines each on unknown
  words. Seed 23 produced two wrong answers involving shared changes.
  This set became development data. **S6 missed** on the next independently
  authored set. The corrected reader got 20 / 19 / 17 on development and
  0 / 0 / 0 on the new paraphrases. All four negative questions in each
  were stopped by vocabulary. See [strict run](results/scale_reading.json).
- **S3 met by construction.** All 24 rows in each set retained identical
  outcomes under external renaming, including refusals. **S4 met** for
  reciprocal scales and the rejected area-to-volume comparison in
  `tests/test_scale_chat.py` and `tests/test_scale_laws.py`.
- **S7 met, no advantage in total correct readings.** The [dialogue
  run](results/scale_dialogue.json) used 21,654 distinct training inputs.
  On the third set, all seeds gave 18/20 correct direct answers, no
  correct additional offers, one wrong offer and one miss. Four negatives
  received no answers or offers. The local rule gave 16 direct plus two
  correct offers. Nine answerable inputs overlapped after masking. On
  the second set the new fallback offered 14 / 14 / 15 correct readings,
  with no direct answers. On the development set it offered readings on
  two negatives per seed. An offered interpretation requires confirmation
  and counts separately. No human or open-domain success rate follows.

## Freer wording and corrections, 2026-12-19

See [predictions and digests](natural_predictions.md) and the
[conversation guide](../docs/NATURAL-QUESTIONS.md). All questions were
AI-authored. Each policy got one turn with the same lexicon, cue
extraction, formula library and applicability checks. The learned core
has 19,569 parameters. The best control by direct correct count, then
fewest wrong, was the independent symbolic rule overall in each round.

- **N1–3 missed.** [A and B](results/natural_first.json), 64 answerable
  and 16 unclear. Correct / wrong including answers to unclear prompts
  were 23 / 10 for the rules and 20 / 14, 19 / 13, 21 / 14 for seeds
  11, 23, 47. Only seed 47 gained A29, only 23 gained A30.
  No consistent advantage. After inspection these became practice data.
- **N5 partly met.** [C](results/natural_transfer.json), 32 answerable
  and 8 unclear. The revised readers had 15 correct, 7 wrong, 10 misses
  for the rules versus 13 / 5 / 14, 13 / 5 / 14, 12 / 4 / 16. Each
  declined all eight unclear questions. Seven stopped before assignment.
  On previously unseen masked scope questions the rules got 5/10 and
  each seed got 3/10. Of eight matched scope pairs, the rules got both
  members right on three and each model on two. The oracle executed all
  32 expected plans. It checks executability given the intended reading.
- **N6 missed.** Requiring agreement left 5, 5, 4 direct errors.
  One reader alone offered an answer on 4, 4, 6 items respectively.
  These would cost an extra turn. Both readers could share a mistake
  even when their input assignments matched. A warm serial CPU timing
  on C gave median / p95 of 0.254 / 0.369 ms for the rules and
  0.823 / 1.427 ms for seed 11. One local run, two Torch threads,
  three timed passes following one warm-up. Includes scanning, binding
  and calculation or early exit. Excludes startup, UI, speech and any
  additional reader.
- **N4 met in integration tests.** After inspecting C, changes to the
  shared reader brought the rules to 25 correct and zero wrong on C.
  The seed 11 chat completed 10/12 development dialogues on its first
  run and 12/12 after edits. These are regression checks only.
  The separate optional local assistant initially misread two of three
  examples. Restricting it to externally extracted factors gave one
  correct proposal and two declines on replay. The helper always needs
  confirmation. The independent [Lean check](scale_proof/README.md)
  passed both positive-rational ratio contracts and rejected the swapped
  factors and stricter precondition. It covers no language behavior.

## Retractions and corrections after v0.26

**Retrospective.** Run `python experiments/compare_natural.py --show`
from the repository root. Among 96 definite questions from A, B and C,
no item was solved by every training seed and missed by the symbolic
policy. Five went the other way (A28, B07, B10, C21, C22). The
[checkpoint replay](../docs/CHECKPOINTS-v0.26.0.md) verifies that the
two isolated wins came from identical masked inputs. The revised live
chat separately fixes an error in retaining an explicitly named
multiplier after “only”. No new comparison data came from the fix.

**Delayed correction pilot.** The [predictions](delayed_predictions.md)
covered 12 definite room exceptions and six unclear turns from one
independent AI writer. The initial plan, delay and condition were
supplied. The [results](results/delayed_first.json) and
[all policies and examples](../docs/DELAYED-CORRECTIONS.md) retain
every turn. The prediction that the dedicated rules would beat the
positional controls failed. The rules got 3 correct with 1 wrong
offer. First room got 6 with 8 wrong, last room 7 with 7 wrong.
The transferred symbolic policy got 5 with 2 wrong. The tiny reader
got 6, 5 and 5 with 0, 0 and 1 wrong. Neither transferred policy saw
more than eight definite questions. The prediction of no learned win
over the strongest control by correct count held. A constrained local
Qwen 4B gave 6 correct and 12 wrong, including all six unclear turns.
The response validator changed later and the original wire responses
were not retained. There is no end-to-end timing or speech result.

The [virtual guard](delayed_contract.md) matched all 72 expected cells.
All six faulty controls failed, including one that was right on 69
worlds by always abstaining. Only three worlds authorize a proposal.
Receipt examples check the current generation separately. None of this
is a prospective test of the [new design](../docs/DESIGN-corrected-requests.md).

### Lessons and ownership (ADR 0166)

[Registered comparison and replay](../docs/adr/0166-lesson-use.md)
on 192 open histories per profile. No correct number among the 22
assemblies. First and last each got 40 with 120 errors and 32 extra
numbers. The graph got eight. No group passed. Individual readers
could acknowledge an owner before the assignment even when the panel
later abstained. See the [full record](results/lesson_diagnostic.json).

### When reconsideration ties order (ADR 0168)

Both got 140/160 on open lessons with no extra numbers. A separate reviewer accepted 140 explanations. Only eight unresolved histories prompted a request for the right alias. No explained group passed.
[Evidence](../docs/adr/0168-disputed-bindings.md)

### A third of nonempty agreements fail (ADR 0169)

The six-way retrospective ceiling reached 1,037 hits. On the same inputs 429 of 1,299 agreements including singletons were wrong. Reconsidering with no new evidence changed zero.
[Evidence](../docs/adr/0169-historical-agreement.md)

### A useful tie-break and a simpler rival (ADR 0171)

Hard neural name filtering lost 60 correct answers and gained 20. As a tie-break it gained all 20 without loss. Length alone also did so. All arms missed all ten answerable split-quantity questions.
[Evidence](../docs/adr/0171-early-evidence.md)

## Mixed units across statements

[ADR 0172](../docs/adr/0172-split-quantities.md) qualified
[conditional arithmetic and source checks](results/mixed_measurements.json).
On the 12 open histories, blind order got 6 correct, 3 wrong, 1
unscored and one extra, with only five correct source bindings.
Bounded review, direct structural constraints and the neural
tie-break tied at 7/0/3 with zero extras. On 24 independent
histories each missed all 19 determinate questions. All 21
numeric interventions and seven whitespace controls passed on
the seven open hits. The exchange contrast remained wrong.
The unified evaluator reports both sets apart from chat scores.

## Train-only count attachments

[ADR 0173](../docs/adr/0173-attachment.md) trained two linear
scorers per document split. Lexical features recovered 552/577
eligible or 552/592 overall against 500 for majority offset.
Immediate got 438. On 24 opened failures, complete rate links
went from 14 for immediate to 20 for structure and 22 for
lexical or ranked structure. See [the projections](results/attachment_study.json)
and [the frozen weights](attachment_weights.json). No owner or
answer credit.

[Conditional ownership](../docs/adr/0174-ownership-evidence.md)
gave 5/10 and 9/19 on opened examples with both sources
correct, zero extras and no advantage over direct alignment
given identical evidence. The two inquiry panels each got
10/19 with one or two extras. All missed 28/28 answerable new
histories before binding participants. Keep all source traces
in the common runner and vary conversion topology next.

[Quantity paths](../docs/adr/0175-quantity-routes.md) found
a unique correct pre-owner route in 26/28 previously blocked
and 13/30 new answerable examples. Links brought the latter
to 19. Owner review left four strict new answers, five more
numeric hits with incomplete units, no other claims and 23
questions. Bounded review restored three open losses and no
strict new ones. [Replay all three](results/route_study.json).

[Expression comparison](../docs/adr/0177-unit-expressions.md)
on 32 new histories gave no primary answers. The pre-existing
filtered control reached 20 strict of 28 with shared words,
16 with a grammatical boundary check and two with the neural
panel. Its earlier errors block promotion. The [full evidence](results/expression_study.json)
distinguishes projected controls, spoken replies and the
post-hoc term-only check. Three new 273-parameter fits remain
available for independent replay.

### [178. When a list competes with a claim](../docs/adr/0178-mention-claims.md)

The common runner adds 40 independently authored histories to
134 earlier ones. One request and direct evidence both got 12/20
strict answers with six complete reversals, 28 clarifications,
no wrong answers and no extras. Prior and zero requests got zero.
The earlier filter got 16 but still gave three wrong values and
one extra on paired. One request recovered 18 earlier strict
unit cases, lost three older mixed successes and exhausted the
upstream search on all ten deliberate conflicts. The forward
combined process took 554 ms, median 386 microseconds warm.
No promotion. In a separate 562.795 s live reverse replay
through ADR 0177, all 11 saved semantic digests matched.

### [180. Two proposed assignments](../docs/adr/0180-source-pairs.md)

Structure recovered 8/10 previously truncated conflicts. On
32 independent histories, 18 ordered pairs were strict, zero
wrong and 14 unscored. Requiring repeated predicates gave one.
Binary constant controls got 16 each. Four of eight real disputes
were flagged and six resolved changes also triggered questions.
A conditional calculation establishes neither current ownership
nor source authority. Earlier decisions unchanged. Forward
worker median 326 microseconds warm, peak 54.0 MiB. The full
forward live comparison through 0178 separately reproduced
twelve semantic digests in 581.424 seconds.

## Validation and complete WRITE replay

The [paired comparison](../docs/adr/0170-guarded-validation.md)
matched every validator result and the protected 103-test roster.
The validation calls took 171.876 s against 291.833 in separate
fresh processes. Without that extra comparison the module took
680.137 s, including 161.418 in writer validation. See the
[profile](results/validation_trial.json). No gate change.

[Parallel WRITE](../docs/adr/0176-parallel-staging.md) used
two independent clones. All 103 cases, 69 paired validations
and 21 source fallbacks reproduced. Guarded elapsed through
comparison was 408.397 s. Independent caches made 15,319 native
calls. See [both summaries](results/parallel_shadow.json).
Full discovery and publication remain separate.

### [179. Ordinary discovery timing](../docs/adr/0179-discovery-intervals.md)

5,254 identities, 417 matching module digests, 367 ambiguous
intervals under polling. The observed WRITE window spans
9,298.37–9,302.88 seconds under the stated clock assumptions.
The launch-to-download clock was 12,266.004 seconds.
Retain ordinary discovery and both separate execution ledgers.

### A Rust client without chat (ADR 0181)

The lesson and historical workers now use [one library](../docs/adr/0181-shared-kernel.md).
All 63 subsets of six proposals were checked on 1,750 rows.
Four configurations preserve the output set but change multiplicity
on 1,358 rows. Sharing equal fields kept the six source identities.
No default changes. The [inventory](../docs/CONSOLIDATION.md)
records 77 additional Python paths since the release, none added
by this extraction.

### Which report remains live? (ADR 0182)

[The typed control](../docs/adr/0182-report-frontier.md) compared
source order and scope first. Both gave 68 answers, 4 disputes,
88 unknown scopes and 128 cases with neither source live. The
two-node budget resolved 208 versus 220 outcomes. Fixed inputs,
explicit evidence and repeated resumptions isolate scheduling.
This does not regrade the six needless questions from text.

### Is one report authoritative? (ADR 0183)

On [24 unseen record pairs](../docs/adr/0183-source-scope.md)
the three-seed Rust reader got 13 right in both orders. Linear
got 16, shuffled 11, nearest 9 and always asking 8. The two
independent keys agreed on every case. Four previously needless
questions disappeared on an opened panel, but two actual disputes
would get an unjustified answer. No release, ordinary chat change
or external LLM use. Both trials are in `evaluate.py`.

### Scope priorities and the release fixture audit

[The new challenge](../docs/adr/0185-scope-agenda.md) changed
word order or numbers to change the governing report. Both learned
means gave identical scores within every contrast. Out of 24 rows
neural got 7 first and 15 within two, linear 5 and 12. All five
methods got zero of twelve complete contrasts on their first choice.
Source tokens preserved all twelve distinctions. Keep the ranking
experiment separate from typed verification.

[Two release modules](../docs/adr/0184-fixture-costs.md) reproduced
44 passes in 540.760 s through exit. One live analogy baseline case
took 184.884 s. Repeated census processes took 113.819 s.

### Exact retrieval (ADR 0186)

[Five distinct targets](../docs/adr/0186-exact-retrieval.md) accounted
for 40 original queries against 12,777 ordered renderings. Search
time was 126.289 s in Python and 16.224 s computing each distinct
query once. A Rust client queried every row in 58.554 ms median
including launch with pipes. All indices and distances matched.
Compensated summation repaired a two-ulp aggregate drift. Corpus
preparation alone took 58.184 s. No release gate changed.


### Preserving decisions and source evidence (ADRs 0187–0189)

The six [analogy tests](../docs/adr/0187-analogy-module.md)
took 182.388 s with the temporary Rust substitution versus
307.082 s originally. [Bridge consolidation](../docs/adr/0188-qualification-bridges.md)
removed 33 runtime lines. All 14 live digests matched in 597.960 s.
After [lexical extraction](../docs/adr/0189-ordered-evidence.md),
119 worker calls returned 3,770 rows matching all nine affected
diagnostics. Word bags, masked order and literal order distinguished
0, 6 and 12 of 12 contrasts. Interpretation remains unresolved.


### First live shared session (ADR 0190)

[The frozen session](../docs/adr/0190-live-session.md) returned
12 conditional answers on 82 open turns. It deferred all 80 blind
turns, leaving 32 calculations and three clarifications unanswered.
Both withheld controls passed. HTTP and native CLI traces agreed
with the library throughout. The visible CLI used older Python
skills on all 80 fresh turns. No evidence of generalization.


## Ordinary chat and both live POST routes

At [the first freeze](../docs/adr/0190-live-session.md) all
80 fresh turns deferred. The [second freeze](../docs/adr/0191-grounded-followups.md)
kept all twelve opened computations, recovered 4/32 on the old
test and got 0/18 parallel and 0/15 unrestricted new calculations.
It missed both new disputes and withheld on all three negative
controls. [All 244 replies](live_session/followup.json) matched
both HTTP paths including evidence. CLI matched 138 visibly
and 244 before fallback. Earlier Python skills retain the runner
and batch conversions. No win, no new fit and no retirement.


[Quantity evidence](../docs/adr/0192-quantity-references.md) kept
16 earlier numbers, added four opened and three fresh answers,
and got neither fresh dispute. [All 325 turns](live_session/references.json)
matched on both HTTP paths. Only 187 visibly matched on the CLI.
Zero of sixteen fresh unrestricted numbers reached the user.


The [Rust adapter replay](../docs/adr/0193-session-adapters.md)
kept 51 actual CLI histories and 650 HTTP texts and extensions
unchanged. No new language score. The warm renderer took about
30 ms per 325 turns on both implementations. The bridge alone
got slower and memory rose. Shared decisions are the benefit.


[Owner claims](../docs/adr/0194-owner-claims.md) solved the
opened container dispute but produced only three grounded hits
in 43 new numerical targets. A fourth numerical match was stale.
[Source choices](../docs/adr/0195-reporters.md) preserved every
earlier value, repaired that citation and added the immediate
answer. The next [frozen trial](live_session/reporters.json)
gave 5/48 correct, 43 unanswered, 1/9 two-way clarifications and
one complete dialogue. No correct number on 32 freer targets.
The previous prompt gave two hits and no complete conversation.
HTTP matched 116/116 on each path, visible prompt 20/116.
No writes or checkpoint changes. Warm verification reduced
repeat startup but provided no fresh-process guarantee.

## Written amounts in the ordinary reader

[ADR 0196](../docs/adr/0196-written-quantities.md) at `eadb553`
retained all 883 prior direct replies. [Live comparisons](live_session/quantities.json)
gave 8/64 → 32/64 numerical hits on controls. All eight
omitted-unit histories failed. The primary independent histories
yielded 0/44, 0/4 necessary clarifications and one safe
withholding after independent key review. The separate narrower
diagnostic gave 0/16. Rates and requests reworded together
after opening yielded 14/16 in direct Rust. No recovery from
changing digits alone. No wrong number or unsupported write.
Both live HTTP paths matched 302/302, visible CLI 180/302.
The primary independent score misses the prediction. No neural
training, retirement or release-gate change.

## The requested quantity in an exchange

[ADR 0197](../docs/adr/0197-requested-head.md) and
[paired live measurements](live_session/attachment.json).
For 16 opened targets previous, rate only, request only,
both without neural votes and joint scored 0, 0, 2, 14, 14.
Unanimous EWT head selection 16 right and 58 false positives
vs 20 and 198 for the first nominal after a cue. The 486-byte
neural check added no observed live gain. Prior harder 0/44,
fresh 0/28 and 0/2 clarifications. Both HTTP endpoints
matched direct Rust 211/211. Prompt showed native responses
60/211. One unsolicited numerical error via fallback on
both cuts. No unsupported native writes. Preserved 1,043
earlier direct replies. The fresh prediction failed.


## Conditional rates in ordinary chat

[ADR 0198](../docs/adr/0198-rate-premises.md) and
[paired results](live_session/rates.json). At `f3ccdba`
ten erroneous numerical turns in opened prompt controls
were removed and eight proportional answers succeeded.
No observed gain from three frozen neural votes. Direct
library and each HTTP path agreed on all 148 cold turns,
prompt 68 native and 80 legacy. The seventh set remained
0/28 and the independent eighth set was 0/17 with 0/1
genuine clarifications. Both prompts asserted 120 students
on incompatible reports. No Rust writes. Previously
successful Rust answers survived the 1,254-turn replay.


## Implicit units and competing reports

[ADR 0199](../docs/adr/0199-singular-distribution.md)
preserves the [first failure](live_session/distribution.json)
and [amended comparison](live_session/distribution_recheck.json).
`132e834` lost a useful fallback and scored 0/24 fresh.
`6327882` restored that fallback and blocked both 120 students
and 80 apples. Three of 17 and two of 24 opened numbers,
ten additional conditional controls, no gain from neural votes
in the ablation. Fresh 0/21 numerical, 0/5 clarifications.
Both APIs matched Rust 159/159, prompt 31/159 native.
Fallback still says 72 cases on a shipment of 72 bottles.
No native writes. Four of the 1,333-turn replay's histories
changed, all prior native answers retained.


## Which object does a requirement apply to?

[ADR 0200](../docs/adr/0200-argument-links.md) and the
[paired runs](live_session/object_links.json). The three
object readers agreed on 744 correct and 493 wrong arcs
with 424 misses on EWT dev. Nearest probable verb had 761
correct and 6,090 wrong. The shared Rust session recovered
16 eggs for the full batch, 3 for a hypothetical portion
and 16 for the whole again, also with structural checks alone.
25 correct conditional numbers on opened controls. Both
HTTP paths 113/113, prompt 62/113 native. No writes. Fresh
0/27 numbers and 0/2 disputes, four wrong prompt calculations.
No conclusion about general language understanding.


[ADR 0201](../docs/adr/0201-request-amount.md) recovers
3/3 moved quantities and 15/15 opened targets in related
controls. Only one opened eleventh target recovered.
New independent grade 0/26 numbers, 0/1 clarifications.
[Both cuts](live_session/request_amount.json) and the
[follow-up](live_session/request_followup.json) distinguish
temporary input from a stated amount. The final build restores
four split-turn replies. All 224 direct results match both
HTTP routes, 121 reach the prompt natively, 51 are conditional
answers including repeats. No neural advantage on the probes.

[ADR 0202](../docs/adr/0202-legacy-request.md) compared
four ordinary prompt builds on the 1,750 open inputs.
SVAMP 17/81/902 correct/wrong/unscored → 8/34/958 with
structural checks. All-operands 4/5/991, adding learned
request heads 8/38/954. Formal 500/500, counts 0/250 all.
Visible older script products 12 correct and six wrong →
seven and one. Blocked all five earlier unwanted results.
Both live HTTP paths matched Rust on 210/210 turns. Only
79 prompt deliveries were native. Fresh 0/20, no useful
clarification on two disputes. Lost 54 tarts, blocked 304.
[Replay](live_session/opening_live.json) and
[per-item outcomes](live_session/opening_public.json).

### Which group did the speaker mean?

[ADR 0203](../docs/adr/0203-distributed-events.md) recovered
the opened bakery correction. Selection between two equal
products changes the later answer from 30 to 45. This is a
next-turn test of the selected source. A structural reader
produces 21 placement numbers, each frozen head and the joint
reader 39 after the object check, and the repeated target
control the very same 39. The [blind comparison](live_session/distributed_events.json)
misses 29/29 numbers and the only necessary clarification.
Two correct prompt numbers came from older Python code.
[Later open replay](live_session/distributed_live.json)
keeps attribution separate from counting.

### Do noun boundaries explain the missing answers?

[ADR 0204](../docs/adr/0204-counted-groups.md) and
[the paired replay](live_session/counted_live.json) show 7 → 76
native numerical replies on 159 open turns, including seven
conditional replies on the candidate. No recovery on 31 fresh
numbers or two ambiguities. On 32 selected placement answers the
learned edge majority alone retains both spans 18 times, cheap
17. Keep both candidates and remove the scores, and verification
reproduces the same 0/19/32 outcomes at budgets 0/1/2. A separate
repeated-target control ties the joint request head on all five
probes. No established neural advantage. In an opened comparison
after grading, changing number spelling alone failed. Changing
the predicate and argument order recovered 24 bowls and 18 tickets.

### How far does a different subject transfer?

[ADR 0205](../docs/adr/0205-counted-arguments.md) and
[paired results](live_session/argument_live.json) show 8 → 16
native answers on the 16 order controls. Two prior missed
answers recovered, none of 27 fresh. The object scores change
the ordering but removing them from review retains all 75
selected answers. Repeating the requested head still ties
the joint request reader on all six isolated probes. The
prompt withholds nine incorrect SVAMP products and loses
one correct one, plus buttons and ferry passengers outside
the public set. Preserve these failures in the next comparison.

### Can knowing a noun's meaning avoid an interruption?

[First freeze](live_session/contents_live.json) and
[repaired session](live_session/contents_repair.json) retain
the results and the separate interventions. The latter gives
27 additional numerical replies on 920 turns, with the same
518 delivered by Rust. These gains are conditional and on
opened cases. Neither fresh panel produced a number or a
needed clarification. A request-only control would answer
13 times on the earlier characteristic controls, including
unsupported actions. The repeated-target control still ties
the isolated joint request head. See [ADR 0206](../docs/adr/0206-complement-evidence.md).

### Does preserving the location help?

[Live comparison](live_session/partial_live.json) at `38b853d`
recovered three of the first six cases on eighteenth, with
295 versus 292 numbers in the 920 earlier turns. On the open
owner comparison, it followed the clarification to the right
group in both orders. The new general panel yielded 0/41 and
the separately commissioned equal-distribution probe 0/24.
The first 238 eligible head decisions on the earlier panels
all matched the complete-prefix control. The median neural
priority ranked the eventual head first 194 times against 193
in source order. No final selection or check-count advantage.
See [0207](../docs/adr/0207-partial-bindings.md).

### Does accepting a direct count restore conversational recall?

[Matched results](live_session/scoped_live.json) on [0208](../docs/adr/0208-scoped-observations.md)
give two earlier correct numbers on nineteenth and 18 on the
opened controls. No numbers out of 38 or clarifications out
of two on fresh conversations. First and last quantity alone
each got 2/4 on a place reversal with an unfamiliar spelling.
Both the structural and joint readers got 4/4. No evidence
of a neural advantage. All 516 earlier Rust answers across
the two overlapping warm groups retained. No public change.


[0209](../docs/adr/0209-learned-bindings.md) — the new 1,845
parameter readers recovered 22/45 complete tuples by majority,
including 1/15 unfamiliar constructions, versus 19/45 nearest.
No complete whole-turn reading on 24 fresh openings. The live
[0210](../docs/adr/0210-ordinary-expressions.md) formal gain
is delivery of an established symbolic capability. Public
language scores did not improve. No LLM comparison win.


[0211](../docs/adr/0211-anchored-arguments.md) — 47/48 local
links, 42/48 full readings. Fixed two-word control gets 41 local.
New proposals on 2/15 previously denied. On open checks the
numeric score rose 1 → 24/30 and clarifications 0 → 7/7.
Structural ties combined there. Blind 0/44 and 0/4 on both.
The public 1,750 replies and grades held, with additional evidence
on language deferrals. No demonstrated conversational transfer.

[0212](../docs/adr/0212-evidence-recheck.md) — the same three
frozen fits and a bounded search for alternative grammatical
support recovered four answers across two earlier histories.
Disabling that search lost eight open answers across three
panels. Requiring neural agreement on paired objects changed
no kind or grade in 825 turns compared with using it as advice.
No fresh numerical hits or useful clarifications. Test the
connection between evidence for a restricted group and a
question about the broader class, keeping unresolved evidence
available to the following question.


[0213](../docs/adr/0213-group-questions.md) — 116 → 147/531
numbers, 25 → 39/71 keyed clarifications in 16 overlapping
cold panels. No lost answer or unsupported numerical conclusion.
The 14 focused histories supplied 25 gains and all 14 extra
keyed questions. Structure tied every new gain. Seven requests
for evidence on turns keyed as numerical. Neither build got any
of 49 numbers or five clarifications on independent fresh prose.
The cheap first and last digit controls each got eight right
and 26 wrong there. Three seeds identified the scarf bindings
while confusing the locations. No training or benchmark gain.
[Results](live_session/groups_live.json).

[Word roles from the sentence](../docs/adr/0224-word-roles-in-the-session.md)
raise words read right from 84.7% to 90.2% on held-out text, and answers
from 43 to 45 of 152. Two new authors: 1 of 34 with 1 wrong, then 3 of 32
with none wrong.

[Scaling laws in Rust](../docs/adr/0225-scaling-laws-in-the-session.md):
47 of 120 opened, none wrong. Four new authors, frozen each time: 11/2,
15/2, 19/2, 19/1 right/wrong of 28, 28, 34 and 34. The live Python reader
gets 17/3, 16/5, 24/6 and 20/8 on the same questions.

[Rates in Rust](../docs/adr/0227-rates-in-the-session.md): 52 right and 4
wrong of 93 from a new author, then 56 and 0 of 97 from another after
repair. The Python chat gets 12 right and 19 wrong of all 259.

[More treebanks](../docs/adr/0228-more-treebanks.md): roles on flight
questions rose from 84.9% to 95.7%, and fell by half a point on web and news
text. The session lost one answer and gained none. Not installed.

### Benchmarks, December 29, 2026

Right / wrong / no answer. [Counts](session_benchmarks.json).

| Task | Questions | Session, both APIs | Plain chat | Qwen2.5-1.5B |
| --- | ---: | ---: | ---: | ---: |
| AIME 2025 and 2026 | 60 | 0 / 0 / 60 | 0 / 3 / 57 | 0 / 50 / 10 |
| SVAMP | 1,000 | 7 / 0 / 993 | 23 / 81 / 896 | 341 / 482 / 177 |
| Object counting | 250 | 74 / 5 / 171 | 74 / 5 / 171 | 17 / 39 / 194 |
| Multistep arithmetic and Boolean | 500 | 500 / 0 / 0 | 500 / 0 / 0 | 143 of 500 right |

The same tasks on v0.29.0, replayed. Its research setup was never what chat
or an API used.

| Task | v0.29.0 plain chat | v0.29.0 research setup |
| --- | ---: | ---: |
| AIME 2025 and 2026 | not run | 0 / 1 / 59 |
| SVAMP | 17 / 81 / 902 | 155 / 368 / 477 |
| Object counting | 0 / 0 / 250 | 173 / 16 / 61 |
| Multistep arithmetic and Boolean | 500 / 0 / 0 | 500 / 0 / 0 |

[Counting](../docs/adr/0229-counting-in-the-session.md): the networks behind
the 173 answer none of a new author's 40 conversations. A hand-written
reader gets 192 right and 5 wrong on the public task, but 22 of 73 with 9
wrong on two new authors. Neither is installed.

The Qwen AIME run is new, limited to 2,048 tokens an answer. Its other
numbers are the archived ones. On a sample of 270 questions, both APIs gave
exactly the session's result.

[The learned reader of amounts](../docs/adr/0231-a-learned-reader-of-amounts.md),
installed after v0.30.0, gave the counting gain above. On two new authors it
got 43 of 75 numbers right and 1 of 44 answers wrong. SVAMP was read during
its development, so SVAMP is not a fair test of it.

### Word problems in the session, December 30, 2026

[Several readings, compared by their answers](../docs/adr/0234-several-readings-one-answer.md).
Right / wrong. The first two rows are the frozen reader on sets nobody had
opened. Ordinary chat and both APIs run the same session.

| Task | Session | Python networks, now removed |
| --- | ---: | ---: |
| Two new authors, 200 answerable of 240 | 88 / 10 | 1 / 22 |
| ASDiv-A, 1,217 | 716 / 29 | 97 / 130 |
| ASDiv-A, final build | 709 / 29 | |
| SVAMP, 1,000, final build | 211 / 64 | 23 / 81 |
| AIME, 60, final build | 0 / 1 | 0 / 3 |

Missed: 50% right was registered for the new authors, and corrections worked
in 1 of 17 (10 of 17 after a repair made with the answers in view). v0.29's
research setup got 155 / 368 on SVAMP, but no chat or API ever used it. Qwen,
a baseline only, got 341 / 482.

### Two readers that must agree, December 31, 2026

[A second reader on another network](../docs/adr/0245-two-readers-must-agree.md),
installed by the owner after missing one of five registered conditions.
Right / wrong, through the built session.

| Task | One reader | Two readers |
| --- | ---: | ---: |
| Two new writers, 480 messages | 210 / 54 | 213 / 48 |
| ASDiv-A, 1,217 | 709 / 29 | 726 / 15 |
| SVAMP, 1,000 | 211 / 64 | 234 / 39 |
| Session gate | 706 / 57 | 700 / 32 |
| AIME, 60 | 0 / 1 | 0 / 0 |

[A list of words the calculation leaves out](../docs/adr/0246-words-the-answer-leaves-out.md)
stopped 22 mistakes and no right answer on the writers it came from, and 10 and 41 on
everything else. Not built.
