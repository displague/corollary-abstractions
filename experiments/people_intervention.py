"""Opened interventions at the last question, restricted to 48 named requests.

Predict 16/24 correct with the ledger supplied, at most two with just
the target, 24 with both and none with reversed amounts and supplied
targets. Even with shares supplied, expect the learned question reader
to attempt at least one unsupported number. No scores here are blind.
"""
from dataclasses import replace
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from owner_choice import plain
import people_score as grade
from portion_intervention import observe


def intervene(session, lines, key, frozen, arm):
    session.reply("reset")
    if (not grade.g.capture.suite.cleared(session) or session.problems.shares
            or session.problems.focus or frozen["input"] != grade.g.capture.digest(lines)):
        raise ValueError("Expected original input and reset")
    for raw, expected in zip(lines[:2], frozen["turns"][:2], strict=True):
        if observe(session, raw) != expected:
            raise ValueError("Changed assignment")
    p = session.problems
    if p.problem != grade.opening(lines, key):
        raise ValueError("Missing or incorrect original opening")
    if arm in ("ledger", "both", "reverse"):
        supplied = grade.shares(lines, key)
        if arm == "reverse":
            supplied = dict(zip(supplied, reversed(supplied.values())))
        p.shares, p.focus = supplied, None
    if arm in ("target", "both", "reverse"):
        # Supply the resolved question action only. Keep extraction and lookup.
        chat = grade.capture.chat
        vote = chat.Decision("ask_named:"+key["target"])
        with patch.object(session, "policy", replace(session.policy, panel=lambda seq: vote)):
            turn = observe(session, lines[-1])
        if turn["path"].get("portion") != [vote.action, []]:
            raise ValueError("Question vote was bypassed")
    else:
        turn = observe(session, lines[-1])
    if arm == "same" and turn != frozen["turns"][-1]:
        raise ValueError("Changed frozen result")
    return turn


def run(directory):
    data = json.loads((directory/"people_dialog.json").read_bytes())
    digest = grade.capture.fit.prior.digest
    if digest(grade.g.stable(data)) != grade.DIALOG:
        raise ValueError("Different predictions")
    histories = grade.capture.schedules()["blind"]
    keys, _ = grade.labels(histories)
    rows = data["runs"]["blind"]["ordered"]
    session = grade.capture.chat.factory(grade.capture.policies()["ordered"])
    session._load()
    session.problems._models()
    session.reply(grade.g.capture.suite.QUESTION)
    keep = [i for i, k in enumerate(keys) if k["target"]]
    results = {}
    for arm in ("same", "ledger", "target", "both", "reverse"):
        turns = [intervene(session, histories[i], keys[i], rows[i], arm) for i in keep]
        codes = "".join(grade.query_score.code(
            grade.prior.legal_score.number(grade.g.public.extract(t["reply"])), keys[i])
            for t, i in zip(turns, keep, strict=True))
        results[arm] = dict(codes=codes, right=codes.count("+"), wrong=codes.count("-"),
                            unanswered=codes.count("?"), unsupported=codes.count("!"),
                            quiet=codes.count("."), outputs=digest(turns))
    return dict(diagnostic=True, dialog=grade.DIALOG, indices=keep, results=results)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, allow_nan=False, indent=2))
