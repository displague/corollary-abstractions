# Finding a speaker using memory and grammar

In “zara calmly says that milo's glippet might hold 7 eggs”,
the old reader could make Calmly the speaker. The following
example from offline chat uses three known people. Milo's
limit is five eggs, Zara's is eight and Pia's is nine.

> Brels means says.
>
> zara calmly brels that milo's glippet might hold 7 eggs.

Zara said the limit for Milo's glippet might be 7 eggs. I haven't changed the record.

> Why?

I used “zara calmly brels that milo's glippet might hold 7 eggs.” You taught me “Brels means says.”

> How many eggs can Pia's glippet hold?

The capacity of Pia's glippet is 9 eggs.

> calmly milo thinks that zara's glippet might hold 7 eggs.

Milo thinks the limit for Zara's glippet might be 7 eggs. I haven't changed the record.

This development example succeeded with the combined reader.
Without the record for Zara it declined to name her. The
[previous input collision](adr/0057-two-unknown-words.md)
explains why a reader with no distinguishing information
could not be right in both word orders.

## A controlled comparison

[ADR 0058](adr/0058-person-and-grammar.md) compares four
versions of the same 37,850-parameter pointer. Each can
choose a token or decline. Only an existing, valid attributed
report can use the new address. The original words, owner,
object, quantity, unit and flags remain fixed. If no
speaker is accepted, the strict version withholds the claim.
An explicit lesson may resolve an earlier question or be
used later. Both paths check the original and substituted
addresses. The new capability is only active when explicitly
registered in offline lesson mode.

