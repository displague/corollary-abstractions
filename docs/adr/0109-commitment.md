# 0109. When does a number count as the user's evidence?

A user reports that a tin contains six sticks. After an aside about
the garden they ask how many sticks are in the tin. Now change
the original statement to a denial that the tin contains six.
The right response changes to unknown. A reader can answer the
first question by copying a number. Getting both right requires
more.

**Keep the ordinary word reader and the Rust stance panel as
research candidates. Neither qualifies to replace normal chat.**
A frozen sentence encoder helped on one writer, then lost to words
on the next. The best word reader got only 25/48 answers right
there. All 208 setup replies on that population fell back to
generic text. No new option or default component ships from this
comparison.

[Training design](../../experiments/owner_replay/COMMITMENT.md) ·
[First comparison](../../experiments/results/commitment_chat.json) ·
[First reference](../../experiments/results/commitment_reference.json) ·
[Priority change](../../experiments/owner_replay/RESERVE.md) ·
[Replication](../../experiments/results/reserve_chat.json) ·
[Second reference](../../experiments/results/reserve_reference.json) ·
[Alternative prompt](../../experiments/results/reserve_reasoned.json)

## One line at a time

Use both earlier [stance populations](0105-endorsement.md) as open
training data. Each supplies 24 pairs of otherwise matched statements.
Mask the literal values. Preserve the words, including names. Each
line is an assertion or an unconfirmed mention. Compare normalized
word and bigram counts against frozen MiniLM pooling and pooling
plus the contextual state at the masked token. Fit positive and
negative labels individually or fit the differences between
positive and negative examples. Center predictions on the training
mean. Flip half the differences for a negative control. The
[fits](../../experiments/owner_replay/commitment.py) use ridge
regression with a fixed penalty. No random initialization or seed
selection. Test calls see one sentence, never both variants.

Training on one earlier author and testing the other in both
directions gave the ordinary word model 7 and 4 complete sentence
pairs and 5 and 1 complete chat pairs. With the masked state these
were 14 and 9 sentence pairs and 7 and 3 chat pairs. For the new
tests fit both authors together, freezing all weights. Neither new
writer repeated a masked training sentence. This exact check cannot
exclude similar constructions.

Twenty-four new histories per writer include bystanders and a
topic switch. One sentence changes while keeping the same number
and whitespace length. Eight denials, eight unconfirmed reports
and eight possibilities contrast with direct assertions. The same
question follows each history. In half the stories the direct
statement conflicts with another observation. In the rest its
absence makes the quantity unknown. Each author and answer key
were separate. Only the first test included first-person ownership.
The second required positive qualification or explicit assent too.
In its case 16, a checked count was interpreted as current in the
absence of any intervening change.

## Two replications

Entries give the first and second writer's scores in order. Each
pair requires both requests correct. Chat must select the right
property as well as the value or action. Plain final-value scores
happened to agree with these totals. Qwen receives the same user
lines together and the directness policy as instructions. Chat
processes each turn separately. The joined prompt has no prior
assistant mistakes. Wrong numbers are included among errors. The
denominator includes every unscored request.

| Method | Right /48 | Wrong numbers | Unscored | Pairs /24 | Median ms |
|---|---:|---:|---:|---:|---:|
| Plain chat | 0 / 0 | 0 / 0 | 48 / 48 | 0 / 0 | 2.29 / 2.26 |
| Accept every mention | 19 / 21 | 16 / 18 | 0 / 0 | 2 / 2 | 2.40 / 2.43 |
| Ordinary words | 26 / 25 | 12 / 9 | 0 / 0 | 9 / 6 | 2.92 / 2.71 |
| Ordinary masked state | 29 / 24 | 10 / 6 | 0 / 0 | 12 / 5 | 14.87 / 10.52 |
| Previous Rust panel | 22 / 18 | 0 / 5 | 21 / 20 | 9 / 5 | 3.22 / 3.07 |
| Words and panel agree | 19 / 17 | 0 / 4 | 27 / 24 | 6 / 5 | 3.64 / 3.40 |
| Qwen2.5-1.5B | 16 / 21 | 16 / 17 | 0 / 0 | 1 / 1 | 61.06 / 78.61 |
| Same Qwen, brief reasoning allowed | 12 / 18 | 13 / 11 | 2 / 7 | 0 / 3 | 75.29 / 75.48 |

The first test led to the choice of ordinary words and the ordinary
masked state for replication. Retain the other results. On the first
writer, ordinary pooling got eight pairs, taking differences got
six with words, seven with pooling and nine with the masked state.
Scrambling polarity gave two, one and three respectively. The
eight-word control identified no assertion pairs but completed one
chat pair. An error on a different line can yield a right answer.

