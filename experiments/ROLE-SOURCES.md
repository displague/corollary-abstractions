# Training source sensitivity, after opening the first results

The twelve [frozen models](results/role_training.json) learned
mostly from synthetic data. The best linked model got just 132
public answers and no complete reversal among 16 independent
stories. A [second comparison](results/role_reference.json) put
Qwen2.5-1.5B at 285 on the same 1,000 public inputs with a strict
signed-integer prompt. The [earlier numeric prompt](../docs/adr/0091-requested-program.md)
got 505. Keep both.

## Source decision

Use [MAWPS](https://aclanthology.org/N16-1136/) questions from
the [pinned SVAMP authors' distribution](https://github.com/arkilpatel/SVAMP/tree/78e727689e1c1bebfc4be39c446898e8e10b0518/data/cv_mawps/fold0).
Use both fold files only as a pool of training candidates. We
evaluate on neither MAWPS split. Keep every ASDiv-A row out of
the fit. The [SVAMP paper](https://aclanthology.org/2021.naacl-main.168/)
describes creating variations from ASDiv-A. In addition, skip
[Orca-Math](https://arxiv.org/abs/2402.14830) here. Its seed
sources include SVAMP. Our test covers all 1,000 items. A split held out
by a different project may be smaller.

Screen exact masked prompts and bodies and word-trigram Jaccard
overlap with the public and independent questions, the earlier
signed set, the held terminal data and the entire ASDiv-A
exclusion pool. Compare a half and a third as thresholds.
Report what survived and what was discarded. Even a conservative
lexical screen cannot establish independent ancestry. Keep the
original 7,204 rows as a control. No public gold equation or
answer enters training. Keep source texts local.

## Predictions before fitting

Keep 7,204 rows per fit, all four previous GSM terminal examples,
the same optimizer, initialization scheme, 12 epochs, batch size
and seeds. Replace half the scenes from each synthetic author,
preserving whole scenes. Fill 3,600 places by repeated shuffled
draws of screened MAWPS problems. Rebuild the same capped vocabulary
for each training set. Compare linked readers under both thresholds
and the zero and context ablations under the stricter threshold.

Predict a gain of at least 60 public answers in every linked seed
over its previous linked fit, at least two linked fits above 285
using the stricter threshold, and none above 505. Expect the
linked arm to exceed the question-hidden arm on public exact
programs in at least two seeds. Expect at least one strict seed
to lose a complete fresh pair. Keep evidence of false answers to
missing requests. No choosing a seed for chat. Count the complete
public outputs and older session changes for the unanimous linked
panel before considering any promotion.

The previous independent stories are now open diagnostics. Require
a further unseen author and independent key before a fresh-language
claim. Archive the original ablations separately. Restricted source
material stays out of Git.
