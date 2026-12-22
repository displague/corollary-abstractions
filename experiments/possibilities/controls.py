"""Construction gate for ADR 0092. No evaluator or model is imported."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
SOURCE = "64fe00388f30952e13f4a2f99c2481eb6e0e1a35b1f5d71d10c2e7834c7103d2"
LABELS = "54bf0c9aaca809c652c794d6c1e3af12c32e2555a7c71bd8db11269b30040ca4"


def load(path, digest):
    text = path.read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != digest:
        raise ValueError(f"Changed freeze: {path.name}")
    return json.loads(text)


def _last(lines, item):
    for line in reversed(lines):
        if item in line["formula"][1:]:
            return ["forced", line["polarity"] == "positive"]
    return ["open", None]


def _all_speakers(lines, masks, assignments, column):
    # Deliberately ignore the distinction between an assertion and a report.
    active = [masks[s["id"]] for s in lines if s["force"] != "doubt"]
    seen = {row[column] for i, row in enumerate(assignments)
            if all(mask[i] == "1" for mask in active)}
    if len(seen) == 1:
        return ["forced", "1" in seen]
    return ["open" if seen else "inconsistent", None]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def measure():
    src = load(ROOT / "sources.json", SOURCE)
    labels = load(ROOT / "labels.json", LABELS)
    sources = {s["id"]: s for s in src["sources"]}
    cases = {c["id"]: c["sources"] for c in src["cases"]}
    require(labels["manifest_sha256"] == SOURCE and
            sources.keys() == labels["masks"].keys(), "missing source")
    expected = [(c, v) for c in cases for v in src["views"]]
    require([(c, v) for c, v, *_ in labels["views"]] == expected, "missing view")
    outcomes = {v: Counter() for v in src["views"]}
    misses = {name: {v: [] for v in src["views"]}
              for name in ("open", "last", "all_speakers")}
    answers = {}
    for case, view, _, _, _, red, blue in labels["views"]:
        lines = [sources[s] for s in cases[case]]
        answers[case, view] = [red[:2], blue[:2]]
        for i, (item, result) in enumerate(zip(src["objects"], (red, blue), strict=True)):
            status, answer, _ = result
            outcomes[view][str(answer).lower() if status == "forced" else status] += 1
            proposals = (["open", None], _last(lines, item),
                         _all_speakers(lines, labels["masks"], src["assignments"], i))
            for name, proposal in zip(misses, proposals, strict=True):
                if proposal != result[:2]:
                    misses[name][view].append([case, item])

    def words(case):
        return Counter(w for s in cases[case]
                       for w in re.findall("[a-z]+", sources[s]["text"].lower()))

    for ids in cases.values():
        direct = [s for s in ids if sources[s]["force"] != "report"]
        require(direct in cases.values(), "no report-removal counterpart")
    for view in outcomes.values():
        require(view.keys() == {"true", "false", "open", "inconsistent"} and
                view.total() == 32, "incomplete outcome coverage")
    def e(case):
        return answers[case, "endorsed"]

    def a(case):
        return answers[case, "assumed"]

    require(words("c09") == words("c10") and e("c09")[0] == ["forced", True]
            and e("c10")[0] == ["open", None] and a("c09") == a("c10")
            and a("c10")[0] == ["forced", True], "matched contrast")
    require(cases["c08"][:-1] == cases["c15"][:-1] and
            sources["b"]["formula"] == sources["jb"]["formula"] and
            e("c08") != e("c15") == [["open", None]] * 2 and
            a("c08") == a("c15") == e("c08"), "single speaker")
    require(e("c13")[1] == e("c06")[1] == ["forced", True] and
            e("c12")[1] == ["open", None] and
            a("c13")[1] == ["inconsistent", None], "retraction contrast")
    for name, by_view in misses.items():
        require(any(by_view.values()), f"perfect control: {name}")
    return {"manifest_sha256": SOURCE, "labels_sha256": LABELS, "outcomes": outcomes,
            "correct": {name: {v: outcomes[v].total() - len(keys)
                               for v, keys in views.items()} for name, views in misses.items()},
            "misses": misses}


if __name__ == "__main__":
    print(json.dumps(measure(), separators=(",", ":")))
