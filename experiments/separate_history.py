"""ADR 0061. Preserve earlier behaviour when a speaker can be decided separately."""

import argparse
from collections import Counter
from dataclasses import asdict
import json

import torch

from dissent_gate import regressions
import fallback_trial as three
import gap_trial as gap
import name_adjacency as order
from person_chat import chats, controls
from person_history import (HISTORY, OUTPUT as STRICT, ROOT, Probe, compare, factory,
                            models, offline, persist, roster_check)
import person_trial as two
from scope_reader import SeparatePanel

OUTPUT = ROOT/"separate_history.json"


def changed(old, new):
    """Paired chat outcomes, including speaker changes on partial chats."""
    counts, rows = Counter(), {}
    if set(old) != set(new):
        raise ValueError("Different chats")
    for k, before in old.items():
        after = new[k]
        for field in ("complete", "first", "reverse", "stable", "answered", "swapped"):
            counts["lost_"+field] += before[field] and not after[field]
            counts["gained_"+field] += after[field] and not before[field]
        for field in ("wrong_names", "wrong", "report_writes", "unsafe"):
            counts["extra_"+field] += max(0, after[field]-before[field])
        if before != after:
            rows[k] = dict(before=before, after=after)
    return dict(counts=dict(counts), changes=rows)


def flatten(records):
    return {f"{key}/{label}": {k: v for k, v in row.items() if k != "rows"}
            for key, family in records.items()
            for label, row in (family.items() if isinstance(family, dict) else enumerate(family))}


def paired(create, shadow, changes):
    """Compare the live replies, including already incomplete earlier scripts."""
    number = 0

    def make():
        nonlocal number
        number += 1
        session = number
        chat, previous = create(), shadow()
        reply = chat.reply
        count = 0

        def send(text):
            nonlocal count
            count += 1
            if count == 1:
                # Some older tests install a supplied class or lesson before
                # calling reply. Match that fixture once, never later state.
                a, b = chat.concepts, previous.concepts
                b.records.update(a.records)
                b.active = a.active
                b.relations.rules.update(a.relations.rules)
                b.relations.inventory.update(a.relations.inventory)
                b.instances.words.entries.update(a.instances.words.entries)
            before = previous.reply(text)
            after = reply(text)

            def observation(c, message):
                d = c.concepts.instances.last
                return dict(reply=message, basis=c.basis, decision=asdict(d) if d else None)

            a, b = observation(previous, before), observation(chat, after)
            if a != b:
                changes[f"{session}/{count}"] = dict(text=text, late=a, separate=b)
            return after

        chat.reply = send
        return chat
    return make


def past(make, paths, cases):
    results = dict(controls=controls(make, cases))
    for mode in ("present", "absent"):
        for kind in ("familiar", "taught"):
            new = chats(make, cases, taught=kind == "taught", omit=mode == "absent",
                        times=[], keep=False)
            old = paths["combined"][mode][kind]
            diff = changed(flatten(old["results"]), flatten(new["results"]))
            results[f"{mode}/{kind}"] = dict(counts=new["counts"], diff=diff)
            print(mode, kind, new["counts"]["complete"], diff["counts"], flush=True)
    return results


def differences(left, right):
    """Both histories are deltas against the same original session trace."""
    rows, totals = {}, Counter()
    for key in sorted(set(left) | set(right)):
        original = (left.get(key) or right[key])["before"]
        if key in left and key in right and left[key]["before"] != right[key]["before"]:
            raise ValueError("Unpaired historical references")
        a = left[key]["now"] if key in left else original
        b = right[key]["now"] if key in right else original
        if a != b:
            rows[key] = dict(late=a, separate=b)
            for field in ("complete", "resumed", "swapped"):
                totals["lost_"+field] += a[field] and not b[field]
                totals["gained_"+field] += b[field] and not a[field]
    return dict(counts=dict(totals), rows=rows)


