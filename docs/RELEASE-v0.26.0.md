# v0.26.0 — Two readers agreed on the wrong distance

[Previous release](RELEASE-v0.25.0.md) · [Closed plan](ROADMAP-v0.26.md) ·
[Decision record](TRIAGE-v0.26.md) · [Next roadmap](ROADMAP-v0.27.md) ·
[Discoveries](DISCOVERIES.md) · [Essay](blog/when-two-readers-agree.md)

## A question you can revise

**Before** — the public conversation profiles could record corrections or
pause on ambiguity. They offered no side-by-side interpretation of a
proportional change. The previous release's symbol declarations remain
a separate library feature.

**Now** — a local text session can carry a correction across turns, explain
the arithmetic and test a transfer against 20 formulas from four fields.
Two readers show which quantities they think changed. If just one offers
a plan, the session asks before using it. If both offer different plans,
you can choose either or reject both. Both can be wrong.

**Demonstrate** — run `python experiments/scale_chat.py --compare` and type

> I ran twice as far and took 50% more time. How did my average speed change?
>
> Actually, make the time 25% longer.
>
> How did you get that?
>
> Would that also work for density?

The result changes from 4/3 to 8/5 of the original speed. The comparison
maps distance to mass and time to volume. The equation is evaluated again.
See [the conversation guide](NATURAL-QUESTIONS.md) for controls and limits.

## The comparison

**Before** — the first reader got 18 of 20 shorter questions right on its
own. A word-order rule answered 16 and proposed two correct interpretations
for confirmation. That tie left open whether learning helped with ordinary
wording and corrections.

**Now** — a 19,569-parameter model and an independent symbolic reader make
the same decision on the same anonymous grammatical cues. Their job is to
attach each change to an input or discard it. The score requires the right
result name and every input multiplier. Arithmetic is exact and shared.

| Fresh third sample | Correct | Wrong | Unanswered but solvable | Declined unclear |
|---|---:|---:|---:|---:|
| Symbolic rules | 15 | 7 | 10 | 8 |
| Nearest input | 13 | 5 | 14 | 8 |
| Local word order | 10 | 5 | 17 | 8 |
| Tiny seed 11 | 13 | 5 | 14 | 8 |
| Tiny seed 23 | 13 | 5 | 14 | 8 |
| Tiny seed 47 | 12 | 4 | 16 | 8 |

**No repeatable learned advantage.** Among 32 solvable cases no training
run solved one that the best rule missed. All declined the eight unclear
items. Seven stopped before assignment. Requiring agreement left every
learned error intact. The questions came from AI agents. Repeated training
runs use the same questions. These counts cannot estimate success for people.

**Demonstrate** — `python experiments/compare_natural.py --show` displays
differences in the frozen runs, including the first two samples. The saved
[third report](../experiments/results/natural_transfer.json) predates
shared language fixes. Later trials on that same material are regression
checks. The revised local session completes twelve two-turn practice
dialogues using the released seed. None contributes to the table.

## What the checks cover

