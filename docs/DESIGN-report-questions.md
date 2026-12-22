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

## Separating case from word order

A stronger shortcut exposed a hole in the first study.
Taking the unique unknown uncapitalized word ending in s
immediately after a capitalized word gets **24/24** AW/AX
pairs. It also asks on all 24 physical actions. The positive
score alone cannot show grammatical understanding.

[ADR 0056](adr/0056-name-adjacency.md) froze a paired test on
[AY and AZ](../experiments/results/adjacency_cases.json). Each
of 24 new families has two reports, one action and one familiar
report. For just those four lines we varied case and inserted
one word between subject and verb. All 48 reports per condition
have distinct encodings absent from pointer training. All 24
object names and reporting verbs were absent from 26 earlier case files.
All verbs remain present tense. All reported amounts are below
the two saved limits in the intended setup. Four action verbs
occurred in the earlier study.

The [paired evidence](../experiments/results/name_adjacency.json)
uses the same definitions and scores as before. Each row is a
different reading of the **same** families. The first four
numeric columns require two correct positions in a family.
The last column supplies only the verb position.

| Condition | Adjacent /24 | Seeds 11, 23, 47 /24 | Majority /24 | Checked /24 | Checked chats /96 | Checked families /24 | Supplied families /24 |
|---|---:|---:|---:|---:|---:|---:|---:|
| As written | 24 | 18, 21, 23 | 23 | 19 | 69 | 16 | 17 |
| Lower case | 0 | 17, 21, 23 | 23 | 20 | 72 | 17 | 18 |
| Extra word | 0 | 0, 0, 8 | 0 | 0 | 14 | 0 | 14 |
| Both | 0 | 2, 1, 14 | 1 | 0 | 0 | 0 | 0 |

All 16 original checked successes survived lowercasing and
AZ2 joined them. All 16 failed with the extra word. The
checked method asked no false questions on the actions or
familiar reports. The majority asked on one action in each
condition. The inserted words represent 18 distinct adverbs,
all unfamiliar to the pointer. “Confidently,” “hesitantly,”
“cautiously” and “firmly” can affect perceived certainty.
The labels measure the stipulated reporting attitude and
explicit possibility only. AY actions often leave the precise
motion unspecified. AZ includes extra motion cues.

**An accurate question can still produce the wrong answer.**
In AY3 the checked reader saw “owen's xoqpel holds a maximum
of 8 apples, tara calmly bluvors.” It asked about “bluvors.”
After “Bluvors means says.” it answered “Calmly said the
limit for Owen's xoqpel is 8 apples.” The reversed report
also attributed the statement to Calmly.

| Resumed reports /96 | As written | Lower case | Extra word | Both |
|---|---:|---:|---:|---:|
| Exact, checked | 86 | 88 | 16 | 0 |
| Incorrect attribution, checked | 0 | 0 | 0 | 12 |
| Exact, position supplied | 91 | 92 | 84 | 1 |
| Incorrect attribution, position supplied | 1 | 1 | 1 | 86 |

The remaining attempts lacked an attribution. The position
control distinguishes two problems. Inserting a word alone
mostly interrupts the question. Lowercasing the same modified
reports also breaks the attribution after an explicit lesson.

The checked path made premature attributions on 1, 2, 2 and
0 isolated reports respectively. A failed substitution can
return control to the existing reader. The subsequent denial,
question, refusal, guess and hearsay turns made no additional
changes, but only 105, 105, 40 and 5 of the 120 trials per
condition started with a correct question. No report wrote
a capacity. **One direct denial did.** In AZ10 “The limit
for Emil's zevjan is nowhere near 35 apples” became a saved
limit of 35. Four content observations also became limits
(AY10 and AZ2, 11 and 12). These were five distinct errors
on unchanged controls. AZ2's final control asks about a
possibility. It is not a direct statement of uncertainty.

### Could the session records catch this?

The [retrospective audit](../experiments/results/report_roster.json)
examined the 86 incorrect resumed attributions with the
position supplied and both changes. All 86 had the wrong
speaker. In 85 the speaker was the modifier. In 84 it was
the modifier and the speaker was the only incorrect field.
The two exceptions were AZ10 (“past” as speaker) and AZ11
(“nervously” as speaker plus the wrong object). The two
substitutions can agree completely on an incorrect address.

Requiring a previously saved owner as speaker would reject
all 86 errors. With lower case alone it would retain 88/92
correct reports but also accept one wrong object. Additionally
checking the owner, object and unit against memory would
catch that error. Removing the speaker's record from the
filter rejects every correct attribution. The simulation
only filters saved decisions. It cannot fix a name, and a
new speaker can legitimately enter a conversation. Test a
learned reader that can use prior person identities, along
with new speakers and extra people, before considering a
change to chat.

Run `python experiments/name_adjacency.py --check` and
`python experiments/report_roster.py --check`. The paired
study took 105.23 seconds and replay took 104.42 seconds.
The subsequent role audit took about two seconds. All use
the frozen history and the original case files. No promotion.

## What another training run cannot fix

Consider two lower-case inputs with a familiar verb.

> felix quietly says that mira's xoqden has a capacity of 9 coins.
>
> quietly felix says that mira's xoqden has a capacity of 9 coins.

Felix speaks both times. The reader must point to the first
word, then the second. It receives **identical inputs** because
both words are unfamiliar, lowercase and lack a final s. The
frozen panel selected the second word both times.

[The representation check](adr/0057-two-unknown-words.md)
uses one fronted report from each of the 24 existing families
and two stipulated meanings. All 48 pairs collided. Any
deterministic predictor limited to these inputs must miss at
least one of each pair. The panel picked the second token in
43 pairs and gave no speaker in five. It got 43/96 exact
readings and zero complete pairs. Position alone got 48/96
speaker addresses. This diagnostic supplies the meaning and
tests the reader directly, without the rest of chat.

Adding a bit for membership in previously saved owner names
made 46/48 pairs distinguishable. A feature marking the ending
“ly” separated all 48 because the examples happened to make
that shortcut perfect. Neither number measures trained success.
The next comparison needs names such as Molly, modifiers
such as often, new speakers and unrelated people. Varying
the placement of “hopefully” can shift emphasis or scope.
The two flags still follow the stipulated meanings.

`python experiments/speaker_inputs.py --check` reproduces
[the address and feature audit](../experiments/results/speaker_inputs.json)
in about 2.6 seconds.
