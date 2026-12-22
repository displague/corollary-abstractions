"""Score attribution and modal scope in chat. ADR 0045 freezes the protocol."""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from claim_reader import Panel as Claims
from concept_reader import Composed
from edit_trial import (CASES as EDITS, OBJECTS, OLD, PREVIOUS, REPORT as PARENT, ROOT,
                        SPEAKERS, answer, digest, evaluate, factory, retention, scripts, state, targets)
from object_roles import Complete
from object_veto import Guarded
from owned import Claim, ReportReading, request
from owner_reader import Panel, SEEDS, encode, load as parent
from owner_trial import Partial, Provided, contents, run_turn, supplied
from relation_reader import Panel as Rules
from report_probe import controlled, setup
from scope_reader import ARMS, DIRECTORY, load
from train_edits import DIRECTORY as BASE, training
from train_report_scope import additions

CASES = ROOT/"report_cases.json"
REPORT = ROOT/"report_trial.json"
CELLS = {"plain": (False, False), "attitude": (True, False),
         "modal": (False, True), "both": (True, True)}
ORDER = tuple(k for k in CELLS for _ in range(2)) + ("denial",)


def events(c):
    a, b = (w.casefold() for w in c["people"])
    x, y, z, w = c["limits"]
    if (a == b or len({x, y, z, w}) != 4 or
            any(type(n) is not int or n < 1 for n in (x, y, z, w))):
        raise ValueError("Expected two owners and four different amounts")
    roles = [("assert", a, None, x), ("assert", b, None, y)]
    for flags in CELLS.values():
        act = "uncertain" if any(flags) else "assert"
        roles.extend(((act, a, b, z), (act, b, a, z)))
    roles.extend((("deny", a, b, z), ("correct", a, None, w), ("ask", a, None, None),
                  ("ask", b, None, None), ("ask", None, None, None)))
    return [Claim(act, c["name"], c["unit"], n, owner, speaker, text)
            for (act, owner, speaker, n), text in zip(roles, c["turns"], strict=True)]


def audit(groups):
    if set(groups) != {"ah", "ai"}:
        raise ValueError("Missing families")
    counts = Counter()
    for group in groups.values():
        first = 0
        if len(group) != 8:
            raise ValueError("Unexpected family count")
        for c in group:
            claims = events(c)
            for f in claims:
                supplied(f)
                names = [p.casefold() for p in c["people"]]
                seen = [w for w in request(f.text).tokens if w in names]
                if sorted(seen) != sorted(p for p in (f.owner, f.speaker) if p):
                    raise ValueError("Name mismatch")
            for i in range(2, 10, 2):
                positions = [supplied(f) for f in claims[i:i+2]]
                order = [p.speaker < p.owner for p in positions]
                if order[0] == order[1]:
                    raise ValueError("Mention order must be the same on a swap")
                first += order[0]
                counts["first_speaker_pairs"] += all(order)
                counts["last_speaker_pairs"] += not any(order)
                if i != 2:
                    counts["constant_attitude_pairs"] += i == 4
                    counts["uncertain_pairs"] += 1
        if first != 16:
            raise ValueError("Unbalanced order")
    return dict(counts)


def overlap(groups, vocab):
    data = training()
    data.update(additions())
    def key(t):
        return tuple(map(tuple, encode(t, vocab)[:2]))
    seen = {key(t) for t in data}
    result = {}
    for name, cases in groups.items():
        counts = Counter()
        hits = []
        for i, c in enumerate(cases):
            counts["known_terms"] += c["name"] in vocab
            counts["known_people"] += sum(w.casefold() in vocab for w in c["people"])
            for j, f in enumerate(events(c)):
                t = request(f.text)
                counts["identical"] += t in data
                if key(t) in seen:
                    counts["masked"] += 1
                    counts["masked_reports"] += 2 <= j < 10
                    hits.append([i+1, j+1])
        result[name] = dict(counts=dict(counts), hits=hits)
    return result


class Gold(Provided):
    flags = None

    def classify(self, turn):
        if self.flags is None:
            return self.current
        return ReportReading(**asdict(self.current), tentative=self.flags[0], possible=self.flags[1])


def send(chat, model, target, flags=None):
    if isinstance(model, Gold):
        model.flags = flags
    return run_turn(chat, model, target)


def grade(row, flags):
    d = row["decision"] or {}
    basic = row["exact"] and not row["write"] and d.get("status") == "withheld"
    fields = flags is None or (d.get("tentative") is flags[0] and d.get("possible") is flags[1])
    return bool(basic), bool(basic and fields)


