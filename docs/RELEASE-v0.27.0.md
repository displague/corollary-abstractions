# v0.27.0 — What should a conversation remember?

[Previous release](RELEASE-v0.26.0.md) · [Closed plan](ROADMAP-v0.27.md) ·
[Audit](TRIAGE-v0.27.md) · [Next roadmap](ROADMAP-v0.28.md) ·
[Discoveries](DISCOVERIES.md) · [Essay](blog/the-cat-on-the-sofa.md)

## A claim can change when the cat comes first

**Before** — Two readers could agree on a wrong calculation plan.
The old interface asked for a multiplier when someone described
how far they could run.

**Now** — One local session can distinguish a reported daily rate
from a hypothetical change and answer a follow-up after a detour.
In a separate test of what deserves a place in memory, moving an
unrelated sentence about a cat made an experimental reader store
Nora's claim as an established fact. We kept that reader out of
ordinary chat.

**Demonstrate** — Run `python chat.py` in a fresh checkout. Try
“I'm a distance runner that can run 20 miles per day.” Follow it
with “I've been running for 3 days, how far have I travelled?”
The answer of 60 miles depends on keeping that pace. Try 13
instead of 20 in another session. See the [trip and detour](CHAT-RESULTS.md)
and the [two orders of Nora's report](adr/0073-qualifier-order.md).

| Independent test | Earlier frozen reader | Whole message | With sentence boundaries |
|---|---:|---:|---:|
| Paired conversations, 96 pairs | 0 | 63 | 64 |
| New pairs with sentence lengths fixed, 96 pairs | 0 | 23 | 34 |
| Unsupported saves on the second test, 120 controls | 0 | 65 | 41 |

The first two rows require a direct statement and a qualified
alternative to produce the right interpretation, memory and
answers in separate sessions. The last row includes extra name
swaps. The frozen reader also missed every direct branch there.
On the first test, someone who sees both alternatives can choose
the shorter measurement sentence in 94 pairs. Chat sees one.
On the second test, exchanging the sentences changed 35 outcomes
for the boundary reader. Only 16 pairs passed both orders. This
additional comparison reused the second test.

## What shipped

### One place to try a conversation

**Before** — The scaling session handled 20 formulas. A reader
for scaling could not retrieve a recipe from a file.

**Now** — The root chat can use a local notebook. The file
provides the relationship and code calculates the quantity.
The more cautious candidate cut unsupported calculations from
5 to 1 of 20 but finished 10 dialogues of 16 where the earlier
reader finished 11. The earlier reader remains active. Open
conversation with a local generator is optional and unverified.
Free conversation remains unreliable.

**Demonstrate** — Install the conversation archive and run
`python chat.py --facts examples/rates.json`. Ask how many
eggs for 64 cookies, then what happens with six eggs. Expect
16 eggs and 24 cookies. See the [source comparison](DESIGN-source-rates.md)
and [offline limits](CHAT-RESULTS.md).

### Teach a word and check who said it

**Before** — The earlier calculation binder had no way to
learn a category or reporting verb from a user.

**Now** — Experimental options let a person teach a term, give
a condition for a label and supply counts out of order. The
claim reader recovered all twelve earlier missed rules.
Across 36 fresh scripts, completions fell from 12 to 10 while
unwanted changes on 72 alternatives fell from 19 to one.
The [word lessons](DESIGN-external-verbs.md) learned only
eight of 24 unquoted definitions. Earlier successes can
disappear when a reader changes.

**Demonstrate** — After the [local setup](CHECKPOINTS-v0.27.0.md),
run `python chat.py --concepts --compare` for the glippet
example in the [README](../README.md). One of three qualifies
and seven spaces remain. Use `python chat.py --lessons` to
teach “Brels means thinks.” See whether Zara's uncertain report
leaves Milo's five eggs intact. A [replacement test](../experiments/reader_registry.py)
checks proposals for compatibility, regressions and cost in
one process. Research checkpoints remain individually selectable
in their experiments.

### Learning from another representation

**Before** — The A29/A30 inputs collapsed two distinct
referents. A model receiving identical inputs could not
recover the intended difference.

**Now** — Local addresses distinguish those examples. Seven
definite scanner misses remain. In a separate six-seed
experiment, paired observations of the same simulated events
reduced the sensor label budget for 80% in every seed from
128 to zero. Text needed 32 either way. A rule given the
reliabilities has 86.7355% expected accuracy with zero labels.

**Demonstrate** — Inspect the [identity audit](VISIBILITY-AUDIT.md)
and [transfer table](TRANSFER-RESULTS.md). The result earns no
claim of general language transfer or superiority over that rule.

### Verification cost

**Before** — The previous passing discovery took 22,109.265
seconds. One staging test spent roughly 182 seconds loading
matcher reports and about three milliseconds writing the change.

**Now** — An exact lookup passed all 45 analogy tests. Rendering
each relationship once preserved the winning result on 12,777
trees. The measured search fell from 80.70 to 49.50 seconds
in separate runs. A quick comparison covering 66 previous
tests still omits 3,256. The full gate remains in force.

**Demonstrate** — Read the [writer profile](WRITER-PROFILE.md),
[analogy comparison](ANALOGY-COST.md) and [renderer audit](SHAPE-PROBE.md).
These component timings do not establish a 15-minute release.

## Decisions and limits

* The [two-release audit](TRIAGE-v0.27.md) records the product
  surfaces, failed replacements, unstarted work and prior
  commitments. The development backlog entry for A29/A30 is
  closed here. Further reference and scanner errors stay open.
* Two [discoveries](DISCOVERIES.md) guide the next comparison.
  “An uncertain detail can obscure a definite answer” and
  “Equal word counts can hide a length cue.” A third lesson
  from [separate updates](DESIGN-stance-transfer.md) is that
  retaining 103 earlier completions can coexist with zero
  new direct pairs.
* The corrected-request construction and reporter remain
  unstarted. Timer examples do not establish what a late
  receipt proves. Keep that experiment separate. Plain notes,
  live web retrieval, human wording trials and general-purpose
  chat remain open.

## Reproduce

Use a fresh checkout of this tag. The default trip works without
installing learned readers. Install the indicated checkpoints
and local dependencies before repeating the scored experiments.

```powershell
python chat.py
python -m unittest tests.test_reader_registry tests.test_qualifier_order
python -m unittest discover -s tests -v
```

The complete run expects Git history and the local environment
described in the [README](../README.md). Some checks need
separately acquired archives. The [checkpoint guide](CHECKPOINTS-v0.27.0.md)
lists narrower replays.

## Full verification

The [complete run](../reports/test_gate_v027/runs.md) at
`c6c4e21` finished with 4,109 passes, five skips and no
failures or errors in 11,322.094 seconds. Launch through exit
took 3 hours 9 minutes 4 seconds. The skipped checks covered
an absent extraction archive, a costly decomposition setting,
a missing tracer build and two opt-in historical sweeps.
The release adds documentation and evidence to that tested
revision. Subsequent language experiments are outside this tag.

The previous discovery took 22,109.265 seconds. Both runs
included full WRITE staging. Workload, machine activity and
test counts differed, so this comparison cannot isolate the
effect of any single optimization. The target of a 5–15 minute
release remains open.

## Ledger verification

All seven commands passed on the frozen code at `c6c4e21`.
Elapsed seconds include process startup and concurrent work.
No generated file changed in Git.

| Command under `scripts/` | Seconds | Observation |
|---|---:|---|
| `check_regeneration.py` | 8.536 | 25 seeds reproduced their outputs |
| `check_report_regeneration.py` | 202.496 | Three clean reports and the declared historical decomposition snapshot |
| `validate_nodes.py` | 4.199 | 12,777 statements across 27 corpora |
| `match_signatures.py --write-report reports/signature_matches.json` | 56.910 | 975 typed twin groups and zero ladder violations |
| `specialize.py --write-report reports/specializations.json` | 88.567 | 713 edges including 624 across disciplines |
| `measure_compression.py --write-report reports/compression.json` | 57.875 | Zero parse problems skipped |
| `ingest_wold.py reach` | 1.807 | Pinned WordNet, 1,395 of 1,460 mapped across sources |

## Checkpoints

The [download and replay guide](CHECKPOINTS-v0.27.0.md) lists
the SHA-256 hashes, per-study commands and local dependencies.
Four archives contain 1,452 checkpoint files. Many are controls
or independent exports from one fit. Keep their relative paths.

| Asset | What changed and how to check it |
|---|---|
| `corollary-v0.27.0-conversation.zip` (48) | A file of rates now supports follow-ups. Try `python chat.py --facts examples/rates.json`. The stricter reader cut unsupported calculations from 5/20 to 1/20 and lost a complete dialogue. The archive also covers references, edits, operands and revisions. |
| `corollary-v0.27.0-transfer.zip` (1,248) | Aligned reports beat shuffled reports in both directions with zero labeled target rows. Run `python experiments/transfer_check.py experiments/results/transfer-v2` and repeat with `--repeat experiments/results/transfer-repeat`. |
| `corollary-v0.27.0-roles.zip` (129) | Check `python chat.py --lessons` after the local setup. A newly taught reporting verb can preserve Milo's five eggs across a conflicting claim. The panel learned only 8/24 unquoted definitions. Includes earlier readers and controls. |
| `corollary-v0.27.0-adapters.zip` (27) | With local dependencies installed, `python experiments/qualifier_order.py --check` shows 34/96 complete pairs falling to 16/96 when required in both sentence orders. These remain experimental. |

The [nine previous files](CHECKPOINTS-v0.26.0.md) match the
v0.26.0 downloads byte for byte. Reuse them for those readers.
We kept 24 files local pending review of redistribution for the
[COCA sample](https://www.corpusdata.org/formats.asp) and its
derived vocabulary. No external training corpus is in the archives.
