# Operation selection on one real pair of turns

## Predictions before comparison

For three frozen [observation readers](observation_fit.py), compare
all eight logits per model with one CPU Torch forward per model.
Use the same unpadded ID list and six binary flags per token. The
optional Rust implementation must agree to 1e-4 on each raw score
and produce the same decisions after retries on real examples.
Check the first two logits for support, and the other six for the
program, for each model individually and for the equally weighted
mean of each softmax. Deliberately tie a single head or an aggregate
decision and expect the entire panel to retry in Torch. An all-retry
pass does not establish successful native inference.

Predict at least one admission and at least two different program
choices across mixed inputs to a trained panel. A constant choice
on a panel cannot establish a gain for that decision. Expect fewer
than 5% native retries and at least 20% lower median times on
ordinary short histories. Expect a smaller relative saving at
length 96. Test synthetic inputs for all lengths from one through
96. A pass through an untrained panel establishes implementation
behavior only.

Each timed call starts at the Python lists, with three already
loaded snapshots on one CPU thread, and ends at three ordered
lists of eight logits. Include validation, packing or tensor
creation, foreign calls, guards and retries. Exclude tokenization,
retrieval, feature calculation, downstream voting and response
generation. Record setup separately. Alternate native and typed
method order by row, repetition and round. Report three rounds of
two repetitions each. No prediction about whole-chat latency follows
from this measurement.

## Synthetic controls

The first synthetic run on three untrained models gave one
decision across all lengths. Preserve this outcome. For a
nonconstant check, plant six distinct paths through both
convolutions, both halves of the pool and the output heads.
Predict 48 admissions and 16 choices per program, including
choices made on declined rows. Compare short and long lengths
separately. Reuse no actual conversations.

Set `$py` to the Python interpreter and `$dll` to a trusted
release build in PowerShell from the repository root.

```powershell
@'
import json, sys
sys.path.insert(0, 'experiments')
import turn_native as t
t.torch.set_num_threads(1)
t.torch.manual_seed(34261)
models = [t.fit.Reader({'x'+str(i): i+2 for i in range(4096)}).eval() for _ in range(3)]
def run(group, cases):
    r = t.measure(models, sys.argv[1], cases)
    print(group, json.dumps(r))

run('random', t.probes(4098, range(1, 97)))
with t.torch.no_grad():
    for i, m in enumerate(models):
        for p in m.parameters():
            p.zero_()
        for j in range(6):
            m.lexical.weight[1+j, j] = i+1
            m.local.weight[j, j, 2] = m.context.weight[j, j, 2] = 1.
            m.head[0].weight[j, j] = m.head[0].weight[j, 32+j] = 1.
            m.head[2].weight[j%2, j] = m.head[2].weight[j+2, j] = 1.

for label, lengths in [('all', range(1, 97)), ('short', [12]*96), ('long', [96]*96)]:
    run(label, [([1+j%6]*len(ids), flags)
                for j, (ids, flags) in enumerate(t.probes(4098, lengths))])
'@ | & $py -B - $dll
```

On Windows with CPU Torch 2.13.0+cu130, the random panel declined
every example and selected program index 5 throughout. Its maximum
absolute logit error was 1.20e-7 or less. Each planted set had
48 admissions and 16 choices for each program, with exact scores.
All four sets gave identical decisions for each reader and for
the mean. No retries on the 2,304 timed native calls.

| Planted inputs | Typed median µs | Rust median µs |
|---|---|---|
| All lengths | 363.05 / 363.30 / 364.10 | 124.30 / 123.45 / 125.10 |
| 12 tokens | 301.65 / 302.90 / 306.40 | 48.20 / 48.40 / 48.90 |
| 96 tokens | 386.15 / 384.65 / 383.55 | 214.85 / 213.55 / 214.35 |

The relative saving fell from about 84% to 44% as predicted.
These controls exercise numerical execution and decision diversity.
Use [the trained comparison](TURN-PROGRAMS.md) to evaluate language.

## Interface

[Python](turn_native.py) supplies `typed(models)` and
`qualify(models, library)`. Both own snapshots of three standard
CPU float32 readers in evaluation mode with identical vocabulary.
Use only a trusted local build. Each call takes the lists returned
by `observation_fit.features` for a single unpadded example, with
1–96 nonzero token IDs and six float flags of zero or one per token.
Both return three lists of eight logits, preserving model order.
The typed comparison shares one explicitly typed CPU tensor pair.

[Rust](rust_executor/src/turn.rs) checks lengths, ID range, zero
padding and flags before any forward pass. It checks every used
weight against the same magnitude limit of 64 imposed at export.
The model uses zero padding at both convolution boundaries, with
separate maxima over context and question. No zero-ID embedding
participates. At qualification, malformed buffers must fail and all
24 scores must agree with Torch within 1e-4 for lengths 1, 2, 5,
13, 41, 95 and 96.

A foreign call error, invalid status, length or score, individual
top-two logit gap at most 2e-4 or mean probability gap at most
2e-4 in either head discards all three rows. Python repeats the
entire call in Torch. Counters `.calls` and `.fallbacks` exclude
setup and invalid inputs. The guard computes stable exponentials
in Python. The downstream choice remains in float32 Torch for
both methods. Probes and margin checks are empirical safeguards,
without a universal error guarantee. The implementation does
not change any existing symbol or the default chat path.

## Trained comparison

[Five trained panels](results/turn_measure.json) saw the 271 eligible
source and request combinations from all user turns in five writer
sets. These are possible inputs, even where earlier Chat tools
could act or admission could fail. Every panel chose at least five
distinct programs on positively classified cases. Across 8,130
native calls, there were no retries or changed decisions. Maximum
absolute logit error stayed below 9.54e-6. All 15 median savings
were 76–83%, clearing both the 10% and 20% predictions. These
calls include input validation, forward passes and guard checks.
They exclude preparation of the shared features and final vote.

Full used 6,586 tokens per pass. Median costs over three rounds
were 76.15 / 78.35 / 77.80 microseconds compared to shared typed
Torch at 335.40 / 339.75 / 340.90. Setup, including qualification,
was 13.45 ms native versus 8.36 typed. The [benchmark](turn_measure.py)
also alternates both orders through six passes over the new 48
complete histories. All 288 session transcripts, decisions and
evidence matched per method. There were 384 real native calls
without retry. Total session time fell from 0.653 s to 0.509 s,
a 21.9% saving. The median saving was below 20% in one of six
passes. The 20% isolated threshold cannot be generalized to all
conversations. The two-turn public workload saved only 6.6%
in total elapsed chat time.

On [split SVAMP](results/turn_public.json), full and its three
individual-voter readouts and guarded variant shared a panel,
giving ten retries over 1,352 calls. Broken links retried once
and generated replacements twice over 274 calls each. Hidden
and repeated had none. No panel reached 5%. The full and typed
conversation outputs matched. Check separate, unpooled panels
before interpreting per-reader retry rates.
