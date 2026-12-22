"""Rebuild the six post-release models in an empty directory, leaving tracked results intact."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
from unittest.mock import patch

from . import learn


def install(directory, *, copy=False):
    directory.mkdir(parents=True, exist_ok=False)
    with patch.object(learn, "DIRECTORY", directory / "choice-readers"):
        learn.main()
    expected = json.loads((learn.DIRECTORY.parent / "choice_training.json").read_bytes())
    rebuilt = json.loads((directory / "choice_training.json").read_bytes())
    for field in ("training_sha256", "draws", "training_statement_collisions", "checkpoints"):
        if expected[field] != rebuilt[field]:
            raise ValueError(f"Unmatched {field}. Keep the new fit separate.")
    print("All six files match the frozen checksums.")
    if copy:
        learn.DIRECTORY.mkdir(parents=True, exist_ok=True)
        for filename, row in expected["checkpoints"].items():
            target = learn.DIRECTORY / filename
            if target.exists() and sha256(target.read_bytes()).hexdigest() != row["sha256"]:
                raise FileExistsError(target)
        for filename in expected["checkpoints"]:
            target = learn.DIRECTORY / filename
            if not target.exists():
                with (directory / "choice-readers" / filename).open("rb") as src, target.open("xb") as dst:
                    shutil.copyfileobj(src, dst)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="A new directory outside the checkout")
    parser.add_argument("--install", action="store_true", help="Copy only exact, absent weights")
    args = parser.parse_args()
    install(args.directory, copy=args.install)
