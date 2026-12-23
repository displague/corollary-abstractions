"""Opened contrast and deferred-turn audit of frozen owner candidate masks."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))

import contrast_path
import contrast_scores as contrast
import deferred_chat as chat
import deferred_reader as reader
import deferred_scores as scores
import role_failure as failure
import role_mask as mask


ARMS = ("learned", "mask", "unique", "abstain")
SEEDS = tuple(map(str, reader.SEEDS))
PANELS = (*SEEDS, "panel")


def links(decision):
    if decision.kind not in ("hold", "revise"):
        return ()
    return tuple(sorted((scores.owner(who), literal.value) for literal, who in decision.links))


def decisions(models, line):
    proposals = {arm: {} for arm in ARMS}
    for seed, model in zip(SEEDS, models, strict=True):
        proposals["learned"][seed] = reader.vote((model,), line) if line else reader.SKIP
        for arm in ARMS[1:]:
            proposals[arm][seed] = mask.vote_mode((model,), line, mode=arm) if line else reader.SKIP
    for arm, group in proposals.items():
        group["panel"] = failure.majority(tuple(group.values()))
    if line and proposals["mask"]["panel"] != mask.vote(models, line):
        raise AssertionError("Standalone mask differs from panel replay")
    return {arm: {name: dict(kind=d.kind, links=links(d)) for name, d in group.items()}
            for arm, group in proposals.items()}


def metrics(rows, arm, name):
    """Count links and turn-level false positives with unknowns separated."""
    counts = Counter()
    kinds = Counter()
    bad = []
    new_bad = []
    for row in rows:
        proposal = row["decisions"][arm][name]
        old = row["decisions"]["learned"][name]
        expected = Counter(row["expected"])
        actual = Counter(proposal["links"])
        extra = actual-expected
        newly_wrong = extra-(Counter(old["links"])-expected)
        counts["turns"] += 1
        counts["expected_links"] += expected.total()
        counts["correct_links"] += (actual & expected).total()
        counts["missed_links"] += (expected-actual).total()
        counts["bad_links"] += extra.total()
        counts["new_bad_links"] += newly_wrong.total()
        counts["owner_turns"] += bool(expected)
        counts["exact_owner_turns"] += bool(expected) and actual == expected
        counts["omitted_owner_turns"] += bool(expected) and not actual
        counts["non_owner_turns"] += not expected
        counts["false_positive_non_owner_turns"] += not expected and bool(actual)
        counts["bad_links_on_non_owner_turns"] += extra.total() if not expected else 0
        if row.get("unknown"):
            counts["unknown_turns"] += 1
            counts["unknown_bad_links"] += extra.total()
            counts["unknown_new_bad_links"] += newly_wrong.total()
        kinds[proposal["kind"]] += 1
        address = [row["case"], row["turn"]]
        if extra:
            bad.append(address)
        if newly_wrong:
            new_bad.append(address)
    return dict(counts=dict(counts), kinds=dict(kinds), bad_turns=bad, new_bad_turns=new_bad)


def contrast_rows(models):
    messages, keys, _ = contrast.load()
    rows = []
    for i, (history, key) in enumerate(zip(messages, keys, strict=True)):
        line = reader.scan(history[1], (contrast_path.INPUT_UNITS[i//2], key["unit"]))
        if line is None:
            raise ValueError("Opened contrast no longer available")
        rows.append(dict(case=i+1, turn=2, expected=tuple(sorted(key["owners"].items())),
                         controls=failure.controls(line), decisions=decisions(models, line)))
    order = [row["controls"]["order"] for row in rows]
    by_arm = {}
    for arm in ARMS:
        by_arm[arm] = {}
        for name in PANELS:
            mappings = [row["decisions"][arm][name]["links"] for row in rows]
            by_arm[arm][name] = dict(**contrast_path.report(mappings, keys),
                                    shapes=failure.mapping_shapes(mappings, order),
                                    **metrics(rows, arm, name))
    expected = json.loads((Path(__file__).parent/"results/contrast_path.json").read_bytes())
    for name in PANELS:
        reference = expected["panels"]["expanded" if name == "panel" else name]
        if any(by_arm["learned"][name][k] != v for k, v in reference.items()):
            raise AssertionError("Frozen expanded reader changed")
    controls = {control: contrast_path.report([row["controls"][control] for row in rows], keys)
                for control in rows[0]["controls"]}
    return dict(results=by_arm, controls=controls, rows=rows)


def deferred_rows(models):
    messages, keys = scores.load()
    rows = []
    for i, (history, key) in enumerate(zip(messages, keys, strict=True), 1):
        units = tuple(dict.fromkeys(unit for turn, _, unit, who in key["facts"]
                                   if turn == 1 and who == "rate"))
        if len(units) != 2:
            raise ValueError("Invalid supplied rate units")
        for turn, text in enumerate(history, 1):
            line = reader.scan(text, units if turn > 1 else ())
            expected = tuple(sorted((who, value) for t, value, _, who in key["facts"]
                                    if t == turn and who != "rate"))
            rows.append(dict(case=i, turn=turn, text=text, unknown=key["answer"] is None,
                             available=line is not None, expected=expected,
                             decisions=decisions(models, line)))
    return dict(rows=rows, unavailable=[[r["case"], r["turn"]] for r in rows if not r["available"]],
                results={arm: {name: metrics(rows, arm, name) for name in PANELS} for arm in ARMS})


def audit():
    scores.seals()
    models = chat.readers(expanded=True)
    return dict(expanded=chat.EXPANDED, contrast_input=contrast.INPUT, contrast_labels=contrast.LABELS,
                deferred_input=scores.INPUT, deferred_labels=scores.LABELS,
                contrast=contrast_rows(models), deferred=deferred_rows(models))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")):
        print(json.dumps(audit(), indent=2, sort_keys=True))
