# Take that back

**Design only, and parked at [v0.33.0](TRIAGE-v0.33.md).** Planned for v0.31, v0.32 and v0.33, and
never started. Nothing has refuted it. Nothing here is built. It rests on
[one shared session](adr/0190-live-session.md).

> I have 9 lemons. Bea gave me 4. I bought 6 limes.
> How many lemons do I have? *13.*
> Bea never gave me those.
> How many lemons do I have now?

Nine, and the limes should not have moved.

## What moves

The shared session can correct some amounts with "instead", and can go back
to an earlier pace or duration. An older Python skill can drop a named change
to a formula. Nothing can withdraw an earlier reported fact and rework what
depended on it. After this, answers about reported amounts follow from the
statements still standing, or the assistant refuses.

## Where it stands

- The session keeps each message as typed, up to twelve
  ([session.rs](../experiments/rust_executor/src/session.rs)). A fresh
  session can therefore replay any subset. That gives an exact answer key.
- Amounts keep the message and position they came from.
- Undo for rates and trips moved into the session after this was written
  ([0227](adr/0227-rates-in-the-session.md)). It is separate from reported
  amounts. Undo for scaling exists only in Python, and neither API can reach it.
- Each message takes a number, including questions and refused requests.
  A withdrawal therefore cannot leave the transcript itself unchanged.

## The record

One record per case and route: `case_id`, `build_id`, `route`,
`statements_before` (line, text, reading), `target_line`,
`statements_after`, `state_before`, `expected_outcome` (`applied` or
`refused`), `expected_state`, `actual_outcome`, `actual_state`,
`changed_values`, `refusal_reason`, `control_state`, `pass`.

The replay is trusted. Finding which statement a person means is not.

## First slice

Withdraw one message by its number, for reported amounts only, in chat and
both APIs. It needs none of the Python undo code. Reading "Bea never gave
me those" comes after that works.

After a withdrawal, chat must not hand a turn to the older Python readers.
They keep their own memory and could answer from the withdrawn fact.

## Gate, fixed now

1. Cases and keys are committed before the code. None is edited later.
2. 200 cases, 50 each with 3, 4, 5 and 6 statements. The target is never
   the last one. Each has a number worked out from the text that changes
   when the target goes, and that differs from undoing the last statement.
3. On all three routes that number is right: 600 of 600. A refusal, or both
   sides declining, is a failure.
4. The reply also matches a fresh session given the text without the
   target, apart from message numbers. Citations keep the original numbers.
5. Ten more cases are worked by hand by someone else: 30 of 30.
6. 20 more cases where a later statement refers back to the target ("the
   rest"), and 20 where a later event becomes impossible: 120 of 120
   refused.
7. 20 more unclear requests: 60 of 60 refused.
8. After a refusal, every later answer is the same as if it was not asked.
9. A new check drives all three routes. It must pass before the command is
   enabled, and a later failure blocks release until it is disabled. The
   [session gate](../scripts/session_gate.py) covers one route today.

**Blind control:** delete the amounts recorded from the target and keep
everything else as it was read, with no replay. If it passes 3 and 6, the
cases do not test dependence and the claim is void. Undo-last fails by
construction, so it is only a check on the cases.

A construction failure (fewer than 200 valid cases) is reported as that,
not as a result.

## Stop and non-claims

Stop if any route cannot keep the original statements and their readings.

This covers one withdrawal at a time, of reported amounts. It does not
cover scaling, trips, rates, taught names, clarifying answers or restoring
a withdrawn statement.

This does not claim better reading of a first message, that people can say
which fact they mean, or that anyone wants it. Those are untested.

**The gate does not catch this:** Bo lends Ann $20, Ann later gives Bo
$20, and the loan is withdrawn. The second statement still reads and adds
up, but it was meant as repayment. The reply must show every changed
balance.

## Why this one

Three isolated inquiries produced fifteen directions
([receipt](../reports/design-direction-v0.31.json)).

- **Selected: take that back.** It is the only finalist whose answers can
  be checked exactly without new people, and it moves an ability out of
  Python.
- **Name the gap** (ask about the sentence it could not read) is parked.
  7 of 47 lost numbers were lost only because a clear amount sat beside
  an unread clause.
  It needs real people to show that being asked helps.
- **Store before linking** (record every number before reading it) is
  declined. The outside adviser set its own stop: 24 of 47 losses must
  leave no record. [The count by cause](adr/0223-why-reports-are-lost.md)
  does not show that yet. Its rule is kept: no record, no answer.
- Two ideas repeat ground already held, which supports it: answering when
  every reading agrees, and a learned reader checked by exact code.
- Personal phrasings, standing agreements, balanced books, shared
  accounts, plans, "always or only this time", explaining a difference,
  counting by voice, ignoring chatter and predictable limits stay in the
  [backlog](BACKLOG.md) until someone needs one.

[Did my lesson change the answer?](DESIGN-did-the-lesson-matter.md) keeps
its place behind this one. It needs facts that can be replaced and traced,
which this builds first.

**Habit suspended for this cycle:** no new experiment under `experiments/`
unless the live session runs it and the gate checks it.
