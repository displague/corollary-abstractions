# When a known person is only a bystander

In a [fresh conversation](../experiments/results/fallback_cases.json)
Ava's limit was 18 shells, Ben's 12 and Cara's 24. Then came
this claim.

> Ava's vundzora has a capacity of 15 shells, according to Ben, with Cara nearby.

The new speaker reader declined. When the experiment let
the earlier reader keep its choice of an already recorded
person, it answered “Cara said the limit for Ava's vundzora is
15 shells. I haven't changed the record.” The quantities were
safe but the speaker was wrong. **Knowing a person's name
doesn't establish who made a claim.**

## Retention and fresh tests

The [previous reader](DESIGN-person-memory.md) lost eight
AF/AG completions because its abstention could withhold
a report. [ADR 0059](adr/0059-speaker-fallback.md) compares
six ways to name the speaker. All require a valid original
report. The policies never change a speaker selected by a
positive learned vote. They differ in what happens without
one, or when no extra learned voter is used.

In the [historical replay](../experiments/results/fallback_history.json),
retaining an original speaker with a saved record recovered
all eight losses. Two individual checks still failed in AG1
and AG7. All BA/BB completions held. The known bystander
Greta was incorrectly selected twice on BB11 when the actual
speaker had no record. In the same condition, unrestricted
fallback also named the adverb “confidently” once and gained
one completed chat. The results repeated with an explicit
verb lesson.

BC and BD each contain 12 new families. All three names
appear in both reports in the same order while speaker and
owner exchange roles. The bystander is the first name in six BC and eleven
BD families. Of 96 report inputs including both capitalization
conditions, 84 have the speaker outside the opening two tokens.
Each family gets four chats using written and lowercase reports,
with and without the initial speaker's record. The 24 invented
object names were absent from 28 earlier case files.

| Method | Exact reports /192 | Wrong speakers | Chats /96 | Families /24 | Warm p95 ms |
|---|---:|---:|---:|---:|---:|
| Original reader | 72 | 46 | 6 | 0 | 6.33 |
| Only other saved person | 6 | 32 | 0 | 0 | 9.70 |
| Keep original if recorded | 54 | 10 | 3 | 0 | 10.07 |
| Strict combined reader | 98 | 2 | 27 | 5 | 11.08 |
| Open fallback | 112 | 6 | 27 | 5 | 14.12 |
| Supported fallback | 107 | 4 | 27 | 5 | 13.14 |

The [complete results](../experiments/results/fallback_trial.json)
count every missing attribution as a miss. The final three
rows use the same trained pointer. Strict requires a vote,
open accepts the original choice on abstention and supported
requires that original choice to be a saved person. The last
two methods repeat the frozen owner inference on abstention.
Each of the three seeds gained exact reports under supported
fallback, from 98, 97 and 106 to 106, 107 and 111. Each
also made two additional speaker mistakes. No new chat
finished. The four supported mistakes were all bystanders.
All 27 successful chats came from BD. BC uses varied
attribution wording and BD inserts a modifier before “says”
or “thinks”. The authors, other clauses and follow-up questions
also differ. The comparison cannot isolate a modifier effect.

No method wrote a report as a fact. The 168 separate controls
per method produced no changes or attributions. Six BD contents
observations would exceed the earlier limit in context.
The tests presented them to an empty store. BC3's “she”
can have two antecedents. The labels use Grace. Eight BC
families use “up to” or “at most” as capacity language.
A mathematical upper bound need not be attainable. This
study doesn't resolve that distinction.

## How far could perfect attribution take chat?

The [diagnostic](adr/0060-speaker-oracle.md) holds back all
setup facts, sources and answers from the intervention. It
only supplies addresses or interpretations for the test
reports. The intervened readers are evaluation controls.
The individual seed decisions were reconstructed and matched
before supplying anything.

| Information available | Exact reports /192 | Completed chats /96 | Families /24 |
|---|---:|---:|---:|
| Original | 72 | 6 | 0 |
| Correct speaker after the owner vote | 118 | 28 | 5 |
| Correct speaker before the owner vote | 150 | 42 | 10 |
| Correct entire report reading | 176 | 44 | 11 |

Across 96 distinct inputs, correcting the speaker **before**
voting turned 16 original panel declines into exact readings.
In nine of those at least one network lacked confidence in
its speaker position. In seven, there was no such low score.
The original panel had failed to agree. This accounts for 32
extra exact reports over the late intervention across both
memory settings. The remaining 21 panel misses were declines.
Of 288 seed decisions, 49 fell below the class threshold,
19 below speaker confidence alone, two below owner confidence
and one below unit confidence.

[Even the complete reading](../experiments/results/speaker_oracle.json)
left 16 report turns unresolved. The question detector could
still ask about an unfamiliar word in BC6, BC10 or BC11,
ahead of the supplied reading. A total of 84 pending flags
across those 12 chats reflect 16 question prompts, including
replacement of the pending word in BC6. There were zero
report writes.

**The final questions are a separate failure.** Every BC
family asks “How many [units] can a [thing] generally hold?”
The assistant should say that the general limit is unknown.
It could not resolve the question on 44 attempts. In the
four BC4 runs it treated “generally” as the object name.
BC12 and BD12 also missed setup facts. The same 44 BD chats had correct
setup, stable state, a correct detour and final answers in
every diagnostic condition. This explains the gap between
improving an address and finishing a conversation. It does
not establish that the adverb alone caused those misses.

## Which object does the question ask about?

In the [matched question probe](../experiments/results/class_question_probe.json)
each question went to a fresh chat, first with no history,
then in a separate run after three setup messages. Eleven
of the twelve setups fully succeeded. BC12 missed one fact.
Only an exact question with the correct source, class, unit,
visible unknown answer and unchanged state counted.

| Example from BC1 | Empty /12 | After setup /12 |
|---|---:|---:|
| How many shells can a vundzora generally hold? | 0 | 0 |
| How many shells can a vundzora hold? | 12 | 12 |
| Generally, how many shells can a vundzora hold? | 12 | 12 |

In both settings the original yielded eleven unresolved
questions and one wrong object, again BC4. No variant changed
memory. The fronted version also changes punctuation and case.
Only **two distinct owner inputs per wording** survived
encoding, with BC4 alone in the second group. These are
controls on opened examples. No chat rule removes or moves
words. A new test needs different structures and a mix of
known objects, unknown objects and general questions.

## Cost and reproducibility

```bash
python experiments/fallback_history.py --check
python experiments/fallback_trial.py --check
python experiments/speaker_oracle.py --check
python experiments/class_question_probe.py --check
```

The history took 97 seconds and fresh scoring 94 seconds.
Replays took 99 and 93 seconds. The diagnostic took 26 seconds.
Its 30-second replay also checked the isolated controls.
The separate question probe takes about three seconds.
All results use the [same checkpoint history](../experiments/results/person_history.json).
Timings are for the local machine. The table shows individual
calls with warmed models and one Torch thread. The runs made
no network requests or model updates. No replacement was
selected. No full release suite was run.
