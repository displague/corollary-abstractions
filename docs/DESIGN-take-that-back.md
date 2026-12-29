# Take that back

**Design only for v0.31.** Nothing here is built. It rests on
[one shared session](adr/0190-live-session.md).

> I have 9 lemons. Bea gave me 4. I bought 6 limes.
> How many lemons do I have? *13.*
> Bea never gave me those.
> How many lemons do I have now?

Nine, and the limes should not have moved.

## What moves

Today a conversation can only grow. A person can add facts and, in some
older Python skills, undo the very last change. They cannot take back
something said earlier. After this, every answer follows from the
statements still standing, or the assistant refuses and changes nothing.

## Where it stands

- The session keeps each message as typed, up to twelve
  ([session.rs](../experiments/rust_executor/src/session.rs)). A fresh
  session can therefore replay any subset. That gives an exact answer key.
- Amounts keep the message and position they came from.
- "Undo" exists in three Python skills: rates, trips and scaling. Neither
  API can reach them.
- No code today withdraws a fact that is not the last one.

## The record

One record per case and route: `case_id`, `build_id`, `route`,
`statements_before` (line, text, reading), `target_line`,
`statements_after`, `state_before`, `expected_outcome` (`applied` or
`refused`), `expected_state`, `actual_outcome`, `actual_state`,
`changed_values`, `refusal_reason`, `control_state`, `pass`.

The replay is trusted. Finding which statement a person means is not.

## First slice

Withdraw a statement by number, for reported amounts only, in chat and
both APIs. Reading "Bea never gave me those" comes after that works.

## Gate, fixed now

1. Cases and keys are committed before the code. None is edited later.
2. 200 cases, 50 each with 3, 4, 5 and 6 statements. The target is never
   the last one, and the right result always differs from undo-last.
3. All three routes match a fresh session given the text without the
   target: 600 of 600, explanations included.
4. Ten cases are worked by hand: 30 of 30.
5. Every surviving statement keeps its reading, or the request is refused.
6. 20 cases where a later statement refers back to the target ("the
   rest"), and 20 where a later event becomes impossible: 120 of 120
   refused.
7. 20 unclear requests: 60 of 60 refused.
8. A refusal leaves everything unchanged.
9. The check runs with the [session gate](../scripts/session_gate.py) from
   the first day. One failure turns the feature off on every route.

**Blind control:** undo-last, given the same 200 cases. If it matches even
one, the gate does not show earlier withdrawal and the claim is void.

A construction failure (fewer than 200 valid cases) is reported as that,
not as a result.

## Stop and non-claims

Stop if any route cannot keep the original statements and their readings.
Port the existing undo first. If that fills the cycle, claim nothing new.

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
  Only 7 of 47 lost numbers were lost to one unread clause alone.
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
