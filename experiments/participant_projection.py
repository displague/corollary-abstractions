"""ADR 0079. Score role-specific agreement in recorded decisions. Never used in chat."""
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent / "results"
ROLES = ("speaker", "listener")
OBJECT = ("owner", "name")


def agrees(raw, fields):
    if raw["blocked"]:
        return False
    proposals = raw["proposals"]
    if len(proposals) != 3:
        raise ValueError("Expected three votes")
    return sum(v is not None and all(v[k] == raw["target"][k] for k in fields)
               for v in proposals) >= 2


def summarize(groups, arm):
    counts = Counter()
    for group in groups:
        for family in group[arm]["records"]:
            for pair in family:
                sides = [row["raw"] for row in pair["rows"]]
                if len(sides) != 2:
                    raise ValueError("Expected both directions")

                def both(fields):
                    return all(agrees(r, fields) for r in sides)

                people = both(ROLES)
                counts["pairs"] += 1
                counts["complete"] += pair["complete"]
                counts["people_with_full_vote"] += all(r["people"] for r in sides)
                counts["people"] += people
                counts["people_without_completion"] += people and not pair["complete"]
                counts["people_missing_owner_or_object"] += people and not both(OBJECT)
                for field in OBJECT:
                    counts["people_missing_"+field] += people and not both((field,))
                if pair["complete"] and not people:
                    raise ValueError("Complete pair lacks a joint role majority")
    return dict(counts)


if __name__ == "__main__":
    first = json.loads((ROOT / "participant_trial.json").read_bytes())
    second = json.loads((ROOT / "alignment_trial.json").read_bytes())["fresh"]
    for label, groups, arms in (("AB", [first["a"], first["b"]], ("closed", "external")),
                                ("CD", list(second.values()), ("external", "direct", "aligned"))):
        for arm in arms:
            print(label, arm, summarize(groups, arm))
