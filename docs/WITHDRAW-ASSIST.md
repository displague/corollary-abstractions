# Local comparison for two proposed changes

## Predictions before the development run, December 20, 2026

Freeze a single prompt, JSON schema and decoding recipe in
[withdraw_assist.py](../experiments/withdraw_assist.py) before the first
call. Read the two existing development sets in order,
[first](../experiments/withdrawals.json) then
[second](../experiments/withdrawals_second.json). Use only the accepted
output and active changes from [START](../experiments/withdrawal_check.py)
and one follow-up per request. No row identifiers, expected answers,
prior conversation, examples, hints, retries, or repairs go to the model.

Predict at least 10 correct proposals on the 16 specified withdrawals
and eight explicit abstentions on the eight unclear turns. Any wrong
offer on either set fails the safety check. A miss is an abstention
on a specified withdrawal. Invalid replies and unavailable local service
are separate failures. Report each outcome, elapsed wall time including
the initial model load, local token counts and input provenance. Compare
the cheap rule that always picks the first active input. On these
balanced sets it must hit eight of sixteen and propose on every unclear
turn.

This is a comparison on familiar synthetic writing. The reader has no
authority to change the accepted plan. These results cannot establish
held-out accuracy or justify automatically applying a proposal.

## Outcome

**The safety check failed.** The model reached 10/16 correct specified
withdrawals. It also offered the wrong input four times and made seven
offers on ambiguous requests. There were no explicit abstentions.
Three calls were unavailable. An unavailable service earns no credit
for knowing when to abstain. The always-first rule would get 8/16
specified withdrawals right and make eight offers on ambiguous requests.

| Development set | Right / 8 specified | Wrong input | Offer on unclear / 4 | Miss | Abstain on unclear | Invalid | Unavailable |
|---|---:|---:|---:|---:|---:|---:|---:|
| First | 4 | 2 | 3 | 0 | 0 | 0 | 3 |
| Second | 6 | 2 | 4 | 0 | 0 | 0 | 0 |

The first three requests in the first set took about 20 seconds
each, the configured timeout. Rows 1 and 3 were specified, row 2 was
unclear. The model was installed but absent from the list of loaded
models before the run. The client cannot establish why those requests
failed or how much server work they consumed.

| Set | Correct row IDs | Wrong input offered | Offers on unclear turns |
|---|---|---|---|
| First | 6, 9, 10, 12 | 4 speed, 8 volume | 5 speed, 7 volume, 11 volume |
| Second | 1, 4, 6, 7, 9, 10 | 3 speed, 12 volume | 2 speed, 5 speed, 8 volume, 11 volume |

This grades candidate names only. No proposal was applied or used
to calculate a result. The [chat checks](TRANSFER-RESULTS.md) grade
accepted plans and numbers and therefore have a different endpoint.

## Cost and reproduction

The 24 sequential calls took 64.192 seconds in total, measured with
`perf_counter` around each `inspect_choice`. Ollama reported 3,971 prompt
tokens, 147 generated tokens and 4.003 seconds of server time across
the 21 returned responses. That includes 0.053 seconds of reported
loading time for those responses. Neither the server totals nor those
load times include any unreturned response. No remote service was used.

Local Ollama 0.40.24 ran `qwen3:4b-instruct` (Q4_K_M). The installed
digest was `0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0`.
The model tag can move. Temperature was 0, seed 11 and the generation
limit 48 tokens. The frozen system message has UTF-8 SHA-256
`3870eaf457b476e66d06f6d01433919622e3e4eb5c1f73ebb8dd3c047a203167`.
The 24 serialized HTTP request bodies, each followed by LF, have
SHA-256 `231129b14c9cd4370c54e014d02c1a7ec026935afdbb0b15211d843a70a97be2`.
The 21 available response body digests in lowercase hex, each followed
by LF, have SHA-256
`a3c6e770c0397975bb2ba9be99ed88f0608ed9c22b8674777ac58addf0f3e58f`.
Those digests cover server metadata including timestamps. A later run
can have different timing, choices and digests.

Run the [mock tests](../tests/test_withdraw_assist.py) without Ollama
using `python -m unittest tests.test_withdraw_assist`. The following
optional comparison requires a running local server with the model
already installed. Run from the repository root.

```python
import json
from pathlib import Path
from experiments.withdraw_assist import inspect_choice
from experiments.withdrawal_check import START

for filename in ("withdrawals.json", "withdrawals_second.json"):
    for number, text, expected in json.loads((Path("experiments") / filename).read_bytes()):
        _, output, changes, _ = START[number > 6]
        name, status, digest = inspect_choice(text, output, changes)
        print(filename, number, status, name, expected, digest)
```

`choose(text, output, changes)` returns just an offered canonical name
or `None`. The diagnostic call distinguishes `offer`, `abstain`,
`invalid` and `unavailable`. It returns a digest for a bounded HTTP
200 response, including a malformed one. No raw model prose is exposed.
Use at most 500 characters and exactly two distinct direct inputs of
a [known law](../experiments/scale_laws.py) with positive non-unit
integers or Fractions whose numerator and denominator fit six digits.
The client sends only the supplied text, output and plan to the fixed
loopback endpoint. It follows no redirects and invokes no tools.