Ordinary words and the masked state correctly classified both
changed sentences in 16 and 20 stories, falling to eight and five
on the second writer. That writer's positives fooled both readers.
They rejected 15 and 16 direct assertions respectively. All their
completed chat pairs met the source checks. For MISSING that means
the requested property and absence action were right. There is no
positive source requirement for MISSING. The masked state produced
one otherwise correct answer on the first author without the right
source. On the [prior inventory test](0104-constant-words.md),
accepting every mention solved 12 pairs, ordinary words eight,
the masked state seven and the Rust panel one.

The second prompt was added after the primary results. It permits
brief reasoning and an explicit final line. No generation hit the
192-token cap. Two and seven outputs could not be scored. It
improved complete pairs on only the second writer. The word reader
won six stories and lost one against the strict reference there.
Against the alternative prompt it won five and lost two, with one
shared success. Those are small samples. The Rust panel had more
pairs but fewer individual correct answers than the strict reference.
These are specific comparisons with a local 1.5B model. They do
not establish general conversation ability or a public benchmark win.

## Protect an existing answer

The [early proposal](../../experiments/results/commitment_public.json)
used word differences. It displaced an accurate reply when a
reader said they read more slowly than usual. The [reserve option](../../experiments/owner_replay/reserve.py)
allows explicitly injected readers to observe only turns left
unanswered by installed offline components. They can miss handled
corrections. The history holds the last seven forwarded statements.
The dangerous case is a new value
accepted elsewhere while the candidate still remembers an old one.
Before promotion test this with fresh corrections and reset.

[Five configurations](../../experiments/results/reserve_public.json)
preserved all 1,750 individual public answers and the same 11/16
passing scripts. The public tests reset each time, so this measures
interference, with little opportunity for a multi-turn gain.
The disputed habit recovered. Each configuration still changed
four turns in three already failing scripts. Three changes replaced
fallback replies. The remaining one changed an explanation. Accepting
everything repeated a denied 25 in that explanation, a new forbidden
answer. Ordinary words and the panel gave the correct 12 with the
original observation, and 21 on both relays, without repairing the
earlier turns in those conversations.

Both priorities produced identical final answer hashes on the new
assent histories. The prior detour answers also matched across the
four repeated configurations. The first test had 198 generic setup
replies out of 208. On the second, every setup reply fell through.
That leaves considerable uncertainty about handling interruptions.

## Cost and reproduction

Conversation timings use warm per-history medians including Chat
construction, all user messages and final answer. They exclude
shared setup, the property fit and verification. The main trials
ran on Python 3.14.3, Torch 2.10.0+cu130, one CPU thread for the
readers, and GPU for the reference. The first encoder load took
3.21 seconds, plus 90,852,864 parameter bytes. The word classifier
can run without that encoder. The two strict references took
4.91 and 5.08 seconds to load. The reasoning run had 3.12 GB
peak allocated GPU memory and reused the model for both writers.

A [separate runtime check](../../experiments/results/reserve_runtime.json)
on Python 3.13.12 and Torch 2.13 repeated three rotating orders
over all 192 histories and 16 scripts. Median times ranged from
8.36–8.48 ms for original Python, 5.88–5.97 for batched Python and
3.24–3.28 for Rust. The complete outputs, reasons, setup replies
and scripts matched. Among 637 distinct lines and three seeds,
1,044 eligible comparisons stayed within 0.000010 absolute error,
867 were ineligible, and no close decision required retry.
All 2,655 timed native projections used the qualified path.

Follow the [Rust panel prerequisites](0105-endorsement.md) and
[encoder setup](0108-contextual-quantities.md). Use the project
Python 3.13 as `$py` and the system 3.14 interpreter as `python`.
From the root use an absent output directory for training, or
skip training when installed. The [27 independent files](../../experiments/results/commitment_fit.json)
weigh 282,471 bytes. A second build reproduced every byte.

```powershell
python -B -m experiments.owner_replay.commitment experiments/results/commitments
python -B -m experiments.owner_replay.commitment_trial verify
python -B -m experiments.owner_replay.commitment_trial reference
python -B -m experiments.owner_replay.commitment_trial chat
& $py -B -m experiments.owner_replay.commitment_trial public
python -B -m experiments.owner_replay.reserve reference
python -B -m experiments.owner_replay.reserve chat
python -B -m experiments.owner_replay.reserve public
python -B -m experiments.owner_replay.reasoned_reference --commitment
& $py -B -m experiments.owner_replay.stance_compare --reserve
```
