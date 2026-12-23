"""Opened diagnostic only. Supply the two units to locate loss of ownership evidence."""
import json
import re
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))

import contrast_scores as contrast
import deferred_chat as chat
import deferred_reader as reader
import deferred_scores as scores

INPUT_UNITS = "skeins crates tiles bracelets seeds stamps packets tokens labels spools posters seedlings".split()


def assignments(models, line):
    if line is None:
        return ()
    if models is None:
        return tuple(sorted(zip(line.names, (n.value for n in line.numbers))))
    result = reader.vote(models, line)
    if result.kind != "hold":
        return ()
    return tuple(sorted((scores.owner(owner), n.value) for n, owner in result.links))


def report(items, keys):
    codes = "".join("u" if not links else "p" if len(links) < 2 else
                    "c" if links == tuple(sorted(key["owners"].items())) else "w"
                    for links, key in zip(items, keys, strict=True))
    return dict(codes=codes, exact=codes.count("c"), wrong=codes.count("w"), omitted=codes.count("u"),
                partial=codes.count("p"), complete=sum(codes[i:i+2] == "cc" for i in range(0, 24, 2)),
                same_pairs=[i//2+1 for i in range(0, 24, 2) if items[i] == items[i+1]])


def audit():
    scores.seals()
    messages, keys, _ = contrast.load()
    models = chat.readers(expanded=True)
    ids = []
    panels = {"order": None, "expanded": models}
    panels.update({str(seed): (m,) for seed, m in zip(reader.SEEDS, models, strict=True)})
    results = {name: [] for name in panels}
    unavailable = []
    for i, (history, key) in enumerate(zip(messages, keys, strict=True)):
        source = INPUT_UNITS[i//2]
        if not all(source in re.findall("[a-z]+", s.casefold())
                   for s in history[:2]):
            raise ValueError("Wrong supplied input unit")
        line = reader.scan(history[1], (source, key["unit"]))
        if not line:
            unavailable.append(i+1)
        ids.append(reader.encode(line, models[0].vocab) if line else None)
        for name, panel in panels.items():
            results[name].append(assignments(panel, line))
    return dict(questions=contrast.INPUT, labels=contrast.LABELS, expanded=chat.EXPANDED,
                unavailable=unavailable,
                collisions=[i//2+1 for i in range(0, 24, 2) if ids[i] and ids[i] == ids[i+1]],
                panels={name: report(links, keys) for name, links in results.items()})


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")):
        print(json.dumps(audit(), indent=2, sort_keys=True))
