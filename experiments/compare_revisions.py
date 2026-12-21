"""Compare independently frozen correction readers, then replay actual chat decisions."""
from argparse import ArgumentParser
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import time

import torch

import natural_model
from natural_chat import Conversation
from revision_cues import encode, flip, FLIP, single, rule
import revision_model as tiny
from visibility_audit import load_weights
import withdraw_assist as local

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "revision_samples"
RESULTS = HERE / "results"
CAPTURE = SAMPLES / "local.json"
REPORT = RESULTS / "revision_offers.json"
# Question, output, accepted plan, starting factor, factor after removing each input.
START = (
    ("What happens to speed if distance triples and time doubles?", "speed",
     {"distance": 3, "time": 2}, Fraction(3, 2), {"distance": Fraction(1, 2), "time": 3}),
    ("What happens to voltage if current doubles and resistance triples?", "voltage",
     {"current": 2, "resistance": 3}, 6, {"current": 3, "resistance": 2}),
    ("What happens to rectangle area if length doubles and width triples?", "rectangle area",
     {"length": 2, "width": 3}, 6, {"length": 3, "width": 2}),
    ("What happens to molarity if moles triple and volume doubles?", "molarity",
     {"moles": 3, "volume": 2}, Fraction(3, 2), {"moles": Fraction(1, 2), "volume": 3}),
)


def cases():
    for writer in "cd":
        rows = json.loads((SAMPLES / f"{writer}.json").read_bytes())
        if [row[0] for row in rows] != list(range(1, 25)) or len({r[1] for r in rows}) != 24:
            raise ValueError("need 24 distinct turns per writer in order")
        for i, start in enumerate(START):
            group = rows[6*i:6*i+6]
            expected = {k: 2 for k in start[2]}
            if Counter(r[2] for r in group) != {**expected, "unclear": 1, "other": 1}:
                raise ValueError("unexpected author targets")
            for n, text, target in group:
                yield writer+str(n), text, target, start


def fingerprint(text, start):
    return sha256(local._payload(text, start[1], start[2])).hexdigest()


def capture(path):
    """One attempt per synthetic turn. Never used in ordinary or check mode."""
    with path.open("x", encoding="utf8") as out:
        recorded = {}
        for key, text, _, start in cases():
            t = time.perf_counter()
            name, status, response = local.inspect_choice(text, start[1], start[2])
            recorded[key] = dict(request=fingerprint(text, start), response=response,
                                 name=name, status=status, ms=round((time.perf_counter()-t)*1000))
            print(key, status, flush=True)
        json.dump(recorded, out, indent=2)
        print(file=out)


def check_local(record, text, start):
    name, status = record["name"], record["status"]
    if (record["request"] != fingerprint(text, start)
            or status not in {"offer", "abstain", "unavailable", "invalid"}
            or (name is not None and name not in start[2])
            or (name is not None) != (status == "offer")
            or (status in {"offer", "abstain"} and not record["response"])):
        raise ValueError("local evidence does not match this trial")
    return name


def chat(session, text, target, start):
    question, output, changes, factor, after = start
    session.reply(question)

    def exact(mapping, ratio):
        return (session.last and session.last.output == output and session.last.changes == mapping
                and session.episode.named == mapping and session.steps[-1].factor == ratio)

    if not exact(changes, factor):
        raise ValueError("wrong starting state")
    old, history = session.last, session.episode.history
    reply = session.reply(text)
    definite = target in changes
    want = {k: v for k, v in changes.items() if k != target}
    if session.last is not old:
        if target == "other" and session.last.changes not in [
                {k: v} for k, v in changes.items()]:
            return "other_action", reply
        return ("direct" if definite and exact(want, after[target]) else "wrong_direct"), reply
    if history != session.episode.history or not exact(changes, factor):
        raise ValueError("silent mutation")
    if session.pending or session.options:
        offers = [session.pending] if session.pending else list(session.options.values())
        if target == "other" and all(p.changes not in [{k: v} for k, v in changes.items()]
                                     for p in offers):
            return "other_offer", reply
        right = definite and all(p.output == output and p.changes == want for p in offers)
        if right:
            session.reply("yes" if session.pending else next(iter(session.options)))
            if not exact(want, after[target]):
                raise ValueError("incorrect confirmation")
        else:
            session.reply("no")
            if session.last is not old or history != session.episode.history or not exact(changes, factor):
                raise ValueError("rejection changed accepted state")
        return ("confirmed" if right else "wrong_offer"), reply
    if definite:
        return "miss", reply
    return ("asked" if session.awaiting_withdrawal else "declined"), reply


