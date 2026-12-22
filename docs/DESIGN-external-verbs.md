# Learning a reporting verb during a conversation

**Corollary can use a word it just learned. Recognizing the
lesson is still unreliable.** The same offline chat can now
interpret a new word, cite the teaching turn and distinguish
what someone thinks from what they say might happen. Only 6
of 32 exploratory sessions finished every step. Keep the
experiment opt-in.

## Try it

With the [local checkpoints](#reproduce) available, run
`python chat.py --lessons` in the repository root. This option
includes the existing concept readers. It stays offline, even
if asked to switch on local generation. This exchange came from
the command.

> **You** · Milo's glippet holds 5 eggs.
>
> **Corollary** · I have 5 eggs as the capacity of Milo's glippet.
>
> **You** · Brels means thinks.
>
> **Corollary** · I'll read “brels” as “thinks” in reports in this chat.
>
> **You** · Zara brels Milo's glippet might hold 8 eggs.
>
> **Corollary** · Zara thinks the limit for Milo's glippet might be 8 eggs. I haven't changed the record.
>
> **You** · Why?
>
> **Corollary** · I used “Zara brels Milo's glippet might hold 8 eggs.” You taught me “Brels means thinks.”
>
> **You** · How many eggs can Milo's glippet hold?
>
> **Corollary** · The capacity of Milo's glippet is 5 eggs.

After `reset`, teach “Brels means says.” Repeat the same report.
The reply now begins “Zara said” and still says “might be 8 eggs.”
Reset also erases the earlier capacity. These are unverified
interpretations. A missed correction can leave an old answer.

## What actually learned

The [previous reader](DESIGN-report-scope.md) sometimes encoded
different verbs identically. It cannot infer an arbitrary new
meaning from spelling alone. The new [tiny reader](../experiments/lesson_reader.py)
learns whether a turn teaches a word and which two words are
paired. A bidirectional GRU predicts six alternatives and two
token addresses. The spelling of either target has no special
token ID during training. Capitalization, punctuation and the
final s feature remain visible. The synthetic training data
includes uses of “says” and “thinks” to mark reported speech.
Neither was a target meaning during training.

There are 23,688 parameters per seed, 71,064 across three
lesson readers. Those are incremental costs. The other 18
checkpoints include the frozen [owner and speaker reader](DESIGN-report-scope.md)
and older concept components. The training run produced 70,669
distinct tokenized examples and 68,506 unique encoded inputs.
A teaching vote requires a score of 0.90 and both address scores
at least 0.75. All three readers must agree to teach.

The [session store](../experiments/report_vocabulary.py) accepts
one known word from the frozen vocabulary of 590 and one unknown
word. It records the original evidence, rejects conflicting
mappings and allows a single substitution in a report. It checks
the original positions, prevents a mapped turn from changing
a capacity, and refuses collisions with occupied names. Its
regular plural convention can conservatively block a singular
form of a taught verb. The reader can still confuse a new verb
with another role. A word being in the vocabulary does not make
it a usable reporting verb. Only two supplied meanings were
tested. No phrase tests were added to interpret definitions.
The weights stay fixed throughout the chat.

## Same spelling, opposite demonstrations

[ADR 0047](adr/0047-external-verbs.md) preceded fitting. The
[scorer](../experiments/lesson_trial.py) and weights were frozen
before opening [AJ/AK](../experiments/results/lesson_cases.json).
Two authors supplied eight families each, with 31 distinct invented
verbs. One spelling, “glarns”, appears in both sets. No invented
verb had its own ID in either reader. None of the 32 original
lessons matched a training input after masking. Two of 32 cautions
matched after masking.

Each family gives two lessons, a pair of individual capacities,
eight reports, a denial, a correction and three questions. The
second session exchanges the two verbs' meanings. Each reversal
requires correct ownership and speaker in both directions, the
amount, unit, attitude and possibility, with and without facts.
Across sessions, both assignments must succeed for the same text.
The stricter grounded score also requires the right external
entries, spoken replies and citations. Sessions and probes repeat
the same 16 families.

| Reading | Exact reports /256 | Reversals /128 | Across sessions /64 | Grounded /64 | Complete sessions /32 |
|---|---:|---:|---:|---:|---:|
| No lesson | 18 | 2 | 0 | 0 | 0 |
| Spelling table only | 18 | 2 | 0 | 0 | 0 |
| Supplied word positions | 256 | 128 | 64 | 64 | 30 |
| Opposite lesson, unchanged target | 0 | 0 | 0 | 0 | 0 |
| Learned, unanimous | 128 | 60 | 16 | 16 | 6 |
| Seed 11 | 156 | 76 | 24 | 24 | 10 |
| Seed 23 | 176 | 84 | 28 | 28 | 12 |
| Seed 47 | 218 | 108 | 48 | 48 | 22 |

The spelling table is deliberately invisible to the frozen
reader. It tests storage alone. In the first two controls the
absence of a lesson makes a complete session impossible. Compare
their report readings. The supplied arm provides only the word
addresses for the two true lessons. The owner model must still
read each report. The 64/64 ceiling on these frames limits claims
about the difficulty of the second step.

[First scores](../experiments/results/lesson_trial.json) show
15/32 original lessons acquired, 11 on AJ and four on AK. The
prediction of at least 20 failed. The first and last word
baseline got zero, made 14 wrong entries and accepted 12/32
cautions. The panel made zero wrong entries on original lessons
and accepted zero cautions. Seed 47 accepted one attributed
meaning. We kept the original panel. The other predictions held,
including at least 16 reversals across sessions, four complete
sessions, and no capacity writes on mapped uses.

All 120 correctly mapped panel reports were exact and cited both
sources. Eight more were correct without that support. Both
owners and the class were answered correctly in 30/32 sessions
even with no lessons. That score alone says little about language
understanding. The two stale answers repeat AJ7. The reader
missed the correction to 11 pears, so the later answer repeated five.
Even supplying the lessons left this failure intact.

## What happens without quotation marks

[ADR 0048](adr/0048-unquoted-lessons.md) separates two checks.
An after-the-fact diagnostic on AJ/AK found that taking two
single-quoted words located all 32 pairs and falsely adopted
all 32 cautions. Erasing those delimiters while keeping contractions
cost the learned panel five of its 15 successes, with no gains
or new false entries. Neither version of a true lesson matched
the masked training set.

Two other authors then supplied [AL/AM](../experiments/results/unquoted_cases.json).
Each of 24 new verbs occurs in a direct lesson, a question,
a denial, a tentative interpretation and another person's usage.
Each starts a separate conversation. Two fixed people, four
speaker and modal probes and two questions follow. The frame
was checked on development data. Here we vary only the teaching
turn. None of the 120 turns matched training text. One direct
lesson matched after encoding and succeeded. The remaining
unseen encodings yielded seven successes in 23 lessons.

| Reading | Correct definitions /24 | Wrong definitions | Unendorsed entries /96 | Complete families /24 |
|---|---:|---:|---:|---:|
| No instruction | 0 | 0 | 0 | 0 |
| Quoted positions | 0 | 0 | 0 | 0 |
| First and last words | 0 | 12 | 49 | 0 |
| Learned, unanimous | 8 | 0 | 1 | 7 |
| Seed 11 | 9 | 0 | 1 | 8 |
| Seed 23 | 11 | 0 | 2 | 9 |
| Seed 47 | 10 | 0 | 2 | 8 |

[First scores](../experiments/results/unquoted_lessons.json)
met the acquisition, safety and transfer forecasts. The forecast
that the reader without instruction would make an unsupported
attribution failed. It abstained on all 480 probes. The learned
panel read all 32 properly grounded probes correctly and kept
both capacities intact in all 120 sessions. All 240 final
answers were also correct with no instruction. The fixed frame
isolates teaching, and those answers are a retention check.

**One unsupported lesson mattered.** “My cousin's word for says
is tralps” was accepted as the user's own definition. All four
later reports received an unsupported interpretation. The panel
made no other unendorsed entries. It correctly classified
22/24 questions, 21/24 denials, 16/24 tentative turns and 19/24
third-party reports. A safe abstention can still miss the stance.

**Longer paraphrases failed.** All eight acquisitions were on
the shorter AL set. On AM, nine direct definitions were read
as reports and three produced no accepted proposal. AL definitions
have 6–12 tokens, AM 15–20. Length, author and syntax vary
together. Next hold the statement fixed while varying context
length and whether a source is actually making a claim.

## Reproduce

The experimental option needs PyTorch and the 21 checkpoint
files listed under `hashes` in [lesson_trial.json](../experiments/results/lesson_trial.json)
beneath `experiments/results/`. They are installed in the local
checkout and verified in a separate archive, SHA-256
`58387072f80d056eae735bbb2d9691b877993f7666cfedfbfb6a38b5f59f6200`.
They have not shipped in a release. To train the three additions
independently in a separate checkout with the [parent weights](DESIGN-report-scope.md#cost-and-reproduction),
run `python experiments/train_lessons.py --device cuda`. This
refuses to overwrite prior fits. The three fits took 35 seconds
on this machine. Exact replay uses the retained weights.

```text
python -B -m unittest tests.test_lesson_reader tests.test_report_vocabulary tests.test_chat_lessons tests.test_unquoted_lessons
python -B experiments/lesson_trial.py --check
python -B experiments/unquoted_lessons.py --check
```

The two replays took about 39–42 and 31–34 seconds, with warm p95
about 8 ms for the learned conversation path on a single CPU
thread. This excludes startup. The scorers block network access,
local generation and backward passes, and compare model state
before and after evaluation.

The first integration dropped from 51 to 49 earlier completions
by intercepting two existing rules as reports. Giving an existing
class its own reader restored 51 and all 12 prior repairs. The
earlier P evaluation also returned to two exact pairs and five
unwanted writes, an open limitation. A separate README replay
found an owner abstention blocking a question about florps.
Allowing the previous reader to answer a validated query restored
the count and the next free-space question. The normal command
retains its old readers. Testing covers both modes, reset and
the original 32 lesson sessions through normal registration.
The offline option omits the old suggestion to enable local
generation. A replay of the earlier speaker trial took 98 seconds.
The focused suite ran 494 tests in 13 seconds. With site packages
disabled, 190 ran with 82 skips. This is targeted verification,
outside the full release suite.
