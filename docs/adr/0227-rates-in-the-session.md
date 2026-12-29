# 0227. Rates, durations, rest days and undo, in the Rust session

Status: registered 2026-12-29, before code.

## Why

Rates and trips are the next skill on [the roadmap](../ROADMAP-v0.31.md)
that only plain chat has. Nine Python files read them. The two APIs
cannot use them at all.

A new author wrote 40 conversations (`experiments/rates_a.json`): 69
messages have an exact answer and 9 should be asked about. **The running
chat, with every Python reader behind it, answers none of the 69.** It
does answer its own phrasings, such as "I can run 20 miles per day" then
"What if I rest every third day?", so the readers work. They accept
running, walking, cycling, driving and reading, in a few sentence shapes.

## What will be built

`rates.rs` keeps one plan per chat: an amount of anything per period, and
optionally a duration, a target and days off. Every number in a message
must find a place in the plan. A number left over, another person, a
doubt, or a change it cannot place makes the plan unusable until a
complete rate is given again. Each accepted change is a snapshot, so undo
restores the last one, or the last different value of one part.

The reading is written by hand, not learned. The word lists are time
units, number words, and cues such as "off" and "back". Units of the
thing counted are whatever noun the person used.

It answers only where every established reader declines.

## Predictions

1. On the 69 opened numbers, at least 45 are right and none wrong.
2. None of the 9 unclear messages gets a number.
3. The session gate loses nothing and gains no wrong answer.
4. On a new author's conversations after the freeze, at least 30% of the
   numbers are right.
5. That author finds at least one wrong answer. Hand-written readers have
   failed this way each time.

## Rule for installing

Install if a new author's numbers are at least 30% right, wrong answers
are at most one in ten of the answers given, and prediction 3 holds. A
wrong answer found that way is repaired, and another new author checks it.

## Results, 2026-12-29

**Installed.** Two new authors wrote 40 conversations each. Each was given
only the brief, never the reader or its results.

| Set | Numbers | Python, right | Python, wrong | Rust, right | Rust, wrong |
| --- | ---: | ---: | ---: | ---: | ---: |
| `rates_a`, opened while building | 69 | 3 | 4 | 58 | 0 |
| `rates_b`, new author, frozen reader | 93 | 6 | 6 | 52 | 4 |
| `rates_c`, new author, after repair | 97 | 3 | 9 | 56 | 0 |

**Correction.** This record first said Python answered none of them. The
scorer did not know the wording "I get 120 glasses from 15 × 8", so it
missed 12 right answers and 19 wrong ones. Those come from the older
word-problem reader, not from the rates reader. The Rust numbers did not
change: its replies never use that wording.

- **1 held.** 59 of 69 at the freeze. Repairs later cost one.
- **2 held.** No unclear message got a number in any of the three sets.
- **3 held.** The older sets lost nothing and gained no wrong answer.
- **4 held.** 56% and 58%, against 30% predicted.
- **5 held.** The first new author found four wrong answers. One was an
  older fault: "I wash 14 windows an hour" was counted as 14 windows. In
  another, a change nobody read was forgotten when a new rate arrived.

After the third set, "goes in?" stopped being read as a unit. All three
sets are now in the session gate. SVAMP rose from 3 right to 5, none
wrong.

## What it does not read

It declines about four in ten. The usual reasons are a rate made of two
rates ("24 mugs per batch, 3 batches a week"), days off given by name, a
break inside a session, a bare new value ("bump it to 75"), and a second
person. The other person comparisons in the Python version are not moved.
