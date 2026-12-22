"""Locate the first failure on known M/N scripts by supplying earlier records."""

from collections import Counter
import json
from unittest.mock import patch

import torch

from claim_case import RolePanel
from claim_context_trial import CASES, FOLDERS, REPORT
from claim_reader import Panel
from claim_source import Checked
from claim_trial import ROOT, expected, scripts, session, setup
from concept_reader import Composed
from object_roles import Complete, definition, read_turn
from object_trial import attempt, install
from object_veto import Guarded
from relation_reader import Panel as Rules
from relation_trial import result


def definition_stage(guard, case):
    turn = read_turn(case["turns"][0])
    if turn is None or not turn.quantities:
        return "input"
    if all(net.reject(turn) for net in guard.checks):
        return "veto"
    readings = [m.classify(turn) for m in guard.panel.models]
    if len(set(readings)) > 1:
        return "split" if any(r and r.action == "define" for r in readings) else "no definition"
    reading = readings[0]
    if not reading or reading.action != "define":
        return "no definition"
    if definition(turn, reading) is None:
        return "invalid"
    return "accepted proposal"


def run():
    cases = scripts(json.loads(CASES.read_bytes()), "mn")
    scores = json.loads(REPORT.read_bytes())["scores"]
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    objects = Complete(guard)
    failed = {k: definition_stage(guard, c) for k, c in cases.items()
              if scores["paired"]["fresh"]["rows"][k]["defined"] != "correct"}
    print("Definition misses or errors", dict(Counter(failed.values())))
    print("Object reader stage by script", failed)
    readers = {name: Panel(folder) for name, folder in FOLDERS.items()}
    readers.update(source=Checked(ROOT), folded=RolePanel(ROOT, "folded"), cased=RolePanel(ROOT, "cased"))
    for name, model in readers.items():
        counts = Counter()
        for key, case in cases.items():
            def start():
                return session(base, rules, objects=objects, claims=model)

            live = attempt(start(), case, "live")
            if name in scores and live["complete"] != scores[name]["fresh"]["rows"][key]["complete"]:
                raise AssertionError(f"Original result changed for {key}")
            counts["live"] += live["complete"]
            text, report = case["turns"][1:]
            for mode in ("definition", "both"):
                chat = start()
                if mode == "both":
                    install(chat, case)
                else:
                    setup(chat, case)
                    chat.reply(text)
                exact = chat.concepts.relations.rules.get(case["label"]) == expected(case, text)
                answer = result(chat, case, report, case["values"])
                counts[mode] += bool(exact and answer and answer["correct"])
                counts[mode+"_wrong"] += bool(answer and (not exact or not answer["correct"]))
        print(name, dict(counts), flush=True)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        run()
