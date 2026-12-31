# v0.31.0: It answers word problems, and two readers must agree

[Previous release](RELEASE-v0.30.0.md) · [Closed plan](ROADMAP-v0.31.md) ·
[Triage](TRIAGE-v0.31.md) · [Next plan](ROADMAP-v0.32.md) ·
[Discoveries](DISCOVERIES.md) ·
[Blog: Two readers can miss the same word](blog/two-readers-can-miss-the-same-word.md) ·
[Use it from Codex](CODEX.md)

## Word problems, in chat and both APIs

**Before.** The one Rust session behind chat and both APIs answered 3 of 1,000
public word problems and no counting questions. The better scores of v0.29 lived in
a research setup nobody could talk to.

**Now.** Readers we trained judge what a story says. Rust works out every
calculation the words allow and compares the answers. It answers only when two
different readers choose the same one.

| Right / wrong / no answer | SVAMP, 1,000 | ASDiv-A, 1,217 | Counting, 250 | Typed, 500 |
|---|---:|---:|---:|---:|
| v0.29.0 research setup | 155 / 368 / 477 | not run | 173 / 16 / 61 | 500 right |
| v0.30.0 shared session | 3 / 0 / 997 | not run | 0 / 0 / 250 | 500 right |
| **v0.31.0 shared session** | **234 / 39 / 727** | **726 / 15 / 476** | **74 / 5 / 171** | 500 right |
| Qwen2.5-1.5B, baseline only | 341 / 482 / 177 | not run | 17 / 39 / 194 | 143 right |

On AIME 2025 and 2026, 60 contest problems, it still answers none. No answer here
comes from Qwen.

**Read these numbers with care.** SVAMP was looked at during development, so it
shows progress and not a fair test. ASDiv-A was unopened when the first reader was
scored (716 right, 29 wrong) and has been used since. The fairest number is the next
one: on 200 answerable messages by two new writers, the first reader got 88 right
and 10 wrong, short of the 50% we had registered.

