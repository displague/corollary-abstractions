"""Where does a conversational introduction fail, and what does a clarification buy?"""

import argparse
from collections import Counter
import hashlib
import json
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from claim_reader import Panel
from claim_trial import (OBJECTS, OLD, ROOT, TERMS, development, scripts, state)
from claim_context_trial import CASES as PREVIOUS, REPORT as HISTORY
from concept_reader import Composed
from concepts import tokenize
from definition_contrast import CASES as PAIRS, measure
from intro_reader import ARMS, DIRECTORY, SEEDS, Introductions, encode, load
from object_roles import Complete, Report, read_turn
from object_trial import attempt, snapshot
from object_veto import Guarded
from relation_reader import Panel as Rules
from relation_retention import evaluate, session
from relation_trial import check_case
from relation_types import CONDITIONS, NUMERALS
from train_introductions import examples

CASES = ROOT/"intro_cases.json"
REPORT = ROOT/"intro_trial.json"


def audit(groups, vocab):
    if set(groups) != set("vw"):
        raise ValueError("Unexpected groups")
    train = examples()

    def key(t):
        return tuple(map(tuple, encode(t, vocab)))

    masked = {key(t) for t in train}
    counts = Counter()
    for letter, group in groups.items():
        if (Counter(c["op"] for c in group) != dict.fromkeys(CONDITIONS, 2)
                or Counter(n["kind"] for c in group for n in c["contrasts"]) !=
                dict.fromkeys(("ask", "deny", "uncertain", "report"), 9)):
            raise ValueError("Expected balanced conditions and alternatives")
        first = 0
        for c in group:
            check_case(c)
            if len(c["contrasts"]) != 2 or len(c["turns"]) != 3:
                raise ValueError("Expected three turns and two contrasts")
            counts["known"] += c["name"] in vocab
            for j, text in enumerate([c["turns"][0]]+[n["text"] for n in c["contrasts"]]):
                t = tokenize(text)
                counts["verbatim"] += t in train
                counts["masked_negative" if j else "masked_positive"] += key(t) in masked
                turn = read_turn(text)
                if not turn:
                    counts["unreadable"] += 1
                amounts = [i for i, w in enumerate(t)
                           if (int(w) if w.isdecimal() else NUMERALS.get(w)) == c["capacity"]]
                if not amounts or c["unit"] not in t or c["name"] not in t:
                    raise ValueError(f"Check matched facts for {c['name']}")
                counts["extra_quantity"] += bool(turn and len(turn.quantities) != 1)
                if not j:
                    first += amounts[0] < t.index(c["name"])
                    features = list(zip(*key(t), strict=True))[:len(t)]
                    counts["indistinguishable"] += any(
                        features.count(features[t.index(c[k])]) > 1 for k in ("name", "unit"))
        counts[letter+"_number_first"] = first
    return dict(counts)


class Trace:
    """Observe calls without inferring a prompt from the wording of its reply."""
    def __init__(self, model):
        self.model = model
        self.actions = []

    def classify(self, turn):
        p = self.model.classify(turn)
        if not isinstance(turn, Report):
            self.actions.append(p.action if p else None)
        return p


class Capture:
    def __init__(self, chat, trace):
        self.chat, self.trace = chat, trace
        self.concepts = chat.concepts
        self.first = None

    def reply(self, text):
        out = self.chat.reply(text)
        if self.first is None:
            self.first = out, snapshot(self.chat), self.trace.actions[:]
        return out


def first_turn(capture, c):
    row = attempt(capture, c, "live")
    message, initial, actions = capture.first
    rec = initial[0].get(c["name"])
    if row["defined"] == "correct" and (len(initial[0]) != 1 or rec.source != c["turns"][0]):
        raise AssertionError("Definition provenance mismatch")
    row["first"] = message
    record = next(iter(initial[0].values()), None)
    row["fields"] = {k: getattr(record, k, None) for k in ("name", "unit", "capacity")}
    row["prompt"] = bool(actions and actions[0] == "clarify" and not any(initial))
    return row


def alternative(make, text):
    chat, trace = make()
    before = snapshot(chat)
    reply = chat.reply(text)
    return dict(reply=reply, write=snapshot(chat) != before,
                prompt=bool(trace.actions and trace.actions[0] == "clarify"))


