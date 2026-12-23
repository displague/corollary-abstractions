"""Regression, throughput and full Chat results on the four established tasks."""
import argparse
import json
from time import perf_counter_ns

import torch

import inventory_loss as loss
import inventory_panels as panels
from owner_choice import plain


def replay(arm):
    models, accelerated, setup = panels.build(arm)
    start = perf_counter_ns()
    index = loss.noun_facts.load()
    setup["index_ms"] = (perf_counter_ns()-start)/1e6
    opened = [(raw, answer) for _, raw, answer in loss.CASES]
    public = loss.public_chat.cases("object_counting")
    judges = {f"words-{m.seed}": m for m in models}
    direct = loss.inventory_trial.evaluate(opened, judges, index, paired=True)
    benchmark = loss.inventory_trial.evaluate(public, judges, index)
    parity = panels.native.parity(models, accelerated, [x for x, _ in public+opened])
    if arm == "original":
        for key, rows in (("fresh", direct), ("public", benchmark)):
            saved = loss.frozen()[key]
            if any(saved[k] != v for k, v in rows.items()):
                raise ValueError("Previous count controls changed")
    through = {}
    for name, fits in (("torch", models), ("rust", accelerated)):
        candidate = loss.Candidate(fits, index)
        calls = [(m.calls, m.fallbacks) for m in accelerated]
        through[name] = dict(chat=loss.opened(candidate),
                             public=loss.role_session._run(candidate, loss.Chat, loss.whole_chat))
        if name == "rust":
            through[name]["usage"] = [dict(calls=m.calls-c, retries=m.fallbacks-f)
                                     for m, (c, f) in zip(accelerated, calls, strict=True)]
    a, b = through["torch"], through["rust"]
    u, v = a["public"], b["public"]
    if (a["chat"] != b["chat"] or u["scripts"] != v["scripts"]
            or any(u["overall"][m]["outputs_sha256"] != v["overall"][m]["outputs_sha256"]
                   for m in ("default", "candidate"))):
        raise ValueError("Changed answers in Rust")
    return dict(arm=arm, pins=panels.PINS, prior=loss.RECEIPT, setup=setup,
                inventory=direct, counting=benchmark, parity=parity, through=through)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=panels.ARMS)
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(replay(parser.parse_args().arm), sort_keys=True, indent=2))
