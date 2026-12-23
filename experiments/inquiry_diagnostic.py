"""Post-open attribution. Neither source labels nor oracle programs enter Chat."""
from collections import defaultdict
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import inquiry_score as score
from inquiry_capture import chat, histories, plain, previous, reader


def classify(step, key, code):
    if step["admitted"] is None:
        return step["stage"]
    if key["source"] is None:
        if code != "?":
            return "unsupported number"
        return "refused" if not step["admitted"] else "admitted without number"
    if step["selected"] != key["source"]:
        return "different source"
    if not step["admitted"]:
        return "refused fact"
    return {"+": "correct", "-": "wrong calculation", "?": "no result"}[code]


def program(policy, source, raw):
    """Replay the selector's arithmetic on just one eligible source."""
    result = chat.study.Attempt(policy.original).resolve(raw, [source])
    if result is None:
        return None
    row, proposal = result
    value = proposal.execute(row[3], policy.original.engine)
    if value is None or value < 0:
        return None
    return dict(op=proposal.op.name.lower(), slots=[proposal.left, proposal.right], value=value)


def run():
    rows = histories()
    labels = score.labels(rows, score.old.pinned("inquiry_keys.json", score.KEY))
    data = json.loads((chat.study.ROOT/"inquiry_grade.json").read_bytes())
    if (data["ordered"] != score.ORDERED or data["fits"] != reader.PIN
            or data["keys"] != score.KEY or data["review"] != score.REVIEW):
        raise ValueError("Changed grade")
    models, _ = previous.methods()
    policies, _ = reader.compose(models)
    runs = data["split"]
    ordered = runs["ordered"]
    bounds = defaultdict(list)
    details = []
    for i, (lines, key) in enumerate(zip(rows, labels, strict=True)):
        raw = lines[-1]
        query = reader.fit.tokens(raw)
        choices = list(chat.study.observations(lines[:-1], raw))
        best = chat.choose(choices, query)
        selected = len(lines)-1-best[0]
        votes = {}
        for arm in reader.fit.ARMS:
            step = runs[arm]["decisions"]["rows"][i]
            ballots = policies[arm].permit.votes(best[2], query)
            if (ballots is None or step["selected"] != selected or step["id"] != i+1
                    or step["admitted"] != (sum(ballots) >= 2) or step["other_number"]):
                raise ValueError("Incomparable final input or preemption")
            votes[arm] = ballots
        step = ordered["decisions"]["rows"][i]
        code = ordered["reviewed"]["codes"][i]
        original = program(policies["ordered"], best, raw)
        prior = runs["overlap"]["reviewed"]["codes"][i]
        projected = "+" if original and original["value"] == key["value"] else "-" if original else "?"
        if (projected != prior or code != (prior if step["admitted"] else "?")
                or (code == "+") != (i+1 in ordered["evidence"]["exact"])):
            raise ValueError("Different final outcome")
        stage = classify(step, key, code)
        bounds[stage].append(i+1)
        if not step["admitted"]:
            lost = "none" if prior == "?" else "unsupported" if key["source"] is None else prior
            bounds["blocked "+lost].append(i+1)
        detail = dict(id=i+1, group=key["group"], stance=key["stance"], selected=selected,
                      source=key["source"], stage=stage, votes=votes, ungated=original)
        if key["source"] is not None:
            source, = [c for c in choices if len(lines)-1-c[0] == key["source"]]
            if selected == key["source"] and step["admitted"]:
                bounds["perfect arithmetic"].append(i+1)
            policy = policies["ordered"]
            allowed = policy.permit(source[2], query)
            if selected == key["source"] and step["admitted"] != allowed:
                raise ValueError("Admission changed")
            ideal = program(policy, source, raw)
            detail.update(oracle_source_allowed=allowed, oracle_source_program=ideal)
            if allowed:
                bounds["perfect source and arithmetic"].append(i+1)
            if ideal and ideal["value"] == key["value"]:
                bounds["perfect source without gate"].append(i+1)
                if allowed:
                    bounds["perfect source"].append(i+1)
        details.append(detail)
    return dict(ordered=score.ORDERED, counts={k: len(v) for k, v in bounds.items()}, ids=bounds, rows=details)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2))
