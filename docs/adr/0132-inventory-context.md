# 0132. Teach context words to stay outside the counted list

Status: experimental

See the [registered comparison](../../experiments/COUNT-TRANSFER.md)
and [opening audit](0130-inventory-coverage.md). Keep the new
wording outside inference. Freeze all fits and collect the separate
writer's Chat and reference responses before consulting the key.

## Result

**Both transfer predictions failed.** The selected treatment
answered one of twenty old questions and completed zero pairs.
On the independent writer, it answered two correctly with the right
category, items, quantities and inclusion decisions. The questions
belonged to different lists. Splitting the list and question across
two messages lost both. A reply can be fast because it declines.

The [training intervention](../../experiments/inventory_context.py)
kept the 2,400 old lessons and added 2,400 with new nouns for each
condition. All roles and intended counts matched. **A confound
survived.** In 157 lessons in each varied condition, the original
number vocabulary reads a background article as one. Even perfect
tags fail the decoder, including on 106 of 1,600 new positives.
Repeat has zero such conflicts. Keep these fits frozen. Distinguish
quantity mentions from articles before attributing a loss to variety.

| Chat on the opened set | Counting right / wrong | All 1,750 right / wrong / unscored | Warm median ms Torch / Rust |
|---|---:|---:|---:|
| Default | 0 / 0 | 517 / 81 / 1,152 | 0.61 with no inventory reader |
| [Original](../../experiments/results/inventory_opened_original.json) | 171 / 2 | 688 / 83 / 979 | 1.285 / 0.938 |
| [Repeat](../../experiments/results/inventory_opened_repeat.json) | 168 / 2 | 685 / 83 / 982 | 1.316 / 0.941 |
| [Diverse](../../experiments/results/inventory_opened_diverse.json) | 139 / 2 | 656 / 83 / 1,011 | 1.258 / 0.929 |
| [Masked, selected](../../experiments/results/inventory_opened_masked.json) | 140 / 4 | 657 / 86 / 1,007 | 1.232 / 0.915 |

The expected public loss occurred. Masked added four wrong numbers
in counting and one on SVAMP relative to default. It changed one
catalog subtraction reply and kept 11/16 scripts complete. All
four panels matched Torch, with five retries among 3,882 eligible
forwards for masked across public, script and earlier writer replays.
The selected reader got **157/1,250 language questions** against
[358 for the earlier shared Qwen reference](0124-item-histories.md#retention-and-resources).
The 500 exact expression results explain the larger public aggregate.
Keep the default.

## Independent writer

The [40 prompts](../../experiments/inventory_context_blind.json)
include 16 identical-list contrasts, seven unsupported questions
and one standalone calculation. The [scorer](../../experiments/inventory_score.py)
checked the [separate key](../../experiments/inventory_context_keys.json)
against the text and sums. No complete single message matched
training tokens or their encoded IDs in any new condition. Phrases
can recur. A separate reader saw 67 distinct final replies without
model identities, prompts or keys and [recorded visible numbers](../../experiments/inventory_context_review.json).
Strict and reviewed scores use the same runs. Multiple questions
per list are correlated.

| One message | Strict right / wrong / unscored | Reviewed right / wrong / unscored | Reviewed pairs | Reviewed commitments / 7 | Warm median ms |
|---|---:|---:|---:|---:|---:|
| Default | 0 / 1 / 31 | 0 / 1 / 31 | 0 | 0 | 0.617 |
| Original, repeat, diverse | 0 / 1 / 31 each | 0 / 1 / 31 each | 0 | 0 | 0.937–0.959 |
| Masked Rust | 2 / 3 / 27 | 2 / 3 / 27 | 0 | 0 | 0.493 |
| Masked Torch | 2 / 3 / 27 | 2 / 3 / 27 | 0 | 0 | 0.915 |
| Qwen2.5-1.5B shared | 3 / 20 / 9 | 6 / 26 / 0 | 1 | 5 | 215.726 |
| Qwen numeric sensitivity | 2 / 30 / 0 | 2 / 30 / 0 | 0 | 7 | 136.262 |

The [comparison](../../experiments/results/inventory_transfer.json)
keeps the public reference prompt. Twelve of its wrong responses
on positives ended in Boolean answers, thirteen across all forty.
After opening, the numeric prompt removed these as predicted but
got fewer right. Both references answered the arithmetic control
on review. Chat did not. No split reference was measured.

Adding every group failed all 32 contrasts. Even supplying the
correct spans and targets to WordNet yielded only 22 right, two
wrong and eight abstentions. Of masked's three errors, one was
already in default. The other two omitted tulips and sailboats.
The two-turn test exposed a separate limitation. This candidate
only receives the current message. No list survives the turn.

## Reproduction

Use the [opening prerequisites](0130-inventory-coverage.md) and
the qualified local [release-mode library](0131-inventory-native.md).
Python 3.13.12 and Torch 2.13.0 with one CPU thread rebuilt all nine
checkpoints byte for byte. Each fit took 4.01–5.18 seconds, with
8,262 parameters for repeat and 11,238 otherwise. Total 439,314
bytes. Training receipts pin the [repeat](../../experiments/results/inventory_context_repeat.json),
[diverse](../../experiments/results/inventory_context_diverse.json)
and [masked](../../experiments/results/inventory_context_masked.json)
weights. Use absent output directories.

```powershell
foreach ($arm in 'repeat','diverse','masked') {
    python -B experiments/inventory_context.py $arm "experiments/results/inventory-context/$arm"
}
foreach ($arm in 'original','repeat','diverse','masked') {
    python -B experiments/inventory_opened.py $arm
}
python -B experiments/inventory_capture.py > capture.json
python -B -m experiments.inventory_reference > shared.json
python -B -m experiments.inventory_reference --numeric > numeric.json
python -B experiments/inventory_score.py capture.json shared.json numeric.json
python -B -m unittest tests.test_inventory_context tests.test_inventory_native
```

Use PowerShell 7 with UTF-8 output. The two reference commands
used the earlier local snapshot on Python 3.14.3, Torch 2.10.0
and a laptop RTX 5080, greedy decoding capped at 192 tokens.
Loading took 4.46 and 4.37 seconds. Peak allocated GPU memory
was 3.11 GB in each run. The opened masked run took 160 ms to
validate and load the fits, 12 ms to qualify and 510 ms to load
the index. Chat ran a warm-up before the forty timed sessions.
Each median omits the first timed session. Costs include differing
response lengths and hardware. Compare all non-timing outcomes.
Different ordered replies require a new blinded review. Use
`inventory_score.blind` to prepare it. Keep raw captures local.
