# 0149. Track unseen people across turns

## Prediction before fitting or inspecting the new histories

[The last study](0148-assignment-clauses.md) could store shares for
the two speakers only. Test whether preserving equality is necessary
and whether a learned reader can use it. Demonstrate an input collision
with two unseen names before measuring any answers. Keep up to four
anonymous local slots, recover their referents from the text and address
shares by stable spelling across turns. Test reversal with the same
first-mention order. No new phrase rules, routing by task or Ollama.

Keep the previous opening reader and the three seeds. Train an extended
action and amount reader on the old lessons and independent examples.
Compare common-word filtering from training English with capitalization
alone and a training control which collapses distinct slots to one.
Match examples, initialization, vocabulary and per-seed budget. Also
test collapsing addresses in memory, first mention order with supplied
openings, and direct identity lookup with supplied allocations. Separate
these diagnostics from the full chat comparison.

An independent writer creates 72 histories, six new rates times two
assignments times six final requests. Check both owners before the
question, two personal answers, a mentioned observer, an absent
person, the whole and a correction. Freeze predictions before reading
the independent keys. Grade final commitments blind, retaining both
Qwen prompts, the prior reader, failures and abstentions. Include the
prior 60 histories in retention. Check the Rust and Torch scores and
whole histories, then time six alternating paired replays.

Expect both shares correct on at least two of twelve prefixes,
some gain over collapsed tokens and over first mention order on
complete reversals, at least four of 24 personal answers with
exact evidence, at least one unsupported answer and at least one
regression. Expect no overall win over both Qwen prompts. Predict
at least 20% lower median full replay time replacing the opening
and active panels together. Freeze every fit. No default change or
release gate change on this study alone.

## Decision

Keep the [reader and Rust binding](../../experiments/PEOPLE.md)
experimental. The old collision is real. Retaining spelling
outside the model restored the distinction but failed to
produce even one fully supported personal answer. One prefix
stored both shares correctly, tying the collapsed control.
The positional controls and all panels failed every complete
reversal. The prediction of unsupported final numbers also
missed. The reader abstained on every unknown share. Two
incorrect earlier writes became visible when we supplied
the requested person. The earlier assignment set lost three
answers. The overall count exceeded both reviewed Qwen
prompts here entirely through whole-group answers. Replacing
both networks in Rust saved 59.4% in the measured replay.
