# v0.32.1: Knowledge of the world, also in your folder

[v0.32.0](RELEASE-v0.32.0.md) · [What earlier releases could do](REVIEW-what-was-lost.md) ·
[Plan](ROADMAP-v0.33.md)

Repairs only. **If you built an earlier version in the same folder, v0.32.0 had its knowledge of
the world switched off there, and did not say so.**

## Knowledge of the world works in every folder

- **Before:** the program chose one folder for all its files. A folder with older trained files in
  it was chosen, and the index of articles is not in there. So it said that it had no encyclopedia.
- **Now:** it looks for each file by itself.
- **Demonstrate:** `who discovered penicillin` quotes the article on penicillin. v0.32.0 explained
  the word from its dictionary.
- **Why it was missed:** the release checks ran in a folder without the older files.

## Wrong answers, mended

Found by trying the examples of every release since v0.1.0 on v0.32.0.

| You type | Before | Now |
|---|---|---|
| What is 2^200? | 400 | all 61 digits |
| Suppose x is 4. Then: What is x plus 1? | "No": it refuted the first | 5 |
| Check a^2+b^2>=2ab for a=3, b=5 | No | Yes |
| Is 2x+1>=0 the same as x>=-1/2? | No | Yes, and Lean checked it |
| I save $40 a week. How long until I have $600? Then: What if I save $50 instead? | 1 1/4 weeks | 12 weeks |
| Helen and I trade baskets. I had 24 plums and she had 57. How many do I have now? | 81 | it says that it can't count that |
| Alice wants a silver egg. Actually, Alice wants a copper egg. What colour egg does Alice want? | Silver | Copper |

## Faster

The trained readers take less than half the time, with the same sums in the same order. Weights
are read from memory once for a message, and not once for each of its words.

## What was lost since v0.1.0

[The review](REVIEW-what-was-lost.md) lists 128 capabilities: 35 are in the program, 30 partly, 42
only in Python scripts that the chat no longer reaches. Twelve are worth bringing back. None is in
this release.

## Tried, and not installed

Two trained readers that check whether a sentence answers the question. On 80 new questions they had
as many right as the search without them, 42, and 7 beside the point where it had 12. At most 6
were allowed. [Record](adr/0254-does-it-answer.md).

## Limits

- All those of [v0.32.0](RELEASE-v0.32.0.md#limits) remain. On the new questions above it was right
  on 42 of 80 and beside the point on 12.
- Four wrong answers found by the review are [still open](REVIEW-what-was-lost.md#wrong-answers-found-on-the-way).

## Assets

None new. `data/` and every `experiments/*.py` are the same as in v0.32.0, so the three files of
[v0.31.0](https://github.com/displague/corollary-abstractions/releases/tag/v0.31.0) are the ones
this version loads.

## Checks

- **Python:** 5,394 tests in a clean copy, no failures, 53 skipped.
- **Rust:** all tests pass, including 100 whole conversations.
- **Session gate:** three gained, nothing lost, no new wrong answer.
- **Public tasks:** the same scores on all six.

## Update

```bash
git pull
cargo build --release --manifest-path experiments/rust_executor/Cargo.toml
python scripts/ordinary_native.py --qualify
./corollary.cmd
```

Stop a running `corollary serve` first. For a new copy, follow
[v0.32.0](RELEASE-v0.32.0.md#reproduce) with `v0.32.1` in place of `v0.32.0`.
