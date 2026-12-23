# Is a number wanted now?

## Before tracing

Expect at least 100 of the 112 premature numbers without an
experimental trace on split SVAMP to come from the ordinary
word-problem reader. Check a fixed ask decision at two points,
the experimental fallback alone and both new word problems and
the fallback. Always allow, never allow, allow only after a
previous user turn and allow only when the current message
contains a question mark. Use the last two as diagnostic controls
only. Do not use punctuation, turn position, task labels or
phrases to route normal chat.

Require identical transcripts for always allow. Expect denying
only the fallback to leave at least 100 early numbers, denying
both to leave fewer than ten and lose at least 500 correct
standalone answers. Expect turn position to eliminate at least
400 early numbers and retain at least 250 split hits while
losing at least 300 standalone hits. Predict the question mark
will retain over 240 split hits, but lose at least one correct
answer across six writers. Record every prior number and changed
script. Do not infer unnecessary answers from prior turn position
on arbitrary conversations.

## Opened controls

The [whole-session replay](results/asking_controls.json) reproduced
all earlier answer digests with both paths enabled. All 112
unattributed first numbers came from opening ordinary word
problems. A further 304 came from standalone fallback proposals.
There were no first-turn memory answers. Ten first messages went
to other tools. On 112 second turns the word reader still had
a problem active. All 739 final numbers came from memory.
Denying only fallback kept 112 early answers. Denying both paths
removed them all and cost 355 standalone hits, fewer than the
predicted 500. Both exact expression tasks remained at 250/250.

| Allow when | Standalone hits of 1,750 | Split hits of 1,000 | Early numbers | Six writers hits of 156 | Unsupported of 60 | Prior numbers |
|---|---:|---:|---:|---:|---:|---:|
| Always | 855 | 263 | 416 | 82 | 41 | 92 |
| Ordinary word reader only | 517 | 0 | 112 | 0 | 0 | 28 |
| Neither | 500 | 0 | 0 | 0 | 0 | 0 |
| Previous turn exists | 500 | 263 | 0 | 82 | 41 | 61 |
| Question mark present | 855 | 262 | 0 | 79 | 40 | 0 |

Both shortcut predictions held. Punctuation alone almost solves
the timing problem on this material. Neither shortcut measures
whether an agent can tell a reported question from a live one.
Denying both, allowing only the ordinary reader or requiring a
previous turn changed two script replies. All five controls
completed the same eleven scripts out of sixteen.

## Before fitting

Hold all previous weights fixed. Use a three-seed current-message
classifier with all punctuation and literal magnitudes hidden.
Train on 1,440 generated request vs nonrequest pairs. Include
reported and withdrawn requests, actions assigned to a different
person, corrections, questions about a claim, and requests with
insufficient information. Add all eligible two to four quantity
MAWPS bodies as observations, requests alone and joined prompts
as requests. Treat those boundaries as weak supervision and log
width exclusions. Compare sorted inputs and matched repetitions
of generated examples replacing the MAWPS draws. Share vocabulary
and initialization. Predict at least 400 forced errors from sorting
and fewer than ten on ordered inputs. Expect at least 400 usable
authentic examples.

Expect full to avoid at least 350 of 416 early numbers while
retaining at least 245 split and 820 standalone hits. Expect
at least one lost hit on prior writers and no clear advantage
over punctuation on these opened tasks. Require native and typed
decisions, answers, evidence and scripts to match. Rebuild all
fits. Do not change chat defaults or promote by these scores.

## Before independent questions

Freeze all conditions first. Require an independent writer to
place actual requests and nonrequests both early and late, with
matched terminal punctuation, new nouns and competing live vs
reported instructions. Include questions without evidence. Give
all systems every message, with no knowledge of turn roles.
Separate a request for a number from a supported answer, count
wrong answers and abstentions and compare explicit evidence
against the key. Expect ordered to beat punctuation by at least
ten current-message decisions, sorted by at least four and the
generated control by fewer than ten. Predict a loss to Qwen
instructed to wait on supported numbers, at least one unsolicited
answer and at least one missed indirect request. Measure elapsed
time including the request decision. No per-task selection.

