"""Retain earlier writers, inventories, standalone prompts, controls and scripts."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import binding_reader as reader
import turn_replay as replay
import turn_score as fifth


def groups():
    histories = fifth.capture.histories()
    keys = fifth.labels(histories, fifth.old.pinned("turn_keys.json", fifth.KEY))
    return [*replay.turn_bounds.groups(), ("five", histories, keys)]


def run():
    methods, setup = reader.compose()
    earlier = json.loads((reader.ROOT/"turn_width.json").read_bytes())["results"]["turn"]
    original = json.loads((reader.ROOT/"typed_replay.json").read_bytes())["runs"]["words"]
    controls = json.loads((reader.ROOT/"turn_replay.json").read_bytes())["broader"]["full"]["controls"]
    previous = replay.old.chat.factory
    suite = replay.old.loss.whole_chat
    scripts, reference = replay.old.ROLE._scripts(reader.factory, methods["frozen"], suite)
    if scripts != original["report"]["scripts"]["candidate"]:
        raise ValueError("Different initial script results")
    archive = groups()
    prior, checks, broader = {}, {}, {}
    for name, method in methods.items():
        prior[name] = {k: replay.measure(method, lines, keys, factory=reader.factory)
                       for k, lines, keys in archive}
        checks[name] = replay.scripts(method, reference, factory=reader.factory)
        if name in ("wide", "full", "typed", "joint"):
            def factory(candidate=None):
                return reader.factory(candidate) if candidate is method else previous(candidate)
            with patch.object(replay.old.chat, "factory", factory):
                broader[name] = replay.old.replay(method)
            report = broader[name]["public"]["report"]
            if (report["scripts"]["candidate"] != checks[name]["scores"]
                    or broader[name]["controls"] != controls):
                raise ValueError("Script or control drift")
            if (report["overall"]["candidate"]["outputs_sha256"]
                    != original["report"]["overall"]["candidate"]["outputs_sha256"]
                    or broader[name]["public"]["traces"] != original["traces"]):
                raise ValueError("Standalone answers changed")
    if any(prior["wide"][k] != v for k, v in earlier["opened"].items()):
        raise ValueError("Earlier wide answers changed")
    if prior["full"] != prior["typed"] or checks["full"] != checks["typed"]:
        raise ValueError("Typed replay changed")
    for group in ("earlier", "recent", "typed"):
        for mode, row in broader["full"][group].items():
            if row["digest"] != broader["typed"][group][mode]["digest"]:
                raise ValueError("Inventory parity failed")
    return dict(fits=reader.PIN, opened=prior, scripts=checks, broader=broader, setup=setup)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), replay.plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2))
