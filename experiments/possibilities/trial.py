"""Compare a Rust evaluator with independently labelled views. Run as a module."""
from copy import deepcopy
from hashlib import sha256
import json
import os
import pickle
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch

from . import checker, controls

BINARY = (controls.ROOT.parent / "rust_executor" / "target" / "release"
          / ("possibility.exe" if os.name == "nt" else "possibility"))


def encode(source):
    return ".".join([source["speaker"], source["force"], source["polarity"], *source["formula"]])


def records(case, lines, view, output):
    policy, bits, red, blue = output.split()
    accepted, deferred = [], []
    for sid, action in zip(case["sources"], policy.split(","), strict=True):
        if action == "accept":
            accepted.append(sid)
        else:
            deferred.append([sid, action])
    for item, response in (("red", red), ("blue", blue)):
        value, *witnesses = response.split(",")
        status = "forced" if value in ("true", "false") else value
        yield dict(format="possibility_record/1", manifest_sha256=controls.SOURCE,
                   case=case["id"], view=view, query=item, sources=case["sources"],
                   spans=[s["text"] for s in lines], accepted=accepted, deferred=deferred,
                   bits=bits, status=status, answer={"true": True, "false": False}.get(value),
                   witnesses=witnesses)


def evaluate(src, ask, session):
    checker.verify_readings(src)
    sources = {s["id"]: s for s in src["sources"]}
    masks = {k: ask("mask " + encode(s)) for k, s in sources.items()}
    checker.verify_sources(src, masks)
    results = []
    for case in src["cases"]:
        lines = [sources[sid] for sid in case["sources"]]
        for view in src["views"]:
            before = pickle.dumps(session)
            reply = ask(" ".join([view, *map(encode, lines)]))
            results.extend(records(case, lines, view, reply))
            controls.require(before == pickle.dumps(session), "changed chat memory")
    # No annotated reason or negative example text crosses into Rust.
    for item in src["negatives"]:
        controls.require("sources" not in item and ask("endorsed") == "refuse"
                         and ask("assumed") == "refuse", "accepted missing reading")
    checker.verify(src, masks, results)
    return masks, results


def run(src, session):
    # Launch only the developer-built executable. Keep chat state in Python.
    with subprocess.Popen([str(BINARY)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True, encoding="ascii") as worker:
        def ask(line):
            worker.stdin.write(line + "\n")
            worker.stdin.flush()
            response = worker.stdout.readline()
            controls.require(response.endswith("\n"), "missing native reply")
            return response.strip()

        masks, results = evaluate(src, ask, session)
        worker.stdin.close()
        controls.require(not worker.stdout.read() and worker.wait() == 0, "unexpected native output")
    return masks, results


def corruption_checks(src, masks, clean):
    def forbidden(line):
        raise AssertionError("Invalid reading reached the evaluator")

    stages = ("missing", "duplicate", "speaker", "force", "partition", "bits",
              "witness", "partition", "conclusion")
    caught = {}
    for i, stage in enumerate(stages, 1):
        data, rows = deepcopy(src), deepcopy(clean)
        table = {(r["case"], r["view"], r["query"]): r for r in rows}
        inputs = {s["id"]: s for s in data["sources"]}
        if i == 1:
            rows = [r for r in rows if r["case"] != "c01"]
        elif i == 2:
            rows.extend(deepcopy(rows[:4]))
        elif i == 3:
            inputs["jr"]["speaker"] = "user"
        elif i == 4:
            inputs["nr"]["force"] = "doubt"
        elif i == 5:
            table["c09", "endorsed", "blue"].update(accepted=["r", "jb"], deferred=[])
        elif i == 6:
            table["c01", "endorsed", "red"]["bits"] = "0001"
        elif i == 7:
            table["c01", "endorsed", "blue"]["witnesses"][0] = "00"
        elif i == 8:
            first = table["c09", "endorsed", "blue"]
            second = table["c09", "assumed", "blue"]
            first["view"], second["view"] = second["view"], first["view"]
        else:
            table["c07", "endorsed", "red"].update(status="forced", answer=True)
        try:
            if i in (3, 4):
                evaluate(data, forbidden, None)
            else:
                checker.verify(data, masks, rows)
        except checker.Rejected as error:
            if error.stage != stage:
                raise
            caught[f"M{i}"] = stage
        else:
            raise ValueError(f"Accepted M{i}")
    return caught


def trial():
    baseline = controls.measure()
    binary_sha256 = sha256(BINARY.read_bytes()).hexdigest()
    src = controls.load(controls.ROOT / "sources.json", controls.SOURCE)
    with TemporaryDirectory() as folder, patch.object(sys, "path", [str(controls.ROOT.parent), *sys.path]):
        from dialogue import Chat

        session = Chat(profile="standard", weights=Path(folder) / "absent.pt")
        session.reply("I run 20 miles per day.")
        controls.require("20 miles" in session._memory(), "empty sentinel")
        initial = pickle.dumps(session)
        masks, clean = run(src, session)
        repeated = run(src, session)
        controls.require(initial == pickle.dumps(session), "session changed")
    canonical = json.dumps(clean, sort_keys=True, separators=(",", ":")).encode()
    controls.require(repeated == (masks, clean), "replay changed")
    controls.require(binary_sha256 == sha256(BINARY.read_bytes()).hexdigest(), "changed binary")
    return dict(records=len(clean), records_sha256=sha256(canonical).hexdigest(),
                binary_sha256=binary_sha256, manifest_sha256=controls.SOURCE,
                labels_sha256=controls.LABELS,
                source_masks=len(masks), views_per_pass=len(clean)//2, passes=2,
                refusals=len(src["negatives"]), controls=baseline["correct"],
                rejections=corruption_checks(src, masks, clean), language_coverage=0)


if __name__ == "__main__":
    print(json.dumps(trial(), indent=2))