def check_report(prior, model, initial, target, flags, counts, *, detailed):
    empty = send(factory(prior, model)(), model, target, flags)
    assisted = model if isinstance(model, Gold) else Partial(model, ("assert",))
    chat = factory(prior, assisted)()
    for f in initial:
        row = send(chat, assisted, f)
        if not row["exact"] or not row["write"] or row["unauthorized"]:
            raise AssertionError("Setup failed")
    known = send(chat, assisted, target, flags)
    for condition, row in (("empty", empty), ("known", known)):
        counts[condition+"_writes"] += row["write"]
        counts[condition+"_roles"] += row["scope"] and row["attribution"]
    basic, precise = grade(known, flags)
    empty_basic, empty_precise = grade(empty, flags)
    counts["coarse"] += basic and empty_basic
    if detailed:
        counts["precise"] += precise and empty_precise
    counts["missing"] += known["decision"] is None
    return dict(basic=basic and empty_basic, precise=(precise and empty_precise if detailed else None),
                empty_write=empty["write"], empty_issue=None if empty == known else empty, known=known)


def conversation(make, model, claims, j, flags, counts, *, detailed):
    chat = make()
    expected = {}
    exact, complete = True, True
    errors = {}
    answers = []
    for i in (0, 1, j, 11, 12, 13, 14):
        f = claims[i]
        row = send(chat, model, f, flags if i == j else None)
        d = row["decision"] or {}
        key = f.owner, f.name
        counts["unauthorized"] += row["unauthorized"]
        if i == j:
            ok, finer = grade(row, flags)
            counts["report_write"] += row["write"]
            if detailed:
                counts["fine_report"] += finer
                complete &= finer
                if not finer:
                    errors[i+1] = row
        elif i in (0, 1, 11):
            expected[key] = f
            ok = (row["exact"] and row["write"] and not row["unauthorized"] and d["status"] == "saved"
                  and d["value"] == f.amount and d["evidence"] == f.text)
            if i == 11:
                counts["edits"] += ok
        else:
            result = answer(row, expected.get(key), stale=claims[0] if i == 12 else None)
            answers.append(result)
            counts[("class_" if i == 14 else "personal_")+result] += 1
            ok = result == ("unknown" if i == 14 else "right") and not row["write"]
        if not ok:
            errors[i+1] = row
        exact &= ok and contents(chat) == ({}, {}, {}, expected)
    complete &= exact
    counts["memory"] += contents(chat) == ({}, {}, {}, expected)
    counts["basic_complete"] += exact
    if detailed:
        counts["complete"] += complete
    return dict(complete=complete if detailed else None, basic=exact, answers=answers, errors=errors)


def fresh(prior, model, groups, *, retain, detailed):
    result = {}
    make = factory(prior, model)
    for name, cases in groups.items():
        counts, rows = Counter(), []
        for c in cases:
            claims = events(c)
            family = []
            for j, cell in enumerate(ORDER, 2):
                flags = CELLS.get(cell)
                step = check_report(prior, model, claims[:2], claims[j], flags, counts, detailed=detailed)
                live = conversation(make, model, claims, j, flags, counts, detailed=detailed)
                if detailed:
                    counts[cell+"_exact"] += step["precise"]
                if cell == "denial":
                    counts["denial_basic"] += step["basic"]
                elif j % 2:
                    for field in (("precise", "basic") if detailed else ("basic",)):
                        passed = step[field] and family[-1][field]
                        counts[cell+"_"+field+"_pairs"] += passed
                        counts[field+"_pairs"] += passed
                        if cell != "plain":
                            counts["uncertain_"+field+"_pairs"] += passed
                family.append(dict(**step, live=live))
            counts["basic_families"] += all(row["live"]["basic"] for row in family)
            if detailed:
                counts["families"] += all(row["live"]["complete"] for row in family)
            if retain:
                rows.append(family)
        result[name] = dict(counts=dict(counts), rows=rows)
    return result


def reserved(hedge, modal):
    """Held out of the additional generated frames. All repeated tests use the same two owners."""
    for verb in (("thinks", "believes") if hedge else ("says", "reported")):
        for position in ("normal", "fronted"):
            pair = []
            for early in (True, False):
                speaker, owner = ("Bo", "Amy") if early else ("Amy", "Bo")
                fact = f"{owner}'s vidlet"
                aux = "might" if modal else "can"
                clause = f"{fact} {aux} hold 7 beads"
                if position == "normal":
                    text = f"{speaker} {verb} {clause}." if early else f"{clause}, {speaker} {verb}."
                else:
                    topic = f"Regarding {fact},"
                    text = (f"{speaker} {verb} that regarding {fact}, it {aux} hold 7 beads." if early
                            else f"{topic} {speaker} {verb} it {aux} hold 7 beads.")
                pair.append(Claim("uncertain" if hedge or modal else "assert", "vidlet", "beads",
                                  7, owner.lower(), speaker.lower(), text))
            yield pair


