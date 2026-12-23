"""Compare all five sets of new weights on the same ranked candidate inputs."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from inquiry_capture import chat, histories, plain, reader
from inquiry_reader import fit, native
import event_capture
import event_followup
import observation_capture


def selected(schedules):
    for group in schedules:
        for lines in group:
            for i, raw in enumerate(lines):
                candidates = list(chat.study.observations(lines[:i], raw))
                if candidates:
                    query = fit.tokens(raw)
                    source = chat.choose(candidates, query)[2]
                    if len(query)+len(source) < fit.reader.WIDTH:
                        yield source, query


def check(arm, models, pairs, common, library):
    words = [fit.prepared(a, b, common, arm)[0] for a, b in pairs]
    typed, rust = native.typed(models), native.qualify(models, library)
    expected, drift = native._reference(models, words, rust)
    paths = [("typed", typed), ("native", rust)]
    rounds = [native._round(paths, words, expected, phase, 2) for phase in range(3)]
    if rust.calls != 6*len(words) or not 0 <= rust.fallbacks < rust.calls:
        raise ValueError("Missing gate calls")
    allowed = sum(sum(row) >= 2 for row in expected)
    if not 0 < allowed < len(words):
        raise ValueError("Vacuous majority")
    return dict(cases=len(words), votes=fit.digest(expected), inputs=fit.digest(words),
                allowed=allowed,
                yes=sum(map(sum, expected)), no=3*len(words)-sum(map(sum, expected)),
                drift=drift, calls=rust.calls, retries=rust.fallbacks, rounds=rounds)


def run():
    common, panels = reader.load()
    sources = list(selected((event_capture.pairs(), event_followup.pairs(),
                             observation_capture.schedule(), histories())))
    library = chat.study.chat.typed.expression_engine.BINARY
    reports = {name: check(name, fits, sources, common, library) for name, fits in panels.items()}
    if any(not r["yes"] or not r["no"] for r in reports.values()):
        raise ValueError("Vacuous admission comparison")
    return dict(weights=reader.PIN, sources=fit.digest(sources), library_sha256=sha256(library.read_bytes()).hexdigest(),
                fits=reports)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
