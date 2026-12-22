"""ADR 0066. Encoding audit only. No vocabulary is learned from evaluation examples."""

import argparse
import json

from concept_reader import DIRECTORY as ENGLISH, load as concept
from quantity_positions import CASES, OUTPUT as EVIDENCE, ceiling, quartet
from quantity_target import DIRECTORY, SEEDS, encode, load
from owned import request
from person_history import digest, offline, persist
from target_trial import OUTPUT as RECEIPT, ROOT, digest_lf

OUTPUT = ROOT/"quantity_vocabulary.json"
MODES = ("original", "anonymous", "english", "combined", "spelling")


def project(tokens, vocab, mode, extra):
    if mode not in MODES:
        raise ValueError("Unknown vocabulary experiment")
    ids = list(encode(tokens, vocab, "matched"))
    aliases = {}
    for i, word in enumerate(tokens):
        if ids[i] != 1:
            continue
        # Disjoint namespaces retain every quantity and every original lexical ID.
        if mode in ("english", "combined") and word in extra:
            ids[i] = ("lexical", extra[word])
        elif mode in ("anonymous", "combined"):
            ids[i] = ("anonymous", aliases.setdefault(word, len(aliases)))
        elif mode == "spelling":
            ids[i] = ("surface", word)
    return tuple(ids)


def read_vocab(directory, arm, reader, hashes):
    vocab = None
    for seed in SEEDS:
        path = directory/f"{arm}-{seed}.pt"
        if digest(path) != hashes[path.relative_to(ROOT).as_posix()]:
            raise ValueError("Changed reader")
        current = reader(directory, arm, seed).vocab
        if ((vocab is not None and current != vocab)
                or len(set(current.values())) != len(current)):
            raise ValueError("Incompatible lexicon")
        vocab = current
    return vocab


def audit(tasks, vocab, extra):
    results = {}
    for mode in MODES:
        codes = {}
        for key, facts in tasks.items():
            codes[key] = []
            for f in facts:
                words = request(f.text).tokens
                code = project(words, vocab, mode, extra)
                if mode in ("anonymous", "combined"):
                    base = project(words, vocab, "english" if mode == "combined" else "original", extra)
                    # Lexical IDs cannot be introduced by a fresh anonymous label.
                    renamed = tuple(f"<{w}>" if base[i] == 1 else w for i, w in enumerate(words))
                    if project(renamed, vocab, mode, extra) != code:
                        raise AssertionError("A local identity became lexical")
                codes[key].append(code)
        stats = ceiling(codes)
        possible = sorted(k for k, v in codes.items() if ceiling({k: v})["possible"])
        baseline = possible if mode == "original" else results["original"]["separable"]
        results[mode] = dict(bound=stats, separable=possible, recovered=sorted(set(possible)-set(baseline)))
        print(mode, stats, "recovered", results[mode]["recovered"])
    return results


def run():
    prior = json.loads(EVIDENCE.read_bytes())
    if digest_lf(CASES) != prior["cases"] or digest_lf(RECEIPT) != prior["previous"]:
        raise ValueError("Changed evidence")
    hashes = json.loads(RECEIPT.read_bytes())["hashes"]
    vocab = read_vocab(DIRECTORY, "matched", load, hashes)
    if vocab != read_vocab(DIRECTORY, "plain", load, hashes):
        raise ValueError("Different ordered lexicons")
    extra = read_vocab(ENGLISH, "replay", concept, hashes)
    groups = json.loads(CASES.read_bytes())
    tasks = {k+str(i): quartet(c)[0] for k, g in groups.items() for i, c in enumerate(g, 1)}
    results = audit(tasks, vocab, extra)
    for model in ("plain", "matched"):
        frozen = prior["raw"][model]
        if (results["original"]["bound"] != frozen["bound"] or
                results["original"]["separable"] != sorted(
                    k for k, v in frozen["within"].items() if v["possible"])):
            raise AssertionError("Baseline mismatch")
    return dict(previous=digest_lf(EVIDENCE), original=len(vocab), english=len(extra),
                overlap=len(set(vocab) & set(extra)), results=results)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = p.parse_args()
    with offline():
        persist(run(), OUTPUT, args.write)


if __name__ == "__main__":
    main()