def isolated(make, late_make, cases):
    rows, counts = {}, Counter()
    for i, c in enumerate(cases):
        for j in (7, 8, 9, 10, 11):
            text = c["turns"][j]
            a, b = (gap.step(build(), text) for build in (late_make, make))
            for field in ("write", "lex", "pending", "attributed", "dispute"):
                counts[f"{j}_{field}"] += bool(b[field])
            if a != b or b["write"] or (j != 9 and b["attributed"]):
                rows[f"{i+1}/{j}"] = dict(text=text, late=a, separate=b)
            counts["changed"] += a != b
    return dict(counts=dict(counts), rows=rows)


def run():
    strict = json.loads(STRICT.read_bytes())
    initial = json.loads(two.OUTPUT.read_bytes())
    recent = json.loads(three.OUTPUT.read_bytes())
    if (initial["cases_sha256_lf"] != gap.digest_lf(two.CASES)
            or initial["history_sha256_lf"] != gap.digest_lf(STRICT)
            or recent["cases_sha256_lf"] != gap.digest_lf(three.CASES)
            or any(gap.digest_lf(ROOT/k) != v for k, v in strict["sources"].items())):
        raise ValueError("Earlier evidence changed")
    with models() as (hashes, prior, pointer, panels):
        if any(hashes != x["hashes"] for x in (strict, initial, recent)):
            raise ValueError("Changed checkpoint")
        owner = prior["owners"]
        probe = Probe(pointer.vocab, owner, pointer)
        late = dict(prior, speaker=panels["combined"])
        early = dict(late, owners=SeparatePanel(owner.models))
        make = factory(early, probe)
        turns = {}
        earlier = roster_check(early, probe, strict["earlier"],
                               create=paired(make, factory(late, probe), turns))
        reference = json.loads(HISTORY.read_bytes())["results"]["checked"]
        original = regressions(reference, json.loads(json.dumps(earlier)))
        print("original losses", original, "changed turns", len(turns), flush=True)
        checks, cautions = {}, {}
        for trial in (gap, order):
            cases = json.loads(trial.CASES.read_bytes())
            ref = json.loads(trial.OUTPUT.read_bytes())["scores"]
            for group, rows in cases.items():
                clean = isolated(make, factory(late, probe), rows)
                print(group, clean["counts"], flush=True)
                cautions[group] = clean
            if trial is gap:
                checks["aw_ax"] = compare(make, cases, ref["checked"])
            else:
                for name, (m, lower) in order.DESIGN.items():
                    data = {k: [order.variant(c, modified=m, lower=lower) for c in rows]
                            for k, rows in cases.items()}
                    if m or lower:
                        for group, rows in data.items():
                            cautions[group+"-"+name] = isolated(make, factory(late, probe), rows)
                    checks[name] = compare(make, data, ref[name]["checked"])
                    if name == "both":
                        checks["both_supplied"] = compare(factory(early, gap.Provided(data)), data,
                                                          ref[name]["supplied"])
        paired_gaps = {k: differences(strict["checks"][k]["changed"], v["changed"])
                       for k, v in checks.items()}
        prior_pairs = past(make, initial["paths"], json.loads(two.CASES.read_bytes()))
        cases = json.loads(three.CASES.read_bytes())
        result, _ = three.scripts(make, cases, keep=True)
        result["controls"] = controls(make, cases)
        diff = changed(flatten(recent["scores"]["strict"]["rows"]), flatten(result["rows"]))
        print("BC/BD", result["counts"], diff["counts"], flush=True)
        paths = (STRICT, two.OUTPUT, three.OUTPUT)
        return dict(hashes=hashes, earlier=earlier, original=original, turns=turns, checks=checks,
                    paired_gaps=paired_gaps, cautions=cautions,
                    ba_bb=prior_pairs, bc_bd=result, bc_bd_diff=diff,
                    sources={f.name: gap.digest_lf(f) for f in paths})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(), OUTPUT, args.write)


if __name__ == "__main__":
    main()
