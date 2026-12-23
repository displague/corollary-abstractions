"""Compare all proposal batches on the sealed writer and repeat complete sessions."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import binding_capture as capture
import turn_measure as previous
from binding_reader import fit, native, load, choose, Policy, PIN, chat, wide


def inputs(histories):
    """Include every eligible memory rank, even where Chat may answer earlier."""
    for history in histories:
        for i, raw in enumerate(history):
            options = list(wide.candidates(history[max(0, i-4):i], raw, wide.SLOTS))
            if options:
                query = fit.base.tokens(raw)
                yield chat.choose(options, query)[2], query


def panels():
    cases = list(inputs(capture.histories()))
    library = chat.study.chat.typed.expression_engine.BINARY
    forms = fit.base.mention_ewt.verb_forms()
    vocab, models = load()
    results = {}
    for arm, readers in models.items():
        batches = [fit.proposals(a, b, vocab, forms, arm) for a, b in cases]
        comparison = native.measure(readers, library, batches)
        typed = native.typed(readers)
        active = Policy(arm, None, None, infer=native.qualify(readers, library), reference=typed, close=[0])
        baseline = Policy(arm, None, None, infer=typed)
        selected = Counter()
        for batch in batches:
            a, _ = choose(active, batch)
            b, _ = choose(baseline, batch)
            if a != b:
                raise ValueError("Different pair after guarding the mean")
            selected[str(a)] += 1
        if len(selected.keys()-{"None"}) < 2:
            raise ValueError("No variation across proposals")
        results[arm] = dict(**comparison, choices=selected, close=active.close[0])
    return dict(panels=results, sources=fit.digest(cases), library_sha256=sha256(library.read_bytes()).hexdigest())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Supply the sealed local session file")
    torch.set_num_threads(1)
    with torch.inference_mode(), capture.plain.offline():
        costs = previous.sessions(capture, extra=lambda p: dict(recomputed=p.infer.recomputed, close=p.close[0]))
        print(json.dumps(dict(fits=PIN, inputs=capture.INPUT, **panels(), **costs),
                         indent=2, sort_keys=True, allow_nan=False))
