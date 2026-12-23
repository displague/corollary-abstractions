# Can the reader propose the right calculation?

## Expectations before replay

Follow [0142](../docs/adr/0142-program-availability.md) from
[the request trial](ASKING.md). All seven writers and the public
split have been opened. This is a diagnosis. Freeze every fit,
including the three linked arithmetic voters. No rerouting by
task, retraining or change to Chat.

* On writer seven expect the exact source, operation and directed
  slots to be executable in at least 24/28 solvable turns, including
  at least five misses of the actual reply. Expect ten or more
  within the first three choices on the keyed source. Expect more
  top-one hits there with the question than with source alone
  on comparable prior-message cases. Test fixed first-pair addition
  too. Enumerating everything should have no advantage over a
  reader blind to language at full depth.
* Expect at least 150/156 legal on the older writers. On all
  1,000 split SVAMP questions expect at least 700 keyed programs
  in reach and 20 cases with distinct legal programs producing
  the target number. Expect at least one numerical hit with the
  wrong derivation. Report unkeyed cases separately.
* Expect forcing a choice from every eligible source to create
  additional unwanted proposals. Never choose a source by gold
  in a deployable score. Keep missing and non-requested separate.
* For Rust expect absolute finite score drift at most 0.0001,
  identical masks and decisions after a close-call fallback.
  Expect a faster median forward pass. Test a 10% reduction in
  median complete replay time separately, counting the guard,
  preprocessing and ordinary tools. Measure both outcomes even
  if the isolated kernel loses. No promotion on these data.

## What the reader could propose

All three availability predictions held. The key was in the
legal list in **every** case with a certified source program.
This says little about learning. Enumeration uses no learned scores.
It also offers calculations on 59/60 older insufficient histories,
all four new insufficient turns and **all 64** turns needing no number.

The [audit](program_pool.py) replays the [ordered reader](ASKING.md)
before opening proposals on the same histories. It verifies the
previous public answer hash, six writer digests and 96 strict marks.
Each of the 48 two-turn histories contributes the last result of
each of its two prefixes. Prior sources must pass the existing
turn-width and mention constraints within four user messages.
For each candidate, join the question at the real turn boundary
and keep operations confined to that source. Independently try
the current message with its inferred last sentence boundary.
This second probe may never be reached by Chat. A new word problem,
an active edit, other tools and the typed fallback have their own
entry conditions.

Execute every legal pair in both directions for subtraction and
division. Exclude invalid, fractional and negative answers.
Addition and multiplication use ascending addresses. For each
voter normalize over its legal choices and one missing option
before averaging. A top tie cannot answer. Use the worst tied
rank for cutoff credit. There were no cutoff straddles. Replay
the actual pair selector separately, restricting logits **before**
softmax and checking each attempted choice against the session trace.

### Supplying the correct source

These are diagnostic ranks, never a chat score. The fixed control
adds the first two mentions. Uniform gives the expected number of
hits when selecting k entries without replacement from the same
legal list including missing. Hidden removes question wording,
using distinct unknowns to avoid creating repeated-word links.
It keeps length, segmentation and number positions. For a current
message without punctuation separating the request this can hide
all words. Body only omits the question entirely and recomputes
the ordinary boundary.

| Source supplied | Cases | First add | Uniform 1 / 3 | Body only | Hidden 1 / 3 | Reader 1 / 3 / 5 |
|---|---:|---:|---:|---:|---:|---:|
| Six earlier writers | 156 | 36 | 29.5 / 88.4 | 29 | 44 / 114 | 90 / 128 / 141 |
| Seven, prior | 16 | 3 | 1.9 / 5.8 | 2 | 2 / 9 | 4 / 9 / 14 |
| Seven, current | 12 | 3 | 2.2 / 6.7 | — | 1 / 7 | 3 / 9 / 12 |
| Split SVAMP | 730 | 77 | 106.6 / 319.7 | 119 | 142 / 399 | 295 / 532 / 613 |

Writer seven met the top-three prediction with 18/28. The earlier
turn improved from two to four top choices when given the question
but the hidden control **also** put nine of 16 in the first three.
Seven top choices across both sources barely beat six from fixed
addition. These are small, correlated samples. On the 26 actual
misses, five were first and 16 were in the first three. All seven
wrong answers had an executable correct alternative.

### What reached Chat

| First identified loss of an exact answer | Six writers | Seven | Split keyed |
|---|---:|---:|---:|
| Request denied | 6 | 13 | 4 |
| Other source retrieved | 5 | 0 | 0 |
| Evidence denied | 20 | 4 | 138 |
| Prior pair | 12 | 3 | 163 |
| Prior operation wrong / missing | 32 / 2 | 2 / 0 | 148 / 21 |
| Current pair / no program / ordinary word reply | 0 / 0 / 0 | 1 / 2 / 1 | 0 / 0 / 0 |
| Exact reply | 79 | 2 | 256 |

