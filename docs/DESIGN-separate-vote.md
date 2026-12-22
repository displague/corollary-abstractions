# Choosing the speaker separately

On [24 new families](../experiments/results/separate_cases.json),
separating the vote about the speaker let the assistant finish
five more conversations out of 96. **It also blamed the wrong
person six more times.** Keep the change experimental. Neither
the original reader nor this proposal handled bystanders reliably.

In BF10 the later vote failed to resolve this report.

> While Peter waits nearby, Jane quietly says Ethan's findalot might hold exactly 3 cookies when full.

The separate vote produced this reply.

> Jane said the limit for Ethan's findalot might be 3 cookies. I haven't changed the record.

The conversation finished correctly with and without Jane's
own capacity recorded. In BF1 a similar change was harmful.

> Ben, standing beside Iris, says Mia's felmorae has a capacity of exactly 3 shells.

The system attributed this to Iris in both memory conditions.
A bystander between the speaker and the verb appeared in all six
additional errors, across BF1 and lower-case BE5 and BE8.
These are three different texts, each tested twice.

## What changed

With [late strict voting](DESIGN-person-memory.md), two of
three owner readers must agree on everything before a second
panel gets a chance to refine the speaker. A disagreement on
the speaker alone can discard an otherwise usable reading.

In [separate voting](adr/0061-separate-speaker-vote.md) the
owner readers can agree on the claim, its scope, the owner's
identity, quantity, unit, object and both uncertainty flags
while leaving the speaker blank. An independent majority
of the same three trained person readers must then choose
the speaker. A blank proposal cannot become a fact. Even
with a valid speaker the system may only report it. All
earlier checks on the final addresses, amounts and taught
words still apply. Other kinds of reading keep their usual
votes. The question detector uses the original complete
owner panel in all conditions.

## Earlier evidence

[Retention replay](../experiments/results/separate_history.json)
found zero changes in the paired older rule, edit and word
lesson responses against late strict. Both still lose eight
AF/AG chats relative to the original. No completed lesson
conversations were lost on AW through AZ. With a supplied
verb position on the lower-case modifier challenge the new
vote gained four. Two previously unresolved statements in
the additional AZ controls now name the correct speaker.
The nine mistaken saves of current contents and AZ10's
incorrect save of a denial remain.

BA/BB gained two complete chats per condition. BC/BD went
from 98 to 124 exact reports, 27 to 41 complete chats and
five to nine complete families. Both methods made two
bystander errors. The new method realized 26 of the 32
additional exact reports suggested by the supplied speaker
test. The final class questions in BC still defeated both.

## Fresh results

[Scoring after `4abf0b9`](../experiments/results/separate_trial.json)
used three people per report. Two exchanged roles, the third
was present. BE kept the name order constant. BF put words
between the speaker and the reporting verb and changed name
order on every swap. Each script ran as written and with
lower-case reports, with and without the first speaker's
setup. Half of the families used a possibility inside both
reports. The 96 chats reuse 24 families.

| Speaker choice | Exact reports /192 | Wrong names | Completed /96 | All four /24 | Warm p95 ms |
|---|---:|---:|---:|---:|---:|
| First saved name mentioned, separate vote | 57 | 83 | 1 | 0 | 7.59 |
| Original owner panel | 90 | 52 | 20 | 3 | 7.22 |
| Late strict | 108 | 28 | 26 | 5 | 11.19 |
| Separate | 121 | 34 | 31 | 7 | 11.24 |

The owner panel declined 24 of 96 distinct report turns.
Separate voting recovered twelve structurally correct proposals
before choosing a person. In chat it gained thirteen exact
reports across the two memory settings. There were no lost
completions and no report writes. Of 31 completions, 23 came
from BE and eight from BF. Using speaker seeds 11, 23 and 47
alone with the same owner panel gained 14, 13 and 13 exact
reports. Wrong names rose by six, nine and four respectively.
Three further reports with the right speaker named the
bystander as owner. Among the reports actually attributed,
accuracy fell from 108/139 (77.7%) to 121/158 (76.6%).
The thirteen gains cover seven distinct texts.

**Where the bystander stood mattered.** In a [post-hoc
count](../experiments/results/bystander_positions.json), eleven
of 48 authored reports put the third person's name between
the speaker and the reporting verb. On all 44 presentations
of those reports neither policy got even one exact answer.
Separate voting made 34 bystander errors and declined ten.
Outside this group it made zero wrong speaker choices. This
grouping also varies with the author and the rest of the
sentence. Test the same words in different positions next.

All 24 container names were absent from 29 previous case files.
Under intended person marks the 192 encoded report inputs were
distinct and none matched the person training pool. Actual
chat used only successful setup. Setup passed in 90 chats
and all four final answers were correct in 80. None of these
numbers measure unrestricted conversation.

## A more serious failure

Late and separate produced identical results on 144 direct
checks, each with its own follow-up. The two memory settings
per wording gave 42/48 exact denials and 24/48 exact uncertain
statements. Six uncertain turns received the wrong act and
eighteen went unresolved. On 48 observations the assistant
made twelve capacity decisions and left 36 unresolved.

> At the moment, Mia's belvarin contains 3 stones.

In an empty session the system stored three as the limit.
Five observations produced this error and all five led to
invented answers. With an earlier limit in memory the store
blocked those writes. Six further follow-ups in BE2 went
unresolved. Only 133/144 follow-ups were correct.

## Reproduction

```bash
python experiments/separate_history.py --check
python experiments/separate_trial.py --check
python experiments/bystander_positions.py --check
```

The fresh trial needs the licensed local sample archive used
for the person input audit and all prior checkpoints. Scoring
ran offline with one Torch thread and no training. Historical
scoring took 126 seconds and fresh scoring took 90. Both
matched replays, timed at 125 and 91 seconds. Reproducing
the original fallback study took 92 seconds. The warm
timings above measure individual chat calls. Replay checks
decisions and reuses the recorded timings. This was targeted
verification. No release or default reader change.
