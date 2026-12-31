# 0241. One shape for every skill

December 30, 2026. The test below was fixed before the first comparison.

The [first design](../DESIGN-interactive-harness.md) (section 3.5) was a small
kernel with many specialists plugged into it. Rust got the kernel and not the
plug. Each skill added to `session.rs` had its own field, its own call, its own
conditions and its own way into the reply. Nothing could say what the skills that
stayed silent, or were not asked, would have said.

## The change

`skills.rs` gives every skill one interface. It reads a message, keeps what it
needs, and may offer a `Proposal`: what kind of reply, the text, how sure a trained
reader is, which amounts it used and its evidence. It never replies by itself.
One function, `admits`, says which offer may replace which reply. It holds today's
order of precedence and nothing new.

Six skills use it: exact calculations, formula scaling, claims per amount, rates,
counting and stories. The oldest readers, for lessons, shared events and
observed counts, still sit inside the session. They hold open questions between
messages and are a move of their own.

`ordinary.exe --compare` prints every offer after each reply, including those of
a skill that was not needed. That is how the next step will be judged.

## The test

No reply may change. Every reply is compared as bytes, with its evidence and its
replay checksum, between the build at `f242db1` and this one: all gate
conversations, all opened and practice messages, SVAMP, ASDiv-A, and 3,000 chats
shuffled together from them with corrections, "why?" and other skills' questions
mixed in. One difference is a failure.

## Result

52,836 messages in 16,031 chats: every reply is the same, byte for byte. In 41 of the
shuffled chats both builds crashed at the same place. That was an old fault in the
rates skill: a rate, then a message with other amounts in it, then the same rate
again. The plan was started afresh, found equal to the old one, and so not kept.
It is fixed in its own commit, with a test.

## Not done here

- The session still takes offers in a fixed order. Comparing them is the next step.
- Trained files are still named in code and not in a list.
