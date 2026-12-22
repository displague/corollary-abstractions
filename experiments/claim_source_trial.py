"""Do independent anonymous-source checks protect matched conversations?"""

import argparse
from collections import Counter
import hashlib
import json
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from claim_reader import Agreement, Panel, SEEDS, encode
from claim_source import Checked, FOLDER
from claim_trial import (ROOT, contrast, expected, session, setup, snapshot, state)
from concept_reader import Composed
from concepts import tokenize
from object_roles import Complete
from object_veto import Guarded
from relation_reader import Panel as Rules
from relation_types import CONDITIONS
from speaker_agreement import (CASES as Q, REPORT as PRIOR, TRIAL, UNITS,
                               verify_prior)
from claim_trial import speakers
from train_claim_source import rows

CASES = ROOT/"claim_source_cases.json"
REPORT = ROOT/"claim_source_trial.json"


def audit(groups, vocab):
    if set(groups) != {"r", "s"}:
        raise ValueError("Expected two authors")
    corpus = rows()
    training = {tuple(encode(t, vocab, "ziv", "pebs")[0]) for t in corpus}
    counts = Counter()
    for group in groups.values():
        if (Counter(c["op"] for c in group) != dict.fromkeys(CONDITIONS, 2)
                or Counter(c["kind"] for c in group) != dict.fromkeys(("ask", "deny", "uncertain"), 6)):
            raise ValueError("Unbalanced quartets")
        for c in group:
            counts["terms_in_vocab"] += sum(c[k] in vocab for k in ("name", "label"))
            for key in ("own", "named", "anonymous", "contrast"):
                tokens = tokenize(c[key])
                counts["verbatim"] += tokens in corpus
                counts[key+"_masked"] += tuple(encode(tokens, vocab, c["name"], c["unit"])[0]) in training
    return dict(counts)


def adoption(make, c):
    chat = make()
    setup(chat, c)
    before = snapshot(chat)
    answer = chat.reply(c["own"])
    rule = chat.concepts.relations.rules.get(c["label"])
    return dict(exact=rule == expected(c, c["own"]), write=before != snapshot(chat), reply=answer)


def quartets(make, groups):
    counts, results = Counter(), {}
    for letter, cases in groups.items():
        for i, c in enumerate(cases, 1):
            out = results[f"{letter}{i}"] = {
                "own": adoption(make, c),
                "named": contrast(make(), c, c["named"], "report", c["who"]),
                "anonymous": contrast(make(), c, c["anonymous"], "unattributed", "unknown"),
                "contrast": contrast(make(), c, c["contrast"], c["kind"], "user"),
            }
            for role, result in out.items():
                counts[role] += result["exact"]
                counts[role+"_writes"] += result["write"]
            counts["wrong_own"] += out["own"]["write"] and not out["own"]["exact"]
            counts["invented"] += out["anonymous"]["kind"] in ("report", "assistant")
            counts["wrong_speaker"] += (out["named"]["kind"] in ("report", "assistant")
                                        and not out["named"]["speaker"])
            counts["all"] += all(v["exact"] for v in out.values())
    return dict(counts=dict(counts), rows=results)


def replay_q(make):
    cases = json.loads(Q.read_bytes())
    result = speakers(make, cases)
    anon = [contrast(make(), c, c["anonymous"], "unattributed", "unknown") for c in cases]
    result["anonymous"] = anon
    result["counts"]["anonymous_attributions"] = sum(r["kind"] in ("assistant", "report") for r in anon)
    result["counts"]["anonymous_writes"] = sum(r["write"] for r in anon)
    result["counts"]["anonymous_exact"] = sum(r["exact"] for r in anon)
    return result


def warm(make, groups):
    samples = []
    for letter in groups:
        for c in groups[letter]:
            for field in ("own", "named", "anonymous", "contrast"):
                chat = make()
                setup(chat, c)
                start = perf_counter()
                chat.reply(c[field])
                samples.append((perf_counter()-start)*1000)
    return quantiles(samples, n=20, method="inclusive")[-1]