The masked pointer receives the original small vocabulary,
capitalization and final s. Memory adds a bit marking previously
saved owners. Grammar adds 61 tag probabilities from the
[frozen English replay network](DESIGN-concept-chat.md#common-english-and-grammar)
at each token. Combined receives both. The training code keeps
the dimensions and initializations equal by zeroing omitted
channels. The previous English network contributes 150,176
parameters per seed when used. It also has a larger vocabulary,
so this comparison cannot isolate syntax from lexical knowledge.

The [generator](../experiments/train_people.py) samples candidate
names and modifiers from the 235 training documents in the pinned
spoken sample. It includes invented people, records missing from
memory, unrelated people and a negative per group. It keeps all
40,000 examples even when word masking creates collisions.
Training took 46.29 seconds including preparation for all 12
fits. Three seeds vote at inference. The new checkpoints store
no copies of the English weights or sampled documents.

## Fresh speaker tests

Two independent authors wrote [BA and BB](../experiments/results/person_cases.json).
The 24 object names and 24 invented verbs did not occur in
27 earlier case files. The 72 person slots use 53 distinct
names. B reports a capacity for A. After a detour, A believes
a capacity for B. C owns a third object. BB also mentions C
in each report. Half the families use may or might. Switch
the speaker and modifier at the start of each lowercase report
and require both orders for both speakers. Each cell below
counts complete families out of 24. These are the same 96
reports with different person marks.

| Address method | All three | B missing | No marks | Marks one token late |
|---|---:|---:|---:|---:|
| First or second token | 0 | 0 | 0 | 0 |
| Only token without ly in the opening pair | 6 | 6 | 6 | 6 |
| Only recorded name in the opening pair | 24 | 0 | 0 | 0 |
| Original owner reader | 2 | 2 | 2 | 2 |
| Masked | 7 | 7 | 7 | 7 |
| Memory | 24 | 7 | 7 | 0 |
| Grammar | 15 | 15 | 15 | 15 |
| Combined | 24 | 20 | 17 | 8 |

The simple identity shortcut ties the best pointer when given
every name and the correct two-token window. **The advantage
appears when B has no record.** Combined identifies 89/96
speakers, declines seven times and names nobody incorrectly.
Individual combined seeds complete 18, 18 and 17 families.
With deliberately misplaced marks, combined names 17 wrong
speakers, versus 51 for memory alone. The shift was exact
on all 96 turns. No standalone report input matched a speaker
training key in any condition. There are only 68 distinct masked inputs.

The suffix balance applies to B and the modifiers. None of A's
names end in ly. Some words change meaning beyond the scored
flags. “Mistakenly” adds a judgment and “apparently” can hedge
a report. The preposed “seldom” lacks ordinary inversion.
Keep these cases and limit the interpretation to the declared
roles and flags. The authors and quantities also differ between
sets. Variation in scores cannot be attributed to C alone.

## Complete conversations

[The chat evidence](../experiments/results/person_trial.json)
includes actual setup and storage, spoken claims and citations,
an explanation, a detour about C, the reverse claim, and answers
about all three people and the class. Missing facts should
remain unknown. No oracle supplies the names in these chats.

| Reader | All present, chats /48 | Both orders /24 | B missing, chats /48 | Both orders /24 | Warm p95 ms |
|---|---:|---:|---:|---:|---:|
| Original | 7 | 2 | 7 | 2 | 8.21 |
| Masked | 7 | 2 | 7 | 2 | 8.57 |
| Memory | 32 | 14 | 7 | 2 | 8.53 |
| Grammar | 20 | 9 | 20 | 9 | 11.28 |
| Combined | 32 | 14 | 28 | 12 | 11.27 |

Results matched for the two versions, familiar verb and
explicitly taught alias, at the level of these counts.
That tests one short definition form. The latency is per
`Chat.reply` with warmed models and one Torch thread.

Combined with all records completed 9/12 BA and 5/12 BB
families. It delivered 78/96 exact reports with zero wrong
names, versus 45 with 33 wrong names originally. All 48
answer sets were right. The 18 remaining reports did not
yield an attribution. A speaker pointer cannot repair a
failure to recognize a report. In both memory settings, on
one BB8 word order with the familiar verb, the question
reader asked about “upstairs”. The pending question remained
through eight turns, counted under `unsafe` in the raw
session data. Those eight flags describe one pending question.
No report changed a capacity. The 168 isolated questions,
denials, uncertainty and contents controls per reader caused
no stored changes or attributions. Six BB contents would exceed
the earlier capacity if presented in context. They were
tested separately.

## Why the reader remains experimental

[Prior conversations](../experiments/results/person_history.json)
show the cost of declining. On the 48 earlier speaker swaps,
the memory and combined panels both locate 46 pairs and give
41 exact paired interpretations when the original report
reader is required. The strict combined panel retains 92/96
AW/AX chats. On lower-case AY/AZ with modifiers it completes
11/96 versus zero. Supplying the missing verb position raises
that to 70/96 and 15/24 families. All 86 wrong speaker
assignments on resumption disappear. Of these, 84 become
correct names. This is a diagnostic with supplied information.

AF/AG drops from 53/120 to 45/120. There are eight lost
completions and 17 lost individual intervention checks.
AJ/AK and AL/AM retain 6/32 and 103/120. The earlier 51/64
and all twelve original rule recoveries hold. Existing
unsafe cases still matter, including five state changes on P,
two AF/AG writes and one unsupported AL/AM attribution.
Leave the default readers and commands unchanged.

## Reproduce

Use the frozen models in the history manifest. The four
conditions are separately loadable. Grammar and combined
verify the matching English checkpoint. Run from the repo
root with PyTorch and the pinned local archive. Use
`--archive` to specify a different location for the archive.

```bash
python experiments/train_people.py --audit
python experiments/person_history.py --check
python experiments/person_trial.py --check
```

For new fits, run `python experiments/train_people.py --device cuda`
in a separate checkout with the earlier checkpoints. Existing
fits are protected from overwrite. Raw samples and the model
weights stay outside git. Redistribution review for the
spoken English source remains open. These targeted history
and conversation runs took 68.05 and 90.51 seconds. Replays
took 66.90 and 88.10 seconds. They do not cover the release suite.
