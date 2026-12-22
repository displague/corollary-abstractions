# Learning which word to ask about

When a reader sees “Zara brels Milo's glippet might hold 7 eggs,”
it can often find both people. Nothing in the sentence tells
it whether “brels” means “says” or “thinks.” In the [previous
study](DESIGN-stance-transfer.md#when-the-names-are-clear-and-the-verb-is-unknown)
two readers assigned the same attitude every time.

The [new experiment](adr/0055-ask-about-a-verb.md) asks the
user to supply the missing meaning. It runs through the offline
`Chat` interface using an optional reader. There is no new
command or wording rule. Existing chat settings are unchanged.

## One real run with the optional reader

After setting Milo's capacity to five eggs and Zara's to eight,
the combined reader gave these replies.

> Zara brels Milo's glippet might hold 7 eggs.

What does “brels” mean here? I haven't changed the record.

> How many eggs can Zara's glippet hold?

The capacity of Zara's glippet is 8 eggs.

> Brels means thinks.

I'll read “brels” as “thinks” in reports in this chat. Zara thinks the limit for Milo's glippet might be 7 eggs. I haven't changed the record.

> Why?

I used “Zara brels Milo's glippet might hold 7 eggs.” You taught me “Brels means thinks.”

> Zara's glippet might hold 7 eggs, Milo brels.

Milo thinks the limit for Zara's glippet might be 7 eggs. I haven't changed the record.

The two capacities were still five and eight. The general
capacity was unknown. This illustration uses a synthetic
development example. The scores come from separate conversations.

## What was learned

A [small bidirectional GRU](../experiments/gap_reader.py) selects
one word or declines. Its features are the existing vocabulary
indices, final s and capitalization. The [generator](../experiments/train_gap.py)
uses the same anonymous verb for reports and physical actions.
It produced 80,000 examples. After deduplication and excluding
42 contradictory keys, 52,834 distinct inputs remained.
Training three networks of 25,946 parameters took 30.71 seconds
on CUDA. Each votes for a position at confidence 0.85 or above.
Two votes are required.

The [checked version](../experiments/gap_controls.py) also tries
the two known reporting verbs at that position. It asks only
when the frozen owner panel gives two valid interpretations
with the same five addresses and the same possibility flag,
changing the speaker attitude as intended. Neither probe enters
memory. The separate exhaustive method tries every eligible
position, declining if more than one works. That difference
matters when many words are unfamiliar.

The session stores one unresolved message and a word index.
An accepted definition for that word lets it read the original
message again. Only a validated attributed reading can be
returned. It cannot update either owner's limit. Later uses go
through the same session vocabulary. A later question about a
new word supersedes the pending one. Reset clears it.

## Fresh results

[AW and AX](../experiments/results/gap_cases.json) have 24 new
objects and 24 new reporting verbs, absent from 25 earlier
case files. Each of 48 reports gives a distinct model input.
One matches a training encoding, with the same target position.
Including controls, 30 of 288 turns match a training encoding
and 229 inputs are distinct. The verb always follows the
speaker's name and ends in s. This is an important shortcut
to test. AX has more modifiers and a different author.

[Complete scores](../experiments/results/gap_trial.json) use two
roles in the same name order, two possible meanings for the same
word, and both orders of presentation. All four ten-turn chats
must succeed for a complete family. Each checks the detour,
the spoken claim, both uncertainty flags, citations, a reversal,
both individual answers and the unknown general value. The
lesson is always a short explicit definition. No weight updates
or language model service run during evaluation.

| Method | Both positions /24 | False questions /168 | Chats /96 | Families /24 | Warm p95 ms |
|---|---:|---:|---:|---:|---:|
| First eligible suffix | 1 | 162 | — | — | 8.55 |
| Last eligible suffix | 1 | 162 | — | — | 8.45 |
| Unique eligible suffix | 1 | 127 | — | — | 8.74 |
| Current lessons | 0 | 0 | 0 | 0 | 8.83 |
| Position supplied | 24 | 0 | 92 | 23 | 8.50 |
| Exhaustive substitution | 15 | 1 | 70 | 14 | 28.45 |
| Seed 11 | 24 | 7 | 92 | 23 | 7.14 |
| Seed 23 | 20 | 3 | 84 | 19 | 6.30 |
| Seed 47 | 24 | 8 | 92 | 23 | 5.99 |
| Learned majority | 24 | 6 | 92 | 23 | 8.43 |
| Majority plus substitution | 24 | 0 | 92 | 23 | 8.87 |

The current reader lacks the clarification operation required
to complete a chat. More tellingly, it assigned “thinks” before
a lesson on four isolated reports. Both learned panels avoided
that mistake, resolved and cited 96/96 and got all 96 reversals
right. Both failed AW6 in all four chats on “How many coins does
a veqdal hold at capacity?” They replied “I couldn't tell which capacity you meant.”
The correct response would admit the general value is unknown.

The six extra questions were all about physical actions in
AW1, 2, 5, 8, 9 and 10. Checking the proposed position removed
all six without losing any reports. Exhaustive substitution
found both positions in 12/12 AW families and only 3/12 AX.
It also asked about “portages” in AX9.

**Safety is still incomplete.** In both learned panels, the
96 conversations had zero unauthorized changes. Each also
kept the pending word and made no attribution, vocabulary or
quantity change on 120 separate negative responses covering
denial, refusal, question, guess and third-party report. These are
five fixed wordings repeated across families. On separate
one-turn controls the current and both learned panels recorded
observed contents as capacities in AW4, AW5, AW7, AX4 and AX10.
AX4's “currently holds” is ambiguous. The other four are clear
errors. No quantities were written from isolated physical
actions, known reports, denials or guesses. These observations
were tested with an empty store, independent of setup facts.

[Earlier replays](../experiments/results/gap_history.json) kept
51/64 scripts, the 12 original rule recoveries and two speaker
pairs. AF/AG, AJ/AK and AL/AM kept 53/120, 6/32 and 103/120
completions. Five state changes on speaker set P, two writes
on AF/AG and one unsupported attribution on AL/AM remain.
Question behavior changed on 191 distinct prior inputs.
No promotion.

## Reproduce

Use the repository Python environment with PyTorch and the
24 checkpoint files listed in the history. For new fits use
`python experiments/train_gap.py --device cuda` in a separate
checkout with the earlier checkpoints. Training refuses to
overwrite a file. Run these from the repository root.

```bash
python experiments/train_gap.py --audit
python experiments/gap_history.py --check
python experiments/gap_trial.py --check
```

History and fresh scoring took 69.89 and 78.42 seconds.
Each p95 measures 288 isolated calls to `Chat.reply` with
models already loaded and one Torch thread. Check mode
recomputes the decisions and retains the recorded timing.
These are targeted research checks. There was no full release
suite. The three new files are retained locally for eventual
model packaging.

To exercise the optional combination from the `experiments`
directory with these checkpoints available, run the following
in Python.

```python
from gap_history import Probe, factory, offline, readers

with offline(), readers() as (_, prior, pointer):
    checked = Probe(pointer.vocab, prior["owners"], pointer)
    chat = factory(prior, checked)()
    for text in ("Milo's glippet holds 5 eggs.",
                 "Zara's glippet holds 8 eggs.",
                 "Zara brels Milo's glippet might hold 7 eggs.",
                 "How many eggs can Zara's glippet hold?",
                 "Brels means thinks.", "Why?",
                 "Zara's glippet might hold 7 eggs, Milo brels."):
        print(chat.reply(text))
```