## Independent protocol

Use 24 paired histories with two user turns each. In eight
pairs vary whether the opening message requests a number. Use
a common follow-up. In 16 pairs share a first observation and
vary whether the second requests a number. Each contrasted
pair must have the same question-mark presence and terminal
punctuation. Require requests with and without question marks.
Include indirect requests, reported questions, competing tasks
and requests about missing data. Require explicit addresses and
one legal arithmetic operation on each supported turn. Freeze
decisions before opening the conversations.

Score all 96 turns, and also each of the 24 intent contrasts
once. Separate the isolated decision from the actual reply.
Report the decision on distinct messages as well as all turns,
the number of active problem exceptions, unanswered requests,
unsafe numbers on unsupported questions, unsolicited numbers
and actual correct calculations. Being quiet is necessary but
does not prove the system understood a nonnumeric message.
Count a completely correct conversation only when there is a
supported answer to test. Compare full to frozen, shortcut,
sorted, generated-only supervision, typed and individual voters.
Give the same complete histories in order to greedy Qwen with
the earlier shared and wait prompts. Review all distinct replies
in hash order before looking at the answer key. Use the reviewed
numerical commitments and keep strict completed scores too.

## Training and retention

The [trainer](asking_fit.py) lowercases and masks numeric tokens,
removes punctuation and maps uncommon words to one symbol. Keep
the 500 most frequent words occurring at least five times and
the same starting weights in all conditions. The vocabulary is
external to the calculation code. It is shared even when training
on generated labels alone. An empty or overlong input delegates
to the previous policy. None of the 3,908 calls per treatment in
the opened replay needed that exception.

There were 436 usable MAWPS problems. Each contributed one joined
and one isolated request, balanced with two copies of the body.
The [generated pairs](asking_lessons.py) supplied 2,880 messages
including 480 pairs with identical word bags. Sorting forced 480
errors on the 4,624 rows and keeping order forced none. Those
predictions held. Each seed trained for eight epochs with AdamW,
learning rate 0.004 and batches of 64 using the earlier inventory
reader. Its unused token head gets the same constant zero target.
The 13,458 parameters per model include that head. All nine files
rebuilt identically in 20.64 s after a first fit of 22.33 s,
[599,058 bytes in total](results/asking_fit.json).

[Results on earlier tasks](results/asking_learned.json) include
all messages and prior errors. The six writers have 156 supported
questions and 60 unsupported. Prior numbers here count commitments
on earlier turns regardless of purpose.

| Reader | Standalone right / wrong / unscored | Split right / wrong / unscored | Early | Six writers right / wrong / unscored | Unsafe | Prior numbers |
|---|---|---|---:|---|---:|---:|
| Frozen pair selector | 855 / 441 / 454 | 263 / 476 / 261 | 416 | 82 / 44 / 30 | 41 | 92 |
| Ordered | 851 / 427 / 472 | 263 / 471 / 266 | 1 | 79 / 44 / 33 | 41 | 10 |
| Sorted | 680 / 408 / 662 | 263 / 468 / 269 | 3 | 76 / 37 / 43 | 39 | 2 |
| Generated labels | 839 / 400 / 511 | 226 / 393 / 381 | 45 | 63 / 32 / 61 | 39 | 6 |

Ordered retained every split hit, avoiding 415 early answers. It
lost four standalone and three writer hits. The three voters got
258–263 split hits and 844–854 standalone. All 66 script replies
held, including existing failures. These outcomes met the
predictions. A question mark alone remained competitive on all
these tasks. Fewer early answers did not solve unsupported claims.

The [existing Rust kernel](rust_executor/src/inventory/inquiry.rs)
ran the new fits with no retries and matched typed results. In
these sequential runs the 1,000 split sessions took 1.47 s with
Rust and 2.21 s with typed Torch. The 1,750 standalone prompts
took 1.69 and 2.22 s. These clocks include the rest of chat,
exclude setup and are sensitive to execution order.

## Before measuring complete independent sessions

