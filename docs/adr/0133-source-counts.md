# 0133. Which message supplied the count?

Status: experimental. Keep the released chat path.

The [previous reader](0132-inventory-context.md) got zero of 32
counts when the list and question arrived separately. The
[new experiment](../../experiments/COUNT-SOURCE.md) carries one
unanswered user message through the existing offline fallback.
The same Chat handles expressions, conversation and word problems
first. A reset, intervening turn, invalid input or answer expires
the link. No assistant text, user facts or approvals are added.
This tests adjacent turns only.

The [reader](../../experiments/count_source.py) asks the three
frozen CNNs for a majority usability decision and whether each
article represents a quantity. A symbolic control counts all
articles. Both keep explicit numbers and look for the longest
known noun directly after each count, up to three words. Look
for category evidence after the list. Decline if different
categories imply different sets of contributing quantities.
Show the source utterance, counts and dictionary paths. An
existential noun path cannot resolve ownership or negation.

## A number can be right for the wrong reason

On the previously opened writer, the selected reader got 17/32
right, two wrong and 13 unscored with 15 supported. It got six
pairs numerically but only five with the right evidence. The
prediction of six supported pairs failed. It called a toy train
a toy. Both totals happened to work. The symbolic control got
20 right, two wrong and 18 supported, with eight supported pairs.
The selected reader cut unsupported answers from four to one of
seven at a cost of three correct answers, as expected.
Removing history gave zero. Joining the turns gave 18 right,
three wrong and six supported pairs for selected.

The [fresh writer](../../experiments/count_source_blind.json)
arrived after the reader was fixed. Each list has two alternative
questions. We checked the [key](../../experiments/count_source_keys.json)
only after capture. No complete joined message matched a training
example in words or encoded IDs. Phrases and familiar categories
can repeat. In several dialogues the writer asks “did you” after
“I” in the first message. The intended key keeps the original
list. This is weak evidence of speaker understanding. Sessions
sharing one opening are correlated.

| Two-turn sessions | Right / wrong / unscored of 24 | Supported / pairs | Unsupported of 12 | Median / p95 ms |
|---|---:|---:|---:|---:|
| Plain | 0 / 0 / 24 | 0 / 0 | 0 | 0.100 / 0.116 |
| Dictionary only | 9 / 4 / 11 | 3 / 1 | 6 | 0.299 / 0.704 |
| No usability vote | 9 / 4 / 11 | 3 / 1 | 6 | 0.892 / 1.355 |
| Every article counted | 6 / 3 / 15 | 3 / 1 | 3 | 0.824 / 1.171 |
| No preceding message | 0 / 0 / 24 | 0 / 0 | 0 | 0.439 / 0.540 |
| Selected Torch | 6 / 3 / 15 | 3 / 1 | 3 | 1.413 / 1.735 |
| Selected Rust | 6 / 3 / 15 | 3 / 1 | 3 | 0.845 / 1.173 |
| Qwen strict | 0 / 5 / 19 | — | 1 | 441 / 875 |
| Qwen first review | 1 / 13 / 10 | — | 4 | same run |
| Qwen visible numbers | 2 / 22 / 0 | — | 8 | same run |

The [scores](../../experiments/results/count_source_score.json)
require the intended source, entire item and target phrases, all
counts and exact membership, rechecking paths against the offline
archive. An answer with the correct number can fail this stronger
test. The prediction of four supported pairs failed. Even supplying
every intended phrase would permit **three questions and one pair**
on this dictionary with this width. Nineteen questions lack at
least one whole entry and two include four-word phrases. The
opened set allowed 22 questions and ten pairs. These ceilings
ignore the difficulty of reading the utterance.

The selected reader got both questions about books and puzzles
and the question about balls with complete support. It took
“plastic cups” to mean “plastic” and “blueberry muffin” to mean
“blueberry”. It answered a guess, assigned the speaker's shirts
to Maya and mistook the price example for one sold ticket. In
both branches of the first list it spoke a premature 2 before
the question. The dictionary and learned variants share this
failure. Joining the messages gave six right and four wrong.
Removing the source left every positive unscored. Summing all
the labeled groups got zero on both writers. The article vote
showed no gain on the two split sets.

