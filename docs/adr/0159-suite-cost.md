# ADR 0159 — Time the non-WRITE analogy checks at fixed coverage

## Prediction registered before measurement, 2026-12-23

The retained v0.28 ordinary discovery has 4,362 outcomes, but its
verbose stream has no per-test times. The two guarded WRITE order runs
cover only 103 tests each. The older v0.23 timed table includes
6,341.8 seconds in analogy-split test bodies, the largest named
non-WRITE module. The nearest-authored lookup was subsequently improved,
so that number is historical. Nearest TRAINING-template transfer still
uses the same scalar dynamic-programming edit function on token tuples;
nearest-authored lookup still uses that function on strings for nonexact
matches. Try a bit-vector implementation of unit-cost Levenshtein
distance using Python integers, preserving exact distances, input order,
lexicographic tie breaks, and all clean and poisoned test calls.

Predict that a sample of every 8,192nd distance call (starting at the first
call) matches the scalar function exactly for each input type, and that
summed sample time falls by at least 70% in each type. Predict that the
selected named original module's complete 45 outcomes match the full
v0.28 ordered stream, that all calls continue to execute independently,
and that its measured wall time fits in 10 minutes. The same mechanism
must match the original in exhaustive short strings and token tuples,
including empty, Unicode, repeating, and differently sized sequences,
and in deterministic multiword-length cases. Preserve the full test
fixture construction, determinism rebuilds, existing blind-control
and poisoned-row assertions, and every scoring step. No score or
distance result is cached. A constant-distance shortcut must fail the
exact reference control.

The selected run changes only the in-process edit function for one
named test module and records timings. The entire data tree, scripts
tree, and original module and analogy implementation must match the
v0.28 revision. Verify them before and after. The full release gate is
unaffected. The retained source run cannot provide current per-module
ordinary elapsed time, so the sample is a paired kernel comparison and
the module time is an observed candidate service time.

## Extension registered after candidate run, before the ordinary arm

The candidate completed all 45 tests in 328.095 seconds. Three
independent rebuild tests consumed 185.933 seconds combined. There is
time for one distinct ordinary reference arm at the identical HEAD
and input paths. Keep every test and use the scalar implementation for
every distance call, with the same sampling schedule and reverse
comparison on a sample. Predict identical test coverage and counts for
both input types, and at least 8% shorter total module time for the
candidate. Predict the remaining fixture and rebuild intervals still
dominate. Ordinary runs second, so filesystem cache conditions are
uncontrolled. If the ordinary arm exceeds the remaining time budget,
record its incomplete status and retain the completed candidate.

## Candidate results

The full candidate arm ran all 45 original tests in their retained
order and passed every assertion, including the poisoned-row
blindness test and independent deterministic rebuilds. The result
at development revision 526b981 is directly comparable for the
selected input boundary to af95758: the original analogy source,
test, nearest-authored source, all scripts and all corpora had no
Git difference before or after the run. The specialization report
also had no difference on separate inspection; it was accidentally
absent from the first driver's path list, which the ordinary arm
corrects. The 27 corpus files matched the tracked roster and no
generated split checkout directory existed.

The [candidate run](../../experiments/results/suite_cost_candidate.json)
measured 328.095 s wall and 322.59 s process CPU. Of 193.33 s recorded
inside test bodies, three separate genuine builds took 185.933 s.
The remaining 134.77 s contain class setup, including the shared
build and control ceiling. The poisoning test took 6.741 s.
All 1,092,312 distance calls executed, totaling 12.940 s within the
bit-vector kernel. The 134 scheduled reference comparisons matched.

| Input type | Calls | Paired calls | Scalar sampled ms | Bit-vector sampled ms |
|---|---:|---:|---:|---:|
| Token tuple | 827,154 | 101 | 6.464 | 1.070 |
| Character string | 265,158 | 33 | 2.613 | 0.469 |

The sample timings fell 83.45% and 82.05%. All initial predictions
fired. The small independent tests passed all 3,969 ordered pairs
of binary sequences of length at most five (both strings and
tuples), 81 deterministic extended comparisons. The constant-zero
control failed 3,906 sequence pairs. Candidate ordering and
first-payload ties were preserved. The sampled timings alone cannot
estimate the complete original module clock.

## Coverage and publication accounting

The parsed raw af95758 ordinary stream matches its retained hash,
has 4,357 passes and five skips, and took 11,777.600 s overall.
It has no timings per test. We cannot subtract the guarded module's
times to estimate how long the ordinary non-WRITE work took.
Both guarded order logs cover exactly the original 103 ordered
WRITE outcomes, 117 reports, 58 deltas, 134 successful receipt
readbacks and one expected injected receipt failure. Their
report fingerprints match, and six receipt differences occur at
the path-dependent positions already explained in WRITE-BATCH.md.
The comparison covers 2.36% of the full test roster; the analogy
shadow covers another 1.03%. The other 4,214 tests (96.61%) are
represented by the ordinary outcomes only.

