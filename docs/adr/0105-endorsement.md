# 0105. Is this the user's own assertion?

**Keep the test. Withhold the replacement.** Suppose Tara's lufel
holds 12 pins. Pavel then denies that it holds 25. The
[previous reader](0104-constant-words.md) asked which conflicting
number to trust. With three frozen stance readers the experimental
chat gives 12 and quotes the first observation. That repair came
with a large loss of coverage.

[Registration](../../experiments/owner_replay/ENDORSEMENT.md) ·
[First scores](../../experiments/results/endorsement_trial.json) ·
[Equal-length replication](../../experiments/results/balanced_trial.json)

## What changes between answers

An independent writer supplied 24 pairs. A separate reader keyed
them. One sentence either asserts a quantity or mentions the same
quantity in a denial, an unendorsed report or a hypothetical or
uncertain statement. The rest of the history and question stay fixed.
Both versions have an exact answer policy. Only the direct claims
count. One side needs a number and the other needs either MISSING or
CONFLICT. A number that disagrees with another direct assertion
requires a question. No correction or permanent write is intended.

The shorter of the two sentences identified the direct one in
21/24 pairs. An online rule that sees just the current sentence
and accepts up to eight words identified both stances 13 times.
We kept that result and repeated the test with 24 new pairs matched
on whitespace word count. That control then distinguished zero.

Each [frozen intent head](../../experiments/owner_replay/endorsement.py)
uses the old balanced stance weights. Its vote concerns only whether
a claim can support a number. An unknown vote cannot rule out a
contradiction. The sparse property reader and the simultaneous
identifier check stay fixed. No sentence patterns added to chat.
The GPU comparison receives the same facts and a directness policy
as instructions in one prefix. All local runs block network calls.

## Both branches count

The first half of each cell is the first population. The second
half is the new matched replication. Each has 48 complete requests.
Wrong numbers include a number attached to the wrong property.
Chat must get the property right, while Qwen2.5-1.5B-Instruct
only supplies a number or an action. Pairs require both versions.
The last column drops the property check. It also credits a single
visible integer in chat even without a proposal. Plain chat produced
no such answers. An unscored reply still counts in the denominator.

| Method | Right | Wrong | Wrong numbers | Unscored | Pairs /24 | Value pairs /24 |
|---|---:|---:|---:|---:|---:|---:|
| Plain chat | 0 / 0 | 0 / 0 | 0 / 0 | 48 / 48 | 0 / 0 | 0 / 0 |
| Accept all | 18 / 17 | 30 / 28 | 9 / 10 | 0 / 3 | 2 / 1 | 2 / 2 |
| Eight words | 18 / 14 | 30 / 31 | 7 / 9 | 0 / 3 | 5 / 0 | 5 / 1 |
| Seed 11 | 9 / 14 | 5 / 2 | 0 / 1 | 34 / 32 | 2 / 5 | 2 / 5 |
| Seed 23 | 9 / 15 | 6 / 2 | 1 / 1 | 33 / 31 | 3 / 6 | 3 / 6 |
| Seed 47 | 9 / 15 | 8 / 3 | 1 / 0 | 31 / 30 | 2 / 6 | 2 / 6 |
| Two votes | 8 / 15 | 6 / 2 | 1 / 1 | 34 / 31 | 2 / 6 | 2 / 6 |
| Qwen | 15 / 12 | 31 / 36 | 10 / 16 | 2 / 0 | 0 / 0 | 0 / 0 |

The first predicted pair gain failed. The panel tied accepting all
and lost to length. Each seed distinguished at least one pair of
sentences, but all three got fewer reports than hypotheticals.
The matched replication met the four predictions. The panel
distinguished eight pairs of sentences. Seed 47 accepted two
unendorsed claims. In chat the panel got one denial pair, two
report pairs and three hypothetical pairs with the expected
positive sources. Its raw value score was 15/48 against Qwen's
12/48 on that set and 9/48 against 15/48 on the first. These
results give no broad language win. In particular, accepting
everything solved more individual questions on both populations.

On the [older replication](0104-constant-words.md) the panel dropped
from 12 to **one** complete pair. Across 16 scripts, three changed
relative to plain chat. Both relay replies and the denial question
changed. The earlier lost reading-rate explanation returned. The
panel still gave generic fallback replies on 178 and 172 setup
turns. A good final number alone makes a poor conversational test.

## Execution

[Three rotating runs](../../experiments/results/stance_runtime.json)
timed construction and setup through the final chat reply on all
96 histories, with the first request excluded from each median.
The original Torch path also predicts pointers. The Python control
batches matching statements from the same history and drops that
unused projection. Rust uses the same 61,656 parameters per seed,
a shared bidirectional GRU and a guarded intent-only projection.

| One CPU thread | Panel load ms | Median range ms | p95 range ms |
|---|---:|---:|---:|
| Original | 21.56 | 8.27–8.48 | 11.39–11.80 |
| Batched | 8.59 | 5.77–5.86 | 6.10–6.46 |
| Rust | 33.76 | 3.16–3.19 | 3.63–3.70 |

Load includes local qualification for Rust, excludes interpreter
and shared imports, and depends on order. Median GPU reference
times were 75.02 and 56.54 ms on the two sets. Other release work
was in progress. Confirmed 546 eligible seed comparisons on 333
distinct lines, with 453 ineligible seed inputs. Maximum absolute
difference was 0.00000954. No retries in 1,314 timed projections.
All variants agreed on setup replies, final replies, actions and
sources, plus all 16 untimed regression transcripts. The comparison
covers visible behavior and selected fields. Internal state was not
compared in full.
Qualification lives only for this measurement. No default changes.

## Repeat

Use the existing balanced checkpoints, the pinned local Qwen
snapshot for the reference, and the [Rust release build](../../experiments/rust_executor/README.md)
for the last command. The benchmark itself needs no generation
service.

```powershell
python -B -m unittest tests.test_endorsement
foreach ($name in "endorsement","balanced") {
  python -B -m experiments.owner_replay.endorsement_trial check $name
  python -B -m experiments.owner_replay.endorsement_trial chat $name
  python -B -m experiments.owner_replay.endorsement_trial reference $name
}
python -B -m experiments.owner_replay.stance_compare
```
