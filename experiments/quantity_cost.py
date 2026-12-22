"""Rerun ADR 0089 with frozen weights, two Python controls and the real default."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter
from unittest.mock import patch

import torch

import public_chat as public
from quantity_cached import wrap
import quantity_native
from quantity_parity import compare, load, samples
import quantity_reader as reader
import role_chat


def bench(models):
    start = perf_counter()
    engine = quantity_native.select(models)
    if engine is None:
        raise ValueError("Build and qualify this checkout first")
    setup = {"rust_ms": round(1000*(perf_counter()-start), 4)}
    controls = {}
    for name in ("seeded", "unseeded"):
        voters = load()
        start = perf_counter()
        controls[name] = [wrap(v, unseeded=name == "unseeded") for v in voters]
        setup[name+"_ms"] = round(1000*(perf_counter()-start), 4)
    checks = compare(engine, controls=controls)
    ops = dict(full=lambda t, p: reader.consensus(models, t, p),
               seeded=lambda t, p: reader.consensus(controls["seeded"], t, p),
               rust=engine.consensus)
    tasks = list(samples(False))
    timings = {k: [] for k in ops}
    for method in ops.values():
        method(*tasks[0][1:])
    for i, (_, t, p) in enumerate(tasks):
        answers = {}
        order = list(ops)
        for name in order[i % 3:] + order[:i % 3]:
            start = perf_counter()
            answers[name] = ops[name](t, p)
            timings[name].append(1000*(perf_counter()-start))
        if answers["full"] != answers["rust"]:
            raise ValueError("Changed native vote")
    return dict(setup=setup, checks=checks, replies=len(tasks),
                three_votes_ms={k: public.distribution(v) for k, v in timings.items()})


def state_replay():
    """Use the actual problem left by chat at each step, including skipped edits."""
    traces = []
    counts = dict(votes=0, with_prior=0, turns=0, corrections=0)
    native_votes = quantity_native.Native.votes

    def verify(self, text, prior):
        actual = native_votes(self, text, prior)
        expected = [model.read(text, prior) for model in self.models]
        counts["votes"] += len(actual)
        counts["with_prior"] += prior is not None
        if actual != expected:
            raise ValueError("Changed vote with actual chat prior")
        return actual

    for use_native in (False, True):
        trace = []
        with (patch.object(quantity_native.Native, "votes", verify),
              patch.object(quantity_native, "select", quantity_native.select if use_native else lambda m: None)):
            chat = role_chat.Chat()
            for name in ("quantity_dialogues", "quantity_round2"):
                scripts = json.loads((public.WEIGHTS/(name+".json")).read_bytes())
                if isinstance(scripts, dict):
                    scripts = scripts["chains"]
                for script in scripts:
                    chat.reply("reset")
                    for row in script:
                        before = chat.problems.problem
                        reply = chat.reply(row["text"])
                        session = chat.problems
                        trace.append((reply, chat.basis, repr(session.problem), session.share,
                                      session.source, session.output))
                        if use_native:
                            counts["turns"] += 1
                            counts["corrections"] += (before is not None and session.problem is not None
                                                      and session.problem != before and row["kind"] == "edit")
        traces.append(trace)
    if traces[0] != traces[1] or not counts["corrections"] or not counts["with_prior"]:
        raise ValueError("No matching live correction histories")
    return dict(**counts, trace=sha256(json.dumps(traces[0]).encode()).hexdigest())


def routed():
    old = json.loads((public.WEIGHTS/"expression_default.json").read_bytes())
    results = {}
    original = quantity_native.select
    for mode in ("full", "seeded", "rust"):
        engines = []

        def setup(models):
            if mode == "seeded":
                for m in models:
                    wrap(m)
            if mode == "rust":
                native = original(models)
                if native is None:
                    raise ValueError("Unqualified model")
                engines.append(native)
                return native
            return None

        with patch.object(quantity_native, "select", side_effect=setup):
            row = role_chat.measure(False)
        outputs = {k: v["outputs_sha256"] for k, v in row["tasks"].items()}
        if not all(outputs[k] == old["tasks"][k]["outputs_sha256"] for k in public.PINS):
            raise ValueError("Different public answers")
        if any(not ok for ok in row["retention"].values()) or row["lists"] != old["lists"]:
            raise ValueError("Changed retained scripts")
        for k, turns in row["turns"].items():
            if [t["value"] for t in turns] != [t["value"] for t in old["turns"][k]]:
                raise ValueError("Changed answer in exchange")
        results[mode] = dict(overall=row["overall"], public_outputs=outputs, setup_seconds=row["setup_seconds"],
                             scripts=row["retention"], expression_backend=row["backend"], warmup=row["warmup_correct"],
                             native_counts={k: [v["native_calls"], v["native_fallbacks"]]
                                            for k, v in row["tasks"].items()},
                             calls=sum(e.calls for e in engines), fallbacks=sum(e.fallbacks for e in engines),
                             by_task={k: v["all_replies"] for k, v in row["tasks"].items()})
        print(mode, results[mode]["overall"], flush=True)
    calls, fallbacks = results["rust"]["native_counts"]["SVAMP"]
    if calls - fallbacks < 900:
        raise ValueError("Missing native coverage across resets")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    options = parser.parse_args()
    if options.out.exists():
        raise FileExistsError(options.out)
    torch.set_num_threads(1)
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        result = dict(python=platform.python_version(), torch=str(torch.__version__),
                      receipt=sha256(quantity_native.receipt()).hexdigest(), checkpoints=public.files("default"),
                      benchmark=bench(load()))
        print(result["benchmark"], flush=True)
        result["routed"] = routed()
        result["live_corrections"] = state_replay()
    with options.out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(result, stream, sort_keys=True, indent=2)
        stream.write("\n")
