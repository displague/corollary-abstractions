"""Load signed-off training receipts for the context experiment."""
from hashlib import sha256
import json
from time import perf_counter_ns

import expression_engine
import inventory_context as fit
import inventory_loss as loss
import inventory_native as native
import inventory_reader as reader


PINS = {
    "repeat": "52f5c3044d87a07b3d809b1bf04f44d2c37a170abba17d5c5e2f0bd404463590",
    "diverse": "407a15dfe63635d9ffafccd5195fffe0dc5cf1e8409d065336c96ebd051de47e",
    "masked": "8aa94c733ad023869aad715c4e85080f8985d61868aec4f8f7bf4a5f2e5b3364"
}
ARMS = ("original", *fit.ARMS)


def load(arm, root=fit.DIRECTORY):
    if arm == "original":
        return loss.load(loss.frozen())
    raw = (fit.DIRECTORY.parent/f"inventory_context_{arm}.json").read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != PINS[arm]:
        raise ValueError("Changed inventory ledger")
    manifest = json.loads(raw)
    folder = root/arm
    keys = [f"words-{s}" for s in reader.SEEDS]
    if (manifest["arm"] != arm or manifest["source"] != fit.digest(list(fit.examples(arm)))
            or manifest["contexts"] != fit.PIN or set(manifest["weights"]) != set(keys)
            or {p.name for p in folder.iterdir()} != {k+".pt" for k in keys}):
        raise ValueError("Changed training or roster")
    result = []
    for key, seed in zip(keys, reader.SEEDS, strict=True):
        path = folder/(key+".pt")
        if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError("Invalid checkpoint path")
        meta = manifest["weights"][key]
        payload = path.read_bytes()
        if len(payload) != meta["bytes"] or sha256(payload).hexdigest() != meta["sha256"]:
            raise ValueError("Changed inventory weights")
        model = reader.load(path, seed, False)
        if sum(p.numel() for p in model.parameters()) != meta["parameters"]:
            raise ValueError("Wrong model size")
        result.append(model.requires_grad_(False))
    return tuple(result)


def build(arm):
    if expression_engine.backend() != "rust":
        raise ValueError("Need the approved local release library")
    start = perf_counter_ns()
    models = load(arm)
    split = perf_counter_ns()
    accelerated = tuple(native.qualify(m, expression_engine.BINARY) for m in models)
    return models, accelerated, dict(load_ms=(split-start)/1e6,
                                     qualify_ms=(perf_counter_ns()-split)/1e6)
