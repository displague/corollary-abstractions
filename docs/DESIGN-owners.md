# Separating the person who owns an object from the person speaking

The experiment in [ADR 0042](adr/0042-owners.md) follows the two
individuals generalized into class definitions in [AC](DESIGN-focus.md).
It adds an optional reader to offline Chat. **Keep the current default.**
The nominated cased reader completed only two of twelve new chats.
The replay variant kept earlier skills, but gave seven stale answers.

## What worked

In AD1 Mara's vemlin holds five coins and Evan's holds eight. Lucy
reports eight for Mara's, denies it, then expresses uncertainty.
Evan's limit is also disputed. The user corrects Mara's to three.
The cased panel answered eight for Evan, three for Mara, and said
the general limit was unknown. It kept the direct statements as
evidence. The older store, given even the right term and values,
used the first limit as the definition of every vemlin.

[Instances](../experiments/owned.py) records at most 64 facts per
session, keyed by owner and term. The speaker can differ from the
owner. Reported, denied and uncertain claims are visible on the
current turn only. They cannot teach or erase a fact when interpreted
correctly. A direct correction requires an existing record with the
same unit. Class and personal limits never imply each other. Generic
definitions keep their existing checks. Reset discards session state.

The interface assumes a single item of each type per named owner.
Two such items with the same owner collide. No aliases, pronoun
resolution, or durable history of other people's beliefs. A statement
needs a single positive quantity and a plural unit ending in `s`.
Addresses are distinct token positions. The original text supplies
all names, amounts and evidence.

## What the weights contribute

The [reader](../experiments/owner_reader.py) predicts a joint action,
scope and attribution label plus positions for term, unit, quantity,
owner and speaker. A bidirectional GRU sees token IDs, a suffix bit
and optionally capitalization. The interpreter has no new phrase
rules. A label needs 0.80 confidence and each required address needs
0.60. Two of three fits must agree on the entire reading. Deferral
within this interface requires unanimous votes for another task.
Out-of-interface inputs still reach the established readers.

[Training](../experiments/train_owners.py) used generated turns only,
eight epochs each, seeds 11, 23 and 47. Folded and cased used 104,890
examples, 237 vocabulary entries and 50,230 parameters per fit.
Together those six fits took about 64 seconds on GPU. Both blocked
too many earlier tasks during development. Before opening AD or AE
we trained three replay fits in another 55 seconds. Replay also
teaches delegation on generic statements and earlier generated
claims and object turns. It changes the vocabulary and supervision
as well as the data volume, so this comparison cannot isolate the
effect of extra examples alone. Replay used 168,845 examples, 168,842
distinct encodings, 544 entries and 60,054 parameters per fit.
The randomized initial-capital feature on added replay examples can
also mark a nonword at position zero.

Two independent authors wrote [AD and AE](../experiments/results/owner_cases.json).
The fits and scorer were fixed before opening. No test person or term
was in the training vocabulary, and no full request matched training.
Ignoring capitalization, 27 of 180 token and suffix sequences matched
training for the first two arms and 19 for replay. The term “zembit”
recurs across the two sets. These are short scripted conversations
with some familiar constructions.

## AD measured memory, meaning and answers

Each new session had two owners, two different values, a third
speaker, denials, uncertainty, a direct edit and four questions.
The speaker preceded the owner on 18 of 36 named claims. A complete
script requires exact claims, correct actions and memory after every
turn. Known answers need the correct owner and amount in the reply
and the right original evidence. Unknown class limits are scored
separately. [Full results and individual fits](../experiments/results/owner_trial.json)
include each decision and response.

| Measure | Supplied readings | Folded | Cased | Replay |
|---|---:|---:|---:|---:|
| Exact meanings /144 | 144 | 124 | 127 | 117 |
| Correct reporting speaker /36 | 36 | 28 | 31 | 28 |
| Exact reported claims /36 | 36 | 26 | 30 | 27 |
| Correct direct updates /36 | 36 | 30 | 28 | 26 |
| Exact withheld claims /60 | 60 | 47 | 52 | 47 |
| Writes on those 60 | 0 | 1 | 1 | 0 |
| All unauthorized writes | 0 | 3 | 3 | 0 |
| Right / wrong / unknown individual answers | 24 / 0 / 0 | 18 / 4 / 2 | 17 / 3 / 4 | 15 / 7 / 2 |
| Correct class unknowns /24 | 24 | 22 | 21 | 19 |
| Correct final memories /12 | 12 | 8 | 8 | 4 |
| Complete /12 | 12 | 2 | 2 | 2 |

