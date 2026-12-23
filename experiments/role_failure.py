"""Replay action and owner decoding on the opened ADR 0157 contrast."""
from collections import Counter
from itertools import permutations
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))

import contrast_path as prior
import contrast_scores as contrast
import deferred_chat as chat
import deferred_reader as reader
import deferred_scores as scores


ARMS = ("learned", "force_hold", "supply_owner_tags")


def mapping(decision):
    if decision.kind != "hold":
        return ()
    return tuple(sorted((scores.owner(owner), n.value) for n, owner in decision.links))


def majority(decisions):
    choice, count = Counter(decisions).most_common(1)[0]
    return choice if count*2 > len(decisions) else reader.SKIP


@torch.inference_mode()
def proposals(model, line, key):
    action_scores, tag_scores = model(torch.tensor([reader.encode(line, model.vocab)]))
    a, t = action_scores[0], tag_scores[0, :len(line.tokens)]
    if not torch.isfinite(a).all() or not torch.isfinite(t).all():
        raise ValueError("Non-finite pointer scores")
    action_tie = (a == a.max()).sum().item() != 1
    tag_ties = tuple(i for i, count in enumerate((t == t.amax(1, True)).sum(1).tolist())
                     if count != 1)
    action = None if action_tie else reader.ACTIONS[a.argmax().item()]
    tags = tuple(reader.TAGS[i] for i in t.argmax(-1).tolist())
    numeric_tags = tuple(tags[n.index] for n in line.numbers)
    report = dict(action=action, tag_ties=tag_ties, numeric_tags=numeric_tags)

    def decode(kind, labels):
        constrained = reader.constrain(line, kind, t, labels)
        return reader.decode(line, kind, constrained) if constrained else reader.SKIP

    # The frozen vote guard is shared by both the learned and forced-action
    # arms. The latter bypasses the action uniqueness check only.
    learned = reader.SKIP if action_tie or tag_ties else decode(action, tags)
    forced = reader.SKIP if tag_ties else decode("hold", tags)
    # Keep all learned nonnumeric tags (and their tie checks). Replace only
    # each literal's owner tag with its independently supplied label.
    oracle = list(tags)
    names_by_value = {v: name for name, v in key["owners"].items()}
    for n in line.numbers:
        oracle[n.index] = reader.SLOTS[line.names.index(names_by_value[n.value])]
    literal_positions = {n.index for n in line.numbers}
    supplied = reader.SKIP if action_tie or set(tag_ties)-literal_positions else decode(action, tuple(oracle))

    if tag_ties:
        invalid = "tag_tie"
    elif any(tag not in ("other", "term") and line.owner(tag) is None for tag in numeric_tags):
        invalid = "unbound_numeric_tag"
    elif "term" in numeric_tags:
        invalid = "term_in_hold"
    elif all(tag == "other" for tag in numeric_tags):
        invalid = "no_link"
    elif forced.kind == "hold":
        invalid = None
    else:
        raise AssertionError("Unclassified invalid hold")
    report["invalid_hold_reason"] = invalid
    decisions = dict(zip(ARMS, (learned, forced, supplied), strict=True))
    if learned != reader.vote((model,), line):
        raise AssertionError("Replay differs from frozen reader")
    return report, decisions


def omission(reports, decisions):
    """Attribute a missing panel hold to its earliest sufficient obstruction."""
    if majority(decisions).kind == "hold":
        return None
    if sum(row["action"] == "hold" for row in reports)*2 <= len(reports):
        return "insufficient_hold_actions"
    if sum(decision.kind == "hold" for decision in decisions)*2 <= len(reports):
        return "invalid_hold_tags"
    return "role_disagreement"


def controls(line):
    values = tuple(n.value for n in line.numbers)
    distances = [{name: min(abs(n.index-i) for i, token in enumerate(line.tokens)
                            if token == slot)
                  for name, slot in zip(line.names, reader.SLOTS)} for n in line.numbers]

    def link(names):
        return tuple(sorted((name, value) for name, value in zip(names, values, strict=True)
                            if name is not None))

    def unique_min(rows):
        best = min(value for _, value in rows)
        winners = [item for item, value in rows if value == best]
        return winners[0] if len(winners) == 1 else None

    nearest = tuple(unique_min(list(d.items())) for d in distances)
    joint = unique_min([(names, sum(d[name] for d, name in zip(distances, names, strict=True)))
                        for names in permutations(line.names)])
    return dict(order=link(line.names), nearest=link(nearest), bijective_nearest=link(joint) if joint else ())


def affinity(items, other):
    """Compare only where both controls emit different mappings."""
    counts = Counter()
    for item, order, proximity in zip(items, other["order"], other["proximity"], strict=True):
        if not order or not proximity or order == proximity:
            continue
        counts["eligible"] += 1
        counts["order" if item == order else "proximity" if item == proximity else
               "different" if item else "omitted"] += 1
    return dict(counts)


