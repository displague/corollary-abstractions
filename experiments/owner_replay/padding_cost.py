"""Compare two explicitly supplied trusted local builds on opened material. No installation."""
import argparse
import ctypes as c
from hashlib import sha256
from itertools import chain
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, native, plain, report
from . import live_score, observer, observer_model, observer_vote, scope_native
from . import verbs, verbs_reference, verbs_sessions


class Build:
    def __init__(self, binary):
        self.digest = sha256(binary.read_bytes()).hexdigest()
        lib = c.CDLL(str(binary.resolve(strict=True)))
        self.one = lib.corollary_choice_v1
        self.one.argtypes = [c.POINTER(native.Weights), c.POINTER(native.Sentence)]
        self.one.restype = native.Scores
        self.vote = lib.corollary_choice_vote_v1
        self.vote.argtypes = [c.POINTER(observer_vote.Weights), c.POINTER(native.Sentence)]
        self.vote.restype = observer_vote.Votes


def raw_comparison(builds, model, weights, lines):
    calls = 0
    for line in lines:
        tokens = learn.tokenize(line)
        if not 0 < len(tokens) < learn.WIDTH:
            continue
        ids, flags = learn.encode(tokens, model.vocab, model.arm)
        data = native.Sentence.from_buffer_copy(bytes(ids)+bytes(chain.from_iterable(flags)))
        a, b = (build.one(weights, data) for build in builds.values())
        if a.status or b.status or bytes(a) != bytes(b):
            raise ValueError("Changed native scores")
        calls += 1
    reader = scope_native._Scope(model, weights, builds["prefix"].one)
    return dict(identical=calls, python=scope_native.compare(reader, lines))


def check_models(builds, lines):
    stats = {}
    for arm, seed in native.PINS:
        ref = native._reference(arm, seed)
        weights = native._parameters(ref, arm, seed)
        stats[f"choice-{arm}-{seed}"] = raw_comparison(builds, ref, weights, lines)
    panel = {}
    for name, models in (("observer", observer_model.load()), ("judgment", verbs.load())):
        voters = []
        for key, model in sorted(models.items()):
            raw = b"".join(p.numpy().tobytes() for p in model.parameters())
            if len(raw) != c.sizeof(native.Weights):
                raise ValueError("Incorrect choice width")
            weights = native.Weights.from_buffer_copy(raw)
            stats[name+"-"+key] = raw_comparison(builds, model, weights, lines)
            if name == "judgment":
                voters.append((model, weights))
        if name == "judgment":
            options = dict(acts=verbs.fit.ACTS, reading=verbs.Frame)
            reference = observer_model.Panel([m for m, _ in voters], **options)
            joined = observer_vote.Weights(*(w for _, w in voters))
            panel = {k: observer_vote.Fused(reference, joined, build.vote, **options)
                     for k, build in builds.items()}
    return stats, panel


def timing(samples):
    return report.timing([dict(ns=n) for n in samples])


def paired(panels, inputs, chats=None, frozen=None):
    rounds = []
    for phase in range(3):
        elapsed = {k: [] for k in panels}
        reset = {k: [] for k in panels}
        answers = {k: [] for k in panels}
        start = {k: (p.calls, p.fallbacks) for k, p in panels.items()}
        for j, item in enumerate(inputs):
            for k in tuple(panels)[::1 if (phase+j) % 2 else -1]:
                first = perf_counter_ns()
                if chats is None:
                    response = panels[k](item)
                else:
                    response = verbs_sessions.old.batch(chats[k], item)[0]
                end = perf_counter_ns()
                if chats is not None:
                    verbs_sessions.reset(chats[k])
                    reset[k].append(perf_counter_ns()-end)
                elapsed[k].append(end-first)
                answers[k].append(response)
        if answers["full"] != answers["prefix"]:
            raise ValueError("Different timed results")
        if frozen and live_score.digest(answers["full"]) != frozen:
            raise ValueError("Different timed replies from frozen Chat")
        result = {}
        for k, panel in panels.items():
            calls, retries = panel.calls-start[k][0], panel.fallbacks-start[k][1]
            if calls != len(inputs)*(3 if chats else 1) or calls <= retries:
                raise ValueError("Different native work")
            result[k] = dict(calls=calls, retries=retries, **timing(elapsed[k]))
            if chats:
                result[k]["reset"] = timing(reset[k])
        if result["full"]["retries"] != result["prefix"]["retries"]:
            raise ValueError("Different native fallback counts")
        full, prefix = (median(elapsed[k][1:]) for k in ("full", "prefix"))
        result.update(reduction=round(1-prefix/full, 5), improved=prefix < full, target=10*prefix <= 9*full)
        rounds.append(result)
    return rounds


def run(before, after):
    from dialogue import Chat
    import expression_engine

    builds = dict(full=Build(before), prefix=Build(after))
    binaries = {k: b.digest for k, b in builds.items()}
    if binaries["full"] == binaries["prefix"] or expression_engine.backend() != "rust":
        raise ValueError("Expected different builds and working native expressions")
    prompts = verbs_reference.schedule()
    lines = sorted({s for prompt in prompts for s in prompt}) + scope_native.probes()
    stats, panels = check_models(builds, lines)
    frozen = json.loads((observer_model.fit.ROOT/"verbs_transfer.json").read_bytes())
    dictionary = verbs.Dictionary()
    # Only the numeric judgment panel is exercised in this study. Queries
    # depend on the fixed sparse reader, never the older neural voter.
    sparse = observer_model.Sparse()
    expected = frozen["methods"]["minilm"]["transcripts"]
    evidence = frozen["audit"]["minilm"]["digest"]
    chats = {}

    def unexpected(tokens):
        raise ValueError("Unexpected older observer call")

    for k, panel in panels.items():
        observer_vote.compare(panel, lines)
        candidate = verbs.Candidate(observer.Candidate(unexpected, sparse), panel, dictionary)
        chat = chats[k] = Chat(candidate=candidate)
        verbs_sessions.old.prepare(chat)
        replies, traces = zip(*(verbs_sessions.trace(chat, p) for p in prompts))
        if live_score.digest(replies) != expected or live_score.digest(traces) != evidence:
            raise ValueError("Frozen conversation drift")
    items = [learn.tokenize(s) for p in prompts for s in p[:3]]
    votes = paired(panels, items)
    sessions = paired(panels, prompts, chats, expected)
    return dict(binaries=binaries, parity=stats, prepared=votes, sessions=sessions, trace=evidence,
                replies=expected, prediction=all(r["target"] for r in votes),
                faster=all(r["improved"] for r in votes+sessions), python=sys.version.split()[0],
                torch=str(torch.__version__), threads=torch.get_num_threads())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(args.before, args.after), indent=2, sort_keys=True))
