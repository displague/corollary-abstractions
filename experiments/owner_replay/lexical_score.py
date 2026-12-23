"""Score shuffled speaker and stance contrasts after capture. See LEXICAL.md."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain, report
from . import items_audit, lexical, lexical_controls as controls, lexical_reference as fresh
from . import lexical_sessions, live, live_score, observer_loss, opening_fit, repair_trial, verbs


KEY = "e985b6e9cbe5b5b9ac38df86ee9629a2c8249c94a47de0e1341ee5706c884316"


def check(rows, keys):
    labels = []
    anchors = {w for pair in observer_loss.CONTRASTS for w in pair}
    for r, k in zip(rows, keys, strict=True):
        branches = k["branches"]
        if (k["id"] != r["id"] or k["kind"] not in ("now", "limit") or len(branches) != 4
                or any(type(b[key]) is not bool for b in branches for key in ("user", "positive"))
                or len({(b["user"], b["positive"]) for b in branches}) != 4):
            raise ValueError("Invalid quartet key")
        names = [k[name] for name in items_audit.ROLES]
        question = [t.lower() for t in learn.tokenize(r["question"])]
        if (len(set([*names, k["partner"]])) != 4 or any(question.count(w) != 1 for w in names)):
            raise ValueError("Ambiguous question roles")
        patterns, words = {}, {}
        for line, b in zip(r["statements"], branches, strict=True):
            verb = b["verb"]
            tokens = [t.lower() for t in learn.tokenize(line)]
            if (verb in anchors or not verb.isalpha()
                    or any(tokens.count(w) != 1 for w in (*names, k["partner"], verb))):
                raise ValueError("Changed or unresolved statement")
            tokens[tokens.index(verb)] = "*"
            if patterns.setdefault(b["user"], tokens) != tokens or words.setdefault(b["positive"], verb) != verb:
                raise ValueError("Changed more than stance")
        differences = [(x, y) for x, y in zip(patterns[True], patterns[False], strict=True) if x != y]
        pronoun = "me" if r["id"] <= 8 else "i"
        if (len(set(words.values())) != 2 or len(differences) != 2 or
                set(differences) != {("i", k["partner"]), (k["partner"], pronoun)}):
            raise ValueError("Changed more than speaker and listener")
        labels.append([b["user"] and b["positive"] for b in branches])
    for half in keys[:8], keys[8:]:
        if Counter(k["kind"] for k in half) != {"now": 4, "limit": 4}:
            raise ValueError("Missing property contrast")
    return labels


def profile(keys, dictionary, examples=None):
    if examples is None:
        examples = lexical.fit.examples(lexical.SELECTED)
    blank = dict.fromkeys(lexical.fit.speech.source.FIELDS, "")
    training = [r.text.format(**blank) for r in examples]
    training.extend(s for pair in opening_fit.WRAPPERS for s in pair)
    training.extend(opening_fit.DISTANCE)
    seen = {t.lower() for s in training for t in learn.tokenize(s)}
    pairs = []
    for k in keys:
        pair = []
        for b in k["branches"]:
            if b["user"]:
                w = b["verb"]
                score = dictionary.score(w, "minilm")
                pair.append(dict(word=w, seen=w in seen, indexed=w in lexical.fit.index(),
                                 positive=b["positive"], covered=bool(score),
                                 correct=bool(score and (score > 0) == b["positive"])))
        pairs.append(pair)
    return dict(pairs=pairs, unique=len({r["word"] for p in pairs for r in p}),
                **{k: sum(r[k] for p in pairs for r in p) for k in ("covered", "correct", "seen", "indexed")})


def measure(predictions, truth, keys):
    """A quartet gets credit only for one positive and three negatives in their correct slots."""
    complete = []
    misses = Counter(missed=0, user_negative=0, other_positive=0, other_negative=0)
    for votes, labels, k in zip(predictions, truth, keys, strict=True):
        complete.append(votes == labels)
        for v, y, b in zip(votes, labels, k["branches"], strict=True):
            if type(v) is not bool:
                raise ValueError("Expected a binary decision")
            if v != y:
                name = ("missed" if y else "user_negative" if b["user"] else
                        "other_positive" if b["positive"] else "other_negative")
                misses[name] += 1
    return dict(quartets=sum(complete), same_bag=sum(complete[8:]), **misses,
                codes="".join("+" if ok else "-" for ok in complete))


def conversation(rows, keys, truth, sessions, traces):
    attempts, inserts = [], []
    totals = Counter(right=0, wrong=0, unscored=0, unconfirmed_number=0, exact_positive=0,
                     complete=0, exact=0, exact_same_bag=0)
    for i, (r, k, target) in enumerate(zip(rows, keys, truth, strict=True)):
        tried, writes = [], []
        complete = supported = True
        for j, (line, y) in enumerate(zip(r["statements"], target, strict=True)):
            pos = 4*i + j
            state, answer = (e or {} for e in traces[pos]) if traces is not None else ({}, {})
            tried.append(state.get("addresses") is not None)
            event = state.get("heard")
            written = bool(event and event["act"] == "assert" and event in state["lines"])
            stored = [x for x in state.get("lines", ()) if x and x["act"] == "assert"]
            if stored != ([event] if written else []):
                raise ValueError("Unaccounted assertion in first-turn history")
            writes.append(written)
            if written and not tried[-1]:
                raise ValueError("Write without an attempt")
            reply, cut = sessions[pos]["replies"][-1]
            value = live_score.number(reply, cut)
            if cut or (value is None and any(c.isdecimal() for c in reply)):
                raise ValueError("Ambiguous numerical reply")
            if y:
                n = repair_trial.amount(line)
                right = value == n
                totals["right" if right else "unscored" if value is None else "wrong"] += 1
                exact = bool(right and written and items_audit.aligned(event, k, k["kind"], n)
                             and event["evidence"] == [state["index"]] and answer.get("selected") == [event]
                             and items_audit.quoted(answer, [line]))
                totals["exact_positive"] += exact
                complete &= right
                supported &= exact
            else:
                totals["unconfirmed_number"] += value is not None
                complete &= value is None
                supported &= not written
        attempts.append(tried)
        inserts.append(writes)
        totals["complete"] += complete
        totals["exact"] += complete and supported
        totals["exact_same_bag"] += complete and supported and i >= 8
    result = dict(answers=dict(totals), transcripts=live_score.digest([s["replies"] for s in sessions]))
    if traces is not None:
        result.update(attempted=measure(attempts, truth, keys), stored=measure(inserts, truth, keys),
                      digest=live_score.digest(traces))
    return result


def validate(raw, *, source=fresh, study=lexical):
    header = raw["header"]
    lines = {s for pair in source.schedule() for s in pair}
    if (raw["inputs"] != source.INPUTS or header["variants"] != study.VARIANTS
            or header["selected"] != study.SELECTED or header["lexicon"] != verbs.CACHE_PIN
            or header["ledger"] != verbs.PIN or tuple(raw["methods"]) != study.ARMS
            or tuple(raw["traces"]) != study.ARMS[1:]
            or any(len(v) != 64 for group in ("methods", "traces") for v in raw[group].values())
            or set(header.get("resets", {})) != set(study.ARMS)
            or not 0 <= header.get("retries", -1) < header.get("calls", 0)
            or set(header.get("parity", {})) != set(study.PANELS)
            or any(v["calls"] != len(lines) or not 0 <= v["retries"] < v["calls"]
                   for v in header["parity"].values())
            or any(len(h) != 2 or not h[0] for v in raw["traces"].values() for h in v)):
        raise ValueError("Wrong capture, history or roster")
    for sessions in raw["methods"].values():
        for s in sessions:
            if (len(s["replies"]) != 2 or type(s["ns"]) is not int or s["ns"] <= 0
                    or any(type(a) is not str or cut is not False for a, cut in s["replies"])):
                raise ValueError("Invalid session")


def crosscheck(traces, readings):
    """For eligible observations, an attempt must agree with the isolated vote."""
    for k, groups in readings.items():
        if k in ("always", "items", "bag"):
            continue
        votes = [v for story in groups for v in story]
        for vote, allowed, actual in zip(votes, traces["always"], traces[k], strict=True):
            if allowed[0]["addresses"] is not None and vote != (actual[0]["addresses"] is not None):
                raise ValueError("Changed opening decision between isolation and Chat")


def run(path):
    data = json.loads(path.read_bytes())
    validate(data)
    rows, keys = fresh.rows(), live.read("lexical_keys.json", KEY)
    truth = check(rows, keys)
    groups = [[learn.tokenize(s) for s in r["statements"]] for r in rows]
    factory = lexical.Factory()
    votes = lexical_sessions.votes(factory, rows)
    readings = {k: [[v[k] for v in story] for story in votes] for k in lexical.ARMS[1:]}
    crosscheck(data["traces"], readings)
    readings["bag"], bag_sessions, bag_traces = controls.unordered(factory, rows)
    inputs = {k: controls.inputs(groups, truth, p.vocab, rows) for k, p in factory.panels.items()}
    decisions = {k: measure(v, truth, keys) for k, v in readings.items()}
    for k, ceiling in inputs.items():
        if decisions[k]["quartets"] > ceiling["ordered"]:
            raise ValueError("More correct quartets than distinguishable inputs")
    if decisions["bag"]["quartets"] > inputs[lexical.SELECTED]["bag"]:
        raise ValueError("More correct quartets than distinguishable bags")
    methods = {}
    for k, sessions in data["methods"].items():
        methods[k] = conversation(rows, keys, truth, sessions, data["traces"].get(k))
        methods[k]["timing"] = report.timing(sessions)
    supplied = [[controls.given_sign(factory, t, b) for t, b in zip(lines, k["branches"], strict=True)]
                for lines, k in zip(groups, keys, strict=True)]
    privileged = dict(sign=measure(supplied, truth, keys),
                      vote=conversation(rows, keys, truth, *controls.given_act(factory, rows, truth)))
    return dict(inputs=fresh.INPUTS, keys=KEY, header=data["header"], ceilings=inputs,
                vocabulary=profile(keys, factory.base.joint.dictionary), decisions=decisions,
                methods=methods, bag_replay=conversation(rows, keys, truth, bag_sessions, bag_traces),
                privileged=privileged)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(parser.parse_args().capture)))