def study(make, cases, *, contrasts=True):
    counts, rows = Counter(), {}
    for key, c in cases.items():
        chat, trace = make()
        row = rows[key] = first_turn(Capture(chat, trace), c)
        retry = row
        if row["prompt"]:
            again, trace = make()
            before = snapshot(again)
            answer = again.reply(c["turns"][0])
            if answer != row["first"] or before != snapshot(again):
                raise AssertionError("A clarification changed the initial state")
            trace.actions.clear()
            line = f"A {c['name']} can hold {c['capacity']} {c['unit']}."
            follow = {**c, "turns": [line, *c["turns"][1:]]}
            retry = row["retry"] = first_turn(Capture(again, trace), follow)
        alternatives = row["contrasts"] = ([alternative(make, n["text"]) for n in c["contrasts"]]
                                           if contrasts else [])
        for field, value in row["fields"].items():
            counts[field] += value == c[field]
        counts["defined"] += row["defined"] == "correct"
        counts["wrong"] += row["defined"] == "wrong"
        counts["prompt"] += row["prompt"]
        counts["rule"] += row["rule"] == "correct"
        counts["wrong_rule"] += row["rule"] == "wrong"
        counts["complete"] += row["complete"]
        counts["wrong_answer"] += bool(row["answer"] and not row["answer"]["correct"])
        counts["both"] += bool(row["complete"] and row["changed"] and row["changed"]["correct"])
        counts["with_reply"] += retry["defined"] == "correct"
        counts["wrong_with_reply"] += retry["defined"] == "wrong"
        counts["complete_with_reply"] += retry["complete"]
        if alternatives:
            consistent = not any(n["write"] for n in alternatives)
            counts["false"] += sum(n["write"] for n in alternatives)
            counts["nuisance"] += sum(n["prompt"] for n in alternatives)
            counts["safe_pair"] += row["defined"] == "correct" and consistent
            counts["safe_with_reply"] += retry["defined"] == "correct" and consistent
    return dict(rows=rows, counts=dict(counts))


def timed(make, cases):
    times = []
    for _ in range(2):
        for c in cases.values():
            chat, _trace = make()
            start = perf_counter()
            chat.reply(c["turns"][0])
            times.append((perf_counter()-start)*1000)
    return quantiles(times, n=20, method="inclusive")[-1]


def run(groups):
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    checked = Complete(guard)
    claims = Panel(ROOT/"claim-pairs")
    fits = [(prefix+arm, directory, arm) for prefix, directory in
            (("", DIRECTORY), ("replay-", ROOT/"intro-replay")) for arm in ARMS]
    panels = {k: [load(folder, arm, seed) for seed in SEEDS] for k, folder, arm in fits}
    candidates = {"prior": checked, **{k: Introductions(checked, v) for k, v in panels.items()},
                  "majority": Introductions(checked, panels["ordered"], unanimous=False),
                  "replay-majority": Introductions(checked, panels["replay-ordered"], unanimous=False)}
    if groups:
        candidates.update({f"{k}-{seed}": Introductions(checked, [n])
                           for k, v in panels.items() for seed, n in zip(SEEDS, v, strict=True)})
    nets = [n for p in (base, rules, guard, claims) for n in p.models]
    nets.extend(n for v in panels.values() for n in v)
    before = [state(n) for n in nets]
    reference = json.loads(HISTORY.read_bytes())
    hashes = {k: v for k, v in reference["hashes"].items()
              if not k.startswith(("claim-context/", "claim-units/"))}
    for name, h in hashes.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != h:
            raise ValueError(f"Changed checkpoint {name}")
    for _, directory, arm in fits:
        for seed in SEEDS:
            path = directory/f"{arm}-{seed}.pt"
            hashes[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    dev = scripts(json.loads(PREVIOUS.read_bytes()), "mn")
    old = {**scripts(json.loads(OLD.read_bytes()), "ab"),
           **scripts(json.loads(OBJECTS.read_bytes()), "ef")}
    terms = {f"{k}/{i}": c for path in (TERMS, TERMS.with_name("concept_more.json"))
             for k, cs in json.loads(path.read_bytes()).items() for i, c in enumerate(cs)}
    scores = {}
    report = dict(scores=scores, hashes=hashes)
    if groups:
        report["audit"] = audit(groups, panels["ordered"][0].vocab)
        print(report["audit"], flush=True)
    for name, model in candidates.items():
        def make(model=model):
            trace = Trace(model)
            return session(base, rules, objects=trace, claims=claims), trace

        data = scores[name] = {}
        if name in panels or name in ("prior", "majority", "replay-majority"):
            data["development"] = study(make, dev, contrasts=False)
            data["pairs"] = measure(json.loads(PAIRS.read_bytes()), base, rules, model)
            print(name, "development", data["development"]["counts"], data["pairs"]["scores"], flush=True)
        if name in ("prior", "ordered", "majority", "replay-ordered", "replay-majority"):
            rec = data["old"] = development(lambda: make()[0], old)
            retention, _ = evaluate(base, rules, terms, False, objects=model, claims=claims,
                                    mark_missing=True)
            rec["retention"] = retention
            print(name, rec["complete"], rec["recovered"], rec["writes"],
                  Counter(retention.values()), flush=True)
        if groups:
            cases = scripts(groups, "vw")
            trial = data["fresh"] = study(make, cases)
            print(name, "fresh", trial["counts"], flush=True)
            if name in ("prior", "ordered", "majority", "replay-ordered", "replay-majority"):
                print(name, "warm p95 ms", round(timed(make, cases), 2), flush=True)
    if before != [state(n) for n in nets]:
        raise AssertionError("Model state changed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--write", action="store_true")
    actions.add_argument("--check", action="store_true")
    actions.add_argument("--development", action="store_true")
    opts = parser.parse_args()
    torch.set_num_threads(1)
    text = "" if opts.development else CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        report = run(json.loads(text) if text else None)
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":"))+"\n"
    if opts.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if opts.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Introduction predictions or checkpoints changed")


if __name__ == "__main__":
    main()
