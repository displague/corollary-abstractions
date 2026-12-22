"""Post-hoc ADR 0061 analysis of where the bystander occurs in saved reports."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from concepts import tokenize

ROOT = Path(__file__).resolve().parent/"results"
CASES = ROOT/"separate_cases.json"
SOURCE = ROOT/"separate_trial.json"
OUTPUT = ROOT/"bystander_positions.json"
VERSIONS = ("original", "lower")
MEMORY = ("present", "absent")
CONDITIONS = {f"{m}_{v}" for m in MEMORY for v in VERSIONS}
OUTCOMES = ("exact", "bystander", "other_speaker", "correct_speaker_inexact", "unattributed")


def positions(case, j):
    """Zero-based token positions, using the authored speaker independently of any prediction."""
    a, b, c = (name.casefold() for name in case["people"])
    verb = ("says", "thinks")[j]
    tokens = tokenize(case["turns"][3+j])
    if len({a, b, c, verb}) != 4 or any(tokens.count(w) != 1 for w in (a, b, c, verb)):
        raise ValueError("Expected three distinct people and one reporting verb")
    speaker = tokens.index((b, a)[j])
    bystander, verb = tokens.index(c), tokens.index(verb)
    between = min(speaker, verb) < bystander < max(speaker, verb)
    return dict(speaker=speaker, bystander=bystander, verb=verb, between=between)


def outcome(chat, j, step, text, wanted, bystander):
    actual = chat["people"][j]
    if "rows" in chat:
        decision = chat["rows"][step]["decision"]
        claim = decision["claim"] if decision else {}
        if claim.get("speaker") != actual or (claim and claim["text"] != text):
            raise ValueError("Mismatched transcript")
    if chat[step]:
        if actual != wanted:
            raise ValueError("An exact report must name the expected speaker")
        return "exact"
    if actual is None:
        return "unattributed"
    if actual == bystander:
        return "bystander"
    return "correct_speaker_inexact" if actual == wanted else "other_speaker"


def summarize(rows, methods):
    """Count distinct texts separately from their repeated uses in chat."""
    totals = dict(families=len({r["family"] for r in rows}),
                  authored_reports=len({(r["family"], r["step"]) for r in rows}),
                  distinct_texts=len({r["text"] for r in rows}), presentations=len(rows))
    for method in methods:
        counts = Counter(r["outcomes"][method] for r in rows)
        totals[method] = {key: counts[key] for key in OUTCOMES}
    changes = [(f"{r['outcomes']['late']}_to_{r['outcomes']['separate']}", r["text"]) for r in rows]
    totals["transitions"] = dict(Counter(change for change, text in changes))
    # A text can contribute to different outcomes depending on the saved facts.
    totals["transition_texts"] = dict(Counter(change for change, text in set(changes)))
    return totals


def analyze(groups, scores):
    """The split was chosen after scoring. Author, wording and position vary together."""
    families = {f"{author}{i}": (author, c) for author, cases in groups.items()
                for i, c in enumerate(cases, 1)}
    for data in scores.values():
        if set(data["rows"]) != set(families) or any(set(v) != CONDITIONS for v in data["rows"].values()):
            raise ValueError("Unpaired families or presentations")
    rows = []
    for family, (author, case) in families.items():
        a, b, c = (name.casefold() for name in case["people"])
        for j, step in enumerate(("first", "reverse")):
            location = positions(case, j)
            original = case["turns"][3+j]
            for version in VERSIONS:
                text = original if version == "original" else original.lower()
                for memory in MEMORY:
                    condition = f"{memory}_{version}"
                    outcomes = {method: outcome(data["rows"][family][condition], j, step,
                                                text, (b, a)[j], c) for method, data in scores.items()}
                    rows.append(dict(author=author, family=family, step=step, version=version,
                                     memory=memory, text=text, outcomes=outcomes, **location))

    def split(selected):
        return {key: summarize([r for r in selected if r["between"] == flag], scores)
                for key, flag in (("between", True), ("outside", False))}

    total = summarize(rows, scores)
    for method, data in scores.items():
        counts = data["counts"]
        found = total[method]
        if (found["exact"] != counts["exact"] or found["bystander"] != counts["observer"]
                or found["bystander"]+found["other_speaker"] != counts["wrong_names"]):
            raise ValueError(f"Disagreement with saved {method} counts")
    return dict(post_hoc=True, total=total, positions=split(rows), rows=rows,
                by_author={a: split([r for r in rows if r["author"] == a]) for a in groups},
                by_case={v: split([r for r in rows if r["version"] == v]) for v in VERSIONS},
                by_memory={m: split([r for r in rows if r["memory"] == m]) for m in MEMORY})


def run(cases=CASES, source=SOURCE):
    case_text = cases.read_text(encoding="utf-8")
    source_text = source.read_text(encoding="utf-8")
    trial = json.loads(source_text)
    digest = sha256(case_text.encode()).hexdigest()
    if digest != trial["cases_sha256_lf"]:
        raise ValueError("Cases do not match the saved trial")
    result = analyze(json.loads(case_text), trial["scores"])
    result.update(cases_sha256_lf=digest, source_sha256_lf=sha256(source_text.encode()).hexdigest())
    return result


def main():
    from stance_history import persist
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = run()
    for position, counts in result["positions"].items():
        print(position, counts["authored_reports"], "authored reports,", counts["distinct_texts"],
              "distinct texts,", counts["presentations"], "presentations")
        for method in ("late", "separate"):
            print(method, counts[method])
    persist(result, OUTPUT, args.write)


if __name__ == "__main__":
    main()