**Demonstrate.** After [setup](#reproduce), run `python chat.py`:

```text
I have 3 boxes with 12 eggs each. How many eggs do I have?   -> 36
Actually it was 4 boxes.                                      -> 48
Why?                                                          -> 4 × 12
I have 12 roses, 7 tulips and 5 daisies. How many flowers do I have?   -> 24
I wash 14 windows an hour. How many in 3 hours?               -> 42
```

## What changed

### A second reader that must agree

- **Before:** one reader, made of three copies of a small network, with 29 wrong on
  ASDiv-A and 64 on SVAMP.
- **Now:** a second reader built on another network has to agree. Wrong answers fell
  to 15 and 39, and right answers rose. If each is sure of something else, you see
  both and are asked.
- **It missed one of its five conditions.** On two new writers mistakes fell from 54
  to 48, and the rule asked for 40. The owner chose to install it anyway. The rule
  was not rewritten. [Record](adr/0245-two-readers-must-agree.md).
- **Demonstrate:** `python scripts/session_benchmarks.py` prints the table above.

### Lists and "17 flowers"

- **Before:** roses, tulips and daisies made 17 flowers, because the dictionary does
  not call a tulip a flower, and the reply did not say so.
- **Now:** 24. A judge trained on thirty writers' lists decides what belongs. If
  something was left out, the total says what. On two new writers a trained reader of
  lists got 43 of 75 numbers right, with 1 wrong of 44 answers.
- **Demonstrate:** the flowers line above.
  [Judge](adr/0230-a-judge-of-kinds.md), [reader](adr/0231-a-learned-reader-of-amounts.md).

### Rates, trips and going back

- **Before:** only plain chat, in Python: 12 right and 19 wrong of 259 numbers by
  three writers.
- **Now:** chat and both APIs, in Rust: 178 right and none wrong.
  [Record](adr/0227-rates-in-the-session.md).
- **Demonstrate:** the windows line above, then `What about 5 hours?`

### Use it from Codex

- **Before:** Codex could list this server's models and then failed. Its own
  instructions were read as something you had said.
- **Now:** a whole conversation works, in one-line and interactive use.
- **Demonstrate:** [three steps](CODEX.md). It is not a coding agent.

### One shape for every skill, and less Python

- **Now:** each Rust skill offers an answer through the same interface
  ([0241](adr/0241-one-shape-for-every-skill.md)), and every trained file is named in
  [one list](../experiments/rust_executor/src/models.tsv). The Python word-problem
  networks are gone from chat, because our own reader beats them on every set.
- **Demonstrate:** `python scripts/experiment_ledger.py --check`.

### Release checks in minutes

- **Before:** 2 h 41 min, and one miss meant starting again.
- **Now:** 11 minutes in parallel parts, and a rerun repeats only what changed.
  A change to certain scripts also needs the cold reading, about 12 more.
- **Demonstrate:** `python tests/check.py --clone --fresh`.
  [Record](adr/0232-checks-that-resume.md).

## Negative results

- **More practice does not teach the changed word.** Four kinds of practice all
  failed or cost more elsewhere: [0235](adr/0235-does-the-story-answer-this.md),
  [0237](adr/0237-stories-that-turn-on-a-word.md),
  [0239](adr/0239-a-lighter-dose.md), [0240](adr/0240-the-reader-sets-its-own-practice.md).
- **Nor does a list of words.** It stopped 22 mistakes and no right answer on the
  stories it was written from, then 10 mistakes and 41 right answers on the rest
  ([0246](adr/0246-words-the-answer-leaves-out.md)).
- **No kept-out set stood in for ASDiv-A.** Problems people wrote predicted it no
  better than our own writers' ([0238](adr/0238-choose-on-what-people-wrote.md)).
- **Letting today's skills argue fixes almost nothing**
  ([0242](adr/0242-when-skills-disagree.md)).
- **Two more treebanks did not help**
  ([0228](adr/0228-more-treebanks.md)), and attaching a claim to its observer failed
  on all three seeds ([0226](adr/0226-observer-attachment.md)).

## Limits

- **It can miss the word that changes a story.** "Trip budget is $900. Flights came
  to all but $385. What's left?" gets 515, and the answer is 385. 42 of the 48 mistakes on the newest
  writers are of these kinds, and both readers make them together.
- **It can answer a question the story does not settle.**
- **A word problem or a rate starts afresh.** Amounts you reported before it are
  forgotten, and it says it does not know.
- It leaves 73% of SVAMP and 68% of the counting questions unanswered.
- "New writers" are separate models given a short brief. No person has tested this.
- A conversation holds twelve messages of up to 600 characters.
- A story takes about 0.2 s, up from 0.04 s, and the first one 0.8 s.
- Still wrong: a loudspeaker's "volume", and the length of the room next door.
- Without a local Rust build, chat uses the older Python skills and the APIs do not
  offer `corollary/ordinary`.

## Assets

Three trained files the session loads. They are not in git, and all are new. Fetch
them with the command below, which checks each one.

| File | Size | What it does | Try it |
|---|---:|---|---|
| `counting-reader-v1.bin` | 23 MB | Marks amounts and things in lists. Counting went from 0 to 74 of 250. | `I have three pears, a piano and two apples. How many fruits do I have?` → 5 |
| `story-reader-v1.bin` | 70 MB | Judges which calculation a story asks for. SVAMP went from 3 to 211 with this alone. | `I have 3 boxes with 12 eggs each. How many eggs do I have?` → 36 |
| `story-second-v1.bin` | 110 MB | Has to agree. Wrong answers on ASDiv-A went from 29 to 15. | `Ms. Okafor has 26 pupils, and every one got 3 pencils from her. How many pencils did she give out?` → 78 |

The first two are tuned from all-MiniLM-L6-v2 and the third from all-mpnet-base-v2,
both Apache 2.0. Practice was GSM8K's training split and MAWPS, both MIT as we
received them, and stories written for this project. No problem text is in the files.
Their trainers are `counting_reader.py`, `story_reader.py` and `story_second.py` in
`experiments/`. Older checkpoints are not attached again:
[v0.29.0](CHECKPOINTS-v0.29.0.md) keeps those.

`data/` is unchanged since v0.30.0.

## Checks

The tested code is `bba5540`. After it, only these notes changed.

- **Python:** 5,394 tests in a clean copy, no failures, 53 skipped, in 11 min 26 s.
- **Rust:** all tests pass, including the 92 whole conversations.
- **Session gate:** 700 right and 32 wrong. Nothing lost and no new wrong answer
  since the second reader was installed.
- **Plain chat and the APIs** give the same scores on all six public tasks.
- **Codex:** 13 messages typed into the real window, on Windows.
- **Cold reading:** of 24 kinds, 1 survives, 14 need the program and 9 are untested,
  as before. It took 12 minutes.

## Reproduce

Needs Python 3.13, Rust and Git.

```bash
git clone https://github.com/displague/corollary-abstractions
cd corollary-abstractions && git checkout v0.31.0
python scripts/fetch_sources.py --fetch ewt-train wordnet-2025-json reader-counting reader-stories reader-stories-second
cargo build --release --manifest-path experiments/rust_executor/Cargo.toml
python scripts/ordinary_native.py --qualify
python chat.py
```

For the APIs, run `python scripts/serve_chat.py` and choose the model
`corollary/ordinary`. For Codex, follow [these steps](CODEX.md).
