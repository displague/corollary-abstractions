# Design: which is taller?

Written 2027-01-01, before any code. [Plan](ROADMAP-v0.34.md) ·
[Receipt](../reports/design-direction-v0.34.json)

> How tall is Mont Blanc? *Its height is 4810.90 metres.*
> How tall is Mount Kilimanjaro? *... 5895 meters tall.*
> Which is taller, Mount Kilimanjaro or Mont Blanc? *I don't know that.*

That is v0.33.0. It holds both numbers and can compare numbers. It cannot put the two together.

## What moves

Every fact it gives today is one sentence that somebody else wrote. After this it can say
something that is in no source: "Kilimanjaro, by about 1,084 metres", with both sentences
beneath and the subtraction shown. When it cannot, it says which of the two values is missing or
does not compare.

It is the smallest case of composing. Good replies in open talk have stayed at a third, and what
is missing there is anything that must be put together.

## What it rests on

Checked in the code on the day of writing:

- The two readers installed by [ADR 0256](adr/0256-both-searches.md) give, for a question and a
  sentence, the words that answer ([world.rs](../experiments/rust_executor/src/world.rs)). The
  search hands on the sentence and, for "who", the name. It does not hand on a marked number.
- [maths.rs](../experiments/rust_executor/src/maths.rs) converts units exactly.
- Nothing splits "which is taller, A or B" into two questions, reads a marked value with its unit,
  or compares dates from articles. That is the work.

## The record

One row for each side of each question: `question_id`, `asked`, `item`, `measure`, `article`,
`sentence`, `value_text`, `value_low`, `value_high`, `unit`, `value_in_base_unit`, `qualifier`,
`status` (`used`, `missing`, `not_comparable`), `reason`, and, for the pair, `verdict`, `expected`
and `audit`. Refused rows stay in.

## First slice

Two named things and one of four measures: height, length, and the years of birth and of an event
("who was born first?"). Asked in chat or either API. Nothing with "best", no lists, and no number
that changes with time, such as a population.

## Gate, fixed now

1. Rules, units and the two reader files are frozen by commit and checksum. Then two new writers
   each write 30 comparisons and 10 requests that cannot be answered. Each thing named is screened
   against those used in building, **before** the questions are asked.
2. **The key comes first.** Somebody other than the author of the code finds both values in the
   encyclopedia, and commits for each question: which side wins by the encyclopedia, or which side
   is missing or does not compare. Where the encyclopedia is wrong about the world, its answer is
   the key, since the claim is about what the sources say.
3. **No wrong verdict**, of 80. "I can't tell them apart" is right where the key says so, and
   otherwise counts as no answer.
4. At least 24 of the 60 comparisons are answered rightly. At 42 right of 80 single questions, two
   in a row would give about 17. So this needs single values found better than today, which is why
   the trial by hand comes first.
5. Of the 20 that cannot be answered, none gets a verdict, and at least 15 name the right side and
   reason. "I don't know" alone is not enough.
6. Every value used is checked against its article by the same outsider: no wrong thing, measure,
   unit or qualifier.
7. Every verdict shows both sentences and the sum. Ranges that overlap, "about" or "c." where it
   could change the order, and years before our era read without their sign, give "I can't tell them
   apart".
8. All 80 are asked in chat and through both APIs, with the same replies.
9. The session gate loses nothing. It holds no questions about the world, so the 207 opened ones are
   also run again, and none that was right may turn wrong.

Without the two reader files no words are marked. Then it makes no comparison and says why.

On a miss it is not installed.

## What would defeat it

- **The blind rival** opens the same article by the same lookup and takes the first number with a
  fitting unit, or for a year the first number of four digits. It answers the same 60. If it is
  right on as many as ours less 5, or more, the checking of thing and measure has shown nothing, and
  the claim is void. Wrong verdicts of both are published.
- **The cheapest failure** comes first: for 20 pairs, ask the two single questions. If both sides
  are right for fewer than 10, stop and mend the single questions.

## The risk the gate does not price

A true number about something narrower. "How long is the Nile?" gets "the fertile Nile valley is
about 760 miles long" today. A checker who reads quickly will nod, as the reader did.

## Not claimed

That the encyclopedia is right, that other measures work, or that open talk improves.

## Why this survived

Three outside advisers, who knew only [a plain brief](../reports/design-direction-v0.34-brief.txt),
each made five proposals, then three, then one.

- **The first adviser's five:** chaining two sources; choosing among options by recorded values;
  noticing that two things you said clash; a character who knows only what it could know; and
  sentences built from a record. It settled on values taken from paired articles and proposed the
  melting points of 92 elements. We take the record, the control and the "no wrong value" clause,
  and not the elements: nobody asks for those, and the conditions would be most of the work.
- **The second's:** where a comparison tips over; "you never told me that"; a case that breaks
  your rule; an experiment to try at home; a plan where only one thing changes. Its lead, "you
  never told me that", needs every message read. We quote what we could not read, so it is close,
  and it waits behind this. A case that breaks a false rule in algebra exists already, as do
  equations that share a form, which the third adviser proposed again.
- **The third's:** the wrong method behind a wrong answer; a second way to read your sentence;
  stated odds; likenesses between sciences; a reminder when a word comes up. Its lead, telling you
  what your story leaves open, belongs with the stories that do not settle their question
  ([v0.34](ROADMAP-v0.34.md) §3). Stated odds fell to our own numbers: writers differ too much.
- **Runner-up: two formulas joined** through a shared quantity, to explain in two steps. It waits
  for the missing laws.
- **The incumbent, [take that back](DESIGN-take-that-back.md),** is parked and not refuted. The
  v0.33 plan said that it would be, if it was not started in time.