def choices(text, changes, rows, trained):
    seq = encode(text, changes)
    readers = {"single": single, "rule": rule, "nearest": lambda s: tiny.nearest(s, rows),
               **{f"tiny{k}": m.choose for k, m in trained.items()}}
    a, b = changes
    actual = {"first": a, "last": b}
    for name, read in readers.items():
        role = read(seq)
        if read(flip(seq)) != FLIP.get(role):
            raise ValueError(f"{name} inconsistent across input orders")
        actual[name] = {"a": a, "b": b, None: None}[role]
    return actual, " ".join(seq), seq in rows or flip(seq) in rows


class FrozenConversation(Conversation):
    """Reproduce the chat before the post-study multiplier guard."""
    def _scope(self, text, active):
        return None, None, True

    def _repeated_change(self, text, active):
        return None


def experiment(folder, capture_path):
    rows = tiny.examples()
    trained, files, assets = {}, {}, {}
    for seed in tiny.SEEDS:
        path = folder / f"revision_{seed}.pt"
        trained[seed] = tiny.load(path, seed, rows)
        files[path.name] = sha256(path.read_bytes()).hexdigest()
    binders = dict(load_weights(RESULTS, natural_model.WEIGHTS.stem, natural_model.Binder, assets))
    blind = json.loads((SAMPLES / "blind.json").read_bytes())
    captured = json.loads(capture_path.read_bytes())
    if set(captured) != {r[0] for r in cases()} or any(len(blind[k]) != 24 for k in "cd"):
        raise ValueError("incomplete evidence")
    report = {}
    for key, text, target, start in cases():
        judged = blind[key[0]][int(key[1:])-1]
        if judged not in (*start[2], "unclear", "other"):
            raise ValueError("unknown blind target")
        offers, cues, seen = choices(text, start[2], rows, trained)
        offers["local"] = check_local(captured[key], text, start)
        sessions = {}
        for seed, binder in binders.items():
            for recover in (False, True):
                mode = ("preview" if recover else "base") + seed
                status, reply = chat(FrozenConversation(binder, recover=recover), text, target, start)
                sessions[mode] = [status, reply]
        report[key] = dict(text=text, target=target, blind=judged, cues=cues, seen=seen,
                           offers=offers, local=captured[key]["status"], sessions=sessions)
    return dict(models=files, binders=assets, data=tiny.contract(11, rows)["data"],
                capture=sha256(capture_path.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                cases=report)


def verdict(name, target, status=None):
    if status in ("unavailable", "invalid"):
        return status
    if name is None:
        return "pass" if target in ("other", "unclear") else "miss"
    return "right" if name == target else "wrong"


def summarize(report, show):
    all_rows = list(report.values())
    for label, group in [("all", all_rows), ("agreed", [r for r in all_rows if r["target"] == r["blind"]]),
                         ("unseen", [r for r in all_rows if not r["seen"]])]:
        print(label, len(group))
        for reader in all_rows[0]["offers"]:
            print(reader, dict(Counter(verdict(r["offers"][reader], r["target"],
                                              r["local"] if reader == "local" else None)
                                       for r in group)))
    for writer in "cd":
        unseen = [r for k, r in report.items() if k.startswith(writer) and not r["seen"]]
        for reader in ("rule", "tiny11", "tiny23", "tiny47"):
            print(writer, "unseen", reader, dict(Counter(verdict(r["offers"][reader], r["target"])
                                                         for r in unseen)))
    for mode in all_rows[0]["sessions"]:
        print(mode, dict(Counter(r["sessions"][mode][0] for r in all_rows)))
    print("local", dict(Counter(r["local"] for r in all_rows)))
    if show:
        for key, r in report.items():
            print(key, r["text"], "target", r["target"], "blind", r["blind"], r["offers"])
            for mode, (status, reply) in r["sessions"].items():
                if mode.endswith("11") or [status, reply] != r["sessions"][mode[:-2]+"11"]:
                    print(mode, status, reply)


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--capture", type=Path, help="call local Ollama once per turn into a NEW file")
    mode.add_argument("--write", action="store_true", help="replace the study report")
    mode.add_argument("--check", action="store_true", help="compare offline replay with the report")
    parser.add_argument("--models", type=Path, default=RESULTS / "revisions-v2")
    parser.add_argument("--local", type=Path, default=CAPTURE, help="existing proposal capture")
    parser.add_argument("--show", action="store_true")
    args = parser.parse_args()
    if args.capture:
        return capture(args.capture)
    torch.set_num_threads(1)
    result = experiment(args.models, args.local)
    if args.write:
        REPORT.write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")
    if args.check and result != json.loads(REPORT.read_bytes()):
        raise ValueError("different inputs, weights or predictions")
    summarize(result["cases"], args.show)


if __name__ == "__main__":
    main()