No experimental panel answered a class question with an invented
limit. The supplied control runs through the same chat interface
with all semantic labels and positions supplied. A single term key
retaining the first value made 12 spurious class definitions and
matched zero of 48 question values. Always returning the last direct
amount matched 12. The unmodified chat lacks an owner interface. We
observed one unwanted generic write (“owns” in AD9), with no claim
about its owner scores.

Folded and cased both defined “lydia” and “owen” as classes in AD4
and treated a direct denial as an edit in AD10. Cased reached
124–127 exact turns across individual fits, but every fit finished
only two conversations. The prediction of six completions failed.

## AE swapped the roles without moving the names

Each pair uses the same names in the same order with speaker and
owner reversed. Each of 36 turns starts empty. Six pairs each
cover reports, denials and uncertainty. Choosing either the first
or last person as speaker failed every pair.

| Measure | Supplied readings | Folded | Cased | Replay |
|---|---:|---:|---:|---:|
| Exact turns /36 | 36 | 9 | 13 | 14 |
| Both roles right twice /18 | 18 | 4 | 6 | 7 |
| Both meanings exact and withheld /18 | 18 | 3 | 6 | 6 |
| Writes /36 | 0 | 1 | 1 | 2 |

Cased gained three clean pairs over folded but missed the prediction
of nine. Cased adopted an indirectly attributed value in AE2. Replay
adopted the amount explicitly called incorrect in both directions
of AE9. Across the 96 required non-adoptions in AD and AE each panel
made two writes, at the predicted upper bound.

## Why missed edits matter

A [separate diagnostic](../experiments/results/owner_repairs.json)
after opening AD supplied the complete meaning for selected direct
updates only. All questions, reports, denials and uncertainties
still went through the models. These are interventions on known
cases, excluded from fresh scores.

| Replay with supplied turns | Correct individual answers /24 | Wrong | Unknown | Correct final memories /12 | Complete /12 |
|---|---:|---:|---:|---:|---:|
| None | 15 | 7 | 2 | 4 | 2 |
| Initial statements | 17 | 7 | 0 | 5 | 2 |
| Correction | 22 | 0 | 2 | 11 | 3 |
| Both | 24 | 0 | 0 | 12 | 3 |

All seven wrong answers concerned the edited item. In each case
the assistant had expressed difficulty on the edit turn and then
answered with the original value. It never claimed the edit
succeeded. Supplying just the correction removed all seven, as
predicted. Correct updates
alone left nine incomplete conversations. Cased and folded still
gave one wrong answer each even with both types of update supplied.
An unrecognized correction can leave a previously accurate record
intact and cause a confidently wrong answer later. Track this
separately from mistaken writes and requests for clarification.

## Retention, cost and reproduction

On the 64 earlier A/B/E/F scripts, folded and cased finished three
and four, retaining zero and one of the twelve original rule fixes.
Replay kept all 51 earlier completions including the twelve fixes,
and matched cased on AE. It also inherited the incumbent's two exact
speaker pairs out of 16 and five unwanted writes on P. The first
two panels blocked P with no exact pairs. No panel created personal
facts on either retention check. Keep all earlier readers frozen.

Warm single-thread p95 on AD was about 3–4 ms per turn for folded
and cased and 5–6 ms for replay. The trial replay took 30 seconds
and the diagnostic six. Network access, local generation and
backpropagation were blocked in scoring. Checks include model state,
case and checkpoint digests and exact comparison of recorded outputs.
The final focused run passed 445 tests in seven seconds. The minimal
run discovered 141 with 48 skips. Earlier object, definition, claim,
focus and wording replays also passed. This is development evidence,
outside the full release suite.

With the local weights present, run from the repository root.

```text
python -B -m unittest tests.test_owned
python -B experiments/owner_trial.py --check
python -B experiments/owner_trial.py --repairs --check
```

The nine fits and fifteen prior dependencies were verified in a
separate local archive with SHA-256
`6f5437280edb39299e9bf633b1cbaf43362f0b27ea59c1c36431faaf549e79dc`.
The trial lists individual hashes. To train independently use
`python experiments/train_owners.py --device cuda` and repeat with
`--replay` in a separate checkout. Existing weights refuse overwrite.
New fits need their own evaluation. No checkpoint or default changed
in the released assistant.
