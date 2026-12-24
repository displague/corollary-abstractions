# 0214. Learn person-to-role and person-to-action attachment before accepting a share

## Plan (before scoring)

[ADR 0150](0150-repeated-actions.md) showed that restricting lexical
destinations to OEWN person nouns raised role-reversal accuracy to
34 right, 8 wrong and 6 unanswered on the 48-pair replication set
(`links_repeat.json`), with 0 extra pairs on the 8 negatives. Every
one of the 8 wrong pairs assigned a share to an observer rather than
one of the two recipients, because lexical matching alone scores token
distance without grammatical attachment.

This first stage is a small offline component study only. Not in this
stage: Chat session integration, Rust, a release, signed-request work,
phrase rules, test routing, or Ollama.

### Prior attempts (ADRs 0161–0209)

- **ADR 0161** (`0161-candidate-mask.md`): Masked unavailable name
  slots on the frozen neural reader logits (`4/12` complete pairs with
  unique-owner constraint vs `0/12` frozen). No new training, no EWT,
  and no role/action attachment.
- **ADR 0162 & 0163** (`0162-learn-assignments.md`,
  `0163-matched-cues.md`): Trained a 13,101-parameter shared GRU
  (`experiments/assignment_reader.py`) on 40 paired teaching statements
  (+32 uncertain) to score `(person, quantity)` pairs. Reached `9/12`
  fresh pairs on the first writer, but dropped to `3/12` (`0/12` with
  action decision) on ADR 0163's cue-matched writer. Its `features()`
  function requires `len(line.names) == 2`, returning `()` on 3-person
  messages, so it cannot be applied to the 3-person observer messages
  in `links_blind.json` / `links_repeat.json` without retraining.
- **ADR 0173 & 0174** (`0173-attachment.md`,
  `0174-ownership-evidence.md`): Linear softmax ranker on EWT `nummod`
  (`digit -> noun` head attachment, `552/577` across 5 EWT folds) plus
  a repeated-predicate and EWT scope caution for conditional ownership
  (`22/24` rate links, no general ownership resolution).
- **ADR 0194 & 0195** (`0194-owner-claims.md`, `0195-reporters.md`):
  Symbolic Rust `attribution.rs` and `scope_cues.rs` separating
  reporting predicates, speakers, owners, and objects for clarification
  questions; no learned person-to-role/action scorer.
- **ADR 0200** (`0200-argument-links.md`): Three 873-parameter Q12
  MLPs (`object_arc.rs`, seeds `17, 43, 89`) trained on EWT `obj`
  (`verb -> nominal direct object`, `56–60%` precision vs `11.9%`
  nearest on EWT dev). It scores `verb -> direct object` only, not
  `person -> verb` (subject/recipient), `person -> role` (appositive),
  or `role -> amount`, so it cannot be applied directly to the ADR 0150
  person-to-role/action/amount paths without retraining.
- **ADR 0209** (`0209-learned-bindings.md`): Three 1,845-parameter
  token role taggers (`amount, object, predicate, place`) trained on
  185 authored lines (`21/22/19` of 45 vs `19/30` nearest); does not
  score `person -> role/action` attachment to reject observers.

**What this study asks that 0161–0209 did not answer**: On the ADR 0150
3-person observer benchmark (`links_blind.json` and
`links_repeat.json`), does a tiny shared attachment scorer trained
**solely on EWT grammatical dependencies** (`nsubj`, `nsubj:pass`,
`obj`, `iobj`, `obl`, `nmod`, `appos`) and evaluated at matched coverage
with `filtered_wordnet` using raw-text-only features at inference
cut observer assignments at least in half (`<= 4/8`) without
regressing on negatives, denials, pending splits, or `links_blind.json`?

### Sets: opened vs blind

- **Opened sets** (already opened in ADR 0150):
  - First writer: `experiments/links_blind.json` (56 messages,
    `experiments/links_keys.json`).
  - Independent replication: `experiments/links_repeat.json` (56
    messages, `experiments/links_repeat_keys.json`).
