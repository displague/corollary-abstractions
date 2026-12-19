# What did the small model contribute?

This describes the original reader, now available with `--legacy`.
See [natural questions](NATURAL-QUESTIONS.md) for today's default.

A 14,405-parameter reader can interpret a question, use a name you just
invented, and hand the resulting assumptions to a symbolic calculator.
It answered two more questions directly than a simple word-order rule on
one small evaluation. **Once we include interpretations offered for
confirmation, the rule and the reader tie.** Longer paraphrases remain a
major weakness.

## Try it locally

From the repository root with Python and PyTorch installed, run
`python experiments/scale_chat.py --legacy`. The first run trains seed 11 locally
if the checkpoint is missing. Use `--demo` for a scripted session. This
experiment has no server, network calls, or durable conversation history.

```text
> If mass doubles and volume triples, what happens to density?
With mass × 2, volume × 3, density falls to 2/3 of its original value.
> Does that transfer to molarity?
The same scaling applies if we map mass to moles and volume to volume.
With moles × 2, volume × 3, molarity falls to 2/3 of its original value.
> Does that transfer to speed?
The same scaling applies if we map moles to distance and volume to time.
With distance × 2, time × 3, speed falls to 2/3 of its original value.
> What if I halve the time instead?
With time × 1/2 and distance fixed, speed doubles.
```

Try **Why?** to see the equation, source statement, multiplier and
assumptions. **Laws** lists the 20 output names and inputs. Each new
question replaces the previous changes. A follow-up can inherit the last
successful output. A comparison carries changes across a matching typed
formula and checks the new factor. **Reset** clears names and context.

- **Teach a name.** Say “Call the radius reach”, then “What happens to the
  area of a circle if I triple reach?” The area grows ninefold. “What about
  sphere volume?” fails the transfer check. Ask explicitly about tripling
  the radius of a sphere and the cubic law gives a factor of 27.
- **Chain two laws.** Ask “What happens to kinetic energy if I double
  distance and triple time?” At uniform speed on each trip and fixed mass,
  speed scales by 2/3 and kinetic energy by 4/9. Without the uniform-speed
  assumption, trip averages alone cannot establish instantaneous energy.
- **Correct a reading.** If the system understands only part of a question,
  it may offer a reading. Only an immediate “yes” accepts that offer. Check
  every listed change. “No” discards it. The reader can misunderstand
  negation and attach an operation to the wrong input.

## Where the knowledge lives

1. [The lexicon and formula adapter](../experiments/scale_laws.py) bind
   hand-written English names to slots on 20 existing nodes in four
   disciplines. The matcher parses the template. Multiplication adds
   degrees, inversion negates them and an integer power scales them.
   This accepts a small language of monomials. An unrecognized operator,
   changed slot declaration or parser rewrite stops compilation.
2. [The reader](../experiments/scale_reader.py) replaces each known noun
   phrase by the same symbol and each multiplier by a grammatical form.
   The actual names and rational factors remain in a side table. A
   bidirectional GRU proposes target, changed, fixed or omitted roles
   and links verbs to mentions. Rejected verbs can point to null. The
   decoder pairs surviving mentions in order, a restriction of this
   experiment. The weights never see a formula or a discipline name.
3. [The session](../experiments/scale_chat.py) checks that supplied
   inputs have a path to the selected output. With every other input
   fixed, replacing each input by a positive multiple multiplies a
   monomial by the product of those factors raised to their respective
   degrees. Arithmetic uses exact fractions. The result is conditional on
   the reading, the mapping of slots and the original law's assumptions.
   Formula validity cannot certify the user's intended meaning.
4. A comparison requires a matching typed skeleton, unique correspondence
   of each changed input by slot class and degree, and recomputation at
   the destination. For example the two charged bodies play interchangeable
   roles in Coulomb's law. Changing a named mass in gravity does not select
   a unique charge. Changing the separation has an unambiguous counterpart.
   Nothing here adds an entailment edge or a Lean proof.

