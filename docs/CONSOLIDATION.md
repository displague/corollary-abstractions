# What has moved into Rust?

[Capability matrix](CAPABILITIES.md#development-since-v0290) ·
[Every experiment file](adr/0221-experiment-audit.md) ·
[Operating plan](OPERATING-PLAN.md) · [Decision API](adr/0181-shared-kernel.md)

## Baseline and first combined cycle

**Python grew.** The combined work added 77 Python paths and
12,013 physical lines relative to v0.29.0. No Python path left
ordinary use. The subsequent library extraction added zero Python.
The ordinary CLI and HTTP dependency estimates were unchanged.
A Rust worker or a Python wrapper alone does not establish migration.

| Primary role | v0.29.0 files / lines | Integrated 0e7bf39 | Shared library c66635f |
|---|---:|---:|---:|
| Python reachable from CLI or HTTP | 204 / 64,922 | 204 / 64,922 | 204 / 64,922 |
| Other Python research and evaluation | 530 / 78,123 | 576 / 86,971 | 576 / 86,971 |
| Python tests | 430 / 94,007 | 461 / 97,172 | 461 / 97,172 |
| Other Python tooling | 163 / 88,880 | 163 / 88,880 | 163 / 88,880 |
| Python exclusively archived in the checkout | 0 | 0 | 0 |
| All Python | 1,327 / 325,932 | 1,404 / 337,945 | 1,404 / 337,945 |
| All Rust including embedded tests | 25 / 5,646 | 54 / 16,233 | 57 / 16,585 |

Frozen behavior is still exercised by live comparisons. No Python
file has been certified archive-only. Keep the v0.28 references
and the independent grader. Research growth covers trial orchestration,
capturing inputs, measurement, independent verification and release
isolation. First replace repeated capture and process adapters with
one Rust library client after it reproduces the source, grade and
state streams including refusal paths. In ordinary chat, protect the
[expression fallback](../tests/test_expression_engine.py) until
a supported offline install can qualify the native implementation
independently and roll back. Report actual removals and lost
capabilities each cycle. Do not remove scripts based on import counts.

## Recount

Read the objects at each Git ref with `git ls-tree -r -z` and
`git cat-file --batch`. Count physical lines with byte `splitlines()`
including comments and blanks. Use all `.py` and `.rs` blobs.
For a conservative reachability screen parse Python AST imports,
including optional and local imports, without executing code.
For `import x` try x. For `from x import y` try x and x.y.
Resolve dotted paths to the first existing module or package init
in the importer directory, root, experiments, then scripts. Ignore
relative depth. Traverse transitively from each entry. Assign the
union from `chat.py` and `scripts/serve_chat.py` to runtime.
Tests are `tests/` and `prover/pychecks/test_*.py`. Classify remaining
`experiments/` and `evaluate.py` reach as research, then other tooling.
This screen may overcount optional training or qualification imports
and omit dynamically loaded modules and subprocesses. It measures
potential dependencies. The measured chat experience is separate.

At `c66635f` this took 2.98 seconds locally. The CLI reached 151
files, the service 57 and evaluation 402. Of those, 146, 3 and
397 were under experiments respectively. Directory counts were
724 / 113,180 in experiments, 449 / 96,818 in tests and 196 /
123,314 in scripts. These overlap the primary roles above.

## Migration checks

* Preserve all four public tasks, 16 scripts, unsupported requests,
  state, citations, corrections, unique proposals and the next turn.
  The [released numbers](EVIDENCE-v0.29.0.md) still describe default
  coverage. No new ordinary-chat operation was promoted.
* The two existing front doors use different engines. Preserve
  `corollary/kernel`, `corollary/conversation` and `corollary/protocol`
  on the loopback service and its `/v1/models`, `/v1/capabilities`,
  `/v1/chat/completions` and `/v1/responses` subset. Check prefix replay,
  errors, streaming, ownership, conflicts, tool results and reset on
  identical histories. Ordinary chat needs a distinct truthful
  capability declaration. Keep Ollama optional and outbound only.
* Compare cold startup, p50/p95, memory, duplicated code, qualification
  and test time, maintenance and rollback. The combined build took
  7.33 s and test compilation 6.49 s locally. The subsequent library
  rebuild took 6.19 s and test compilation 5.90 s on a warm workspace.
  Different cache conditions preclude a speed comparison. The earlier
  [release clock](adr/0179-discovery-intervals.md) remains the full-gate
  baseline. Preserve the separate corrected-request and receipt studies.

## Source report cycle

At `e5ce460` [the frontier](adr/0182-report-frontier.md)
added three Rust paths, including two external test clients.
The tree has 60 Rust files and 17,442 lines. Recount in 3.04 s
returned the same five Python partitions as `c66635f`. No Python
was added or removed. The new API is available for structured
inputs only. No ordinary interface acquired a new capability.

## Report interpretation cycle

[ADR 0183](adr/0183-source-scope.md) added training, inference,
a separate grader and receipt checks in Rust. At the staged
implementation before documentation, the 2.899 s recount gave
64 Rust paths / 18,255 lines. The Python partitions were runtime
204 / 64,922, research 576 / 86,977, tests 461 / 97,172, tooling
163 / 88,880 and exclusively archived 0. Total 1,404 / 337,951.
CLI, HTTP and evaluation still reach 151, 57 and 402 Python paths.
Net Python change **+6 lines**, no files. The existing evaluation
dispatcher now checks predictions against a pinned dataset in
both live and saved workflows, running inference only in live mode.
Replace its dispatch and snapshot reading together when a Rust
client reproduces all digests, comparison order and failure modes.
No lost, retired or newly activated ordinary-chat capability.
The [timings](adr/0183-source-scope.md#reproduction-and-cost)
describe this offline experiment.

## Search priorities

[The scope agenda](adr/0185-scope-agenda.md) takes the tree to
68 Rust files / 19,333 lines including all new client tests.
Recount took 2.747 s locally. Python stayed at 1,404 / 337,951
with the same five partitions and dependency estimates as the
report interpretation cycle. No change in the ordinary support
matrix, coverage or known losses. First rank failed every full
contrast. Keep both the typed frontier and ordered token addresses.
Run time and memory refer to the agenda client alone.

## Exact nearest rendering

[The Rust shadow](adr/0186-exact-retrieval.md) brings the tree to
70 Rust files / 19,607 lines. The 2.790 s recount found the same
five Python partitions, reachability and total as the preceding
two cycles. Search used under 0.1 s with pipes on the measured
pool. The original v0.6 evaluator still runs in release discovery.
No Python reduction, retirement or new ordinary routing. Preserve
the split evaluator's different tie contract.


## Qualification and language extraction

The [analogy module](adr/0187-analogy-module.md) changed no
installed path. The [bridge refactor](adr/0188-qualification-bridges.md)
removed 33 runtime lines and added ten test lines. With the
[ordered library](adr/0189-ordered-evidence.md), `51175a9`
has 72 Rust files / 20,033 lines. The 3.004 s recount showed
Python runtime 204 / 64,889, research 576 / 86,977, tests
461 / 97,182, other tooling 163 / 88,880 and archive-only zero.
Total 1,404 / 337,928. This is still 77 files and 11,996 lines
above the release. Static CLI, HTTP and evaluation reach was
151 / 28,548, 57 / 39,712 and 402 / 66,446 respectively.

The combined tree built in 6.935 s. All 216 Rust tests passed
in 8.377 s, all five native checks succeeded, and 230 targeted
Python tests passed in 39.403 s. These include changed test
modules since v0.29, native bridges with real-build switches,
role rebuild, inquiry and cumulative replay checks. Ordinary
chat gave byte-identical answers on the opened examples. No
change to [routes](CAPABILITIES.md#development-since-v0290),
default coverage or historical eligibility. No release-gate credit.


## Raw conversation and user interfaces

At `37edd71`, [ADR 0190](adr/0190-live-session.md) put an actual
Rust operation behind both user paths. The 2.885 s census returned
77 Rust files / 21,167 lines. Python runtime 205 / 65,419, research
577 / 87,139, tests 461 / 97,235, other tooling 163 / 88,880,
archive-only zero. Total 1,406 / 338,673. CLI, HTTP and evaluation
reach 152 / 28,977, 63 / 40,799 and 402 / 66,446. Runtime grew 530
lines. Python grew 745 lines overall. This misses the reduction goal.
The bridge avoids changing the pinned historical engines and uses
stdlib ZIP, JSON and native loading. Move projection, qualification,
adapters and the prompt together into Rust after matching the
conditional receipts, three old profiles and legacy fallback.
Retain independent live verification. No profile retired. In a
qualified CLI a native calculation context temporarily displaces
the older skills until reset. Fresh calculations reached zero.


At `bb89000` the [follow-up repair](adr/0191-grounded-followups.md)
removed 15 Python lines on balance. The 2.841 s recount gave
runtime 205 / 65,404, research 577 / 87,139, tests 461 / 97,235,
other 163 / 88,880 and archive-only zero. Total 1,406 / 338,658,
still up 730 lines since the ordered library. CLI, HTTP and
evaluation reach 152 / 28,962, 63 / 40,791 and 402 / 66,446.
Rust 77 / 21,445. Release build 7.186 s and ordinary qualification
0.919 s. All 216 standard Rust tests passed in 8.967 s, plus all
eight separately enabled session tests. The five existing native
checks passed. The targeted 42 Python modules including actual
service tests passed 388 cases in 144.966 s. No full release run.
A full transcript now requires reset even after only deferrals.
The CLI still hosts old skills. No model retirement.


[Quantity evidence](adr/0192-quantity-references.md) at `c2a77d3`
added no Python. Recount 3.968 s, runtime 205 / 65,404, research
577 / 87,139, tests 461 / 97,235, other 163 / 88,880 and exclusive
archive zero. Total 1,406 / 338,658. Rust 77 / 21,680 plus 41
test lines for the subsequent masked-corpus check. Build 8.563 s,
ordinary qualification 1.560 s, 217 Rust tests 10.965 s, all ten
enabled corpus tests 1.33 s including the control, five native
checks passed, 388 focused Python tests passed in 170.609 s.
Same support matrix. New numerical coverage 3/35, no numerical
regression on the previous 244 turns. No full-gate credit.


The [adapter migration](adr/0193-session-adapters.md) at `8b7e589`
reduced Python runtime by 19 lines, added seven transport test
lines and reduced the total by twelve. Census 3.687 s. Runtime
205 / 65,385, other research 577 / 87,139, tests 461 / 97,242,
tooling 163 / 88,880, archive-only zero. Total 1,406 / 338,646,
still up 718 from `51175a9`. Rust 78 / 21,909. Static CLI reach
152 / 28,976, HTTP 63 / 40,776, evaluation 402 / 66,446.
All 325 direct decisions preserved. Rendered costs were similar
and peak working set increased about 2 MB. The prompt and HTTP
still require Python. Keep the seven added lines in the independent
transport double until the HTTP host moves. No automatic retirement.


[Owner claims](adr/0194-owner-claims.md) at `5f5d180` added
three Python lines in the offline lexical projection. This stays
in the measured runtime import set until a native archive tool
can reproduce all five lexical domains and inflections. Runtime
205 / 65,388, research 577 / 87,139, tests 461 / 97,242, other
163 / 88,880, exclusive archive zero, total 1,406 / 338,649.
Rust 79 / 22,851. Census 4.183 s. CLI reach 152 / 28,979,
HTTP 63 / 40,779, evaluation 402 / 66,446. Release-mode build
10.145 s, ordinary approval 1.851 s, five native approvals,
217 ordinary Rust tests in 11.759 s, 13 enabled data tests in
1.52 s and 388 targeted Python tests in 205.264 s. Same hosts
and rollback path. No release-gate credit.

[Named sources](adr/0195-reporters.md) at `46b0829` followed by
`ceb2493` moved Rust from 79 / 23,418 to 79 / 23,449. Python
counts and static reach are unchanged from the owner-claim cut,
up three lines since `5ea8a4b` and 721 since `51175a9`. Same
support matrix and lexical builder retirement target. No
capability or checkpoint retired. Both cuts passed five native
qualifications in addition to ordinary session approval.

| Cut | Release build | Ordinary approval | 219 Rust tests | 14 enabled data tests | 388 focused Python tests |
|---|---:|---:|---:|---:|---:|
| `46b0829` | 11.026 s | 1.702 s | 11.303 s | 1.46 s | 209.953 s |
| `ceb2493` | 11.191 s | 1.581 s | 11.092 s | 2.14 s | 242.207 s |

On the same 560 prior turns the warm prompt bridge slowed from
63.981 to 80.024 ms per pass. Peak working set rose from
54,398,976 to 57,778,176 bytes. Import and approval went from
520.480 to 532.797 ms. Compare `5ea8a4b` with `ceb2493` in
the same alternating order and twelve passes per process as
[the adapter study](adr/0193-session-adapters.md). Keep this
cost distinct from the HTTP and full-process timings. The
narrow coverage improvement cost time and memory. No
release-gate credit.

[Written quantities](adr/0196-written-quantities.md) at `eadb553`
grew Rust to 80 / 24,125. Python 1,406 / 338,652, up three lines
from `d41c57b` and 724 from `51175a9`. Runtime 205 / 65,391,
research 577 / 87,139, tests 461 / 97,242, tooling 163 / 88,880,
exclusive archive zero. Static reach CLI 152 / 28,982, HTTP
63 / 40,782, evaluation 402 / 66,446. Recount 3.929 s.
The three lines reuse the trusted ZIP and JSON loader in the
offline lexical builder. Replace it once a Rust importer reproduces
the entire pinned projection and qualification failure behavior.
Same support matrix. Neither Python host nor any earlier checkpoint
was retired. All prior live numerical successes survived. The
new controls improve, both fresh sets have zero numerical hits.

Build 10.709 s, ordinary approval 1.777 s, five historical native
qualifications passed, 219 ordinary Rust tests in 11.461 s and
18 enabled data tests in 1.51 s. Python ran 385 tests in 226.365 s
with six skip reports including a class. Enabling the native
libraries and build flags ran all eight omitted test methods
in 5.612 s. The union of passing test IDs exactly matches the
previous 388. No full discovery or release-gate credit.

Repeat the 560-turn bridge experiment in A B B A A B order with
the two cuts above. Medians went from 84.810 to 68.438 ms and
peak bytes from 57,892,864 to 57,827,328. Import plus approval
742.496 to 420.244 ms. All six outputs had the same digest.
The three new process medians ranged from 67.753 to 88.937 ms,
overlapping the earlier 83.801 to 104.967 ms. Treat the change
as inconclusive for speed.

[Joint grounding](adr/0197-requested-head.md) at `ca67d52`
has 83 Rust files / 25,276 physical lines (+3 / +1,151).
Python 1,406 / 338,652, unchanged from `3efd1f5`. Runtime
205 / 65,391, research 577 / 87,139, tests 461 / 97,242,
tooling 163 / 88,880, exclusive archive zero. Static reach
CLI 152 / 28,982, HTTP 63 / 40,782, evaluation 402 / 66,446.
Recount 2.916 s. No progress on net removal. No retired
capability or change to the three historical service profiles.
The ordinary session adds 14 conditional answers in opened
dialogues. No gain on fresh ones. Python still hosts both
transports and the prompt fallback.

Build 8.055 s, ordinary qualification 1.164 s, 220 Rust tests
9.955 s, 20 additional enabled data cases 1.42 s. The offline
rebuild matched all 243 weights. Training from cached features
9.300 ms, shared EWT cue index 213.980 ms, four scoring passes
over cached dev vectors 315.4 µs. Five historical approvals
passed. All 388 focused Python tests with native switches
enabled ran in 140.682 s. No full-suite or release credit.

Same alternating 560-turn comparison, three processes per
revision, twelve repetitions per process. Median bridge pass
66.453 → 69.650 ms, import and approval 373.960 → 418.412 ms,
peak bytes 57,700,352 → 60,370,944. The six outputs agreed.
Concurrent checks, small sample. The extra lexical index and
neural proposer incur cost. No observed speed improvement.


[Distributive evidence](adr/0198-rate-premises.md) at `f3ccdba`
has 84 Rust files / 26,067 physical lines (+1 / +791).
Python 1,406 / 338,665 (+13 lines). Runtime 205 / 65,404,
research 577 / 87,139, tests 461 / 97,242, tooling 163 /
88,880. Exclusive archive zero. Static reach CLI 152 /
28,995, HTTP 63 / 40,795, evaluation 402 / 66,446. Recount
2.915 s. The extra Python pins an installed checkpoint and
checks three qualification failure modes. Remove these checks
from the Python host when a Rust loader owns qualification
and negative probe parity. No net removal, no retirement.
The prompt and ordinary HTTP route gain conditional rate
application after an explicit request for the quantity.
No previously successful Rust answers lost. No change to
three historical service profiles. The prompt still uses
legacy responses on 80/148 turns, including every fresh turn.

Measured build 8.539 s, ordinary qualification 1.257 s,
221 Rust tests 4.843 s, 24 additional session tests 1.54 s,
three library data checks 0.56 s including exact rebuild and
29,461 edge comparisons. Five historical native approvals
and all 388 focused Python tests passed in the final run,
143.205 s for unittest. The first development run took
140.550 s for unittest before addressing the question bypass.
No full discovery or release credit.

Same alternating 560-turn measurement against `db9e860`.
Median bridge pass 65.703 → 66.108 ms, import and approval
407.984 → 517.756 ms, peak bytes 60,280,832 → 62,816,256.
Three processes per build, twelve repetitions each. Stable
within each cut, changed in one of the 560-turn histories.
About 110 ms added to setup on this host. No warm speed claim.


[Implicit units](adr/0199-singular-distribution.md) at
`132e834` and `6327882`. Rust 86 files, 27,019 then 27,308
physical lines. Python unchanged on both cuts at 1,406 files
and 338,665 lines. Runtime 205 / 65,404, research 577 /
87,139, tests 461 / 97,242, tooling 163 / 88,880, frozen
only zero. Static reach CLI 152 / 28,995, HTTP 63 / 40,795,
evaluation 402 / 66,446. Recounts 2.900 and 2.847 s. No
retirement or Python reduction. The Python hosts and prompt
fallback remain. The qualified prompt displayed 31/159
native replies on the second comparison. Fifteen conditional
answers including follow-ups on opened examples. No gains
on the fresh tenth. All three older service profiles retained.

First and amended offline release builds took 8.893 and
8.832 s, ordinary qualification 1.237 and 1.236 s. Both
passed 221 Rust tests in 5.199 and 4.861 s, 27 then 29
enabled session checks in 1.59 and 1.61 s, five enabled
library checks in 0.57 and 0.58 s. Five older approvals
each and 388 focused Python tests in 142.277 and 143.230 s
respectively. No full discovery or release credit.

Alternating 560-turn comparison against `0e691bd`,
three fresh processes per side, twelve passes per process.
Identical output digests. First bridge pass medians
67.610 → 73.873 ms, import and approval 520.177 → 525.329 ms,
peak bytes 62,771,200 → 63,406,080. Amended comparison
67.170 → 69.200 ms, 521.377 → 528.230 ms and
62,701,568 → 63,037,440 bytes. Concurrent checks. No speed
gain. Fresh tenth HTTP medians 1.050 / 0.979 ms, p95
25.776 / 16.311 ms, server boot 7.265 s, all deferrals.


[Cross-clause arguments](adr/0200-argument-links.md) at
`a4329a9` added three Rust files and 1,873 lines net, now
89 / 29,181. Python unchanged at 1,406 / 338,665. Runtime
205 / 65,404, research 577 / 87,139, tests 461 / 97,242,
tooling 163 / 88,880, exclusive archive zero. Static CLI
152 / 28,995, HTTP 63 / 40,795, evaluation 402 / 66,446.
Recount 2.934 s. No net reduction or retirement. Legacy
Python hosts both transports and still handled 51/113
prompt turns. The ordinary path adds conditional batch and
portion estimates. No fresh numerical gains. Three prior
service profiles retained.

Build 9.461 s, ordinary qualification 1.308 s, five older
approvals, 224 standard Rust tests, 32 enabled session
cases (1.90 s), seven additional data checks (1.17 s)
and 388 focused Python tests (146.551 s). The object
reader's training audit includes shared index 291.145 ms,
generating and encoding both sets 432.104 ms, fitting all
seeds 402.276 ms, four precomputed dev score passes 14.764 ms.
15,956 keys, 765,888 count bytes before keys and tree overhead.
No full release verification credit.

Alternating 560 turns, three new processes per cut and
twelve repetitions. Median bridge pass 69.064 → 76.480 ms,
import and approval 538.691 → 590.856 ms, peak working
bytes 63,270,912 → 66,142,208. Output stable within a cut.
One changed history. Concurrent checks. HTTP medians for the
25 opened answers were 1.405 / 1.414 ms. Fresh medians
0.997 / 1.043 ms, p95 17.366 / 16.408 ms, boot 7.344 s,
no fresh answers. No speed claim.


[Amounts from requests](adr/0201-request-amount.md) at
`5497678` and `110a85a`. Rust 89 / 29,622 then 89 / 29,686,
net +505 lines over ADR 0200. Python unchanged at 1,406 /
338,665. Runtime 205 / 65,404, research 577 / 87,139,
tests 461 / 97,242, tooling 163 / 88,880, exclusive archive
zero. Static prompt 152 / 28,995, HTTP 63 / 40,795, evaluation
402 / 66,446. Recounts 2.874 and 2.877 s. No retirement or
net Python reduction. Python still hosts both transports and
served 103 of 224 final prompt turns. All three earlier profiles
remain. No change to the frozen models. The new temporary input
and adjacent clarification support preserve all 25 opened
activity answers. Zero of 26 fresh targets.

First and final builds 9.452 / 9.453 s, ordinary qualification
1.279 / 1.310 s, five older approvals per cut, 224 Rust tests,
35 / 36 enabled session cases (1.93 / 2.03 s), seven additional
data checks (1.15 / 1.14 s) and 388 focused Python tests each
(144.728 / 145.355 s). No release discovery or review credit.

Alternating `98e7f89` and `110a85a` on 560 turns, three
processes per cut, twelve repetitions each. Median bridge pass
78.433 → 77.884 ms, import and qualification check 596.343 →
599.597 ms, peak working bytes 65,994,752 → 66,011,136.
Concurrent work. Six fingerprint changes only on this panel.
Fresh Chat Completions and Responses median 1.010 / 1.105 ms,
p95 24.343 / 23.889 ms, startup 7.499 s. Zero fresh answers,
so these do not measure successful reasoning latency. See
[individual split-turn answer times](../experiments/live_session/request_followup.json).

[Legacy openings](adr/0202-legacy-request.md) at `ee1c4d8`,
restored at `5013053`. Rust 89 / 29,932 (+246). Python 1,406 /
338,687 (+22). Runtime 205 / 65,426, research 577 / 87,139,
tests 461 / 97,242, tooling 163 / 88,880. Exclusive archive zero.
Static prompt 152 / 29,017, HTTP 63 / 40,811, evaluation 402 /
66,451. Recount 2.947 s. Withheld neural cut 89 / 29,973 Rust.
No retirement or net Python reduction. The +22 lines constrain
the existing fallback before mutation and validate its delivery
and receipt. Remove that bridge when native word problems and
edits cover the retained fractional and correction cases.
Python still serves 131/210 prompt deliveries in these sets.
The three historical HTTP profiles retain their semantics.

Each of three candidate cuts passed 224 standard Rust tests,
37 / 38 / 39 enabled session cases and seven other corpus
checks plus 388 focused Python tests in 142.841 / 146.490 /
145.103 s respectively. Layout build 9.36 s. Its restoration
matched all Python and Rust sources, rebuilt in 9.31 s,
requalified all six routes and passed the 38 cases again.
The 1,456-turn warm check took 33.784 s including startup.
No release discovery or review credit.

Alternating `64133c9` and restored layout, three processes
per cut, twelve repeats each. Median 560-turn bridge pass
74.923 → 76.180 ms, startup check 585.306 → 589.597 ms,
peak working bytes 66,256,896 → 65,871,872. Comparing prior
and neural separately gave 77.691 → 79.451 ms. Concurrent
activity, no speed claim. Fresh Chat Completions and Responses
medians 1.353 and 1.096 ms, p95 24.642 and 15.601 ms.
Server boot 7.040 s. All 26 fresh responses were deferrals.

[Distributed events](adr/0203-distributed-events.md) at
`757914b`. Rust 90 / 31,199 (+1,267 including tests since
`1a4232b`). Python unchanged 1,406 / 338,687. Runtime 205 /
65,426, research 577 / 87,139, tests 461 / 97,242, tooling
163 / 88,880. Exclusive archive zero. Static prompt 152 /
29,017, HTTP 63 / 40,811, evaluation 402 / 66,451. Recount
3.035 s. No net Python reduction or retirement. The lexical
builder now projects adverbs too. Keep it until a Rust build
reproduces the projection and both verification receipts.
The fallback still handles 178/378 prompt turns on nine panels.
All historical profiles remain available.

Build 9.78 s, ordinary qualification 1.315 s. Standard Rust 224
in 5.025 s with warm artifacts, 44 further session cases in
2.61 s and eight pinned corpus checks in 1.30 s. All six
qualifications and 388 focused Python tests across 42 modules
in 149.275 s for the tests. The intermediate `8f52894` Python
run had six skips with optional native tests disabled. Those
were enabled on both the initial freeze and final cut.
The warm 1,456 turns took 32.752 s including startup.
Neither release discovery nor isolated release reviews ran.

Alternating prior and final in three processes each, median of
12 repeats per process on 560 turns, then median across processes.
Native bridge pass 79.611 → 80.396 ms, setup 602.518 → 606.010 ms,
peak working bytes 65,945,600 → 67,567,616. Same reply digest,
concurrent activity. No speed gain established. Among 39 actual
placement answers, median / p95 round trips 1.560 / 21.304 ms
for Chat Completions, 1.443 / 20.480 ms for Responses. Boot
7.602 s. All 33 fresh HTTP turns deferred. Their fast timings
say nothing about the cost of a successful answer.

[Counted groups](adr/0204-counted-groups.md) at `9808ddd`.
Rust 90 / 31,807 (+608 including tests). Python unchanged
1,406 / 338,687. Runtime 205 / 65,426, research 577 / 87,139,
tests 461 / 97,242, tooling 163 / 88,880, exclusive archive
zero. Static prompt 152 / 29,017, HTTP 63 / 40,811, evaluation
402 / 66,451. Inventory 3.510 s. No net Python reduction or
retirement. Keep the Python projection builder until a native
one reproduces the v6 bytes and both qualification checks.
The three historical profiles remain. The prompt fallback still
delivers 244/583 turns across 14 panels, including all 46 fresh.

Build 10.16 s, ordinary qualification 1.37 s, standard Rust
224 in 4.95 s on warm artifacts, 49 additional session tests
in 2.73 s and nine more pinned corpus checks in 1.27 s.
All six qualifications. The focused Python run passed 388
tests across 42 modules with native checks enabled in 163.211 s.
The pilot is excluded. A concurrent link failed on an in-use
DLL and a validation diagnostic control failed when the scripts
snapshot changed during testing. The changed snapshot induces
cold fallback in the instrumented test. Rebuilt after the pilot
exited and reran the whole focused group on the frozen sources.
No gate substitution, full discovery or release reviews.

All 13 semantic hashes on 1,456 warm turns retained in 41.138 s
including startup. Alternating prior and candidate processes,
three each and 12 repeats each on the same 560 turns. Median
bridge pass 100.565 → 102.102 ms. Setup 733.288 → 720.452 ms.
Peak working bytes 67,534,848 → 68,374,528. Same replies.
Concurrent workloads. No speed advantage established. For the
34 answer turns of `counted`, median / p95 round trip 1.813 /
24.438 ms for Chat Completions and 1.656 / 24.032 ms for
Responses, boot 8.405 s. Fresh deferrals cost 1.538 / 23.544
and 1.380 / 22.484 ms respectively, boot 8.683 s.

[Counted subjects](adr/0205-counted-arguments.md) at `4b4ba00`.
Rust 92 / 32,649 (+842 physical lines including checks).
Python unchanged at 1,406 / 338,687. Active runtime 205 /
65,426, research 577 / 87,139, tests 461 / 97,242, other
163 / 88,880, exclusively archived zero. Static prompt
152 / 29,017, HTTP 63 / 40,811, evaluation 402 / 66,451.
Census 3.76 s. No net reduction. Keep the projection builder
until the Rust replacement reproduces all lexical channels
and qualification. No retirement. Historical profiles remain.
The qualified reader delivered 452/764 prompt turns, all
254 Rust numerical replies, no fresh numbers. Legacy lost
the bead, button and ferry hits. See the paired record.

Build 10.35 s, ordinary qualification 1.36 s, all six native
qualifications successful. Standard Rust 224 in 4.90 s on
warm artifacts, 53 additional session checks in 2.97 s and
10 additional library checks in 1.26 s excluding compilation.
Focused Python 388 across 42 modules with native checks
enabled in 165.479 s. Warm replay 1,456 turns in 40.76 s
including boot after explicitly accounting for the newly
recognized 56 pears. Full discovery and release reviews
remain separate. No release credit.

Three processes per cut, alternating order, 12 repeats per
process on 560 turns. Median bridge pass 101.813 → 104.841
ms. Setup 766.163 → 738.736 ms. Peak working bytes 68,067,328
→ 69,128,192. Changed replies, concurrent work, no speed claim.
On the 42 governor answers HTTP p50 / p95 in milliseconds
were 1.838 / 25.625 for Chat Completions and 2.177 / 25.312
for Responses. Boot 8.195 s. On the 38 fresh turns, 1.430 /
25.517 and 1.395 / 23.887, boot 8.860 s. Median fresh
cold process 709 ms direct and 970 ms for the prompt.

[Action complements](adr/0206-complement-evidence.md) at
`940cee6` then `0a901ab`. Rust 94 / 33,250 then 94 / 33,369.
Python 1,406 / 338,700 (+13 lines). Runtime 205 / 65,439,
research 577 / 87,139, tests 461 / 97,242, other 163 /
88,880. Exclusive archive zero. Static prompt 152 / 29,030,
HTTP 63 / 40,824, evaluation 402 / 66,451. Census 3.57 and
3.97 s. The added Python exports raw frame and taxonomy
channels in the existing offline ZIP and JSON reader.
The native session makes all role decisions. Retire this
builder once native import can reproduce the v7 pin and
v6 subset and pass clean qualification and rollback. No
net Python reduction or retirement. All three historical
profiles retained and transports still Python. 518 of 920
turns served by Rust at the prompt, 292 numbers, no new
blind answers. No restoration of the three prior legacy hits.

| Check | First freeze | Repair |
|---|---:|---:|
| Incremental release-mode build | 10.69 s | 10.87 s |
| Ordinary qualification | 1.41 s | 1.37 s |
| 228 standard Rust tests | 4.98 s | 4.87 s |
| Pinned session tests | 57 in 2.98 s | 58 in 3.02 s |
| Additional corpus tests | 11 in 1.31 s | 11 in 1.31 s |
| 388 native-enabled Python tests in 42 modules | 166.56 s | 163.51 s |
| Warm replay of 1,456 turns including startup | 40.93 s | 41.13 s |

All six qualifications passed for each. Pinned test times
exclude compilation. Parallel workloads, no release evidence
substitution. On the repair comparison, three processes each
alternated against `bd3d345`, 12 repeats on 560 unchanged
turns per process. Median bridge time 115.87 → 122.21 ms.
Setup 774.01 → 807.11 ms. Peak working bytes 69,210,112 →
73,261,056. On 32 contents answers HTTP p50 / p95 round trips
in ms were 1.83 / 25.04 for Chat Completions and 1.98 / 19.86
for Responses. Boot 8.74 s. Median cold prompt process 955 ms
on contents, 2,771 ms on the entirely deferred eighteenth.
No speed advantage established.

[Partial bindings](adr/0207-partial-bindings.md) at `38b853d`.
Rust 95 files / 34,528 physical lines (+1,159 including tests).
Python unchanged at 1,406 / 338,700. Runtime 205 / 65,439,
research 577 / 87,139, tests 461 / 97,242, other 163 / 88,880,
exclusive archive zero. Static CLI 152 / 29,030, HTTP 63 /
40,824, evaluation 402 / 66,451. Census 3.56 s. No retirement
or net Python reduction. Ordinary prompt 524/920 native,
both ordinary HTTP endpoints 920/920 native including deferrals.
Three historical profiles still present. Python hosts both
transports. Public, scripted and corrected-request evidence
unchanged. No new checkpoint.

On this machine the incremental optimized build took 11.06 s.
Six qualifications together took 13.32 s. Passed 229 standard
Rust tests, 60 pinned sessions (3.25 s) and 12 extra data tests
(1.37 s). A first Python pass lacked native test environment
variables, 385 tests with six skips. Repeated all 42 modules
with both build switches and both test DLL paths set. 388
passed in 145.61 s. The warm 2,376-turn comparison took 81.79 s
including boot. These are focused, concurrent checks only.

Three processes per build, 12 repeats of 560 turns per process.
Median bridge batch 113.51 → 129.73 ms. Setup 768.56 → 801.72
ms. Median peak working bytes 73,592,832 → 73,564,160. Output
now includes additional evidence. No cost advantage established.
The open location panel's 11 numerical replies took p50 / p95
12.35 / 25.44 ms on Chat Completions and 15.62 / 27.66 ms
on Responses. Median cold process 634 ms direct, 1,703 ms
at the prompt. Preserve the v7 qualification and rollback to
`711f363`. No release gate credit.

[Scoped observations](adr/0208-scoped-observations.md) at `27883c9`.
The 0.52 s Git blob census returned 96 Rust files / 35,509
lines (+981). All 1,406 Python paths and blob IDs identical
to `bcd430c`. Retain the same 338,700 lines by role above.
No net Python reduction, archive or retirement. Python still
hosts the transports. Of 2,376 overlapping earlier turns,
1,452 were served in Rust at the prompt (was 1,437). Those
15 changes include 13 later refusals. No new number there.
The six additional panels reached 138 of 369 at the prompt
and all 369 on both HTTP endpoints including deferrals.
Direct and both HTTP results agreed on 2,745 turns each,
including evidence, state, status 200 and empty receipts.
Neither this count nor fallback agreement measures correctness.

The focused pass covered 229 standard Rust, 65 pinned sessions
(3.54 s) and 12 pinned data checks (1.28 s). The final filtered
compile took 12.96 s, then the incremental build 1.05 s.
All six native qualifications passed. All 388 native-enabled
Python checks across 42 modules passed in 161.08 s during
concurrent replay. The warm 2,376-turn comparison took 84.33 s.
On the paired 560-turn bridge workload with three processes
and twelve repeats each, median setup 647.04 → 634.19 ms,
batch 100.70 → 100.33 ms and peak bytes 73,728,000 → 73,523,200.
No demonstrated speed advantage. The 18 open scoped numerical
replies took p50/p95 1.64/26.88 ms on Chat Completions and
1.86/21.25 ms on Responses. Median cold process 713 ms direct,
1,022 ms prompt. Roll back to `bcd430c` with its v7 resources
and requalify. No model change or release gate credit.


[Joint bindings](adr/0209-learned-bindings.md) and
[exact expressions](adr/0210-ordinary-expressions.md) at `55d14c3`.
Git blob and import census 2.94 s. Rust 102 files / 37,566
lines (+2,057 including two three-seed weight arrays and tests).
Python 1,406 / 338,822 (+122). Runtime 205 / 65,448, research
577 / 87,252, tests 461 / 97,242, other 163 / 88,880, exclusive
archive zero. Static CLI 152 / 29,039, HTTP 63 / 40,825, evaluation
402 / 66,451. No Python removal. Nine additional runtime lines
bridge the frozen prompt's recall and interruption and guard its
qualification. Retire them with the Python fallback after replacing
its state and retaining its unique replies. The other 113 extend
the independent live verifier over the current Python hosts. Move
transport execution into Rust when those hosts can be replaced,
retaining a separately implemented grader. No module retired.

2,376 warm turns in 76.41 s. Prompt native coverage 1,452 → 1,477.
Kept all 516 earlier Rust answers. Three new answer events include
a calculation, its explanation and one previously missed drum
quantity. Two acknowledgments changed on `simple`. Of 24 prompt
text changes on `retained`, 19 changed refusal wording only,
four are acknowledgments and one is the recovered answer.
The eight additional panels cover 489 turns in 146 histories.
Native prompt 183, other 306. Both HTTP routes agree with Rust
including deferrals across all 2,865 turns. Cold panel timing
comes from the first cut. Repeated the entire 489 after restoring
the seal with identical prompt text, Rust replies and HTTP results
including state and evidence. The 16 open control answers took
p50/p95 1.28/25.68 ms on Chat Completions and 1.66/18.14 on
Responses. Median process 641 ms direct and 831 ms prompt.
The paired 560-turn bridge replay with three processes and twelve
repeats each had median startup 642.53 → 637.86 ms, batch
107.69 → 124.73 ms and peak working bytes 73,560,064 → 73,703,424.
Output differs. No speed win.

Build 11.55 s. Six native qualifications passed. 232 standard
Rust, 70 pinned session (3.74 s) and 13 pinned data (1.99 s)
passed. 388 native-enabled Python checks across 42 modules passed
in 144.62 s after restoring the frozen source. Costs overlap.
The 31.11 s public regression measures a useful product gate
independently of the full release gate. No tag or gate credit.


[Conditioning on each cardinal](adr/0211-anchored-arguments.md)
at `e74cb3b`. Git blob census 0.50 s. Rust 105 / 38,724 physical
lines (+1,158 including 358 generated weights). Every Python blob
and path matches `0676092`. Runtime 205 / 65,448, research
577 / 87,252, tests 461 / 97,242, other 163 / 88,880, exclusive
archive zero. Total 1,406 / 338,822. Static CLI 152 / 29,039,
HTTP 63 / 40,825 and evaluation 402 / 66,451 unchanged. No Python
reduction or retirement. Rust training, inference, paired readings
and clarification use the same core. Python still hosts chat,
fallback, transport and independent grading.

The 2,376 warm turns took 70.94 s. All 519 previous Rust answers
and all prompt texts and routes held. 77 deferrals gained partial
evidence, preserving state. Native 1,477. The ten overlapping cold
panels cover 194 histories and 647 turns, 248 native prompt and
399 fallback. Rust and both real HTTP paths agree on all 3,023
turns including state and evidence. No writes. On the 24 open
control answers, p50/p95 1.80/15.57 ms Chat Completions and
2.06/21.53 ms Responses. Median cold process 699 ms direct, 940 ms
prompt. The 560-turn bridge comparison used three processes per
build and twelve repeats per process. Median startup 624.49 →
638.10 ms, batch 120.98 → 125.51 ms, peak working bytes 73,555,968
→ 73,879,552. Output evidence differs. No measured speed win.

Public regression 35.02 s. Same per-row replies and grades across
1,750 prompts, 500 formal right in Rust on all four surfaces.
Zero Rust language answers, fallback 7 correct and 24 incorrect.
Language evidence digests changed. The 2,054 prompt records and
318-vote correction digest held. Build 11.72 s. Six qualifications
13.70 s. 232 standard Rust tests, 72 pinned session in 3.78 s,
14 pinned library in 1.93 s and 388 native-enabled Python across
42 modules in 155.48 s passed. Costs overlap. No full gate or tag.


[Rechecking a disputed role](adr/0212-evidence-recheck.md),
`62abda0`. Census 0.47 s. Rust 108 files / 39,591 physical lines
(+3 / +867). Python blob IDs and paths match `9f32a8a`. Runtime
205 / 65,448, research 577 / 87,252, tests 461 / 97,242, other
163 / 88,880, exclusive archive zero. Total 1,406 / 338,822.
Static reach unchanged at CLI 152 / 29,039, HTTP 63 / 40,825
and evaluation 402 / 66,451. No Python removal. Python still
hosts the prompt and HTTP, fallback and independent evaluation.
The Rust session owns the new checks and conditional conclusions.

Warm replay 69.15 s. 519 prior answers identical including state
and proof. One other Rust reply changed in 2,376 turns. A report
of rolls and loose tokens in two cases now reaches observation.
That prompt history switches from legacy to native for nine turns
including eight deferrals. No answer gained there. 1,486 native.
Cold runs across 247 histories, 825 turns, 298 native prompt and
527 fallback. Both ordinary HTTP paths match direct Rust text,
state and evidence on all 3,201 warm and cold turns. Overlapping
panels, no writes. Median of the 13 panel medians for cold
process time 673 ms direct and 881 ms CLI. On 11 focused answers
p50/p95 1.50/26.07 ms Chat Completions and 2.71/28.75 ms
Responses. Concurrent processes, small sample. No fresh numerical
answer timing available. Three alternating processes each, twelve
passes each on 560 matched turns with identical outputs, median
setup 633.19 → 643.06 ms, pass 124.49 → 125.08 ms, peak working
bytes 73,723,904 → 74,465,280. No measured speed win.

Public replay 33.79 s, all 1,750 per-row grades and text digests
held. Rust reached 500/500 formal and deferred on all 1,250
language items. CLI fallback seven correct and 24 wrong. The
2,054 prompt records and 318-vote correction digest held.
Build 12.56 s. Six qualifications 14.96 s. 232 standard Rust
checks, 74 pinned dialogues in 4.04 s and 14 pinned data checks
in 1.97 s passed. 388 native-enabled Python tests across 42
modules in 154.77 s passed. Costs overlap. No full gate or tag.


[Group questions](adr/0213-group-questions.md), `556ca60`.
Census 0.47 s. Rust 111 files / 40,873 physical lines (+3 /
+1,282). Identical Python paths and blobs to `dd4a2fe`. Total
1,406 / 338,822. Runtime 205 / 65,448, research 577 / 87,252,
tests 461 / 97,242, other 163 / 88,880, exclusive archive zero.
Static reach CLI 152 / 29,039, HTTP 63 / 40,825 and evaluation
402 / 66,451. No Python removal. Python still hosts the prompt,
HTTP, fallback and independent evaluation. New reasoning and
tests in Rust. No training or weights change.

Warm replay 70.94 s, 2,376 turns, 1,486 native prompt turns.
519 identical answers including proof. One different Rust
packet, two conflicting counts now acknowledged separately
instead of asking about a rate. Cold replay across 16 overlapping
panels and 1,045 turns, 378 native prompt and 667 fallback.
Direct Rust and both ordinary HTTP paths agreed on text,
evidence and state on all 3,421 turns. No reported writes.
Median of cold panel medians 688.67 ms direct and 916.31 ms CLI.
On 25 focused numerical answers p50/p95 1.34/26.03 ms Chat
Completions and 2.25/18.16 ms Responses. No numerical latency
sample on the fresh panel. Concurrent tests. Three alternating
processes per cut, twelve repeats of 560 identical bridge
replies per process. Median setup 709.28 → 710.88 ms, pass
138.89 → 140.55 ms, peak working bytes 74,530,816 → 74,629,120.
No measured speed gain.

Public live replay 34.09 s plus 5.73 s prompt tracing. Identical
grades, text and evidence digests on 1,750 rows. 500 formal right,
1,250 Rust language deferrals. CLI fallback seven right, 24 wrong.
The 2,054 prompt records and 318-vote correction digest held.
Build 12.73 s, six qualifications 14.79 s. 234 ordinary Rust,
77 pinned session (4.11 s), 14 pinned data (2.01 s) and 388
native-enabled Python checks across 42 modules (157.43 s wall)
passed. Costs overlap. These are development checks. No full
release suite, change to the release gate or tag.

## What the live session can reach

At `0208916`, 14 Rust modules export an experiment's reader that no
live path calls: address, binding, choice, inventory, observation,
participant, plans, portion, quantity, ratio, role, role features,
stance and turn. Only Python calls them. They score inputs that
Python prepares, with weights that Python loads. The live session
uses its own small readers, trained on the treebank.

[Totals](adr/0215-checked-totals.md) added one Python file, an
interface test. Retire it when Rust hosts the HTTP endpoints. No
Python path was retired.
