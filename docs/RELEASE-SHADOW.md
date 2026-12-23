# How much of the release gate can we replay quickly?

## v0.29 development

The [45-test analogy replay](adr/0159-suite-cost.md) and the
103-test WRITE comparison cover distinct modules in the last full
roster. Even combining the faster observed times with the last
publication interval gives 20.66 minutes serially for this subset.
This mixes measurements from different revisions. It supplies no
full-suite speed estimate. Keep all release requirements and record
the fixture intervals in the next full run.

## v0.28.0 from first launch to verified download

The [published release](https://github.com/displague/corollary-abstractions/releases/tag/v0.28.0)
is tagged at `9884a2d`. Verification of fresh downloads finished
**4 hours and 22 seconds** after the first launch, or **3 hours
17 minutes 29 seconds** after the successful retry began. These
are elapsed intervals. They include concurrent development, design
review and release work. Checkout preparation came earlier.

| Event | UTC |
|---|---|
| First launch, `552ce73` | 2026-12-22 22:25:26.213 |
| Corrected launch, `af95758` | 2026-12-22 23:08:19.329 |
| Stopped the [failed attempt](../reports/test_gate_v028/initial.md) | 2026-12-22 23:39:52 |
| Clean [full suite](../reports/test_gate_v028/runs.md) exited | 2026-12-23 02:24:56.920 |
| GitHub publication | 2026-12-23 02:25:38 |
| Fresh downloads verified | 2026-12-23 02:25:47.909 |

The complete gate had 4,357 passes and five skips. The seven
ledger checks took 417.031 seconds in parallel with discovery.
Final documentation, Git operations, publication and download
verification added 50.989 seconds after discovery. The remote
annotated tag target, release body, four asset names, byte lengths
and GitHub SHA-256 digests matched. The four ZIPs were identical
to the locally audited 6,921,136 bytes. A clean replay reproduced
all 57 checkpoints in ten groups and the [manifest](CHECKPOINTS-v0.28.0.md).
The packaging run used the script and ledgers from `552ce73`.
They are byte-identical at the published tag.

The [guarded WRITE worker](WRITE-BATCH.md) matched the full
[103-test ordered result](../reports/test_gate_v028/outcomes.tsv)
on the same `af95758` revision. The two order trials agreed on 117
report projections, with six path-dependent receipt differences.
At 860.800 and 862.499 seconds, that one module plus the measured
publication interval already exceeds 15 minutes. Other work must
overlap or shrink. Keep the 5–15 minute objective and the full
gate. Test caching and invalidation against actual failed writes
and the remaining modules before adopting a shortcut.

## v0.27.0 from launch to verified download

The [release](https://github.com/displague/corollary-abstractions/releases/tag/v0.27.0)
is tagged at `7cc7d2e`. Starting at the frozen discovery
launch and ending at verification of all four published
archives took **3 hours 11 minutes 25 seconds**. The target
of 5–15 minutes remains open. This interval includes the
review and publication work concurrent with or following
discovery. It excludes earlier preparation of the checkout.

| Event on December 22, 2026 | UTC |
|---|---|
| Launch discovery on `c6c4e21` | 12:00:35.095 |
| Process exit with 4,109 passes and five skips | 15:09:39.483 |
| Publication reported by GitHub | 15:11:55 |
| Fresh downloads verified | 15:11:59.975 |

The [full evidence](../reports/test_gate_v027/runs.md)
includes all seven ledger checks, which overlapped the suite.
The last 140.492 seconds cover final documentation, checks,
Git operations, publication and verification. The downloaded
ZIPs totaled 38,174,276 bytes. All paths, SHA-256 hashes,
archive CRCs and 1,452 checkpoint entries matched. The nine
unchanged files remain available from v0.26.0.
The [checkpoint guide](CHECKPOINTS-v0.27.0.md) explains the
24 local files and their rebuild.

After that interval, an isolated replay with downloaded
weights passed both transfer checks and the source-rate study.
The first copy of the replay directory omitted the tracked
corpus. Restoring that input fixed the missing physics data.
The rate notebook returned 16 eggs for 64 cookies. Adding
the three hash-checked local concept replay files preserved
Milo's original five eggs when Zara suggested eight.

[Parsing unchanged files once](WRITE-BATCH.md) matched all
103 WRITE staging outcomes in 810 seconds on its own.
The full run used the ordinary matcher. This comparison
does not change the release checks.

## v0.26.0 measurements

The reference for the following measurements is
[v0.26.0](https://github.com/displague/corollary-abstractions/releases/tag/v0.26.0).
Keeping the release frozen made it possible to measure several parts
of its critical path without repeating the six-hour suite.

## What we tried after the initial timing

* [A verified report lookup](REUSE-PROBE.md) saved 42 ms at the median.
  Filling the in-process store added 27 ms. This is too small to justify
  broadening the release policy.
* [Timing one real WRITE](WRITER-PROFILE.md) found that both matcher
  loads together took 182 seconds in a 198-second test. The atomic
  corpus write cost about 3 ms. Keeping both reports while reusing
  unchanged inputs within that one comparison is still experimental.
  With the revised matcher, the ordinary test took 124.4 seconds and
  the combined experiment took 63.1 seconds on the same fixture.
* [Rendering each relation once](SHAPE-PROBE.md) is now in the normal
  matcher. Each of 12,777 winning trees matched, and no candidate
  ordering was removed. The two sealed censuses have explicit rebuild
  comparisons. Matching report numbers alone would miss a broken pin.

Keep release eligibility unchanged. A single successful staging test
cannot validate refusal paths, concurrent mutation or the full suite.
Run digest-sensitive work from a quiet checkout. Overlapping source
edits triggered both a WRITE teardown refusal and a receipt replay
failure during development. Use isolated workers and put timing logs
outside the tree.

### Verification cost for the relation and dialogue changes

On Windows with Python 3.13.12 the integrated selection took 150.825 s
for 508 tests, including two opt-in skips. It covered dialogue and the
model controls, transfer, the release experiments, house rules, cold
receipts, transliteration, the convention and erratum probes, selected
ledger tests, the onestep scope check, measurement and disclosure.
The live signature report also regenerated cleanly. The clean
house-rules replay at `dbd7c14` matched all receipt bytes. Only the
five declared revision-dependent verdict fields differed.

Enabling the two skips exposed a [historical source mismatch](SHAPE-PROBE.md).
After repair the historical comparison passed in 106.400 s and
the historical plus current rate test passed in 121.557 s, timed
individually. The two jobs overlapped. Neither time belongs in the
150.825 s figure. The later focused run of the two writer modules and
census comparison took 4.424 s for 57 tests with the same two skips.
The full release suite has not been run on these development changes.

## What the published release cost

| Evidence | Observed elapsed time | Limits |
|---|---:|---|
| [Green discovery](../reports/test_gate_v026/runs.md) at `03f4ef0` | 22,109.265 s in unittest | One green candidate after two failed runs |
| Seven successful ledger commands at `f3b13e4` | 780 s wall | 04:24:30–04:37:30 UTC during the second suite, before the test isolation fix |
| Final process return to verified public download | about 294 s | 14:18:36–14:23:30 UTC, including final receipts and publication |
| Fresh public download check | 1.946 s | A later separate check of nine names, sizes and SHA-256 digests |

Discovery launched at 08:09:53 UTC on December 20. From that launch
to public verification took **6 h 13 min 37 s**, excluding earlier
attempts, review and preparation. The tag `dbf45a3` adds six evidence
and documentation files to the tested revision. The GitHub draft
was created at 14:23:03, asset timestamps spanned 14:23:16–18 and
the release was public at 14:23:28. These timestamps cannot isolate
client upload latency. The [checkpoint receipt](CHECKPOINTS-v0.26.0.md)
distinguishes original seed 11 files from rebuilt seeds 23 and 47.

One local replay used clean retained checkouts, Windows, Python 3.13.12
and CPU PyTorch 2.13.0. Making a fresh directory and copying nine
sorted weights took 0.0969 s. Checking the names, sizes and SHA-256
against the [release table](RELEASE-v0.26.0.md) took 0.0438 s for
694,771 bytes. The `scale_chat.py --compare --demo` and `--legacy --demo`
processes took 1.6975 and 1.6252 s. Both matched their saved transcripts.
The three documented checkpoint programs took 2.1146, 2.1091 and
2.6249 s, including Python startup. All nine matched on CPU. Total
wall intervals summed to 10.312 s. No cache eviction. Excludes checkout,
manifest parsing, preflight, logging, network, training and publication.
This trial and the original timeline overlap in scope. Do not add them.

### Which work might be reusable?

| Candidate | Proposed early signal | Evidence still owed |
|---|---|---|
| Named documentation | 25 checks, median 6.109 s | Citation, disclosure, links, asset inventory, complete gate |
| Named reader | 66 checks, median 6.264 s in two workers | All new tests, frozen comparisons, clean chat demos, complete gate |
| Named weights | Same 66 plus direct CPU replay | Reproduce reported rows, public byte check, complete gate |
| Writer, proofs, corpus, shared or uncertain inputs | Full gate | New per-module timings and integrity checks |

This is a schedule for first feedback. No edited candidate in this
table has been certified by a selective run. The [private fixture
experiment](FIXTURE-COST.md) avoided 326 copies and 60,426,429 logical
bytes in one real partial-write test. The [analogy lookup](ANALOGY-COST.md)
tests an exact shortcut in an expensive control. Even removing both
entire modules from the historical v0.16 timing would leave over an
hour. Use that historical distribution to choose where to profile again.

[Dependency-based selection](https://users.ece.utexas.edu/`gligoric/papers/Gligoric15PhD.pdf#page=48)
motivates recording actual file use. [Bazel's cache design](https://bazel.build/remote/caching)
illustrates why commands, tools, environment and every input matter.
The Windows environment failure here makes order an input too.
Use an immutable receipt per verified action. Include versions, byte
digests, imports, directory listings, archives, Git history, configuration,
worker order, thrown errors, all IDs and skips. Capture absent inputs.
Audit cache hits by re-execution and invalidate on any unexplained
difference. This is future work. A key built from changed paths alone
would miss dependencies. [Windows process transfer counters](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-process)
and [NVMe health fields](https://learn.microsoft.com/en-us/windows/win32/api/nvme/ns-nvme-nvme_health_info_log)
measure different things. Logical copy counts cannot quantify flash wear.

## Registered before timing

The current [release procedure](../.claude/skills/release/SKILL.md) still
requires the complete suite on the frozen tip. No experiment here can
authorize a release, reuse a pass, or change that procedure.

Use the [retained v0.26 evidence](../reports/test_gate_v026/runs.md).
On the **same** clean `03f4ef0` checkout as run 3, project its 3,322
individual outcomes onto two disjoint groups. Require identical ordered IDs,
outcomes and skip reasons per group. A missing, additional, duplicate,
failed or differently skipped check invalidates agreement.

- Keep the archive tests, timing checks, census filename guard, citation
  check and historical Git check in one process. Include the seven
  algorithm-ingest tests as a control for preserving a genuine skip.
  Predict 25 tests with one skip.
- Keep the five natural-language and scaling modules together. Predict
  41 passes. Across both groups predict 65 passes and one skip, leaving
  3,256 original tests unexecuted.

Compare one serial interpreter, two simultaneous interpreters (one per
group), and the smaller first group alone. Use three trials each, rotating
their order. Include startup and imports. Predict the smaller group finishes
first. Expect two workers to help only if overlapping the Git checks with
the reader import offsets extra interpreter cost. Register a speedup only
if the two-worker median is lower. These are observations on one machine
without cache eviction. No fresh full run or upload.

For both earlier failures, project the historical outcomes onto each group.
Predict the archive/Git sequence catches both broken Git runs and the census
guard catches the earlier filename collision. Expect a reader-only control
to miss both. Plant invalidations for source, seed, matcher, proof, tests,
history, archive, configuration, runtime, environment and missing inputs.
Known documentation, reader and weight changes may suggest a first check
only. Unknown or incomplete evidence must route to full verification.
Force an unselected failure and require the comparison to flag it.

## What the replay found

**Two workers saved 2.169 seconds on these 66 tests.** The median fell
25.7%. Dropping all 41 reader checks then saved just 0.155 seconds
relative to running both groups together. Keep both for early feedback.
They still leave 98% of the full suite untested.

| Mode | Executed / skipped | Omitted | Wall seconds, all three trials | Median | Worst | Median worker CPU seconds |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| One interpreter | 66 / 1 | 3,256 | 9.019, 8.433, 8.156 | 8.433 | 9.019 | 3.531 |
| Two interpreters | 66 / 1 | 3,256 | 6.330, 6.264, 6.172 | 6.264 | 6.330 | 3.812 |
| Archive, Git and census group | 25 / 1 | 3,297 | 6.080, 6.109, 6.123 | 6.109 | 6.123 | 1.938 |

All nine trials matched the retained IDs and outcomes, including the
skip for missing optional algorithm sources. The [compact measurements](../experiments/results/release_shadow_v026.json)
give per-module timing and the exact hashes for the compared subsets.
The serial history check alone took a median 4.194 seconds. Each trial
recorded 149 subprocess launches via Python's audit hook. CPU time sums
the test interpreters and excludes their children. The largest observed
worker peak working sets were 752.2 MiB serial, 298.3 and 524.2 MiB
parallel, and 298.2 MiB focused. Separate worker peaks need not coincide.

Wall time includes starting interpreters, importing modules, running
fixtures, executing tests, collecting responses and waiting for workers.
Per-module columns separate loading, timed test methods (including their
setup and teardown), and the remaining fixture and runner time.
Processing retained streams and checking the checkout before and after
every trial brought the nine-trial measurement to 64.636 seconds.
Three observations give little information about the tail. No claim about
the full suite, a cold machine, or time through publication follows.

## Could these groups have caught the two incidents?

**The 41 reader tests passed in both broken runs.** On those same logs
the other 25 tests exposed both incidents. A historical projection cannot
recreate the broken environment or prove the smaller run would induce it.
These groups were chosen with the incidents already known.

| Retained tip | Census failures visible | Git errors visible | Other method errors omitted | Setup errors omitted | IDs absent versus run 3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `476670d` | 1 | 4 | 5 | 7 | 124 |
| `f3b13e4` | 0 | 4 | 5 | 7 | 124 |
| `03f4ef0` | 0 | 0 | 0 | 0 | 0 |

Each failed run reported 16 skips across nine methods. Eight skip events
came from subtests of one method. The green reference had five skipped
methods. This difference matters when checking a proposed reduction in
work. Count setup errors separately from methods that actually ran.

## How the experiment refuses incomplete evidence

The [impact model](../experiments/release_shadow.py) takes a list of
changed paths and **simulated** before and after dependency fingerprints.
It suggests the 25 checks first for three named documentation files, and
all 66 first for seven reader sources or either default checkpoint.
Every other path, a mixed edit, a dirty tree, or a changed, extra or
missing dependency requires full verification. The prototype cannot
establish that a caller supplied every dependency. It has no pass cache.
Neither a documentation check nor a weight check here replaces disclosure
scans, complete asset verification or fresh-clone demonstrations.

The [controls](../tests/test_release_shadow.py) force 13 path invalidations,
including writer, seed, schema, matcher, proof, selection code and test changes.
Each one also blocks a proposed documentation shortcut in a mixed edit.
All nine context fields were changed and dropped individually. A planted
failure outside the selected group left its local result unchanged.
Comparing the full outcomes exposed it and required full verification.
This last control demonstrates exactly why the omitted tests still matter.

## Reproduce

The portable checks need only the committed files.

```sh
python -m unittest discover -s tests -p test_release_shadow.py -v
```

For a fresh private comparison, use a clean full-history checkout at
`03f4ef0f2a555053e352420d708a0c9227f7606d` with the pinned WordNet
archive and both default v2 checkpoints. Use the release Python and
PyTorch environment. Run the [measurement driver](../experiments/release_shadow_replay.py)
from the newer checkout containing this experiment. Set `RECEIPTS` to the
parent of the three retained `v026-run-<short-tip>` folders, each with
`done.json`, `suite.out` and `suite.err`. Set `TREE` to the run 3 checkout
and `OUT` to a new JSON path outside that checkout.

```sh
python -B -X utf8 experiments/release_shadow_replay.py --receipts "$RECEIPTS" --tree "$TREE" --out "$OUT"
```

The driver checks all six stream lengths and hashes against the published
receipt and reconstructs all 122 per-module digests. It compares each
worker's exact ordered outcomes, then the union against the matching
projection. The subset digest uses the reference order and compact UTF-8
JSON of `[id, status]` pairs with Python's default ASCII escaping.
Workers use separate Python processes sharing the clean checkout.
Only these inspected groups were run together. A dirty checkout, wrong
tip, missing pin, timeout or outcome mismatch aborts the experiment.
No command here launches full discovery, publishes anything or issues
a release verdict.

## Follow-up prediction

The nearest-authored prototype compared a subset of holdout
renderings against the full authored search pool. Try it as the sole
substitution in the control registry of a fresh process at `03f4ef0`.
Load the real 45-test module by discovery, including full fixtures,
its ordinary poison order and every other control. Predict the same
ordered ID/status digest as the original 45 tests, zero skips, and at
least 1,090 calls. No change to release requirements or the original
checkout. This compares only the module projection.

**Matched.** All 45 tests passed with zero skips. Discovery plus module
execution took 535.888 s of wall time, including 20.224 s across 1,635
nearest-authored lookups. The ordered test ID and status digest was
`5552524b2e82eaeff10cf6493c4fbf8cfdf9711e65cfa9eecaf39fd4cfd84b76`,
identical to the [full reference module](../reports/test_gate_v026/outcomes.tsv).
The retained checkout stayed clean. This confirms the outcomes under
the one substitution. The original v0.26 stream has no isolated module
duration. A whole-module speedup cannot be computed from this run.
The `535.888` includes all class fixtures and all other analogy controls.
It excludes startup and the Git state checks before and after the run.

To replay the comparison use the [driver](../experiments/analogy_shadow.py)
from a newer checkout. Run it **from the root of the clean historical
checkout** with a path to that newer file. The historical module is
imported during discovery. A context manager changes only its search
entry for that process, then restores it.

```powershell
$driver = (Resolve-Path experiments/analogy_shadow.py).Path
git worktree add --detach .worktrees/shadow-reference 03f4ef0
Push-Location .worktrees/shadow-reference
try { python -B -X utf8 $driver } finally { Pop-Location }
```

The exact lookup was subsequently [shared with the normal
control](ANALOGY-COST.md). No selection, reuse of a test pass, change to
expected answers or reduction in release coverage follows from this run.

## Isolated local validation on the v0.29 research checkout

[ADR 0170](adr/0170-guarded-validation.md) measured 680.137 s
for WRITE on the isolated `591f721` research checkout. A separate
paired run compared full validator output on all 69 calls. The
release candidate contains a later fixture fix. Require the
ordinary ordered WRITE digest at that cut before comparing it
with this research roster. The 5–15 minute objective includes
all other checks, publication and asset verification.

[Parallel staging](adr/0176-parallel-staging.md) passed
103/103 twice with the final adapter. Worker launch through
exit took 569.778 s paired and 399.296 s guarded. Preparing
and running both comparisons took about 997 s. Two independent
caches nearly doubled native calls. This is still a module
comparison on `591f721`. Ordinary discovery remains required.

[Full v0.29 timing](adr/0179-discovery-intervals.md) matched
all 417 module fingerprints. From corrected launch to verified
download took 12,266.004 seconds. The interval before the first
visible WRITE test was about 47 minutes. Measure class setup
across isolated module groups alongside guarded WRITE.

[Isolated module costs](adr/0184-fixture-costs.md) on the release
tree preserved all 44 ordered outcomes. Corpus analogy took 307.082 s
through exit, handles census 233.678 s. Compare changes to the
baseline inside the first module before touching independent
regeneration or the release process.

[Exact rendering](adr/0186-exact-retrieval.md) matched all 40
targets after an aggregation repair. Original Python search took
126.289 s, Python distinct-query control 16.224 s and the Rust
client 0.059 s median with pipes. The remaining corpus construction
alone took 58.184 s. No publication or suite speedup is established.

[Full module shadow](adr/0187-analogy-module.md) preserved the
complete no-checkpoint output and all six analogy test outcomes.
The module process took 182.388 s compared with 307.082 s in
the earlier isolated measurement. This saves about two minutes
on one module under the observed conditions. The release gate
still runs the original code.
