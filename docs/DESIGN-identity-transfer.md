# What information survives a correction?

**Proposed study, 2026-12-20.** These are exploratory development
checks. The [completion study](DESIGN-corrected-requests.md) still
requires independent histories and labels. This study cannot discharge
any of those requirements.

## What should be exact?

Keep a dictionary outside the core. Within a single episode, mint a
local identifier when a referent first occurs. Never renumber a survivor
after removing a change. A new alias refers to the same local entity.
A sensor's array index can change between observations. Match it to an
entity using calibration available at observation time. A new episode
starts a new namespace. Preserve proposed changes and observations as
distinct records. A correction to an instruction cannot change what
was observed. If the target is unclear, ask without mutating state.

The [earlier comparison](CHECKPOINTS-v0.26.0.md) already establishes
that A29 and A30 lost a distinction. Identical cues can still be
sufficient when the same pointer decision works on two different
external maps. Check the legal decision intersection at the actual
policy interface. Count the rows stopped before that interface too.

## E1 prediction before testing

Present a two-entity change and a later withdrawal. Vary which of
two entities is withdrawn, initial order, arbitrary name and local
ID permutation. Use quantities, room exclusions and simulated channels.
Score the remaining change, the entire pair and appropriate refusal.
On balanced pairs a constant first or last action should solve exactly
half, erasing the reference should allow no better deterministic
solution, and swapping it should reverse both answers. Predict exact
success from identity lookup on resolved inputs, including after
remapping. Failure blocks learning experiments. Perfect lookup ends
the case for training on this particular decision. Evaluate natural
chat separately from already resolved events.

## Paired experiences

Use a point mass and an external energy law. Keep request, calibrated
observation, simulation state and adjudication separate. Use a second
implementation to compute changes from observed state. Pair siblings
that differ only in the withdrawn quantity. Keep intervention families
and their paraphrases on one side of the split. Include sensor remapping,
actuator mismatch, permuted pairings and an unrelated observation.
A ratio alone earns no credit for a wrong plan. Predict that clean
measurements and explicit retractions admit a symbolic solution. Any
training comparison needs a remaining uncertainty and an independent
test of that uncertainty. Fix the interface and budgets in writing
before training. Do not change a released chat model or give a proposal
control of a device.

## Release engineering, in parallel

The [full suite](../reports/test_gate_v026/runs.md) is the release
reference. Keep its requirements intact. Predict that the isolated
partial-write test needs zero files from the disposable corpus. Measure
real fixture creation against the same test with a lazy fixture. Include
a forced materialization and source-integrity control. Never give two
writers the same backing file. Use the existing v0.26 publication
timestamps rather than publish test releases. Expect sub-minute local
asset verification, but no routine 15-minute release claim until the
whole path, including queueing and review, meets it.

## E2–E4 pilot contract before fitting

The clean equality and calibrated trace controls succeeded. Do **not**
fit the exact decision. Instead stress test transfer of *uncertainty*
after two fixed front ends. One reads the order of two nouns and the
single noun in a withdrawal. The other finds which of two calibrated
channels dropped at second 2. For each view independently, simulate
four unreliable reports of that front end's answer. Flip signs with
independent coins. Reliability in language order is .85, .75, .69,
.58 and in sensor order .58, .69, .85, .75. Only four signs enter a
network. Predict first vs second mention withdrawn. Use equal priors,
majority (ties go to first), best single and the known weighted
log-likelihood rule as controls. This constructs a shared residual
deliberately. Success here could show pooling noisy evidence. It cannot
show learning to parse words, recovering unknown physics or transferring
to people. These assumptions favor the known rule.

Use the four training families only for fitting. Reserve eight of the
24 order × channel × gain blocks, with their siblings, both bodies
and all four families, for target supervision. Use all other 256
examples for the source and pairing experiments. Keep complete pairs
at nested budgets 0, 8, 32 and 128. Score both withheld families
separately on 192 cases. Keep the same noise, initial weights and
minibatches within each comparison. Reverse direction, repeat for
seeds 11, 23 and 47. No model or stopping choice based on test scores.

Use CPU, 4→8→8→2, tanh, distinct input and output layers per view.
Train each specialist 32 Adam updates of 16 examples with replacement
at .03. At zero labels leave the target untrained unless transferring
pseudo-labels. Compare 64 target updates too. For data transfer alone,
pretrain the target 32 updates on unlabeled target reports paired with
the other view's likelihood votes. Repeat with shuffled and unrelated
donors. Compare a frozen random core with a frozen pretrained core.
Then compare balanced joint learning, source followed by target,
alternating old and new batches, eight old pairs replayed instead of
the full source, and soft teacher targets on that same buffer. In the
selective arm only language updates the core. For balanced joint and
selective learning average the two losses in a single step. Reuse the
same source specialist where possible. Count extra batches, teacher
work and parameters separately. Measure source performance immediately
after target training and compare with the source specialist. Joint
training from scratch has no before state, so that gap is interference.