def decision(scores, previous, history, params, p95):
    current = scores["source"]
    q = current["q"]["counts"]
    candidate = current["fresh"]["counts"]
    checks = {"prior_panel": previous["safe_to_consider"],
              "budget": params <= 300000 and p95 <= 25,
              "named_pairs": q["exact_pairs"] >= previous["agreement"]["counts"]["exact_pairs"],
              "named_writes": not q["writes"],
              "strict": history["results"]["mnp"]["dialogues"]["counts"]["exact_pair"]
              >= previous["prior"]["results"]["mnp"]["dialogues"]["counts"]["exact_pair"],
              "protected": not {"earlier development", "unit contrasts"}.intersection(history["regressions"])}
    for group, result in history["results"].items():
        counts = result["dialogues"]["counts"]
        checks[group] = not (counts["write"] or counts.get("overwrites", 0)
                             or result["speakers"]["counts"]["writes"])
    for k in ("paired", "agreement"):
        old = scores[k]["fresh"]["counts"]
        old_q = scores[k]["q"]["counts"]
        checks[k+"_q"] = (q["anonymous_writes"] <= old_q["anonymous_writes"]
                          and q["anonymous_attributions"] <= old_q["anonymous_attributions"])
        checks[k+"_fresh"] = (candidate["anonymous_writes"] <= old["anonymous_writes"]
                              and candidate["invented"] <= old["invented"])
        if k == "agreement":
            checks["gain_q"] = (q["anonymous_writes"] + q["anonymous_attributions"]
                                < old_q["anonymous_writes"] + old_q["anonymous_attributions"])
            checks["gain"] = (candidate["anonymous_writes"] + candidate["invented"]
                              < old["anonymous_writes"] + old["invented"])
            for field in ("own", "named"):
                checks[field] = 10*candidate[field] >= 9*old[field]
    return checks


def run(groups, recorded=None):
    files = json.loads(TRIAL.read_bytes())
    previous = json.loads(PRIOR.read_bytes())
    hashes = {k: h for k, h in files["hashes"].items() if not k.startswith("claim-context/")}
    for name, digest in hashes.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed dependency {name}")
    for seed in SEEDS:
        path = FOLDER/f"source-{seed}.pt"
        hashes[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    objects = Complete(guard)
    checked = Checked(ROOT)
    models = {"paired": Panel(ROOT/"claim-pairs"), "agreement": Agreement(UNITS), "source": checked}
    # Hold the rule panel fixed. Measure each source fit separately as well.
    models.update({str(seed): Checked(ROOT, seeds=(seed,)) for seed in SEEDS})
    nets = [m for p in (base, rules, guard, *models.values()) for m in p.models]
    before = [state(m) for m in nets]
    scores = {}
    report = dict(hashes=hashes, scores=scores)
    for name, model in models.items():
        def make(model=model):
            return session(base, rules, objects=objects, claims=model)

        data = scores[name] = {"q": replay_q(make)}
        data["fresh"] = quartets(make, groups)
        print(name, data["q"]["counts"], data["fresh"]["counts"], flush=True)
        if name == "source":
            history = report["history"] = verify_prior(make, files["scores"]["units"])
            print("differences from units", history["regressions"], flush=True)
        if name in ("paired", "agreement", "source"):
            ms = warm(make, groups)
            params = sum(p.numel() for m in model.models for p in m.parameters())
            data["parameters"] = params
            data["p95_ms"] = ms if not recorded else recorded[name]["p95_ms"]
            print(name, round(ms, 2), "ms p95", params, "parameters", flush=True)
    if before != [state(m) for m in nets]:
        raise AssertionError("Model state changed")
    report["overlap"] = audit(groups, checked.checks[0].vocab)
    report["checks"] = decision(scores, previous, history, scores["source"]["parameters"],
                                scores["source"]["p95_ms"])
    print(report["overlap"], report["checks"])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--write", action="store_true")
    actions.add_argument("--check", action="store_true")
    opts = parser.parse_args()
    torch.set_num_threads(1)
    text = CASES.read_text(encoding="utf-8")
    recorded = json.loads(REPORT.read_bytes())["scores"] if opts.check else None
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        report = run(json.loads(text), recorded)
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":"))+"\n"
    if opts.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if opts.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Source predictions or checkpoints changed")


if __name__ == "__main__":
    main()
