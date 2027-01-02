# Run it, and talk to it from Codex CLI

One Rust program does both. Everything is on by default. From the project folder:

```powershell
.\corollary
```

chats in the terminal, and

```powershell
.\corollary serve
```

answers OpenAI-style programs on this computer, Codex among them. It lists what works,
then says "Ready". Both give the same answers.

**The first time**, or after the code changes, build it and put the word list and
trained readers in place. This is the one step that needs Python:

```powershell
cargo build --release --manifest-path experiments/rust_executor/Cargo.toml
```

```powershell
python scripts/ordinary_native.py --qualify
```

Then, once on this computer, get Simple English Wikipedia (157 MB). It stays in the
Hugging Face cache and is read from there:

```powershell
hf download wikimedia/wikipedia 20231101.simple/train-00000-of-00001.parquet --repo-type dataset --revision b04c8d1ceb2f5cd4588862100d08de323dccfbaa
```

And, also once, make the files it talks with. This takes about a minute and a half:

```powershell
.\corollary setup
```

It reads Open English WordNet and the MiniLM model if they are already on this computer,
and says what is missing if they are not. What it makes lies in the same cache, under
`assets/corollary`, so every worktree and copy of the project uses it and none needs
its own. `COROLLARY_STORE` names another folder. Without this step it still does
everything but conversation, word meanings, the library and facts about the world.

The trained files are fetched with
`python scripts/fetch_sources.py --fetch reader-counting reader-stories reader-stories-second reader-answers reader-answers-second`,
before the second step above ([release](RELEASE-v0.33.0.md#reproduce)). Without them it still
talks, and leaves out what they do.

## Codex

Tried with Codex CLI 0.171.0 and 0.180.0 on Windows.

**1. Start the server** with `.\corollary serve` and leave it running.

**2. In another terminal**, start Codex in any folder.

```powershell
codex -m corollary/ordinary -c model_provider=corollary -c model_providers.corollary.name=Corollary -c model_providers.corollary.base_url=http://127.0.0.1:8377/v1 -c model_providers.corollary.wire_api=responses
```

These settings last for that one run. Your own Codex settings are not changed.

**3. Try it.**

```text
I have 9 lemons and 4 limes.
How many lemons do I have?
I have 3 boxes with 12 eggs each. How many eggs do I have?
Actually it was 4 boxes.
Why?
If mass doubles and volume triples, what happens to density?
I wash 14 windows an hour. How many in 3 hours?
(12-5)*3
times 30
divide it by 6
what's 15% off $80?
how many km is 5 miles?
3x + 4 = 19
Prove that the sum of two odd numbers is even
Is it true that (a+b)^2 = a^2 + b^2?
My sister Ann says my dog Rex is lazy, and the blue bike is hers.
Who thinks Rex is lazy? And whose is the bike?
What does "ephemeral" mean?
Is a whale a fish?
What links the force on a spring to how far it is stretched?
Who wrote Pride and Prejudice?
When was it published?
What is Ohm's law?
What equations are the same as this?
Is that proven or just assumed?
Where did you get that?
What day is it?
Talk like C-3PO.
Stop the role now. What did I tell you about Rex?
```

## What to expect

- **It is not a coding agent.** It answers amounts, rates, scaling, lists,
  short word problems, everyday maths, and claims in school algebra and logic. It does not read files, run commands or use Codex's tools,
  and it says when it cannot read something.
- **400 messages, 2000 characters each.** After that, type `/new`. In `.\corollary` both
  `/new` and `reset` work.
- **It says what it could not read.** Ask for an amount after a message it did not
  follow, and it gives the amount and quotes that message.
- **Names, tastes and greetings are on.** `COROLLARY_NAMES=off` turns them off. New
  writers' chats were read right half the time, and never wrongly ([0250](adr/0250-a-second-try-at-names-and-proofs.md)).
  What you say is kept for one chat. "Forget that" takes the last thing back.
- **It holds a conversation, in a small way.** It remembers who, what, where and whose
  from what you tell it, explains words, reasons over "all", "some" and "if", tells
  jokes and riddles, and plays a part while staying honest about its answers. In chats by
  new writers about a third of its replies were good and about a quarter were wrong or
  beside the point ([0252](adr/0252-a-real-conversation.md)). `COROLLARY_NAMES=off` turns it off.
- **It knows the world up to November 2023**, from Simple English Wikipedia, and names the
  article. Of 80 questions by new writers it got 42 right, quoted something beside the
  point for 7, and gave no answer to the rest
  ([0256](adr/0256-both-searches.md)). It has no news and does not search the web.
  It knows the day from your computer's clock.
- **The library is on.** Name one of its formulas or laws, or describe it. New writers
  got the right one 15 times in 20 when it holds the subject. `COROLLARY_LIBRARY=off`
  turns it off.
- **Lean checks proofs**, if Lean 4.37.1 is installed through `elan`, or if
  `COROLLARY_LEAN` names its program. The reply always says how it read your claim.
  Without Lean it can still show that a claim is false. Square roots, |x|, primes and
  powers such as 2^n are not read yet.
- **The server lists what works when it starts.** Each line was just tried.
- **The older Python programs are still here.** `scripts/serve_chat.py` also serves
  `corollary/kernel`, `corollary/conversation` and `corollary/protocol`, which published
  results depend on. `chat.py` has a few older skills that Rust does not: teaching it a
  term, who said what, and comparing formulas.
- Codex sends its own instructions, your `AGENTS.md` and a description of your
  machine with every message. The server sets those aside. Nothing leaves your
  computer through this server.
- Codex may warn about the size of your `AGENTS.md` or skills. The warnings do not
  matter here.

## If it does not work

| You see | Do this |
|---|---|
| "The word list and trained readers are not in place yet" | Build and qualify as above, then start again. |
| Connection refused | The server is not running, or uses another port. `--port` changes it. |
| "at most 2000 characters" | Send a shorter message. |

Other programs that speak the OpenAI API work too: base address
`http://127.0.0.1:8377/v1`, model `corollary/ordinary`, any key.
