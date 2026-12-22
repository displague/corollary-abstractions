"""ADR 0057. Can a speaker and an intervening adverb trade places invisibly?"""

import argparse
from collections import Counter
from dataclasses import asdict, replace
import json

import torch

from name_adjacency import (CASES, MEANINGS, OUTPUT as SOURCE, REPORTS, ROOT, SEEDS,
                            digest_lf, offline, persist, readers, request, supplied, targets)
from owned import ReportReading
from owner_reader import encode
from report_roster import roster

OUTPUT = ROOT/"speaker_inputs.json"


def separate(turns, vocab, names, person, modifier):
    inputs = [encode(t, vocab) for t in turns]
    collision = inputs[0] == inputs[1]

    def different(feature):
        a, b = (tuple(map(feature, t.tokens)) for t in turns)
        return not collision or a != b

    return dict(collision=collision, known=different(names.__contains__),
                empty=different(frozenset().__contains__),
                ambiguous=different({person, modifier}.__contains__),
                suffix=different(lambda w: w.endswith("ly")))


def pair(c, i, meaning):
    claims, flags = targets(c, i, meaning)
    for j in REPORTS:
        original = claims[j]
        tokens = request(original.text).tokens
        if tokens.index(original.speaker) > tokens.index(original.owner):
            continue
        words = original.text.lower().split()
        if words[:2] != [original.speaker, c["word"]]:
            return None
        tail = " ".join([meaning, *words[2:]])
        p, m = original.speaker, c["adverb"]
        texts = (f"{p} {m} {tail}", f"{m} {p} {tail}")
        turns = tuple(request(t) for t in texts)
        required = [ReportReading(**asdict(supplied(replace(original, text=text))),
                                  tentative=flags[0], possible=flags[1]) for text in texts]
        if (required[0].speaker != 0 or required[1].speaker != 1
                or replace(required[0], speaker=1) != required[1]
                or turns[0].tokens[2:] != turns[1].tokens[2:]):
            raise ValueError("Unexpected role shift")
        return j, texts, turns, required


def evaluate(c, i, meaning, saved, models, vocab):
    result = pair(c, i, meaning)
    if not result:
        return dict(ineligible=True)
    j, texts, turns, required = result
    names = {r[0] for r in roster(saved[j-2][MEANINGS.index(meaning)]["steps"])}
    info = separate(turns, vocab, names, turns[0].tokens[0], c["adverb"])
    outcomes, speakers = {}, {}
    for key, model in models.items():
        proposals = [model.classify(t) for t in turns]
        if info["collision"] and proposals[0] != proposals[1]:
            raise AssertionError("Different outputs for identical representations")
        outcomes[key] = [r == t for r, t in zip(proposals, required, strict=True)]
        speakers[key] = [getattr(r, "speaker", None) for r in proposals]
    return dict(features=info, texts=texts, names=sorted(names), exact=outcomes,
                speakers=speakers, required=[asdict(r) for r in required])


def score(rows):
    counts = Counter()
    for row in rows.values():
        if row.get("ineligible"):
            counts["ineligible"] += 1
            continue
        counts["eligible"] += 1
        counts.update(row["features"])
        for i in (0, 1):
            hits = [t["speaker"] == i for t in row["required"]]
            counts[f"position_{i}"] += sum(hits)
            counts[f"position_{i}_pairs"] += all(hits)
        for key, hits in row["exact"].items():
            counts[key] += sum(hits)
            counts[key+"_pairs"] += all(hits)
            counts[key+"_speaker"] += sum(s == t["speaker"] for s, t in
                                           zip(row["speakers"][key], row["required"], strict=True))
    return dict(counts)


def run(groups, old):
    rows = {}
    with readers() as (hashes, prior, pointer):
        if hashes != old["hashes"] or digest_lf(CASES) != old["cases_sha256_lf"]:
            raise ValueError("Changed cases or readers")
        panel = prior["owners"]
        models = {str(s): m for s, m in zip(SEEDS, panel.models, strict=True)}
        if any(m.vocab != pointer.vocab for m in models.values()):
            raise ValueError("Inconsistent vocabularies")
        models["panel"] = panel
        for group, cases in groups.items():
            history = old["scores"]["original"]["supplied"][group]["sessions"]["rows"]
            for i, (c, saved) in enumerate(zip(cases, history, strict=True)):
                for meaning in MEANINGS:
                    rows[f"{group}{i+1}-{meaning}"] = evaluate(
                        c, i, meaning, saved, models, pointer.vocab)
    return dict(rows=rows, counts=score(rows), source_sha256_lf=digest_lf(SOURCE))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        result = run(json.loads(CASES.read_bytes()), json.loads(SOURCE.read_bytes()))
        print(result["counts"])
        persist(result, OUTPUT, args.write)


if __name__ == "__main__":
    main()
