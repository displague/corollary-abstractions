"""ADR 0056. Paired stress test of the frozen question reader, with no new fits."""

import argparse
from collections import Counter
import json
import re

import torch

from gap_trial import (CASES as EARLIER, HISTORY, MEANINGS, REPORTS, ROOT, SEEDS, Probe,
                       Provided, digest_lf, encode, factory, isolated, negatives, offline,
                       persist, position, readers, request, sessions, supplied, targets, total)
from report_vocabulary import Gap, unknown
from train_gap import dataset

CASES = ROOT/"adjacency_cases.json"
OUTPUT = ROOT/"name_adjacency.json"
DESIGN = {"original": (False, False), "lower": (False, True),
          "modified": (True, False), "both": (True, True)}


class Adjacent:
    """Offline blind control. No information about who speaks or what a word means."""
    def __init__(self, vocab):
        self.vocab = vocab

    def classify(self, turn):
        candidates = [i for i, word in enumerate(turn.tokens)
                      if i and turn.capitals[i-1] and not turn.capitals[i]
                      and word.endswith("s") and unknown(turn, i, self.vocab)]
        return Gap(candidates[0]) if len(candidates) == 1 else None


def variant(c, *, modified, lower):
    a, b = c["people"]
    turns = list(c["turns"])
    modifier = c["adverb"]
    if not modifier.isalpha() or not modifier.islower():
        raise ValueError("Expected one lowercase modifier")
    for j, speaker in ((2, b), (3, a), (8, b), (9, b)):
        text = turns[j]
        if modified:
            pattern = rf"\b{re.escape(speaker)}\b(?=\s)"
            text, n = re.subn(pattern, lambda m: m[0]+" "+modifier, text)
            if n != 1:
                raise ValueError(f"Expected one subject for turn {j}")
        turns[j] = text.lower() if lower else text
    return dict(c, turns=turns)


def audit(groups, vocab, training, modified):
    keys, counts = set(), Counter()
    for cases in groups.values():
        for i, c in enumerate(cases):
            claims, _ = targets(c, i, MEANINGS[0])
            for f in claims:
                if request(f.text):
                    supplied(f)
            counts["known_verbs"] += c["word"] in vocab
            counts["known_objects"] += c["name"] in vocab
            counts["known_modifiers"] += c["adverb"] in vocab
            first = []
            for j in REPORTS:
                t = request(c["turns"][j])
                if not t:
                    counts["blocked"] += 1
                    continue
                index = position(c, j).index
                speaker = t.tokens.index(claims[j].speaker)
                first.append(speaker < t.tokens.index(claims[j].owner))
                if (index != speaker+1+int(modified) or t.tokens.count(c["word"]) != 1
                        or modified and t.tokens[index-1] != c["adverb"]):
                    raise ValueError("Unexpected target or modifier position")
                key = encode(t, vocab)
                keys.add(key)
                counts["covered"] += key in training
                counts["conflicting"] += key in training and training[key] != index
            if len(first) == 2:
                if first[0] == first[1]:
                    raise ValueError("Changed name order")
                counts["speaker_first"] += first[0]
            for j in range(7, 12):
                t = request(c["turns"][j])
                if not t:
                    counts["blocked_controls"] += 1
                elif ([n for _, n in t.quantities] != [c["limits"][2]]
                      or c["word"] in t.tokens or t.tokens.count(c["name"]) != 1
                      or t.tokens.count(c["unit"]) != 1):
                    raise ValueError("Check control stimulus")
    return dict(counts, distinct=len(keys))


def evaluate(make, groups, *, chats=False, negative=False):
    scores = {}
    for group, cases in groups.items():
        scores[group] = dict(isolated=isolated(make, cases, []))
        if chats:
            scores[group]["sessions"] = sessions(make, cases, keep=True)
        if negative:
            scores[group]["negatives"] = negatives(make, cases)
    return scores


def transitions(original, changed, section):
    """Count losses and gains on the very same families, including partial misses."""
    def complete(row):
        if section == "isolated":
            return all(v["exact"] for v in row["pair"])
        return all(branch["complete"] for pair in row for branch in pair)

    result = {"both": [], "lost": [], "gained": [], "neither": []}
    for name, src in original.items():
        previous = src[section]["rows"]
        after = changed[name][section]["rows"]
        for i, (a, b) in enumerate(zip(previous, after, strict=True), 1):
            key = ("both" if complete(b) else "lost") if complete(a) else (
                "gained" if complete(b) else "neither")
            result[key].append(f"{name}{i}")
    return result


def run(groups):
    if set(groups) != {"ay", "az"} or any(len(v) != 12 for v in groups.values()):
        raise ValueError("Missing groups")
    with readers() as (hashes, prior, pointer):
        if hashes != json.loads(HISTORY.read_bytes())["hashes"]:
            raise ValueError("Checkpoint change")
        adjacent = Adjacent(pointer.vocab)
        previous = evaluate(factory(prior, adjacent), json.loads(EARLIER.read_bytes()))
        print("earlier adjacent", total(previous, "isolated"), flush=True)
        training = dataset(pointer.vocab)
        seeds = {str(s): m for s, m in zip(SEEDS, pointer.models, strict=True)}
        checked = Probe(pointer.vocab, prior["owners"], pointer)
        scores, design, pairs = {}, {}, {}
        for name, (modified, lower) in DESIGN.items():
            data = {k: [variant(c, modified=modified, lower=lower) for c in rows]
                    for k, rows in groups.items()}
            design[name] = audit(data, pointer.vocab, training, modified)
            methods = dict(adjacent=adjacent, **seeds, pointer=pointer,
                           checked=checked, supplied=Provided(data))
            scores[name] = {}
            pairs[name] = {}
            for label, gap in methods.items():
                chats = label in ("checked", "supplied")
                result = evaluate(factory(prior, gap), data, chats=chats, negative=label == "checked")
                scores[name][label] = result
                earlier = scores["original"][label]
                pairs[name][label] = {section: transitions(earlier, result, section)
                                      for section in (("isolated", "sessions") if chats else ("isolated",))}
                q = total(result, "isolated")
                done = total(result, "sessions")["families"] if chats else "-"
                print(name, label, q["pairs"], q["false_8"], q["false_9"],
                      q["report_writes"], q["unsupported"], done, flush=True)
        return dict(hashes=hashes, design=design, previous=previous,
                    scores=scores, transitions=pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        result = run(json.loads(CASES.read_bytes()))
        result.update(cases_sha256_lf=digest_lf(CASES), earlier_sha256_lf=digest_lf(EARLIER),
                      history_sha256_lf=digest_lf(HISTORY))
        persist(result, OUTPUT, args.write)


if __name__ == "__main__":
    main()
