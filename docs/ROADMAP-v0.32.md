> **Closed at [v0.32.0](RELEASE-v0.32.0.md).** Remembering (§1.1) and the skills of §4.3
> shipped. The [triage](TRIAGE-v0.32.md) says where each item went. Taking a fact back (§1.2)
> was not started and is [v0.33](ROADMAP-v0.33.md) §2, the changed word (§2) joins v0.33 §1,
> and the rest of §3 and §4 are v0.33 §3 and §4.

# Roadmap v0.32: take that back

[Release](RELEASE-v0.31.0.md) · [Triage](TRIAGE-v0.31.md) ·
[Design](DESIGN-take-that-back.md) ·
[Receipt](../reports/design-direction-v0.32.json)

**Rules for the whole cycle.** A skill counts once chat and both APIs run it through
the one Rust session and [the gate](../scripts/session_gate.py) checks it. Nothing in
§2 to §4 starts before §1's first slice is built and decided, except what the user moves
ahead (§4.3).

## 1. Take that back

Withdraw something you said, and keep everything else.

1. **Prerequisite: stop forgetting. DONE**
   ([0247](adr/0247-keep-what-was-said.md)). After a word problem, a name or small
   talk, 38 of 40 questions about an earlier amount are answered, where v0.31.0
   answered 2. The reply quotes any message that may have changed it.
2. **First slice.** Withdraw one message by its number, for reported amounts, in chat
   and both APIs. The [gate and its 200 cases](DESIGN-take-that-back.md) are fixed
   before code. The blind control deletes the fact without reworking the rest. If
   that passes too, the claim is void.
3. Then: "Bea never gave me those", in your own words.
4. Then the cookie conversation, whole, in chat.

## 2. The word that changes a story

Both readers take "came to all but $385" as "came to $385", and answer questions a story does not
settle. Four kinds of practice and a list of words have failed
([0246](adr/0246-words-the-answer-leaves-out.md)). Do not try a fifth recipe or a
longer list.

There is no design yet. The open idea: read the story again with one word taken out.
If that should change the calculation and the reader's choice stays the same, ask.
Measure it on the 1,917 opened stories before building, and register what would
defeat it first.

## 3. Read more of what new people write

- Counting: 74 of 250. It leaves alone most lists it could answer.
- Two boxes: answer when the owner does not matter, ask when it does.
- "The volume on the speaker" and a change to the room next door are answered wrongly.
- **The next public test must be new.** SVAMP and ASDiv-A are both opened.

## 4. Finish moving the skills only chat has

1. Remove the nine Python rate files, after "Go back" and "a 300 page book" are read
   and a new writer's set is compared.
2. Scaling: "no wait, make that triple" and follow-up edits.
3. **"Times 30" and Lean proofs: DONE.** New writers' claims: 70 of 100 settled, none
   wrong. Carried results: 40 of 44 ([0250](adr/0250-a-second-try-at-names-and-proofs.md)).
   Moved ahead of §1 by request. Next: square roots, |x|, primes and 2^n.
   **Names, tastes and greetings: on by request** (0251). 38 of 76, none wrong, where 46
   were needed. Do not add more phrases.
   **Everyday maths: DONE** ([0251](adr/0251-one-rust-program.md)). **The library: DONE**,
   by meaning, 15 of 20 ([0252](adr/0252-a-real-conversation.md)). **Conversation: on by
   request**, and short of its bar: 34% good, 23% bad. **People and places: on**
   ([0253](adr/0253-knowledge-of-the-world.md)), 36 of 80 right and 21 beside the point,
   short of its bar. Chat is no better: 32% good, 26% bad. Next: a trained reader that
   checks whether a sentence answers, composed replies, and the laws `data/` lacks.
4. Who said it, taught names, finding an earlier statement. 26 files.
5. The chat shell and references. Eight files, last.

## 5. Standing checks

Run [`session_benchmarks.py`](../scripts/session_benchmarks.py) with every release,
and try the [Codex steps](CODEX.md) by hand. Bring the cold reading under 5 minutes,
or stop needing it when only line numbers move.
