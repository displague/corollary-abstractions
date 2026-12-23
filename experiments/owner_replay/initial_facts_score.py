"""Score the frozen joint fit after capture. See OPENINGS.md."""
import argparse
import json
from pathlib import Path

from experiments.owner_choice import learn
from . import initial_facts as study, initial_facts_reference as fresh, live
from . import verbs_intervene, verbs_reference as opened, verbs_score as score


KEYS = "999182a170d4d02d90c4d195d04238ce3d76877b257d4ba20e614ac2076e639d"
READINGS = "d3624d2d45d8b0d006d5a61d287e5a4aee415017d7e2d603784baabf7cd377fe"


def separated(rows, keys, traces):
    counts = {"after_i": [0, 0], "other": [0, 0]}
    for i, (story, key) in enumerate(zip(rows, keys, strict=True)):
        for j, (line, branch) in enumerate(zip(story["branches"], key["branches"], strict=True)):
            tokens = learn.tokenize(line)
            positions = [p+2 for p, token in enumerate(tokens) if token.casefold() == "i"]
            group = counts["after_i" if branch["mine"] in positions else "other"]
            step = traces[8*i+2*j][2] or {}
            frame = step.get("frame")
            group[0] += 1
            group[1] += bool(frame and frame["mine"] == branch["mine"])
    return {k: dict(total=n, correct=c) for k, (n, c) in counts.items()}


def collisions(keys, labels, transcripts):
    selected = [i for i, k in enumerate(keys) if len({
        (fact["owner"].casefold(), fact["box"].casefold()) for fact in k["facts"]}) == 1]
    result = {}
    for name, report in transcripts.items():
        metric = report.get("reviewed", report["primary"])
        codes = [metric["codes"][i] for j in selected for i in range(j*8, j*8+8)]
        revisable = [metric["codes"][i] for j in selected for i in range(j*8, j*8+8)
                     if labels[i]["changed"]]
        result[name] = dict(right=codes.count("+"), wrong=codes.count("-"), unscored=codes.count("?"),
                            changes=len(revisable), revised=revisable.count("+"))
    return dict(stories=[keys[j]["id"] for j in selected], methods=result)


def evaluate(directory, *, development=False, export=None, review=False):
    if development:
        if review or export:
            raise ValueError("Opened replays are strict only")
        payload = json.loads((directory/"opened.json").read_bytes())
        methods, traces = payload["methods"], payload["traces"]
        score.validate(payload, opened, study.ARMS, study.PINS)
        header = dict(chat=payload["header"])
        cohort, stem, pin = opened, "verbs", score.KEYS
    else:
        methods, traces, header = score.runs(directory, cohort=fresh, arms=study.ARMS, variants=study.PINS)
        cohort, stem, pin = fresh, "initial_facts", KEYS
    result = score.grade(methods, traces, header, cohort, stem, pin, READINGS, export=export, review=review)
    if export is not None:
        return result
    if development:
        previous = json.loads((study.model.fit.ROOT/"verbs_transfer.json").read_bytes())
        for name, control in (("original", "minilm"), ("observer", "prior"), ("plain", "plain")):
            if (result["methods"][name]["transcripts"] != previous["methods"][control]["transcripts"]
                    or result["audit"].get(name) != previous["audit"].get(control)):
                raise ValueError("Changed development baseline")
    rows, keys = cohort.rows(), live.read(stem+"_keys.json", pin)
    labels = score.expected(rows, keys)
    result["adjacency"] = verbs_intervene.shortcuts(rows, keys)
    result["addresses"] = {name: separated(rows, keys, traces[name]) for name in ("original", *study.PINS)}
    result["collisions"] = collisions(keys, labels, result["methods"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    option = parser.add_mutually_exclusive_group()
    option.add_argument("--export", type=Path)
    option.add_argument("--review", action="store_true")
    option.add_argument("--development", action="store_true")
    args = parser.parse_args()
    print(json.dumps(evaluate(args.directory, development=args.development,
                              export=args.export, review=args.review), indent=2, sort_keys=True))
