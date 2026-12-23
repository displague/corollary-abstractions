# 0111. Which earlier number changed?

**Keep the correction reader experimental.** Dev's lufel holds three
pins and Tara's holds twelve. After “I meant 18.” the augmented
reader says “The limit is 18.” and quotes the original claim and
correction. After “Actually, Tara's lufel holds 18 pins.” it reports
a conflict. The [earlier reader](0110-acknowledgment.md) kept
twelve on the short follow-up. These are open examples.

The first test rewarded punctuation. A new writer removed that cue.
After that change the best transferred word classifier with both
facts supplied got 102 values against 101 for Qwen. It completed
**9 stories against 11**. In ordinary message delivery with the
augmented reader, only **three** stories survived. Those three
were short corrections. There is no evidence here of an overall
win or a reliable general grammar of revision.

## Two writers, two keys, four questions per story

The [first protocol](../../experiments/owner_replay/REPAIRS.md)
uses 32 independently authored stories. Each starts with two
people and two positive observations. A correction and a control
use the same third number. Replay each continuation in isolation.
Ask about each person separately. A story passes only when all
four answers are correct. In each population 16 corrections use
the last observation implicitly. Of 16 named targets, eight are
first and eight second. There are 16 capacity and 16 current-count
stories. The separate keyer read compact 5a as a revised capacity.
“Fits 30 pencils” might also describe a lower bound. Keep that case.

After opening the first test, more than one of period, comma,
question mark or exclamation point predicted the edit decision
on 62/64 continuations. Thirteen of 16 unnamed edits mentioned
“last” or “second”. The [replication](../../experiments/owner_replay/REPAIRS-REPEAT.md)
fixed the punctuation to a terminal period and removed position
words in short edits. Each pair also matched in whitespace length.
The punctuation control is confined to evaluation. These are
two constructed populations, with correlated answers within a
story. Neither is a representative sample of user traffic.

The [trainer](../../experiments/owner_replay/repair_fit.py) used
200 turns from the two older word-problem sets including 58 edits.
It replaces all decimal digit runs with the same token, then fits
class-balanced ridge to normalized unigrams and bigrams or a
frozen MiniLM sentence vector. The first implementation attempted
to stack full sets of number vectors even for sentence pooling.
Select the pooled row before stacking. The 27 earlier fits still
reproduce byte for byte.

One literal occurs on 25/58 edits and just 5/142 other turns.
Every new continuation has one. The second word fit adds 96
earlier [inventory statements](0109-commitment.md) as examples
to leave alone. This changes the training domain. It was specified
before the second test. Neither evaluation has an exact masked
continuation in that training set or the other evaluation. This
check allows common constructions and does not rule out shortcuts.

## Supplied state

The [state comparison](../../experiments/owner_replay/repair_trial.py)
gives two accepted statements, boundaries and readout order to
each method. It applies one transition per continuation and never
reads a question. Links pick the prior line with more distinct
shared words unique to it. Ties go to the last line. Only the
last-line quantity control hides the first line from the edit
reader. The key is consulted after all decisions. Each cell gives
**correct values out of 128 / complete stories out of 32**.

| Reader | First | Matched | Correctly revised on matched / 32 | Wrong party on edit / 32 | Edits to controls / 32 |
|---|---:|---:|---:|---:|---:|
| Leave everything alone | 96 / 0 | 96 / 0 | 0 | 0 | 0 |
| Always edit last | 80 / 0 | 80 / 0 | 24 | 8 | 32 |
| Rust quantity with both lines | 86 / 0 | 87 / 0 | 1 | 5 | 5 |
| Rust quantity with last line | 93 / 3 | 96 / 6 | 17 | 3 | 14 |
| Rust stance vote with links | 98 / 5 | 101 / 5 | 6 | 0 | 1 |
| Pooled with links | 97 / 6 | 97 / 5 | 27 | 0 | 26 |
| Words with last line as target | 98 / 13 | 94 / 8 | 22 | 4 | 20 |
| Words with links | 100 / 13 | 102 / 9 | 26 | 0 | 20 |
| Augmented words with links | 106 / 14 | 100 / 5 | 14 | 0 | 10 |
| Punctuation with links | 114 / 24 | 96 / 0 | 0 | 0 | 0 |

The [original](../../experiments/results/repair_frozen.json) and
[matched](../../experiments/results/compact_frozen.json) runs
checked 128 quantity decisions each against Python including
automatic fallback. Of 384 stance comparisons, 372 were eligible
and agreed without retry. The pooled prediction failed, as did
the forecast of at least twelve complete matched stories for
words with links. The augmented fit left every named continuation
unchanged on the second set. Compare [first transfer](../../experiments/results/repair_transferred.json),
[second transfer](../../experiments/results/compact_transferred.json)
and [additional controls](../../experiments/results/compact_state.json).