- **New blind set**: requires text from a separate writer that has not
  seen the model, errors, or rules. If an honest separate writer cannot
  be arranged in this stage, we stop after the opened sets and state
  that plainly rather than calling self-written text blind.
- **Generalization note**: passing on the opened sets only earns a
  blind test; it is **not** evidence of generalization.

### Training data, license, and raw-text-only inference

- Primary training data: pinned UD English EWT r2.19
  `en_ewt-ud-train.conllu` (CC BY-SA 4.0, pinned in
  `data_sources/manifest.json` as `ewt-train`, kept out of git),
  extracting grammatical attachment pairs (`nsubj`, `nsubj:pass`,
  `obj`, `iobj`, `obl`, `nmod`, `appos`) between `PROPN` entity
  mentions and `VERB`/`NOUN`/`NUM` targets, with `ewt-dev` held out
  for calibration and threshold selection.
- Dependencies and UPOS tags supervise training only. At inference on
  `links_blind.json` and `links_repeat.json`, features are computed
  **purely from raw surface tokens** (anonymized `SLOT_*` entity
  positions, `NUM` positions, punctuation boundaries, closed-class
  complementizer/coordinator/preposition/determiner indicators, signed
  and bucketed token offsets, intervening entity counts, and 3-char
  suffix/shape hash buckets) — zero gold parses or POS tags.
- No licensed external data enters git.

### Model size and seeds

- Tiny shared CPU Torch MLP (`AttachmentScorer`, `< 50,000`
  parameters, ~8k parameters) trained on 1 CPU thread.
- Three fixed seeds: `11`, `23`, and `47`. Report every seed
  individually (no single-seed claims).

### Matched-coverage rules, baselines, and metrics

- Baselines: `position`, `repeat` (exact recurrence),
  `filtered_prefix`, and `filtered_wordnet` (`RoleLinks` baselines from
  `experiments/links_capture.py`). (ADRs 0162 and 0200 cannot be
  applied without retraining for the reasons above.)
- **Primary matched-coverage rule**: fix a margin threshold `tau` on
  `ewt-dev` (calibrated before touching the message sets) and report
  at whatever coverage results.
- **Secondary matched-coverage rule**: accept the scorer's top-`k`
  proposals by margin (over all messages, without using keys) with
  `k =` `filtered_wordnet`'s answered count on each set (`34` on
  `links_blind`, `42` on `links_repeat`).
- Report both rules per seed: `right`, `wrong`, `unanswered`,
  `observer_assignments`, `partial_writes`, `denials`, `pending`
  splits, and paired per-case gains and losses vs `filtered_wordnet`.

### Pass/fail criterion

- **Pass**: at matched coverage, for **every** seed (`11, 23, 47`):
  - `right >=` `filtered_wordnet` (`34` on `links_repeat`, `27` on
    `links_blind`),
  - `observer_assignments <= 4` (at most half of `filtered_wordnet`'s
    `8` on `links_repeat`),
  - `0` extra complete pairs and `0` new partial writes on the 8
    negatives (including denials and pending splits), and
  - no loss on `links_blind.json`.
- **Fail**: any seed fails any of the criteria above.

## Results and decision

**Verdict: FAIL.** All three seeds (`11`, `23`, `47`) failed every pass
criterion on both opened sets (`experiments/observer_attachment.py`,
`10,337` parameters, 1 CPU thread, `149–163 ms` per 56 messages).
Per plan, no features, seeds, or thresholds were changed after scoring,
and no self-written blind set was created.

- **EWT training & dev**: `13,503` `ewt-train` pairs, `1,952` `ewt-dev`
  pairs. Held-out `ewt-dev` accuracy and frozen margin thresholds:
  - Seed 11: `acc = 0.7705`, `dev_tau = 1.1221`
  - Seed 23: `acc = 0.7772`, `dev_tau = 1.4592`
  - Seed 47: `acc = 0.7869`, `dev_tau = 1.3465`

