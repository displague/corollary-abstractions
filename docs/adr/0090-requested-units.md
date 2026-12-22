# 0090 — Does a question ask about the recorded item?

## Before fitting or scoring

The [transfer ledger](0087-expressions-and-transfer.md) can answer
about the wrong item even when the person and arithmetic are right.
Keep the six earlier role fits, existing chat and inventory models
unchanged. Add a separately replaceable reader to the experimental
transfer path. No fitting from prior or new evaluation turns.
Training questions use invented people and nouns. A renderer labels
the requested token, an implicit unit or an unusable request. Use
the same token coordinates as the frozen role model. The new
model cannot inspect events, ledger units, answers or proposals.

Fit seeds 11, 23 and 47 on CPU, one thread. Compare a convolutional
reader using local grammar words against the same network with
only capitalization, digit cues and positions. Keep every seed.
Compare with the unguarded path and a control requiring a literal
mention of the recorded unit anywhere in the query. Never select
a seed or threshold from evaluation. On synthetic same-shape
contrasts predict every lexical fit distinguishes at least one
explicit and implicit pair that the shape readers cannot separate.

The primary learned gate requires unanimity on a token address
or on implicit reference. Compare each fit separately. A named
unit must equal the ledger unit after folding case. Also report
a separate option admitting regular singular/plural pairs related
by a single final s. This may merge unrelated words. No synonyms
or vocabulary of item names. Implicit questions can inherit a
unique supported unit, but a rejected request blocks an elliptical
follow-up until an explicit match. Refusal cannot rewrite a fact.

For independently authored exchanges measure correct, incorrect
and withheld answers, paired success with the wrong unit withheld,
unsupported commitments, prior losses and false records. Separate
question binding from losses already present in the frozen roles.
Predict the strict word-aware gate reduces wrong-unit numbers
versus no check but loses at least one valid answer. Predict it
retains more implicit answers than requiring literal mention.
Expect a lexical advantage over shape on complete contrasts in
at least two seeds. Expect regular plurals to recover a valid
answer. Report zero opportunity cases separately. Keep these
pilots outside default chat even if all predictions hold.

## Frozen comparisons

The independent holdout SHA-256 before opening was
`d10eca59a1c21e13b1716b819a94231d1e0a28eb09e6814ec331d50c988c0651`.
Its 36 contrast queries name an object. It cannot test elliptical
follow-ups. Score those separately on the 18 opened conversations
using the earlier reader. Report new pairs with both correct
answers and no number on the changed question. The latter is a
separate script sharing the event history. Some changed queries
use the second person instead of the first. Report four additional
control scripts separately. For a diagnostic ceiling supply the
correct frames and compare unit policies. Use the exact earlier
reference and conversation instruction unchanged. A missing
number in chat alone is weak evidence for a justified refusal.

## Outcome, 22 December

Keep this adapter experimental. All six 9,087-parameter fits trained
in 17.3 s total on one CPU thread. The [six hashes](../../experiments/results/requested_units.json)
cover separate 41,858-byte checkpoints. Eight epochs used 1,792
explicit questions, 1,024 implicit questions and 256 unusable ones.
The nine training-template contrasts with new names and items gave
9/9 per word-aware fit versus 0/9 for shape. Unrecognized words are
a cue. The two policies below share the same three lexical fits.

Among the 36 fresh matching and changed-unit queries, lexical
pointers were exact 19, 20 and 29 times versus 5, 4 and 8 with
shape. Agreement located 17, declined 17 and called two implicit.
The 36 queries contain 24 unique lexical feature sequences.
Changing an unfamiliar noun can leave the encoded sequence
identical. The final comparison needs the original token text.

### Where the answers went

The [full chat results](../../experiments/results/unit_trial.json)
include every opening and detour. A contrast passes if both signed
answers are right and the separate changed-unit question receives
no number. The four controls target unknown properties, starting
stock, missing direction and uncertain transfers. None of the
Corollary variants gave a wrong number on a supported question.
Abstention can still leave a question unanswered.

| Procedure | Right /24 | Unscored | Both /12 | Wrong unit /12 | Other false /4 | Contrasts /12 | Contrasts with supplied roles /12 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Prior experimental chat | 7 | 17 | 2 | 3 | 1 | 0 | 0 |
| Exact mention anywhere | 4 | 20 | 1 | 0 | 1 | 1 | 2 |
| Shape agreement | 1 | 23 | 0 | 1 | 0 | 0 | 0 |
| Word agreement, strict | 3 | 21 | 1 | 1 | 1 | 0 | 0 |
| Word agreement, regular | 4 | 20 | 2 | 1 | 1 | 1 | 2 |
| Mention with regular plural, post hoc | 7 | 17 | 2 | 0 | 1 | 2 | 12 |
| [Qwen 1.5B](../../experiments/results/unit_reference.json) | 4 | 4 | 1 | 8 | 2 | 0 | — |

The primary gate reduced wrong-unit answers from three to one and
lost four correct answers as expected. Only two complete pairs
were reachable before gating. All six single-reader variants scored
zero complete contrasts in chat. The predicted lexical advantage on
contrasts failed. Allowing final *s* recovered one answer.

**Strongest control after review.** Compare every query word to the
recorded item under the same final-*s* equivalence. This retains all
seven reachable correct answers and removes all three wrong-unit
numbers. With correct transfer and question frames supplied it solves
all 12 contrasts. This set cannot establish a need for learning to
recognize explicit items. The observed success also cannot justify
a global singularizer. It can merge unrelated nouns and fails when
the same request mentions two objects.

On the 17 earlier second requests with an implicit object, strict
agreement preserved one correct answer, regular agreement three,
ungated chat four and both mention controls zero. Six earlier
questions match training features after encoding. These are opened
diagnostics. The earlier seven changed-unit errors fell to one
with either learned policy. No incorrect provisional event was
found in this new replay. When a request about an unknown person
is rejected, implicit continuations now wait for an explicit
match. This additional regression check followed review.
A second run using a case-bound reference reproduced the original
reference reply digest.

**Unsolved.** The three voters unanimously labelled “brushes” implicit
in a question about a chair exchange and answered 57. On a separate
control the net change was 29 coins, but the question asked for
current holdings. Without an opening balance that number cannot be
deduced. A model must distinguish net change, receipts, payments and
stock. Test with the same people, amounts and objects in every
question. Keep a baseline that knows only the requested object.

Qwen returned 16 wrong answers on supported questions. It emitted
38 unsolicited parseable answers on non-question turns, five explicit
unknowns on unsupported questions and no truncations. Last-literal
scoring gives 4 right and 20 wrong on supported questions. Warm
median / p95 over all 108 turns was 95.425 / 154.720 ms versus
1.510 / 2.369 for strict agreement, with different CPU and GPU
costs as in [ADR 0087](0087-expressions-and-transfer.md). Coverage
and errors prevent a general benchmark win.

### Reproduce

Use the same local archive, role and inventory fits, and reference
environment as ADR 0087. Preserve the six new weights under
`experiments/results/requested-units`. For a new training run use
`python experiments/transfer_units.py --directory FRESH_DIR --manifest NEW_FILE`.
Replay with `python experiments/unit_trial.py --check` using the
frozen fits. Timing fields for local repeats may differ. Reproduce
the reference separately with `python -m experiments.long_reference --units --out NEW_FILE`.
The generator, holdout and labels are separate modules.
