# Replay the v0.28.0 checkpoints

These 57 fits cover ten experiments. Each arm has separate files for
seeds 11, 23 and 47. They include the controls and failed candidates.
Installing them leaves the default chat policy unchanged.

## Install and verify

Start at the root of a clean v0.28.0 checkout. Use PowerShell, GitHub
CLI and Python 3.13 or 3.14. The file check uses only the standard library.

| ZIP | Fits | Bytes | SHA-256 |
|---|---:|---:|---|
| `corollary-v0.28.0-amounts.zip` | 12 | 3,131,535 | `e2a3dc7f987f9807bc2dfc8a82879db2c3b3e2b7c3923d575a005feb0a33b598` |
| `corollary-v0.28.0-participants.zip` | 12 | 848,169 | `6ed92943b4a995cff02a67c2bac75d60c4b00b025c3d691e9a74f377d0d0665e` |
| `corollary-v0.28.0-programs.zip` | 15 | 1,874,074 | `ceaa25418783135111210df0f23cd4a911a08960ccccfddcad6657b661bc9b89` |
| `corollary-v0.28.0-inventory.zip` | 18 | 1,067,358 | `9ea68e41af702d383fd6b6addb5fd5a7d6efdce158ab5dce37e4f078db20c271` |

```powershell
gh release download v0.28.0 --pattern "*.zip" --dir ../corollary-v028
Get-FileHash ../corollary-v028/corollary-v0.28.0-*.zip -Algorithm SHA256 | Format-List
```

Compare all four hashes with the table before extracting. Keep each
archive's notices and `.sha256` list in its own directory. Install
only the listed checkpoints. Several directories reuse filenames.

```powershell
function Install-CorollaryCheckpoints([string]$Pattern) {
    $ErrorActionPreference = "Stop"
    foreach ($zip in Get-ChildItem -Path $Pattern -File) {
        $stage = Join-Path $zip.DirectoryName $zip.BaseName
        Expand-Archive -LiteralPath $zip.FullName -DestinationPath $stage
        Get-Content -LiteralPath (Join-Path $stage ($zip.BaseName + ".sha256")) | ForEach-Object {
            $hash, $file = $_ -split '  ', 2
            $source = Join-Path $stage $file
            if ((Get-FileHash -LiteralPath $source).Hash -ne $hash) { throw "Mismatch in $file" }
            if (Test-Path -LiteralPath $file) { throw "Already installed at $file" }
            [void][IO.Directory]::CreateDirectory((Join-Path $PWD (Split-Path $file)))
            Copy-Item -LiteralPath $source -Destination $file
        }
    }
}
Install-CorollaryCheckpoints '../corollary-v028/corollary-v0.28.0-*.zip'
python experiments/check_next_assets.py
```

Expect 57 files, 10 groups and manifest SHA-256
`70d5ae8a0beece4c9580032e4c9312df2d295eeaa2b79c5d0f44d0de72fe63fe`.
This checks the exact paths and bytes against ten pinned reports.
For a partial install, use individual ZIPs and the relevant replay below.
The full manifest check requires all four.

For a quick offline example with PyTorch and the programs ZIP alone,
inspect the votes on a five-team question. Seed 11 proposes 35. The
three readers disagree, so the arithmetic alone cannot settle the answer.

```powershell
python experiments/operation_trial.py --inspect "Each of 5 teams has 7 players. How many players?"
```

## What each checkpoint tests

Paths are relative to `experiments/results/`. Each filename is
`<arm>-<seed>.pt`. Run the commands from the repository root after
preparing the dependencies below. Replay uses the committed comparisons
and needs no Ollama or reference model download.

| Archive | Directory and arms | Result and dependency | Replay |
|---|---|---|---|
| Amounts | `amount-readers` · local, attention | [Both solved 11/96 pairs in both orders](adr/0074-amount-attention.md), up from 5. Needs the earlier qualification readers. | `python experiments/amount_trial.py --check` |
| Amounts | `linked-readers` · attention | [10/96 linked pairs](adr/0076-linked-claims.md), up from 2. Both earlier successes were lost. Also needs amount readers. | `python experiments/linked_trial.py --check` |
| Amounts | `direction-readers` · attention | [9/24 families](adr/0077-report-direction.md) passed all four variants, up from zero. Also needs linked readers. | `python experiments/direction_trial.py --check` |
| Participants | `participant-readers` · closed, external | [20/48 speaker reversals](adr/0078-speaker-listener.md) with WordNet, zero without. Needs the lesson readers and WordNet. | `python experiments/participant_trial.py --check` |
| Participants | `alignment-readers` · direct, aligned | [12/48 fresh pairs](adr/0079-verb-alignment.md) aligned versus 8 direct, tying the earlier external reader. Also needs participant readers. | `python experiments/alignment_trial.py --check` |
| Programs | `operation-readers` · blind, words | [First-step word readers](adr/0085-rust-operations.md) got 177, 166 and 167 of 1,000 SVAMP answers. Needs GSM8K, SVAMP, participant and default chat dependencies and the Rust library. | `python experiments/operation_trial.py --check` |
| Programs | `requested-programs` · words, context, shape | [All three word fits missed every fresh pair](adr/0091-requested-program.md) after 3,600 synthetic requests and four GSM8K training examples. Needs GSM8K, SVAMP, operation, inventory, transfer and default readers plus WordNet. | `python experiments/requested_trial.py --check` |
| Inventory | `inventory-readers` · shape, words | [171 right, two wrong, 77 abstentions](adr/0088-counted-classes.md) with noun paths. Needs WordNet and BBH object counting. | `python experiments/inventory_trial.py --check` |
| Inventory | `transfer-roles` · shape, words | [10, 9 and 5 of 18 transfer pairs](adr/0087-expressions-and-transfer.md) per word fit, zero for shape. Standalone synthetic replay. | `python experiments/transfer_role_trial.py --check` |
| Inventory | `requested-units` · shape, words | [Strict agreement reduced wrong-unit answers](adr/0090-requested-units.md) from three to one. Correct answers fell from 7/24 to 3/24. Needs inventory, transfer and default readers plus WordNet. | `python experiments/unit_trial.py --check` |

