"""Run by path in the isolated ADR 0165 checkout with its two earlier receipts."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

import native_write_trial as native


def profile(logs, *, verify=False):
    root = Path.cwd().resolve()
    if root == Path(__file__).resolve().parents[1]:
        raise ValueError("Use an isolated validation checkout")
    previous = json.loads((logs/"native-write-forward.json").read_bytes())
    with patch.object(sys, "path", [str(root/"scripts"), *sys.path]):
        import write_stage as writer
        import validation_trial as validation
    if validation.RUNTIME_ROOT != root or validation.writer is not writer:
        raise ValueError("Mixed validation modules")

    source = Path(validation.__file__)
    version = sha256(source.read_bytes()).hexdigest()
    worker = validation.Worker(True, verify=verify)
    with patch.object(writer, "_validate_data", worker.validate_data):
        trial = native.profile(logs)
    for name in ("baseline_sha256", "binary_sha256", "native_calls", "calls", "above", "single"):
        if trial[name] != previous[name]:
            raise ValueError(f"Changed comparison {name}")
    if len(worker.samples) != trial["calls"]["validation"]:
        raise ValueError("Untracked validation")
    names = [name for _, name in validation.GLOBAL_CHECKS]
    if any(not s.get("fallback") and (s["global_order"] != names
           or any(s["calls"].get(name) != 1 for name in names)) for s in worker.samples):
        raise ValueError("Incomplete global validation")
    if verify and any("matched_seconds" not in s for s in worker.samples):
        raise ValueError("Missing matched subprocess")
    if sha256(source.read_bytes()).hexdigest() != version:
        raise ValueError("Changed validator during measurement")
    trial.update(driver="native shapes and guarded local validation", validation=worker.samples,
                 validator_sha256=version)
    return trial


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("logs", type=Path)
    parser.add_argument("--verify", action="store_true", help="repeat every invocation with the CLI")
    arguments = parser.parse_args()
    print(json.dumps(profile(arguments.logs.resolve(), verify=arguments.verify),
                     indent=2, allow_nan=False))
