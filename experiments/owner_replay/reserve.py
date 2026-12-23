"""Evaluate injected fallback readers across complete sessions. See RESERVE.md."""
import argparse
import json
import sys
from time import perf_counter
from unittest.mock import patch

import torch

from . import commitment_trial as prior, endorsement_trial as trial, scope_sparse, support
from . import stance_native
from .support_repeat import SOURCE, Together
from experiments import role_session
from experiments.owner_choice import plain


class Reserve(support.Candidate):
    fallback_only = True


class Agreement:
    def __init__(self, first, second):
        self.first, self.second = first, second

    def __call__(self, text):
        a, b = self.first(text), self.second(text)
        return a if type(a) is bool and a is b else None


def variants(models, panel):
    words = models["both-words-ordinary"]
    return dict(accept=None, words=words, token=models["both-token-ordinary"], panel=panel,
                agree=Agreement(words, panel))


def snapshot(chat, candidate, which):
    def request(lines, q):
        return trial.scope_eval.chat_request(lambda: chat(candidate=candidate()), lines, q)
    return trial.evaluate(request, which)


def run(models, *, public):
    from dialogue import Chat
    import expression_engine
    import whole_chat

    clock = perf_counter()
    panel = stance_native.Panel("native")
    reader = support.Reader(scope_sparse.Sparse())
    load_ms = (perf_counter()-clock)*1000
    methods = {}
    for name, predict in variants(models, panel).items():
        def candidate(cls=Reserve):
            return cls(reader, identify=Together(), endorsed=predict)

        if public:
            methods[name] = role_session._run(candidate(), Chat, whole_chat)
        else:
            def run_old(lines, q):
                return trial.scope_eval.chat_request(lambda: Chat(candidate=candidate()), lines, q)

            previous = trial.study.evaluate(run_old, **SOURCE)
            methods[name] = dict(detour=snapshot(Chat, candidate, "detour"),
                                 assent=snapshot(Chat, candidate, "assent"),
                                 early=snapshot(Chat, lambda: candidate(support.Candidate), "assent"),
                                 previous=previous["total"], previous_digest=previous["digest"],
                                 classification=trial.classify(predict, "assent") if predict else None)
        print(name, file=sys.stderr, flush=True)
    if not public:
        methods["default"] = dict(assent=snapshot(Chat, lambda: None, "assent"))
    return dict(methods=methods, native=panel.validation, projections=panel.calls, retries=panel.fallback,
                panel_and_property_ms=round(load_ms, 4),
                pins={s: trial.COHORTS[s] for s in (*prior.fit.OPENED, prior.NEW)}
                if public else trial.COHORTS, manifest=prior.PIN,
                torch=str(torch.__version__), python=sys.version.split()[0], expressions=expression_engine.backend(),
                threads=torch.get_num_threads())


def audit():
    masked = {}
    for cohort in (*prior.fit.OPENED, "detour", "assent"):
        masked[cohort] = {tuple(prior.fit.mask(lines[s["index"]])[0]) for s in trial.stories(cohort)
                          for lines in trial.histories(s)}
    test = masked.pop("assent")
    return dict(unique=len(test), overlap={s: len(v & test) for s, v in masked.items()},
                turns=2*sum(len(s["lines"]) for s in trial.stories("assent")), checks=trial.check("assent"))


def main(mode):
    if mode == "reference":
        return trial.reference("assent")
    models, loads = prior.load_all()
    with patch.object(sys, "path", [str(prior.RESULTS.parent), *sys.path]):
        result = run(models, public=mode == "public")
    result["loads"] = loads
    if mode == "chat":
        result["audit"] = audit()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("chat", "public", "reference"))
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        result = main(parser.parse_args().mode)
    print(json.dumps(result, indent=2, sort_keys=True))
