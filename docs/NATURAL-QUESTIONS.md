# One conversation with Corollary

Run `python chat.py` on current main. The older `python experiments/scale_chat.py`
command enters the same session. `--demo` replays the running example and
`--compare` shows interpretations of scaling and word problems. The published
v0.26.0 checkout predates this interface.

## What works together

| Ask or say | What supplies the answer |
|---|---|
| “Call me Jo.” “What do you remember about me?” | A session record of volunteered names, self-descriptions, preferences and supported activity reports. |
| “I can run 20 miles a day.” “I've been running for 3 days. How far have I travelled?” | A rate and interval with exact arithmetic. Ability alone leaves the result conditional. Answer the confirmation immediately if it was your actual average. |
| “What's density?” “How are speed and density related?” | Named entries in the authored library and the roles and exponents in parsed formulas. |
| “If distance doubles, how does speed change?” | A symbolic reading and, when installed, a tiny learned proposal over the same anonymous cues. One calculator executes the accepted interpretation. |
| “Why?” “How did you work that out?” | The basis for the preceding reply, including assumptions, conversions or a formula reference when available. |
| “What are you running?” “Can you see me?” | The actual reader configuration and the limits of the session. No sensors or device access. |
| Open conversation with `local on` | An existing local Ollama installation with `qwen3:4b-instruct`. This is a separate general language model. Its generated prose is marked **Local**. |
| “How much flour for my batch?” followed by an imagined choice and a question about the assistant's portion | A word problem needs actual amounts. The tiny readers can propose a product or ratio. Local mode can also interpret the quantities and a hypothetical choice. The program does the arithmetic. |

### Teach a term during chat

