# v0.33.0: Does that answer it?

[Previous release](RELEASE-v0.32.1.md) · [Closed plan](ROADMAP-v0.33.md) ·
[Triage](TRIAGE-v0.33.md) · [Next plan](ROADMAP-v0.34.md) ·
[Discoveries](DISCOVERIES.md) ·
[Blog: The quiz everybody writes](blog/the-quiz-everybody-writes.md) ·
[Run it](CODEX.md)

## More right answers about the world

**Before.** It quoted the sentence nearest to your question, and nearest is not the same as
answering.

**Now.** Two small trained readers also check each sentence: does it answer, and with which words?
Their choice is given if they are sure, or if the nearest-sentence rules chose the same one.
Everything runs in the one Rust program, in chat and both APIs.

| 80 new questions, two judges who did not know which program was which | v0.32.1 | v0.33.0 |
|---|---:|---:|
| Right | 35 and 36 | **42 and 44** |
| Quoted something that does not answer | 8 and 8 | 7 and 6 |
| Questions nobody can answer, answered anyway, of 20 | 0 | 0 |

**The first count looked better, and we threw it out.** It said 46 and 48. But 30 of its 80
questions were ones that we had already practised on: new writers think of the same trivia. Those
30 were replaced before anything was decided. [Record](adr/0256-both-searches.md).

**Demonstrate.** After [setup](#reproduce), run `.\corollary`:

```text
when did the titanic sink                    -> ... the 1912 sinking of the RMS Titanic (before: "I don't know")
What language do most people speak in Brazil? -> Portuguese (before: languages that other people there speak)
how fast is light                            -> "I don't know". v0.32.1 did answer this
```

## Go on about the last answer

Six things that earlier releases could do only in Python scripts are in the chat again, in Rust.
[Record](adr/0255-go-on-about-it.md).

| Say | After |
|---|---|
| `the circle one` | `What is the area formula?`, which ends in "Which one?" |
| `what's it a special case of?` | a formula. Only 22 such links are recorded |
| `is that proven or just assumed?` | `What are De Morgan's laws?` It names the Lean proof |
| `where did you get that?` | any answer |
| `actually, make the volume a third` | `If I double the mass and halve the volume, what happens to density?` |
| `and for the electric force between two charges?` | `if the distance between two masses doubles what happens to gravity` |

**How good it is:** of a new writer's 60 chats, 23 ended in a good reply. After repairs it was 38, on
the same chats, which proves less. Most of the others ask for laws that the library does not have.

## Smaller repairs

- **"In what year did the French Revolution start"** was noted as something you told it. Now it is a
  question, as are others that begin with "in", "on", "for" or "at".
- **Scaling questions** need no question mark. Ohm's law, speed and Newton's second law also work
  for current, distance, time and acceleration.

## Negative results

- **The readers alone missed their bar** by one answer ([0254](adr/0254-does-it-answer.md)). They
  were as often right as the old rules, on different questions. That is why both are asked.
- **On the last 30 questions both programs did equally well.** The gain is in the other 50.
- **"Take that back" was again not started**, and leaves the plan, as the plan said it would.

## Limits

- About 30 of 80 ordinary questions get no answer. Misspelled names ("the hobit") and questions
  from the other end ("Which instrument has 88 keys?") are common among them.
- A quotation can still be about something narrower: a skull, a valley, a film.
- It cannot compare two things, though it may know both. That is [next](DESIGN-which-is-taller.md).
- The first question that needs the larger reader takes about two seconds, and later ones less than
  one.
- Chat is where v0.32 left it: about a third of its replies were good.
- The library lacks momentum, electric power, the law of cosines, Boyle's law and more.
- "New writers" and judges are separate models given a short brief, and not people.

## Assets

| File | Size | What it does | Try it |
|---|---:|---|---|
| `answer-reader-v1.bin` | 23 MB | Judges whether a sentence answers, and marks the words | `when did the titanic sink` |
| `answer-second-v1.bin` | 110 MB | The second judge. Without both files the program uses the rules alone | the same |
| `answer-readers-NOTICE.txt` | 14 KB | Who made what these were made from, and the licences | |

**These two files are under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).** They
were trained on [SQuAD 2.0](https://rajpurkar.github.io/SQuAD-explorer/) by Pranav Rajpurkar, Robin
Jia and Percy Liang (CC BY-SA 4.0), starting from all-MiniLM-L6-v2 and all-mpnet-base-v2 (Apache
2.0). We split the passages into sentences, trained the networks further and rounded their weights.
No question or passage is in them. None of those authors endorses them. If you share or change them,
give this credit and keep the licence. The [full notice](../data_sources/notices/answer-readers.txt)
is attached. `experiments/answer_reader.py` trains them.

The three files of [v0.31.0](https://github.com/displague/corollary-abstractions/releases/tag/v0.31.0)
are still the ones used for lists and stories: their trainers and data have not changed
(`git diff --name-only v0.31.0..v0.33.0 -- data experiments` lists one new `.py`, the trainer
above). `data/` is unchanged.

## Checks

- **Python:** 5,394 tests in a clean copy, no failures, 53 skipped.
- **Rust:** all tests pass, including 100 whole conversations.
- **Session gate:** three gained, nothing lost, no new wrong answer.
- **Public tasks:** the same scores as v0.32.1 on all six.
- **A new copy with an empty cache** was set up by the steps below before the tag. That found a fault:
  the qualifying step asked the new readers a question before setup had made the index of articles.
  It was mended, and the sealed record of the scripts was made and read again.

## Reproduce

Needs Python 3.13, Rust, Git and the Hugging Face `hf` command.

```bash
git clone https://github.com/displague/corollary-abstractions
cd corollary-abstractions && git checkout v0.33.0
python scripts/fetch_sources.py --fetch ewt-train wordnet-2025-json reader-counting reader-stories reader-stories-second reader-answers reader-answers-second
cargo build --release --manifest-path experiments/rust_executor/Cargo.toml
python scripts/ordinary_native.py --qualify
hf download sentence-transformers/all-MiniLM-L6-v2 model.safetensors vocab.txt
hf download wikimedia/wikipedia 20231101.simple/train-00000-of-00001.parquet --repo-type dataset --revision b04c8d1ceb2f5cd4588862100d08de323dccfbaa
./corollary.cmd setup
./corollary.cmd
```

**To update an older copy:** stop a running `corollary serve`, then `git pull`, and

```bash
python scripts/fetch_sources.py --fetch reader-answers reader-answers-second
cargo build --release --manifest-path experiments/rust_executor/Cargo.toml
python scripts/ordinary_native.py --qualify
./corollary.cmd setup
```
