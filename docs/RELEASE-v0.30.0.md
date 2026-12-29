# v0.30.0: One session answers

[Previous release](RELEASE-v0.29.0.md) · [Closed plan](ROADMAP-v0.30.md) ·
[Triage](TRIAGE-v0.30.md) · [Next plan](ROADMAP-v0.31.md) ·
[Discoveries](DISCOVERIES.md) ·
[Blog: The answer was in another room](blog/the-answer-was-in-another-room.md)

## One Rust session behind chat and both APIs

**Before.** Hundreds of experiments could each do something. Ordinary chat
used a few of them. The two OpenAI-style APIs used almost none.

**Now.** One Rust session handles ordinary turns in `python chat.py`,
`/v1/chat/completions` and `/v1/responses`. It keeps what you reported,
answers from it, says which words it used, and declines when it can't.

**Demonstrate.** After [setup](#reproduce), run `python chat.py`:

```text
I have 9 lemons and 4 limes.
How many lemons do I have?          -> 9
If mass doubles and volume triples, what happens to density?   -> 2/3
Why?                                -> rho = m/V, and what it assumes
How many limes do I have?           -> 4
(12-5)*3                            -> 21
```

**It still reads very little of what new people write.** On the two newest
sets of reports by an author who had not seen the project, it got 4 of 66
numbers right.

## What changed

### Reported amounts

- **Before:** it lost earlier amounts after a question it could not read,
  and refused most plain reports.
- **Now:** 45 of 152 numbers in the opened sets are right and none wrong.
  Each amount keeps its own item, holder and place. A total is given only
  when the groups are clearly separate.
- **Demonstrate:** `python scripts/session_gate.py`. Decisions:
  [0215](adr/0215-checked-totals.md) to
  [0220](adr/0220-remember-through-questions.md) and
  [0224](adr/0224-word-roles-in-the-session.md).

### "If this doubles, what happens to that?"

- **Before:** only plain chat could answer, in Python.
- **Now:** both APIs can too, from 20 laws.
  Four new authors each scored a frozen build:

| New author | Questions | Rust right / wrong | Python right / wrong |
|---|---:|---:|---:|
| 1 | 28 | 11 / 2 | 17 / 3 |
| 2 | 28 | 15 / 2 | 16 / 5 |
| 3 | 34 | 19 / 2 | 24 / 6 |
| 4, the version installed | 34 | 19 / 1 | 20 / 8 |

- Rust answers fewer and is wrong less often. Python stays behind it in
  plain chat for retractions and follow-up edits, so **plain chat can still
  give Python's wrong answers. The APIs cannot.**
- **Demonstrate:** ask the question above through either API.
  [Decision](adr/0225-scaling-laws-in-the-session.md).

### The experiments, counted

- **Before:** nobody knew how many experiments chat really used.
- **Now:** all 586 files are sorted. Seven families still run only in
  Python. This release moved one of them, partly.
- **Demonstrate:** `python scripts/experiment_ledger.py --check`.
  [Audit](adr/0221-experiment-audit.md).
- **New rule:** a skill counts only when the shared session runs it and the
  gate checks it.

### Public questions, against v0.29.0

- **Before:** ordinary chat got 17 of 1,250 language questions. A separate
  research setup, all our own readers, got 328.
- **Now:** ordinary chat gets 20 with the same 81 wrong. **The 328 are
  still not in chat or the APIs.** This release moved none of them.

| Right / wrong / no answer | SVAMP, 1,000 | Counting, 250 | Typed, 500 |
| --- | ---: | ---: | ---: |
| v0.29.0 ordinary chat | 17 / 81 / 902 | 0 / 0 / 250 | 500 right |
| v0.29.0 research setup | 155 / 368 / 477 | 173 / 16 / 61 | 500 right |
| **v0.30.0 ordinary chat** | 20 / 81 / 899 | 0 / 0 / 250 | 500 right |
| **v0.30.0 shared session, both APIs** | 3 / 0 / 997 | 0 / 0 / 250 | 500 right |
| Qwen2.5-1.5B, baseline only | 341 / 482 / 177 | 17 / 39 / 194 | 143 right |

No answer here comes from Qwen. Our research setup beats it on counting,
173 to 17, and on typed questions, 500 to 143. It loses on SVAMP.

The 173 is weaker than it looks. The public counting questions all follow
one sentence pattern. On 40 conversations a new author wrote after this
build was frozen, the same networks answer **none**, and the shared session
gets 3 right and none wrong. So the plan is a counting reader for how people
write, in the shared session, [next](ROADMAP-v0.31.md). On AIME 2025 and 2026, 60 questions, the session
answers none.

- **Demonstrate:** `python -B -S evaluate.py --saved` prints the v0.29 rows.

## Negative results

- Older Python readers do not help as advisers: none passed the test for
  parts and totals ([0217](adr/0217-everyday-report-forms.md)).
- Matching a question to an amount by meaning did no better than taking
  the latest amount ([0222](adr/0222-questions-by-meaning.md)).
- Translating Python to Rust automatically is not a faster path
  ([0221](adr/0221-experiment-audit.md)).
- **Correction.** The scaling work was registered against a Python score of
  38 right and 17 wrong. That came from an old file. The reader chat uses
  today gets 81 right and none wrong on those questions.

## Plan items

The [triage](TRIAGE-v0.30.md) covers each one. The shared session shipped.
Owners, public word sources and faster checks are partial. Teaching a word
mid-conversation and corrected requests were not started.

## Limits

- **A total can leave something out.** "I have 12 roses, 7 tulips and 5
  daisies. How many flowers do I have?" gets 17. The dictionary does not call
  a tulip a flower, and the reply does not say it was left out. Found the day
  of this release. The fix is first in the next plan.
- "New authors" are separate models given only a short brief. No person has
  tested this.
- Known wrong answers: a speaker's "volume", and the length of the room
  next door.
- A conversation holds twelve messages of up to 600 characters.
- The Rust session must be built and qualified on each machine. Without it
  chat uses Python and the APIs do not offer `corollary/ordinary`.
- A release still takes hours to check, not 5 to 15 minutes.

## Assets

No new checkpoint, and none is attached again. The live session loads no
checkpoint file. Its few small networks are committed as Rust source and
compiled in. It also uses word tables built from two pinned public archives,
which are not redistributed here, and a law table generated from the corpus.

`data/` is unchanged since v0.29.0. 55 Python files under `experiments/`
did change, and research models fitted this cycle are not published. No
claim above depends on one. Their decision records do, and those are
reproducible only from the committed code and seeds. The
[v0.29.0 checkpoints](CHECKPOINTS-v0.29.0.md) remain the archive for that
release's comparison.

## Checks

The tested code is `4e916f9`. After it, only these notes, the roadmap and the
cold-reading records changed.

- **Python:** 449 modules, 5,422 tests, 54 skipped, in 2 h 41 min. One test
  failed because it compares the cold-reading records with the new seal. It
  passes with the records committed here, and the tests that read these files
  were run again on the final text.
- **Rust:** 348 tests pass, including the ones that are off by default.
- **Session gate:** nothing lost and no new wrong answer.
- **Live:** chat, `/v1/chat/completions` and `/v1/responses` give the same
  answers.
- **Release commands:** all seven exit with 0.
- **Cold reading:** of 24 kinds, 1 survives, 14 need the program and 9 are
  untested. None of 200 scrambled bundles passed.

## Reproduce

```bash
git clone https://github.com/displague/corollary-abstractions
cd corollary-abstractions && git checkout v0.30.0
# fetch the two archives: docs/adr/0190-live-session.md#replay-and-rollback
cargo build --release --manifest-path experiments/rust_executor/Cargo.toml
python scripts/ordinary_native.py --qualify
python scripts/session_gate.py
python chat.py
```

For the APIs, run `python scripts/serve_chat.py` and choose the model
`corollary/ordinary`.
