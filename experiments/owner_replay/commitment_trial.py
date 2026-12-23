"""Compare frozen statement readouts via ordinary Chat. See COMMITMENT.md."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter
from unittest.mock import patch

import torch

from experiments import role_session
from experiments.owner_choice import plain
from . import commitment as fit, endorsement_trial as trial
from .support_repeat import SOURCE, Together


RESULTS = Path(__file__).resolve().parents[1]/"results"
PIN = "4cfdc197b4d9e29d620a9777f4d58214bc291022b3553d8b0a22f2cecc9435eb"
NEW = "detour"


def verify(directory=RESULTS/"commitments"):
    raw = (RESULTS/"commitment_fit.json").read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Changed ledger")
    ledger = json.loads(raw)
    rows = ledger["weights"]
    expected = {"-".join((s, m, a)) for s in (*fit.OPENED, "both") for m in fit.MODES for a in fit.ARMS}
    if (set(rows) != expected or {p.name for p in directory.iterdir()} != {k+".pt" for k in rows}
            or len({row["sha256"] for row in rows.values()}) != len(expected)):
        raise ValueError("Unexpected commitment roster")
    for name, record in rows.items():
        path = directory/(name+".pt")
        if (path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1
                or path.stat().st_size != record["bytes"]
                or sha256(path.read_bytes()).hexdigest() != record["sha256"]):
            raise ValueError("Changed checkpoint")
    return ledger


def audit():
    cohorts = {}
    for name in (*fit.OPENED, NEW):
        stories = trial.stories(name)
        rows = [tuple(fit.mask(lines[story["index"]])[0]) for story in stories
                for lines in trial.histories(story)]
        cohorts[name] = set(rows)
    pairs = [(fit.OPENED[0], fit.OPENED[1]), *((s, NEW) for s in fit.OPENED)]
    return dict(unique={n: len(s) for n, s in cohorts.items()},
                overlap={a+"-"+b: len(cohorts[a] & cohorts[b]) for a, b in pairs},
                test=trial.check(NEW), pins={s: trial.COHORTS[s] for s in cohorts},
                setup_turns=2*sum(len(row["lines"]) for row in trial.stories(NEW)))


def load_all():
    verified = verify()
    start = perf_counter()
    encoder = fit.role_vectors.Encoder()
    if verified["encoder"] != encoder.info or str(torch.__version__) != verified["torch"]:
        raise ValueError("Changed environment")
    loads = dict(encoder_ms=round((perf_counter()-start)*1000, 4))
    predictors = {}
    for key, receipt in verified["weights"].items():
        start = perf_counter()
        raw = (RESULTS/"commitments"/(key+".pt")).read_bytes()
        predictors[key] = fit.Predictor(raw, key, receipt, encoder)
        loads[key] = round((perf_counter()-start)*1000, 4)
    return predictors, loads


def chat(predictors, loads):
    from dialogue import Chat
    import expression_engine
    from . import support, scope_sparse, stance_native

    reader = support.Reader(scope_sparse.Sparse())
    start = perf_counter()
    panel = stance_native.Panel("native")
    loads["panel_ms"] = round((perf_counter()-start)*1000, 4)
    controls = dict(default=None, accept=lambda s: True, length=lambda s: len(s.split()) <= 8, panel=panel)
    old = trial.crossed.scripts(Chat)
    methods = {}
    for name, classify in {**controls, **predictors}.items():
        def factory():
            if classify is None:
                return Chat()
            selected = None if name == "accept" else classify
            return Chat(candidate=support.Candidate(reader, identify=Together(), endorsed=selected))

        def run(lines, q):
            return trial.scope_eval.chat_request(factory, lines, q)

        origin = name.split("-")[0]
        if origin in fit.OPENED:
            target, = set(fit.OPENED)-{origin}
        else:
            target = NEW
        result = dict(cohort=target, outcome=trial.evaluate(run, target),
                      classification=trial.classify(classify, target) if classify else None)
        if target == NEW:
            previous = trial.study.evaluate(run, **SOURCE)
            result.update(previous=previous["total"], previous_digest=previous["digest"],
                          changed=trial.crossed.regressions(old, trial.crossed.scripts(factory)))
        methods[name] = result
        print(name, file=sys.stderr, flush=True)
    return dict(methods=methods, audit=audit(), loads=loads, manifest=PIN,
                native=panel.validation, projections=panel.calls, retries=panel.fallback,
                scripts=len(old), expressions=expression_engine.backend(), torch=str(torch.__version__),
                python=sys.version.split()[0], threads=torch.get_num_threads())


def public(predictor):
    # The word-difference arm is fixed before reading any detour result.
    from dialogue import Chat
    import expression_engine
    import whole_chat
    from . import support, scope_sparse
    candidate = support.Candidate(support.Reader(scope_sparse.Sparse()), identify=Together(),
                                  endorsed=predictor)
    result = role_session._run(candidate, Chat, whole_chat)
    return dict(**result, method="both-words-difference", manifest=PIN, torch=str(torch.__version__),
                expressions=expression_engine.backend(), threads=torch.get_num_threads())


def run(mode):
    if mode == "verify":
        rows = verify()["weights"]
        return dict(files=len(rows), bytes=sum(v["bytes"] for v in rows.values()))
    if mode == "audit":
        return audit()
    if mode == "reference":
        return trial.reference(NEW)
    if mode == "public":
        key = "both-words-difference"
        row = verify()["weights"][key]
        p = fit.Predictor((RESULTS/"commitments"/(key+".pt")).read_bytes(), key, row, None)
    else:
        models, loads = load_all()
    # Load the encoder before exposing the project's tokenizers.py on sys.path.
    with patch.object(sys, "path", [str(RESULTS.parent), *sys.path]):
        return public(p) if mode == "public" else chat(models, loads)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "audit", "reference", "chat", "public"))
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        result = run(parser.parse_args().mode)
    print(json.dumps(result, indent=2, sort_keys=True))
