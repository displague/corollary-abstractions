# 0251. One Rust program, and two everyday skills

January 1, 2027. Registered before the code.

## Why

The reasoning is Rust. The terminal prompt and the web server around it are 4,200 lines of
Python, and `chat.py` still hands some messages to older Python skills. Two people-facing
questions follow: what do I run to get everything, and why is it Python? The answer should
be one program.

## What

1. **`corollary`**, one program with no packages. `corollary` chats in the terminal.
   `corollary serve` answers both OpenAI-style APIs. Both use the one session.
2. **Names, tastes and greetings are on.** The user decided this after
   [0250](0250-a-second-try-at-names-and-proofs.md), knowing it missed its limit.
   `COROLLARY_NAMES=off` turns them off.
3. **The library.** "What is density?", "how are speed and density related?". It answers from
   the authored entries in `data/`, with the entry's name. Until now only Python chat could.
4. **Everyday maths.** Percentages, powers, roots, fractions, averages, primes, factors,
   units and one-step equations, each worked out exactly.

`serve_chat.py` stays for `corollary/kernel` and the two other older models, which published
results depend on.

## Installed only if

Two new writers, K and L, each write 30 maths questions, 20 library questions and 10 others.
They are opened once, after the code is frozen.

| | Right | Wrong |
|---|---|---|
| Everyday maths, 60 | at least 36 | at most 1 |
| Library, 40, of those the library holds | at least 60% | at most 2 entries for another subject |
| The other 20 | not scored | none answered wrongly by the new skills |

The gate loses nothing and gains nothing wrong. The public benchmarks gain no wrong answers.
On the same requests the Rust server and the Python server send the same replies.

## The first reading

On the frozen code `35d7b86`:

| | Needed | Got | |
|---|---|---|---|
| Everyday maths, 60 | 36 right, at most 1 wrong | **51, 1 wrong** | passed |
| Library, 32 held subjects asked | 20 right, at most 2 wrong | **9, none wrong** | **missed** |
| The other 20 | none answered wrongly by the new skills | none | passed |

The wrong one: "shirt is 40 and tax is 8%. total?" went to the list reader, which said 40.

The library knew most subjects and did not hear the request: "ohms law formula pls", "wat is
bayes theorem", "in logic what is modus ponens". **Second try, registered before the code:**
take away the words that only ask, and what is left must be exactly the name of an entry.
Two new writers, M and N, each ask 25 library questions and write 10 others. Same limits:
60% of the held subjects, at most 2 answers about another subject, and no answer to the
others. If it misses again, the library stays as it is and no third try is made here.

## The second reading, and the decision

On the frozen code `3490df6`. N wrote 26 library questions, not 25.

| | Needed | Got | |
|---|---|---|---|
| Library, 37 held subjects asked | 23 right, at most 2 wrong | **15, 1 wrong** | **missed** |
| The other 20 | no answer | none | passed |

The wrong one: "the law of cosines", which it does not hold, got "Cosine is Even". It now
says nothing there.

- **The Rust program is the way to run it.** `corollary` and `corollary serve`.
- **Everyday maths is installed.**
- **The library is built in and switched off.** `COROLLARY_LIBRARY=on` turns it on. No third
  try here. What it misses is mostly typing slips and descriptions, which names cannot reach.
- **Names, tastes and greetings are on**, by the user's decision.
- **Lean is 4.37.1.** The test of 537 kept claims passes on it: at least 430 settled, none wrong.

**Found on the way.** A calculation in the middle of a list let "x is 5" be taken for five
comics. The kept tests caught it: the list reader now hears that a calculation came between.

**Still Python:** `ordinary_native.py --qualify`, once, to make the word list and place the
trained readers; the three older models in `serve_chat.py`; the tests and the sealing tools;
and the chat-only skills in `chat.py` (taught terms, who said what, comparing formulas).
