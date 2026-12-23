"""Measure a complete reset and check source histories. See REFRESH.md."""
import json
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain, report
from . import live, live_score, observer_model, observer_reference, observer_sessions, observer_vote, vote_cost


def reconstruct():
    """Prior scale_laws.laws implementation. No comparison cache or cloning cost."""
    import scale_laws as scale
    nodes = {}
    for domain in ("physics", "chemistry", "geometry", "differential_geometry"):
        corpus = json.loads((scale._DATA / domain / "nodes.json").read_text(encoding="utf-8"))
        for node in corpus["statement_nodes"]:
            sid = node["statement_id"]
            if sid in scale._NAMES:
                if sid in nodes:
                    raise ValueError(f"duplicate statement {sid}")
                nodes[sid] = node
    return tuple(scale._compile(nodes[sid]) for sid in scale._NAMES)


def summarize(samples):
    return report.timing([dict(ns=n) for n in samples])


def compare(rows, factory, expected):
    from dialogue import Chat
    import scale_chat
    import scale_laws

    loaders = {"rebuild": reconstruct, "refresh": scale_laws.laws}
    chats = {}
    for k, loader in loaders.items():
        with patch.object(scale_chat, "laws", loader):
            chat = chats[k] = Chat(candidate=factory())
            answers, trace = observer_sessions.inspect_chat(chat, rows)
            if (live_score.digest(answers) != expected["methods"]["linked"]["transcripts"]
                    or live_score.digest(trace) != expected["observation"]["linked"]["digest"]):
                raise ValueError("Changed reply or evidence")
    prompts = list(live.schedule(rows))
    trials = []
    for phase in range(3):
        data = {k: dict(reset=[], loader=[], total=[]) for k in loaders}
        selected = None

        def measure():
            start = perf_counter_ns()
            result = loaders[selected]()
            data[selected]["loader"].append(perf_counter_ns()-start)
            return result

        outputs = {k: [] for k in loaders}
        hits = scale_laws._from_sources.cache_info().hits
        with patch.object(scale_chat, "laws", measure):
            for i, lines in enumerate(prompts):
                for selected in tuple(loaders)[::1 if (phase+i) % 2 else -1]:
                    chat = chats[selected]
                    start = perf_counter_ns()
                    answer, _ = observer_sessions.batch(chat, lines)
                    reset = perf_counter_ns()
                    observer_sessions.reset(chat)
                    end = perf_counter_ns()
                    data[selected]["reset"].append(end-reset)
                    data[selected]["total"].append(end-start)
                    outputs[selected].append(answer)
        if scale_laws._from_sources.cache_info().hits-hits != len(prompts):
            raise ValueError("Unexpected refresh count")
        trial = {}
        for k, readings in data.items():
            if (len(readings["loader"]) != len(prompts)
                    or live_score.digest(outputs[k]) != expected["methods"]["linked"]["transcripts"]):
                raise ValueError("Unexpected work or output")
            trial[k] = {name: summarize(times) for name, times in readings.items()}
            trial[k]["fraction"] = round(sum(readings["loader"])/sum(readings["reset"]), 5)
        trial["lower"] = all(trial["refresh"]["reset"][m] <= .7*trial["rebuild"]["reset"][m]
                             for m in ("median_ms", "p95_ms"))
        trials.append(trial)
    return dict(trials=trials, trace=expected["observation"]["linked"]["digest"],
                answers=expected["methods"]["linked"]["transcripts"])


def run():
    import expression_engine
    import scale_laws
    if expression_engine.backend() != "rust":
        raise ValueError("Missing native expressions")
    factory = observer_vote.Factory()
    if not isinstance(factory.panel, observer_vote.Fused):
        raise ValueError("Missing native vote")
    laws = reconstruct()
    cold = []
    for _ in range(32):
        scale_laws._from_sources.cache_clear()
        start = perf_counter_ns()
        checked = scale_laws.laws()
        cold.append(perf_counter_ns()-start)
        if checked != laws:
            raise ValueError("Changed scale laws")
    comparisons = {}
    for name, rows in (("previous", live.read("live_blind.json", live.INPUTS)),
                       ("fresh", observer_reference.rows())):
        expected = json.loads((observer_model.fit.ROOT/("observer_"+name+".json")).read_bytes())
        comparisons[name] = compare(rows, factory, expected)
    trials = [t for value in comparisons.values() for t in value["trials"]]
    if factory.panel.calls <= factory.panel.fallbacks:
        raise ValueError("No native work")
    return dict(checks=vote_cost.retention(), prediction=all(t["rebuild"]["fraction"] > .60 for t in trials),
                faster=all(t["lower"] for t in trials), cold=summarize(cold),
                calls=factory.panel.calls, retries=factory.panel.fallbacks,
                ledger=observer_model.PIN, python=sys.version.split()[0],
                torch=str(torch.__version__), threads=torch.get_num_threads(), **comparisons)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(), indent=2, sort_keys=True))
