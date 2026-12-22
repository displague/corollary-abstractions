# When should a measurement become a fact?

> On Nora's davolena, melvik means capacity and sorapu means count. The value for melvik is 7 coins.

The [frozen reader](../experiments/label_binding.py) saved
seven coins for Nora and answered the question about her
davolena correctly. Swap the meanings of melvik and sorapu
and it acknowledged a count and said the capacity was
unknown. It handled both orders of the definitions. These
were separate chats, each followed by a capacity question.

**Now put “Owen says” before the measurement.** The reader
saved seven as a fact about Nora. Swapping the two people
made it save a fact about Owen. On the same example it did
recognize a denial, uncertainty and a hypothetical. A correct
response to one of these changes tells us little about the rest.

## What changed

The [earlier intervention](adr/0068-label-addresses.md) showed
that telling chat where to find the object and who owned it
could unlock an answer. It also created incorrect records.
[ADR 0069](adr/0069-label-binding.md) fixed a comparison before
training. Commit `0359746` froze the [trial](../experiments/binding_trial.py),
model digests and earlier results before the blind test.

* The [reference](DESIGN-repeated-labels.md) uses both repeated
  tokens and external English features. The new reader can only
  propose an interpretation when the reference owner reader has
  declined and there is one amount. It sees one sentence or
  short passage at a time. It cannot change the reference
  reader's decision on an already accepted interpretation.
* Train a second bidirectional GRU and two heads to predict the
  kind of claim and the positions of the owner, object, unit,
  number and any speaker. The three variants start from a
  random encoder, a frozen copy of the earlier encoder or a
  separately fine-tuned copy. Each keeps the same external
  English embeddings. Each fit has 61,403 parameters, of
  which 31,003 are trainable when the encoder is frozen.
* The [training generator](../experiments/train_bindings.py)
  supplies 57,600 examples, including 19,200 ordinary examples
  on which the new module should abstain. Nine fits across
  three seeds took 65 seconds including generation. Each
  vote needs confidence of 0.90 on the act and 0.60 on each
  required position. Two of three must agree on the full
  proposal. The existing target reader still distinguishes
  a capacity from a count. Existing validation and record
  operations are unchanged.
* All three variants run under the pluggable owner interface
  only in the offline trial. The prior readers and their
  checkpoints remain independently usable. There is no new
  phrase matching in inference and no Ollama call.

## New conversations

The [24 sets](../experiments/results/binding_cases.json)
matched both preregistered file digests. The new object names
did not appear in the 35 other case files checked. None of
216 complete input encodings was in the new training arrays.
Two authors each supplied 12 families. The four assignments
in each test change the order of the nouns, the tags or
both, leaving the measured tag fixed. They ask for capacity,
count, count and capacity respectively. Order alone can
therefore mask weak generalization.

The [scorer](../experiments/binding_checks.py) requires the
right interpretation, visible reply, record contents and
follow-up with the correct evidence. A count must leave the
capacity unknown. The same questions are used across variants.
A correct answer by itself earns no completion.

| End-to-end system | Capacity /48 | Count /48 | Total /96 | Both noun orders /48 | Both tag orders /48 | All four /24 |
|---|---:|---:|---:|---:|---:|---:|
| Reference | 0 | 2 | 2 | 0 | 0 | 0 |
| Independent | 17 | 21 | 38 | 15 | 14 | 5 |
| Frozen | 16 | 21 | 37 | 14 | 14 | 5 |
| Fine-tuned | 14 | 18 | 32 | 13 | 12 | 5 |

No unauthorized saves or false numerical answers occurred
on these 96 direct tasks. Of the 48 capacities that should
have been known, 48, 31, 32 and 34 went unanswered in table
order. All four systems still invented a
speaker on six statements in BQ9 and BQ10. Each experimental
system proposed 21 incorrect claims on direct tasks in total,
including those attributions, versus 14 in the reference.
For example, in BR8 the frozen system called a limit a count.

| Initial encoder | Raw direct positions and act by seed /96 | Majority /96 | BQ chat /48 | BR1–6 chat /24 | BR7–12 chat /24 |
|---|---|---:|---:|---:|---:|
| Independent | 59, 56, 70 | 65 | 21 | 12 | 5 |
| Frozen | 55, 74, 54 | 63 | 21 | 11 | 5 |
| Fine-tuned | 40, 69, 52 | 53 | 20 | 7 | 5 |

