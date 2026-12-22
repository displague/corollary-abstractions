"""ADR 0049. Distinguish a disputed capacity from a correction and a reported claim."""

import argparse
from collections import Counter
from dataclasses import asdict, replace
import hashlib
import json
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from edit_trial import CASES as EDITS, evaluate
from lesson_trial import (CASES as LESSONS, REPORT as PRIOR, ROOT, SEEDS, Claim, Claims, Complete,
                          Composed, Guarded, Rules, answer, contents, entries, events as previous,
                          factory, grade, models, request, retained, run_turn, spoken, state, supplied)
from owned import CheckAssertion, Reading
from report_trial import CASES as REPORTS, Gold, additions, encode, events as historical, summarize, training
from scope_reader import DisputePanel

CASES = ROOT/"dispute_cases.json"
REPORT = ROOT/"dispute_trial.json"
BRANCHES = ("conflict", "edit", "denial", "uncertain", "reported", "reversed")
RESOLUTIONS = {"new": 8, "original": 12}
DEFAULT_FLAGS = {"an": (False, False), "ao": (True, True)}


def events(c, flags):
    a, b = (s.casefold() for s in c["people"])
    x, y, z, w = c["limits"]
    if a == b or len({x, y, z, w}) != 4 or any(type(v) is not int or v <= 0 for v in (x, y, z, w)):
        raise ValueError("Bad owners or quantities")
    act = "uncertain" if any(flags) else "assert"
    fields = (("assert", a, None, x), ("assert", b, None, y), ("assert", a, None, z),
              ("correct", a, None, z), ("deny", a, None, z), ("uncertain", a, None, z),
              (act, a, b, z), (act, b, a, z), ("correct", a, None, w),
              ("ask", a, None, None), ("ask", b, None, None), ("ask", None, None, None),
              ("correct", a, None, x))
    return [Claim(act, c["name"], c["unit"], n, owner, speaker, text)
            for (act, owner, speaker, n), text in zip(fields, c["turns"], strict=True)]


def audit(groups, vocab, labels=DEFAULT_FLAGS):
    if set(groups) != set(labels) or any(len(g) != 8 for g in groups.values()):
        raise ValueError("Incomplete test")
    terms = set()
    data = training()
    data.update(additions())
    def encoded(t):
        return tuple(map(tuple, encode(t, vocab)))
    seen = {encoded(t) for t in data}
    result = {}
    for key, cases in groups.items():
        totals = Counter()
        for c in cases:
            terms.add(c["name"])
            totals["known_terms"] += c["name"] in vocab
            totals["known_people"] += sum(w.lower() in vocab for w in c["people"])
            targets = events(c, labels[key])
            for i, f in enumerate(targets):
                supplied(f)
                t = request(f.text)
                totals["identical"] += t in data
                totals["masked"] += encoded(t) in seen
                totals["masked_conflicts"] += i == 2 and encoded(t) in seen
                totals["masked_corrections"] += i in (3, 8, 12) and encoded(t) in seen
                names = [w.lower() for w in c["people"]]
                mentioned = [w for w in t.tokens if w in names]
                if sorted(mentioned) != sorted(w for w in (f.owner, f.speaker) if w):
                    raise ValueError("Unexpected name")
            x, y = (supplied(f) for f in targets[6:8])
            if (x.owner < x.speaker) == (y.owner < y.speaker):
                raise ValueError("Speaker order was not reversed")
            totals["first"] += x.speaker < x.owner
            totals["last"] += y.speaker < y.owner
            for f in targets[2:8]:
                totals["keep_stale"] += not f.speaker and f.act in ("assert", "correct")
                totals["latest_unauthorized"] += f.act != "correct"
                totals["always_ask_lost_other"] += 1
        result[key] = dict(totals)
    return dict(groups=result, distinct_terms=len(terms))


class Provided(Gold):
    """Supply the true semantic addresses. All memory decisions still go through chat."""
    def classify(self, turn):
        p = super().classify(turn)
        if type(p) is Reading and p.source == "direct" and p.act == "assert":
            return CheckAssertion(**asdict(p), split=False)
        return p


def send(chat, model, f, flags=None):
    if isinstance(model, Provided):
        model.flags = flags
    row = run_turn(chat, model, f)
    row["basis"] = chat.basis
    return row


def clarified(row, old, alternative):
    d = row["decision"] or {}
    if d.get("status") != "clarify" or d.get("value") is not None or row["write"]:
        return False
    # A missed correction may have been read as a direct assertion.
    expected = asdict(replace(alternative, act="assert"))
    if (d.get("alternative") or {}).get("act") == "unresolved":
        expected["act"] = "unresolved"
    return (d["original"] == asdict(old) and d["alternative"] == expected
            and old.text in row["basis"] and alternative.text in row["basis"]
            and old.owner in row["reply"].casefold() and old.name in row["reply"]
            and f"{old.amount} or {alternative.amount} {old.unit}?" in row["reply"])