Try `python chat.py --concepts --compare` with the
[three replay checkpoints](DESIGN-concept-chat.md#reproduce).
For example, “A ralgup is a tiny purse that holds a maximum of
6 coins.” Then “So far I've collected ten ralgups.” That gives a
capacity of 60 coins. “They're mostly empty, just two coins apiece.”
gives 20 coins with room for 40 more. “Tell me again what a ralgup
is.” retrieves the definition. Ask “Why?” immediately after a
calculation for the sources and arithmetic.

This reader learns a session-specific definition by copying a name,
a unit and a positive integer from your message. It supports up to
64 single-word terms per chat, regular plurals in `s`, a single rate
per term and equal contents per item. It can fail on everyday phrasing.
A later message can change the count or fill. A count change clears
the old fill. A conflicting definition preserves the original.
After a detour use the name again. `reset` clears the definitions.
The feature is optional and works alongside `--facts`. Enabling local
generation separately can expose recent turns to Ollama.

### Teach a condition

With [three additional ordered checkpoints](DESIGN-conditional-relationships.md#reproduce)
the same `python chat.py --concepts --compare` session can also learn
when a term applies. Here is an example from the blind test.

> A neldin can hold a maximum of eight tokens.
>
> Once a neldin contains at least four tokens, it's a vaskel.
>
> The three neldins here contain three, four and seven tokens.

Items **2 and 3** qualify. Try “My neldins hold 4, 3, 3 tokens.”
Only **item 1** now qualifies. “Why?” explains each decision.
The reader can miss an unfamiliar sentence. Check the definition
and rule it repeats. It uses the current contents, so a label can
stop applying when the contents change. It keeps a conflicting
rule out of memory if it recognizes the conflict. To try a different
rule for the same label, start with `reset` and teach it again.

### Describe objects out of order

With the [object checkpoints](DESIGN-object-quantities.md#reproduce)
installed, start fresh in the same `--concepts` chat.

> A ruvet is a small jar that takes up to eight pearls.
>
> A ruvet becomes a stenwick when it contains exactly four pearls.
>
> Of my ruvets, the third has 3 pearls, the first has 4, the fourth has 4 and the second has 8. Which are stenwicks?

**Items 1 and 4** qualify. Ask “Why?” to see the counts in object
order. The reader can use positions first through sixth. Give all
the amounts together and use an explicit number for an empty item.
If it asks for clarification, repeat the full report with zeros.
Changing one object by itself is still a research goal.

### Distinguish a claim from a rule

With the [claim checkpoints](DESIGN-claims.md#reproduce) installed,
start a fresh `python chat.py --concepts --compare` session.

> A mivlet is a box that holds six beads.
>
> Ida told Leo a full mivlet is a tork.
>
> Ida was told by Leo a full mivlet is a tork.
>
> Maybe a full mivlet is a tork.
>
> I never said a full mivlet is a tork.
>
> A mivlet is a tork when it isn't full.
>
> My mivlets hold 0, 6 and 3 beads.

The first speaker is Ida and the second is Leo. Neither report
teaches the rule. Uncertainty and denial leave it unset too. The
last rule counts the empty and partly filled boxes, items **1 and
3**. The trace should say `paired` on the rule turns. Attribution
is for the current turn only. Chat can still misread a quotation,
so check the source with “Why?” immediately after an answer.

### Use a local notebook

With the [ordered weights](DESIGN-source-rates.md) installed, run
`python chat.py --facts examples/rates.json --compare`. For example,
“How many sheets for 8 posters?” gives 14 sheets. “Why?” shows the
7 sheets per 4 posters assumption and its location in the file. The
model selects the direction. Code supplies the units, fraction and
source. Treat the direction as a suggestion.

Copy [the example](../examples/rates.json) to make your own UTF-8
JSON file. Use a short printable source title and up to 128 distinct
pairs of word labels in 64 KiB. Each `per` units of `item` takes
`amount` units of `resource`. Use positive integers up to 100,000,000.
Choose the file at startup. Editing it takes effect on the next launch.
The reader cannot open arbitrary documents or search the web.

Name both units as written in the file and give one positive integer
to start. Small number words through twelve and “dozen” also work.
A follow-up can give a new count or reverse direction. “Why?” preserves
the active row. A detour generally drops that context and `reset`
keeps only the loaded file. The calculation is conditional on your
source. A question about six eggs doesn't say how many you own.
If you enable local generation, later turns can send recent answers
including source details to Ollama.

### What gets remembered

Try “I'm a baker.” Then ask “What do I do for a living?” I can quote
the description you gave me. I need a direct statement about work to
know you do it for a living. You can correct a misspelling on the
next turn or give me a new name at any time with “Call me …”.
`forget my name`, `forget my job` and `forget my preferences` clear
the corresponding records and the recent text available to local chat.
Up to four preferences are kept. To clear all records, use `reset`.

The session holds one interval per activity for running, walking, cycling,
driving and reading. It can convert minutes and hours, or days and weeks.
A day of running doesn't specify how many hours were spent running.
Hypothetical questions with a rate and duration keep a working plan
separate from reported history. Say the rate on its own first to remember
it as a report. A new topic
cancels an unanswered offer.

Try “If I walk 50 miles a day, how far could I walk in 50 days?”
Then “What if I took a break every third day?” gives 1,700 miles.
“Scratch that. What if I only travel at half pace?” removes the
breaks and assumes the same walking time a day, giving 1,250 miles.
“What if I only walk half as many days?” keeps the current pace
for 25 days, giving 625 miles. At the original pace it gives 1,250.
Ask “Why?” to inspect the assumptions. Check the stated rate and
duration after a missed correction. The old plan can still be active.

`local on` lets the client send a turn, up to four recent exchanges,
session facts, the active example and an imagined share to an existing
service at `127.0.0.1:11434`. This can
include earlier messages. The service has its own handling of requests.
The client starts no server, downloads no weights and offers the model
no tools. Its prose can be wrong. The model can propose quantities and
preferences in an example. The program checks the proposal and performs
the calculation. The model cannot write personal facts or execute actions.
Use `local off` to stop general generation.
`reset` forgets the session on the client and keeps the chosen settings.
`quit` exits. The chat writes no transcript.

### A whole and an imagined share

Run `python chat.py --local --compare`. Give a total and a rate, for
example “I'm baking 64 cookies. It calls for 3 eggs for every dozen
cookies. How many eggs do I need?” The intended reading is
`64 × 3 ÷ 12 = 16 eggs`. Invite Corollary to choose a portion. Try
“Assume you want 12 cookies” and “How many eggs will be needed for
your cookies?” The result for the portion is `12 × 3 ÷ 12 = 3 eggs`.
“What were we talking about?” still shows the full calculation.

The word problem reader recognizes digits and the external word
`dozen`. The local language model can select roles and units for a
three-quantity problem, choose an offered portion and interpret a
reassignment. **Local reading** indicates where it supplied a different
interpretation or the tiny readers abstained. A calculation can be
exact for the wrong interpretation. Check the displayed expression.
Generated small talk may lose a reference or be filtered out altogether.
`reset` clears both the problem and the choice.

### Where the experiments fit

`python chat.py --compare` without `--local` enables a read-only
[reference preview](DESIGN-reference-context.md) for unmatched turns.
With all three `reference-context` checkpoints installed it can quote
an earlier statement and suggest who it concerns and whether it was
reported or hypothetical. It reads up to four recent exchanges.
The speaker of the quoted line comes from chat history. An imagined
assignment can concern a different person. A proposed interpretation
never becomes a personal fact. On a fresh checkout with PyTorch, run
`python experiments/train_reference.py` once to build these three files.
The more experimental longer-context models did worse on the live
comparison and stay outside the chat.

The [published checkpoints](CHECKPOINTS-v0.26.0.md) cover three readers
and three seeds each. Only `experiments/results/natural_reader_v2.pt`
(seed 11) is used for ordinary change questions, loaded on first use.
Missing weights or PyTorch leave the rules in charge. A valid single
rule interpretation can then execute directly. Type `status` for the
current configuration. Only the explicit `--legacy` experiment can
train a missing reader from the chat command.

With `python chat.py --compare`, the [new edit reader](DESIGN-rate-grammar.md)
can also preview a change to an active plan. It uses the local
`experiments/results/rate-grammar/gru-11.pt` if installed. The symbolic
editor controls the working plan. A preview can be wrong.
These experimental weights are separate from the v0.26.0 download.
To create them on a fresh checkout with PyTorch installed, run
`python experiments/train_rate_grammar.py` once. The independent
[first operand study](DESIGN-word-problem-pairs.md) is offline. Its
[conversation follow-up](DESIGN-quantity-revision.md) uses separate
weights in `experiments/results/quantity-identity/`. The three mixed
readers must agree to supply an expression directly. When installed,
the three alignment readers can veto an edit. Missing weights leave
local interpretation available with `--local`. Chat never trains these
weights. See the study for setup and measurements.

The separate [timer study](DELAYED-CORRECTIONS.md), [transfer trials](TRANSFER-RESULTS.md)
and [corrected-request protocol](DESIGN-corrected-requests.md) are research.
Chat never schedules a timer or treats a simulated receipt as evidence
of a real action. The developer server in `scripts/serve_chat.py` exposes
its own protocol. The other demo programs reproduce experiments. You
do not need to launch them to use chat.

See [measured behavior and misses](CHAT-RESULTS.md). Unrestricted phrasing
and reliable world knowledge remain open problems.

## Inspecting the scaling reader

> I ran twice as far and took 50% more time. How did my average speed change?

Both readers select **distance × 2** and **time × 3/2**. Speed rises by
about 33.3%. Try a correction without repeating the first sentence.

> Actually, make the time 25% longer.

The distance is still doubled. Time now scales by 5/4 of the original.
The result is **8/5 of the original speed**, a 60% increase. “Why is that?”
shows the source equation and the assumption about elapsed time.
“Would that also work for density?” transfers distance to mass and time
to volume, then checks the density formula.

### Correct part of an answer

> What happens to force if mass triples and acceleration doubles?
>
> What if we just tripled the mass?

The original force is multiplied by six. “Just” could mean the other
input should go back to normal. The chat shows both parts of the
proposed correction. Say **yes** and force becomes three times the
original. Say **no** and the last accepted answer stays at six times
the original. An unrelated next turn discards the offer. A different
amount uses the usual edit rules.

If you ask to cut a revised value in half, the chat may ask which
value you mean. Give the complete change relative to the original
amount. Some requests still need a restatement. The [follow-up
study](FOLLOW-UP-RESULTS.md) separates the released binder, an offline
correction model and the confirmation rule used here.

### Other follow-ups

- If the result is missing, try “What if the mass doubles?” and answer
  the follow-up with “density”. A correction like “make that 25% more”
  can reuse a single changed input.
- A question that names a new result starts a new example. Follow-ups
  without a result edit the last accepted example. Each multiplier is
  relative to the original amount. “Keep the volume fixed” removes that
  change. Use `reset` for a fresh question and `laws` for supported names.
- To keep an earlier multiplier, name it explicitly. Try “If mass
  triples and volume quadruples, what happens to density?” Then say
  “Actually, the volume only doubles, keeping the revised mass.” The
  corrected density is 3/2 of the original. “Only the volume doubles”
  by itself starts from the original mass and gives 1/2. The reader
  accepts one such reminder at the start or end, separated by a comma.
  Conflicting instructions can lead to a clarification.
- “Call the radius reach” teaches a name for this session. “What happens
  to the area of a circle if I triple reach?” gives nine times the area.
- With both readers loaded, agreement gives a direct answer. One proposal needs a yes or no.
  Conflicting proposals require a choice. A proposal expires on the next
  turn. Check the named inputs even when both readers agree. They share
  vocabulary, number interpretation and some correction rules.
- The scaling reader covers proportional changes with positive
  multipliers. It does not handle arbitrary conversation, inverse problems
  or unit conversions. A missed adjective, an ambiguous pronoun or an
  unrecognized condition can still change the answer. Unmentioned inputs
  stay fixed. Ask “why” for the assumptions behind a calculation.
- “What was the last multiplier?” restates the most recent accepted
  scaling result. A pending suggestion cannot replace that answer.

## Change your mind without starting over

> What happens to kinetic energy if mass triples and speed doubles?
>
> Undo that.
>
> I meant the speed.

The first result is 12 times the original. Since two inputs changed,
the chat asks which one. With the change to speed removed, the result
is three times the original. Try “Actually, scratch the bit about
tripling it” instead of “Undo that” in a fresh example. The remaining
speed change gives four times the original. Two tripled inputs require
a name. `reset` clears the references and any aliases you taught it.

The words “Explicit correction” in comparison mode mean a shared
rule matched an edit to a previously accepted input. That edit earns
no learned-reader credit. On the [two earlier samples](TRANSFER-RESULTS.md)
chat handles nine clear withdrawals directly and three more with
confirmation. Four remain unresolved, including “My bad, the speed
doesn't double.” The person might mean to replace that multiplier
with a different one.

## Where does the tiny model win?

Run `python experiments/compare_natural.py --show` to see the differing
outcomes, the original questions and the expected changes. This reads
the saved results without training. The live chat has since been revised.

On the first two samples, one training run correctly handled a retraction
about mass (A29) and another handled its counterpart about speed (A30)
where the symbolic rule failed. No run solved both. On the fresh third
sample **no seed gave a correct reading that the strongest rule missed**.

| Frozen third sample | Correct | Wrong | Missed solvable question | Declined unclear question |
|---|---:|---:|---:|---:|
| Symbolic scope rules | 15 | 7 | 10 | 8 |
| Nearest input | 13 | 5 | 14 | 8 |
| Local word order | 10 | 5 | 17 | 8 |
| Tiny, seeds 11 and 23 each | 13 | 5 | 14 | 8 |
| Tiny, seed 47 | 12 | 4 | 16 | 8 |

**What the difference looked like.** In C25–26 a cyclist chose between
two routes. All three learned readers asked for clarification while the
rules incorrectly changed both distance and time. In C21–22 a speaker
corrected the radius multiplier of a sphere. The rules used the correction
and every learned reader abstained. The nearest-input control matched
the two stronger learned runs in total correct and wrong answers.

The same AI-authored questions were reused across seeds. The score requires
the right output and every intended input change. It gives no credit for
accidentally getting the same number. The [measurements](../experiments/ANALYSIS.md)
and [predictions](../experiments/natural_predictions.md) distinguish these
frozen comparisons from the practice questions used to repair the chat.

## What is being tested?

The [shared reader](../experiments/natural_language.py) resolves names,
exact amounts, output and explicit references before masking. The
[19,569-parameter GRU](../experiments/natural_model.py) sees anonymous
grammatical cues. It assigns each proposed change to an input position
or drops it. The [rules](../experiments/natural_rules.py) solve the same
assignment problem. Both feed the same [calculator](../experiments/scale_chat.py)
and 20 formulas. A successful calculation proves nothing about whether
the chosen inputs match the speaker's intent.

An [offline Lean check](../experiments/scale_proof/README.md) verifies
the algebra of two positive rational ratios and rejects two incorrect
contracts. Its scope stops at the formula. It does not certify an English
reading, the Python program or the applicability of a physical law.
See [the earlier experiment](SCALING-QUESTIONS.md) for the research context.

## Optional local fallback

With Ollama already running on loopback and `qwen3:4b-instruct` present,
add `--assist` to ask it for a proposal if both readers abstain. The
program sends the unread text, last accepted change map, allowed names
and candidate factors to `127.0.0.1:11434`. It uses
[Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs).
It starts no service and downloads no model. A cold start can time out.
A local service may have its own logging settings.

The helper can suggest direct formula inputs only. The code rejects
unexpected names and factors and always asks before accepting a plan.
For example, a round pizza 18 inches across instead of 12 has a radius
factor of 3/2, giving an area factor of 9/4. In a local CPU smoke test
the helper proposed that mapping and declined two other examples.
It can still select the wrong formula. The helper has no role in either
benchmark or in the twelve two-turn regression examples.

## Reproduction

```powershell
python experiments/compare_natural.py --show
python experiments/scale_chat.py --compare --demo
python -m unittest tests.test_natural_chat tests.test_natural_rules tests.test_scale_assist tests.test_scale_chat tests.test_scale_laws
python experiments/scale_proof/check.py
```

To measure the current code, run
`python experiments/compare_natural.py --report current.json.tmp`.
The runner trains three seeds and saves seed 11 locally. The historical
snapshots are `ebbe2d8` (A and B) and `4bad50e` (C). Use the runner in
the respective snapshot to reproduce that round. Each version has its
own default test files. Optimizer and device variation can change the
results. The original 14,405-parameter chat remains available via `--legacy`.
