# 0227. Rates, durations, rest days and undo, in the Rust session

Status: registered 2026-12-29, before code.

## Why

Rates and trips are the next skill on [the roadmap](../ROADMAP-v0.31.md)
that only plain chat has. Nine Python files read them. The two APIs
cannot use them at all.

A new author wrote 40 conversations (`experiments/rates_a.json`): 65
messages have an exact answer and 9 should be asked about. **The running
chat, with every Python reader behind it, answers none of the 65.** It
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

1. On the 65 opened numbers, at least 45 are right and none wrong.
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
