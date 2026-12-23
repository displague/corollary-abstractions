# Can examples teach the difference between a fact and a mention?

Use the two [earlier cohorts](ENDORSEMENT.md) as open development
data. Learn only from the two variants of the changed line in each
history, one direct and one unconfirmed. No quantity values, names
from the key, questions, properties, topic IDs or line positions.
The input is one masked, case-folded sentence. A classifier sees
one sentence at a time, never a pair in the test. Keep the frozen
property head and simultaneous identifier test. Keep the existing
Chat candidate slot and do not enable a new default or add rules.

Freeze these choices before seeing the new writer's conversations.

- Compare normalized word unigrams and bigrams with a frozen MiniLM
  sentence vector and the same vector with the masked number state.
  Fit ordinary ridge classification and an alternative using within-pair
  differences, centered on the mean of the training sentences. Use
  penalty 0.1 throughout, zero as the decision boundary, one CPU
  thread and no generation or retrieval. Preserve independent fits.
  Include polarity scrambling as a control. These fits are deterministic.
- Cross the two old populations in both directions before interpreting
  the fresh set. Fit the combined training rows for the new comparison.
  Audit masked sentences for duplicates across the three populations.
  The new 24 independent histories require a topic switch and the
  same whitespace length on both versions of the changed sentence.
  Eight each contrast a denial, a report and a possibility with an
  assertion. Keep the one unchanged question per history. Balance
  missing against conflicting evidence and limits against counts.
- Compare against plain chat, accepting all, length, the prior
  three-seed panel, and the same greedy reference with the same
  directness policy. Count unsupported numbers, the complete action,
  attribution to the right statement, simple value, coverage and
  both continuations together. Keep the earlier 16 scripts and
  [replication](../../docs/adr/0104-constant-words.md). Report setup
  failures as well as loading and end-to-end request time.

Expect at least one new classifier to resolve more directness pairs
than the panel. Predict paired training helps word features, pooled
MiniLM performs better than words on the changed statements, and
the masked state adds fewer than three pairs. Expect the paired
word model to preserve more than one of the 12 previous successes
and at least one new reader to complete more fresh pairs than the
reference in less time. Expect coverage to improve over the earlier
panel but at least one unsupported number on new questions. These
are narrow hypotheses. Regressions, generic setup replies and a
loss on the full chat prevent replacement.
