# 0224. Decide each word's role from its sentence, in the Rust session

Status: registered 2026-12-29, before code.

## Why

[0223](0223-why-reports-are-lost.md) found that the session gives a word
its most common role whatever the sentence. A Python probe got 91.8% of
held-out words right from context, against 86.2%.

## What will be built

`roles.rs` counts role sequences from the pinned training text the
session already loads. For each sentence it computes how likely each
role is for each word. Both readers ask it through the one function they
already share, `Reader::class`. No Python is involved at run time, and
the Python probe is deleted once Rust reproduces it.

A role from context replaces the common one only above a certainty
threshold. Thresholds 0.5, 0.8, 0.9, 0.95 and 0.99 are compared.

## Predictions

1. On the separate EWT development file, context gets at least 4 points
   more words right than the common role.
2. Over the 152 opened numbers, right answers rise from 43 by 2 to 6.
3. The lowest threshold adds a wrong answer. Some threshold at or above
   0.9 adds none on the sets or the keyed traps.
4. At most two existing session tests fail at that threshold.
5. Loading takes under 0.3 seconds longer.

## Rule for installing

Install the lowest threshold that adds no wrong answer on the opened
sets or the traps, loses no answer that was right, passes every session
test, and gains at least one number. A new author then checks it.