- **Formula transfer.** Before, common structure left the correspondence
  of the changed quantities implicit in this conversation. Now the chat
  checks types, powers, uniqueness and the destination result. Compare
  speed and density, then try circle area and sphere volume. See the
  [two findings](DISCOVERIES.md#a-scaling-consequence-transfers-only-with-its-inputs-identified-2026-12-19).
- **Shared mistakes.** Previously “a third farther apart” became a distance
  factor of 1/3 for both readers. Now it yields 4/3. For the electric force
  that changes the answer from 9 to 9/16. See
  [the regression tests](../tests/test_natural_chat.py).
- **Formal check.** The calculator previously had only execution examples
  for this particular ratio check. A separate Lean check now verifies the
  positive rational ratio law for density and molarity. It rejects exchanged
  multipliers and a stronger precondition. Run
  `python experiments/scale_proof/check.py` with [the pinned compiler](../experiments/scale_proof/README.md).
  This covers algebra conditional on the inputs. It does not certify prose,
  physical applicability or the Python implementation.
- **Optional assistance.** When both readers abstain, `--assist` can request
  one proposal from an already running local Ollama service. The session
  checks factors and requires confirmation. Neither the default chat nor
  the comparisons need that service. One of three local CPU smoke examples
  yielded a correct proposal after restricting amounts. Two were declined.

## Roadmap and limits

The [triage](TRIAGE-v0.26.md) records each disposition. We took the
conversation experiment and kept its negative findings. The comparison
with paired corrections and equal single-turn budgets addresses part of
the wording backlog. Human wording, held-out families and the cost of
an incorrect offer remain open. No open issue was removed on the basis
of the practice set.

The [outside design review](../reports/design-direction-v0.27.json)
examined three sets of five proposals. Its [selected question](DESIGN-corrected-requests.md)
is which request a late receipt completed. A simulated pair with the
same times and targets but different request identities should have
different answers. This remains a design at this release.

One known limitation affects the word “only”. After tripling mass and
quadrupling volume, “Actually, the volume only doubles, keeping the
revised mass” can reset mass to its original value. Inspect the displayed
inputs. Repeating both changes explicitly avoids that ambiguity.

Declaration repair was conditional and remains unimplemented. Its
construction checks and containment tests never ran. The naming-layer
decision remains negative. Local aliases do not name the rest of the
library. There is no new production profile, device action or untrusted
path to library writes. The tenth deferral of the cost ledger is recorded
in the plan. Text timings do not measure speech latency or energy use.

## Assets

Nine checkpoints cover all three readers at seeds 11, 23 and 47. Copy
the assets to `experiments/results/` with the names below. The chat
trains locally if a default file is missing.
The old and new readers have different architectures. Their scored tasks
also differ, so the change in parameter count is no estimate of improvement.

| Original seed 11 file and purpose | Bytes | SHA-256 |
|---|---:|---|
| `natural_reader_v2.pt` runs the new comparison via `--compare --demo` | 83,848 | `791a65ebb95fe4ee670a62bb136b65138d4dc75f339a15784c905e57ef87eb90` |
| `scale_reader_v2.pt` runs the earlier shorter-question demonstration via `--legacy --demo` | 63,784 | `c739999403395f0e385e8c13e260bc911396880f12f74a06f8ea1e47d1f9412d` |
| `natural_reader.pt` reproduces the first frozen comparison at `ebbe2d8` before the shared reading fixes | 83,785 | `1dea80d5f33f15c3ee56e45d35c5b15e074683175512e6c7c248d4807c5130b8` |

The training scripts saved only seed 11. We retrained the six additional
files with the original seeds and code on CUDA. We reloaded all nine
on CPU and verified their predictions against the frozen reports. This
checks behavioral reproduction. We have no original bytes for 23 or 47.

| Rebuilt comparison file | Bytes | SHA-256 |
|---|---:|---|
| `natural_reader_s23.pt` | 83,869 | `ded1e5d33aa41293cc777be711c2302a760cf7b5d2c3f2e7b0be6da3be37e37c` |
| `natural_reader_s47.pt` | 83,869 | `f439f8b4a3cfeaefc44bcca12dec0d459d28f126b93b492b034a82ab358d24d2` |
| `natural_reader_v2_s23.pt` | 83,932 | `ddaa89977c2f9a180345f585fb10f96ab19f9a1df09c8d9355b2af0930d93007` |
| `natural_reader_v2_s47.pt` | 83,932 | `6fd737c36578b42ddd161a4d34b0867c043ff6f3207b4a786f150bef71caf065` |
| `scale_reader_v2_s23.pt` | 63,876 | `bf1a7cdf7bb5a17d0ed23c4472e68e9cd39cefbe2da87fe682f58a24801ffaff` |
| `scale_reader_v2_s47.pt` | 63,876 | `d2dd846213648e4b2157a7b49b747e7594110422505c9691eefcc4a8661e9cd5` |

[Replay all nine checkpoints](CHECKPOINTS-v0.26.0.md) with the supplied
commands. Each archived natural reader matched 80/80 rows at `ebbe2d8`.
Seed 47 alone solved A29, seed 23 alone solved A30, and neither solved
both corrections. The updated natural readers each matched 40/40 rows
at `4bad50e`, including the mistakes. The three shorter-question readers
reproduced their full synthetic scores and challenge statistics in
[`scale_dialogue.json`](../experiments/results/scale_dialogue.json).

The [original](SCALING-QUESTIONS.md) and [new](NATURAL-QUESTIONS.md)
experiments include the other seeds' reports and instructions to train.
All question files and benchmark reports ship in Git. External archives
and unrelated historical weights are excluded.

## Reproduce

From a fresh clone with Python and PyTorch installed, run

```powershell
gh release download v0.26.0 --pattern "*.pt" --dir experiments/results
python experiments/scale_chat.py --compare --demo
python experiments/scale_chat.py --legacy --demo
python experiments/compare_natural.py --show
python -m unittest tests.test_natural_chat tests.test_natural_rules tests.test_scale_assist tests.test_scale_chat tests.test_scale_laws
```

Both demos and all 41 focused tests passed in a clean local clone with
the two active weights. The release machine used PyTorch 2.13.0+cu130.

## Release checks

**The [full suite](../reports/test_gate_v026/runs.md) passed on run 3.**
At `03f4ef0` the runner reported 3,322 tests, 3,317 passes and five
skips in 22,109.265 seconds. The first run caught a conflict over the
location of the scaling questions. Both early runs exposed a Windows
environment leak in a WordNet test that broke subsequent Git commands.
The repairs kept every previously run test and allowed 124 more to run.

All seven ledger commands exited successfully at `476670d` and again
at `f3b13e4`. Only a test isolation fix separates the second ledger
run from the final suite candidate `03f4ef0`. The 25 seed
scripts regenerated the data byte for byte, and validation passed for
12,777 statements across 27 corpora. The report checker gave these
verdicts.

| File under `reports/` | Verdict |
|---|---|
| `signature_matches.json` | clean |
| `specializations.json` | clean |
| `compression.json` | clean |
| `decompositions.json` | declared_divergence, pre-scale snapshot retained |

The three live report writers produced identical bytes. The matcher
found no parse problems, slot schema gaps or ladder violations.
Of 713 specialization edges, 624 cross disciplines. Compression counted
11,434 family skeletons, 974 reused. `python scripts/ingest_wold.py reach`
ran with the pinned WordNet archive and reproduced the committed reach
ledger, mapping 1,395 of 1,460 meanings across all sources. The language
generator vocabulary alone covered 27. These are corpus checks. They
measure no improvement in conversational coverage.

The cold registry check retained 24 kinds and the same seal. The previous
reading still applies only to its own scope. See [the audit](TRIAGE-v0.26.md)
for the unchanged guards and the review of both earlier releases.