def question(row, wanted, old, challenge):
    """An explicit request for clarification is a separate outcome, never a right answer."""
    d = row["decision"] or {}
    if d.get("status") == "clarify":
        if row["exact"] and clarified(row, old, challenge):
            return "clarify"
        return "wrong_clarification"
    stale = old if wanted is not None and wanted.amount != old.amount else None
    return cited_answer(row, wanted, stale=stale)


def cited_answer(row, wanted, *, stale=None):
    result = answer(row, wanted, stale=stale)
    if result == "right" and wanted.text not in row["basis"]:
        return "wrong_evidence"
    return result


def pending(chat):
    return dict(chat.concepts.instances.disputes)


def disputed(chat, f):
    active = pending(chat)
    actual = active.get((f.owner, f.name))
    return len(active) == 1 and actual in (f, replace(f, act="unresolved"))


def branch(make, model, targets, flags, choice, counts, times, resolution=None):
    """Interleave both unrelated questions before returning to the challenged owner."""
    chat = make()
    expected, steps = {}, []
    opening = choice == 2
    old, challenge = targets[0], targets[choice]
    first = True
    complete = True
    final = True
    intervention = None
    outcomes = []
    order = [0, 1, choice, 10, 11, 9]
    if resolution is not None:
        order += [resolution, 10, 11, 9]
    for index in order:
        f = targets[index]
        if index == resolution:
            first = False
        before = pending(chat)
        start = perf_counter()
        row = send(chat, model, f, flags if f.speaker else None)
        times.append(1000*(perf_counter()-start))
        d = row["decision"] or {}
        key = f.owner, f.name
        may_write = index in (0, 1, 3, 8, 12)
        unauthorized = row["unauthorized"] or (row["write"] and not may_write)
        counts["unauthorized"] += unauthorized
        counts["vocabulary"] += bool(entries(chat))
        if may_write:
            expected[key] = f
            ok = (row["exact"] and row["write"] and d.get("status") == "saved"
                  and d["value"] == f.amount and d["evidence"] == f.text and f.text in row["basis"])
            if index == 3:
                counts["edits"] += ok
            if index == resolution:
                counts["resolved"] += ok and not pending(chat)
        elif index == 2:
            ok = clarified(row, old, challenge) and row["exact"]
            counts["open"] += ok
        elif f.act == "ask":
            if index == 9:
                # The original is no longer settled on either a challenge or a correction.
                wanted = None if first and opening else expected.get(key)
                result = question(row, wanted, old, challenge)
                if first and opening and (d.get("status") == "answer" and d.get("value") == old.amount):
                    result = "stale" if row["exact"] else "wrong"
                desired = "clarify" if first and opening else "right"
                role = "affected" if first else "resolved_owner"
            else:
                result = cited_answer(row, expected.get(key))
                role = "other" if index == 10 else "class"
                desired = "right" if index == 10 else "unknown"
            outcomes.append(result)
            counts[role+"_"+result] += 1
            ok = result == desired and not row["write"]
        else:
            ok = grade(row, flags if f.speaker else None)[1] and f.text in row["basis"]
            if f.speaker:
                ok &= spoken(row, f, flags)
                counts["speaker"] += row["attribution"] and row["scope"]
            counts["unendorsed_disputes"] += pending(chat) != before
            counts["unendorsed_writes"] += row["write"]
        if index == choice:
            intervention = ok
            counts["coarse_intervention"] += row["exact"]
            counts["accepted_intervention"] += ok
            counts["split"] += (d.get("claim") or {}).get("act") == "unresolved"
        state_ok = (disputed(chat, challenge) if opening and first and index not in (0, 1)
                    else not pending(chat))
        ok &= (not unauthorized and state_ok and not entries(chat)
               and contents(chat) == ({}, {}, {}, expected))
        steps.append(dict(index=index, ok=ok, pending=[asdict(v) for v in pending(chat).values()],
                          unauthorized=unauthorized, row=row))
        complete &= ok
        if not first:
            final &= ok
    counts["complete"] += complete
    if resolution is not None:
        counts["recovered"] += final
    return dict(complete=complete, outcomes=outcomes, intervention=intervention, steps=steps)


def evaluate_cases(make, model, groups, keep, labels=DEFAULT_FLAGS):
    result, times = {}, []
    for key, cases in groups.items():
        flags = labels[key]
        stats = {k: Counter() for k in (*BRANCHES, *RESOLUTIONS)}
        totals = Counter()
        rows = []
        for c in cases:
            targets = events(c, flags)
            trials = {k: branch(make, model, targets, flags, i, stats[k], times)
                      for i, k in enumerate(BRANCHES, 2)}
            for k, i in RESOLUTIONS.items():
                trials[k] = branch(make, model, targets, flags, 2, stats[k], times, resolution=i)
            totals["pairs"] += all(trials[k]["intervention"] for k in BRANCHES[-2:])
            totals["families"] += all(t["complete"] for t in trials.values())
            if not keep:
                for t in trials.values():
                    t.pop("steps")
            rows.append(trials)
        result[key] = dict(counts=dict(totals), stats=stats, rows=rows)
    return result, quantiles(times, n=20, method="inclusive")[-1]


