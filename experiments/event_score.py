"""Address evidence and blind numerical scoring on independent event contrasts."""
import argparse
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import event_capture as trial
from event_capture import chat, grade, loss, old, plain


KEY = "0512f0b91f4bbc5323735e69927b439e90b303b37539cc7b272b9bfc0fe6682d"
REVIEW = "966228418b540f588dfb9e2a00bdc17f75a261ece1ed5f8014efd07dfa726604"
ORDERED = "0c3fe95636ab75b004e3a5332af08987dac1516b4b8fd9a72c9674e03b63da66"


def address(text, word):
    if word is None:
        return None
    words = [w.lower() for w in chat.tokens(text)]
    if not word.isalpha() or words.count(word.lower()) != 1:
        raise ValueError("Missing or repeated word")
    return words.index(word.lower())


def wanted(lines, answer):
    scene, question = lines
    return dict(source=dict(person=address(scene, answer["actor"]), verb=address(scene, answer["event"])),
                query=dict(person=address(question, answer["owner"]), verb=address(question, answer["verb"])))


def contrast(group, a, b, x, y):
    field = "owner" if group == "owner" else "verb"

    def masked(lines, key):
        words = list(chat.tokens(lines[1]))
        words[address(lines[1], key[field])] = "@"
        return [word.lower() for word in words]

    if (x[field].lower() == y[field].lower() or masked(a, x) != masked(b, y)
            or sum(z["value"] is None for z in (x, y)) != 1):
        raise ValueError("Expected a minimal contrast")
    if group == "owner":
        if (x["verb"].lower() != y["verb"].lower() or
                any((z["actor"].lower() == z["owner"].lower()) != (z["value"] is not None) for z in (x, y))):
            raise ValueError("Actor mismatch")
    elif any(z["owner"].lower() != z["actor"].lower() for z in (x, y)):
        raise ValueError("Changed person in an action contrast")


def validate(pairs, keys):
    if len(pairs) != 24 or len(keys) != 12 or len({tuple(p) for p in pairs}) != 24:
        raise ValueError("Missing histories")
    expected = []
    for i, group in enumerate(keys):
        name = "owner" if i < 6 else "action" if i < 10 else "unnamed"
        a, b = pairs[2*i:2*i+2]
        x, y = group["answers"]
        if (group["id"] != i+1 or group["group"] != name or a[0] != b[0]
                or x["value"] == y["value"] or x["actor"] != y["actor"] or x["event"] != y["event"]):
            raise ValueError("Changed source or duplicated answer")
        for lines, answer in ((a, x), (b, y)):
            grade.verify(lines, answer)
            addresses = wanted(lines, answer)
            if any(d["verb"] is None or (d["person"] is None) != (name == "unnamed")
                   for d in addresses.values()):
                raise ValueError("Missing evidence")
            expected.append(answer)
        if i < 10:
            contrast(name, a, b, x, y)
        elif x["value"] is None or y["value"] is None:
            raise ValueError("Expected two answers")
    return expected


def support(rows, pairs, expected, marks):
    evidence, roles, checks = [], [], []
    for i, (r, lines, y) in enumerate(zip(rows, pairs, expected, strict=True), 1):
        link = r["link"]
        if not link:
            checks.append("unreached")
            continue
        decision = link["decision"]
        checks.append(decision)
        addresses = wanted(lines, y)
        if (link["start"] != len(chat.tokens(lines[0]))
                or any(link[k]["ambiguous"] or any(link[k][field] != v for field, v in target.items())
                       for k, target in addresses.items())):
            continue
        roles.append(i)
        if y["value"] is None:
            if i in marks["strict"]["explicit"] and decision == ("other person" if i <= 12 else "other action"):
                evidence.append(i)
        elif i in marks["operands"] and decision in ("literal", "lemma", "regular") and (not y["actor"] or i in marks["owners"]):
            evidence.append(i)
    return dict(links=checks, roles=roles, evidence=evidence,
                supported_pairs=[j for j in marks["strict"]["confirmed_pairs"]
                                 if 2*j-1 in evidence and 2*j in evidence])


def score(data, shared, numeric, *, alternate=None):
    pairs = trial.pairs() if alternate is None else alternate.pairs()
    if alternate is not None and set(map(tuple, trial.pairs())).intersection(map(tuple, pairs)):
        raise ValueError("Repeated history across independent sets")
    pin, key, review_pin, ordered = ((trial.INPUT, KEY, REVIEW, ORDERED) if alternate is None else
                                     (alternate.INPUT, alternate.KEY, alternate.REVIEW, alternate.ORDERED))
    base = "event" if alternate is None else "event_second"
    names = trial.READERS if alternate is None else (*trial.READERS, *chat.FOLLOWUP)
    expected = validate(pairs, old.pinned(base+"_keys.json", key))
    if (data["fits"] != chat.model.PIN or data["inputs"] != pin
            or grade.trial.digest(data, shared, numeric) != ordered):
        raise ValueError("Changed evidence requires new review")
    entries = old.pinned(base+"_review.json", review_pin)
    anonymous = grade.trial.anonymous(data, shared, numeric)
    if ([r["id"] for r in entries] != [r["id"] for r in anonymous]
            or any(r["value"] is not None and type(r["value"]) is not int for r in entries)):
        raise ValueError("Missing or invalid numerical review")
    review = {r["id"]: r["value"] for r in entries}
    result = dict(inputs=pin, ordered=ordered, weights=chat.model.PIN, keys=key, review=review_pin,
                  distinct=len(review), setup=data["setup"],
                  shared=grade.reference(shared, grade.REFERENCE.FORMAT, pairs, expected, review),
                  numeric=grade.reference(numeric, grade.REFERENCE.NUMERIC, pairs, expected, review))
    index = loss.noun_facts.load()
    for mode, schedule in trial.capture.schedules(pairs).items():
        systems = data["runs"][mode]
        if set(systems) != set(names):
            raise ValueError("Incomplete comparison")
        result[mode] = {}
        for name, rows in systems.items():
            marks = grade.local(mode, rows, schedule, expected, review, index)
            if mode == "split":
                marks.update(support(rows, pairs, expected, marks))
            result[mode][name] = marks
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with plain.offline():
        print(json.dumps(score(*grade.trial.load(args.directory)), sort_keys=True, indent=2))