## Messages, answers and evidence

The [session experiment](../../experiments/owner_replay/repair_chat.py)
uses the existing fallback position in Chat. For each question
the harness replays three setup messages, asks one question and
resets. A prediction can project a revision onto one of the last
two eligible observations among seven forwarded entries. The old
statement supplies the identifiers and property. A consumed
position becomes empty. Explanations follow the selected observation
through successive changes, even if an identical sentence occurs
elsewhere. No change reaches other stores. The setup counts in
the Tara probe include empty positions.

Score the candidate's delivered numeric action. Absent, ambiguous
and other non-integer actions stay in the denominator. On both
populations requiring the right property too left the number of
complete stories unchanged. The [first](../../experiments/results/repair_reference.json)
and [second](../../experiments/results/compact_reference.json)
Qwen2.5-1.5B-Instruct trials instead see a joined user prompt,
explicit correction policy and a request for digits. The reference
never sees earlier assistant responses, never replies to setup and
does not return a property. It runs greedily on GPU. This tests
answer quality under different interfaces.

| Reader | First correct / stories | Matched correct / wrong / unscored | Matched stories | Matched median / p95 ms |
|---|---:|---:|---:|---:|
| Prior fallback | 72 / 0 | 69 / 20 / 39 | 0 | 4.50 / 4.83 |
| Original word edits | 45 / 2 | 37 / 14 / 77 | 2 | 5.53 / 5.84 |
| Augmented word edits | 78 / 6 | 71 / 18 / 39 | 3 | 5.76 / 6.10 |
| Also require endorsement of the edit | 72 / 3 | 69 / 20 / 39 | 3 | 5.99 / 6.47 |
| Prompted reference | 105 / 13 | 101 / 27 / 0 | 11 | 75.43 / 100.00 |

The [trace audit](../../experiments/results/compact_chat.json)
counts the 64 prefixes once each. The first two statements repeat
across branches. The original projection overwrote an initial
fact in 28 first and 32 matched prefixes. Augmentation reduced
both counts to zero. On matched continuations, it revised the
intended observation 11 times, a different observation zero times
and controls eight times. **Ten** correct revised values also had
the right property and exactly the original and revised lines as
sources. Twelve answers equaled the requested new value and nine
control answers copied that number. Those counts alone cannot
identify the edits. The post-hoc endorsement check on both lines
cut control edits from eight to six but cut intended edits to
seven. Old directness can still lend confidence to a mistaken
edit. Reject promotion. Retain this diagnostic separately from
the two registered arms.

On the older detour and assent tests, original edits completed
2 and 4 pairs out of 24. Augmentation restored 9 and 6.
The [public replay](../../experiments/results/compact_public.json)
kept every one of 1,750 outputs and all eleven passing scripts.
517 correct, 81 wrong and 1,152 unscored gives 34.2% coverage.
Augmentation changed four turns in three already failing scripts.
No newly integrated reader gained a public answer.

## Cost and reproduction

The matched augmented run took 0.731 seconds across 128 sessions
(10.3 ms per correct value) after shared setup. The GPU reference
took 11.726 seconds (116.1 ms per correct value) plus 4.56 seconds
to load. The supplied-state median was 0.33 ms per transition for
words with links and 6.16 for MiniLM. These are single, fixed-order
runs during concurrent work. Medians exclude model load. They
cannot establish a speed ratio on equal tasks. Rechecking the
metadata and tracing actual edits reproduced the previous answer
digests. Exact timings vary.

Use [the previous prerequisites](0109-commitment.md) and one CPU
thread. System `python` is 3.14.3 and `$py` is project Python
3.13.12. Skip the first two commands for installed weights. Training
requires absent destinations. The [two initial files](../../experiments/results/repair_fit.json)
and [third fit](../../experiments/results/repair_augmented.json)
reproduced all 219,759 bytes. No generator or prompt is used
to fit them. Keep generated timings outside the pinned manifests.

```powershell
python -B -m experiments.owner_replay.repair_fit experiments/results/repair-intents
python -B -m experiments.owner_replay.repair_fit experiments/results/repair-augmented --augment
& $py -B -m experiments.owner_replay.repair_chat verify
& $py -B -m experiments.owner_replay.repair_trial frozen
python -B -m experiments.owner_replay.repair_trial transferred
python -B -m experiments.owner_replay.repair_trial reference
foreach ($mode in 'state','frozen','chat','public') { & $py -B -m experiments.owner_replay.repair_chat $mode }
foreach ($mode in 'transferred','reference') { python -B -m experiments.owner_replay.repair_chat $mode }
& $py -B -m unittest tests.test_repair_sources tests.test_repair_transfer
```
