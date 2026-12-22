"""ADR 0068. Give direct measurement permission in an isolated evaluator only."""

import argparse
from collections import Counter
from dataclasses import replace, asdict
import json

import torch

from gap_trial import supplied
from label_checks import paired_chat, prepare
from label_trial import CASES, OUTPUT as PRIOR, ROOT, digest_lf, factory, offline, persist, systems
from owned import NoteReading, Reading, _addressed
from quantity_target import Panel, Refine
from scope_reader import LABELS, ROLES, SEEDS, encode

OUTPUT = ROOT/"label_addresses.json"
LINKS = ("name", "unit", "number", "owner")
SOURCES = ("confident", "raw", "supplied")


def pointers(net, turn):
    tensors = [torch.tensor([x]) for x in encode(turn, net.vocab)]
    logits, links = net(*tensors)
    if (logits.shape != (1, len(LABELS)) or links.shape != (1, len(tensors[0][0]), len(ROLES))
            or not torch.isfinite(logits).all() or not torch.isfinite(links).all()):
        raise ValueError("Malformed owner outputs")
    intents, addresses = logits[0].softmax(0), links[0].softmax(0)
    prob, label = intents.max(0)
    confidence, pos = addresses.max(0)
    indices = tuple(pos[ROLES.index(k)].item() for k in LINKS)
    passes = tuple(confidence[ROLES.index(k)].item() >= .60 for k in LINKS)
    return dict(positions=indices, passes=passes, intent=LABELS[label.item()], certain=bool(prob >= .80),
                intent_probabilities=intents.tolist(),
                address_probabilities={k: addresses[:len(turn.tokens), i].tolist()
                                       for i, k in enumerate(ROLES)})


def consensus(items):
    values = tuple(items)
    winner, n = Counter(values).most_common(1)[0]
    return winner if n*2 > len(values) else None


def proposal(indices):
    if indices is None:
        return None
    return Reading("assert", "individual", "direct", *indices)


def audit(owner, turns, tasks):
    counts, records, lookup = Counter(), {}, {}
    for key, family in turns.items():
        for j, turn in enumerate(family):
            f = tasks[key][0][j]
            if turn in lookup:
                raise ValueError("Expected separate interventions")
            reference = supplied(replace(f, act="assert"))
            expected = tuple(getattr(reference, k) for k in LINKS)
            vote = owner.classify(turn)
            direct = type(vote) is Reading and vote.scope == "individual" and vote.source == "direct"
            counts["direct"] += direct
            counts["valid_direct"] += direct and bool(_addressed(turn, vote, f.text))
            counts["decline"] += vote is None
            counts["other"] += vote == "other"
            heads = {str(seed): pointers(net, turn) for seed, net in zip(SEEDS, owner.models, strict=True)}
            for seed, h in heads.items():
                for i, name in enumerate(LINKS):
                    right = h["positions"][i] == expected[i]
                    counts[seed+"_"+name] += right
                    counts[seed+"_confident_"+name] += right and h["passes"][i]
                counts[seed+"_all"] += h["positions"] == expected
                counts[seed+"_confident_all"] += h["positions"] == expected and all(h["passes"])
                counts[seed+"_direct"] += bool(h["certain"] and h["intent"]
                                               and h["intent"][1:] == ("individual", "direct"))
            proposals = {}
            for source in ("confident", "raw"):
                for i, name in enumerate(LINKS):
                    pos = consensus(h["positions"][i] if source == "raw" or h["passes"][i] else None
                                    for h in heads.values())
                    counts[source+"_"+name] += pos == expected[i]
                indices = consensus(h["positions"] if source == "raw" or all(h["passes"]) else None
                                    for h in heads.values())
                candidate = proposal(indices)
                valid = bool(_addressed(turn, candidate, f.text))
                counts[source+"_majority"] += indices is not None
                counts[source+"_exact"] += indices == expected
                counts[source+"_valid"] += valid
                counts[source+"_validated_exact"] += valid and indices == expected
                proposals[source] = candidate if valid else None
            # Hold act and source constant in every arm. None of these four
            # positions encodes whether the amount is a count or capacity.
            proposals["supplied"] = reference
            lookup[turn] = proposals, f.act
            records[f"{key}/{j}"] = dict(expected=expected, heads=heads, direct=direct,
                                          original=asdict(vote) if isinstance(vote, Reading) else vote,
                                          proposals={k: asdict(p) if p else None for k, p in proposals.items()})
    return dict(counts=dict(counts), rows=records), lookup


def direct(candidate, label):
    if candidate is None:
        return None
    if label == "capacity":
        return candidate
    if label == "contents":
        return NoteReading(**dict(vars(candidate), act="contents"))


class Intervention:
    """Evaluation fixture keyed by the exact request. Never registered for normal use."""

    def __init__(self, fallback, positions, source, target):
        self.fallback, self.positions, self.source, self.target = fallback, positions, source, target

    def classify(self, turn):
        if turn not in self.positions:
            return self.fallback.classify(turn)
        candidate = self.positions[turn][self.source]
        return direct(candidate, self.target.classify(turn))


class Ideal:
    def __init__(self, labels):
        self.labels = labels

    def classify(self, turn):
        return {"assert": "capacity", "contents": "contents"}[self.labels[turn]]


def run():
    previous = json.loads(PRIOR.read_bytes())
    if digest_lf(CASES) != previous["cases"]:
        raise ValueError("Changed cases")
    tasks, turns, _ = prepare(json.loads(CASES.read_bytes()), True)
    with systems() as (hashes, training, create, combined, probe, nets, *_):
        if hashes != previous["hashes"] or training != previous["training"]:
            raise ValueError("Changed inputs")
        owner = combined["owners"].owner
        evidence, lookup = audit(owner, turns, tasks)
        print(evidence["counts"], flush=True)
        positions = {t: pair[0] for t, pair in lookup.items()}
        labels = {t: pair[1] for t, pair in lookup.items()}
        scores = {}
        for arm in ("repeat", "both", "ideal"):
            if arm == "ideal":
                classifier = Ideal(labels)
            else:
                classifier = Panel(nets[arm])
                actual = {k: [classifier.classify(t) for t in family] for k, family in turns.items()}
                if actual != previous["raw"][arm]["rows"]["panel"]:
                    raise AssertionError("Label predictions changed")
                if json.loads(json.dumps(paired_chat(create[arm], tasks))) != previous["scores"][arm]:
                    raise AssertionError("Original responses changed")
            fallback = owner if arm == "ideal" else Refine(owner, classifier)
            for source in SOURCES if arm != "ideal" else ("supplied",):
                binding = Intervention(fallback, positions, source, classifier)
                make = factory(dict(combined, owners=binding), probe)
                result = scores[arm+"/"+source] = paired_chat(make, tasks)
                print(arm, source, *(result["counts"][k] for k in (
                    "assert_complete", "contents_complete", "quartets", "unsafe", "wrong_answer",
                    "unsupported_speaker", "other_effect")), flush=True)
    return dict(previous=digest_lf(PRIOR), evidence=evidence, scores=scores)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = p.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(), OUTPUT, args.write)


if __name__ == "__main__":
    main()