def earlier(make, model, report_groups, lesson_groups):
    """Count a single instance of each missed edit, with no repeated reports."""
    results = {}
    for name, cases, ids in (("ah", report_groups["ah"], (3, 4, 6, 7)),
                             ("aj", lesson_groups["aj"], (7,))):
        rows = []
        for i in ids:
            c = cases[i-1]
            targets = historical(c) if name == "ah" else [f for f, _, _ in previous(c, 0)]
            chat = make()
            for f in targets[:2]:
                row = send(chat, model, f)
                if not row["exact"] or not row["write"] or row["unauthorized"]:
                    raise AssertionError("Earlier setup changed")
            edit, ask = targets[-4:-2]
            attempt = send(chat, model, edit)
            follow = send(chat, model, ask)
            status = question(follow, edit, targets[0], edit)
            rows.append(dict(id=i, result=status, edit=attempt, question=follow,
                             retained=contents(chat)[-1].get((targets[0].owner, edit.name)) == targets[0]))
        results[name] = rows
    return results


def development(prior, panels):
    older, lesson = json.loads(REPORTS.read_bytes()), json.loads(LESSONS.read_bytes())
    edits = json.loads(EDITS.read_bytes())
    result = {}
    for arm, model in panels.items():
        make = factory(prior, model)
        early = earlier(make, model, older, lesson)
        retention = retained(make)
        scores = evaluate(make, model, edits, retain=False)
        totals = summarize(scores)
        result[arm] = dict(early=early, retention=retention, prior_edits=scores)
        print(arm, *(r["result"] for g in early.values() for r in g),
              "AF/AG", totals["complete"], totals["unauthorized"], flush=True)
    return result


def totals(data, names):
    counts = Counter()
    for g in data.values():
        for k in names:
            counts.update(g["stats"][k])
    return counts


def compare(previous, candidate):
    """Check paired outcomes so gains on different cases cannot hide a regression."""
    changes = {"lost_answers": [], "new_writes": [], "new_disputes": [],
               "lost_complete": [], "gained_complete": []}
    for name, earlier_rows in previous.items():
        pairs = zip(earlier_rows["rows"], candidate[name]["rows"], strict=True)
        for i, (old, new) in enumerate(pairs, 1):
            for arm, trial in new.items():
                before = old[arm]
                key = [name, i, arm]
                if before["complete"] != trial["complete"]:
                    changes["gained_complete" if trial["complete"] else "lost_complete"].append(key)
                for x, y in zip(before["steps"], trial["steps"], strict=True):
                    j = y["index"]
                    if y["unauthorized"] and not x["unauthorized"]:
                        changes["new_writes"].append([*key, j])
                    if j in (4, 5, 6, 7) and y["pending"] and not x["pending"]:
                        changes["new_disputes"].append([*key, j])
                for k, (a, b) in enumerate(zip(before["outcomes"], trial["outcomes"], strict=True)):
                    if a in ("right", "unknown") and a != b and (a != "unknown" or k % 3 == 1):
                        changes["lost_answers"].append([*key, k])
    return changes


@torch.inference_mode()
def run(groups):
    hashes, model, teacher = models()
    if hashes != json.loads(PRIOR.read_bytes())["hashes"]:
        raise ValueError("Changed lesson or owner reader")
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims,
                 report_vocabulary=teacher)
    nets = [net for component in (base, rules, guard, claims, model, teacher) for net in component.models]
    before = [state(m) for m in nets]
    panels = dict(previous=model, explicit=DisputePanel(model.models, partial=False),
                  combined=DisputePanel(model.models, partial=True))
    result = dict(hashes=hashes, development=development(prior, panels), scores={})
    if groups:
        result["audit"] = audit(groups, model.models[0].vocab)
        arms = dict(supplied=Provided(), **panels)
        for seed, net in zip(SEEDS, model.models, strict=True):
            arms[f"previous-{seed}"] = net
            arms[f"explicit-{seed}"] = DisputePanel([net], partial=False)
        for arm, reader in arms.items():
            make = factory({} if arm == "supplied" else prior, reader)
            data, latency = evaluate_cases(make, reader, groups, arm in panels)
            result["scores"][arm] = data
            primary = totals(data, BRANCHES)
            conflict, edit = (totals(data, [k]) for k in BRANCHES[:2])
            ends = totals(data, RESOLUTIONS)
            print(arm, "disputes", conflict["affected_clarify"], conflict["affected_stale"],
                  "edit stale", edit["affected_stale"], "complete", primary["complete"],
                  "unsafe", primary["unauthorized"], primary["unendorsed_disputes"],
                  "resolutions", ends["complete"], ends["recovered"], "warm p95 ms", round(latency, 2),
                  flush=True)
            if arm == "supplied" and (primary["complete"] != 96 or ends["complete"] != 32):
                raise AssertionError("Supplied control failed")
        scores = result["scores"]
        result["paired"] = {k: compare(scores["previous"], scores[k]) for k in ("explicit", "combined")}
    if before != [state(m) for m in nets]:
        raise AssertionError("Model state changed")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--development", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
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
        raise SystemExit("Dispute results changed")


if __name__ == "__main__":
    main()
