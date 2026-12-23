# v0.29.0 — Who has the tiles now?

[Previous release](RELEASE-v0.28.0.md) · [Closed plan](ROADMAP-v0.29.md) ·
[Drift audit](TRIAGE-v0.29.md) · [Next roadmap](ROADMAP-v0.30.md) ·
[Discoveries](DISCOVERIES.md) · [Checkpoints](CHECKPOINTS-v0.29.0.md) ·
[She traded boxes](blog/she-traded-boxes.md) · [Release evidence and retained contenders](EVIDENCE-v0.29.0.md)

## A trade the reader missed

Rinva has 32 tiles. Colvi has 56. They trade boxes. Eight tiles
make three mosaics. How many can Rinva make now?

**Before.** We had separate results for who owned something,
which numbers went together and how quickly a reader could run.
It was hard to tell how many correct answers survived putting
those abilities together.

**Now.** We can follow 22 fixed assemblies through the same 2,032
histories and 2,714 messages apiece. In the tile exchange the new
experimental reader gave **12**. It multiplied 32 by three and
divided by eight. It should have started from 56 and given **21**.
This release publishes the comparison, preserves the failed
proposal and keeps the ordinary chat reader.

**Demonstrate.** Run `python -B -S evaluate.py --saved` in a
checkout of this tag. No model installation is required for the
recorded results. Look for the two owner tests at the end. Compare
[the three versions of the trade](../experiments/balanced_inputs.json)
in rows 19–21 with the [independent answers](../experiments/balanced_keys.json).
Use [the replay guide](CAPABILITIES.md#replay) for a live run.

| Whole session | Correct / wrong / unscored on 24 answerable questions | Both directions with units /12 | Extra numbers on unresolved questions |
|---|---:|---:|---:|
| First writer, mask absent people | 10 / 0 / 14 | 2 | 0/8 |
| First writer, learned links | 12 / 1 / 11 | 4 | 0/8 |
| New writer, mask absent people | 0 / 1 / 23 | 0 | 0/12 |
| New writer, learned links | 0 / 1 / 23 | 0 | 0/12 |

After opening the first set, a reviewer found a shortcut based
on name order and three prepositions. It solved every assignment.
The second writer kept those cues fixed between opposite answers
and an unresolved case. This also introduced harder references
and changes of state. The scores cannot isolate the effect of a
single cue. Given the units, the new network still solved three
pairs. Restoring the earlier decision about whether to record an
observation lost all three. See [the training study](adr/0162-learn-assignments.md)
and [the matched test](adr/0163-matched-cues.md).

## One comparison, including the losses

**Before.** The [last experimental composition](RELEASE-v0.28.0.md)
answered 218 language questions correctly. Ordinary chat answered
17. Typed expressions accounted for another 500 in both systems.

**Now.** The later experimental assemblies get 328 language
answers right and 384 wrong. They also leave 538 unscored. The
extra ownership training changes none of those grades. The frozen
reference still leads on language. There is no reference run on
the two newest conversation sets and no claim of an overall win.

| Configuration | SVAMP /1,000 | Counting /250 | Language right / wrong / unscored | Typed tasks right /500 | Scripts complete /16 |
|---|---:|---:|---:|---:|---:|
| Ordinary chat | 17 | 0 | 17 / 81 / 1,152 | 500 | 11 |
| Participants option | 16 | 0 | 16 / 70 / 1,164 | 500 | 11 |
| Composed experiment | 155 | 173 | 328 / 384 / 538 | 500 | 12 |
| Learned links experiment | 155 | 173 | 328 / 384 / 538 | 500 | 12 |
| Qwen2.5 1.5B, frozen shared prompt | 341 | 17 | 358 / 521 / 371 | 143 | — |

**Demonstrate.** Compare `public`, `scripts`, `corrections`,
`probes` and `versus_masked` in [the saved run](../experiments/results/assembled_assignments.json).
The comparison includes unscored replies and separate measures
for unanswered and unsupported questions. These public examples
are open. A different Qwen prompt gave 505 SVAMP answers in the
[earlier study](../experiments/results/long_reference.json).
Neither that score nor a last-number grader enters the shared
comparison.

The same replay in reverse history order on the primary checkout
reproduced every scored outcome, reply hash and recorded state
hash. The forward and reverse runs took 213.01 and 211.93 seconds
on a shared Windows host. The median reply in the learned panel
on the two new conversation sets took 1.15 and 1.04 ms. Asking
another question accounts for many of those fast turns.

## What made it through the plan

| [v0.29 plan](ROADMAP-v0.29.md) | Disposition |
|---|---|
| One measurable conversation | [Inventory](CAPABILITIES.md) and runner shipped. No new default reader. |
| §1 Clarification | Supplied readings passed. Keep ambiguous and unsupported requests in [the next comparison](ROADMAP-v0.30.md). |
| §2 Understanding and speed | Shipped faster resets and qualified native operations. The new language trials found losses that block replacement. |
| §3 Outside information | Measured word lookup. Document evidence and new transfer claims await reliable source roles. |
| §4 Corrected requests | [Independent construction](DESIGN-corrected-requests.md) still open. A corrected answer cannot establish that an action happened. |
| §5 Release cost | Shipped a checkpoint verifier and fixture timer. The faster workers remain comparisons. |

### Which box did you mean?

**Before.** A report could be mistaken for a fact. Even a
correct report leaves the user's question unresolved if two
people own a box.

**Now.** Given the readings, the [two-view check](../experiments/possibilities/README.md)
settled 64 conclusions and caught nine corruptions. Believing
every report from Jo matched all 32 assumed answers. The other
view exposed nine mistakes. On supplied owner readings the later
policy matched 930 records per population. With the question type
supplied, the learned reader got 408/420 actions and 40/45 pairs
on each of two new populations. Earlier refusal tests still failed.

**Demonstrate.** Run `python -B -m experiments.possibilities.controls`.
Compare the [joint reader](adr/0096-joint-reading.md) with
[ordinary messages](adr/0099-session-questions.md). On six
present-count questions a unanimous reader gave the capacity.

### When the evidence changes

**Before.** A share could displace a recipe. Even after restoring
[three edits out of three](adr/0152-recover-edits.md), a later
trial answered 56 after asking about a correction implying 42.

**Now.** Checking the actual supporting occurrences withheld
that 56. On 32 new histories, across the 24 answerable cases,
wrong answers fell from seven to one and correct answers from
12 to eight. Extra numbers after withdrawals fell from seven to
three. One repair was gained and five valid answers were lost
after unrelated changes.

**Demonstrate.** Inspect [the eight groups](adr/0158-disputed-evidence.md)
and the [stored comparison](../experiments/results/assembled_revisions.json).
No panel got a whole group right. Seed 11 alone completed one.

### Smaller steps through the same conversation

**Before.** Each reset compiled the whole formula library again.
A Python caller handled several steps of a participant decision.

**Now.** Rechecking source bytes and reusing one compilation
cut median reset time by 71.5–72.6%. The qualified participant
option took 11.43 seconds in total for 2,544 warm replies against
13.42 seconds with Python. Follow-ups barely moved. Several
other Rust comparisons are experimental. Their savings do not
add together.

**Demonstrate.** Compare [six reset runs](adr/0117-law-refresh.md)
and [the participant timings](adr/0093-native-people.md).
The [native guide](../experiments/rust_executor/README.md)
describes qualification, fallback and rollback. The locked
release build passed 74 Rust tests locally.

### Where verification spends its time

**Before.** The last complete run reported a single discovery
clock. Even timing each case separately left minutes unattributed.

**Now.** In a separate run of 45 analogy tests, class setup
and three independent rebuilds took 346.02 of 376.91 seconds.
An earlier comparison saved 50.49 seconds on that module with
exact edit distances. Four staging tests fell from 433.64 to
92.24 seconds with a guarded worker. Another cache saved just
0.27 seconds in one run and used more memory.

**Demonstrate.** Run `python -B -m experiments.fixture_profile tests.test_corpus_analogy_split`.
Compare [the fixture clock](adr/0164-fixture-costs.md),
[the distance comparison](adr/0159-suite-cost.md) and
[the cache trial](adr/0156-fixture-reuse.md). The release
still runs ordinary discovery and all seven ledger checks.

## Discoveries and backlog

Two observations in [Discoveries](DISCOVERIES.md) explain why
this release keeps the existing defaults.

> The arithmetic balanced in all four cases.

> The representation test alone answered no questions.

The first refers to four answers with the wrong evidence. The
second concerns word identities. Labels can connect two mentions
of the same basket. Arbitrary labels for two new words cannot say
which means “larger.”

The [backlog](BACKLOG.md) closes the items for the supplied
two-view trial, missing-assignment census, first learned comparison,
fixture timer, reset and padding measurements, the split-program
diagnosis and checkpoint packaging work. The [audit](TRIAGE-v0.29.md)
tracks the false edits, missing source roles, failed controls,
older open demonstrations and two releases of unfinished promises.
A rate, an answer and a valid inverse still leave the trade at
the top of this page unexplained.

## Checkpoints and replay

The [checkpoint guide](CHECKPOINTS-v0.29.0.md) gives the command,
comparison and source for each fit. The new ZIP includes **286**
paths across 35 directories. Three pairs of controls have identical
bytes. The first 277 files, six rate readers and three assignment
models all stay independently usable. Earlier unchanged models
come from v0.26 through v0.28. Three local concept checkpoints
still need authorized source access or matching local files.
No corpus, third-party model or compiled library is bundled.

| Asset | Bytes | SHA-256 |
|---|---:|---|
| `corollary-v0.29.0-checkpoints.zip` | 17,463,821 | `a345b8177c17e5e3625ca294d8ae5577cfb521354ace4422906141536a5986ba` |

Start at the root of a fresh clone with the tag available. The saved comparison
works offline. The archive check verifies names and member hashes
before any model is loaded.

```powershell
git switch --detach v0.29.0
python -B -S evaluate.py --saved
gh release download v0.29.0 --pattern corollary-v0.29.0-checkpoints.zip --dir ../v029-assets
python -B -S -m experiments.check_assembled_assets --check-zip ../v029-assets/corollary-v0.29.0-checkpoints.zip
```

Follow [the ownership replay](CHECKPOINTS-v0.29.0.md#try-the-ownership-comparison)
for the six-file comparison and [the complete setup](CHECKPOINTS-v0.29.0.md#replay-whole-conversations)
for live chat histories. The semantic digest is
`299e454f655ec539739199fa46e815590211c8b0a2fb11ca0c6a26fd63a5262e`.

## Verification and release scope

[Full discovery](../reports/test_gate_v029/runs.md) at
`8adfd36a391f0f38ec1ce20b295d91e332519735` passed. It ran
5,254 tests in 12,104.604 seconds, with 5,191 passes, 63 skips
and no errors or failures. All 63 skips were separately retried.
[Sixty passed](../reports/test_gate_v029/supplemental.md).
The other three concern algorithm sources, an exhaustive graph
check disabled for cost and a missing tracer build. The original
skips remain in the discovery record.

The tag adds documentation and verification records after that
tested revision. The [evidence index](EVIDENCE-v0.29.0.md)
separates six reproducible experiments from the ordinary chat
default and identifies later Rust and lesson work outside this tag.
No experimental reader is retired or activated by publication.
The 5–15 minute target remains open. Discovery alone ran over
three hours before publication and download checks.

## Ledger verification

All seven commands under `scripts/` passed again at `8adfd36`.
Their 436.823 seconds overlapped discovery. No generated file changed.
See the [first attempt](../reports/test_gate_v029/initial.md) for
the Windows fixture fix and the scope of the rerun.
The decomposition report remains the declared historical snapshot.

| Command | Seconds | Evidence |
|---|---:|---|
| `check_regeneration.py` | 7.123 | 25 seeds regenerated byte-identical outputs |
| `check_report_regeneration.py` | 218.147 | All three current reports reproduced |
| `validate_nodes.py` | 4.280 | 12,777 nodes across 27 corpora |
| `match_signatures.py --write-report reports/signature_matches.json` | 59.391 | 975 typed twin groups, zero ladder violations |
| `specialize.py --write-report reports/specializations.json` | 88.777 | 713 edges, 624 across disciplines |
| `measure_compression.py --write-report reports/compression.json` | 57.390 | Zero parse problems skipped |
| `ingest_wold.py reach` | 1.715 | Pinned WordNet contributed to 1,395 mapped concepts out of 1,460 across all sources |
