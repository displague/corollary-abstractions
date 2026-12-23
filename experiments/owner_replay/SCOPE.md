# One number, two possible meanings

## Freeze before fitting

The [original 12 stories](SESSION.md) are now open. The tiny
reader never answered both questions in one story. A new author
wrote [24 histories](scope_blind.json). A separate reader derived
the [answers](scope_keys.json). The 48 questions give 32 numeric
targets and 16 cases with missing information. Cases 17 and 19
assume connected equipment is in use and the stated advisory
maximum counts as a ceiling. Keep both. Each group of eight states
limits alone, counts alone, or both respectively. Each question
names a person and an item. An independent training writer supplied
[200 labelled constructions](scope_train.json). These are all
agent-authored samples. No claim of human population coverage.

| Input | SHA-256 after LF normalization |
|---|---|
| Training | `b939e522f121311401cf775fb5363d824443e7573b3caa3b43a5093ed02b79c2` |
| Histories | `ff76564791296ce039438b65785dc8bbe65bef432f62f0395edaca4862bb9714` |
| Answers | `bfb84aa56a6bf57e5788d99f4fdad5426ca04684bd156f43a19eb913975d4b0c` |

## Intervention

Reuse the fixed 9,545-parameter architecture and Rust ABI. Give
the five logits new targets for two kinds of observation, the
corresponding two kinds of request, and other speech. Predict
positions for the person, place, item and amount. No magnitude
input. Compare a vocabulary of 154 tokens with the same reader
deprived of word identities. Train both from scratch with seeds
11, 23 and 47. Freeze every fit before reading challenge wording.
The literal value, identity comparison and conflict check remain
exact. Store the source text, with no new public switch.

Compare a cheaper sparse text classifier on the same training
language, using shared words to find the best supporting statement.
Also combine sparse property predictions with neural role predictions.
Preserve all arms. Use plain chat, the earlier gated proposal,
a constant missing response (16/48, zero pairs), and Qwen2.5-1.5B
under the unmodified property prompt of the previous replay. No
Qwen calls inside chat. Do not give the candidate the boundaries
between observation, detour and question. Evaluate through the
same Chat injection hook, including all setup responses.

## Decision

Primary outcome is both scoped actions right under the same
history. Losing setup to a premature answer fails that request.
Report value-only pairs separately because the reference never
emits a property or cites a source. Count numeric assertions with
an exact supporting line, wrong numbers, abstentions, setup
interruptions and time including setup. Predict more complete
pairs for words than shape in every seed, at least one mixed
pair per words fit, and more than 16 scoped turns in at least
two seeds. Expect the best sparse approach to be competitive
with neural fits. Test the additional prediction that explicit
attribute learning beats the reference on value-only pairs in at
least two word seeds and halves warm median time. No promotion
on these small sets. Require unchanged 1,750 public outputs and
16 transcripts for any future promotion. Current evidence does
not cover ambiguous owners, corrections, unit conversion, multiple
numbers in a turn, reported speech or denials.