def mapping_shapes(items, orders):
    """Separate missing links, duplicate owners and genuine owner reversals."""
    counts = Counter()
    for links, order in zip(items, orders, strict=True):
        names = {name for name, _ in links}
        expected = {name for name, _ in order}
        if not links:
            shape = "omitted"
        elif len(links) < 2:
            shape = "partial"
        elif names-expected:
            shape = "nonparticipant"
        elif len(names) != 2:
            shape = "duplicate_owner"
        elif links == order:
            shape = "mention_order"
        else:
            shape = "reversed_order"
        counts[shape] += 1
    return dict(counts)


def audit():
    scores.seals()
    messages, keys, _ = contrast.load()
    models = chat.readers(expanded=True)
    seeds = tuple(map(str, reader.SEEDS))
    rows = []
    items = {arm: {name: [] for name in (*seeds, "panel")} for arm in ARMS}
    baselines = {name: [] for name in ("order", "nearest", "bijective_nearest", "supplied")}
    for i, (history, key) in enumerate(zip(messages, keys, strict=True)):
        line = reader.scan(history[1], (prior.INPUT_UNITS[i//2], key["unit"]))
        if line is None or len(line.names) != 2 or len(line.numbers) != 2:
            raise ValueError("Contrast no longer supplies two names and two quantities")
        if set(line.names) != set(key["owners"]) or {n.value for n in line.numbers} != set(key["owners"].values()):
            raise ValueError("Supplied names or quantities differ from the scan")
        observed = controls(line)
        observed["supplied"] = tuple(sorted(key["owners"].items()))
        for name, links in observed.items():
            baselines[name].append(links)
        reports, decisions = zip(*(proposals(model, line, key) for model in models), strict=True)
        stage = omission(reports, [d["learned"] for d in decisions])
        row = dict(case=i+1, text=history[1], expected=observed["supplied"],
                   controls=observed, omission=stage, seeds={}, panel={})
        for seed, report, chosen in zip(seeds, reports, decisions, strict=True):
            row["seeds"][seed] = dict(**report, omission=omission([report], [chosen["learned"]]),
                                      decoded={arm: d.kind for arm, d in chosen.items()},
                                      mappings={arm: mapping(d) for arm, d in chosen.items()})
        for arm in ARMS:
            choices = [d[arm] for d in decisions]
            winner = majority(choices)
            if arm == "learned" and winner != reader.vote(models, line):
                raise AssertionError("Panel replay differs from frozen reader")
            for seed, decision in zip(seeds, choices, strict=True):
                items[arm][seed].append(mapping(decision))
            items[arm]["panel"].append(mapping(winner))
            row["panel"][arm] = dict(kind=winner.kind, mapping=mapping(winner))
        rows.append(row)

    def grade(links):
        return prior.report(links, keys)

    results = {arm: {name: grade(links) for name, links in group.items()}
               for arm, group in items.items()}
    control_results = {name: grade(links) for name, links in baselines.items()}
    expected = json.loads((Path(__file__).parent/"results/contrast_path.json").read_bytes())
    for name, result in results["learned"].items():
        if result != expected["panels"]["expanded" if name == "panel" else name]:
            raise AssertionError("Ordinary readout differs from ADR 0157")
    if control_results["order"] != expected["panels"]["order"]:
        raise AssertionError("Order control differs from ADR 0157")
    by_stage = {stage: [r["case"] for r in rows if r["omission"] == stage]
                for stage in ("insufficient_hold_actions", "invalid_hold_tags", "role_disagreement")}
    if sum(map(len, by_stage.values())) != results["learned"]["panel"]["omitted"]:
        raise AssertionError("Incomplete omission classification")
    return dict(questions=contrast.INPUT, labels=contrast.LABELS, expanded=chat.EXPANDED,
                rows=rows, omission_cases=by_stage, results=results, controls=control_results,
                mapping_shapes={arm: {name: mapping_shapes(links, baselines["order"])
                                      for name, links in group.items()} for arm, group in items.items()},
                seed_actions={seed: dict(Counter(row["seeds"][seed]["action"] or "tie" for row in rows))
                              for seed in seeds},
                seed_omissions={seed: {stage: [row["case"] for row in rows if row["seeds"][seed]["omission"] == stage]
                    for stage in ("insufficient_hold_actions", "invalid_hold_tags")} for seed in seeds},
                invalid_hold_tags={seed: dict(Counter(row["seeds"][seed]["invalid_hold_reason"] or "valid"
                                                      for row in rows if row["seeds"][seed]["action"] == "hold"))
                                   for seed in seeds},
                affinity={arm: {name: {proximity: affinity(links, dict(order=baselines["order"],
                                                                       proximity=baselines[proximity]))
                                        for proximity in ("nearest", "bijective_nearest")}
                                for name, links in group.items()} for arm, group in items.items()})


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")):
        print(json.dumps(audit(), indent=2, sort_keys=True))
