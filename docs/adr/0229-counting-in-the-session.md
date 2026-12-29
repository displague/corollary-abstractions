# 0229. Counting a category, in the Rust session

Status: registered 2026-12-29, before code.

## Why

v0.29's research setup answered 173 of 250 public counting questions, with
16 wrong. Ordinary chat and both APIs answer none, then and now. This is
the largest skill we had and never delivered.

It is also the kind of part we said we wanted: three small networks that
mark the amounts, the things and the category asked for. They were trained
only on generated sentences with invented nouns, so they know no facts.
What is a vegetable comes from Open English WordNet.

## What will be built

`counting.rs` runs the three networks, already ported to Rust and never
connected. It answers only if all three agree on every word, every noun is
in the dictionary, and every other reader declined. The answer names what
was counted and what was left out, so a wrong category can be seen.

The dictionary's nouns and their broader kinds become a second local file,
made from the same pinned archive.

## Predictions

1. On the 250 public questions, the session gets the same 173 right and 16
   wrong, within two.
2. The session gate loses nothing and gains no wrong answer.
3. On a new author's messages, at least 40% of the counts are right and at
   most one in ten answers is wrong.
4. Counts spread over several messages mostly fail. The networks read one
   message.

## Rule for installing

Install if predictions 2 and 3 hold. SVAMP must gain no wrong answer.
