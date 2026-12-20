# Replay the nine v0.26.0 checkpoints

The [release notes](RELEASE-v0.26.0.md) list the sizes, hashes and
purpose of each file. The two live demos use the unsuffixed v2 files.
This check lets you reproduce the original comparisons across all three
seeds without training. It loads each file on CPU and fails if any file
is missing. Use the versions of the language code that actually produced
each report. Later fixes would change the comparison.

From a clean v0.26.0 checkout with PyTorch and GitHub CLI available,
run the following in PowerShell. The release check used PyTorch 2.13.0.
The two extra worktrees are detached so you can inspect either earlier
version without changing the active checkout.

```powershell
gh release download v0.26.0 --pattern "*.pt" --dir experiments/results
git worktree add --detach .worktrees/replay-ab ebbe2d8
git worktree add --detach .worktrees/replay-c 4bad50e
```

If you already downloaded all nine files, skip the download. In the same
directory, run the following. The shorter-question report records
synthetic exact counts and detailed question statistics. The two longer
question reports record every reading, including the errors.

```powershell
$check = @'
from pathlib import Path
import json
import sys
import torch

if not __debug__:
    raise RuntimeError("Run Python without optimization so all checks execute")
torch.set_num_threads(2)
assets = Path("experiments/results").resolve()
version = sys.argv[1]
source = (Path(sys.argv[2]) / "experiments").resolve()
sys.path.insert(0, str(source))
record = json.loads((source / "results" / (version + ".json")).read_bytes())

if version == "scale_dialogue":
    import train_scale as train, scale_challenge as challenge
    stem, model_type = "scale_reader_v2", train.Reader
    seen = {x for x, *_ in train.training_data()}
    samples = {k: train.dataset(k, 5000, i) for i, k in enumerate(("mixed", "three"))}
else:
    import compare_natural as compare, natural_model as train
    stem, model_type = train.WEIGHTS.stem, train.Binder
    rows, hashes = compare.examples()
    assert hashes == record["data"]
    seen = train.data()
    if version == "natural_first":
        session = compare.Session(None)
        pair = [compare.scan(r["question"], session.lexicon, session.library)
                for r in rows if r["id"] in ("a29", "a30")]
        assert len(pair) == 2 and pair[0].tokens == pair[1].tokens
        assert pair[0].names != pair[1].names

for seed in ("11", "23", "47"):
    file = assets / (stem + ("" if seed == "11" else "_s" + seed) + ".pt")
    model = model_type()
    model.load_state_dict(torch.load(file, map_location="cpu", weights_only=True))
    model.eval()
    if version == "scale_dialogue":
        result = {k: train.exact(model, v) for k, v in samples.items()}
        result["questions"] = challenge.score(model, seen)
        assert json.loads(json.dumps(result)) == record[seed]
    else:
        scores = compare.evaluate(model.bind, rows, seen, compare.Session(None))
        assert scores == record["policies"][seed]["rows"]
        if version == "natural_first":
            for key in ("a29", "a30"):
                print(key, seed, scores[key])
    print(file.name, "matches the saved report")
'@
$check | python - natural_first .worktrees/replay-ab
$check | python - natural_transfer .worktrees/replay-c
$check | python - scale_dialogue .
```

Expect nine matches. The script also prints the two corrections to a
kinetic energy question where a single seed succeeded. A29 keeps only
double speed, giving four times the energy. A30 keeps only triple mass,
giving three times the energy. Seed 47 solved A29 and seed 23 solved A30.
Neither solved both. Every deterministic control got both wrong.
The original input to the learned component was identical on the two
prompts. The name of the quantity being retracted changed, but the
model saw only the same anonymous symbol for each mention. Each seed
kept the same factors across the pair. These individual wins give no
evidence that the model understood which change was retracted.

Remove the extra worktrees when you are finished inspecting them.

```powershell
git worktree remove .worktrees/replay-ab
git worktree remove .worktrees/replay-c
```
