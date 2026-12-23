"""Opened rate-only ceiling. No forced family or supplied position reaches Chat."""
from collections import Counter
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import legal_score as score
from legal_score import capture, chat
from legal_reader import reader, decide


def rank(scores, d):
    _, factors, denominators, *_ = scores
    totals = []
    for i in range(3):
        a, b = [j for j in range(3) if j != i]
        totals.append(float(factors[a]+factors[b]+denominators[i+1]))
    # Charge all ties against the desired plan.
    return sum(x >= totals[d] for x in totals)


def run(directory):
    lines = score.reference.schedule(capture.cap.HERE)
    keys = score.labels(lines)
    rows = score.read(directory)["preserve_dialog"]["runs"]["blind"]["legal"]
    models = [reader.load(reader.DIRECTORY/f"mixed-{s}.pt") for s in reader.SEEDS]
    capture.legal.native.parameters(models)
    by_pos = {str(i): Counter() for i in (1, 2, 3)}
    cases = []
    for i, (line, k, row) in enumerate(zip(lines, keys, rows, strict=True)):
        if k["kind"] != "rate":
            continue
        text = reader.parse(line)
        d = k["divisor"]-1
        tally = by_pos[str(d+1)]
        tally["examples"] += 1
        turn, = row["turns"]
        tally["asked"] += turn["path"].get("ask") is True
        tally["opened"] += turn["state"]["problem"] is not None
        decisions, ranks = [], []
        for m in models:
            parts = tuple(t[0] for t in m(*reader.batch([(text, None)], m.vocab)))
            tally["new"] += reader.KINDS[int(parts[0].argmax())] == "new"
            tally["direct_divisor"] += int(parts[2].argmax()) == d+1
            decisions.append(decide(parts, text, True))
            ranks.append(rank(parts, d))
            tally[f"rank_{ranks[-1]}"] += 1
        tally["all_rank_first"] += max(ranks) == 1
        tally["majority_rank_first"] += ranks.count(1) >= 2
        tally["disagree"] += len(set(decisions)) > 1
        tally["all_pass"] += all(r[0] == reader.PASS for r in decisions)
        tally["unanimous_correct_program"] += reader.agree(decisions)[0][-1] == d
        cases.append(dict(index=i+1, divisor=k["divisor"], ranks=ranks, decisions=decisions))
    return dict(inputs=score.reference.INPUT, keys=score.KEYS, seeds=reader.SEEDS,
                by_divisor=by_pos, cases=cases)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), chat.ref.replay.trial.plain.offline():
        print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, indent=2, allow_nan=False))
