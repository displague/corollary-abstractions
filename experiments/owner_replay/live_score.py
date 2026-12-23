"""Evaluate identical live turns after sealing every transcript. See LIVE.md."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from experiments.owner_choice import report
from . import live, repair_trial as trial


KEYS = "b1a24c7ecd4aaa7cdbe71cf62e73881b598b7b72b6f296e0ef726e03d042e99a"
READINGS = "7be9b72c09d3b1f1818c50587f1a014afe7a4802d207cf8c550421ce34c165c6"


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def number(text, cut):
    digits = re.findall(r"\d+", text)
    if cut or len(digits) != 1 or len(digits[0]) > 12:
        return None
    if re.search(r"[-−+]\s*\d|[.,]\d|[^\W\d]\d|\d[^\W\d]", text):
        return None
    return int(digits[0])


def read_runs(folder):
    observed = {}
    environments = {}
    prompts = list(live.schedule())
    for group, names in (("chats", live.ARMS), ("reference", ("reference",))):
        r = json.loads((folder/(group+".json")).read_bytes())
        outputs = r.pop("methods")
        if r["inputs"] != live.INPUTS or tuple(outputs) != names:
            raise ValueError("Wrong source or methods")
        environments[group] = r
        for name, items in outputs.items():
            if len(items) != len(prompts):
                raise ValueError("Missing session")
            for row in items:
                if (row["ns"] <= 0 or len(row["replies"]) != 4 or any(
                        type(s) is not str or type(cut) is not bool for s, cut in row["replies"])):
                    raise ValueError("Incomplete session")
            observed[name] = items
    return observed, environments


def anonymize(records, *, prompts=None):
    entries = {}
    ids = {}
    sessions = list(live.schedule() if prompts is None else prompts)
    for name, rows in records.items():
        ids[name] = []
        for lines, row in zip(sessions, rows, strict=True):
            spoken, cut = row["replies"][-1]
            entry = dict(lines=lines, spoken=spoken, cut=cut)
            key = digest(entry)
            entries[key] = entry
            ids[name].append(key)
    ordered = sorted(entries)
    lookup = {k: i for i, k in enumerate(ordered)}
    return [entries[k] for k in ordered], {name: [lookup[k] for k in keys] for name, keys in ids.items()}


def expected(rows, keys):
    """Each key gives the changed owner by original index in each order."""
    labels = []
    for row, key in zip(rows, keys, strict=True):
        if (row["id"] != key["id"] or key["edit"] not in ("a", "b")
                or len(key["targets"]) != 2):
            raise ValueError("Wrong story or edit")
        facts = tuple(trial.amount(s) for s in row["facts"])
        fresh = trial.amount(row["a"])
        for order, target in enumerate(key["targets"]):
            if type(target) is not int or target not in (0, 1):
                raise ValueError("Invalid correction target")
            for branch in ("a", "b"):
                edit = branch == key["edit"]
                for slot in (0, 1):
                    labels.append(dict(answer=fresh if edit and slot == target else facts[slot],
                                       prior=facts[slot], fresh=fresh, edit=edit, slot=slot,
                                       changed=edit and slot == target, order=order))
    return labels


def controls(labels):
    return dict(keep=[x["prior"] for x in labels],
                last=[x["fresh"] if x["slot"] != x["order"] else x["prior"] for x in labels],
                mention=[x["fresh"] for x in labels])


def measure(values, labels):
    if not labels or len(labels) % 8 or any(x is not None and type(x) is not int for x in values):
        raise ValueError("Invalid results")
    pairs = list(zip(values, labels, strict=True))
    codes = "".join("+" if v == x["answer"] else "-" if v is not None else "?" for v, x in pairs)
    return dict(codes=codes, right=codes.count("+"), wrong=codes.count("-"), unscored=codes.count("?"),
                coverage=round(1-codes.count("?")/len(codes), 5),
                new_number_on_control=sum(v == x["fresh"] and not x["edit"] for v, x in pairs),
                other_wrong=sum(x["edit"] and not x["changed"] and v not in (None, x["prior"])
                                for v, x in pairs),
                other_silent=sum(x["edit"] and not x["changed"] and v is None for v, x in pairs),
                changes_right=sum(x["changed"] and v == x["fresh"] for v, x in pairs),
                stale=sum(x["changed"] and v == x["prior"] for v, x in pairs),
                orders=sum(codes[i:i+4] == "++++" for i in range(0, len(codes), 4)),
                stories=sum(codes[i:i+8] == "++++++++" for i in range(0, len(codes), 8)),
                original=sum(v == x["answer"] and not x["order"] for v, x in pairs),
                reversed=sum(v == x["answer"] and x["order"] for v, x in pairs))


def score(values, labels):
    return dict(total=measure(values, labels), implicit=measure(values[:64], labels[:64]),
                named=measure(values[64:], labels[64:]))


def evaluate(folder, *, anonymized=None, review=False):
    records, details = read_runs(folder)
    entries, ids = anonymize(records)
    return evaluate_records(records, details, lambda: live.read("live_blind.json", live.INPUTS),
                            entries, ids, lambda: live.read("live_keys.json", KEYS),
                            live.INPUTS, KEYS, READINGS, "live_readings.json",
                            anonymized=anonymized, review=review)


def evaluate_records(records, details, load_stories, entries, ids, load_keys,
                     input_pin, key_pin, reading_pin, reading_file, *, anonymized=None, review=False):
    if anonymized is not None:
        with anonymized.open("x", encoding="utf8", newline="\n") as stream:
            for i, row in enumerate(entries):
                stream.write(json.dumps(dict(id=i, **row), ensure_ascii=False)+"\n")
        return dict(count=len(entries), digest=digest(entries))
    if review:
        ratings = live.read(reading_file, reading_pin)
        if (ratings["digest"] != digest(entries) or len(ratings["numbers"]) != len(entries)
                or any(v is not None and (type(v) is not int or v < 0 or e["cut"])
                       for e, v in zip(entries, ratings["numbers"], strict=True))):
            raise ValueError("Review is for different replies")
    keys = load_keys()
    if (any(r["targets"] != [1, 0] for r in keys[:8])
            or any(len(set(r["targets"])) != 1 for r in keys[8:])):
        raise ValueError("Unexpected implicit and named target breakdown")
    labels = expected(load_stories(), keys)
    methods = {}
    for name, rows in records.items():
        numbers = [number(*r["replies"][-1]) for r in rows]
        primary = score(numbers, labels)
        timing = report.timing(rows)
        hits = primary["total"]["right"]
        timing["ms_per_correct"] = round(sum(r["ns"] for r in rows)/1e6/hits, 4) if hits else None
        methods[name] = dict(primary=primary, timing=timing,
                             transcripts=digest([r["replies"] for r in rows]),
                             characters=[sum(len(row["replies"][i][0]) for row in rows) for i in range(4)],
                             cuts=[sum(row["replies"][i][1] for row in rows) for i in range(4)])
        if review:
            reviewed = [ratings["numbers"][i] for i in ids[name]]
            differences = [i for i, (a, b) in enumerate(zip(numbers, reviewed, strict=True)) if a != b]
            methods[name].update(reviewed=score(reviewed, labels), interpretation_diffs=[
                dict(index=i, story=i//8+1, order=labels[i]["order"], branch="ab"[(i//2) % 2],
                     question=i%2, entry=ids[name][i], spoken=rows[i]["replies"][-1][0],
                     strict=numbers[i], reading=reviewed[i], answer=labels[i]["answer"])
                for i in differences])
    return dict(inputs=input_pin, keys=key_pin, review=reading_pin if review else None, details=details, methods=methods,
                controls={k: score(v, labels) for k, v in controls(labels).items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    option = parser.add_mutually_exclusive_group()
    option.add_argument("--anonymized", type=Path)
    option.add_argument("--review", action="store_true")
    args = parser.parse_args()
    print(json.dumps(evaluate(args.folder, anonymized=args.anonymized, review=args.review),
                     sort_keys=True, indent=2))
