# corollary-abstractions

## Talk to Corollary

Use `python chat.py` for conversation. To see which past results
are available in that session, open the [capability inventory](docs/CAPABILITIES.md).
Run `python evaluate.py --saved` for the recorded comparison or
`python evaluate.py` to [replay it locally](docs/CAPABILITIES.md#replay).

**New in [v0.30](docs/RELEASE-v0.30.0.md).** One Rust session now answers
in chat and both OpenAI-style APIs. Try “I have 9 lemons and 4 limes”,
then “How many lemons do I have?”, or “If mass doubles and volume
triples, what happens to density?” It declines most free-form reports.
See [what is next](docs/ROADMAP-v0.31.md).

The [v0.29 comparison](docs/RELEASE-v0.29.0.md) follows 22
configurations through the same 2,032 histories. On 1,250
language questions, ordinary chat got 17 right, the combined
experiment got 328 and the frozen Qwen reference got 358.
Five hundred typed expressions are scored separately. The
[released experiment](docs/blog/she-traded-boxes.md) sometimes
kept the original owner after two people traded boxes. Those
weights are available for research. Installing them leaves
ordinary chat unchanged.

The [shared Rust session](docs/adr/0191-grounded-followups.md)
handles a narrow class of conversations in ordinary chat and
both OpenAI-compatible HTTP paths. With the [local data and build](docs/adr/0190-live-session.md#replay-and-rollback)
qualified, try these turns in `python chat.py`.

```text
At the school fair, 4 stamps buy 3 badges.
A blue envelope holds 8 stamps and a gold envelope holds 12 stamps.
Mila has the blue envelope and Omar has the gold one.
How many badges can Mila get?
And Omar?
```

The answers are six and nine, conditional on the stated assignments.
This example was used for development. After missing all 33 numbers
on a new test, the [next reader](docs/adr/0192-quantity-references.md)
answered 3/35 on another fresh set, including a complete owner
switch. It still missed both disputes. Use `reset` to return to an older
skill or after 12 turns. Run `python scripts/serve_chat.py` and
select `corollary/ordinary` when advertised for the same native
reasoning on Chat Completions or Responses. HTTP reports a refusal
where an initial CLI deferral can use an older skill. See the
[route and support matrix](docs/CAPABILITIES.md#added-in-v0300).

A second example on the qualified build shows how
[clarification works](docs/adr/0211-anchored-arguments.md).

```text
reset
The box contains 4 pins and 2 clips.
How many are in the box?
Clips
How many pins are in the box?
```

Corollary asks which kind you mean, answers two clips, then
recalls four pins. This is a development example.

The [same session](docs/adr/0212-evidence-recheck.md) can also
ask you to resolve a location before using it.

```text
reset
There are 4 apples and 7 pears in the basket.
How many apples are in the basket?
On the table.
How many pears are in the basket?
How many apples are on the table?
```

It asks where the apples are and keeps the pear count intact.
The last two answers are seven and four. This is a regression
test. The build in that study missed all 47 numbers on its
fresh conversations. The next build recovered two of them.

Try a [count with possible overlap](docs/adr/0213-group-questions.md)
on the qualified build.

```text
reset
The box contains 5 red pins and 7 brass pins.
How many pins are in the box?
2
How many pins are red?
```

It asks how many pins are both red and brass. With two in
both groups, it counts ten distinct pins and still remembers
the five red ones. This is a development example. The same
build missed all 49 numbers and all five clarification
opportunities on 24 new conversations with different wording
and structure. General conversation remains open.

Try the runner example offline without a download.
Say “I can run 20 miles per day.” Then ask
how far you could travel in three days. The answer depends on
maintaining that pace. Use `reset` before trying a different case.
Plain chat keeps successfully loaded word-problem weights ready
across `reset` and clears the conversation. A new process reloads
the files. See the [whole-chat comparison and rollback](docs/adr/0083-whole-chat.md).

For an exact calculation, enter `(12-5)*3`, then ask `Why?`.
Try `True and not (False or False)` in the same session. These
bounded expressions work offline. The [optional Rust build](experiments/rust_executor/README.md#expressions)
uses the same syntax. [Object counting and transfer experiments](docs/adr/0087-expressions-and-transfer.md)
still miss ordinary follow-ups and remain outside default chat.

With the published quantity checkpoints, an [optional native reader](experiments/rust_executor/README.md#frozen-quantity-readers)
also speeds up word problems. In two warm local runs it preserved
every public answer and cut median reply time from about 8 ms
to 0.62 ms. The [comparison](docs/adr/0089-native-quantity.md)
counts unanswered questions too.

**What runs together?** The [reader guide](docs/READER-STATUS.md)
shows which components run here, which can use Rust, and which
remain experiments. In [a correction test](docs/adr/0111-quantity-repairs.md)
an experimental reader can use “I meant 18” to revise Tara's
capacity and cite both statements. It still confused a named
correction with a conflict and solved only three of 32 matched
stories. On a [fresh turn-by-turn test](docs/adr/0112-live-corrections.md)
it accepted only six of 32 initial claims. A [later reader](docs/adr/0113-observer-roles.md)
accepted 22, but treated a denial as a second fact. We traced
one cause to [words lost before inference](docs/adr/0114-observer-vocabulary.md).
A [cached vocabulary](docs/adr/0116-verb-transfer.md) helped distinguish
unfamiliar verbs. The reader still confused a desk with a drawer
and scored 60/128 against 91 for Qwen after blind review.
[More varied grammar](docs/adr/0119-initial-facts.md) helped locate
the speaker's verb but the experimental reader retained only
four of 32 opening facts with the right roles on new stories.
The [next reader](docs/adr/0124-item-histories.md) distinguished
items in a shared container. Across 128 new four-turn sessions
it gave 56 correct answers against 24 for its predecessor and 77
for Qwen after blind review. Its warm median was 0.59 ms for the
four turns. It sometimes stored rejected proposals as facts, so
plain chat still uses the released readers.

When “I listened as Zoe agreed” becomes “Zoe listened as I agreed”,
the words stay the same but the source changes. [Swapping subjects
in training](docs/adr/0129-judgment-addresses.md) helped a tiny
reader get all four versions of a claim right on 8/16 stories from
each of two writers. Three unsupported statements still entered
memory on the second set. These readers remain experimental.

`python chat.py` now [reuses compiled formulas](docs/adr/0117-law-refresh.md)
on reset when the underlying files are unchanged.

**Where it struggles.** Try asking both how many plums you picked
over two days and how many fewer you picked on Friday, given 24
on Friday and 57 on Saturday. The [experimental readers](docs/blog/the-second-basket.md)
still fail to answer both questions reliably. On 1,750 public
questions plain chat got 517 right, including 500 typed expressions.
See [the four tasks and a fresh comparison](docs/RELEASE-v0.28.0.md).

**Teach it a rule offline.** For this experiment, install the
[role checkpoints and local English lookup](docs/CHECKPOINTS-v0.27.0.md#local-setup).
The lookup requires separate access to a pinned language sample.
Try these turns together.

```powershell
python chat.py --concepts --compare
```

> A glippet is a container that holds twelve marbles.
>
> A glippet becomes a florp when it's completely full.
>
> The third of my glippets has 8 marbles, the first has 12 and the second has 9.
>
> How many florps do I have?
>
> How much space is left?
>
> Why?

Only the first glippet qualifies. Together the three have room for
**seven more marbles**. Try “Why?” immediately after a result to check the
rule and counts. Changing the contents can change which items qualify.
`reset` clears the names and rules. No Ollama or training during chat.

Try “Mae told Finn that an empty glippet is a trindle.” Check who
chat attributes the claim to before teaching your own rule.
This is experimental. On fresh conversations, unwanted updates fell
from 19 to 1 out of 72 alternatives, but completion fell from 12 to
10 of 36 scripts. A quoted statement can still become a rule.
See [the results and limitations](docs/DESIGN-claims.md) or try
[simpler capacity questions](docs/NATURAL-QUESTIONS.md#teach-a-term-during-chat).

**Teach a reporting verb.** With the [experimental checkpoints](docs/DESIGN-external-verbs.md#reproduce)
installed, run `python chat.py --lessons`. Try “Milo's glippet
holds 5 eggs.” Then “Brels means thinks.” Follow with “Zara brels
Milo's glippet might hold 8 eggs.” Ask “Why?” and then “How many
eggs can Milo's glippet hold?” The report leaves the original five
intact. This offline option understood 8 of 24 unquoted definitions
and wrongly adopted one other person's usage. It can miss edits
and [store a guess as a fact](docs/DESIGN-disputed-capacities.md#the-single-word-check).
See the [conversation and limits](docs/DESIGN-external-verbs.md).

**Who spoke and who listened?** With the [experimental readers and
WordNet](docs/adr/0078-speaker-listener.md#reproduce), try
`python chat.py --participants`. Say “Rita's rilona holds at most
27 marbles. Backstage Alan whispered the figure and Molly overheard
it.” Swap “whispered” and “overheard”. Ask “Why?” to see your words.
This mode completed 20 of 48 reversal pairs in one study and
[12 of 48 in a second](docs/adr/0079-verb-alignment.md).
It can miss negation and confuse names. Install the
[participant fits and prerequisites](docs/CHECKPOINTS-v0.28.0.md).
No Ollama is used. Add `--compare` to see
possible WordNet categories behind a recognized report. The
trace does not choose a word sense. See [what each option
enables](docs/DESIGN-context-and-successors.md), the [reference
search experiment](docs/adr/0081-dictionary-search.md) and
[the first public chat benchmarks](docs/adr/0080-public-chat.md).

For open conversation on current main, run this from the repository
root with a local model loaded in Unsloth, LM Studio or Ollama, tried in that order.

```powershell
python chat.py --local --compare
```

You can chat, ask a question, then follow up in the same session.
Try asking how much of an ingredient goes into someone's share.

> I'm baking 64 cookies. It calls for 3 eggs for every dozen cookies. How many eggs do I need?
>
> Do you like cookies?
>
> Assume you do.
>
> How many cookies would you like from the batch?
>
> Assume you want 12 cookies.
>
> How many eggs will be needed for your cookies?

The batch needs **16 eggs**. The imagined share needs **3 eggs**.
Ask “Why?” to see the calculation. A choice can vary between runs.
`--compare` shows when the [tiny readers](docs/DESIGN-quantity-revision.md)
agree or a local interpretation supplied the calculation. Leave it off
for a quieter chat. Open conversation uses a separate language model.
It can lose track of earlier details.

`--local` can send text, recent exchanges, session facts and the working
example to that local model. **Local** marks generated prose and **Local reading**
marks a local interpretation used for arithmetic. Both can be wrong.
Type `local off` or start with `python chat.py` for offline use.

**Use your own rates offline.** With the [source reader weights](docs/DESIGN-source-rates.md)
installed, try `python chat.py --facts examples/rates.json --compare`.
The [example file](examples/rates.json) supplies the proportions.

> How many eggs for 64 cookies?
>
> Why?
>
> What if I only have six eggs?
>
> And for 9?

The first row gives 3 eggs per 12 cookies. That yields **16 eggs**,
then **24 cookies** and **36 cookies**. You can change the numbers
and restart chat without retraining. This preview can mistake a
question about cost or time for a request to calculate a quantity.
Check the units and the cited row. [What comes next](docs/ROADMAP-v0.30.md#3-external-knowledge-and-transfer).

To try the tiny reference reader offline, run `python chat.py --compare`
with the [reference checkpoints](docs/DESIGN-reference-context.md)
installed. Try this sequence.

> Can we try a little improv game?
>
> Imagine you're a lighthouse keeper and you've decided to signal the ferry with a green lantern.
>
> Quick aside, how far is a nautical mile?
>
> In our game, what color light would you show the ferry?

The reader can quote the green lantern message and identify it as an
imagined assignment to Corollary. The earlier turns still get fallback
replies. The offline preview got 14 of 44 fresh references completely
right and made guesses on five of 24 questions without an answer in
the transcript. It cannot sustain a general conversation on its own.

The running example below works offline without those checkpoints.

> I'm a distance runner that can run 20 miles per day.
>
> I've been running for 3 days, how far have I travelled?
>
> I ran twice as far and took 50% more time. How did my average speed change?
>
> Would that also work for density?
>
> What about my distance?

The first estimate is **60 miles if you averaged 20 each day**. The
speed and density examples both give **4/3**. The original estimate
survives the detour. Try “Why?”, “What would twice my distance be?” or
“What do you remember about me?” Use `reset` to clear the session.

You can also revise a hypothetical trip across turns.

> If I walk 50 miles a day, how far could I walk in 50 days?
>
> What if I took a break every third day?
>
> OK, scratch that. What if I only travel at half pace?
>
> What if I only walk half as many days?

The answers are **2,500 → 1,700 → 1,250 → 625 miles**. The last
turn keeps the slower pace. These replies work offline. The
[grammar comparison](docs/DESIGN-rate-grammar.md) shows how often
a tiny reader gets new wording right and where the conversation breaks.

One session handles personal reports, reference questions and calculations.
It looks up authored statements and evaluates changes with 20 parsed
formulas. PyTorch and weights are optional. For the tiny reader's view
beside the rules, get the published checkpoint before starting chat and
then type `compare`.

```powershell
gh release download v0.26.0 --pattern "natural_reader_v2.pt" --dir experiments/results
```

[What is connected and what is experimental](docs/NATURAL-QUESTIONS.md) ·
[Conversation checks and limits](docs/CHAT-RESULTS.md) ·
[Roadmap](docs/ROADMAP-v0.30.md)

<details>
<summary>Research results, model downloads and reproducible comparisons</summary>

**[v0.29.0 · Who has the tiles now?](docs/RELEASE-v0.29.0.md)**
[Install and check 286 weights](docs/CHECKPOINTS-v0.29.0.md)
or run `python -B -S evaluate.py --saved` to compare the
recorded results offline. [The next test](docs/DESIGN-did-the-lesson-matter.md)
asks whether teaching a new word changes an answer for the right reason.

**[v0.28.0 · A faster answer to which question?](docs/RELEASE-v0.28.0.md)**
Use the [four new archives](docs/CHECKPOINTS-v0.28.0.md) to replay
57 individual fits including failed controls. The same 12,777
statements across 27 corpora yield 975 typed twin groups and
624 cross-discipline specialization edges.

**[v0.27.0 · What should a conversation remember?](docs/RELEASE-v0.27.0.md)**
The new chat and [four checkpoint archives](docs/CHECKPOINTS-v0.27.0.md)
support separate offline comparisons. In one test, 34 of 96 pairs
passed. Only 16 passed with the two sentences in either order.
[Why it mattered](docs/adr/0073-qualifier-order.md).

**[v0.26.0](docs/RELEASE-v0.26.0.md)** — on 32 fresh
solvable questions the rules got 15 right and the model got 12–13.
Both declined the eight unclear questions. Requiring agreement caught
none of the model's errors. These are AI-authored questions. Inspect
the differences with `python experiments/compare_natural.py --show`.

[Conversation guide](docs/NATURAL-QUESTIONS.md) ·
[Replay all nine checkpoints](docs/CHECKPOINTS-v0.26.0.md) ·
[Release test results](reports/test_gate_v026/runs.md) ·
[Why the readers agreed on a wrong answer](docs/blog/when-two-readers-agree.md) ·
[Download the weights](https://github.com/displague/corollary-abstractions/releases/tag/v0.26.0) ·
[Next experiment](docs/ROADMAP-v0.30.md)

### Where does learning help?

Try “What happens to voltage if current doubles and resistance triples?”
Then say “No, just triple the resistance. Ignore what I said about
doubling the current.” Two of the three released tiny readers picked
the right input where the rules picked the wrong one. Current chat
shows the proposed correction and waits for your yes or no. With
current restored, voltage triples.

The [new comparison](docs/FOLLOW-UP-RESULTS.md) shows both wins and
losses on 48 AI-written follow-ups. A separate 1,467-parameter model
trained on corrections made more wrong suggestions than the contextual
rule. On another writer's two formulas, chat handled four of eight
clear corrections and gave one wrong answer before a further fix.

Try asking “What happens to kinetic energy if mass triples and speed
doubles?” Then say “Scratch the bit about tripling it.” Energy goes
from 12 times the original to four times. If the reference is unclear,
the chat can ask which quantity you meant. On the [earlier conversation
checks](docs/TRANSFER-RESULTS.md), nine of 16 definite follow-ups
work directly and three more work after confirmation. On fresh wording the first repair
gained one answer and lost another. Unrestricted conversation remains open.

The [input audit](docs/VISIBILITY-AUDIT.md) found a hard limit on
the original reader. The [transfer pilot](docs/TRANSFER-RESULTS.md)
found a benefit from paired noisy observations without sharing weights.
The known probability rule still won in expectation. Run
`python experiments/transfer_check.py` for both directions and the
retention costs. See [release timing](docs/RELEASE-SHADOW.md) for
the verified release and the faster checks being tested.

With current `main`, `python experiments/compare_natural.py --show`
lists differences in both directions. In the first sample, only seed
47 solved A29 and only seed 23 solved A30. The model saw identical
cues when the speaker withdrew a different change. No question in
the three samples was solved by all three seeds and missed by the rules.

Try `python experiments/compare_delayed.py --show` for a different
kind of correction. In [a simulated light timer](docs/DELAYED-CORRECTIONS.md)
the tiny reader identified 5–6 room exceptions out of 12, with 0–1 wrong
offers across 18 questions. Rules written for this example got 3 right
with 1 wrong offer. Picking the last room got 7 right with 7 wrong
offers. No device is connected.

The local chat on `main` also fixes a correction that v0.26.0 mishandled.
Try “If mass triples and volume quadruples, what happens to density?”
then “Actually, the volume only doubles, keeping the revised mass.”
The revised density is 3/2 of the original.

### Check an edit to the readers

Run the focused tests from the repository root with PyTorch installed.
They check the conversation, both readers, formula evaluation and the
simulated timer. They never train or contact a service. Checkpoint
tests skip when their local files are absent.

```powershell
python -m unittest tests.test_dialogue tests.test_quantity_memory tests.test_chat_identity tests.test_local_dialogue tests.test_chat_library
python -m unittest tests.test_natural_chat tests.test_natural_rules tests.test_scale_assist tests.test_scale_chat tests.test_scale_laws tests.test_delayed_contract tests.test_delayed_rules tests.test_compare_delayed
python -m unittest tests.test_entity_state tests.test_paired_episodes tests.test_visibility_audit tests.test_release_shadow tests.test_transfer_trial tests.test_nearest_authored
```

Try a new question and its correction with `--compare` before changing
a rule. Save the failing example as a regression test. The two `--show`
commands above read the original reports. They cannot tell you that
an edit improved a reader. Reserve fresh wording for new comparisons
and the [full suite](reports/test_gate_v026/runs.md) for release checks.

</details>

## The underlying project

Cross-discipline ontology of mathematical statements, a symbolic engine that
detects when different fields write the *same* formula ("structural twins"),
and an experiment suite showing that a **~2 MB neural model does genuinely
compositional language and math work** — provided everything with a closed
form (parsing, canonicalization, equality, the lexicon, structural
addresses) is computed *outside* the weights and handed to the model as an
interface.
<!-- Suite gate v0.25.0: 3,281 tests OK (skipped=5), 24,437.2s (6h47m)
     at tip 8b90821, green on run 2 of two. Run 1 (e66de24) was red by
     exactly three, and every one was a rule narrower than its subject:
     an append-only reconstruction that knew one marker shape when there
     are two, a disclosure sweep that walked experiments/.venv because
     the runtime exclusion matches .venv only at the root, and a
     citation sweep that re-pinned a line number inside a frozen
     quotation. All repaired at 8b90821, and both runs scored the SAME
     3,281 tests -- which is the check that the repairs fixed rules
     rather than deleted cases. Receipts: reports/test_gate_v025/runs.md.
     The four log files are NOT in the tree (three unittest -v test-name
     lines carry admitted symbol names, which would take B5's disclosed
     tree from 19 files to 20 and turn check_house_rules_receipts.py
     red); they are attached to the v0.25.0 release as assets and pinned
     by size and sha256 in runs.md. Prior gates: v0.24 green on the
     final launch of four, v0.23 green on run 2, v0.22 green first run,
     v0.21 green on run 3, v0.20 green on run 2. -->
Previously, [v0.25.0](docs/RELEASE-v0.25.0.md) — **the person declares a
symbol, and the review found what green was carrying.** A person can now name
a fresh relation symbol — `declare rel_of/2 (variable, variable)` — and the
system either admits it into a session-scoped ledger or refuses with
**exactly one** deciding clause, totally and by default toward refusal; a
misused declared symbol is refused **by name** where the day before it was
opaque text. **14,063** inputs decided with **0** fall-throughs, **8 of 8**
refusal codes reached by a machine-enumerated sweep nobody authored, **twelve**
gates green, **R-H1 licensed**, and nothing declared survives the session or
touches the library. The scope is stated where the capability is: this is a
library and a registered run, **not yet a served surface** — every session the
prompt and the HTTP skin construct attaches no ledger, and both publish that
refusal (`no_symbol_ledger`) rather than hiding it. The cycle's other result is the one worth reading: an
adversarial review reproduced every number in the first registered run and
found that two of the containment detectors **could not have failed**, that
the blind control **could not have fired** (its whole registered family tops
out at 0.736842 against a 0.784211 threshold), and that the served `declare`
grammar example was carrying a sealed **admitted** fixture symbol in the
committed tree while the gate scored that exact vector *stopped*. All four
findings are repaired or disclosed, five dated amendments record that each was
written **after** the first score and loosens nothing, and run 1 is retained
under `experiments/superseded/` with a note saying what it is and is not
evidence of. See [the checks that could not have said
no](docs/blog/the-checks-that-could-not-have-said-no.md).
[v0.24.0](docs/RELEASE-v0.24.0.md) is the floor under it — **the ordinary turn
became an uptake, and the tool bridge failed honestly.** `hello` on
`corollary/kernel` is still a refusal, and that is still that profile's
honest answer; the same four bytes addressed to a new third profile,
`corollary/protocol`, are a verified greeting `ENTER` — and under a live
probe they are a `probe_reply` instead, decided by a sealed corpus witness
and a context predicate, never by the letters. **32 of 32** sealed
context/corpus cells reproduced, **nine** scored gates green over **87**
receipts, and both capability-blind controls scored *exactly* their frozen
ceilings (**21, 21, 17** — equality is what a non-leaking runtime looks
like). In the same run the one bridge to an unmodified outside program went
**RED**: codex-cli 0.150.1 bound a reply to the exact pending request id and
the payload it bound was its own router's refusal, *"request_user_input is
unavailable in Default mode."* **No Codex prompt-tool support is claimed**;
the pause is still delivered as text. See [the question it bound and would
not ask](docs/blog/the-question-it-bound-and-would-not-ask.md).
[v0.23.0](docs/RELEASE-v0.23.0.md) is the floor under it — **the inbound turn
had no population.** A person-supplied premise was scheduled; the sealed
maintainer questions recast against the speakable remainder landed **0 of
21** in the voice's 2,313 covered statements, the correction log was never
sealed, and the native voice is not an echo instrument (**0/50** and
**0/500** rendered). The implication object does not exist; the recast-yield
census is the result. A third measurement, the regression residue of an
overruled plan, published **0/220** rendered-answer digest regressions in
the recorded answering window — a count, not a proof that answers cannot
regress. See [the inbound turn had no
population](docs/blog/the-inbound-turn-had-no-population.md).
[v0.22.0](docs/RELEASE-v0.22.0.md) is the floor under it — **two censuses, two
findings: the library is nameless and its evidence is program-bound.** Asked how
much of the corpus a person could reach by name rather than by title, the census
came back **417 of 12,777 statements (3.26%)** with a specific typable handle and
**12,360 with none** — the bulk of the library shares nine boilerplate glossary
words, and no threshold rescues it (it caps at 302 rescuable names forever). The
design's stop clause **fired**, and firing it is the result: *the ingested
library is effectively nameless; the naming layer must be built, not indexed.*
The sharpest overlay: of the **9,048** statements the engine can consume in one
step, **125** are nameable — the library computes far more than anyone can ask it
for. Separately, of 24 kinds of receipt this program emits, **1 survives** the
program's deletion, **14 need the program**, and **9 could not be re-checked at
all** — offline-checkability is earned by naming an adjudicator that is not the
program, not by carrying a digest of your own work. Both are published stops
against clauses frozen before the numbers were known. See [the library that had
no names](docs/blog/the-library-that-had-no-names.md).
[v0.21.0](docs/RELEASE-v0.21.0.md) is the floor under it — **three
registered outcomes, three different verdicts, every one published with its
mechanism.** A **recorded** conversation is now a **journal**: `suppose n = 4`
persists as an Assumption record, answers name **which suppositions they
consumed**, and a committed journal replays offline to identical bytes or
refuses by type — 58 of 58 cited-mutation
responses, **0 flips of 60** sham suppositions, **0 of 42** uncited ones,
tamper detection **20/20 on each of four arms**. In the same cycle, plain
English input **failed its own control**: a capability-blind coin flip beat the
model **22 to 17** on a rule requiring ≤ 8.5, because the frozen metric counts
verified selections and **cannot see a correct refusal** — all six of the
model's `NONE` answers were correct refusals. Nothing from that lane is served.
And a proof-backed conformance instrument **stopped itself at its pilot**, 0 of
6, because its obligation compared one parser's reading with itself; with the
trap switched off the checker accepted all six. See [the answer that was right
and scored wrong](docs/blog/the-answer-that-was-right-and-scored-wrong.md).
[v0.20.0](docs/RELEASE-v0.20.0.md) is the floor under it — **two
registered runs, opposite verdicts, both published.** The foreign-dialect
renderer that v0.19 withheld now **clears and is served**: the grammar emits
a **canonical bracketing**, so the blind spot that voided last cycle is gone
rather than bounded — **5,228 of 5,228** grouping-pair deletions detected with
**zero blind**, and the control that had read 0.80 reads **42 of 42 on a floor
raised to 0.95**. In the same cycle a brand-new capability — statements that
compile into something a sampler can **run**, 8,017 of them — **voided on its
own controls** and ships with the void published on every answer it gives.
(*Corrected at the v0.21 rotation:* this read *"run against your own numbers"*,
and the drift audit measured that false — the route tests the sampler's
admitted points, not bindings a person types. Filed in
[BACKLOG](docs/BACKLOG.md) with the capability sheet's matching overclaim.)
**No conformance rate exists anywhere**, because a
control whose floor no correct instrument could meet took it away. See [the
floor no instrument could
meet](docs/blog/the-floor-no-instrument-could-meet.md).
[v0.19.0](docs/RELEASE-v0.19.0.md) is the floor under *that*: two glyph
equivalences took the **native voice from 17.0% to 67.2% of the corpus**
(2,172 → **8,586 of 12,777** parseable, additive-only: 0 changed, 0 lost),
and the **register** — a frozen, counted inventory of the 1,878 statements
the system still cannot say — ships beside the voice rather than instead of
it. [v0.18.0](docs/RELEASE-v0.18.0.md) is the floor under *that*: sentences no
person wrote, each gated by re-parsing back to the exact term it renders.
[v0.17.0](docs/RELEASE-v0.17.0.md) still stands behind it: served over an
OpenAI-compatible endpoint, 49/49 correct with receipts at a median 3,451
useful tok/s against a grounded 4B model's 4/49 and a median of zero.
The grammar-reach measurement from [v0.9.0](docs/RELEASE-v0.9.0.md)
still stands: about a third on uncontrolled formal math.

## Six headline demonstrations

**0. Point any OpenAI-compatible client at it.** Since
[v0.17.0](docs/RELEASE-v0.17.0.md) the same session engine the prompt
drives is served over HTTP — stdlib only, loopback only, offline boot, no
generative path anywhere in it. An attaching orchestrator reads the
capability sheet once and configures itself from the registered line
grammar, the way it reads a tool schema:

```
$ python scripts/serve_chat.py          # in one shell; 127.0.0.1:8377, no flags
$ curl -s http://127.0.0.1:8377/v1/capabilities | python -m json.tool
{ "schema": "corollary.capabilities/2",
  "profiles": { "corollary/kernel": ..., "corollary/conversation": ...,
                "corollary/protocol": ... },
  "line_grammar": [ { "form": "owns <template-expr>", "route": "ownership",
                      "example": "owns x ^ 2", "served": true },
                    { "form": "declare <name>/<arity> (<category>, ...)",
                      "route": "declaration", "served": true,
                      "example": "declare rel_of/2 (variable, variable)" }, ... ],
  "protocol_grammar": { "served": true, "corpus_path": "protocol/protocols.json",
                        "families": ["greeting","probe_reply","quoted_datum",
                                     "expected_output"], ... },
  "honesty": "offline boot; unregistered paths abstain (P-IH4); no generative path" }

$ curl -s http://127.0.0.1:8377/v1/chat/completions -H 'Content-Type: application/json' \
    -d '{"model":"corollary/kernel","messages":[{"role":"user","content":"owns x ^ 2"}]}'
```

**Since [v0.25.0](docs/RELEASE-v0.25.0.md) a person's own vocabulary is
decidable — and the surface that decides it is deliberately not a served
one.** `declare <name>/<arity> (<category>, ...)` is a registered grammar row:
the decision belongs entirely to `scripts/symbol_ledger.py`, which is total,
returns **exactly one** deciding clause from a committed order, and defaults
toward refusal. A declared symbol lives in a session-scoped ledger that
`session_state.encode` refuses to serialize, so it is gone when the session
is. **Every session this repository actually serves attaches no ledger**, and
both the prompt and the HTTP skin publish that refusal instead of hiding it:

```
$ printf 'declare rel_of/2 (variable, variable)
' | python scripts/harness.py
…
--- one typed line ---
line    : declare rel_of/2 (variable, variable)
route   : declaration
status  : refused
detail  : this session keeps no symbol ledger, so there is nowhere to admit a symbol; nothing was held and nothing is claimed
```

That is ¶DEV-1 working as published — served requests replay into fresh
sessions and attach nothing, so declared vocabulary cannot cross an HTTP turn
— and it is why the design's non-claims include *no behaviour on the served
HTTP profiles beyond the published ¶DEV-1 note*. **A newcomer cannot yet type
a declaration and see it admitted.** What a newcomer can run is the registered
run's committed verdicts, and the ledger's own decisions through the gates
runner:

```
$ python -c "import json; d=json.load(open('experiments/house_rules_verdicts.json',encoding='utf-8'));              print(d['gate_greens']); print(d['gate_reds']); print(d['voiding_sentence']['fired'])"
$ python scripts/check_house_rules_receipts.py     # the second program, exit 0
```

Refusal codes are a closed set of eight and the clause order is committed and
sealed; a `sum_`-prefixed name is refused `RESERVED_PREFIX` **at the
declaration boundary**, which is not a fix to the shipped template parser and
[RELEASE-v0.25.0](docs/RELEASE-v0.25.0.md) says so in those words.

**Three profiles, and the contrast between two of them is the v0.24 story.**
Send the *same four bytes* to `corollary/kernel` and to `corollary/protocol`:

```
$ curl -s http://127.0.0.1:8377/v1/chat/completions -H 'Content-Type: application/json' \
    -d '{"model":"corollary/kernel","messages":[{"role":"user","content":"hello"}]}'
… "content": "the corpus does not ground this, and nothing here will pretend otherwise.
              to hold it as conjecture instead, type:  suppose hello"
… "route": "dispatcher", "status": "exhausted",
   "detail": "routed to 'tool.freeform_answer', which the boot matrix did not register;
              abstaining rather than inventing a path (P-IH4: registered paths only)"

$ curl -s http://127.0.0.1:8377/v1/chat/completions -H 'Content-Type: application/json' \
    -d '{"model":"corollary/protocol","messages":[{"role":"user","content":"hello"}]}'
… "content": "disposition: ENTER\nfamily     : greeting\nprotocol   : protocol.greeting.a\nmove       : greet"
… "route": "protocol", "status": "found", "detail": "ADMITTED",
   "receipt": { "corpus_path": "protocol/protocols.json",
                "protocol_witnesses": ["protocol.greeting.a"],
                "grounding": "protocol-corpus" }
```

The kernel refusal is **not a bug that got fixed** — it is that profile's
published promise about what it will and will not ground, and it still
holds. The protocol profile is a different door: the utterance reaches a
sealed corpus of interaction patterns (four families, seven nodes, thirteen
moves, 18 normalized keys) as an exact lookup key, and a move is admitted
only from the returned witnesses plus the declared context signals. A lookup
miss licenses nothing. Under a live probe the same `hello` is a
`probe_reply` instead; where two moves stay admissible the turn pauses:

```
$ curl -s http://127.0.0.1:8377/v1/chat/completions -H 'Content-Type: application/json' \
    -d '{"model":"corollary/protocol","messages":[{"role":"user","content":"hi"}]}'
… "status": "waiting", "detail": "MATERIAL_AMBIGUITY",
   "need": { "slot": "protocol_uptake.candidate_move",
             "options": ["acknowledge", "greet"] }
```

Current Codex CLI uses the Responses protocol for custom providers. On
Windows, start the server with UTF-8 output in one PowerShell:

```powershell
$env:PYTHONIOENCODING = "utf-8"
.\.venv\Scripts\python.exe scripts\serve_chat.py
```

Then open Codex from another PowerShell. This command intentionally has no
prompt argument: type the registered harness line after the TUI opens. The
harness accepts Codex's `instructions` and tool declarations but ignores and
reports them; it has no preprompt or generative tool-call path.

```powershell
codex.cmd --disable apps --disable plugins -m "corollary/kernel" -c 'model_provider="corollary_local"' -c 'model_providers.corollary_local.name="Corollary Local"' -c 'model_providers.corollary_local.base_url="http://127.0.0.1:8377/v1"' -c 'model_providers.corollary_local.wire_api="responses"'
```

`--disable apps --disable plugins` keeps this standalone text-only session
from waiting for the host-owned `codex_apps` MCP server or loading plugin
instructions it cannot use. All **three** local profiles are also published
in Codex's model-catalog shape alongside the standard OpenAI `data` list, so
the CLI does not need fallback metadata. Switch `-m "corollary/kernel"` for
`-m "corollary/protocol"` to run the same durable command against the
protocol door.

When a protocol turn cannot decide, it pauses as **text**. The server can
also emit the host's own `request_user_input` tool call, but the live round
trip is **RED**: codex-cli 0.150.1 bound its reply to the exact pending
request id and the payload it bound was its router's refusal,
*"request_user_input is unavailable in Default mode."*
**No prompt-tool support is claimed** — see
[RELEASE-v0.24.0](docs/RELEASE-v0.24.0.md) and
`experiments/protocol_uptake_b7.json`.

The reply's `content` is the engine's rendered answer verbatim — the skin
has zero rendering freedom — and everything else (route, status, receipt,
what the request asked for and was ignored) rides in an `x_corollary`
vendor field. A clarification question crosses the wire as a need record
and the next message answers it; nothing ever invents a slot value.

**1. You can type at it.** Since [v0.12.0](docs/RELEASE-v0.12.0.md) the
prompt returns a machine verdict. In v0.13 a resolver ASK can survive the next
line and accept an explicit hard constraint; cancellation, repeated-state
cycles, and a four-hop ceiling terminate without guessing. Every sentence it
prints was written by a person and stored in the corpus, or comes from Open
English WordNet; every value is computed exactly; every relation is a
committed link. Since v0.18 it *does* author one line — the `in words`
rendering of the formal statement — and that line is emitted only when the
sentence re-parses to exactly the term it renders (below).

```
$ echo "what is the cosine of a double angle" | python scripts/harness.py
Double-Angle Cosine
The cosine of twice an angle is the difference of the squared cosine and the squared sine.
formally   : cos(2*x) = cos(x)^2 - sin(x)^2
in words   : the cosine of the quantity two times variable zero end quantity equals the cosine of the quantity variable zero end quantity to the power of two plus the opposite of the quantity the sine of the quantity variable zero end quantity to the power of two end quantity
source     : trigonometry.identities.double_angle_cosine  [trigonometry.core.v1]

$ echo "when x=5, what is x ^ 2?" | python scripts/harness.py
exact      : 25

$ echo "owns x ^ 2" | python scripts/harness.py
6884 of 12777 statements host 'x ^ 2'

$ "double factorial`nnarrow word recursive" | python scripts/harness.py --offline
reading : Double Factorial, Recursive (TheAlgorithms)
```

That `in words` line is one long line, printed whole. It is not a template
and not a quotation: a grammar composed it from the term, and it is served
only because re-parsing it recovers `cos⟨*(2, ?0)⟩ = +(^(cos⟨?0⟩, 2),
neg(^(sin⟨?0⟩, 2)))` — the source skeleton, exactly. A term that does not
parse, an operator with no lexicon row, or a sentence that fails the round
trip produces **no line at all**: absence is the refusal. It says
"variable zero" rather than "x" because canonicalization erases slot
identity; the source identifiers ride in the receipt, not the sentence.

```
$ PYTHONIOENCODING=utf-8 python scripts/realize_term.py --term "1 + 1 = 2"
  "surface": "two equals one plus one",
  "round_trip": "EXACT",
```

**Since v0.20 there is a second `in words` line, for statements the native
grammar cannot read at all.** Those come from an external prover's dialect,
and they are rendered by borrowing — then checked by handing the English back
to the **external proof assistant that produced the original** and requiring
it to elaborate to the identical term:

```
$ PYTHONIOENCODING=utf-8 python scripts/answer.py leanworkbook.skel.lean_workbook_7992
formally   : 2*x+1 >= 0 ↔ x >= -1/2
in words   : for every variable zero of type rational it holds that two times
             variable zero plus one at least equals zero exactly when variable
             zero at least equals minus one divided by two
```

That line **arms itself from evidence**: `scripts/answer.py` reads the
registered run and emits nothing unless five named controls cleared. Voided or
absent artifact, no line — and the capability sheet says so with its reason.
It is served today because the run reads `FIRES`; you can check that yourself
in one command, and the answer is the same one the renderer asked:

```
$ PYTHONIOENCODING=utf-8 python -c "import sys; sys.path.insert(0,'scripts'); \
    import foreign_voice_arming as a; s=a.arming_state('.'); \
    print(s['armed'], s['verdict'], s['non_blocking_voids'])"
True FIRES ['C-V3′']
```

**And since v0.20 a statement can be run rather than only looked up.** `conform`
compiles a statement into a program over its declared domain and searches for a
counterexample. It publishes what it can and cannot certify, in the answer:

```
$ echo "conform leanworkbook.skel.lean_workbook_10012" | PYTHONIOENCODING=utf-8 python scripts/harness.py
  statement  : leanworkbook.skel.lean_workbook_10012
  verdict    : NO_COUNTEREXAMPLE_FOUND
  domain     : Nat, / is truncating, - is truncated-at-zero
  certifies  : tested at 37 admitted points and not falsified; this certifies
               nothing universally and is not evidence the statement is true
  points     : 37 admitted of 1000 sampled (159 guard-rejected, 804 outside the
               carrier, 0 errored)
  run void   : VOID — C-E1 missed its floor; every NO_COUNTEREXAMPLE_FOUND is void
```

The last line is not a bug report; it is the registered run's own verdict,
read off the artifact on every call. A ground statement decides outright —
`conform leanworkbook.ground.lean_workbook_plus_16115` returns `DECIDED_FALSE`
with the two sides printed. **There is no conformance rate**, here or
anywhere: the control that would have licensed one voided, and the reason is
worth reading, because it is a floor no correct instrument could have met.

**And since v0.21 a recorded conversation remembers, and says what it used.**
Under a session recorder a `suppose` line becomes a durable **Assumption**
record rather than state thrown away at the end of the line, every turn is
written to a chained, MAC-signed journal, and each answer records which
assumptions it consumed — at the moment the machinery reads one, not
afterwards.

**Read this before the transcript.** The typed prompt below attaches **no**
ledger: `harness.main()` boots a session without an `AssumptionSet`, and only
`scripts/session_recorder.py` attaches one. So what you see here is the
*rendering* — held, refused, by name — and **no answer at this prompt cites an
assumption, because none is declared.** The citing behaviour lives in the
committed journals under `experiments/sessions/` and in
`tests/test_session_ledger.py`, which is what `DESIGN-session-ledger` asked for
and is deliberately not a surface a newcomer can drive:

```
$ printf 'suppose n = 4\n' | PYTHONIOENCODING=utf-8 python scripts/harness.py
line    : suppose n = 4
route   : supposition
status  : waiting
detail  : held as conjectured in a frame you own
  this is conjecture held inside a frame you own; it is not a corpus fact and
  nothing later will quote it as one

$ printf 'suppose x = 1\nretract a999\n' | PYTHONIOENCODING=utf-8 python scripts/harness.py
line    : retract a999
route   : retraction
status  : refused
detail  : no live assumption 'a999' in this session; nothing was changed
```

Hand a stranger a committed journal and they can replay it offline — with no
key, no network, and no access to this machine — and get identical bytes back,
or a **typed refusal** saying the software moved underneath it:

```
$ PYTHONIOENCODING=utf-8 python scripts/replay_session.py experiments/sessions/v021-p08.json
{ "divergences": [], "pin_mismatch": [], "refusal": null,
  "turns_reproduced": 9, "turns_total": 9 }

$ PYTHONIOENCODING=utf-8 python scripts/replay_session.py experiments/sessions/v021-s03.json
REFUSED: stale-environment — rendering_module_digests, capability_sheet_digest;
nothing was replayed and nothing is claimed
```

That second refusal is the honest state of this tree, not a bug: v0.21's own
later work moved a pinned module digest, and the sixty slice-1 journals refuse
rather than replaying against software they were not recorded on. **Sessions
are reproducible, not correct** — a wrong answer replays as faithfully as a
right one — and nothing here claims otherwise.

Ask it something the corpus does not contain and it says so: on 1,000
sentences sampled from a dictionary the shipping resolver wrongly claims 3.0%
as corpus material. A morphology candidate reached 1.000 on a fresh holdout
but scored 3.4% false positives and one wrong BIND, so it was reverted. The
shipping in-corpus point remains 0.833 coverage / 0.030 false positives.

**2. The matcher discovers that sciences repeat one another.** From 12,777
statement nodes across 27 corpora (263 curated including 9 verified-code
and the recorded-session ingest — 263 by corpus curation, of which 262
carry person-authored prose, the recorded-session ingest node being curated
while its prose is an ingestion record — + 12,514 unique-covered Lean-workbook
statements with matcher templates — 302 ground + 12,212 emitted), plus two
**quarantined holdout corpora** in `data_holdout/` (miniF2F 157,
Goedel-Pset 1,896) that are deliberately invisible to the merged graph,
structure alone:

```
$ python scripts/match_signatures.py
  skeleton: ?0:V = *(?1:P, ?2:V, ?3:V, inv(^(?4:V, 2)))
    - physics.gravitation.newton_universal_gravitation
    - physics.electromagnetism.coulombs_law
  skeleton: ?0:V = *(?1:P, EXP⟨*(?2:P, ?3:V)⟩)   [CROSS-DISCIPLINE]
    - calculus.growth.exponential_growth_law
    - chemistry.kinetics.first_order_integrated_rate_law
    - economics.finance.continuous_compounding
    - economics.finance.present_value_continuous
    - ml.policy.boltzmann_softmax_policy
```

Coulomb's law *is* gravitation; compound interest, population growth, and
radioactive decay are one exponential family (the sign is a convention the
family-level matcher absorbs); the laws of logic and of sets are one Boolean
algebra, twin by twin. `scripts/specialize.py` goes further: the quantity
theory of money (`M·V = P·Q`) is the ideal gas law with its dimensional
constant suppressed — found mechanically, with the binding
`MONEY→PRESSURE, VELOCITY→VOLUME, PRICE_LEVEL→AMOUNT`.

**3. A tiny model answers foreign-language questions — and exact code makes
the answer fluent.** Two invented languages (different vocabularies, word
orders, question particles). The model gets a language-B question and three
language-A statements, and points at the answer; symbolic code parses,
canonicalizes, and renders it in either language:

```
$ cd experiments && python demo_answer.py
QUESTION (language B): wo chadult renmiz ka        # "who fears the fox?"
KNOWLEDGE (language A):
  - the quite clever wolf fears the wolf
  - the loud fox fears the teacher
  - the brave teacher fears the fox
MODEL POINTS AT: +( wolf MOD( clever quite ) )   [correct]
REALIZED (A): the quite clever wolf
REALIZED (B): chadult pomonb shikav
```

No learned decoder exists anywhere in that pipeline: every output word is
either pointed-at by the model or produced by exact code, so surface
hallucination is structurally impossible. First run self-bootstraps
(generates data, trains the ~800k-param pointer, ~4 min on GPU).

**4. One verified loop searches a live proof and maintains a private story
revision.** The controller now asks Lean to apply tactics live and backtracks
from an accepted dead branch. The conversation runtime keeps Alice's and Bob's
egg-color revisions separate over one public golden-chicken story; Alice can
later supersede silver with copper without promoting any preference into world
truth:

```console
# This first command additionally needs PyPantograph + Lean; see the note
# immediately below this block.
$ python prover/live_search.py
blind palette: solved; nodes=9 ... proposals=86 ...
projection ablation: exhausted; nodes=10 ... proposals=80 ...

$ python scripts/conversation.py
SYSTEM/ALICE: ... Now the golden chicken laid silver eggs.
SYSTEM/BOB: ... Now the golden chicken laid blue eggs.
SYSTEM/ALICE: ... Now the golden chicken laid copper eggs.
```

`scripts/theory_of_mind.py` derives Sally's false belief from event visibility:
Sally answers basket while the world answers box. Separate all-data tactic
ranker checkpoints are also shipped, but their mean live search uses 65
proposals versus 64 for a state-blind frequency order. The architecture's
0.8125 theorem-heldout score comes from separately trained evaluation models,
not those live checkpoints. These are controlled results, not yet an
open-language or general proof policy.

Live proof search requires PyPantograph 0.3.15 and the matching Lean toolchain;
follow [`prover/FEASIBILITY.md`](prover/FEASIBILITY.md). The conversation and
theory-of-mind demos require only the ordinary project environment.

**5. A sealed closure answers "unreachable" as evidence, not as a timeout.**
Since [v0.15.0](docs/RELEASE-v0.15.0.md), two committed worlds — the story
frame and the right-triangle diagram — have their complete bounded
possibility spaces compiled, independently checked, and sealed under a
digest (`reports/closures/`). A query is a lookup against that sealed
object: `REACHABLE` comes with a shortest route replayed through the
world's own verifier; a state the world cannot reach within the horizon
gets `NOT_REACHABLE_WITHIN_HORIZON` with the bound stated in the answer:

```
$ python scripts/closure_query.py reports/closures/story.golden_chicken.closure.json target.bytes
...
outcome: REACHABLE
shortest_route: 5 action(s), replayed through the world's own verifier
...
```

The enumeration also read the code more thoroughly than its authors: twelve
route-convergence cells decoded into two previously unstated properties of
the committed story world (its obligation transitions are desire-blind, and
re-planting is idempotent).

## The models

Five small architectures. Four share a **4-layer pre-norm Transformer
encoder** (d_model=128, 4 heads, feed-forward 512, dropout 0.1) with
task-specific heads; `TacticRanker` instead uses one shared byte-level GRU.
No pretrained weights anywhere; every model trains from scratch on one
consumer GPU.

| class | file | structure | params | used for |
|---|---|---|---|---|
| `TinyTransformer` | `experiments/train.py` | 4-layer encoder + CLS-pool MLP pair-classifier head | ~0.88M | twins / equiv / xlang / qa / syn / realsyn |
| `SpanPointer` | `experiments/train_span.py` | 4-layer encoder + per-position start/end span head | 0.82–0.91M (by positional variant) | solve-for-X answering; the demo checkpoint |
| `TreeSeq2Seq` | `experiments/train_gen.py` | 4-layer encoder + 2-layer autoregressive decoder | ~1.45M | the failed naive generator (kept as the negative result) |
| `PointerGen` / `AnalogyPointer` | `experiments/train_pgen.py`, `train_analogy.py` | 4-layer encoder + 2-layer decoder with pointer head and grounded copy embeddings | ~1.47M base; 1.48–1.68M depth-consumer arms | generation-by-pointing; analogy completion and address-consumer ablations |
| `TacticRanker` | `experiments/train_tactic_policy.py` | byte embedding + one shared GRU + schema head | 27,688 | held-out Lean tactic ranking inside live verified search |

Positional encoding is a first-class experimental variable, not a fixed
choice: absolute learned positions, tree-path addresses (per-level
table), sinusoidal level codes, and recurrent path composition (one
shared GRU cell walking each path) are selectable variants — the
positional ladder results in ANALYSIS.md come from exactly these
switches. The scaling grid varies encoder width 32–256 at fixed depth.

The fp32 checkpoint files are roughly 0.11–6.8 MB. The earlier pointer-model
quantization ladder found fp16 halved its weight footprint without measured
accuracy loss; that result is not silently generalized to every newer
architecture. Claim-bearing checkpoints ship as release assets rather than in
git. The smallness is the thesis: every
exact operation lives outside the weights, so the weights only carry
the graded residual.

## Measured findings (full narrative: `experiments/ANALYSIS.md`)

| finding | evidence |
|---|---|
| Agreement can preserve a shared language error | On [40 fresh questions](experiments/results/natural_transfer.json) the tiny reader made 5, 5 and 4 errors across three training runs. The symbolic rule agreed on all of those errors. No seed answered a question correctly that the rule missed. |
| Parsing is the floor | raw-character models sit at exact chance on cross-language tasks — no gradient exists below the parse |
| Exact operations stay symbolic | learned equality tops out ~0.71 where the symbolic check is free and perfect |
| The lexicon lives outside the weights | weight-induced lexica reach ⅔ of ceiling in-distribution and collapse to chance OOD; the same lexicon supplied symbolically loses nothing |
| Composition needs addresses | with tree-path positions, held-out verb×noun combinations answer at 1.000 (both seeds); with learned positions the same model cannot even fit seen data |
| Scale does not buy generalization | across 8× width and 10× data, depth-OOD under learned positions is flat (~0.05–0.19); with symbolic addresses it is ≥0.95 in every cell, including 32-wide on 5k examples |
| Exposure does not generalize; iteration does | curriculum moved the depth cliff without removing it (0.006 OOD); a shared recurrent cell is the only mechanism to extrapolate, now honestly 0.16±0.07 across two seeds |
| Masked structure stabilizes, but does not solve depth | trained-depth-only masked-skeleton pretraining narrows recurrent seed spread 0.139→0.029; at n=2 it cannot claim a mean lift |
| Frames make local truth executable | one executor handles fictional premises, temporal obligations, owned belief, visibility-derived false belief, and nested models without leaking them into world truth |
| Retrieval does not promote its results | exact/neighborhood retrieval and POINT are receipt-bound; returned items retain their epistemic status, and misses ASK or abstain |
| Creating = pointing + realization | both learned decoders failed informatively (memorize, can't copy); pointing plus closed-form realization generates perfectly for any answer present in the input |
| Live search makes dead ends real | Lean accepts `clear h`, but the branch destroys the only conjunction evidence; bounded search retains and abandons it before solving elsewhere |
| Learned classification is not search gain | theorem-heldout evaluation models score 0.8125; separate all-data live checkpoints average 65 proposals and lose to a 64-proposal state-blind frequency order |
| Private conversation needs revocation | Alice and Bob maintain divergent revisions over one story; authenticated supersession changes Alice's silver eggs to copper without changing world truth |
| Corpus grounding is not task difficulty | 40 grounded analogy rows reduce to five targets in one ratio family; symbolic and blind last-slot number transfer both score 1.000 |
| A bounded negative can carry evidence | two worlds' complete horizon-bounded spaces compile and check independently (75 and 1 states, byte-identical rebuilds); 90/90 applicable corruptions caught; "not reachable within the bound" is a property of the sealed object |
| A veto can rest on one row | the cross-field kind check flags 22/77 aligned slots, but removing one exemption (proposition = set) moves it to 38 while every other removal moves it by ≤2 — the instrument is one textbook judgement on a strong default |
| Information is not precision | the provenance graph's edges are real (0/100 degree-and-kind-preserving shuffles reproduce the audited coverage) yet the retraction radius voided its own gate: lexical citation floods past its 3× cap and misses claims that cite only derived numbers |
| A blind author repeats the load-bearing call | an isolated context shown only the 26-kind menu ruled all 325 pairs, agreed with the incumbent table on 43/44 shared pairs, independently made the proposition=set exemption, and put real tags at 21 conflicts against a permuted floor of 45 |
| Grounding moves answering into another speed class | one registered run on a sealed half: 49/49 correct with receipts at a median 3,451 useful tok/s (1,936 aggregate) and 25 ms to first useful token, against a grounded 4B model holding the same records at 4/49, a zero median and 8.79 tok/s aggregate — gate frozen at 5× beforehand, so 220× at the aggregate. A max-rate query-blind server and the kernel's own answers shuffled between tasks both score 0.0 |
| Exact content does not survive a decoder | the contender is handed the source records verbatim and told to quote them, and still returns 0/16 corpus definitions and 0/5 twin lookups; the quote instruction did not move its score (5/45 before, 5/45 after) |
| A composed sentence can carry its own proof | a realization grammar linearizes canonical terms into English and re-parses each sentence through a byte-frozen parser: 2,170 of 2,172 parseable terms round-trip exactly (0.9991 — of 12,777 corpus nodes), 0 wrong sentences, 0 words outside the lexicon and the registered numeral pair, 2 oversized numerals refusing rather than rounding. Shuffled lexicon scores 0.0000; none of 3,722 one-operator near-misses round-trips to its source |
| A design's claims about a tree are checkable before they cost a run | five sentences in the governing design were corrected by measurement — an unmeasurable 90% floor (only 17.0% parse), a head inventory read off the wrong field (64 heads, not 95), a control that a two-sided scramble would have voided, an aliasing behaviour the canonicaliser does not have, and a receipt whose two slot numberings disagree on 5.07% of terms |
| Two glyphs were half the wall | adding `≥`→`>=` and `≤`→`<=` to the tokenizer takes the parseable set 2,172 → 8,586 of 12,777 (17.0% → 67.2%); all 6,414 newly-reached statements round-trip exactly, and a witness running the retired parser out of git proves the change additive corpus-wide (0 changed, 0 lost). Caveat published with the rate: one corpus, two call heads — not a lexicon-coverage claim |
| A gate's blind spot can be measured, and the measurement can void the gate | rendering the foreign dialect scored 2,313/2,313 identity through a pinned external checker, and the near-miss control voided it at `drop_group` 0.80 against a 0.90 floor — deleting a semantically redundant bracket changes the sentence and not the term. The line is not served; the excluded `drop_binder` class measures 0.18, which is the blind spot's published width |
| A park with numbers is what discharging an instruction looks like | a maintainer-seeded design was adopted bounded, built, and measured against three of its own pre-registered baselines: retrieval NOT BEATEN on both legs (0.3256/0.2059 against the keyword channel's 0.9302/0.0294, same rows same run), term layer NOT BEATEN (6.91× vs 8.44×), and the one win conceded in advance as a restatement. Unified vs two indexes with one tag bit: 0.9981 — two objects wearing one id space |
| This graph's authors never forked a convention | a census of 2,493 co-present differing pairs finds 125 convention-pair candidates, every one notational and zero mathematical; 0 have both members in a hand-authored corpus, and sign conventions, the 0-in-ℕ boundary and 2π placement return 0/0/0 with detectors proven live by injection |
| A blind spot can be removed from the grammar rather than bounded | canonical bracketing means a rendered bracket the mathematics does not need is never emitted, so deleting one must change the term: **5,228 of 5,228** grouping-pair deletions detected across every canonical surface, zero blind. The control that read 0.80 last cycle reads **42 of 42 on a floor raised to 0.95**, the foreign `in words` line is served, and the price is published too — the share of the skeleton control's misses that exercise the gate fell 42.5% → 22.4% |
| A restored clause moves the denominator, not the numerator | the re-specified control verified each mutation changed the term *before* rendering it, and discarded five: `drop_ascription` reads **45 detected of 45 scored**, falsifying its own pre-registered 45-of-50 prediction. Last cycle's 0.90 was not five missed near-misses — it was five mutations that were never mutations |
| A control's floor can be unmeetable by a correct instrument | the conformance run's perturbation control froze a 99% flip floor and measured **0.650**, voiding every `NO_COUNTEREXAMPLE_FOUND` in the run. Part is the floor — mutations that cannot be made false over the declared `Nat` carrier — and part is a real sampler miss in the same published list, and **the run has no instrument that partitions them**. 8,017 statements compile and the route serves with the void on every answer; no conformance rate exists anywhere |
| A recorded conversation can carry its own premises, and the fence is what proves it | a per-turn journal records which suppositions each answer consumed. Mutate a **cited** one and the answer must move or refuse: **58 of 58**, 30 of them by typed conflict refusal. Mutate an **uncited** one, or inject a sham, and the answer must not move **at all**: **0 flips of 42** and **0 of 60**. One flip would have meant the replayer was hashing the transcript, and the capability was pre-declared void. Replay reproduces **410 of 410** sealed turns, and tamper detection is **20/20 on each of four arms** — including an adversary who re-signs the whole file under their own key ring. Not claimed: correctness. A wrong answer replays as faithfully as a right one |
| A metric that counts successes cannot see a correct refusal | a capability-blind coin flip beat a small model **22 verified selections to 17** on a rule requiring **≤ 8.5**, and the draw was typical rather than lucky (analytic expectation **20.62**). All six of the model's `NONE` answers were **verified correct refusals** on questions with acceptable candidates available — which the blind arm, having no `NONE`, took. On nine questions written to have no answer the model selected for **zero** and the blind arm for **five**. The floor was also unmeetable: the frozen chance rate was `1/8`, the measured expectation **0.687**. The rule was scored exactly as frozen and nothing shipped |
| An obligation built from one reading compares that reading with itself | a proof-backed conformance instrument discharged **0 of 6** pilot obligations, every one rejected as trivial, because both sides of *"the evaluator agrees with the statement"* descend from **one parser's** parse tree. Handed to the checker with the triviality clause switched off, the same six were **accepted 6 of 6** — what an instrument without the clause would have published as a capability. The lane stopped before it opened, and parks behind an independent second reading as a **construction prerequisite** |
| A person's own vocabulary can be decided on the record, and a green gate can still be carrying a check that could not fail | a declaration line reaches a total function that returns exactly one verdict with exactly one deciding clause in a committed order: **14,063** inputs, **0** fall-throughs, **39/39** sealed fixtures on the seal, **8 of 8** refusal codes reached by a sweep that mutated every fixture line against an alphabet enumerated from the corpus, **0** admissions colliding with the 286-member census, **0** bytes toward a library file, **0** declared names surviving the session. Then the review: two containment detectors could not have failed (one planted a name in a temporary directory and found it), the blind control's entire registered family ceilings at **0.736842** against a **0.784211** void threshold so no member could have fired, and the served grammar example was carrying a sealed admitted symbol in the committed tree while the gate scored that vector *stopped*. Repaired, re-run, and run 1 retained as the record of what the run-1 runner scored — not as evidence that the capability was contained |
| A reader that scores half as well on nonsense is not reading | a pinned local model read served sentences blind and reconstructed the term at 0.8417 — and scored 0.5000 on scrambled surfaces, ratio 0.594 against a 0.5 voiding threshold frozen in advance. The machine-reader claim is not made; the human-reader claim has never been attempted, because a one-maintainer repository has no non-maintainer to mark a sheet blind |

Two retractions are part of the record (a too-easy test caught by external
audit; a mid-run misreading) — see ANALYSIS.md. House rule: every split
must survive a capability-blind symbolic baseline, and no single-seed
comparison is trusted.

## Repository layout

```
schema/                 Mathematical Statement Node JSON schema
data/<discipline>/      statement corpora (27 corpora, 12,777 nodes)
data_holdout/<name>/    quarantined holdouts (miniF2F 157, Goedel-Pset 1,896)
                        committed and byte-reproducible, invisible to the
                        merged graph — a holdout inside data/ is not held out
protocol/protocols.json the sealed interaction-protocol corpus, deliberately
                        OUTSIDE data/ (4 families, 7 nodes, 13 moves, 18
                        normalized keys); generated, with its own checker
scripts/
  validate_nodes.py     schema + link-reciprocity validation (merged graph)
  match_signatures.py   twins plus a separate time-reversal mirror relation
  specialize.py         general->specific edges (absorption + identities)
  decompose.py          statements as constructs of named forms + groundedness
  compose_assert.py     global ladder + live frame-local executor statuses
  controller.py         shared v0.5 state/action/verifier loop
  retrieval.py          UNKNOWN -> five-store (+ optional WordNet) RETRIEVE
                        and the executable miss chain (exact -> neighborhood
                        -> derivation -> tool -> ASK -> abstention)
  text_keys.py          closed-form key canon, token matching, overlap score
  observation_adapter.py  offline external source: a declared folder of JSON
                        observations, capped at the empirical rung
  wordnet_store.py      external OEWN JSON -> empirical lexical graph
  wordnet_eval.py       P-CF6 held-out synonym-bridge control
  conversation.py       ASK -> WAITING -> signed user reply -> resumed binding
  theory_of_mind.py     visibility-derived Sally-Anne false-belief control
  oracle_controller_demo.py  oracle proof-replay + golden-chicken baseline
  measure_compression.py concept-token compression (32.10x char-to-concept
                        at 12,777 nodes; the long-quoted 11.24x was the
                        221-node v0.6 corpus — see RELEASE-v0.15.0 limits)
  closure_worlds.py     the two registered worlds behind one 4-op contract
  closure_build.py / closure_check.py   independent builder + checker pair
  closure_corrupt.py / closure_query.py twelve-class corruption battery;
                        query a sealed closure and get a receipted answer
  provenance_graph.py   committed-bytes provenance graph (writer lineage +
                        six frozen citation rules, tagged per edge)
  retraction_radius.py / radius_recheck.py  certifier + never-saw-the-builder
                        recheck; radius_blind_control.py 100-shuffle control
  check_report_regeneration.py  do committed ledgers match their writers
                        (declared snapshots reported, not regenerated)
  serve_chat.py         OpenAI-compatible chat + Responses skins over the
                        session engine (stdlib, loopback, offline boot,
                        capability sheet); three profiles since ¶AMD-3
  build_protocol_corpus.py / check_protocol_regeneration.py  the generated
                        protocol corpus and the checker that owns it
  protocol_runtime.py   the uptake session: episode stack, one pending need,
                        append-only ProtocolUptake receipts; a move is
                        admitted only from corpus witnesses + context signals
  protocol_controls.py / check_protocol_receipts.py / run_protocol_gates.py
                        the capability-blind controls, the receipt-replay
                        checker, and the registered-run writer (refuses an
                        existing output path or a dirty/wrong-tip tree)
  symbol_ledger.py      the declaration decider: one verdict, one deciding
                        clause, totally and by default toward refusal; pure,
                        total, mutation-free, and never serialized
  build_symbol_census.py / check_symbol_census.py  the 286-member library
                        symbol census and the second program that recomputes
                        it from source rather than reading the artifact
  build_house_rules_fixtures.py / run_house_rules_gates.py /
  check_house_rules_receipts.py  the sealed fixture corpus, the registered-run
                        writer (refuses an existing output path, a dirty tree,
                        a non-strict-ancestor tip, or a moved pin) and the
                        import-independent replay checker
  realize_term.py       canonical term -> English sentence, gated by a
                        re-parse through the byte-frozen parser; --census
                        publishes R0's denominator, --term shows a receipt
  realization_lexicon.py  the reviewed lexicon loader: injectivity,
                        prefix-freeness, numeral-disjointness, all gated
  numeral_words.py      the registered numeral pair (|n| < 10^15, exact
                        decimals, Fractions as "N over M"); refuses outside
  measure_realization.py  the registered realization run and its three
                        controls; refuses (exit 3) on any prereg digest drift
  build_throughput_tasks.py  the sealed task book, computed from committed
                        artifacts and provably never run against the engine
  measure_throughput.py the client-side stopwatch (public HTTP API only)
  dump_server.py        control C1: max-rate, query-blind, scored the same
  seed_<discipline>.py  corpus generators (the authoring pattern)
experiments/
  exprgen / langgen / qagen / syngen / solvex2   synthetic-world generators
  train.py / train_span.py / train_gen.py / train_pgen.py   trainers
  pretrain_maskskel.py  masked-node pointer pretraining for analogy
  train_tactic_policy.py  27k-param Lean tactic ranker + live controls
  corpus_analogy.py     twin + specialization -> verified real quadruples
  demo_analogy_checkpoint.py  released model on fresh shallow + deep analogies
  demo_answer.py        the end-to-end demo above (self-bootstrapping)
  run_grid.py           scaling-curve grid
  visual/               the visual ground-truth oracle: deterministic SVG
                        renderer, stable-slot scene graph, controlled
                        near-miss generator, exact ablated verifier, parser
                        (no weights; the learned arms are still deferred)
  ANALYSIS.md           every result, prediction, and retraction
  data_real/            (gitignored) licensed corpus samples, user-supplied
prover/
  live_search.py        bounded PyPantograph search with real dead branches
  README.md             phase status, artifacts, and trust boundary
docs/                   design docs, release notes, BACKLOG
reports/                generated twin/specialization ledgers (committed)
```

## Setup & reproduce

Corpus tools need only Python 3.11+ (`pip install jsonschema` for full
schema checks). Experiments need the local venv:

```
uv venv .venv --python 3.12
uv pip install --python .venv/Scripts/python.exe torch numpy --index-url https://download.pytorch.org/whl/cu130
uv pip install --python .venv/Scripts/python.exe jsonschema
.\.venv\Scripts\Activate.ps1
```

Live Lean search has one additional native dependency boundary: PyPantograph
0.3.15 plus the matching Lean toolchain. They are not installed by the commands
above. Follow [`prover/FEASIBILITY.md`](prover/FEASIBILITY.md), then set the
`PYTHONPATH` and Lean-toolchain `Path` shown in [`prover/README.md`](prover/README.md)
before running `live_search.py` or `train_tactic_policy.py --live`.

Everything headline is deterministic from committed seeds — no external
data required (the `experiments/data_real/` samples feed only auxiliary
profiling and are never committed):

```
python scripts/validate_nodes.py            # 12,777 nodes / 27 corpora green
python scripts/check_report_regeneration.py # committed ledgers match writers
python scripts/match_signatures.py          # twin ledger
python scripts/specialize.py                # specialization edges
python scripts/oracle_controller_demo.py    # one loop: 3 Lean replays + 3 story beats
python scripts/retrieval.py                 # exact five-store lookup then POINT
python scripts/retrieval.py quickening --wordnet data_sources\archives\english-wordnet-2025-json.zip
                                            # (the harness itself now finds the
                                            # manifest-pinned archive unaided)
python scripts/closure_query.py reports/closures/story.golden_chicken.closure.json target.bytes
                                            # ask the sealed closure; REACHABLE
                                            # routes replay through the verifier
python scripts/retrieval.py --chain "ALWAYS(IMPLIES(PLANTED(ELEMENT), EVENTUALLY(DISCHARGED(ELEMENT))))"
                                            # walks the miss chain: exact and
                                            # neighborhood miss, derivation answers
python scripts/retrieval.py --chain --observations path\to\notes note.tide_gauge_2026
python scripts/wordnet_eval.py data_sources\archives\english-wordnet-2025-json.zip
python scripts/conversation.py              # two-turn golden-chicken clarification
python scripts/theory_of_mind.py            # Sally looks in basket; world says box
python scripts/realize_term.py --census     # 8,586 of 12,777 parseable (67.2%)
                                            # -- 2,172 before the two glyphs
PYTHONIOENCODING=utf-8 python scripts/realize_term.py --term "x >= 1"
                                            # "variable zero is at least one";
                                            # newly reachable since v0.19
python -c "import json; v=json.load(open('experiments/foreign_voice_rate2.json',encoding='utf-8'))['verdicts']; print(v['overall'], v['voided'])"
                                            # prints: FIRES ['C-V3<U+2032>']
                                            # (set PYTHONIOENCODING=utf-8 on
                                            # Windows or the prime glyph raises)
                                            # v0.20's successor run; the line is
                                            # served because this reads FIRES.
                                            # v0.19's foreign_voice_rate.json is
                                            # retained exactly as it read (VOID
                                            # ['C-V4']) and the two are never
                                            # blended
printf 'suppose n = 4\n' | python scripts/harness.py
                                            # the supposition RENDERS. It is not
                                            # declared as an Assumption record:
                                            # this CLI attaches no ledger, only
                                            # session_recorder.py does
python scripts/replay_session.py experiments/sessions/v021-p08.json
                                            # 9 of 9 turns reproduced offline,
                                            # no key needed; v021-s03.json
                                            # instead refuses stale-environment,
                                            # which is the pin fence working
PYTHONIOENCODING=utf-8 python scripts/realize_term.py --term "1 + 1 = 2"
                                            # one sentence and its receipt
python scripts/measure_realization.py --out realization_rate.repro.json
                                            # the registered run, byte-identical
                                            # to experiments/realization_rate.json;
                                            # exit 3 and writes nothing if any of
                                            # the five preregistered digests moved
python scripts/check_protocol_regeneration.py  # the protocol corpus regenerates
                                            # byte-identically (into a temp dir,
                                            # never into the repo) and every
                                            # frozen prereg digest still holds
python scripts/serve_chat.py                # the chat endpoint on 127.0.0.1:8377
curl -s http://127.0.0.1:8377/v1/capabilities            # the capability sheet
curl -s http://127.0.0.1:8377/v1/chat/completions -H 'Content-Type: application/json' `
    -d '{"model":"corollary/kernel","messages":[{"role":"user","content":"owns x ^ 2"}]}'
curl -s http://127.0.0.1:8377/v1/chat/completions -H 'Content-Type: application/json' `
    -d '{"model":"corollary/protocol","messages":[{"role":"user","content":"hello"}]}'
                                            # the same four bytes: refused on
                                            # corollary/kernel, a verified
                                            # greeting ENTER on the protocol door
python scripts/measure_throughput.py --system kernel --url http://127.0.0.1:8377 `
    --half A --out halfA.repro.json         # the stopwatch on the development half
                                            # (half B is sealed and refuses without
                                            # --registered; counting useful tokens
                                            # needs the digest-pinned tokenizer named
                                            # in experiments/throughput_baseline.json,
                                            # and refuses rather than approximating)
python prover/live_search.py                # live Lean search + projection ablation
python experiments/train_tactic_policy.py --live  # learned vs strong blind order
python experiments/corpus_analogy.py --out experiments/results/corpus_analogy_repro.json
                                             # grounded rows + trivial blind baseline
cd experiments && python -m visual.genvisual adjudicate --n 240 --seed 11
                                             # visual oracle: P-VO1..P-VO7
python -m unittest discover -s tests -v     # controller contracts + vacuity checks
# 1,827 tests, 0 failures, 3 skipped at v0.18.0 -- 6h42m serial (24,117.3s),
# green on the first run; test_write_stage still the bulk of it. Receipts:
# reports/test_gate_v018/ (baselines: test_gate_v017/ incl. its five
# pre-green runs, test_gate_v016/, test_gate_v015/). v0.18's new modules:
# test_realize_term (44), test_realization_lexicon (37),
# test_measure_realization (26); test_serve_chat 68 -> 74.
# 2,106 tests, 0 failures, 5 skipped at v0.19.0 -- 6h03m serial (21,767.5s),
# green on the first run, second cycle in a row. Receipts:
# reports/test_gate_v019/ (baselines: test_gate_v018/, test_gate_v017/
# incl. its five pre-green runs). The 5 skips: 3 standing environment
# skips + test_transliteration's 2 slow-regeneration cases, hand-run
# green (44/44, 180s) before the gate.
# 2,326 tests, 0 failures, 5 skipped at v0.20.0 -- 6h04m serial
# (21,828.9s) at tip 3dc26d0, green on run 2. Run 1 (6h02m) was red by
# three: one moved provenance pin counted twice, and one real defect --
# the analogy serializer floating the 76-digit exact literal -- fixed
# with the suite test as its regression test. Both runs' receipts:
# reports/test_gate_v020/ (runs.md, run1-red.log, run2-green.log).
# v0.20 adds seven new modules (test_conform, test_conform_prereg,
# test_conform_register, test_cv4_replay, test_grouping_agreement,
# test_grouping_canonical, test_machine_reader) and grows thirteen
# existing ones.
# 2,632 tests, 0 failures, 5 skipped at v0.21.0 -- 6h47m serial
# (24,393.8s) at tip 7692220, green on run 3. Run 1 (2 fails) was one
# missing amendment: a lane moved evaluate.py, fed the throughput book
# and not the conformance prereg -- repaired by the retirement-chain
# mechanics, third exercise. Run 2 (1 fail) was the append-only proof
# meeting its second layer: the reversibility test peeled amendments
# but not retirement markers; the property held, the test's model was
# one layer shallow. All three runs' receipts:
# reports/test_gate_v021/ (run1-red, run2-red, run3-green). This cycle
# adds five wholly new modules -- test_conform_ce3_supplement,
# test_plain_input, test_session_ledger, test_session_prereqs,
# test_witness -- and grows several existing ones.
# 2,789 tests, 0 failures, 5 skipped at v0.22.0 -- 6h12m serial
# (22,307.8s) at tip 85515e9, green on the first run. Receipts:
# reports/test_gate_v022/.
# 2,852 tests, OK (skipped=5) at v0.23.0 -- 9h04m serial (32,646.0s) at
# tip 867ad5c, green on run 2. Run 1 was red on a stale CR-P0 seal plus
# eleven errors from a verbose suite log written INSIDE the tree
# working_tree_digest hashes -- log outside the hashed tree. Receipts:
# reports/test_gate_v023/ (runs.md, run1-red.log, run2-green.log).
# 2,986 tests, OK (skipped=5) at v0.24.0 -- 6h15m serial (22,504.4s)
# at tip d1e37b9, green on the final launch. Run 1 was red by exactly
# three, all instrument: a frozen replay_path group drifting under
# AMD-3's own registered edit (the dated-amendment/retirement mechanic
# extended from prereg rows to freeze groups), an --allow-dirty
# rehearsal counting itself as registered, and a B7-pending assertion
# frozen in pre-artifact shape -- fixed in cf5cba5, registry re-sealed
# (d3d9bdc6) and the cold reading re-attested BEFORE any re-run. One
# near-green run killed by the operator at 2,950 ok / 0 reds is
# retained honestly. v0.24 adds four wholly new modules --
# test_protocol_corpus, test_protocol_runtime, test_protocol_controls,
# test_protocol_gates -- and grows test_serve_chat and
# test_cold_receipt. Receipts: reports/test_gate_v024/ (runs.md,
# run1-red.log, run2-killed-partial.log, run3-green.log).
# 3,281 tests, OK (skipped=5) at v0.25.0 -- 6h47m serial (24,437.2s)
# at tip 8b90821, green on run 2 of two. Run 1 (e66de24) was red by
# exactly three, all of them a rule narrower than its subject: a
# retirement-chain strip regex that required a marker to be followed by
# "}," and so missed one appended as a row's LAST key; a B5 disclosure
# sweep that counted experiments/.venv/** because the runtime exclusion
# matches .venv only as a ROOT prefix, and that asserted a live re-run
# against the REGISTERED run's shape; and a citation sweep that re-pinned
# a line number inside a clause a prereg freezes verbatim. Fixed at
# 8b90821, registry re-sealed earlier at 2b61a3e (a4f38d55) and the cold
# reading re-attested at e66de24 BEFORE the re-run. Both runs scored the
# same 3,281 tests. v0.25 adds four wholly new modules --
# test_symbol_ledger, test_house_rules_fixtures, test_house_rules_run
# (133 alone) and test_big_op_disclosure -- and grows
# test_conform_ce3_supplement, test_echo_population_audit and
# test_transliteration. Receipts:
# reports/test_gate_v025/runs.md -- logs OUT of the tree by a published
# finding, attached to the release as assets and pinned by digest.
# v0.26.0 passed on run 3 at 03f4ef0. 3,322 tests, five skips, 22,109.265s.
# See reports/test_gate_v026/runs.md for both repairs and all three runs.
cd experiments
python demo_answer.py                       # the demo (self-bootstraps)
python solvex2.py --out-dir data            # regenerate any dataset
python train_span.py --arm struct --task-prefix solvex2 --positions tree `
    --data-dir data --out results/repro.json   # re-verify the 1.000 result

# after: gh release download v0.6.0 --pattern depth-address-recurrent-s0.pt --dir results
python demo_analogy_checkpoint.py --checkpoint results/depth-address-recurrent-s0.pt
```

On Windows consoles set `PYTHONIOENCODING=utf-8` for the matcher scripts
(skeleton output uses `⟨⟩`).

## Design documents

- `docs/DESIGN-concept-tokens.md` — the model vision: concept vocabulary,
  extrinsic lexicon, composite tokens; milestone status updated per results
- `docs/DESIGN-linguistic-twins.md` — grammar as another discipline corpus:
  modifiers as recursive operators, questions as equations, languages as
  twins of one interlingua
- `docs/DESIGN-language-as-structure.md` — text analysis/creation as the dual
  of prove→pretty-print; terms + linearize, not string templates as law;
  WordNet as lexicon only
- `docs/DESIGN-epistemic-ladder.md` — seven epistemic rungs, each with a
  closed form; status is symbolic, never learned
- `docs/DESIGN-frames-and-retrieval.md` — fiction as scoped premises;
  retrieval as an UNKNOWN-triggered action
- `docs/DESIGN-cognitive-frames.md` — theory of mind, reference frames,
  relational frames, provability, masked structure, and WordNet
- `docs/DESIGN-affect.md` — source-qualified emotion maps, attributed
  belief/story claims, and narrative obligations; weights may propose but do
  not certify affect
- `docs/DESIGN-interactive-harness.md` — microkernel agent OS: live session
  over registered subsystems, WAITING as ask-channel, boot capability matrix,
  optional Chat Completions skin; not a demo slash-menu
- `docs/DESIGN-visual-structure.md` — the parse-first multimodal plan:
  formula/diagram twins, SVG structure, and a pixel control. Its oracle layer
  is built (`experiments/visual/`); P-V1–P-V4 stay registered until the
  learned arms run
- `docs/DESIGN-compile-before-query.md` — shipped at v0.15: compile a
  complete small possibility space before choosing a target, then return a
  replayable path or an exact negative within the declared bound; the two
  sealed closures in `reports/closures/` are its evidence
- `docs/DESIGN-retraction-closure.md` — adjudicated at v0.16: retraction
  as an operation with a receipt. Built, independently rechecked, and
  voided by its own gate on precision; the instruments and ground truths
  survive unscored, and the §3 correction + §6a registration are the
  worked example of a design auditing itself
- `docs/DESIGN-grounded-throughput.md` — **measured at v0.17** (maintainer
  redirect, 2026-08-21): the knowledge graph served through an
  OpenAI-compatible chat API by a microkernel of small programs and
  optional small models, with a preregistered claim that grounded,
  receipt-bearing answer tokens arrive many-fold faster than a language
  model can generate them. T1–T7 adjudicated on one registered run of a
  sealed 119-task book; both blind controls read 0.0. The protocol subset
  is pinned in `docs/SPEC-chat-completions-skin.md`
- `docs/DESIGN-sans-template-rendering.md` — **measured at v0.18**: the
  kernel says its own structures in open English, each sentence gated by
  re-parsing back to the exact term it renders through a byte-frozen
  parser that never saw the realizer. R1 fired at 0.9991 over the 2,172
  terms parseable **at v0.18**; R2 clean; all three controls read out.
  Five of its own sentences were corrected by measurement, four before
  implementation. The parseable denominator moved to 8,586 at v0.19 —
  that 0.9991 is the artifact of record for what was measured under the
  **retired** parser, declared historical in writing rather than re-run
- `docs/DESIGN-foreign-voice.md` — **measured at v0.19, and VOID**: render
  the statements the parser *cannot* read by borrowing a lexicon, and gate
  the result with the already-pinned external Lean checker rather than a
  parser this project owns. Every B-gate fired — including 100 of 100
  sealed hand-renderings reproduced byte-identically, and identity 2,313
  of 2,313 — and then **C-V4 voided the reading** at `drop_group` 0.80
  against a 0.90 floor, so **the line is not wired** and that identity
  rate never travels without the void. Its headline artifact is the
  **register**: a frozen, digested inventory of the 1,878 statements the
  system cannot say, in two buckets that are never summed — 1,706 a
  budget a maintainer can lift, 172 a design consequence this cycle owns
- `docs/DESIGN-voice-completion.md` — **v0.20 item 2, maintainer-directed**
  (2026-08-24): the withheld voice ships, and the repair is structural
  rather than tighter bookkeeping. The renderer emits a grouping word only
  where precedence demands one, so the redundant-bracket variant that voided
  C-V4 **stops being constructible** — measured read-only before being
  chosen: 620 of 6,063 bracket pairs are redundant, 15 of the 100 sealed
  renderings change, and every grouping-pair deletion over the whole covered
  set is detected, 5,228 of 5,228. C-V4′ is re-specified with C-R2's missing
  clause, its drawn **id lists** pinned rather than its seed, and **C-V3′,
  a machine blind reader**, replaces a control that was ABSENT because a
  single-maintainer repository has no non-maintainer. The human-reader claim
  stays not-made. If the fresh run voids again, the voice stays withheld and
  v0.21 inherits it
- `docs/DESIGN-session-ledger.md` — **measured at v0.21, and SERVED**: the
  session as a first-class object, a committed replayable per-turn journal
  whose answers cite the assumptions they consumed. **R1 HOLDS** — B2 410/410,
  B4 58/58, B5 0/60, B6 0/42, B8 20/20 on four tamper arms, B12 410/0, B13
  20/20 against a floor of 16. **B1's first clause MISSED** (the replayer was
  committed before the seal) and is published unreinterpreted. The claim is
  exactly *"recorded sessions replay, and conditional answers name the
  assumptions they consumed"* — reproducibility, never correctness — and §12's
  statelessness suspension ended at that gate by its own verdicts
- `docs/DESIGN-plain-input.md` — **maintainer-seeded, adopted, built, and
  FAILED at v0.21 as slice 2**: plain text enters, a small model proposes
  candidate interpretations, the kernel verifies them, and the **hidden
  variable** — the assumption an answer is predicated on — is named rather than
  silently assumed. **R2 FAILS.** The capability-blind arm made 22 verified
  selections to the proposer's 17 on a rule requiring ≤ 8.5, because the frozen
  metric **cannot see a correct refusal**; and G9 is NOT MET, because the
  silent binding it aimed at lives one row upstream in the resolver (13 of 30).
  Nothing is served. Its §8 carries four append-only notes recording which of
  the design's own sentences the run measured false — including §4's finiteness
  argument, killed by P1
- `docs/DESIGN-witnessed-conformance.md` — **written, reviewed, piloted and
  STOPPED at v0.21**: replace sampling with a discharged obligation — a
  checker-signed lemma that the compiled evaluator and the statement agree over
  a declared domain. **0 of 6 pilot obligations discharged**, every one
  rejected as trivial, because both readings descend from one front-end's
  parse. The counterfactual is the evidence: with the trap removed the checker
  accepted 6 of 6. Census 66 → 45 → 42 → 38 → **37**, the 60-name manifest
  withdrawn under its own rule. **Parks behind an independent second reading of
  the statement as a construction prerequisite**, not a residual
- `docs/DESIGN-handles.md` — **design only, the v0.22 course's selection**
  (2026-08-26): reachability as a property of what a statement *says* and how
  mathematicians name its parts, not of the string above it in a file. Rebuilt
  twice under adversarial review — the premise corrected (two committed
  non-title indices already exist and resolve the motivating phrase), the
  sources cut to the three with committed producers. Its honest expected
  headline is the **census**: indicative specific-handle coverage is near
  **~2%**, and the stop clause makes *"the ingested library is effectively
  nameless; the naming layer must be built, not indexed"* a first-class result
- `docs/DESIGN-block-vocabulary.md` — **adopted, built, measured, and
  parked BY NUMBERS at v0.19** (§3e), which is the full lifecycle a
  maintainer's no-silent-disposal instruction is owed. Scoped to one
  question — is the unified dictionary a real object, or two existing
  objects wearing one id space? — against three baselines pre-registered
  from its own concessions. It beat one, and that one was declared in
  advance to be an arithmetic restatement; retrieval lost on both legs at
  once and the term layer read 6.91× against 8.44×. Answer: **two
  existing objects wearing one id space** (0.9981 against two indexes
  carrying one tag bit). Untested by any baseline and named for a future
  unpark: append-only, path-independent growth
- `docs/DESIGN-ledger-first-claims.md` — parked whole (course-chosen,
  review-hardened, preregistration-ready): claims are emitted, not
  written — published quantitative sentences become generated artifacts
  of typed citations, with the voided scan demoted to a completeness
  linter
- `docs/blog/` — accessible project narratives, including the v0.8 story
- `docs/RELEASE-v*.md` — release notes; highest version is current
- `docs/DISCOVERIES.md` — the human-readable findings ledger
- `docs/BACKLOG.md` — recorded friction, each item with its evidence
