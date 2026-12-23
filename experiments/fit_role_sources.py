"""Repeat the screened source sensitivity. See ROLE-SOURCES.md."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from random import Random

import torch

import fit_roles
import role_data
import role_mawps


BASE = "5c81791cd87ce851976b1e406db5d62fab3248b277888f8e44150ee867fd71a9"
SOURCES = {"third": "d2cd345799a158dd09dfe80a71378295401f0585bfdada185a25fd54b72198f6",
           "half": "00b63e07e1715cf024500918dae902ecca64bf662b7edccac186130d1dba9dc0"}
ARMS = {"third": ("linked", "zero", "context"), "half": ("linked",)}


def mixture(original, source):
    if len(original) != 7204 or not source:
        raise ValueError("Unexpected sources")
    rng = Random(1223)
    result = []
    for rows, width in ((original[:3600], 3), (original[3604:], 4)):
        groups = [rows[i:i+width] for i in range(0, len(rows), width)]
        for group in rng.sample(groups, len(groups)//2):
            result.extend(group)
    result.extend(original[3600:3604])
    while len(result) < 7204:
        result.extend(rng.sample(source, min(len(source), 7204-len(result))))
    # Do not let duplicates teach conflicting targets.
    labels = {}
    for raw, program in result:
        key = role_data.project(raw)[0]
        if labels.setdefault(key, program) != program:
            raise ValueError("Label conflict")
    return result


def data(name):
    original, baseline = role_data.dataset()
    extra, audit = role_mawps.dataset(strict=name == "third")
    if baseline["train_sha256"] != BASE or audit["train_sha256"] != SOURCES[name]:
        raise ValueError("Source changed")
    rows = mixture(original, extra)
    return rows, dict(screen=name, original=BASE, extra=audit, total=len(rows),
                      train_sha256=sha256(json.dumps(rows).encode()).hexdigest())


def run(root):
    root.mkdir(parents=True, exist_ok=False)
    for name, arms in ARMS.items():
        rows, audit = data(name)
        print(name, len(rows), audit["train_sha256"], flush=True)
        result = fit_roles.fit(rows, root/name, audit, arms=arms)
        with (root/(name+".json")).open("x", encoding="utf8", newline="\n") as stream:
            json.dump(result, stream, indent=2, sort_keys=True)
            stream.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_directory", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    run(args.new_directory)
