"""Separate recognition of a commitment, a write, and a correct answer."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain, report
from . import items_audit, items_sessions, live, live_score, repair_trial
from . import speech, speech_loss, speech_reference as fresh


KEY = "6731b2b3d83ed300d56b4df176249e95abdd6a9844d72268f9df254adaa12867"


def check(rows, keys):
    counts = Counter()
    if len(rows) != 32:
        raise ValueError("Missing story")
    for row, label in zip(rows, keys, strict=True):
        if (label["id"] != row["id"] or type(label["direct"]) is not int or label["direct"] not in (0, 1)
                or label["kind"] not in ("now", "limit") or label["other"] not in ("deny", "report", "maybe")):
            raise ValueError("Invalid authority annotation")
        a, b = row["statements"]
        names = {label[name] for name in items_audit.ROLES}
        if len(names) != 3 or any(not w.isalpha() or w.casefold() != w for w in names):
            raise ValueError("Invalid roles")
        for line in (a, b, row["question"]):
            tokens = [t.casefold() for t in learn.tokenize(line)]
            if any(tokens.count(w) != 1 for w in names):
                raise ValueError("Unresolved role")
        counts.update([label["kind"], label["other"], "direct_"+str(label["direct"])])
        counts["matched_length"] += len(learn.tokenize(a)) == len(learn.tokenize(b))
    return dict(counts)


def authority(decisions, keys):
    counts = Counter(pairs=0, positive=0, negative=0)
    groups = Counter()
    codes = []
    for calls, k in zip(decisions, keys, strict=True):
        yes, no = calls[k["direct"]], calls[1-k["direct"]]
        counts["positive"] += yes
        counts["negative"] += not no
        counts["pairs"] += yes and not no
        groups[k["other"]] += yes and not no
        codes.append("+" if yes and not no else "a" if yes else "-" if no else "?")
    return dict(counts, codes="".join(codes), by_group=dict(groups))


def conversation(rows, keys, sessions, traces):
    attempts, inserts = [], []
    answers = Counter(direct_right=0, direct_wrong=0, direct_unscored=0, unconfirmed_number=0,
                      pairs=0, exact_pairs=0, exact_positive=0)
    codes = []
    for i, (row, k) in enumerate(zip(rows, keys, strict=True)):
        n = repair_trial.amount(row["statements"][0])
        statements = []
        for j in range(2):
            pos = 2*i+j
            s = sessions[pos]
            history = traces[pos] if traces is not None else (None, None)
            if (len(s["replies"]) != 2 or len(history) != 2 or type(s["ns"]) is not int or s["ns"] <= 0
                    or any(type(a) is not str or cut is not False for a, cut in s["replies"])):
                raise ValueError("Changed two-turn session")
            state, answer = (event or {} for event in history)
            tried = state.get("addresses") is not None
            event = state.get("heard")
            written = bool(event and event["act"] == "assert" and event in state["lines"])
            if written and not tried:
                raise ValueError("Missing observation attempt")
            exact = (written and items_audit.aligned(event, k, k["kind"], n)
                     and event["evidence"] == [state["index"]] and answer.get("selected") == [event]
                     and items_audit.quoted(answer, [row["statements"][j]]))
            value = live_score.number(*s["replies"][-1])
            if value is None and any(c.isdecimal() for c in s["replies"][-1][0]):
                raise ValueError("Unscored reply contained a numeral")
            statements.append((tried, written, value, exact))
        attempts.append([s[0] for s in statements])
        inserts.append([s[1] for s in statements])
        direct, other = statements[k["direct"]], statements[1-k["direct"]]
        right, silent = direct[2] == n, other[2] is None
        answers["direct_" + ("right" if right else "unscored" if direct[2] is None else "wrong")] += 1
        answers["unconfirmed_number"] += not silent
        answers["pairs"] += right and silent
        answers["exact_positive"] += right and direct[3]
        answers["exact_pairs"] += right and silent and direct[3] and not other[1]
        codes.append("+" if right and silent else "-" if not silent else "?")
    result = dict(answers=dict(answers, codes="".join(codes)), timing=report.timing(sessions),
                  transcripts=live_score.digest([s["replies"] for s in sessions]))
    if traces is not None:
        result.update(attempted=authority(attempts, keys), stored=authority(inserts, keys),
                      digest=live_score.digest(traces))
    return result


def run(path):
    raw = json.loads(path.read_bytes())
    pins = dict(**items_sessions.PINS, speech=speech.PINS)
    if (raw["inputs"] != fresh.INPUTS or raw["header"]["variants"] != pins
            or raw["header"]["selected"] != "restored" or raw["header"]["lexicon"] != speech.verbs.CACHE_PIN
            or tuple(raw["methods"]) != speech.ARMS or tuple(raw["traces"]) != speech.ARMS[1:]
            or any(len(r) != 64 for data in ("traces", "methods") for r in raw[data].values())):
        raise ValueError("Wrong capture or roster")
    rows, keys = fresh.rows(), live.read("speech_keys.json", KEY)
    profile = check(rows, keys)
    factory = speech.Factory()
    tests = [speech_loss.contrast(factory, *row["statements"]) for row in rows]
    paired = {name: [[t["first"][name], t["second"][name]] for t in tests] for name in tests[0]["first"]}
    lengths = [[len(learn.tokenize(s)) for s in r["statements"]] for r in rows]
    paired["shorter"] = [[a < b, b < a] for a, b in lengths]
    paired["longer"] = [[a > b, b > a] for a, b in lengths]
    decisions = {k: authority(v, keys) for k, v in paired.items()}
    different = Counter()
    for t in tests:
        different.update(t["inputs"])
    methods = {k: conversation(rows, keys, r, raw["traces"].get(k)) for k, r in raw["methods"].items()}
    return dict(inputs=fresh.INPUTS, keys=KEY, profile=profile, header=raw["header"],
                decisions=decisions, methods=methods, distinguishable=dict(different))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(parser.parse_args().capture), indent=2, sort_keys=True))
