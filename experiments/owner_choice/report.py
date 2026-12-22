"""Fixed-denominator summaries for the blinded clarification study."""

from collections import Counter, defaultdict
from math import ceil
from statistics import median

from .records import digest


def timing(rows):
    ns = [r["ns"] for r in rows if r["ns"] is not None]
    if not ns:
        return dict(requests=0)
    warm = sorted(ns[1:])
    return dict(requests=len(ns), first_ms=round(ns[0]/1e6, 4),
                median_ms=round(median(warm)/1e6, 4) if warm else None,
                p95_ms=round(warm[ceil(.95*len(warm))-1]/1e6, 4) if warm else None,
                seconds=round(sum(ns)/1e9, 5))


def breakdown(rows):
    return {**{status: sum(r["status"] == status for r in rows)
               for status in ("correct", "wrong", "abstained", "blocked")},
            "nonempty": sum(r["value"] is not None for r in rows),
            "wrong_numbers": sum(type(r["value"]) is int and r["status"] == "wrong" for r in rows),
            "unnecessary_asks": sum(r["value"] == "ask" and r["target"] != "ask" for r in rows),
            "refused": sum(r["value"] == "refuse" for r in rows),
            "total": len(rows)}


def groups(rows, predicate, size):
    result = defaultdict(list)
    for r in rows:
        result[predicate(r)].append(r)
    if len(result) != size:
        raise ValueError("Incomplete group")
    return result


def details(rows, proof):
    def hit(r):
        return r["mismatch"] is None if proof else r["status"] == "correct"

    def won(rs):
        return all(hit(r) for r in rs)

    blocks = {}
    pairs = []
    passed = True
    for b, subset in sorted(groups(rows, lambda r: r["block"], 3).items()):
        explicit = [r for r in subset if r["role"] == "explicit"]
        regular = [r for r in subset if r["role"] != "explicit"]
        questions = {}
        for q in range(2):
            scenes = []
            for state in range(3):
                selected = [r for r in regular if (r["q"], r["state"]) == (q, state)]
                cases = groups(selected, lambda r: r["scene"], 5)
                if any(len(group) != (6 if state == 1 else 2) for group in cases.values()):
                    raise ValueError("A scene requires both orders and both branches")
                scenes.append(sum(won(group) for group in cases.values()))
            names = groups([r for r in explicit if r["q"] == q], lambda r: (r["scene"], r["owner"]), 10)
            if any(len(rs) != 2 for rs in names.values()):
                raise ValueError("Both explicit orders required")
            count = sum(won(rs) for rs in names.values())
            passed &= min(scenes) >= 4 and count >= 9
            questions[q] = dict(equal=scenes[0], different=scenes[1], missing=scenes[2],
                                explicit=count)
        paired = groups(regular, lambda r: (r["scene"], r["p"]), 15)
        results = [won(group) for _, group in sorted(paired.items())]
        blocks[b] = dict(correct=sum(map(hit, subset)), pairs=sum(results), items=questions)
        pairs.extend(results)
    return dict(blocks=blocks, pairs=sum(pairs), pair_bits="".join(str(int(p)) for p in pairs),
                correct=sum(map(hit, rows)), passes_cells=passed)


def summarize(rows, trace, bound, is_reference):
    probes = [r for r in rows if r["role"] == "probe"]
    original, changed = ([r for r in rows if r["idx"][1] == rev and r["role"] != "probe"]
                         for rev in (0, 1))
    if (len(original), len(changed), len(probes)) != (420, 420, 90):
        raise ValueError("Unknown denominators")
    actions = details(original, False)
    times = timing(original)
    if actions["pairs"]:
        times["seconds_per_pair"] = round(times["seconds"]/actions["pairs"], 5)
    base = {(r["idx"][0], *r["idx"][2:]): r for r in original}
    comparisons = [(base[r["idx"][0], *r["idx"][2:]], r) for r in changed]
    consistent = sum(a["value"] == b["value"] and a["value"] is not None for a, b in comparisons)
    stable = sum(a["status"] == b["status"] == "correct" for a, b in comparisons)
    roles = groups(original, lambda r: r["role"], 3)
    result = dict(trace=trace, total=breakdown(original),
                  roles={k: breakdown(v) for k, v in roles.items()},
                  actions=actions, original_time=times, changed_time=timing(changed),
                  probes_time=timing(probes), probes=breakdown(probes), changed=breakdown(changed),
                  both_correct=stable, same_nonempty=consistent, blind_pair_bound=bound,
                  wins="".join({"correct": "+", "wrong": "x", "abstained": "-", "blocked": "!"}
                               [r["status"]] for r in original),
                  outcomes_digest=digest([[r["idx"], r["value"], r["status"], r["mismatch"]]
                                          for r in rows]))
    if not is_reference:
        proofs = details(original, True)
        verified = sum(r["mismatch"] is None for r in probes)
        unchanged = sum(a["mismatch"] is None and b["mismatch"] is None for a, b in comparisons)
        proofs.update(probes=verified, both_correct=unchanged,
                      changed=sum(r["mismatch"] is None for r in changed),
                      errors=Counter(r["mismatch"] for r in original if r["mismatch"]),
                      accepted=(proofs["passes_cells"] and proofs["pairs"] > bound
                                and verified == 90 and consistent == 420))
        result["proofs"] = proofs
    return result
