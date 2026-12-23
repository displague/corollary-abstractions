# Scoring competing amount pairs on a common observation

## Predictions before timing

Compare the [three-reader operation kernel](TURN-NATIVE.md) called once
per proposal with batched typed Torch and a single Rust call for all
proposals from one question. Candidates have the same length, flags and
vocabulary. Only IDs need to change. Two width-five convolutions give a
radius of four tokens. Reuse intermediate activations outside the
affected windows. Check against full computation even when all IDs
change or all stay fixed. Require agreement within 1e-4 absolute per
raw score, identical support and program decisions after guards for
every voter and the mean, and nonconstant planted decisions.
Expect ties in one proposal to leave the other proposals usable.

On synthetic input compare counts of 1, 3, 6, 10, 15, 21, 28, 36
and 45 proposals, with half the tokens in the observation and the
rest in the question. Use three separate readers and vary which two
positions are marked. Predict at least a 20% median saving against
repeated native calls for six or more proposals and at least a 10%
saving against batched typed Torch for three and six proposals. Expect
a smaller advantage against Torch as the proposal count grows. Do not
assume a single proposal improves on the existing native method.

Time the complete conversion from Python feature lists to Python
logit lists. Include validation, packing, foreign calls and fallback.
Exclude model setup, generating the features, ranking candidates and
building a reply. Run one CPU Torch thread. Rotate the three methods
to put each first, second and third equally often. Check random
weights separately from the planted check. Any all-retry native run
is inconclusive. These probes test the implementation. Generalization
and complete-session cost require the separate trained study.

## Check on the existing single-proposal entry point

An initial batch benchmark showed medians of 270–307 µs for one
planted proposal of 40–84 tokens, higher than expected from earlier
single-proposal measurements at other lengths. Before changing the
implementation, alternate calls against the previously qualified
binary at `093cb0a` on the same probes and machine. Require identical
raw scores. Expect the new shared convolution to lose at least 10%
on long inputs. If confirmed, isolate the old loop or restore its
speed and repeat both checks.

The first version accumulated directly into the destination slice.
It took 98% longer at length 96. Using a local 32-element
sum, then writing the complete output vector, reversed the loss.
The old and new [single-proposal](rust_executor/src/turn.rs) symbols
return identical raw scores on all 800 checks. These are medians
in microseconds for 200 alternating calls per length. The original
binary remained unchanged between runs. A repeat of the final
comparison at length 96 gave 269.2 versus 182.9 µs.

| Tokens | Old, first | Draft | Old, repeat | Final |
|---|---:|---:|---:|---:|
| 12 | 40.9 | 63.7 | 40.7 | 33.4 |
| 24 | 65.0 | 113.2 | 64.5 | 49.1 |
| 64 | 145.9 | 282.7 | 145.8 | 103.0 |
| 96 | 210.2 | 415.6 | 209.8 | 145.7 |

## Interface and failure handling