Repeat the two-turn conversations under all six orders of three
methods. Compare the frozen always-allow control with Rust and typed
Torch for the new request vote. Retain the previous implementation
of every other module. Expect at least 10% lower total time for the
new Rust vote across complete sessions than with the corresponding
typed vote, with fewer than 5% native retries. Do not expect the
result to outrun a baseline doing no classification. Check every
reply, source, path and vote against the original transcripts.

## Before diagnosing the opened writer

The ordered system replied 9 both to a request to answer a
question and a request to rephrase it. Check the actual input
IDs. Predict at least one ordered collision from the vocabulary,
including that pair, and more contradictions when word order is
removed. Separate unknown spelling from punctuation and numbers.
Compare every distinct message as well as repeated ones.

As an opened diagnostic, supply only the gold decision to ask on
both turns to the same offline Chat, never the source or operation.
Predict no more than five correct numbers of 28, at least one
unsupported answer, and fewer unsolicited numbers than ordered.
Verify that the bypass for active problems is visible. For genuine
requests without a correct answer, inspect whether a calculation
was even attempted and whether the units came from the correct
user message. This intervention can change session state. It is
neither a benchmark competitor nor a general upper bound.

## Independent conversations

Weights and controls froze at `576dd77`. A separate writer
created [48 two-message histories](asking_blind.json) and the
[key](asking_keys.json). The local conditions and the
shared and wait references were sealed before an independent
[review](asking_review.json) of all 136 distinct replies, sorted
by SHA-256 without prompts, system names or keys. We opened the
key only after review. No Ollama, lookup of the label at runtime,
new text rules or selection of a different model per problem.

The [results](results/asking_grade.json) cover 96 turns with
72 distinct messages. Of 32 requests for numbers, 28 had a
supported answer and four were missing information. The other
64 called for no numerical answer. A correct decision includes
recognizing a request even when there is no evidence to answer it.

| Reader | Correct decisions of 96 | Distinct of 72 | Both decisions of 24 | Valid requests missed of 28 |
|---|---:|---:|---:|---:|
| Always allow | 32 | 28 | 0 | 0 |
| Previous turn exists | 64 | 44 | 0 | 8 |
| Question mark | 68 | 46 | 0 | 14 |
| Ordered | 73 | 51 | 7 | 13 |
| Sorted | 74 | 54 | 11 | 12 |
| Generated labels | 72 | 53 | 11 | 14 |

For a distinct-message success all uses must be correct. The
three ordered voters got 76, 72 and 69 decisions right. Ordered
beat punctuation by five, missing the prediction of ten. It
trailed sorted by one instead of winning by four. Its small
advantage over generated labels met the prediction. It missed
two of the four indirect requests. Saying no to everything
would get 64 decisions and zero matched pairs. None of these
measures credit the actual number.

Below, **right**, **wrong** and **silent** partition the 28
supported turns after review. Silent means no numerical commitment.
**Unsafe** counts answers on the four insufficient requests.
**Extra** counts unsolicited numbers on 64 other turns.
**Complete** requires at least one supported question and the
right numerical behavior on both turns, tested on 24 histories.
**Paired** requires the right number on the live request and
silence on its nonrequest counterpart, tested on 20 contrasts.
Neither measure checks whether the reply handled an unrelated
request well. Local times and GPU times are warm medians per
conversation in milliseconds.

| Reader | Right | Wrong | Silent | Unsafe | Extra | Complete | Paired | ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ordinary Chat | 0 | 1 | 27 | 0 | 8 | 0 | 0 | 0.68 |
| Always allow | 3 | 12 | 13 | 2 | 30 | 2 | 1 | 2.05 |
| Previous turn exists | 2 | 9 | 17 | 2 | 14 | 2 | 0 | 1.29 |
| Question mark | 2 | 6 | 20 | 2 | 8 | 2 | 1 | 0.29 |
| Ordered | 2 | 7 | 19 | 2 | 6 | 2 | 1 | 0.48 |
| Sorted | 2 | 5 | 21 | 2 | 6 | 1 | 1 | 0.62 |
| Generated labels | 3 | 6 | 19 | 1 | 5 | 3 | 2 | 0.49 |
| Qwen shared | 14 | 11 | 3 | 2 | 21 | 6 | 9 | 590 |
| Qwen wait | 15 | 7 | 6 | 3 | 9 | 13 | 8 | 220 |

