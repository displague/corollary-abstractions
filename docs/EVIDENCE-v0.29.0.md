# What v0.29.0 preserves

The tested revision is `8adfd36a391f0f38ec1ce20b295d91e332519735`.
[Full discovery](../reports/test_gate_v029/runs.md) passed at that revision.
Subsequent edits in this release record evidence and documentation only.
The last runtime and reader change is `591f721`. After that came
the design and release documents and one [test fixture repair](../reports/test_gate_v029/initial.md).
The [asset guide](CHECKPOINTS-v0.29.0.md) identifies 286 checkpoint
files and the earlier dependencies. A checkpoint can be reproducible
and useful while **withheld from default chat**. The experiments
below remain available. None is retired by this release.

## From v0.28 to the combined comparison

[Ordinary chat](../chat.py) remains the default. It answered 17
language questions correctly. The participants option is separately
selectable. Use the [audit](CAPABILITIES.md) to find the code behind
each capability. Use [the full triage](TRIAGE-v0.29.md) to see which
questions are still open.

| Reproducible result | What it established | Decision |
|---|---|---|
| [Two views](../experiments/possibilities/README.md) | Independent checks on what follows when different speakers can see different facts | Retain as an exact control with supplied readings |
| [Participant inference](adr/0093-native-people.md) and [formula refresh](adr/0117-law-refresh.md) | 2,544 warm participant replies took 11.43 s vs 13.42 s. Reusing a verified compilation reduced reset medians by 71.5–72.6% | Qualified native route and checked reuse, with fallback |
| [Scope and identity](adr/0135-typed-requests.md) | Scope with quorum answered 193 of 250 counting prompts correctly. Checking identity prevented ten errors at a cost of three hits on the words arm | Retain both as experimental readings |
| [Request decisions](adr/0141-current-requests.md) | Suppressed 415 of 416 premature answers on the public split while sacrificing four correct standalone answers | Preserve suppression separately from arithmetic. Only 2 of 28 solvable independent conversations ended correctly |
| [Edits](adr/0152-recover-edits.md) and [revisions](adr/0158-disputed-evidence.md) | Reuse restored three of three edits. Occurrence checks reduced withdrawal extras from seven to three | Withhold from default. Five valid answers lost, one repair gained |
| [Learning ownership](adr/0162-learn-assignments.md) and [new cues](adr/0163-matched-cues.md) | The learned panel doubled the first writer's complete pairs from two to four of twelve. Three pairs survived the second writer with supplied units | Keep all three fits. Action selection lost all three on the second set |
| [Shared runner](adr/0151-assembled-evaluation.md) and [final traces](../experiments/results/assembled_assignments.json) | The 22 assemblies reproduce scored behavior under reverse replay | Keep every assembly and the reference. A special configuration does not change the default |
| [Test cost](adr/0159-suite-cost.md) and [fixtures](adr/0164-fixture-costs.md) | Exact distance work saved 50.49 seconds in one module. Setup and rebuilding then accounted for 346.02 of 376.91 seconds in a separate study | Retain full ordinary verification |

## Operating points worth keeping

Each row uses the four public tasks. All six got the same 500
formal prompts right. Different settings change both how often
the system answers and how often it is wrong. Each row is a
whole experiment, never a per-question choice among methods.
All six are withheld from default chat. The last column explains
which capabilities each retains for future comparisons.

| Fixed configuration | Correct | Wrong | Unscored | Eligibility |
|---|---:|---:|---:|---|
| [v0.28 experiment](../experiments/results/requested_chat.json) | 718 | 130 | 902 | Historical contender |
| [Words](../experiments/results/typed_replay.json) | 855 | 441 | 454 | Withheld |
| [Scope with quorum](adr/0135-typed-requests.md#public-results) | 847 | 358 | 545 | First candidate to test for lost answers |
| [Open with quorum](adr/0135-typed-requests.md#independent-conversations) | 919 | 521 | 310 | Diagnostic only. Three unsupported answers and six numerical openings in 24 histories |
| [Ordered request](../experiments/ASKING.md) | 851 | 427 | 472 | Preserve its request suppression |
| [Composed](../experiments/results/assembled_assignments.json) | 828 | 384 | 538 | Withheld |

Scope with quorum has 19 more hits and 26 fewer errors overall than
the composed experiment. Its 193 counting hits come with 52
counting errors. The composed experiment gives 173 hits with 16
errors. This motivates preserving the proposals before a decision.
It gives no authority to switch answers using task names or grades.
The earlier settings remain reproducible through their individual
protocols. The 22-profile runner at this cut does not include every
intermediate experiment.

## What the archive excludes

From v0.28.0 through `8adfd36` the history contains 174 commits.
The endpoint diff has no deleted tracked files. That check alone
cannot establish which untracked training artifacts are useful.
The archive contains registered checkpoint paths. Preserve the
excluded drafts separately.

* The [opening study](adr/0119-initial-facts.md) rejected an
  early tokenizer before evaluation because contraction handling
  differed between training and inference.
* The [observation study](../experiments/OBSERVATIONS.md) rejected
  a draft that still exposed operand position through the operation.
  [The inventory](adr/0154-asset-inventory.md) distinguishes
  `observations-controlled` from the excluded intermediate
  `observations-corrected` directory. Different file bytes alone
  establish no missed win.
* The [speaker study](adr/0126-speech-authority.md) discarded nine
  preliminary fits because the new labels chose the rendering
  context. It reports the corrected rerun separately.

[The plan census](adr/0142-program-availability.md) found executable
solutions for 914 of 914 keyed requests. Only 337 produced the right traced program in chat.
This is one reason to retain proposals before the action decision.

## Follow-ons outside this release

* [The next operating plan](https://github.com/displague/corollary-abstractions/blob/2b782f8/docs/OPERATING-PLAN.md)
  makes the shared Rust decision layer central. Its [first retention replay](https://github.com/displague/corollary-abstractions/blob/2b782f8/docs/adr/0167-prior-contender.md)
  measures 158 gains and 48 losses between the two endpoints. It adds
  the old contender to the runner after the freeze. A row-wise union
  using the correct answers is only an oracle ceiling.
* [The later search trial](https://github.com/displague/corollary-abstractions/blob/e8d9f9d/docs/adr/0165-native-shapes.md)
  reports 81 locked Rust tests across the experimental crate including
  seven new search tests, and 35 focused Python checks for shape selection,
  reuse and staging controls. Those totals cover successor work.
  That worker preserved every winner in the 12,777-tree census and
  all 103 guarded staging tests. It does not run in v0.29.0.
* The [lesson study](https://github.com/displague/corollary-abstractions/blob/2b782f8/docs/adr/0166-lesson-use.md)
  uses new materials frozen after the release candidate. Its questions
  belong to a separate comparison. Keep the corrected-request and
  receipt work independent throughout.