[Python](binding_native.py) exports `typed(models)` and
`qualify(models, library)`. Both use the same three immutable
CPU snapshots per method and validate every proposal before the
call. Supply a list of 1–45 `(ids, flags)` tuples with 1–96
tokens, using the [operation reader](TURN-NATIVE.md#interface)
format and identical flags across the list. Results are nested
Python lists in proposal, voter, logit order. Torch expands the
single flag tensor and runs each model once over the whole batch.

[Rust](rust_executor/src/binding.rs) checks counts, padding,
features, model shape and all used weights. An ID change affects
only positions within two tokens in the first convolution and
four in the second. The batch starts with a full pass. Mark the
positions changed from the previous proposal in a 128-bit mask.
Expand it twice for the two convolutions. Recompute the entire
affected window with the original accumulation order, avoiding
roundoff from adding and subtracting cached contributions.
Recompute global pooling and both output heads for every proposal.
State lives only inside the call.

A failed foreign call invalidates the whole output. An individually
malformed result or a near tie under the prior operation guards
replaces only the affected proposal. If any retry is needed, run
Torch once at the same batch size to avoid changing numerical
behavior by changing the batch shape. Counters report attempted
proposals (`calls`), proposals replaced by Torch (`fallbacks`)
and all proposals run again in Torch (`recomputed`). Qualification
checks probe lengths 1 through 96 at selected points and up to 45
proposals. A downstream comparison between proposals requires its
own margin check. The per-proposal guard cannot certify it.

## Synthetic results

On Windows with CPU Torch 2.13.0+cu130, all 5,940 planted proposals
had exact raw scores and zero retries. All six programs appeared
and exactly half were admitted at each size. These are medians of
the three pass medians in microseconds per batch. Each pass has
12 batches of 40–84 tokens. Other CPU work overlapped these
synthetic probes. Use complete-session measurements for chat.

| Proposals | Batched Torch | Native loop | Batched Rust |
|---|---:|---:|---:|
| 1 | 372.0 | 110.7 | 108.7 |
| 3 | 863.8 | 312.4 | 209.2 |
| 6 | 1139.7 | 623.9 | 353.6 |
| 10 | 1581.2 | 1135.5 | 616.8 |
| 15 | 2010.2 | 1586.1 | 782.1 |
| 21 | 2452.7 | 2129.3 | 1072.7 |
| 28 | 3200.6 | 2895.1 | 1418.4 |
| 36 | 3590.2 | 3776.3 | 1752.4 |
| 45 | 4659.5 | 4796.4 | 2305.8 |

The two speed thresholds held for the planted cases. Savings
against Torch narrowed from about 76% at three proposals to
51% at 45. The single-proposal difference changed sign between
passes. The untrained comparison varied support but selected just
one program. Among 1,980 proposals it retried 63, with maximum
raw drift below 9.69e-8. Batched Rust cleared the 10% prediction
against Torch at three and six. At 45 the 20% prediction against
repeated native calls **failed**. With 45 retries in 1,620 proposals,
the median of the three pass medians was 5,004 µs in batched Rust versus
5,483 in repeated native calls and 4,170 in Torch. Recomputing
a batch on one uncertain proposal can consume the saving.
All votes matched after guards. A separate 480-proposal check
at every length matched single-proposal Rust exactly even when
every ID changed or stayed the same.

## Reproduction

From the repository root, use PowerShell 7, a trusted release
build of the crate at `$dll` and the CPU interpreter at `$py`.
To repeat the old-versus-final check, separately build the
crate at `093cb0a` and set `$known` to that library.

```powershell
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
@'
import sys
sys.path.insert(0, 'experiments')
import turn_native as t

t.torch.set_num_threads(1)
t.torch.manual_seed(924)
vocab = {str(i): i+2 for i in range(20)}
models = [t.fit.Reader(vocab).eval() for i in range(3)]
a,b = [t.qualify(models,dll) for dll in sys.argv[1:]]
for n in (12,24,64,96):
    times={a:[],b:[]}
    for i, (ids,flags) in enumerate(t.probes(22,[n]*200)):
        ids[0] = i%20+1
        z = []
        for fn in [(a,b),(b,a)][i%2]:
            start=t.perf_counter_ns()
            x=fn(ids,flags)
            times[fn].append(t.perf_counter_ns()-start)
            z.append(x)
        assert z[0]==z[1]
    print(n, [round(t.median(v)/1000,2) for v in times.values()])
'@ | & $py -B - $known $dll

@'
from itertools import combinations
import sys
sys.path.insert(0, 'experiments')
import binding_native as b

b.torch.set_num_threads(1)
b.torch.manual_seed(924)
vocab = {str(i): i+2 for i in range(20)}
models = [b.single.fit.Reader(vocab).eval() for i in range(3)]


single = b.single.qualify(models, sys.argv[1])
native = b.qualify(models, sys.argv[1])
for ids, flags in b.single.probes(22, range(1, 97)):
    altered = [v%21+1 for v in ids]
    batch = [(v, flags) for v in (ids, ids, altered, altered, ids)]
    assert native._raw(batch) == [single._raw(*row) for row in batch]


def examples(n):
    for j in range(12):
        length = 40+4*j
        _, flags = next(b.single.probes(22, [length]))
        positions = [k*(length//2)//n for k in range(n)]
        tokens = [1]*length
        for k, p in enumerate(positions):
            tokens[p+1] = 4+(k+j)%6
        batch = []
        for a, c in combinations(positions, 2):
            ids = tokens.copy()
            ids[a], ids[c] = 2, 3
            batch.append((ids, flags))
        yield batch


def run(group, n):
    batches = list(examples(n))
    ref = b.typed(models)
    votes = [b.single._decisions(row)[-1] for batch in batches for row in ref(batch)]
    r = b.measure(models, sys.argv[1], batches)
    print(group, n, sum(y for y, _ in votes), len(set(p for _, p in votes)),
          max(r['drift']), r['calls'], r['retries'], r['loop_retries'],
          [[round(z[k]['median_us'], 1) for k in ('typed', 'loop', 'native')] for z in r['rounds']],
          flush=True)


for n in (2, 3, 4, 10):
    run('random', n)
with b.torch.no_grad():
    for i, m in enumerate(models):
        for p in m.parameters():
            p.zero_()
        m.lexical.weight[2, 6] = 1.
        for j in range(6):
            m.lexical.weight[j+4, j] = 1.
            m.local.weight[j, 6, 2] = m.local.weight[j, j, 3] = 1.
            m.local.bias[j] = -1.
            m.context.weight[j, j, 2] = m.head[0].weight[j, j] = 1.
            m.head[2].weight[j%2, j] = m.head[2].weight[j+2, j] = i+1
for n in range(2, 11):
    run('planted', n)
'@ | & $py -B - $dll
```

## Trained panels

[The matched run](results/binding_measure.json) used 98 eligible
source and question combinations across all turns of the sixth
writer. Five offered one proposal, 76 offered three and 17 offered
six. Each of five panels saw the same 335 proposals per pass.
These include possible inputs even where an earlier Chat tool or
the gate might preempt the ranker. Each panel chose at least four
different indices. The largest absolute error across raw scores
was below 0.000010. No native row retries and no close pair ties
occurred. Full medians in microseconds across three passes were
141.10 / 142.70 / 141.10 with batched Rust, 194.65 / 195.20 /
197.50 looping the updated Rust implementation, and 789.55 /
790.00 / 812.35 with typed batched Torch. All speed predictions
for the trained proposal batches held.

The [session measurement](binding_measure.py) includes retrieval,
encoding, ranking, guards and answers. Across six complete passes
over the 48 histories, total time fell from 1.02221 to 0.80038
seconds, 21.7% saved. Every reply, decision and trace matched the
sealed local transcripts. All 1,014 native proposals ran without
retries. The [public comparison](results/binding_public.json)
took 2.334 s overall with Rust and 2.913 s with Torch, median
2.260 / 3.058 ms and p95 3.361 / 4.348 ms. Public counters for
the full panel include the three individual readouts and joint.
There were no retries among 11,195 such proposals. Across the
other four panels on those original histories, seven individual
proposals were replaced, 28 recomputed and one additional batch
repeated for a close ranking. Extra crossed timings and counters
are separate. The trained panel results do not extrapolate to
45 proposals per batch.
