"""Supplied-role identity checks. These never authorize changes in Chat. See HEADS.md."""
from collections import Counter
import json

from experiments.owner_choice import learn
from . import initial_facts_score, live, verbs_score


METHODS = ("simple", "local", "ties", "recent")


def address(line, fact, kind):
    owner, head = fact["owner"].casefold(), fact["box"].casefold()
    words = [t.casefold() for t in learn.tokenize(line)]
    hits = [i for i, token in enumerate(words) if token == head]
    previous = None
    if len(hits) == 1 and hits[0] and words[hits[0]-1].isalpha():
        previous = words[hits[0]-1]
    return owner, head, kind, previous


def select(records, request, method):
    if method not in METHODS:
        raise ValueError("Unknown address comparison")
    candidates = [(i, key) for i, key in records if key[:3] == request[:3]]
    if method == "recent":
        return candidates[-1][0] if candidates else None
    if method == "local" or (method == "ties" and len(candidates) > 1):
        candidates = [(i, key) for i, key in candidates if request[3] and key[3] == request[3]]
    return candidates[0][0] if len(candidates) == 1 else None


def check(rows, keys):
    # Occurrence IDs remain attached to their sources when order changes.
    counts = {}
    seen = set()
    for story, key in zip(rows, keys, strict=True):
        if (story["id"] != key["id"] or story["id"] in seen or len(key["facts"]) != 2
                or len(story["branches"]) != 4 or len(story["questions"]) != 2
                or type(key["target"]) is not int or key["target"] not in (0, 1)):
            raise ValueError("Wrong key")
        seen.add(story["id"])
        kind = key["kind"]
        records = [(i, address(s, f, kind)) for i, (s, f) in
                   enumerate(zip(story["facts"], key["facts"], strict=True))]
        group = "collision" if records[0][1][:3] == records[1][1][:3] else "distinct"
        full = Counter()
        requests = [(key["target"], s, "proposal") for s in story["branches"]]
        requests += [(i, s, "question") for i, s in enumerate(story["questions"])]
        for slot, line, purpose in requests:
            # Supply role values, never the target index to select().
            request = address(line, key["facts"][slot], kind)
            for mode, sources in (("original", records), ("reversed", records[::-1]),
                                  ("missing", [r for r in records if r[0] != slot])):
                for method in METHODS:
                    predicted = select(sources, request, method)
                    bucket = counts.setdefault(group, {}).setdefault(mode, {}).setdefault(
                        method, {}).setdefault(purpose, Counter(correct=0, wrong=0, abstained=0))
                    if mode == "missing" and predicted == slot:
                        raise AssertionError("Absent target returned")
                    bucket["abstained" if predicted is None else "correct" if predicted == slot else "wrong"] += 1
                    full[mode, method] += predicted == slot
        for (mode, method), n in full.items():
            if mode != "missing":
                bucket = counts[group][mode][method].setdefault("stories", Counter(total=0, all_six=0))
                bucket["total"] += 1
                bucket["all_six"] += n == 6
    return counts


def run():
    return {name: dict(inputs=source.INPUTS, keys=pin, counts=check(source.rows(), live.read(filename, pin)))
            for name, source, filename, pin in (
                ("previous", verbs_score.test, "verbs_keys.json", verbs_score.KEYS),
                ("next", initial_facts_score.fresh, "initial_facts_keys.json", initial_facts_score.KEYS))}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
