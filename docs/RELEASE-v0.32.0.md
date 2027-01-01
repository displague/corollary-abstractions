# v0.32.0: One program you can talk to, and how often it is right

[Previous release](RELEASE-v0.31.0.md) · [Closed plan](ROADMAP-v0.32.md) ·
[Triage](TRIAGE-v0.32.md) · [Next plan](ROADMAP-v0.33.md) ·
[Discoveries](DISCOVERIES.md) ·
[Blog: The skull has 28 bones](blog/the-skull-has-28-bones.md) ·
[Run it](CODEX.md)

## It knows something about the world, and quotes beside the point

**Before.** It knew no people, places or events. It had a dictionary, a library of
formulas and what you told it.

**Now.** It looks a question up in Simple English Wikipedia, up to November 2023, quotes
one sentence and names the article. It writes no facts itself.

| New questions by two new writers | Needed | Got |
|---|---:|---:|
| Right, of 80 | 40 | **36. Missed.** |
| Quoted something that does not answer | at most 12 | **21. Missed.** |
| Questions nobody can answer, answered anyway, of 20 | at most 2 | **0** |
| Chat replies good / bad, 144 replies, two judges | 60% / 5% | **32% / 26%. Missed.** |

It is on because it is right more often than wrong, says where each sentence is from, and
invented nothing. A stricter limit was set afterwards: on the same questions it gives 35
right and 14 beside the point. It has not met new questions. [Record](adr/0253-knowledge-of-the-world.md).

**Demonstrate.** After [setup](#reproduce), run `.\corollary`:

```text
Who wrote Pride and Prejudice?           -> ... a book by Jane Austen. (Simple English Wikipedia, ...)
When was it published?                   -> 1813
How many bones are in an adult human body? -> wrong: it quotes the skull's 28
```

## What changed

### One Rust program

- **Before:** `python chat.py` and `python scripts/serve_chat.py`, with skills switched on
  one by one.
- **Now:** `.\corollary` chats and `.\corollary serve` answers OpenAI-style programs. Both
  give the same replies, everything is on, and Python is needed only to build.
  [Record](adr/0251-one-rust-program.md).
- **Demonstrate:** `.\corollary serve` lists what works, having just tried each.

### It keeps what you said

- **Before:** a word problem made it forget amounts you had reported. 2 of 40 later
  questions were answered.
- **Now:** 38 of 40. If a message it could not read may have changed the amount, the reply
  quotes that message. [Record](adr/0247-keep-what-was-said.md).

### Everyday maths, carried results and proofs

- **Before:** sums in chat were Python's, and a result could not be used again.
- **Now:** 51 of 60 new questions right and 1 wrong, and 40 of 44 follow-ups such as "times
  30" right. Lean checks claims: a verdict on 70 of 100 new ones, none wrong
  ([0250](adr/0250-a-second-try-at-names-and-proofs.md)).
- **Demonstrate:** `What's 587*3?`, `divided by 6?`, `and if we square that?`

### The library answers by meaning, and across subjects

- **Before:** a law was found only by its exact name, in Python.
- **Now:** describe it. New writers got the right one 15 times in 20 when the library holds
  it. And what the first releases were about is in the chat: which equations of other
  subjects have the same form.
- **Demonstrate:** `What is Ohm's law?`, then `What equations are the same as this?` It names
  Newton's second law and the circumference of a circle, and says what carries over.

### Conversation, names and roles

- **Now:** it remembers who, what and whose, explains words, plays a part, and knows the day
  from the computer's clock.
- **It is not good at it.** Three readings by new writers gave 38%, 34% and 32% good
  replies. [Record](adr/0252-a-real-conversation.md).

### One copy of the large files

- **Before:** every worktree made or copied its own.
- **Now:** the encyclopedia is read from the Hugging Face cache, and what is made from it
  lies there once. [How](adr/0253-knowledge-of-the-world.md).

## Negative results

- **Three rounds of repairs did not make conversation better.** Good replies stayed near a
  third. What is missing is composing a reply, not another pattern.
- **Names and tastes missed their bar:** 38 of 76, where 46 were needed, none wrong. On at
  the owner's request.
- **The library by exact name missed twice** before meaning was tried.
- **Lists of words that change an amount fitted only the chats they came from.** Two
  versions were removed ([0247](adr/0247-keep-what-was-said.md)).
- **"Take that back" was not started**, for the second release in which it was the title.

## Limits

- A quotation near your question is not always an answer. Look at it.
- It has no news and does not search the web.
- It echoes some questions as if they were facts, and cannot suggest, write or comfort well.
- "All but" and "at least" in a story can still be missed, as in v0.31.
- No AIME problem is answered. SVAMP, ASDiv-A and counting are where v0.31 left them.
- "New writers" are separate models given a short brief. The judges are models too. The
  facts were marked by the author of the code.
- Square roots, |x|, primes and 2^n are not read in claims.

## Assets

No new trained file, and the old ones are not attached again. `data/` and every
`experiments/*.py` are the same as in v0.31.0
(`git diff --name-only v0.31.0..v0.32.0 -- data experiments` lists no `.py`), so the three
files attached to [v0.31.0](https://github.com/displague/corollary-abstractions/releases/tag/v0.31.0)
are the ones this version loads.

Simple English Wikipedia (CC BY-SA 3.0 and GFDL), Open English WordNet (CC BY 4.0) and
all-MiniLM-L6-v2 (Apache 2.0) are fetched by you and are not part of the release.

## Checks

- **Python:** 5,394 tests in a clean copy, no failures, 53 skipped, in 12 min 22 s with a build running beside it.
- **Rust:** all tests pass, including 100 whole conversations.
- **Session gate:** 704 right and 31 wrong. Three gained, nothing lost and no new wrong answer.
- **Public tasks:** the same scores as v0.31 on all six.
- **The gate caught one thing late.** A repair made after the blind test turned seven questions
  about changing amounts into quotations. It was mended before this release.

## Reproduce

Needs Python 3.13, Rust, Git and the Hugging Face `hf` command.

```bash
git clone https://github.com/displague/corollary-abstractions
cd corollary-abstractions && git checkout v0.32.0
python scripts/fetch_sources.py --fetch ewt-train wordnet-2025-json reader-counting reader-stories reader-stories-second
cargo build --release --manifest-path experiments/rust_executor/Cargo.toml
python scripts/ordinary_native.py --qualify
hf download sentence-transformers/all-MiniLM-L6-v2 model.safetensors vocab.txt
hf download wikimedia/wikipedia 20231101.simple/train-00000-of-00001.parquet --repo-type dataset --revision b04c8d1ceb2f5cd4588862100d08de323dccfbaa
./corollary.cmd setup
./corollary.cmd
```

`./corollary.cmd serve` starts the APIs. For Codex, follow [these steps](CODEX.md).
