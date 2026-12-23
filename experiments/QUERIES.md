# A good question reader can still use the wrong share

[Prediction](../docs/adr/0144-role-queries.md) ·
[Scoring](results/query_score.json) ·
[Supplied controls](results/query_controls.json) ·
[Retention](results/query_retention.json) ·
[Rust](results/query_native.json)

An independent writer supplied [66 histories](query_blind.json).
After a working opening the user splits a task. For example,
a workbench receives 24 necklaces and another receives 30.
Holding the split fixed, change the question to ask for the
user's pearls, the partner's pearls, the entire original
order, a separate commission of unknown size or a conversation
about the work. Swap recipients at fixed numbers and verbs.
Six styles give 12 distinct prefixes and 60 follow-ups.
Another six ask for a real correction. Each session starts
fresh. No history repeats a training assignment or final
message after either encoding. Ordered inputs distinguish
12 splits and 36 final messages. Hiding pronouns leaves six
distinct splits. Repeated prefixes make these **six matched
families**, not 66 independent estimates.

## Visible answers

A second reader produced [keys](query_keys.json) independently.
The [reviewer](query_review.json) saw the 100 unique final
replies sorted by SHA-256, without users, systems or answers.
Clear commitments count even outside the requested format.
The [scorer](query_score.py) also retains strict extraction
and checks sealed replies, turn order and reference settings.
The categories are 24 personal questions, 12 whole questions,
six edits, 12 missing amounts and 12 social turns. Coverage
counts right plus wrong divided by 42. Extra counts numbers
on the remaining 24. Silence on a social turn earns no credit.

| System | Right | Wrong | No number | Coverage | Extra | Personal right | Both questions /12 | Median ms, three turns |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Plain Chat | 0 | 0 | 42 | 0% | 0 | 0 | 0 | 1.32 |
| Underlying problem reader | 0 | 2 | 40 | 5% | 0 | 0 | 0 | 1.74 |
| Earlier share panel | 8 | 3 | 31 | 26% | 2 | 2 | 0 | 2.36 |
| New, person words hidden | 8 | 0 | 34 | 19% | 4 | 0 | 0 | 2.31 |
| New, full vocabulary | 14 | 4 | 24 | 43% | 13 | 4 | 2 | 2.32 |
| Qwen wait, reviewed | 2 | 14 | 26 | 38% | 4 | 1 | 0 | 251 |
| Qwen shared, reviewed | 2 | 29 | 11 | 74% | 12 | 2 | 0 | 912 |
| Always say 24 | 12 | 30 | 0 | 100% | 24 | 0 | 0 | — |

All Corollary counts agree with strict extraction. Strict Qwen
wait gave 2/9/31 with four extra and one final cutoff. Shared
gave 1/1/40 with one extra and no cuts. The same original
answer 24 occurs in every family. Ten of the new panel's hits
came from repeating it on true whole questions. It missed
all six edits and gave seven unsupported and six unsolicited
numbers. Neither reference produced unsolicited social numbers.
A raw lead here does not establish a general benchmark win.

## Where the gain went

[New lessons](query_lessons.py) add 7,242 messages to 4,170.
They include 4,744 distinct token sequences and 1,430
contrasts lost under masking, above both preregistered minima.
Some synthetic questions sound awkward. The pooled ordered
vocabulary has 221 entries plus unknown and padding. There are
4,911 different ordered inputs and no forced errors, versus
2,929 and 3,496 forced errors with person words hidden.
These labels describe one turn within an active problem.
The external session still owns the amounts and units.

The new panel read the requested person correctly on 16/24
against six before. Personal questions mistaken for assignments
fell from twelve to zero. Both panels stored both shares with
the correct source addresses on only **2/12** distinct
assignments. Both maintained the whole on 60/60 non-edits.
All four personal successes had correct state and were confined
to one cookie family. Only two pairs survived either reversal
test. The unaided pair and new-domain predictions failed.
The masked panel completed zero pairs as expected. Individual
ordered fits got 10, 11 and 13 right on 42, with 11, 12 and
10 extras. Do not select a seed after seeing the results.

[Interventions](query_controls.py) replay the identical earlier
turns before changing the final read. With correct amounts
supplied the panel got 16/24 personal questions and six pairs,
two per domain. That beats the prior six answers and zero
pairs but misses the prediction of more than six pairs.
A fixed owner gets 12 right and 12 wrong with no question
pairs. Supplying only the question to the new reader still
gives four hits. Supplying both gives 24. The intervention
leaves unsupported and social turns in place. Correct storage
alone increases extra numbers to 16. Correct arithmetic needs
both an assignment and a reason to answer.

On the earlier opened share set the same curriculum went from
6 to 16 of 24 and on the original diagnostic allocations from
16 to 32 of 32. It kept the user's three-egg result. The
[retention replay](query_retention.py) reproduced the preceding
record and all 1,750 standalone outputs (851 right, 427 wrong,
472 unanswered). Split SVAMP remained 263/1,000 with 471 wrong
and 266 unanswered. All 16 scripts held. Among 1,312 retained
prefixes, writer seven acquired one new wrong final number
from an abstention. That falsifies the retention prediction.
No change to ordinary Chat, releases or corrected requests.

## Cost and reproduction

The [six checkpoints](results/query_fit.json) hold 26,723
parameters each, 685,452 bytes together. Training took 75.84 s
on one CPU thread, 81.0 s including startup. Loading comparison
policies took 1.59 s and creating and warming sessions 0.32 s.
GPU Qwen 2.5 1.5B Instruct peaked near 3.12 GB allocated with
6.60 s wait and 4.29 s shared setup. Timed replies include
generation. Aggregate costs were 0.156 s, 47.49 s and 62.98 s
for the ordered CPU panel, wait and shared. These clocks
describe different execution stacks on the same user turns.

The [native experiment](query_native.py) replaces the convolution
and both output heads. Python retains input encoding, voting,
state and arithmetic. The [guard](portion_native.py) keeps
a frozen copy, rejects mismatched layouts and retries close
votes. Four alternating rounds over 142 sessions (443 turns)
had identical decisions, states and replies. Three panels
passed the audit, maximum absolute error 0.00000763. No
retries or failures occurred. With the new ordered panel,
packing 320,676 bytes and checking five inputs took 8 ms
after the first panel incurred 823 ms of setup in this process.
Warm wall time including resets and state capture went from
442.67 to 250.54 ms, 43% lower. Median in-chat session time
went from 2.27 to 1.05 ms. This confirms the speed prediction
on this mix. The native path stays experimental.

Use the [same environments and qualifications](PORTIONS.md#cost-and-reproduction)
and an absent output directory. Refit into a new directory if
already installed. Compare all six hashes before replay. The
review order is reconstructed by `grade.anonymous` in
`query_score.review`. A changed output requires a new review.

```powershell
$out = "../query-captures"
New-Item -ItemType Directory $out
python -B experiments/query_fit.py experiments/results/query-fits
python -B experiments/query_capture.py > "$out/query_dialog.json"
Get-Content -Raw experiments/query_blind.json | & $gpu -B -m experiments.history_reference --prompt shared > "$out/shared.json"
Get-Content -Raw experiments/query_blind.json | & $gpu -B -m experiments.turn_reference > "$out/wait.json"
python -B experiments/query_score.py $out
python -B experiments/query_controls.py $out
python -B experiments/query_native.py
python -B experiments/query_retention.py
python -B -m unittest discover -s tests -p "test_query_reader.py"
```
