"""After opening, check training overlap and expose answer-only mistakes."""
from collections import Counter
from pathlib import Path
import json
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import portion_score as grade
from portion_score import chat, capture


def overlap(histories):
    fit = chat.fit
    vocab, lessons, source = fit.examples()
    report = json.loads((chat.ROOT/"portion_fit.json").read_bytes())
    if (source != report["training"] or fit.digest(vocab) != report["vocab"]
            or fit.data(vocab, lessons, "ordered")[1] != report["data"]["ordered"]):
        raise ValueError("Different training examples")
    known = {tuple(fit.encode(seq, vocab, "ordered")) for seq, _, _ in lessons}
    echoes = []
    for i, history in enumerate(histories, 1):
        for j, line in enumerate(history[1:], 2):
            seq = fit.tokens(line, "cookies", "eggs")
            if seq and tuple(fit.encode(seq, vocab, "ordered")) in known:
                echoes.append([i, j])
    return echoes


def failures(rows, histories, keys):
    """Split causes only on the final turn. Count overlapping storage failures separately."""
    final = Counter()
    have = Counter()
    for row, lines, key in zip(rows, histories, keys, strict=True):
        if key["kind"] != "share":
            continue
        turn = row["turns"][-1]
        shares = row["turns"][-2]["state"]["shares"]
        owner = key["owner"]
        action = turn["path"].get("portion", ["outside"])[0]
        stored = owner in shares and shares[owner]["amount"] == key["amount"]
        have["correct" if stored else "different" if owner in shares else "missing"] += 1
        if action != "ask_"+owner:
            final[action if action not in ("ask_user", "ask_assistant") else "other_owner"] += 1
        elif not stored:
            final["wrong_amount" if owner in shares else "absent"] += 1
        else:
            code = grade.result_for_row(row, key)
            final[grade.state(lines, row, key, code)] += 1
    return dict(storage=have, last=final)


BOTH = "4e7fdf690702a414c3c711abe6487867416f0b89a97d2c83f194da38595a19cd"


def ownership(rows, keys, gold):
    """Post-opening control. Check both owners even if only one was queried."""
    stats = Counter()
    for i, (row, key, pair) in enumerate(zip(rows, keys, gold, strict=True)):
        if len(pair) != 2 or any(v is not None and (type(v) is not int or v < 0) for v in pair):
            raise ValueError("Invalid independent assignment")
        if key["kind"] == "edit":
            continue
        owner = chat.PEOPLE.index(key["owner"])
        if key["amount"] != pair[owner]:
            raise ValueError(f"Different independent share at {i+1}")
        shares = row["turns"][-1]["state"]["shares"]
        observed = [shares.get(person, {}).get("amount") for person in chat.PEOPLE]
        if key["kind"] == "missing":
            stats["missing_both_right"] += observed == pair
            continue
        stats["complete"] += observed == pair
        correct = grade.result_for_row(row, key) == "+"
        stats["right_complete"] += correct and observed == pair
        stats["right_complete_intact"] += correct and observed == pair and grade.preserved(row, key)
        for wanted, stored in zip(pair, observed, strict=True):
            if stored is None:
                stats["lost" if wanted is not None else "empty"] += 1
            else:
                stats["right" if stored == wanted else "spurious" if wanted is None else "wrong"] += 1
    return stats


def run(directory):
    data = grade.load(directory)
    histories = capture.pinned(capture.HERE/"portion_blind.json", capture.INPUT)
    keys = grade.labels()
    echoes = overlap(histories)
    excluded = {i for i, _ in echoes}
    remain = [i for i in range(24) if i+1 not in excluded]
    results = grade.run(directory)["methods"]
    counts = {}
    for name, method in results.items():
        codes = method["reviewed"]["codes"]
        seen = Counter(codes[i] for i in remain)
        counts[name] = dict(right=seen["+"], wrong=seen["-"], unanswered=seen["?"])
    both = capture.pinned(capture.HERE/"portion_both.json", BOTH)
    return dict(overlap=echoes, denominator=len(remain), unseen=counts, both_sha256=BOTH,
                ownership={name: ownership(rows, keys, both)
                           for name, rows in data["portion_dialog"]["runs"]["blind"].items()},
                failures={name: failures(data["portion_dialog"]["runs"]["blind"][name], histories, keys)
                          for name in ("blind", "ordered")})


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, indent=2))
