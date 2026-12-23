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