## Reference and timing

Qwen2.5-1.5B saw the same two messages with its own initial
reply and the earlier shared public instruction. We score the
last reply under the existing format. Two independent readers
also saw the same 63 distinct replies, without systems, keys
or user messages. The [first review](../../experiments/count_source_review.json)
treated a trailing Boolean as overriding the preceding number.
A [second review](../../experiments/count_source_visible.json)
after opening accepted an unambiguous numerical claim even before
a Boolean. Both got the same final totals for selected. The
prediction of fewer numerical errors held in both readings.
The first and second reviews found four and sixteen numerical
answers on Qwen's opening turns versus two for selected. No
generation hit the cap. This small comparison depends on prompt
and answer format. It does not establish a general benchmark win.

All 36 timed sessions include both answers. Medians omit the
first session. Chat warmed before capture. Selected native took
30.11 ms in total versus 50.53 ms for Torch. Both replays matched
through exact paths and explanations. Loading the fits took
164 ms, qualification 12 ms and noun indexing 496 ms. Qwen took
18.37 seconds after 4.36 seconds loading, with 3.11 GB peak
allocated GPU memory. The laptop RTX 5080 and single CPU thread
serve different systems and output lengths. The user also pays
for full process startup outside these timings.

## Public regression

| Frozen fallback | Right | Wrong | Unscored | New wrong numbers |
|---|---:|---:|---:|---:|
| Default | 517 | 81 | 1,152 | — |
| [Symbolic](../../experiments/results/count_source_symbolic.json) | 748 | 422 | 580 | 341 |
| [No usability vote](../../experiments/results/count_source_ungated.json) | 747 | 434 | 569 | 353 |
| [All articles](../../experiments/results/count_source_articles.json) | 723 | 176 | 851 | 95 |
| [No history](../../experiments/results/count_source_single.json) | 723 | 180 | 847 | 99 |
| [Selected](../../experiments/results/count_source_selected.json) | 723 | 180 | 847 | 99 |
| [Torch](../../experiments/results/count_source_torch.json) | 723 | 180 | 847 | 99 |

Both public predictions held. The selected system gained 206
correct answers at the cost of 52 new wrong numbers in object
counting and 47 in SVAMP. Of 1,250 language questions it got
**223 right versus 358 for [shared Qwen](0124-item-histories.md#retention-and-resources)**.
The other 500 are formal expressions. One catalog subtraction
reply changed and the same 11/16 scripts passed. An older
unknown-category control now elicited 7. The selected Rust path
retried five of 3,528 forwards on the combined older controls,
public and script pass. Median public reply fell from 1.226 to
0.915 ms. Do not trade those additional errors for speed.

## Reproduction

Use [the same fits, archive and two interpreters](0132-inventory-context.md#reproduction).
From the root with a local, offline, release-mode Rust build,
run in PowerShell 7. Keep all raw replies in a scratch directory.
The example assumes `$cpu` is the CPU Python path, `python` has
the GPU environment and `$out` is a fresh scratch directory.

```powershell
$stimuli = "experiments/count_source_blind.json"
foreach ($arm in 'selected','torch','symbolic','single','ungated','articles','opened','fresh') {
    & $cpu -B experiments/count_source_capture.py $arm $stimuli > "$out/$arm.json"
}
& $cpu -B experiments/count_source_capture.py pairs $stimuli | python -B -m experiments.count_source_reference > "$out/qwen.json"
& $cpu -B experiments/count_source_score.py "$out/opened.json" "$out/fresh.json" "$out/qwen.json"
& $cpu -B -m unittest tests.test_count_source tests.test_count_source_reference
```

Compare non-timing results and replay digests. The score script
checks the ordered transcripts and the input digest on every
case. Use `--blind` to prepare a separate review if the responses
change. The corrected-request and receipt work stays separate.
