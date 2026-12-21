# What one chat session gets right and wrong

[Try it](NATURAL-QUESTIONS.md) · [Predictions](adr/0027-conversation.md) ·
[Development exchanges](../experiments/results/chat_development.json) ·
[Fresh exchanges](../experiments/results/chat_unseen.json)

The five-turn runner example works. **Free conversation is still
unreliable.** A new writer exposed a mismatch between the wording of a
reply and the state the system would use on its next checked turn.

## A trip and a thought experiment

The old entry point asked for a multiplier when a runner described an
ability. Current main remembers the rate, asks if it applied for all
three days and keeps the conditional **60 miles** separate from a
doubling of distance in a speed example. The symbolic and tiny readers
both propose distance × 2 and time × 3/2. Formula evaluation gives 4/3
for speed, then 4/3 for density by matching the input roles. The
personal question still gets 60 miles conditionally. “What would twice
my distance be?” projects 120 miles without overwriting the report.

These are development controls. With rates of 20, 13 and 8 miles per
day the returned totals are 60, 39 and 24. A constant 60 gets one of
three. Starting fresh before the duration question loses the rate,
and starting fresh before the final question loses the whole trip.
Neither rate memory nor multiplying a rate by a duration uses learned
weights. No learned win follows from this example.

## Two independent writers, two different uses

Both writers were AI agents. These small qualitative probes do not
estimate human accuracy. The files preserve the expectations and all
turns. Judge the entire exchange, including the final follow-up. A
generic fallback on a determined question counts as incomplete.

**First writer, six dialogues, 24 turns.** The writer did not inspect
the coordinator. The first rules-only replay mishandled an introduction,
a rejected reading estimate and a return to a bicycle ride. It kept
the first walker's mileage but could not compare the second walker's
report. Open conversation supplied a playful name for a bowl and then
confused who should be called Cameron in another exchange.

After seeing the failures we changed the implementation. The revised
rules-only chat handles the name, reading, cycling, comparison and reset
cases. The pottery exchange still needs general language generation.
A local replay suggested “pottery hat.” These are now regression examples.
The first local replay used the rules for scaling. The revised local
replay also had the seed 11 reader and comparison display enabled.
Do not attribute the difference to training.

**Second writer, six dialogues, 22 turns.** The writer had a capability
brief and no repository or prior test access. The implementation was
frozen at `59a5f04` before inspection. No changes based on this sample
enter that measurement. `rules` disables the checkpoint. `combined`
adds the released seed 11 reader. `local` also enables local prose.
`fresh_local` uses that configuration with a new session for every turn.

| Case | What happened with session memory and local prose |
|---|---|
| Corrected spelling | The model spelled Lina correctly. The saved preference still said Lena. |
| Occupation | It recalled the user was a baker from recent text. It also invented a personal interest in baking. |
| Run, break and walk | It found the 4 km run but missed the 6 km combined journey. |
| Reading capacity | It gave the 60-page estimate and missed the revised 90. |
| Speed and density | It described the correspondence but failed to derive 45 km/h. |
| Kinetic energy | It gave ×4, then ×9, then failed to restate the answer on request. |

Using only the requested user-facing answers, two of six exchanges
reached the final answer with local history, versus zero with fresh
sessions. Both successes have grounding problems. Neither offline
configuration finished a whole exchange. The offline replies matched
each other on every turn. This is **no evidence of a tiny-model
advantage**. On the energy case both readers got the two calculations
right. Counting only calculations would hide the failed follow-up.
See the [separate correction study](FOLLOW-UP-RESULTS.md) for isolated
learned wins as well as losses across three seeds.

## Cost on the development machine

The clock covers client work on the runner example. Each fresh process
ran three times, with median elapsed wall time below. Warm figures use
100 repetitions of the five turns in one process, with reset between
repetitions and one untimed warm-up. They exclude keyboard time and
generation. System caches were not flushed.

| Configuration | Launch and “Hi” | Launch and five turns | Warm p95 per turn |
|---|---:|---:|---:|
| Python without site packages | 167 ms | 168 ms | 0.28 ms |
| Python with PyTorch and installed reader | 188 ms | 1,723 ms | 0.76 ms |

The first scaling turn in the loaded process took 1.37 s including
PyTorch import. A separate local prose smoke test with an installed
`qwen3:4b-instruct` and no resident model took 2.20 s. This is a single
observation. The local client has a six-second socket timeout per
blocking operation. The model can decline, time out or be filtered.
No real-time or end-to-end latency guarantee follows.

## Reproduce the checks

Run from the repository root with Python 3.13. The first command runs
offline without installed site packages. The second uses available
weights. Inspect the captured local replies in the linked files.
A new generation may differ. Chat never calls a model service unless
you opt in.

```powershell
python -X utf8 -S chat.py --compare --demo
python -X utf8 chat.py --compare --demo
python -m unittest tests.test_dialogue tests.test_quantity_memory tests.test_chat_identity tests.test_chat_library tests.test_local_dialogue
```

To repeat the timing, save the following as a temporary Python script
at the repository root and run it with the environment containing the
weights. The warm rules run selects an absent checkpoint in the same
interpreter. The fresh rules processes use `-S`.

```python
import statistics as st
import subprocess, sys
from pathlib import Path
from time import perf_counter
from tests.test_dialogue import RUN
from dialogue import Chat
for flags in (["-S"], []):
    for turns in (["Hi"], RUN):
        elapsed = []
        for _ in range(3):
            start = perf_counter()
            subprocess.run([sys.executable, "-X", "utf8", "-B", *flags, "chat.py", "--compare", *turns],
                           stdout=subprocess.DEVNULL, check=True)
            elapsed.append(round(1000*(perf_counter()-start), 2))
        print(flags, len(turns), "process ms", elapsed)
for options in ({"weights": Path("absent.pt")}, {}):
    chat = Chat(compare=True, **options)
    def one():
        chat.reply("reset")
        for message in RUN:
            start = perf_counter()
            chat.reply(message)
            yield (perf_counter()-start)*1000
    print("first turns", [round(x, 3) for x in one()])
    sample = [ms for _ in range(100) for ms in one()]
    print("500 warm turns ms", chat.reader, "median", st.median(sample),
          "p95", st.quantiles(sample, n=20)[18], "max", max(sample))
```

These checks cover the conversation path. They leave the full release
gate and the separate receipt experiment unchanged.
