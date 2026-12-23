"""Opened controls for a current-message decision. No task labels pass to Chat."""
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import asking_chat as chat
import binding_gate as gate
from binding_gate import archive, public, reader, replay, score, trial, ROOT


ROLE = replay.old.ROLE
SUITE = trial.loss.whole_chat


def controls(full):
    return dict(always=chat.Policy(full, lambda raw, previous: True),
                fallback=chat.Policy(full, lambda raw, previous: False, False),
                neither=chat.Policy(full, lambda raw, previous: False),
                position=chat.Policy(full, lambda raw, previous: previous),
                punctuation=chat.Policy(full, lambda raw, previous: "?" in raw))


def path(event, trace):
    if "word" in event:
        return "active_word" if event.get("active") else "new_word"
    if trace:
        if not event.get("fallback") or not event.get("ask"):
            raise ValueError("Fallback trace without a permitted proposal")
        return "memory" if "distance" in trace else "joined" if trace["prior"] else "standalone"
    return "earlier_tool" if not event.get("fallback") else "unanswered"


def routes(rows, histories):
    first, final, steps = Counter(), Counter(), Counter()
    for row, history in zip(rows, histories, strict=True):
        if len(history) != len(row["paths"]):
            raise ValueError("Lost request event")
        for i, (reply, trace, event) in enumerate(zip(row["replies"], row["traces"], row["paths"], strict=True)):
            last = i == len(history)-1
            step = "final" if last else "earlier"
            steps[step+"_active"] += bool(event.get("active"))
            steps[step+"_queried"] += "ask" in event
            steps[step+"_blocked"] += event.get("ask") is False
            key = path(event, trace)
            if isinstance(public.public.extract(reply), Fraction):
                if key == "unanswered":
                    raise ValueError("Unattributed numeric answer")
                (final if last else first)[key] += 1
    return dict(early=first, final=final, steps=steps)


def sessions(instance, histories):
    rows = []
    for lines in histories:
        row = trial.session(instance, lines)
        rows.append(dict(row, paths=instance.paths))
    return rows


def standalone(instance, previous, items):
    by_task, all_rows = {}, []
    for task, pairs in items.items():
        replies = [ROLE._reply(instance, raw, gold, SUITE) for raw, gold in pairs]
        by_task[task] = ROLE._profile(replies)
        all_rows.extend(replies)
    if len(all_rows) != 1750:
        raise ValueError("Expected all four tasks")
    return ROLE.compare(list(zip(previous or all_rows, all_rows, strict=True))), by_task, all_rows


def verify(output, known):
    split, writers = output["split"], output["writers"]
    original = json.loads((ROOT/"binding_replay.json").read_bytes())["broader"]["full"]["public"]["report"]
    if (split["answers"] != known["public"]["answers"]
            or output["single"]["candidate"]["outputs_sha256"] != original["overall"]["candidate"]["outputs_sha256"]
            or output["scripts"]["scores"] != original["scripts"]["candidate"]
            or any(r["digest"] != known["writers"][k]["digest"] for k, r in writers.items())):
        raise ValueError("Always-allow changed earlier replies or evidence")


def run(extra=None):
    methods, setup = reader.compose()
    full = methods["full"]
    options = controls(full)
    if extra:
        variants, cost = extra(full)
        options = {"always": options["always"], **variants}
        setup["request"] = cost
    pairs, labels, _ = public.schedule()
    targets, _ = reader.wide.equations.public_rows()
    fresh = score.capture.histories()
    groups = [*archive.groups(), ("six", fresh, score.labels(fresh, score.old.pinned("binding_keys.json", score.KEY)))]
    known = json.loads((ROOT/"binding_gate.json").read_bytes())["methods"]["full-ordered"]
    items = {k: public.public.cases(k) for k in public.public.PINS}
    _, original = ROLE._scripts(reader.factory, full, SUITE)
    base = None
    results = {}
    for name, policy in options.items():
        instance = chat.factory(policy)
        instance._load()
        instance.problems._models()
        if instance.reader != "loaded" or instance.problems.status != "loaded":
            raise ValueError("Missing readers")
        instance.reply(SUITE.QUESTION)
        runs = sessions(instance, pairs)
        split = public.score(runs, pairs, labels, fallback=trial.grade.FALLBACK)
        effect = reader.wide.attribution(runs, split, known["public"], targets, pairs)
        audit = routes(runs, pairs)
        if audit["early"].total() != split["first_numbers"]:
            raise ValueError("Early trace mismatch")
        single, tasks, answers = standalone(instance, base, items)
        writers = gate.writers(instance, groups)
        scripts = replay.scripts(policy, original, factory=chat.factory)
        output = results[name] = dict(split=split, routes=audit, effect=effect, single=single,
                                       tasks=tasks, writers=writers, scripts=scripts)
        if name == "always":
            base = answers
            verify(output, known)
        print(name, file=sys.stderr, flush=True)
    report = dict(setup=setup, fits=reader.PIN, source=known["public"]["answers"], methods=results)
    if extra:
        check_implementations(report, variants)
    return report


def check_implementations(report, variants):
    import asking_reader as model
    report["requests"] = model.PIN
    report["calls"] = {k: [v.decide.calls, v.decide.skipped] for k, v in variants.items()}
    report["native"] = {}
    for arm in model.fit.ARMS:
        panel = variants[arm].decide.voters
        expected = sum(v.decide.calls for v in variants.values() if v.decide.voters is panel)
        if panel.calls != expected or not 0 <= panel.fallbacks < panel.calls:
            raise ValueError("Missing native work")
        report["native"][arm] = dict(calls=panel.calls, retries=panel.fallbacks)

    def stable(obj):
        if isinstance(obj, dict):
            return {k: stable(v) for k, v in obj.items()
                    if k not in ("timing", "total_ms_per_correct", "all_replies", "correct_only", "seconds")}
        return obj
    methods = report["methods"]
    if (stable(methods["ordered"]) != stable(methods["typed"])
            or report["calls"]["ordered"] != report["calls"]["typed"]):
        raise ValueError("Different Rust and typed outcomes")


if __name__ == "__main__":
    if sys.argv[1:] == ["learned"]:
        from asking_reader import compose
    elif not sys.argv[1:]:
        compose = None
    else:
        raise SystemExit("Expected optional learned")
    torch.set_num_threads(1)
    with torch.inference_mode(), trial.plain.offline():
        print(json.dumps(run(compose), sort_keys=True, indent=2))