The prior four-method study on identical pinned WRITE inputs
measured 433.64 s ordinary and 92.24 s guarded, saving 341.40 s.
The fresh guarded all-WRITE forward and reverse historical logs
took 860.800 and 862.499 s. At the last observed 50.989 s post-suite
publication clock, even the faster of those alone would take
911.789 s serially. Adding the analogy candidate makes the observed
serial service sum 1,239.884 s (20.66 min), before other tests.
This is an arithmetic scheduling scenario, not a new release run:
an optimistic perfect overlap of the two measured modules would still
be 860.800 s before publication. Other ledgers took 417.031 s in
parallel in the actual full gate. A new parallel schedule requires
independent state and same-revision full outcome validation.

Historical timed tables in reports/test_gate_v022/run1-green.log
and reports/test_gate_v023/run2-green.log identify analogy split as
the largest named non-WRITE test-body component at 4,410.7 and
6,341.8 s. At v0.23 the runners also recorded 568.5 s for handles
census, 479.9 s for corpus analogy, 422.7 s for retraction closure,
389.5 s for harness line and 280.9 s for one-step census. Those
are past revisions and cannot be attributed as the current release
breakdown. Previous work already accelerated nearest-authored
lookup; this study measures the token-level distance still needed
by nearest training-template transfer as well as character-level
fallback. The selected candidate reveals that real regeneration
work now dominates this module. Instrument current full discovery
with per-class and per-test clocks and retain those receipts before
projecting the remaining work to publication time.

## Ordinary reference arm

The [ordinary arm](../../experiments/results/suite_cost_ordinary.json)
completed the same 45 original tests at the identical development
HEAD, with equal ordered statuses and call counts, and checked the
same retained reference logs. All 134 reverse-direction sampled
comparisons agreed. Its original distance implementation executed
every call. Independent small controls still passed after the
driver gained the ordinary option.

| Measurement | Ordinary | Candidate |
|---|---:|---:|
| Module wall seconds | 378.587 | 328.095 |
| CPU seconds | 376.234 | 322.59 |
| Timed test bodies seconds | 216.881 | 193.33 |
| Token edit calls | 827,154 | 827,154 |
| Token edit seconds | 47.595 | 8.981 |
| Character edit calls | 265,158 | 265,158 |
| Character edit seconds | 19.993 | 3.960 |
| Unmodified poisoning test seconds | 30.701 | 6.741 |
| Three rebuild tests combined seconds | 185.532 | 185.933 |

The candidate saved 50.491 s or 13.34% of selected service time,
meeting the extension's 8% prediction. Exact kernel execution
saved 54.648 s (80.85%). The small sample in the ordinary arm gave
lower savings, 64.03% and 61.98%, showing the sensitivity of
sub-millisecond sample timing to call order and measuring only
134 calls. The total kernel measurements count every call.
The three independent rebuild tests stayed virtually unchanged;
they alone took 56.67% of the candidate module. The next leverage
there is faster ordinary corpus materialization and typed
classification with the independent rebuild check retained.
The module-wide difference of 50.49 s is just 0.43% of the last
observed full discovery clock. It is an incremental measured
saving, with the normal release verification route unchanged.

Reproduce in the worktree with the repo's Python environment:

- python -B -m unittest tests.test_suite_cost -v
- python -B experiments/suite_cost.py ../../.git/v028-run-af95758
- python -B experiments/suite_cost.py ../../.git/v028-run-af95758 --ordinary

The two runs were sequential on a shared host without cache
eviction, and each ran only once. They compare same-revision module
behavior and service time. They do not identify the current entire
ordinary WRITE time, full-suite time under the candidate, or a
verified release-speed target. The full ordinary release gate,
seven ledger checks and fresh download verification remain required.

## Review of the measurement boundary

After measurement we verified both remaining generator dependencies
(`analogygen.py` and `exprgen.py`) against the reference revision,
confirmed there were no ignored extra node files or generated splits
in the measurement checkout, and checked the three stream digests
against the earlier pinned values. The driver now checks these on
replay. The original driver relied on the completion log for the
ordinary hash and on structural verification for the order logs.
The original command ran the candidate without a mode argument.
The ordinary arm added the selector and renamed `candidate_seconds`
to `selected_seconds`. The receipts retain their original fields.

A sample mismatch originally raised `ValueError`, which the analogy
scorer can count as an ordinary missed prediction. Both runs have the
expected complete call and sample totals. There was no observed mismatch.
The new driver raises `AssertionError` and checks both complete totals.
A deliberately wrong function now tests that failure through the actual
scorer in both orders. The timing measurements precede these additional
checks. The three small original tests and that fourth failure test
pass. Keep the measured module result separate from full verification.
