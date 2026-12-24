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

### Training data and license

- Primary training data: pinned UD English EWT r2.19
  `en_ewt-ud-train.conllu` (CC BY-SA 4.0, pinned in
  `data_sources/manifest.json` as `ewt-train`, kept out of git),
  extracting grammatical attachment pairs (`nsubj`, `nsubj:pass`,
  `obj`, `iobj`, `obl`, `nmod`, `appos`, `conj`) between entity
  mentions and predicates/roles, with `ewt-dev` held out for
  thresholding and model selection.
- Any supplemental synthetic training rosters must be strictly disjoint
  from every evaluation name in `links_blind.json`, `links_repeat.json`,
  and `people_capture`. No licensed external data enters git.

### Model size and seeds

- Tiny shared CPU Torch attachment scorer (`< 50,000` parameters)
  scoring candidate `(person_mention, action_or_role_token)` pairs
  from relative token offsets, clause/punctuation boundary indicators,
  dependency/POS-shape features, and lightweight character/prefix
  features, trained on 1 CPU thread.
- Three fixed seeds: `11`, `23`, and `47`. Report every seed
  individually (no single-seed claims).

### Matched-coverage comparison and metrics

- Compare at **matched coverage** (equal answered count, calibrated via
  the scorer's margin threshold on `ewt-dev` / matched to
  `filtered_wordnet`'s answered count) against `position`, `exact`
  (`repeat`), `filtered_prefix`, and `filtered_wordnet` (`RoleLinks`
  baselines from `experiments/links_capture.py`).
- Report per seed: `right`, `wrong`, `unanswered`,
  `observer_assignments` (wrong pairs assigning a share to an
  observer), `partial_writes` (single-owner/partial allocations on
  negatives or unresolved), and outcomes on `denials` and `pending`
  splits.

### Pass/fail criterion

- **Pass**: across all 3 seeds on `links_repeat.json` at matched
  coverage with `filtered_wordnet`, the learned attachment scorer
  reduces `observer_assignments` (`< 8` wrong / `< 8` observer
  assignments vs `34/8/6`) without increasing `extra` complete pairs on
  the 8 negatives (`0`), and improves or holds on `links_blind.json`.
- **Fail**: does not beat `filtered_wordnet` on `observer_assignments`
  across all 3 seeds or regresses on negatives, denials, or pending
  splits.