A first loss can mask a second. On the 16 prior questions from
writer seven the retrieved source was always right. Without the
earlier checks the selector chose 11 correct pairs and only four
correct directed programs. Evidence admitted two of those four.
On the public keys the corresponding counts were 528, 306 and
256. Simply changing the order of these gates cannot recover the
rest. The 96-message audit initially grouped one current pair
error under operation. Comparing the directed slots corrected
that label before retaining the report.

Among 730 public keys, 43 had multiple legal derivations of the
target number. Four top choices matched it via another program.
One actual numerical hit had the wrong traced program. The
[scorer](program_cases.py) keeps 25 questions needing an operand
in the question and 245 without certified source programs. Six
of those 270 were answered correctly by number. Over all 1,000
the [previous result](ASKING.md) stands at **263 right, 471
wrong, 266 unanswered**, versus [441 for numeric Qwen](BINDING.md).
No instruction, reference run or model changed here.

If any source's top non-tied choice could reach the user, even
allowing a missing vote, another 35 non-requests and two
insufficient questions on writer seven would receive proposals.
Forcing an answer whenever a program exists would expose 58 and
two respectively. The actual reader already answered six and two.
On the six earlier writers the corresponding additional counts
on missing questions were 13 and 18 above 41. Choose between
sources and explicit no-answer alternatives before considering
broader admission. Do not compare probabilities from different
local normalizations as if they formed one distribution.

### Cost of diagnosing the split

The diagnostic took 10.1 seconds including imports, model setup,
replay, checks and proposals on all eight groups. For the 1,000
public histories alone, session clocks summed to 1,467 ms.
The separate probe took 2,768 ms. Retrieval used 30 ms, evidence
189, pair choice 266, legal execution 11, operation scoring and
voting 800 and the two additional controls 1,407. Remaining time
includes parsing and bookkeeping. These costs include checks on
candidates the actual reader would skip. The [report](results/program_pool.json)
retains ordered proposal and session digests, costs, counts
and denominators without public question text.

## Rust in the same reader

The [isolated forward passes](ROLE-NATIVE.md) saved over 80%.
The [guarded experiment](program_native.py) changes only those
three linked arithmetic forwards. Both arms already use the
qualified Rust encoder and earlier accelerators. Check every
full and single-pair legal vote including missing. Recompute
scores in Torch if the first two probabilities differ by at
most 0.0004 on any such vote. This covers the top-one uses in
this experiment, with rounding headroom relative to the empirical
score tolerance. It gives no guarantee on arbitrary inputs,
lower ranks, other lists or a quorum. Signed and quorum modes
are excluded.

During warm verification, 1,498 real forwards had matching masks.
Maximum absolute error was 0.00001526 across three fits and
no winner changed in 4,924 competitions. The 16 retained scripts
matched the pinned reader (11 complete). Each timed sweep replayed
1,312 histories and 1,750 standalone cases. All replies, marks
and captured history evidence matched as applicable. Each pass
made 1,497 native calls, with 17 close-call recomputations.
There were zero native failures. Setup added 14.9 ms to 1.65 s
for the experiment and 445,128 packed bytes plus a Torch copy.

| Median over four paired passes, ms | Torch | Rust | Reduction |
|---|---:|---:|---:|
| Complete replay wall time | 5,536 | 4,852 | 12.4% |
| Sum of reply clocks | 3,676 | 2,993 | 18.6% |
| Conversation reply clocks | 1,930 | 1,437 | 25.5% |
| Standalone reply clocks | 1,748 | 1,544 | 11.6% |

Both speed predictions held here. The first arm followed ABBA
order. Wall time includes resets, capturing replies and
standalone profiling. It excludes setup and final verification.
Medians are independent. The [record](results/program_native.json)
retains all four pairs. The unchanged standalone score was
851/1,750 with 427 wrong and 472 unanswered. No runtime promotion.

Review identified that a unique missing winner and a tie can
both return no program. A second run compared the complete sets
of top indices, including missing, and checked the pinned script
scores directly. All non-timing results matched. The four new
passes gave a 13.5% reduction in wall time. The table retains
the original timing sample.

## Reproduction

Use the [request prerequisites](ASKING.md) and the trusted local
release build with all five existing local qualifications.
The two studies use one CPU thread, offline Chat, the frozen
checkpoints and local archives. The separate [portion test](PORTION-LOSS.md)
uses ordinary Chat. It found destructive recipe edits that binary
program ranking cannot repair.

```powershell
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
python -B experiments/program_pool.py
python -B experiments/program_native.py
python -B experiments/portion_loss.py
$env:COROLLARY_SLOW_TESTS = "1"
python -B -m unittest tests.test_program_cases tests.test_program_pool tests.test_program_replay tests.test_role_native tests.test_portion_loss
```