## Prepare only what you need

For the local CPU comparisons, this PowerShell example assumes
`uv` on the path. Activate this environment before the Python
commands above. The four-archive integrity check needs none of
these packages. Use the appropriate CUDA build for GPU retraining.

```powershell
uv venv .venv --python 3.13
.\.venv\Scripts\Activate.ps1
uv pip install torch --index-url https://download.pytorch.org/whl/cpu
uv pip install numpy jsonschema pyarrow huggingface_hub
$env:PYTHONIOENCODING = "utf-8"
```

The release checks here used Python 3.13.12, Torch 2.13.0+cu130,
NumPy 2.4.4, PyArrow 25.0.1 and huggingface_hub 1.28.0. The
download CLI is `hf`. [Reference inference](adr/0087-expressions-and-transfer.md)
has a separate GPU environment. The commands above create a CPU
environment for the small readers. They do not reproduce GPU timings.

Use PyTorch and NumPy for inference. Add PyArrow for GSM8K. For
the first five rows, add `--history` to replay earlier conversations.
For the separate direction reversal check use `--matched --check`.

* **Earlier readers.** Use the [v0.27.0 archives and hashes](CHECKPOINTS-v0.27.0.md)
  with the installer above, passing the matching ZIP paths. Default chat
  uses conversation and the [v0.26.0 weights](CHECKPOINTS-v0.26.0.md).
  Lessons need roles and three local concept replay files. Qualification
  also needs adapters and twelve local person files. Follow the
  [local setup](CHECKPOINTS-v0.27.0.md#local-setup) only with authorized
  COCA access. The amount models omit the external vocabulary and lookup.
  Their frozen parents are the three v0.27.0 `label-readers/both` fits.
* **Sources.** Use the [pinned manifest](../data_sources/README.md)
  and the [public data fetcher](adr/0080-public-chat.md#reproduce).
  GSM8K uses the `hf` CLI. The study uses main train only. Public
  inputs include SVAMP and BBH. No raw datasets ship in the ZIPs.

```powershell
python scripts/fetch_sources.py --fetch wordnet-2025-json
python scripts/fetch_sources.py --fetch hf-openai-gsm8k
python -m experiments.public_chat --fetch
```

Programs includes the [OpenAI GSM8K MIT notice](https://github.com/openai/grade-school-math/blob/master/LICENSE).
Participants includes `ATTRIBUTION-OEWN.txt`, `LICENSE-OEWN.md` and
`WNDB_License.txt` for [Open English WordNet 2025 and Princeton WordNet](https://github.com/globalwordnet/english-wordnet/tree/2025-edition).
The external dictionary stays local. Aligned models store 15 aggregate weights.

## Build and roll back

Build the [Rust executor](../experiments/rust_executor/README.md) from a trusted
checkout with stable Rust and a native linker for the operation replay.
No native code or local approvals ship. The final two commands optionally
enable separate native paths in new chats after local parity checks.
Quantity qualification uses the v0.27.0 conversation archive.

```powershell
cargo build --manifest-path experiments/rust_executor/Cargo.toml --release --locked --offline --lib --bins --examples
python experiments/expression_engine.py --qualify
python experiments/quantity_native.py --qualify
```

For independent training, use a separate checkout with the prerequisites
above and no v0.28.0 fits. Run only the relevant commands. The first five
used CUDA. New fits can differ in bytes. Keep their reports separate.

```powershell
python experiments/train_amount.py --device cuda
python experiments/linked_claims.py --device cuda
python experiments/direction_training.py --device cuda
python experiments/train_participants.py --device cuda
python experiments/train_alignment.py --device cuda
python experiments/operation_trial.py --train
python experiments/train_requested.py --directory experiments/results/requested-programs --report ../refit-programs.json
python experiments/inventory_reader.py
python experiments/train_transfer_roles.py
python experiments/transfer_units.py --manifest ../refit-units.json
```

To return to Python after qualification, run both commands and restart
chat. To restore an earlier experiment, return to its separate checkout
and matching assets. Keep the original archives and manifests for replay.

```powershell
python experiments/expression_engine.py --disable
python experiments/quantity_native.py --disable
```
