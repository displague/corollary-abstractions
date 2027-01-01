# ADR 0255: Go on about the last answer

Status: accepted 2027-01-01.

## Why

[The review of every release](../REVIEW-what-was-lost.md) found six small things that Python
scripts could do and the chat could not. All of them go on about the answer just given.

## What

| You type | What answers it |
|---|---|
| "the circle one", "uh the 3rd", "none of those" | the list that ended with "Which one?" |
| "is that proven or just assumed?" | the entry's own status, and the Lean proofs it names |
| "what is it a special case of?" | the links the entry was written with |
| "where did you get that?", "says who?" | the entry's source, Wikipedia, Lean, your own messages, or its arithmetic |
| "actually, make the volume a third" | the last change, with one part said anew |
| "would that also work for force?" | the same change in the formula for force, or why it does not carry over |

`shelf.rs` keeps which entry, list or calculation the last reply came from. A message is read as
one of these questions only if every word belongs to such a question or names an entry. "Is it
raining?" after Ohm's law is not about the law.

Two things came with it. A question about a change no longer needs its question mark. And Ohm's
law, speed and Newton's second law are also solved for current, distance, time and acceleration.

## Result

A new writer wrote 60 short chats, opened after the code was frozen. Marked by the author of the
code:

| | Good last replies, of 60 |
|---|---:|
| v0.32.1 | not measured; its examples of the six failed |
| As frozen | 23 |
| After the repairs, on the same chats | 38 |

Only the 23 is a result on new chats. One reply of the repaired version was wrong and was mended:
it took "centripetal force" for "force".

**Most of the rest is the library.** It holds no law for momentum, weight, electric power, the law
of cosines, Boyle's law or the binomial theorem. Where nothing is recorded it says so: "nobody has
entered one, and not that there is none". Only 22 links say what is a special case of what.
