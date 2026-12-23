# 0179. How much discovery time is outside WRITE?

[The parallel comparison](0176-parallel-staging.md) took
399.296 seconds for the two guarded workers. It used the
earlier research tree. Can the same speed for this one
module put a routine release inside fifteen minutes?

## Before the completed run

The v0.29 publishing process is still running. During it,
a separate observer sampled the changing length of the test log,
the current time and the number of visible starts at intervals
of about two seconds. Several long pauses are already visible in
WRITE. This is an open timing audit. Expect the complete WRITE
identifier and status digest at `8adfd36` to match the
earlier comparison. Predict a lower bound above 7,200 seconds
from its first visible start to the next module, and above
1,800 seconds from launch to the first WRITE start. The second
would rule out hitting the release target from a faster WRITE
alone under this sequence. Preserve all other test outcomes.

These are observed output intervals. The time to initialize
the next class can appear in the preceding module. Output
buffering and the delay before the first observation limit
resolution. Keep the first and last observations and their
bounds. Compare the full release clock through publication
and verification separately. Never count a skipped test as
a pass or remove a gate on this evidence.

## What the completed process established

The process ran for 12,126.436 seconds, including 12,104.604
seconds reported by unittest. The [timing reconstruction](../../experiments/results/discovery_intervals.json)
matched every ID/status digest and both counts across 417
[release modules](https://github.com/displague/corollary-abstractions/blob/v0.29.0/reports/test_gate_v029/outcomes.tsv).
All 103 WRITE cases passed with digest
`921ce5b0ef8afcb90247d67d29a82f342696f73c2fd64ca20751eb205c02ff41`,
the same roster and statuses as the earlier guarded comparison.
That comparison used a different revision. The primary stream
does not capture every intermediate operation or diagnostic.

| Observable interval | Lower, s | Upper, s |
|---|---:|---:|
| Launch to WRITE | 2815.96 | 2818.22 |
| WRITE to following module | 9298.37 | 9302.88 |
| Handles census to following module | 259.82 | 264.34 |
| Corpus analogy to following module | 249.81 | 254.33 |
| Split analogy to following module | 217.81 | 222.33 |
| Retraction closure to following module | 209.80 | 214.32 |
| Analogy model arm to following module | 159.79 | 164.31 |

All three predictions held under the measurement assumptions.
Intervals concern visible completed headers. Each assumes an
intact observation file and at most 250 ms between reading a
prefix and taking its timestamp, plus two milliseconds for
rounding. Both clocks are read after the file. Agreement between
them alone cannot establish that assumption. The diagnostic
flags 367 ambiguous boundaries or intervals. Never add up the
upper endpoints as if they were isolated runtimes. Before
changing a fixture, time setup, execution and teardown directly.
The missing left boundary at the first sample is intentional.

The [released archive](https://github.com/displague/corollary-abstractions/releases/tag/v0.29.0)
passed all 286 member checks and the ZIP digest on download.
On 23 December 2026 UTC the corrected launch was at 14:52:46.732,
exit at 18:14:53.168, fast-forward start at 18:16:51.833,
publication command completion at 18:17:07.041 and verified
download at 18:17:12.736. Launch through download verification
took **12,266.004 seconds**. The final 20.903 seconds included
the push, upload, release check and verified download. The gap
after discovery includes checking receipts, independent review
and the documentation commit. The launch clock excludes the
[failed attempt](https://github.com/displague/corollary-abstractions/blob/v0.29.0/reports/test_gate_v029/initial.md),
earlier preparation and planning. Ledger checks and supplemental
tests overlapped the corrected run.

## Reproduce the analysis

Use `python -B -S experiments/discovery_intervals.py RUN_DIRECTORY`
on the retained local streams. These are sensitive and excluded
from the distribution. The [analyzer](../../experiments/discovery_intervals.py)
consumes matching launch and exit metadata, two byte-checked
streams and a complete poll log. Public readers can compare
the compact table with all published module fingerprints.
The [synthetic tests](../../tests/test_discovery_intervals.py)
exercise timing uncertainty, corruptions and stale snapshots.

Even removing WRITE entirely from this sequence leaves over
46 minutes before it. Next profile the census and analogy
fixtures, then compare whole ordered module groups in isolated
processes. Include class setup and import costs. Repeat the
parallel WRITE experiment on the actual cut in both orders.
Keep the full gate unchanged until the evidence also protects
the failure paths, diagnostics and generated artifacts.
