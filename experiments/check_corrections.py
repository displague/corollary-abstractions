"""Replay the A10 repair and the distinct two-turn development questions on CPU."""
from collections import Counter
import json

import torch

import compare_natural as reader
from natural_chat import Conversation
from paired_episodes import episodes
from visibility_audit import diagnose, load_weights


def chat(model, examples):
    counts = Counter()
    for row in examples:
        s = Conversation(model)
        s.reply(row.text)
        expected = dict(zip(row.order, row.factors))
        if s.last is None:
            if s.pending:
                ok = s.pending.output == "kinetic energy" and s.pending.changes == expected
                counts["right_offer" if ok else "wrong_offer"] += 1
            else:
                counts["choice" if s.options else "ask"] += 1
            continue
        if s.last.output != "kinetic energy" or s.last.changes != expected:
            counts["wrong_initial"] += 1
            continue
        s.reply(row.followup)
        del expected[row.order[row.retract]]
        if s.last.changes == expected and s.steps[-1].factor == row.intended_energy:
            counts["exact_pair"] += 1
        elif s.awaiting_withdrawal:
            counts["clarify_edit"] += 1
        else:
            counts["wrong_final"] += 1
    return dict(counts)


def main():
    torch.set_num_threads(1)
    assets = reader.HERE / "results"
    baseline = json.loads((assets / "visibility_current.json").read_bytes())
    policies = {"nearest": reader.nearby, "local": lambda x: reader.nearby(x, True),
                "symbolic": reader.bind}
    for seed, model in load_weights(assets, reader.tiny.WEIGHTS.stem, reader.tiny.Binder, {}):
        policies[seed] = model.bind
        for split in ("train", "test"):
            examples = {(e.text, e.followup): e for e in episodes(split)}
            print(seed, split, len(examples), chat(model, examples.values()))
    rows, hashes = reader.examples(tuple(baseline["question_sha256_lf"]))
    if hashes != baseline["question_sha256_lf"]:
        raise ValueError("question set changed")
    result = diagnose(reader, rows, reader.Session(None), policies)
    changed = [b for a, b in zip(baseline["rows"], json.loads(json.dumps(result["rows"])), strict=True)
               if a != b]
    print("changed rows", [row["id"] for row in changed])
    if [r["id"] for r in changed] != ["a10"]:
        raise ValueError("expected only the conditional question to change")
    for name, decision in changed[0]["policies"].items():
        if decision["outcome"] != "correct" or decision.get("result") != "24/25":
            raise ValueError(f"A10 still failed for {name}")
    print(changed[0]["policies"])
    print(result["counts"]["definite"])


if __name__ == "__main__":
    main()
