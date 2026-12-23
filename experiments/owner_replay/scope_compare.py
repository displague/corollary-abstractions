"""Run every registered offline candidate through Chat. No benchmark-specific route."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

from experiments.owner_choice import plain
from . import in_chat, inventory, scope_eval, scope_native, scope_sparse
from .session import Panel


def factory(model, sparse):
    from dialogue import Chat

    def create():
        return Chat(candidate=inventory.Candidate(model, sparse))
    return create


def panel(models, sparse):
    yield "default", in_chat.make_factory(None, False)
    yield "previous", in_chat.make_factory(Panel(), True)
    yield "sparse", factory(None, sparse)
    for key, model in models.items():
        yield key, factory(model, None)
        if model.arm == "words":
            yield "hybrid-" + key.split("-")[1], factory(model, sparse)


def compare(models, sparse, retention):
    history = None
    results = {}
    for name, create in panel(models, sparse):
        def run(lines, question):
            return scope_eval.chat_request(create, lines, question)
        rows = dict(fresh=scope_eval.evaluate(run), opened=scope_eval.evaluate(run, blind=False))
        if retention:
            rows["retained"], traces = in_chat.regressions(create, history)
            if history is None:
                history = traces
        results[name] = rows
        print("Finished", name, file=sys.stderr, flush=True)
    return results


def parity(models):
    lines = [line for story in scope_eval.read("scope_blind")
             for line in (*story["lines"], story["limit"], story["now"])]
    return {key: scope_native.compare(m, lines) for key, m in models.items()}


def suite():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    torch.set_num_threads(1)
    start = perf_counter_ns()
    models = scope_native.load_all()
    native_ms = (perf_counter_ns() - start)/1e6
    start = perf_counter_ns()
    sparse = scope_sparse.Sparse()
    sparse_ms = (perf_counter_ns() - start)/1e6
    result = compare(models, sparse, True)
    calls = {k: dict(calls=m.calls, retries=m.fallbacks, qualification=m.qualification)
             for k, m in models.items()}
    measured = parity(models)
    return dict(native_load_ms=round(native_ms, 4), sparse_fit_ms=round(sparse_ms, 4),
                sparse=sparse.metadata, training_only=scope_sparse.diagnostics(),
                torch=str(torch.__version__), python=sys.version.split()[0], calls=calls,
                fresh_parity=measured, methods=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    with plain.offline(), torch.inference_mode():
        data = suite()
    with args.out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(data, stream, sort_keys=True, indent=2)
        stream.write("\n")
