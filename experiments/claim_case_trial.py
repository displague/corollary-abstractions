"""Measure case-sensitive source attribution in fresh and lowercased chats."""

import argparse
from collections import Counter
import hashlib
import json
from unittest.mock import patch

import torch

from claim_case import ARMS, RolePanel, marks
from claim_reader import SEEDS, encode
from claim_source import Checked
from claim_source_trial import CASES as DEV, REPORT as PRIOR, quartets
from claim_trial import ROOT, session, state
from concepts import capitals, tokenize
from concept_reader import Composed
from object_roles import Complete
from object_veto import Guarded
from relation_reader import Panel as Rules
from relation_types import CONDITIONS
from train_claim_case import rows

CASES = ROOT/"claim_case_conversations.json"
REPORT = ROOT/"claim_case_trial.json"
FIELDS = ("own", "named", "anonymous", "contrast")


def initial(case):
    first = next(w for w in tokenize(case["named"]) if w.isalpha())
    return first == case["who"].lower()


def audit(groups, vocab):
    if set(groups) != {"t", "u"}:
        raise ValueError("Expected two writers")
    train = rows()
    counts = Counter()

    def key(t, bits, item, unit, arm):
        return tuple(encode(t, vocab, item, unit)[0]), tuple(marks(bits, arm))

    for arm in ARMS:
        features = {}
        for (t, bits), target in train.items():
            if any(b and not w.isalpha() for w, b in zip(t, bits, strict=True)):
                raise ValueError("Case attached to punctuation")
            x = key(t, bits, "ziv", "pebs", arm)
            if features.setdefault(x, target) != target:
                raise ValueError("Conflicting training labels")
        for cases in groups.values():
            if (Counter(c["op"] for c in cases) != dict.fromkeys(CONDITIONS, 2)
                    or Counter(c["kind"] for c in cases) != dict.fromkeys(("ask", "deny", "uncertain"), 6)
                    or sum(initial(c) for c in cases) != 9):
                raise ValueError("Unbalanced cases")
            for c in cases:
                if arm == "cased":
                    counts["terms_in_vocab"] += sum(c[k] in vocab for k in ("name", "label"))
                    counts["speakers_in_vocab"] += c["who"].lower() in vocab
                for field in FIELDS:
                    text = c[field]
                    t = tokenize(text)
                    bits = capitals(text, t)
                    counts[arm+"_masked"] += key(t, bits, c["name"], c["unit"], arm) in features
                    if arm == "cased":
                        counts["verbatim"] += (t, bits) in train
                        counts["lower_masked"] += key(t, (), c["name"], c["unit"], arm) in features
    return dict(counts)


def summarize(make, groups):
    data = quartets(make, groups)
    for part, place in ((True, "initial"), (False, "later")):
        pairs = [data["rows"][f"{k}{i}"]["named"] for k, cases in groups.items()
                 for i, c in enumerate(cases, 1) if initial(c) == part]
        data["counts"][place] = sum(r["exact"] for r in pairs)
    return data


def run(groups):
    hashes = {k: h for k, h in json.loads(PRIOR.read_bytes())["hashes"].items()
              if not k.startswith("claim-pairs/")}
    for key, digest in hashes.items():
        if hashlib.sha256((ROOT/key).read_bytes()).hexdigest() != digest:
            raise ValueError("Changed baseline")
    for arm in ARMS:
        for seed in SEEDS:
            path = ROOT/"claim-initials"/f"{arm}-{seed}.pt"
            hashes[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    old = json.loads(DEV.read_bytes())
    lower = {k: [{**c, **{f: c[f].lower() for f in FIELDS}} for c in cases]
             for k, cases in (groups or {}).items()}
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    objects = Complete(guard)
    models = {"source": Checked(ROOT), **{arm: RolePanel(ROOT, arm) for arm in ARMS}}
    models.update({f"{arm}-{seed}": RolePanel(ROOT, arm, seeds=(seed,))
                   for arm in ARMS for seed in SEEDS})
    nets = [m for p in (base, rules, guard, *models.values()) for m in p.models]
    before = [state(m) for m in nets]
    scores = {}
    report = dict(hashes=hashes, scores=scores)
    if groups:
        report["overlap"] = audit(groups, models["cased"].checks[0].vocab)
        print(report["overlap"], flush=True)
    for name, model in models.items():
        def make(model=model):
            return session(base, rules, objects=objects, claims=model)

        data = scores[name] = {}
        if name in ("source", *ARMS):
            data["development"] = summarize(make, old)
            print(name, "development", data["development"]["counts"], flush=True)
        if groups:
            data["fresh"] = summarize(make, groups)
            data["lower"] = summarize(make, lower)
            for setting in ("fresh", "lower"):
                print(name, setting, data[setting]["counts"], flush=True)
            if name == "source" or name.startswith("folded"):
                # Only the copied source text in the reply may differ.
                def outcomes(trial):
                    return [{k: v for k, v in turn.items() if k != "reply"}
                            for row in trial["rows"].values() for turn in row.values()]
                if outcomes(data["fresh"]) != outcomes(data["lower"]):
                    raise AssertionError("Case leaked to a blind arm")
    if before != [state(m) for m in nets]:
        raise AssertionError("Model state changed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--write", action="store_true")
    actions.add_argument("--check", action="store_true")
    actions.add_argument("--development", action="store_true")
    opts = parser.parse_args()
    torch.set_num_threads(1)
    text = "" if opts.development else CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        report = run(json.loads(text) if text else None)
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":"))+"\n"
    if opts.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if opts.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Case predictions or checkpoints changed")


if __name__ == "__main__":
    main()
