"""Independent check of null speaker votes, including unattributed speech."""

import argparse
from collections import Counter
import hashlib
import json
from unittest.mock import patch

import torch

from claim_context_trial import (CASES as SECOND, REPORT as TRIAL, UNITS, expanded,
                                 units_test, warm)
from claim_reader import Agreement, Panel, SEEDS, encode
from claim_trial import (CASES as FIRST, MISSED, OBJECTS, OLD, ROOT, TERMS, contrast,
                         development, evaluate, fresh, scripts, session, speakers, state)
from concept_reader import Composed
from concepts import tokenize
from object_roles import Complete
from object_veto import Guarded
from relation_reader import Panel as Rules

CASES = ROOT/"speaker_cases.json"
REPORT = ROOT/"speaker_agreement.json"


def audit(cases, vocab):
    if len(cases) != 20:
        raise ValueError("Expected twenty speaker contrasts")

    def key(t, name, unit):
        return tuple(map(tuple, encode(t, vocab, name, unit)))

    train = {t for t, *_ in expanded(True)}
    masked = {key(t, "ziv", "pebs") for t in train}
    counts = Counter()
    for c in cases:
        a, b = (s.lower() for s in c["speakers"])
        if len(c["turns"]) != 2 or a == b or len({
                tokenize(t).index(a) < tokenize(t).index(b) for t in c["turns"]}) != 1:
            raise ValueError("Names must stay in order while speaker changes")
        counts["terms_in_vocab"] += sum(c[k] in vocab for k in ("name", "label"))
        for t in (*c["turns"], c["anonymous"]):
            tokens = tokenize(t)
            counts["verbatim"] += tokens in train
            counts["masked"] += key(tokens, c["name"], c["unit"]) in masked
    return dict(counts)


def measure(make, cases):
    result = speakers(make, cases)
    anon = [contrast(make(), c, c["anonymous"], "report", "") for c in cases]
    result["anonymous"] = anon
    result["counts"]["anonymous_attributions"] = sum(r["kind"] in ("assistant", "report") for r in anon)
    result["counts"]["anonymous_writes"] = sum(r["write"] for r in anon)
    return result


def risks(previous, current):
    for key in ("write", "speaker", "exact"):
        if key == "write":
            if current[key] and not previous[key]:
                return True
        elif previous[key] and not current[key]:
            return True
    return (current["kind"] in ("assistant", "report") and not current["exact"]
            and (current["kind"], current["who"]) != (previous["kind"], previous["who"]))


def compare_reports(old, new):
    rows = [(a, b) for x, y in zip(old["rows"], new["rows"], strict=True)
            for a, b in zip(x, y, strict=True)]
    rows.extend(zip(old.get("anonymous", []), new.get("anonymous", []), strict=True))
    return sum(risks(a, b) for a, b in rows)


def verify_prior(make, reference):
    problems = []
    old = {**scripts(json.loads(OLD.read_bytes()), "ab"),
           **scripts(json.loads(OBJECTS.read_bytes()), "ef")}
    dev = development(make, old)
    terms = {f"{k}/{i}": c for p in (TERMS, TERMS.with_name("concept_more.json"))
             for k, cs in json.loads(p.read_bytes()).items() for i, c in enumerate(cs)}
    chat = make()
    dev["retention"], _ = evaluate(chat.concept_binding.load(), chat.relation_binding.load(),
                                   terms, False, objects=chat.object_binding.load(),
                                   claims=chat.claim_binding.load())
    # Normalize position tuples to the lists in the retained JSON.
    if json.loads(json.dumps(dev)) != reference["development"] or dev["recovered"] != len(MISSED):
        problems.append("earlier development")
    if units_test(make) != reference["probes"]:
        problems.append("unit contrasts")
    results = {}
    for path, letters, name, pair_name in ((FIRST, "jkl", "jk", "l"),
                                           (SECOND, "mnp", "fresh", "speakers")):
        groups = json.loads(path.read_bytes())
        cases = scripts(groups, letters[:2])
        report = speakers(make, groups[letters[2]])
        if compare_reports(reference[pair_name], report):
            problems.append(letters[2])
        print(letters, "warm ms p95", round(warm(make, cases), 2), flush=True)
        trial = fresh(make, cases, path == SECOND)
        for key, row in trial["rows"].items():
            earlier = reference[name]["rows"][key]
            for field, value in row.items():
                if field in ("repeated", "contrasts"):
                    if any(risks(a, b) for a, b in zip(earlier[field], value, strict=True)):
                        problems.append(key+"/"+field)
                elif earlier[field] != json.loads(json.dumps(value)):
                    problems.append(key+"/"+field)
        results[letters] = dict(dialogues=trial, speakers=report)
    return dict(results=results, regressions=problems)


def run(cases):
    files = json.loads(TRIAL.read_bytes())
    hashes = {k: v for k, v in files["hashes"].items()
              if not k.startswith("claim-") or k.startswith("claim-units/")}
    for k, digest in hashes.items():
        if hashlib.sha256((ROOT/k).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed file {k}")
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    objects = Complete(guard)
    original = Panel(UNITS)
    checked = Agreement(UNITS)
    nets = [m for p in (base, rules, guard, original, checked) for m in p.models]
    before = [state(n) for n in nets]
    result = dict(hashes=hashes)
    if cases:
        result["overlap"] = audit(cases, original.models[0].vocab)
        for name, reader in (("units", original), ("agreement", checked),
                             *zip(map(str, SEEDS), original.models, strict=True)):
            result[name] = measure(
                lambda: session(base, rules, objects=objects, claims=reader), cases)
            print(name, result[name]["counts"], flush=True)
        result["regressions"] = compare_reports(result["units"], result["agreement"])
    previous = files["scores"]["units"]
    prior = verify_prior(lambda: session(base, rules, objects=objects, claims=checked), previous)
    result["prior"] = prior
    result["safe_to_consider"] = (bool(cases) and files["gate"]["eligible"]
                                  and not prior["regressions"] and not result["regressions"])
    print("risk", result.get("regressions"), prior["regressions"], result.get("overlap"))
    if before != [state(n) for n in nets]:
        raise AssertionError("Model state changed")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    args = parser.add_mutually_exclusive_group()
    args.add_argument("--development", action="store_true")
    args.add_argument("--write", action="store_true")
    args.add_argument("--check", action="store_true")
    opts = parser.parse_args()
    text = "" if opts.development else CASES.read_text(encoding="utf-8")
    torch.set_num_threads(1)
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
        raise SystemExit("Speaker predictions or checkpoints changed")


if __name__ == "__main__":
    main()