## What changed since the earlier experiments

The [original design](DESIGN-concept-tokens.md) separates concepts from
surface language. The [plain input proposal](DESIGN-plain-input.md)
asks for hypotheses that a person can inspect. The v0.21 experiment
rewarded selecting *some* valid candidate even when the question should
have been refused. Here a correct reading requires the exact output and
the full map of changes. Direct answers, proposed readings, and declines
are reported separately. Renaming every recognized quantity checks the
interface. It cannot establish learned semantic transfer.

The following research informed the experiment and its interpretation.

| Source | What to take from it |
|---|---|
| [Winston and Kolter, ICML, July 2026](https://proceedings.mlr.press/v306/winston26a.html) | This earlier work trains syntax with content disrupted. Masking names here makes lexical memorization unavailable by construction. Their language benchmark results do not predict performance here. |
| [Anthropic, Prove2Me, September 4, 2026](https://www.anthropic.com/research/formalizing-fermats-last-theorem) | The industrial workflow tracks theorem dependencies and compares the final statement with an independent target. We retain the requested quantities separately from the steps that compute an answer. Our weaker check compares with authored intent labels. |
| [Chavan, September 20, 2026, preprint](https://arxiv.org/abs/2609.23742) | Structured decoding can fix malformed output while leaving errors in meaning. We measure valid attachments and correct answers separately. |
| [Zhao et al., FYAN, September 30, 2026, preprint](https://arxiv.org/abs/2609.39228) | Changed formalizations need an explicit link back to the intended claim. Here the analogous check is to name the mapped inputs, re-evaluate the destination and expose its assumptions. |
| [Glass et al., November 18, 2026, preprint](https://arxiv.org/abs/2611.23677) | Simpler recursive state updates helped on several puzzles. The long paraphrases here mostly fail before inference. More recurrent computation alone would leave that bottleneck intact. |

## Reproduce and interpret

```sh
python experiments/train_scale.py --challenge --report scale-rerun.json
python -m unittest tests.test_scale_chat tests.test_scale_laws
python experiments/scale_chat.py --legacy --demo
```

[Predictions](../experiments/scale_predictions.md) record the changes in
evaluation order. [Results](../experiments/results/scale_dialogue.json)
include every missed row, strict input overlap, controls, and question
digests. Three training seeds use the same authored questions. Repeated
seeds measure training variation, without enlarging the question sample.
Results may vary by device and PyTorch version.

| Answerable questions, 20 in each set | Direct answers by seed 11 / 23 / 47 | Additional correct offers | Local word-order rule, direct + offered |
|---|---:|---:|---:|
| Development, after adapting the reader | 20 / 19 / 17 | 0 / 1 / 3 | 17 + 2 |
| Longer paraphrases, after adding clarification | 0 / 0 / 0 | 14 / 14 / 15 | 0 + 13 |
| Third set, shorter questions | 18 / 18 / 18 | 0 / 0 / 0 | 16 + 2 |

All three sets came from AI agents. None measures human usage. The first
two were visible when designing clarification. The third was authored
without the implementation, with nine answerable questions identical to
training inputs after masking. On the other eleven, the reader gave nine
correct direct answers. All four negative questions in this set received
no answer or proposal. Three stopped in tokenization. The reader's two
misses both involved a request to ignore an earlier suggestion. One
produced an incorrect offer. Across the longer paraphrases the reader
made two or three wrong offers per seed. A request for confirmation is
still fallible.

**Next experiment.** Freeze the reader and collect independently phrased
questions before expanding the lexicon. Hold out entire masked structures.
Include paired prompts where only the scope of “ignore”, “instead” or
“keep” changes. Compare against the strongest rule on identical inputs.
Measure wrong direct answers, wrong offers and extra turns separately.
Evidence for a learned benefit would be more correct answers at the same
wrong-answer and clarification budgets. Until then this remains a local
experiment outside the production chat profiles.