### `links_repeat.json` (48 positive pairs, 8 negatives)

| Method / Seed | Rule | Right / wrong / unans | Observer | Partial | Extra | Denials | Gain / Loss vs `filtered_wordnet` |
|---|---|---|---:|---:|---:|---|---|
| `position` | native | 14 / 4 / 30 | 4 | 0 | 0 | 0/1 | — |
| `exact_repeat` | native | 22 / 8 / 18 | 8 | 0 | 0 | 0/1 | — |
| `filtered_prefix` | native | 34 / 8 / 6 | 8 | 0 | 0 | 0/1 | — |
| `filtered_wordnet` | native | 34 / 8 / 6 | 8 | 0 | 0 | 0/1 | — |
| Seed 11 | primary (`tau=1.122`) | 4 / 18 / 26 | 18 | 0 | 4 | 0/1 | +3 / -33 |
| Seed 11 | top-k (`k=42`) | 8 / 27 / 13 | 26 | 0 | 7 | 0/1 | +5 / -31 |
| Seed 23 | primary (`tau=1.459`) | 7 / 8 / 33 | 8 | 0 | 6 | 1/1 | +2 / -29 |
| Seed 23 | top-k (`k=42`) | 15 / 20 / 13 | 20 | 0 | 7 | 1/1 | +2 / -21 |
| Seed 47 | primary (`tau=1.346`) | 13 / 10 / 25 | 10 | 0 | 0 | 0/1 | +3 / -24 |
| Seed 47 | top-k (`k=42`) | 19 / 16 / 13 | 15 | 0 | 7 | 1/1 | +3 / -18 |

### `links_blind.json` (48 positive pairs, 8 negatives)

| Method / Seed | Rule | Right / wrong / unans | Observer | Partial | Extra | Denials / Pending | Gain / Loss vs `filtered_wordnet` |
|---|---|---|---:|---:|---:|---|---|
| `position` | native | 13 / 3 / 32 | 2 | 0 | 0 | 0/1, 0/2 | — |
| `exact_repeat` | native | 21 / 7 / 20 | 6 | 0 | 1 | 0/1, 1/2 | — |
| `filtered_prefix` | native | 23 / 7 / 18 | 6 | 0 | 1 | 0/1, 1/2 | — |
| `filtered_wordnet` | native | 27 / 7 / 14 | 6 | 0 | 2 | 0/1, 2/2 | — |
| Seed 11 | primary (`tau=1.122`) | 6 / 16 / 26 | 16 | 0 | 1 | 0/1, 1/2 | +3 / -24 |
| Seed 11 | top-k (`k=36`) | 7 / 26 / 15 | 26 | 0 | 4 | 1/1, 1/2 | +4 / -24 |
| Seed 23 | primary (`tau=1.459`) | 10 / 9 / 29 | 9 | 0 | 2 | 0/1, 1/2 | +3 / -20 |
| Seed 23 | top-k (`k=36`) | 16 / 16 / 16 | 15 | 0 | 4 | 1/1, 2/2 | +3 / -14 |
| Seed 47 | primary (`tau=1.346`) | 7 / 13 / 28 | 13 | 0 | 3 | 1/1, 1/2 | +2 / -22 |
| Seed 47 | top-k (`k=36`) | 13 / 19 / 16 | 17 | 0 | 4 | 1/1, 1/2 | +3 / -17 |

While the EWT-trained scorer recovered 2–3 observer-confused pairs
missed by `filtered_wordnet` (`[10, 34, 47]` on `repeat`, `[15, 22, 29]`
on `blind`), replacing raw token-distance with uncalibrated neural
attachment costs lost 14–33 previously correct pairs and raised
observer assignments and false writes on negatives. Reject this
approach; do not advance to Chat, Rust, or a blind-writer stage.
