"""ADR 0162 supplied-unit assignment audit; no chat, training or benchmark fitting."""
from collections import Counter, defaultdict
from dataclasses import replace
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))

import torch

import assignment_fit as fit
import assignment_reader as assignment
import contrast_path
import contrast_scores
import deferred_chat as chat
import deferred_reader as dr
import role_mask
import role_mask_audit


def report(items, keys):
    """The first twelve pairs are affirmative; every later history has no warranted links."""
    codes = []
    correct_links = wrong_links = missed_links = 0
    unknown_bad_links = 0
    for actual, key in zip(items, keys, strict=True):
        expected = Counter(key["owners"].items())
        actual = Counter(actual)
        correct_links += (actual & expected).total()
        wrong_links += (actual - expected).total()
        missed_links += (expected - actual).total()
        if not expected:
            codes.append("!" if actual else ".")
            unknown_bad_links += actual.total()
        elif not actual:
            codes.append("u")
        elif actual == expected:
            codes.append("c")
        elif actual.total() < 2:
            codes.append("p")
        else:
            codes.append("w")
    verdicts = "".join(codes)
    return dict(codes=verdicts, exact=verdicts.count("c"), wrong=verdicts.count("w"),
                partial=verdicts.count("p"), omitted=verdicts.count("u"),
                complete=sum(verdicts[i:i+2] == "cc" for i in range(0, 24, 2)),
                same_pairs=[i//2+1 for i in range(0, 24, 2) if items[i] == items[i+1]],
                unknown=len(keys)-24, false_offers=verdicts.count("!"), withheld=verdicts.count("."),
                false_offer_rows=[i+1 for i, c in enumerate(verdicts) if c == "!"],
                correct_links=correct_links, wrong_links=wrong_links, missed_links=missed_links,
                unknown_bad_links=unknown_bad_links, links=items)


def validate(lines, keys, units):
    if len(lines) < 24 or len(lines) != len(keys) or len(lines) != len(units):
        raise ValueError("Expected at least twelve matched pairs with supplied units")
    for i, (history, key, source) in enumerate(zip(lines, keys, units, strict=True)):
        owners = key["owners"]
        if len(history) < 2 or not source or not key["unit"]:
            raise ValueError(f"Missing statement or unit in history {i+1}")
        if len(owners) != (2 if i < 24 else 0):
            raise ValueError(f"Incorrect affirmative/unknown partition at history {i+1}")
        if any(name != name.casefold() or type(value) is not int
               for name, value in owners.items()):
            raise ValueError(f"Invalid ownership key at history {i+1}")
        if i < 24 and i % 2:
            prior = keys[i-1]["owners"]
            if (set(owners) != set(prior) or sorted(owners.values()) != sorted(prior.values())
                    or any(owners[k] == prior[k] for k in owners)
                    or key["unit"] != keys[i-1]["unit"] or source != units[i-1]):
                raise ValueError(f"Unmatched reversal pair at history {i+1}")


def controls(line):
    """Order pairs mentions in sequence; nearest independently assigns a unique closest name."""
    if not line or not line.names:
        return dict(order=(), nearest=())
    order = tuple(sorted((name, value.value) for name, value in zip(line.names, line.numbers)))
    nearest = []
    for n in line.numbers:
        distances = {
            name: min(abs(n.index-i) for i, token in enumerate(line.tokens) if token == slot)
            for name, slot in zip(line.names, dr.SLOTS)
        }
        best = min(distances.values())
        matches = [name for name, distance in distances.items() if distance == best]
        if len(matches) == 1:
            nearest.append((matches[0], n.value))
    return dict(order=order, nearest=tuple(sorted(nearest)))


def shortcut(line, prepositions=("to", "for", "upon")):
    """Post-hoc writer control. Never imported by a runtime component."""
    if not line or len(line.names) != 2 or len(line.numbers) != 2:
        return ()
    second = line.tokens.index(dr.SLOTS[1])
    if second < line.numbers[0].index:
        return ()
    amounts = [n.value for n in line.numbers]
    if line.words[second-1] in prepositions:
        amounts.reverse()
    return tuple(sorted(zip(line.names, amounts, strict=True)))


def encoded_key(rows):
    return tuple(tuple(row) for row in rows)


def preserve_unknowns(features, vocab, *, anonymous):
    """Information audit only. No added IDs are passed to the frozen network."""
    slots = {}
    def name(word):
        if word in vocab:
            return vocab[word]
        if anonymous:
            return slots.setdefault(word, -len(slots)-1)
        return word
    return tuple(tuple(name(w) for w in row) for row in features) if features else None


def target(line, key):
    """Express labels in the same anonymous slot coordinates as training."""
    expected = key["owners"]
    if not expected:
        return (2, 2)
    if set(expected) != set(line.names):
        return None
    labels = {expected[name]: i for i, name in enumerate(line.names)}
    if set(labels) != {n.value for n in line.numbers}:
        return None
    return tuple(labels[n.value] for n in line.numbers)


def overlap(training_x, training_labels, encodings, targets):
    seen = {encoded_key(row): (i+1, tuple(label))
            for i, (row, label) in enumerate(zip(training_x, training_labels, strict=True))}
    groups = defaultdict(list)
    matches = []
    for i, (encoded, label) in enumerate(zip(encodings, targets, strict=True), 1):
        if encoded is None:
            continue
        groups[encoded].append((i, label))
        if encoded in seen:
            j, gold = seen[encoded]
            matches.append(dict(history=i, lesson=j, same_label=None if label is None else label == gold))
    duplicates = [group for group in groups.values() if len(group) > 1]
    conflicts = [[i for i, _ in group] for group in duplicates
                 if len({label for _, label in group if label is not None}) > 1]
    return dict(rows=matches, count=len(matches),
                conflicting=sum(m["same_label"] is False for m in matches),
                duplicate_groups=[[i for i, _ in group] for group in duplicates],
                conflicting_groups=conflicts)


def pair_collisions(encodings):
    return [i//2+1 for i in range(0, 24, 2)
            if encodings[i] is not None and encodings[i] == encodings[i+1]]


def linked_literals(line, source):
    """Diagnostic only. Retain original spans, but expose only numbers preceding a supplied unit."""
    numbers = tuple(n for n in line.numbers if line.words[n.index+1:n.index+2] == (source,))
    active = {n.index for n in numbers}
    tokens = tuple("<word>" if t == "<num>" and i not in active else t
                   for i, t in enumerate(line.tokens))
    return replace(line, numbers=numbers, tokens=tokens)


@torch.inference_mode()
def evaluate(lines, keys, units, *, linked=False):
    """Load sealed fits and score one history per supplied source unit; return JSON-ready measurements."""
    validate(lines, keys, units)
    root = fit.HERE/"results"
    record = json.loads((root/"assignment_fit.json").read_bytes())
    vocab, training_x, training_labels, receipt = fit.material()
    if fit.common.digest(vocab) != record["vocab"] or receipt != record["training"]:
        raise ValueError("Training material differs from fitting receipt")
    scorers = fit.load(root/"assignments", record)
    readers = chat.readers(expanded=True)
    panel = assignment.Panel(scorers)
    seeds = tuple(str(seed) for seed in dr.SEEDS)
    arms = ("assignment", "frozen", "mask", "unique")
    outputs = {arm: {name: [] for name in (*seeds, "panel")} for arm in arms}
    outputs.update({name: [] for name in ("order", "nearest", "action_conditioned",
                                           "posthoc", "posthoc_short")})
    unavailable, assignment_unavailable = [], []
    encodings, frozen_encodings, targets = [], [], []
    local, spelled = [], []
    for i, (history, key, source) in enumerate(zip(lines, keys, units, strict=True), 1):
        line = dr.scan(history[1], (source.casefold(), key["unit"].casefold()))
        if linked and line:
            line = linked_literals(line, source.casefold())
        if line is None:
            unavailable.append(i)
        features = assignment.features(line) if line else ()
        local.append(preserve_unknowns(features, vocab, anonymous=True))
        spelled.append(preserve_unknowns(features, vocab, anonymous=False))
        if not features:
            assignment_unavailable.append(i)
        encoded = assignment.encode(features, vocab) if features else None
        encodings.append(encoded_key(encoded) if encoded is not None else None)
        frozen_encodings.append(tuple(dr.encode(line, readers[0].vocab)) if line else None)
        targets.append(target(line, key) if features else None)
        for name, links in controls(line).items():
            outputs[name].append(links)
        outputs["posthoc"].append(shortcut(line))
        outputs["posthoc_short"].append(shortcut(line, ("to", "for")))
        votes = {arm: [] for arm in arms}
        for model, scorer in zip(readers, scorers, strict=True):
            votes["frozen"].append(dr.vote((model,), line) if line else dr.SKIP)
            votes["mask"].append(role_mask.vote((model,), line) if line else dr.SKIP)
            votes["unique"].append(role_mask.vote_mode((model,), line, mode="unique") if line else dr.SKIP)
            votes["assignment"].append(assignment.decision(line, scorer(torch.tensor([encoded]))[0])
                                       if features else dr.SKIP)
        for arm, decisions in votes.items():
            for name, decision in zip(seeds, decisions, strict=True):
                outputs[arm][name].append(role_mask_audit.links(decision))
            outputs[arm]["panel"].append(role_mask_audit.links(assignment.majority(decisions)))
        outputs["action_conditioned"].append(role_mask_audit.links(panel(readers, line)) if line else ())
    panels = {name: ({member: report(rows, keys) for member, rows in group.items()}
                     if isinstance(group, dict) else report(group, keys))
              for name, group in outputs.items()}
    return dict(panels=panels, unavailable=unavailable, assignment_unavailable=assignment_unavailable,
                collisions=pair_collisions(encodings), frozen_collisions=pair_collisions(frozen_encodings),
                anonymous_collisions=pair_collisions(local), spelling_collisions=pair_collisions(spelled),
                training_overlap=overlap(training_x.tolist(), training_labels.tolist(), encodings, targets),
                target_unavailable=[i+1 for i, label in enumerate(targets[:24]) if label is None],
                affirmative=24, pairs=12, unknown=len(keys)-24, expanded=chat.EXPANDED,
                assignment_fit=fit.common.digest(record))


def opened():
    """Re-run only the already opened ADR 0157 contrasts."""
    lines, keys, _ = contrast_scores.load()
    units = [source for source in contrast_path.INPUT_UNITS for _ in range(2)]
    return dict(input=contrast_scores.INPUT, labels=contrast_scores.LABELS,
                **evaluate(lines, keys, units))


def study():
    import assignment_scores as scores
    import balanced_scores as triples
    messages, keys, _ = scores.load()
    units = [key["source"] for key in keys]
    rows, labels, _ = triples.load()
    indices = triples.order(rows, labels)
    ordered = triples.reorder(labels, indices)
    args = (triples.reorder(rows, indices), ordered, [k["source"] for k in ordered])
    balanced = evaluate(*args)
    linked = evaluate(*args, linked=True)
    balanced.update(input=triples.INPUT, labels=triples.LABELS, original_rows=[i+1 for i in indices])
    linked.update(input=triples.INPUT, labels=triples.LABELS, original_rows=balanced["original_rows"])
    return dict(opened=opened(), fresh=dict(input=scores.INPUT, labels=scores.LABELS,
                                            **evaluate(messages, keys, units)),
                balanced=balanced, linked=linked)


if __name__ == "__main__":
    from unittest.mock import patch
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")):
        print(json.dumps(study(), sort_keys=True, indent=2))