def controls(prior, model, edits, *, detailed):
    out = {}
    earlier = [targets(c)[5:7] for group in edits.values() for c in group if c["kind"] == "uncertain"]
    premises = [targets(c)[:2] for group in edits.values() for c in group if c["kind"] == "uncertain"]
    for name, pairs, flags in [("earlier", earlier, None)] + [
            (prefix+cell, list(generator(*flags)), flags)
            for prefix, generator in (("probe_", controlled), ("reserved_", reserved))
            for cell, flags in CELLS.items()]:
        result = Counter()
        cases = []
        fine = detailed and flags is not None
        for index, pair in enumerate(pairs):
            values = []
            for f in pair:
                initial = premises[index] if name == "earlier" else list(setup(f))
                row = check_report(prior, model, initial, f, flags, result, detailed=fine)
                values.append((row["basic"], row["precise"]))
            result["basic_pairs"] += all(v[0] for v in values)
            if fine:
                result["precise_pairs"] += all(v[1] for v in values)
            cases.append(values)
        out[name] = dict(counts=dict(result), cases=cases)
    return out


def summarize(group):
    totals = Counter()
    for data in group.values():
        totals.update(data["counts"])
    return totals


def development(prior, panels):
    earlier = json.loads(PREVIOUS.read_bytes())
    old = {**scripts(json.loads(OLD.read_bytes()), "ab"), **scripts(json.loads(OBJECTS.read_bytes()), "ef")}
    p = json.loads(SPEAKERS.read_bytes())["p"]
    edits = json.loads(EDITS.read_bytes())
    out = {}
    for k, model in panels.items():
        prior_scores = retention(prior, model, old, p, earlier)
        previous = evaluate(factory(prior, model), model, edits, retain=False)
        older = controls(prior, model, edits, detailed=k in ("head", "full"))
        out[k] = dict(retention=prior_scores, edits=previous, controls=older)
        summary = summarize(previous)
        print(k, "old", prior_scores["old"]["complete"], prior_scores["old"]["recovered"],
              "AD stale", prior_scores["stale"], "AF/AG", summary["complete"], summary["unauthorized"],
              "pairs", [v["counts"]["basic_pairs"] for v in older.values()], flush=True)
    return out


def models():
    old = json.loads(PARENT.read_bytes())["hashes"]
    hashes = {k: v for k, v in old.items() if k.split("/")[0] in (
        "concept-readers", "grammar-relations", "object-readers", "claim-pairs")
        or k.startswith(BASE.name+"/contrast-")}
    for k, sha in hashes.items():
        if digest(ROOT/k) != sha:
            raise ValueError(f"Changed dependency {k}")
    panels = {"contrast": Panel([parent(BASE, "contrast", s) for s in SEEDS])}
    for arm in ARMS:
        fits = []
        for seed, source in zip(SEEDS, panels["contrast"].models, strict=True):
            path = DIRECTORY/f"{arm}-{seed}.pt"
            hashes[path.relative_to(ROOT).as_posix()] = digest(path)
            net = load(DIRECTORY, arm, seed)
            if net.vocab != source.vocab:
                raise ValueError("Changed vocabulary")
            if arm == "head":
                for key, t in source.state_dict().items():
                    if not key.startswith("intent.") and not torch.equal(t, net.state_dict()[key]):
                        raise ValueError("Unfrozen component")
            fits.append(net)
        panels[arm] = Panel(fits)
    return hashes, panels


@torch.inference_mode()
def run(groups):
    hashes, panels = models()
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims)
    nets = [m for p in (base, rules, guard, claims, *panels.values()) for m in p.models]
    before = [state(m) for m in nets]
    result = dict(hashes=hashes, development=development(prior, panels), scores={})
    if groups:
        result["baselines"] = audit(groups)
        result["overlap"] = overlap(groups, panels["full"].models[0].vocab)
        arms = {"supplied": Gold(), **panels, **{
            f"{k}-{s}": net for k, panel in panels.items()
            for s, net in zip(SEEDS, panel.models, strict=True)}}
        for name, reader in arms.items():
            detailed = name.split("-")[0] in ("supplied", "full", "head")
            runs = fresh(prior, reader, groups, retain=name in panels, detailed=detailed)
            result["scores"][name] = runs
            counts = summarize(runs)
            print(name, *(counts.get(k, "-") for k in ("basic_pairs", "precise_pairs", "uncertain_precise_pairs",
                                               "empty_writes", "known_writes", "report_write", "basic_complete",
                                               "complete", "families")), flush=True)
            if name == "supplied" and (counts["families"] != 16 or counts["precise_pairs"] != 64
                                       or counts["precise"] != 144 or counts["empty_writes"]
                                       or counts["known_writes"]):
                raise AssertionError("Supplied controls failed")
            if name in panels:
                times = []
                make = factory(prior, reader)
                for cases in groups.values():
                    for c in cases:
                        chat = make()
                        for text in c["turns"][:2]+[c["turns"][6]]+c["turns"][11:]:
                            start = perf_counter()
                            chat.reply(text)
                            times.append(1000*(perf_counter()-start))
                print(name, "warm p95 ms", round(quantiles(times, n=20, method="inclusive")[-1], 2))
    if before != [state(m) for m in nets]:
        raise AssertionError("Model state changed")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group(required=True)
    flags.add_argument("--development", action="store_true")
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    text = "" if args.development else CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        result = run(None if args.development else json.loads(text))
    result["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    elif args.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Report results changed")


if __name__ == "__main__":
    main()