**Predictions.** Genuine pairs should help the separate specialist at
zero labels relative to both broken pairings. Expect no consistent
advantage over the likelihood rule. Require at least 80% in every
seed to call a budget sufficient. Report the first such budget or a
miss. A loss over two percentage points on either old view in any seed
blocks promotion. Score forced choices only. No abstention or device
action. A tie favors the simpler method. A win on these two families
would still require new tasks, wording and seeds for confirmation.

### Control revision after the first pilot

At zero labels, genuine pairs scored 168/164/163 on text and 177/162/159
on sensors. Both broken controls were lower in each run. Review found
that moving the clean trace and applying noise belonging to the recipient
changed the noisy sensor marginal too. Repeat with the *whole* observed
report moved with its donor. Verify that shuffled multisets match exactly.
The unrelated donor is still sampled with replacement. Keep the budgets,
models and test rows fixed. Predict that both contrasts survive. Since
there are only 16 inputs, also enumerate the exact expected accuracy
under the specified noise model for every saved reader. Expect some
apparent wins on finite samples to disappear.

### Additional chat regression

The A10 contraction expansion leaves whitespace before punctuation and
breaks the existing conditional-question rule. Accept that whitespace
only inside the bounded conditional. Predict that A10 will gain an exact
answer under all six policies while the remaining 119 outcomes stay
fixed. Preserve the original audit at its named revision.

## Fresh conversation check

Freeze the current implementation before opening a new writer's
utterances. Ask a separate AI writer with no reader code or examples
for 12 follow-ups after two supplied answers. Four each withdraw the
first or the second change, four leave the target unclear. Keep all
rows. A single reply, no hints or retries. Require a correct full map
and energy or density factor. An unresolved turn must leave history
intact and request clarification. Record wrong proposals separately.
Compare the released conversation and the new one with the same v2
weights. Predict at least one additional correct direct answer at no
cost in wrong answers. Any ambiguous mutation fails the check. Preserve
the first reading before using a failure for development. No human
speaker claim or conclusion about the binder from the shared edits.

**Miss.** Every seed handled all 24 distinct generated exchanges.
On the [independent writer's follow-ups](../experiments/withdrawals.json)
the original v0.26.0 and the first identity implementation both missed
8/8 definite withdrawals. Both declined the four ambiguous turns without
asking which input the speaker meant. No wrong offers or state changes.
The chat handled explicit identifiers but failed to recognize the edit
itself. This first attempt is retained in Git. All later work using this
wording is a development regression.

**Repair prediction.** Match a withdrawn multiplier only when it points to
one accepted change. Support references to a quantity's initial state and
ask for the affected quantity whenever the speaker mentions an unspecified
change. Predict at least four correct withdrawals without wrong answers
and a specific clarification on all four unclear turns. Keep comparative
descriptions and bare denials unresolved without enough evidence.
Run a second independent AI sample after the repair. Predict at least
one additional exact reading over v0.26.0 with no new wrong answer.
Count failures before any further edits.

**Partial.** The repair got 5/8 and asked 4/4 on the inspected sample.
On [sample two](../experiments/withdrawals_second.json) the prediction
failed. The release got only row 4. The repair got only row 12. It
asked which change to undo on row 5 and declined three others. Neither
made an incorrect offer or an incorrect change. All three seeds agreed.
The new grammar intercepted a two-sentence request that the original
reader could answer. Preserve this result before fixing the regression.

Predict that routing compound requests back to the full reader restores
row 4. Match standalone statements of unchanged inputs and use the
surviving plan when the sole remaining change is named explicitly. Ask
which input when none is specified. Test contradictions and mixed
requests. Both writer sets are now regressions.

**Result.** The remaining-plan check restored B4 without accepting
the contradictory corrections in the [regression tests](../tests/test_entity_state.py).
All three seeds got 5/8 and 4/8, with 4/4 specific clarification
requests on each sample. See the [misses and transfer
results](TRANSFER-RESULTS.md) before drawing conclusions from the
clean generator.

### Robustness under fresh initialization and noise

Keep the 576 stories, roles, reliabilities, algorithms and thresholds
unchanged. Repeat with seeds 71, 89 and 107. This checks random draws,
not new task families. Predict that aligned pairs still beat both broken
controls at zero target labels in every run, and still reach at least
80% for each target in each run. Predict that at least one hard replay
run breaches the two-point retention allowance. Report misses without
changing the thresholds. Preserve both sets of weights independently.

**Partial.** Aligned training beat both broken controls in six of six
fresh comparisons. Text seed 89 missed the accuracy threshold with
148/192. Hard replay lost up to 20 old answers. Even distillation
lost 11. See the [repeat and costs](TRANSFER-RESULTS.md).
