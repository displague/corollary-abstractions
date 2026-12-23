"""Check the independent key after freezing all eight complete assignment outputs."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import links_capture as study
from portion_capture import pinned
from portion_fit import digest
import people_audit
import people_score


KEYS = "a58ebed947bfe479febfbb1b99967a68d120e280352c0e5dc22d4d73cf0a5818"
DECISIONS = "dfcfab1380c0738b2081e923da3fcb7c0217739c2d642187d79392b852262b65"
KINDS = ("names", "roles", "verbs")


def labels(rows, keyfile="links_keys.json", pin=KEYS):
    keys = pinned(study.HERE/keyfile, pin)
    groups = defaultdict(list)
    for i, (row, key) in enumerate(zip(rows, keys, strict=True)):
        kind, owners = key["kind"], key["owners"]
        if kind not in (*KINDS, "negative") or not key["reason"].strip():
            raise ValueError("Invalid evidence")
        roster = list(dict.fromkeys(w for w in re.findall("[a-z]+", row["text"].casefold())
                                    if w in key["names"]))
        if len(roster) != 3 or roster != key["names"]:
            raise ValueError("Different first mentions")
        if kind == "negative":
            if owners:
                raise ValueError("Unresolved example with complete allocation")
            continue
        if len(owners) != 2 or len(set(owners)) != 2 or not set(owners) <= set(roster):
            raise ValueError("Expected two named recipients")
        groups[kind, key["pair"]].append(i)
    if Counter(k for k, _ in groups) != {k: 8 for k in KINDS} or len(rows) != 56:
        raise ValueError("Incomplete test")
    for (kind, _), (a, b) in groups.items():
        if (keys[a]["names"] != keys[b]["names"] or keys[a]["owners"] != keys[b]["owners"][::-1]
                or re.findall(r"\d+", rows[a]["text"]) != re.findall(r"\d+", rows[b]["text"])
                or any(rows[a][k] != rows[b][k] for k in ("source", "output"))):
            raise ValueError("Not a reversal")
    return keys, groups


def code(want, result):
    got = result["owners"]
    if not want:
        return "!" if got else "."
    if not got:
        return "?"
    return "+" if want == got else "-"


def summarize(predictions, keys, groups):
    outcomes = "".join(code(k["owners"], r) for r, k in zip(predictions, keys, strict=True))
    counts = {}
    for kind in KINDS:
        pairs = [p for (k, _), p in groups.items() if k == kind]
        tally = Counter(outcomes[i] for p in pairs for i in p)
        counts[kind] = dict(right=tally["+"], wrong=tally["-"], unanswered=tally["?"],
                            reversals=sum(outcomes[i] == outcomes[j] == "+" for i, j in pairs),
                            collisions=sum(predictions[i]["representation"] == predictions[j]["representation"]
                                           for i, j in pairs))
    return dict(codes=outcomes, by_kind=counts, right=outcomes.count("+"), wrong=outcomes.count("-"),
                unanswered=outcomes.count("?"), extra=outcomes.count("!"), quiet=outcomes.count("."),
                reasons=Counter(r["reason"] for r in predictions))


def seal(data):
    return digest({k: v for k, v in data.items() if not k.endswith("_ms")})


def run(path):
    data = json.loads(path.read_bytes())
    keys, groups = labels(study.schedule())
    return compare(data, study.INPUT, DECISIONS, KEYS, keys, groups)


def compare(data, inputs, decisions, key_pin, keys, groups):
    if seal(data) != decisions or data["inputs"] != inputs or data["fit"] != study.people_capture.FIT:
        raise ValueError("Changed predictions")
    old = study.people_capture.schedules()["blind"]
    previous, _ = people_score.labels(old)
    prior = {}
    for row, key in zip(old, previous, strict=True):
        prior.setdefault(row[1], [n.removeprefix("named:") for n in people_audit.links(row, key)])
    rows = study.earlier()
    if data["previous"] != digest(rows) or len(prior) != 12:
        raise ValueError("Earlier assignment drift")
    results = {}
    for method in (*study.people_fit.ARMS, *study.ARMS):
        scores = summarize(data["fresh"][method], keys, groups)
        past = "".join(code(prior[row["text"]], r)
                       for row, r in zip(rows, data["earlier"][method], strict=True))
        results[method] = dict(fresh=scores, earlier=past, median_ms=data["median_ms"][method])
    return dict(inputs=inputs, predictions=decisions, keys=key_pin, results=results)


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, allow_nan=False, indent=2))
