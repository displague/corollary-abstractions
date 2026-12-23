# Replay the v0.29.0 research checkpoints

Who received which share? The new scorer matched both assignments
in 9 of 12 pairs when given the units. A second writer kept the
recipient cues fixed. The scorer then matched 3 pairs, and **none
survived the full conversation**. The archive preserves the earlier
readers, the new scorer and the controls that exposed the loss.
Installing these weights leaves ordinary chat unchanged.

To inspect the [recorded comparison](../experiments/results/assembled_assignments.json)
without installing anything, run `python -B -S evaluate.py --saved`.
This reads saved scores. The [live replay](#replay-whole-conversations)
uses the models.

## Install and verify

Use PowerShell 7.4+, GitHub CLI and Python 3.13 or 3.14 at the root
of a clean v0.29.0 checkout. The archive check uses the standard
library and reads the members without extracting or loading a model.

| Item | Expected value |
|---|---|
| File | `corollary-v0.29.0-checkpoints.zip` |
| ZIP size | 17,463,821 bytes |
| ZIP SHA-256 | `a345b8177c17e5e3625ca294d8ae5577cfb521354ace4422906141536a5986ba` |
| Unpacked | 286 paths in 35 top-level directories under `experiments/results/`, 20,069,136 bytes |
| Distinct checkpoint hashes | 283 |
| Ordered manifest SHA-256 | `2f8c53ed7c293e1c9269f3d413fc12c19e8d344389cdda254c98e94db942d7f5` |

```powershell
$ErrorActionPreference = 'Stop'
$name = 'corollary-v0.29.0-checkpoints.zip'
$zip = Join-Path '../corollary-v029' $name
gh release download v0.29.0 --pattern $name --dir ../corollary-v029
if ($LASTEXITCODE) { throw 'Download failed' }
$expected = 'a345b8177c17e5e3625ca294d8ae5577cfb521354ace4422906141536a5986ba'
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw 'ZIP mismatch' }
python -B -S -m experiments.check_assembled_assets --check-zip $zip
if ($LASTEXITCODE) { throw 'Checkpoint verification failed' }
Expand-Archive -LiteralPath $zip -DestinationPath .
python -B -S -m experiments.check_assembled_assets
if ($LASTEXITCODE) { throw 'Installed checkpoint mismatch' }
```

Both checks should give the counts and manifest hash above. For every
path and digest run `python -B -S -m experiments.check_assembled_assets --manifest`.
The [verifier](../experiments/check_assembled_assets.py) uses 53
pinned training records in Git. It accepts only the declared `.pt` files in
each checked directory. The two observation studies kept identical
unlinked controls at seeds 17, 29 and 43. Keep both copies of each
as separate files. Hard links and symbolic links fail verification.

The [277-file](adr/0154-asset-inventory.md) and
[283-file](adr/0155-remember-rates.md#reproduction) preflights are
historical. Six rate pointers extended the first set to 283 files.
Three assignment scorers brought the count to 286. The controlled observation
fits belong in `observations-controlled`. The intermediate
`observations-corrected` directory has different weights. It and
other unregistered directories outside the checked groups are
excluded. To rebuild the ZIP from verified files, give the verifier
`--build ../repacked-v029.zip` with a new filename. Compare member
hashes if compression differs.

## Try the ownership comparison

For this small CPU replay, use the installed ZIP and the pinned
English Web Treebank (EWT) training file. The diagnostic loads the
three expanded pointers and three assignment scorers. It needs no
earlier weights, native library, language model or training. Skip
the environment setup if you already have PyTorch and NumPy.

```powershell
uv venv .venv --python 3.13
.\.venv\Scripts\Activate.ps1
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
uv pip install numpy
$env:PYTHONIOENCODING = 'utf-8'
python -B scripts/fetch_sources.py --fetch ewt-train
if ($LASTEXITCODE) { throw 'Missing EWT training data' }
$study = python -B experiments/assignment_diagnostic.py | ConvertFrom-Json
if ($LASTEXITCODE) { throw 'Assignment diagnostic failed' }
$study.fresh.panels.assignment.panel | Select-Object exact, complete
$study.balanced.panels.assignment.panel | Select-Object exact, complete
```

Expect 21 exact mappings out of 24 and nine complete reversal pairs,
then eight exact mappings and three complete pairs. Compare
[the full diagnostic](../experiments/results/assignment_diagnostic.json)
with the [first conversations](adr/0162-learn-assignments.md)
and [matched cues](adr/0163-matched-cues.md). The diagnostic supplies
units and tests the ownership step alone. In chat, the reader must
also recognize a statement as an assignment and use it in an answer.

## Replay whole conversations

The live runner compares 22 fixed configurations on 2,032 histories
and 2,714 messages each. It uses earlier releases for the unchanged
readers. Use the previous guides' archive hashes and the
[v0.28 installer](CHECKPOINTS-v0.28.0.md#install-and-verify) for
the named ZIPs, keeping paths intact in this checkout.

| Source | What to install |
|---|---|
| [v0.26.0](RELEASE-v0.26.0.md) | `natural_reader_v2.pt` under `experiments/results/`. The unsuffixed binder is the one in the [default inventory](../experiments/results/public_default.json). |
| [v0.27.0](CHECKPOINTS-v0.27.0.md) | The conversation ZIP supplies the six mixed and link quantity readers. The roles ZIP supplies the relationship, object, claim, lesson and report readers used by the participant option. |
| [Local concept replay](CHECKPOINTS-v0.27.0.md#local-setup) | The participant option also needs three `concept-readers/replay-*.pt` files. Reuse matching local files or rebuild with authorized COCA access and the documented CUDA environment. Those files and the corpus stay local. |
| [v0.28.0](CHECKPOINTS-v0.28.0.md) | The participants ZIP supplies the three external readers. The [participant inventory](../experiments/results/public_participants.json) pins 31 weights including the seven default files, plus WordNet. For the separate component studies below, also install programs and inventory. The earlier 57-file check requires all four ZIPs including amounts. |

To fetch just the earlier release assets for the assembled run,
use a new download directory. Compare the four hashes with the
linked guides before installing. Define `Install-CorollaryCheckpoints`
from the v0.28 guide and run the second block. The three local
concept fits still require the separate setup above.

```powershell
$prior = '../corollary-v029-prior'
gh release download v0.26.0 --pattern natural_reader_v2.pt --dir $prior
gh release download v0.27.0 --pattern '*-conversation.zip' --pattern '*-roles.zip' --dir $prior
gh release download v0.28.0 --pattern '*-participants.zip' --dir $prior
Get-FileHash -Path "$prior/*" -Algorithm SHA256 | Format-List
```

```powershell
Copy-Item -LiteralPath "$prior/natural_reader_v2.pt" -Destination experiments/results/
Install-CorollaryCheckpoints "$prior/*.zip"
```

For the assembled run, fetch the four public inputs and Open English
WordNet in addition to EWT training. Build the native library from
a trusted checkout with stable Rust and a native linker. The
[qualification commands](../experiments/rust_executor/README.md)
write local approvals. The archive contains neither binaries nor
approvals. The recorded run used Python 3.13.12 and Torch
2.13.0+cu130 with one CPU thread per worker.

```powershell
python -B scripts/fetch_sources.py --fetch wordnet-2025-json
python -B -m experiments.public_chat --fetch
cargo build --manifest-path experiments/rust_executor/Cargo.toml --release --locked --offline --lib --bins --examples
python -B experiments/expression_engine.py --qualify
python -B experiments/quantity_native.py --qualify
python -B experiments/participant_native.py --qualify
python -B evaluate.py --json > ../assembled-v029.json
if ($LASTEXITCODE) { throw 'Replay failed' }
(Get-Content -Raw ../assembled-v029.json | ConvertFrom-Json -AsHashtable).semantic_sha256
```

Compare the digest with
`299e454f655ec539739199fa46e815590211c8b0a2fb11ca0c6a26fd63a5262e`.
[Scored evidence](CAPABILITIES.md#replay) includes replies and problem
states. Timing and machine details can differ. The runner uses
archived Qwen scores for public questions. It makes no live model
request. If the local participant inputs are unavailable, the saved
report and the six-file ownership diagnostic remain usable.

## Index of the 28 sets

The [reader inventory](READER-STATUS.md) gives byte totals by set.
The tables split the first two sets by experiment. Counts include
seeds, controls and rejected alternatives. Paths below are relative
to `experiments/results/`. Each example exercises a reader or captures
its decisions. See [extra inputs](#extra-inputs-for-individual-studies)
for the separate encoder and vocabulary. Follow the linked experiment for the complete scoring,
reference and retraining commands. Keep raw captures outside Git and
use fresh names for output files.

### Owners, quantities and evidence

| Files | Directory | What the comparison found | Example |
|---:|---|---|---|
| 6 | `choice-readers` | [Shared owner assignments](adr/0096-joint-reading.md) completed 40/45 pairs on constrained grids. With [free wording](adr/0099-session-questions.md) neither candidate completed any of 12 pairs. | `python -B -m experiments.owner_replay.in_chat chat` |
| 9 | `address-programs` | [Question order](adr/0098-question-order.md) recovered 33/35 lost input distinctions. The three query fits solved 0, 1 and 3 of 24 signed pairs, versus zero for the earlier readers. | `python -B experiments/question_order.py tiny ../order-v029.json` |
| 6 | `inventory-properties` | [Separating capacity from contents](adr/0101-inventory-properties.md) gave 9, 12 and 7 complete pairs of 24, up from zero. The sparse classifier got 13. | `python -B -m experiments.owner_replay.scope_compare ../scope-v029.json` |
| 12 | `role-readers` | [Linking quantities](adr/0106-quantity-links.md) raised public chat hits from 517 to 527 while losing four previously passing scripts. | `python -B experiments/role_session.py` |
| 12 | `roles-half`, `roles-third` | [Screened English problems](adr/0107-english-sources.md) raised the selected reader to 565 public hits from 517. It also gave 73 new wrong numbers. | `python -B experiments/role_sources_trial.py evaluate` and `python -B experiments/role_sources_trial.py session` |
| 4 | `role-vectors` | [Contextual features](adr/0108-contextual-quantities.md) solved one of 16 new reversals. Forcing the mention model to try more questions gained 31 correct and 317 wrong answers. | `& $encoder -B -m experiments.vector_role_trial` |
| 27 | `commitments` | [Words alone](adr/0109-commitment.md) gave 9 and 6 complete pairs of 24 on two sets, compared with 9 and 5 for the earlier panel. | `& $encoder -B -m experiments.owner_replay.commitment_trial chat` |
| 3 | `repair-intents`, `repair-augmented` | [Teaching stable statements](adr/0111-quantity-repairs.md) raised complete matched stories from 2 to 3 of 32. The reference got 11. | `python -B -m experiments.owner_replay.repair_chat chat` |

### Speakers and counted objects

| Files | Directory | What the comparison found | Example |
|---:|---|---|---|
| 6 | `observer-readers` | [Separating observer from owner](adr/0113-observer-roles.md) gave 49/128 right against 13 for augmented edits. A sparse alternative got 66. | `python -B -m experiments.owner_replay.observer_sessions fresh` |
| 3 | `judgments` | [Looking up judgment verbs](adr/0116-verb-transfer.md) raised correct answers from 52 to 60 of 128. Only 12 matched the roles and evidence too. | `python -B -m experiments.owner_replay.verbs_sessions capture` |
| 9 | `opening-frames` | [More varied training](adr/0119-initial-facts.md) raised opened results from 60 to 88 of 128. On the independent writer the selected model fell from 24 to 22. | `python -B -m experiments.owner_replay.initial_facts_sessions capture` |
| 15 | `counted` | [Teaching item and container separately](adr/0121-counted.md) found the item in 30/32 sentences from each writer. The old container pointer got 0 and 4. | `python -B -m experiments.owner_replay.counted_score` |
| 6 | `balanced` | [Varying word endings](adr/0122-balanced-items.md) raised new item hits from 30 to 31 of 32 but lowered EWT development hits from 26 to 17 of 38. | `python -B -m experiments.owner_replay.balanced_score` |
| 9 | `speech` | [Restoring commitment labels](adr/0126-speech-authority.md) raised correct vote pairs from 6 to 11 of 32. A sparse reader got 19. | `python -B -m experiments.owner_replay.speech_sessions fresh` |
| 18 | `lexical` | [Paired lessons with signed features](adr/0128-lexical-authority.md) completed 2/16 four-way contrasts, tying shuffled training. | `python -B -m experiments.owner_replay.lexical_sessions fresh` |
| 9 | `judges` | [Predicting speaker and predicate](adr/0129-judgment-addresses.md) completed 7 and 5 of 16 stories. Extra examples alone gave 8 on each writer. | `python -B -m experiments.owner_replay.judges_sessions unseen` |

### Decisions across messages

| Files | Directory | What the comparison found | Example |
|---:|---|---|---|
| 9 | `inventory-context` | [Masking context](adr/0132-inventory-context.md) raised correct independent counts from 0 to 2 of 32. Both disappeared when the question came later. | `python -B experiments/inventory_capture.py` |
| 3 | `typed-request` | [Selecting the calculation](adr/0135-typed-requests.md) raised public language hits from 17 to 355 of 1,250. It gave three unsupported numbers in fresh conversations. | `python -B experiments/typed_dialogues.py run` |
| 9 | `event-roles` | [Checking who acted](adr/0136-event-roles.md) located both people in 12/16 earlier named histories but lost both of the prior reader's two hits on 14 fresh questions. | `python -B experiments/event_capture.py run` |
| 12 | `observations`, `observations-controlled` | [Linking observations](../experiments/OBSERVATIONS.md) cut unsupported numbers from nine with exact overlap to two, and hits from 18 to 4 of 22. | `python -B experiments/observation_replay.py --legacy` and `python -B experiments/observation_replay.py` |
| 15 | `inquiry-controlled` | [Recognizing questions](../experiments/INQUIRY.md) reduced unsupported numbers from ten to three while correct answers fell from 13 to 11 of 26. | `python -B experiments/inquiry_capture.py run` |
| 15 | `turn-programs` | [Choosing the operation](../experiments/TURN-PROGRAMS.md) cut early numbers from 14 to two but solved 14/40 versus 21 for the previous reader. | `python -B experiments/turn_capture.py run` |
| 15 | `binding-fits` | [Choosing the amount pair](../experiments/BINDING.md) raised hits from 10 to 15 of 40, with six unsupported answers in both cases. | `python -B experiments/binding_capture.py` |
| 9 | `asking-fits` | [Checking the current request](../experiments/ASKING.md) reduced early answers from 416 to one on split problems. It missed 13/28 fresh requests. | `python -B experiments/asking_replay.py learned` |

### Shares and rates

| Files | Directory | What the comparison found | Example |
|---:|---|---|---|
| 6 | `portion-fits` | [Separating shares from totals](../experiments/PORTIONS.md) raised personal hits from 0 to 6 of 24 but missed all four recipe edits. | `python -B experiments/portion_capture.py` |
| 6 | `query-fits` | [Identifying the requested person](../experiments/QUERIES.md) raised personal hits from two to four of 24 despite 16 correct person readings. | `python -B experiments/query_capture.py` |
| 6 | `plan-fits` | [Joint plans](../experiments/PLANS.md) raised single answers from 10 to 15 of 36 on an opened repeat. Both readers missed all 12 follow-ups. | `python -B experiments/plan_capture.py` |
| 9 | `clause-fits` | [Longer clauses](../experiments/CLAUSES.md) raised hits from 10 to 19 of 48, with ten extra numbers on 12 unknowns. | `python -B experiments/clause_capture.py` |
| 9 | `people-fits` | [Unseen names](../experiments/PEOPLE.md) cut extra answers from 16 to zero on 24 unknowns. Both readers missed all 24 personal answers. | `python -B experiments/people_capture.py` |
| 3 | `deferred-fits` | [Retaining both sides of a rate](adr/0155-remember-rates.md) with constrained decoding cut wrong answers from 13 to 11 of 24. Both variants got one right. | `python -B evaluate.py` |
| 3 | `deferred-expanded` | [More contexts](adr/0155-remember-rates.md) raised that one hit to five, four with units. The [fixed-order test](adr/0157-order-contrast.md) yielded zero complete pairs. | `python -B evaluate.py` |
| 3 | `assignments` | [Scoring each candidate owner](adr/0162-learn-assignments.md) raised complete chat pairs from two to four of 12. [Matching cues](adr/0163-matched-cues.md) left zero. | `python -B experiments/assignment_diagnostic.py` and `python -B evaluate.py` |

## Extra inputs for individual studies

The [source manifest](../data_sources/manifest.json) pins the local
downloads. EWT comes from Universal Dependencies English Web Treebank
r2.19. GSM8K comes from OpenAI. The MAWPS comparison uses both
fold 0 partitions in the SVAMP repository. ASDiv-A serves only
to exclude related questions. For the word
problem and counted noun studies, add the relevant files below.
The owner and observer studies need a separate native qualification.
The commitment comparison uses the v0.27 balanced stance readers.

```powershell
uv pip install pyarrow huggingface_hub
python -B scripts/fetch_sources.py --fetch ewt-dev hf-openai-gsm8k
python -B scripts/fetch_sources.py --fetch roles-mawps-train roles-mawps-dev roles-asdiv-a-train roles-asdiv-a-dev
python -B -m experiments.owner_choice.native --qualify
```

Set `$encoder` to the Python executable in the separate
[MiniLM environment](adr/0108-contextual-quantities.md#repeat).
The recorded encoder runs used Python 3.14.3, Torch 2.10.0+cu130,
Transformers 5.13.1 and the [pinned MiniLM snapshot](../experiments/dictionary_search.py).
For the judgment experiments, build the [external verb table](adr/0116-verb-transfer.md#reproduce)
once into an absent directory using WordNet and that encoder.

```powershell
& $encoder -B -m experiments.owner_replay.verbs_cache experiments/data_real/verb-cache
```

The ZIP excludes source datasets, external lexical tables, MiniLM,
Qwen and local build artifacts. Repeating a reference run requires
the separate snapshot and environment in its study. Changed transcripts
need a fresh blind review.

## Refit or roll back

These optional commands retrain the first two sets and the last
three. Use absent directories outside the checkout. The first two
drivers compare all 49 files with the original training records.
For the last nine files compare the printed hashes with the
[original](../experiments/results/deferred_fit.json),
[expanded](../experiments/results/deferred_expanded.json) and
[assignment](../experiments/results/assignment_fit.json) records.
Other software or hardware can change the bytes. Retain the original
reports and weights for replay.

```powershell
python -B -m experiments.reproduce_readers ../refit-first-21
python -B -m experiments.reproduce_roles ../refit-roles --encoder-python $encoder
python -B experiments/deferred_fit.py ../refit-original
python -B experiments/deferred_fit.py ../refit-expanded --context
python -B experiments/assignment_fit.py ../refit-assignments
```

To undo local native approvals use the corresponding
`--disable` commands in the [Rust guide](../experiments/rust_executor/README.md)
and start a new session.