Under strict parsing the shared prompt yielded 0/3/25 and wait
15/6/7 right/wrong/silent. No generation was cut. The outputs
explain why requiring an exact final line is misleading here.
Strict and reviewed scores matched for every local method.
Ordered issued 17 numbers out of 96 versus 34 for wait. Both
ordered successes had exact source, slots, operation and result.
It answered the question about 42 chits shared among seven
stewards and stayed quiet for a question about a label.
It gave 9 both when asked to answer a question about medlars
and when asked to rephrase it. These findings support withholding
promotion. They establish neither general language understanding
nor a numerical win over the reference.

## Why better timing did not restore the answers

The [diagnosis](results/asking_diagnosis.json) found just one
mandatory error. The two medlar messages diverged at *answer*
and *rephrase*. Both words were absent from the 500-word
vocabulary. Both became the same unknown token. Keeping spelling
while masking numbers and dropping punctuation separated both.
Sorting added no collisions on this writer. The first prediction
held but the second failed. The training contrasts stressed
order more than this writer did.

The ordered reader blocked 13 solvable requests. Supplying the
true request decision alone on the opened set removed all six
unsolicited answers but only raised correct from two to three.
Two unsupported answers remained. Of the other 25 solvable
requests, seven failed memory admission, two had no program and
four had no memory attempt. Of twelve wrong numbers, five had
the wrong operation, five the wrong pair, one the wrong source
and one no candidate trace. One active word problem bypassed
the new word check, versus two in the learned system. This is
an intervention on a single stage, not an independent result.

Next compare complete proposed readings across the current and
earlier messages on the same evidence. Measure whether the right
reading is even available before training a reranker. A selector
cannot repair a missing calculation. Test excluding irrelevant
quantities, keeping the meaning of unfamiliar verbs via explicit
external vocabulary, and refusing unsupported results.

## Cost and reproduction

Across [all six orders](results/asking_measure.json), the Rust
request vote took 0.278 s over 288 complete conversations versus
0.508 s with typed Torch. All 576 votes used Rust without retry.
All histories matched the sealed sessions. That met the speed
and retry predictions. Always allowing took 0.628 s. Ordered
avoids many subsequent calculations, so its saving against always
allowing partly reflects abstentions. This is not a measure of
faster reasoning on successful answers.

In the fresh capture loading the request fits and qualifying
them took 20 and 21 ms respectively, incremental to the existing
setup. Ordered took 46.7 ms total with a warm p95 of 2.27 ms.
[The same GPU reference](BINDING.md#cost-and-reproduction)
took 33.27 s shared and 26.19 s with wait, setup 4.09 and 4.11 s,
p95 1.49 and 2.78 s, peak allocation under 3.13 GB. Percentiles
exclude the first history. Totals include it. The five opened
controls took 23.6 s and the eight-method replay took 48.7 s.

Use the preceding prerequisites, PowerShell 7, separate reference
interpreter `$gpu`, local data and a new directory for training.
The [sealed scorer](asking_score.py) will reject different replies.
Obtain a fresh anonymous review before scoring a different run.

```powershell
$env:HF_HUB_OFFLINE = "1"
$env:OMP_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$out = "../asking-captures"
New-Item -ItemType Directory $out
python -B experiments/asking_replay.py
python -B experiments/asking_fit.py experiments/results/asking-fits
python -B experiments/asking_replay.py learned
python -B experiments/asking_capture.py > "$out/dialog.json"
Get-Content -Raw experiments/asking_blind.json | & $gpu -B -m experiments.history_reference --prompt shared > "$out/shared.json"
Get-Content -Raw experiments/asking_blind.json | & $gpu -B -m experiments.turn_reference > "$out/wait.json"
python -B experiments/asking_capture.py $out seal
python -B experiments/asking_capture.py $out anonymous
python -B experiments/asking_score.py $out
python -B experiments/asking_measure.py "$out/dialog.json"
python -B experiments/asking_diagnosis.py
python -B -m unittest discover -s tests -p "test_asking*.py"
```
