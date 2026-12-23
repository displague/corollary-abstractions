"""Key-free capture on ordinary histories. All readers see the same user messages."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import observation_chat as study
from event_replay import capture, chat, grade, loss, old, plain


INPUT = "7c6610945901bcb5d8e47a5d1ad3f54b50d8d2e6c79c229bd7251af163cf1abf"
READERS = ("plain", "symbolic", "frozen", "both", *study.ARMS, "native")


def schedule():
    rows = old.pinned("observation_blind.json", INPUT)
    if (len(rows) != 32 or any(not 2 <= len(r) <= 5 or any(not s.strip() for s in r) for r in rows)
            or len({tuple(r) for r in rows}) != len(rows)):
        raise ValueError("Incomplete or repeated histories")
    return rows


def methods(*, legacy=False):
    library = chat.typed.expression_engine.BINARY
    start = perf_counter_ns()
    arms, _ = chat.methods(library)
    arms.update(chat.comparisons(arms))
    split = perf_counter_ns()
    models = study.methods(arms, legacy=legacy)
    linked = models["linked"]
    models["native"] = replace(linked, align=study.fit.links.qualify(library, linked.forms))
    models.update(frozen=arms["frozen"], both=arms["both"])
    return models, dict(previous_ms=(split-start)/1e6, observations_ms=(perf_counter_ns()-split)/1e6)


def build():
    methods_by_name, setup = methods()
    start = perf_counter_ns()
    readers = {k: study.factory(v) for k, v in methods_by_name.items()}
    readers["plain"] = study.factory()
    readers["symbolic"] = chat.typed.source.factory(capture.load()[0]["symbolic"])
    for reader in readers.values():
        reader._load()
        reader.problems._models()
        if reader.profile != "reuse" or reader.reader != "loaded" or reader.problems.status != "loaded":
            raise ValueError("Missing ordinary reader")
        reader.reply(loss.whole_chat.QUESTION)
    setup["warmup_ms"] = (perf_counter_ns()-start)/1e6
    return readers, setup


def environment(reader, lines, *, erase):
    """Replay after replacing spoken text or clearing the entire session."""
    reader.reply("reset")
    for user in lines[:-1]:
        reader.reply(user)
        if not erase:
            reader.recent = [(s, "Taz filed 827 papers and lost 405.") for s, _ in reader.recent]
    if erase:
        reader.reply("reset")
        if reader.recent or not loss.whole_chat.cleared(reader):
            raise ValueError("Failed reset")
    last = reader.reply(lines[-1])
    return last, reader.basis, reader.candidate.trace


def run():
    histories = schedule()
    readers, setup = build()
    method = readers["native"].candidate.method
    engine = method.base.arithmetic.encoder
    calls = retries = 0
    runs = {}
    for mode, rows in (("split", histories), ("removed", [[r[-1]] for r in histories])):
        result = {k: [] for k in READERS}
        for i, lines in enumerate(rows):
            j = i % len(READERS)
            for name in READERS[j:]+READERS[:j]:
                before = engine.calls, engine.fallbacks
                result[name].append(capture.session(readers[name], lines))
                if name == "native":
                    calls += engine.calls-before[0]
                    retries += engine.fallbacks-before[1]
        for name in ("native", "typed"):
            capture.equal_runs(result["linked"], result[name])
        runs[mode] = result
    for i, lines in enumerate(histories):
        for erase in (False, True):
            row = runs["removed" if erase else "split"]["linked"][i]
            expected = row["replies"][-1], row["basis"], row["traces"][-1]
            if environment(readers["linked"], lines, erase=erase) != expected:
                raise ValueError("Reset or assistant replacement changed evidence")
    return dict(inputs=INPUT, fits=study.PIN, runs=runs, setup=setup, interventions=len(histories),
                links=dict(calls=method.align.calls, retries=method.align.fallbacks),
                arithmetic=dict(calls=calls, retries=retries))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "anonymous", "digest"))
    parser.add_argument("folder", type=Path, nargs="?")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        if args.action == "run":
            result = run()
        else:
            fn = grade.trial.anonymous if args.action == "anonymous" else grade.trial.digest
            result = fn(*grade.trial.load(args.folder))
        print(json.dumps(result, sort_keys=True, indent=2 if args.action == "anonymous" else None))
