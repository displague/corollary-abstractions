# Talk to it from Codex CLI

Codex can use this project's local server as its model. Tried with Codex CLI
0.171.0 and 0.180.0 on Windows. It needs the Rust session built and qualified:
see [Reproduce](RELEASE-v0.31.0.md#reproduce).

**1. Start the server** and leave it running. Wait for the line that names the
address.

```powershell
python scripts/serve_chat.py
```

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
Prove that the sum of two odd numbers is even
Is it true that (a+b)^2 = a^2 + b^2?
```

## What to expect

- **It is not a coding agent.** It answers amounts, rates, scaling, lists,
  short word problems and claims in school algebra and logic. It does not read files, run commands or use Codex's tools,
  and it says when it cannot read something.
- **Twelve messages, 600 characters each.** After that, type `/new`. Typing `reset`
  works in `python chat.py`, not in Codex.
- **It says what it could not read.** Ask for an amount after a message it did not
  follow, and it gives the amount and quotes that message.
- **Names, tastes and greetings are off until you turn them on.** Set
  `COROLLARY_NAMES=on` before you start the server. New writers' chats were read right
  half the time, and never wrongly ([0250](adr/0250-a-second-try-at-names-and-proofs.md)).
  What you say is kept for one chat. "Forget that" takes the last thing back.
- **Lean checks proofs**, if Lean 4.33.0 is installed through `elan`, or if
  `COROLLARY_LEAN` names its program. The reply always says how it read your claim.
  Without Lean it can still show that a claim is false. Square roots, |x|, primes and
  powers such as 2^n are not read yet.
- **The server lists what works when it starts.** Look at the lines under
  `corollary/ordinary`. The OFF lines further down belong to the older
  `corollary/kernel` model, which runs without WordNet, Lean and Torch so that it
  answers the same everywhere.
- Codex sends its own instructions, your `AGENTS.md` and a description of your
  machine with every message. The server sets those aside. Nothing leaves your
  computer through this server.
- Codex may warn about the size of your `AGENTS.md` or skills. The warnings do not
  matter here.

## If it does not work

| You see | Do this |
|---|---|
| `corollary/ordinary` is not found or unavailable | Build and qualify the session, then restart the server. |
| Connection refused | The server is not running, or uses another port. `--port` changes it. |
| "at most 600 characters" | Send a shorter message. |

Other programs that speak the OpenAI API work too: base address
`http://127.0.0.1:8377/v1`, model `corollary/ordinary`, any key.