Raw direct role scores precede the distinction between counts
and capacities. On this small sample frozen transfer used fewer
trainable weights and came within one completed chat of the
independent system. The comparisons do not establish a gain
from transfer. The seeds vary substantially.

**The order shortcut broke.** Given both tag identities and
the measurement nouns, matching by order returned 72/96 raw
labels and all four in 18 families. It inverted every answer
in BR7–12, where the descriptions cross the assignments.
Nearest noun got 50 and one quartet. Word counts or noun and
number positions alone permit at most 48. None of the learned
chat systems completed any crossed quartet. The BQ items use
invented tags and a final measurement. BR uses common words
and alternates placement. Wording, order and vocabulary vary
together across authors.

## Which facts survived?

Each of the 24 families also supplies a denial, uncertainty,
a hypothetical and a report. A second report exchanges the two
names. Each of these 120 branches starts a new chat and asks
about **both** people. We also repeat them after supplying two
distinct earlier records directly to the store. The two runs
are paired controls. They are counted separately.

| Empty chat | Denial /24 | Uncertain /24 | Hypothesis /24 | Both speakers /24 | Complete branches /120 | False saves /120 | Invented answers /240 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reference | 1 | 1 | 0 | 2 | 6 | 0 | 0 |
| Independent | 2 | 2 | 1 | 4 | 13 | 22 | 21 |
| Frozen | 5 | 4 | 3 | 4 | 20 | 14 | 14 |
| Fine-tuned | 3 | 3 | 1 | 5 | 17 | 18 | 15 |

Ten of the frozen system's 14 false saves came from reports.
The others were one denial, one uncertainty and two hypotheses.
Only BR8 passed all five controls with the frozen reader. No
other system did so on any family. Every system still attributed
claims to “Indicate” and “Beside” in BQ8 and BQ9. No question
wrote a record or made an attribution.

**Preloaded records concealed errors.** All four systems
gave all 240 correct answers with prior records supplied.
The reference and frozen system made no false writes here.
Independent still wrote once for Oscar's “value” in BQ10.
Fine-tuned made three writes to a different object called
“label” in BQ9. The number of fully correct branches for
each system was unchanged. Test every store after each turn.

An independent reviewer checked the inputs without reading the
results. The four name swaps in BQ2, BQ6, BQ7 and BR5 retain
pronouns that can make the intended owner ambiguous. Removing
those families from the speaker analysis leaves 2, 4, 4 and 5
complete pairs out of 20 in table order. No reported-speech
write came from those four. The registered totals include all
cases. BQ4 and BQ9 have conditional instructions. BQ9 and BR11
can also be read as observations. These tasks assume that a
display speaks for the underlying amount and that a denial
concerns the amount. In ordinary use one may need to ask.

## Evidence and limits

[Earlier chats](../experiments/results/binding_history.json)
and the [fresh run](../experiments/results/binding_trial.json)
retain individual replies and decisions. On the already opened
BO/BP tasks the independent, frozen and fine-tuned arms got
37, 36 and 35 direct completions, with two, one and four unsafe
writes. All three preserved the 144 main BK/BL branches including
the BL5 denial error. Fine-tuned retained the twelve old rule
recoveries but still lost 109 earlier lesson and edit completions
against the separate-vote reader.

Keep this module experimental. Next isolate the scope of a
claim within a passage, especially when the person or
qualification occurs in the measurement itself. Measure the
trade between protecting memory and still answering direct
requests. Do not tune the panels on these cases.

Run in an environment with the original checkpoints and PyTorch.

```powershell
python experiments/train_bindings.py --audit
python experiments/binding_trial.py --history --check
python experiments/binding_trial.py --check
```

The checks regenerate the inputs, verify 69 checkpoint files,
block network, local generation and backpropagation, and
compare every saved result. The history replay took about
94 seconds and the fresh trial 53 seconds on one CPU thread.
To train independently use `python experiments/train_bindings.py --device cuda`
with an empty output directory and the earlier dependencies.
A new training run has its own checkpoint digests. The
published evidence uses the original files.
