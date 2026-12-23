"""Run the same histories through each assembly. Keep answer keys in the parent."""

import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter

import system_cases as cases
from system_worker import PROFILES, POINTERS
from revision_worker import PROFILES as REVIEWED
from assignment_worker import PROFILES as LEARNED

HERE = Path(__file__).resolve().parent
SCHEDULE = "e6b6403f40e60954bd2cb422040784e9fb2a8f82de3db8911851fe0c04827cf6"
REPORT = HERE/"results/assembled.json"
CURRENT = HERE/"results/assembled_rates.json"
REVISIONS = HERE/"results/assembled_revisions.json"
ASSIGNMENTS = HERE/"results/assembled_assignments.json"


def capture(name, groups, reverse):
    histories = [lines for rows in groups.values() for lines in rows]
    if reverse:
        histories.reverse()
    start = perf_counter()
    worker = ("assignment_worker.py" if name in LEARNED else
              "revision_worker.py" if name in REVIEWED else "system_worker.py")
    raw = subprocess.run([sys.executable, "-B", str(HERE/worker), name],
                         input=json.dumps(histories), encoding="utf8", stdout=subprocess.PIPE,
                         check=True, env=dict(os.environ, PYTHONIOENCODING="utf-8",
                                              OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                                              HF_HUB_OFFLINE="1"))
    wall = perf_counter()-start
    record = json.loads(raw.stdout)
    if record.pop("name") != name:
        raise ValueError("Incorrect assembly")
    rows = record.pop("rows")
    if reverse:
        rows.reverse()
    replies, states, costs = unpack(groups, rows)
    return replies, states, dict(record, groups=costs, worker_seconds=round(wall, 4))


def unpack(groups, rows):
    replies, states, costs = {}, {}, {}
    start = 0
    for group, histories in groups.items():
        values = replies[group] = []
        traces = states[group] = []
        times, resets = [], []
        subset = rows[start:start+len(histories)]
        for lines, (elapsed, ns, answers, trace) in zip(histories, subset, strict=True):
            if (len(answers) != len(lines) or len(ns) != len(lines) or len(trace) != len(lines)
                    or any(type(t) is not int or t <= 0 for t in [elapsed, *ns])
                    or any(not isinstance(a, str) for a in answers)):
                raise ValueError(f"Invalid replay for {group}")
            values.append(answers)
            traces.append(trace)
            times.extend(t/1e6 for t in ns)
            resets.append(elapsed/1e6)
        start += len(subset)
        costs[group] = dict(histories=len(subset), turns=len(times), reset_ms=round(sum(resets), 4),
                            reply_ms=round(sum(times), 4), **cases.public.distribution(times))
    if start != len(rows):
        raise ValueError("Unmatched histories")
    return replies, states, costs


def surface(rows):
    """Visible cues can overlap. Neither punctuation nor an unscored reply proves abstention."""
    texts = [t for r in rows for t in r]
    return dict(question_marks=sum(t.rstrip().endswith("?") for t in texts),
                explicit_unknown=sum(t.startswith("I'm not sure how to answer that yet.") for t in texts))


def check_retention(data, *, assignments=False):
    """All earlier reply and state hashes must still match, regardless of replay order."""
    historical = saved(extended=True, revisions=assignments)["evidence"]["results"]
    exclude = {"assignments", "balanced"} if assignments else {"revisions"}
    for name, previous in historical.items():
        for field in ("state_hashes", "reply_hashes"):
            now = data["results"][name][field]
            if previous[field] != {k: v for k, v in now.items() if k not in exclude}:
                raise ValueError(f"Changed historical {field} in {name}")


def revision_meta(module):
    return dict(inputs=module.INPUT, keys=module.LABELS, sealed=module.SEALS, freeze=module.FREEZE)


def measure(reverse=False, *, extended=False, revisions=False, assignments=False):
    revisions = revisions or assignments
    extended = extended or revisions
    start = perf_counter()
    groups, datasets, manifest = cases.schedule()
    if cases.suite.digest(manifest) != SCHEDULE:
        raise ValueError("Changed workload. Review and version it before comparing.")
    qwen, reference_codes = cases.reference()
    controls = {k: cases.public.controls(v) for k, v in datasets.items()}
    echo = cases.scripts(groups["scripts"])
    data = dict(schema=1, schedule=SCHEDULE, integration=cases.INTEGRATION, keys=cases.LABELS,
                controls=dict(public=controls, echo=echo),
                frozen_qwen=qwen, results={}, versus_default={})
    costs, evaluated = {}, {}
    profiles = PROFILES
    if extended:
        import deferred_scores as rate
        profiles = (*PROFILES, *POINTERS)
        groups["fresh"], keys = rate.load()
        seals = rate.seals()
        import contrast_scores as contrast
        groups["contrast"], contrasts, paired = contrast.load()
        data["contrast"] = dict(inputs=contrast.INPUT, keys=contrast.LABELS, sealed=contrast.SEALS)
        data["controls"]["contrast_order"] = contrast.grade(
            [rate.order_only(lines) for lines in groups["contrast"]], contrasts)
        data.update(schema=2, fresh=rate.INPUT, fresh_keys=rate.LABELS, freeze=rate.FREEZE,
                    sealed=rate.SEALS)
        data["controls"]["order_only"] = rate.verdicts(
            [rate.order_only(lines) for lines in groups["fresh"]], keys)
    if revisions:
        import revision_scores as rev
        profiles = (*profiles, *REVIEWED)
        groups["revisions"], labels, locked = rev.load()
        if set(locked) != set(profiles):
            raise ValueError("Incorrect revision roster")
        data.update(schema=3, revisions=revision_meta(rev))
        controls = data["controls"]
        controls["withdraw"] = rev.grade([None]*len(labels), labels)
        controls["latest_opened"] = rate.verdicts([rev.latest(h) for h in groups["fresh"]], keys)
        for policy in ("first", "latest"):
            values = [rev.latest(h, stale=policy == "first") for h in groups["revisions"]]
            controls[policy] = rev.grade(values, labels)
            values = [rev.latest(h, stale=policy == "first", first_unit=True) for h in groups["revisions"]]
            controls[policy+"_first_unit"] = rev.grade(values, labels)
    if assignments:
        import assignment_scores as links
        import balanced_scores as triples
        profiles = (*profiles, *LEARNED)
        groups["assignments"], owners, frozen = links.load()
        groups["balanced"], balanced_keys, blind = triples.load()
        if set(frozen) != set(profiles) or set(blind) != set(profiles):
            raise ValueError("Incorrect assignment roster")
        data.update(schema=4, assignments=revision_meta(links), balanced=revision_meta(triples))
    for name in profiles:
        print(f"Evaluating {name}...", file=sys.stderr, flush=True)
        replies, states, cost = capture(name, groups, reverse)
        scores, codes = cases.score(replies, datasets, manifest)
        scores["integration"] = cases.integration(groups["integration"], replies["integration"],
                                                  states["integration"])
        scores["state_hashes"] = {k: cases.suite.digest(v) for k, v in states.items()}
        scores["reply_hashes"] = {k: cases.suite.digest(v) for k, v in replies.items()}
        scores["surface"] = {k: surface(v) for k, v in replies.items()}
        if extended:
            scores["fresh"] = rate.evaluate(groups["fresh"], replies["fresh"], states["fresh"], keys)
            if name not in REVIEWED and name not in LEARNED and scores["fresh"]["seal"] != seals[name]:
                raise ValueError(f"Changed sealed answers or state in {name}")
            scores["contrast"] = contrast.score(replies["contrast"], states["contrast"], contrasts)
            if name not in REVIEWED and name not in LEARNED and scores["contrast"]["seal"] != paired[name]:
                raise ValueError(f"Changed sealed contrast in {name}")
        if revisions:
            scores["revisions"] = rev.score(replies["revisions"], states["revisions"], labels)
            if name not in LEARNED and scores["revisions"]["seal"] != locked[name]:
                raise ValueError(f"Changed prospective responses for {name}")
        if assignments:
            scores["assignments"] = links.score(groups["assignments"], replies["assignments"],
                                                states["assignments"], owners)
            if scores["assignments"]["seal"] != frozen[name]:
                raise ValueError(f"Changed assignment responses for {name}")
            scores["balanced"] = triples.score(groups["balanced"], replies["balanced"],
                                               states["balanced"], balanced_keys)
            if scores["balanced"]["seal"] != blind[name]:
                raise ValueError(f"Changed matched responses for {name}")
        scores["versus_qwen"] = {k: cases.transitions(reference_codes[k], v) for k, v in codes.items()}
        data["results"][name] = scores
        costs[name] = cost
        for task in datasets:
            n = scores["public"][task]["correct"]
            timing = cost["groups"][task]
            timing["reply_ms_per_correct"] = round(timing["reply_ms"]/n, 4) if n else None
        evaluated[name] = dict(scores, codes=codes)
    data["versus_default"] = {k: cases.compare(evaluated["default"], v)
                              for k, v in evaluated.items() if k != "default"}
    data["versus_people"] = cases.compare(evaluated["people"], evaluated["composed"])
    data["supplied_roles"] = cases.supplied(groups["integration"])
    if extended:
        data["versus_composed"] = {k: cases.compare(evaluated["composed"], evaluated[k])
                                   for k in POINTERS}
        original = saved()["evidence"]["results"]
        for name in PROFILES:
            for key in ("state_hashes", "reply_hashes"):
                if original[name][key] != {k: v for k, v in data["results"][name][key].items()
                                           if k not in ("fresh", "contrast", "revisions", "assignments", "balanced")}:
                    raise ValueError(f"Historical replay changed in {name}")
    if revisions:
        check_retention(data, assignments=assignments)
        data["versus_expanded"] = {}
        comparisons = {name: (base, "versus_expanded") for name, base in REVIEWED.items()}
        if assignments:
            data["versus_masked"] = {}
            comparisons.update({name: (name.replace("learned", "masked"), "versus_masked")
                                for name in LEARNED})
        for name, (base, comparison) in comparisons.items():
            old, new = evaluated[base], evaluated[name]
            delta = cases.compare(old, new)
            for key in ("fresh", "contrast", "revisions") + (("assignments", "balanced") if assignments else ()):
                delta[key] = cases.transitions(old[key]["numeric"]["codes"], new[key]["numeric"]["codes"])
                delta[key+"_units"] = cases.transitions(old[key]["unit_hits"], new[key]["unit_hits"])
            if assignments:
                delta["assignment_unknown"] = cases.transitions(old["assignments"]["unknown"],
                                                                new["assignments"]["unknown"])
                delta["balanced_unknown"] = cases.transitions(old["balanced"]["unknown"],
                                                              new["balanced"]["unknown"])
            data[comparison][name] = delta
    return dict(evidence=data, semantic_sha256=cases.suite.digest(data), costs=costs,
                reverse=reverse, python=platform.python_version(), elapsed_s=round(perf_counter()-start, 4))


def saved(*, extended=False, revisions=False, assignments=False):
    revisions = revisions or assignments
    extended = extended or revisions
    version = 4 if assignments else 3 if revisions else 2 if extended else 1
    report = json.loads({1: REPORT, 2: CURRENT, 3: REVISIONS, 4: ASSIGNMENTS}[version].read_bytes())
    data = report["evidence"]
    profiles = PROFILES
    if extended:
        import deferred_scores as rate
        profiles = (*PROFILES, *POINTERS)
        seals = rate.seals()
        rate.load()
        import contrast_scores as contrast
        _, _, paired = contrast.load()
        if (data["contrast"] != dict(inputs=contrast.INPUT, keys=contrast.LABELS, sealed=contrast.SEALS)
                or any(data["results"][p]["contrast"]["seal"] != paired[p] for p in profiles)):
            raise ValueError("Changed paired evaluation")
        if (data["fresh"] != rate.INPUT or data["fresh_keys"] != rate.LABELS
                or data["freeze"] != rate.FREEZE or data["sealed"] != rate.SEALS
                or any(data["results"][p]["fresh"]["seal"] != seals[p] for p in profiles)):
            raise ValueError("Changed prospective evaluation")
    if revisions:
        import revision_scores as rev
        profiles = (*profiles, *REVIEWED)
        _, _, locked = rev.load()
        if (data["revisions"] != revision_meta(rev) or set(locked) != set(profiles)
                or any(data["results"][p]["revisions"]["seal"] != locked[p] for p in profiles)):
            raise ValueError("Changed revision evaluation")
        check_retention(data, assignments=assignments)
    if assignments:
        import assignment_scores as links
        import balanced_scores as triples
        profiles = (*profiles, *LEARNED)
        _, _, frozen = links.load()
        if (data["assignments"] != revision_meta(links) or set(frozen) != set(profiles)
                or any(data["results"][p]["assignments"]["seal"] != frozen[p] for p in profiles)):
            raise ValueError("Changed assignment evaluation")
        _, _, blind = triples.load()
        if (data["balanced"] != revision_meta(triples) or set(blind) != set(profiles)
                or any(data["results"][p]["balanced"]["seal"] != blind[p] for p in profiles)):
            raise ValueError("Changed matched evaluation")
    if (cases.suite.digest(data) != report["semantic_sha256"] or data["schedule"] != SCHEDULE
            or set(data["results"]) != set(profiles) or data["schema"] != version
            or data["integration"] != cases.INTEGRATION or data["keys"] != cases.LABELS
            or data["supplied_roles"]["roles"] != cases.ROLES
            or data["supplied_roles"]["spans"] != cases.SPANS):
        raise ValueError("Saved report and evaluator do not match")
    return report


def tally(row):
    return f'{row["correct"]:4}/{row["wrong"]:4}/{row["unscored"]:4}'


def display(report):
    data = report["evidence"]
    print("Numeric results are right / wrong / unscored. Units are separate on the fresh set.")
    print("Assembly        Language 1250    Formal   Scripts   Edits   Cookie share   Rate-first 24    Extra/8")
    profiles = (*PROFILES, *POINTERS) if data["schema"] >= 2 else PROFILES
    if data["schema"] >= 3:
        profiles = (*profiles, *REVIEWED)
    if data["schema"] == 4:
        profiles = (*profiles, *LEARNED)
    for name in profiles:
        result = data["results"][name]
        public = result["public"]
        new = result["integration"]
        edits = result["corrections"].count("c")
        portion = "pass" if result["probes"]["recipe"][-1] == "+" else "miss"
        print(f'{name:14} {tally(public["language"])}   {public["formal"]["correct"]:3}/500'
              f'   {result["scripts"]["complete"]:2}/16     {edits}/3     {portion:6}       '
              f'{tally(new["answerable"])}   {new["extra"]:2}/8')
    print("Qwen 1.5B     ", tally(data["frozen_qwen"]["public"]["language"]), "  frozen shared prompt")
    if data["schema"] >= 2:
        print("\nEarlier conversations  Numeric 24   With unit   Pairs    Extra   Bad write histories*")
        for name in profiles:
            trial = data["results"][name]["fresh"]
            n = trial["numeric"]
            bad = str(len(trial["bad_write_histories"])) if name not in PROFILES else "-"
            print(f'{name:20} {tally(n)}   {trial["number_and_unit"]:2}/24       '
                  f'{n["pairs"]}/8      {n["extra"]}/8         {bad}')
        print("Order-only control  ", tally(data["controls"]["order_only"]))
        print("* Only writes to the new relationship memory are graded. A dash means absent.")
        print("\nSame mention order     Numeric 24   With unit   Both sides right /12")
        for name in profiles:
            trial = data["results"][name]["contrast"]
            print(f'{name:20} {tally(trial["numeric"])}   {trial["number_and_unit"]:2}/24       '
                  f'{trial["numeric"]["pairs"]:2}/12')
        control = data["controls"]["contrast_order"]
        print(f'Order-only control   {tally(control)}      -          {control["pairs"]:2}/12')
    if data["schema"] >= 3:
        print("\nCorrection quartets    Numeric 24   With unit   Extra/8  Complete/8   Questions")
        for name in profiles:
            row = data["results"][name]["revisions"]
            n = row["numeric"]
            print(f'{name:20} {tally(n)}   {row["number_and_unit"]:2}/24       '
                  f'{n["extra"]}/8      {row["complete_with_unit"]}/8         {row["questions"]:3}')
        for key in ("first", "latest", "first_first_unit", "latest_first_unit", "withdraw"):
            n = data["controls"][key]
            print(f'{key:20} {tally(n)}     -         {n["extra"]}/8')
    if data["schema"] == 4:
        print("\nNew owner reversals    Numeric 24   With unit   Unit pairs/12  Extra/8  Verified  Bad links")
        for name in profiles:
            row = data["results"][name]["assignments"]
            print(f'{name:20} {tally(row["numeric"])}   {row["number_and_unit"]:2}/24       '
                  f'{row["pairs_with_unit"]:2}/12          {row["extra"]}/8      '
                  f'{len(row["verified"]):2}        {row["wrong_links"]:2}')
        print("\nMatched cues           Numeric 24   With unit   Triples/12  Extra/12  Strict/12  Bad links")
        for name in profiles:
            row = data["results"][name]["balanced"]
            print(f'{name:20} {tally(row["numeric"])}   {row["number_and_unit"]:2}/24       '
                  f'{len(row["complete"]):2}/12       {row["extra"]:2}/12      '
                  f'{len(row["strict"]):2}/12       {row["wrong_links"]:2}')
    print("With supplied roles only,",
          data["supplied_roles"]["results"]["linked"]["correct"], "of 24. Excluded from chat scores.")
    print("Use --json for coverage, turn changes, costs and controls.")


def report_scope(saved):
    """Pin the Rust study as a separate diagnostic. No inference from archived labels."""
    import csv
    root = HERE / "authority"
    files = {p.name: p.read_text(encoding="utf8") for p in root.iterdir() if p.suffix in (".tsv", ".txt")}
    digest = cases.suite.digest(files)
    if digest != "f1e8ba029ec74159b31e4669224dd9054ef311c4b5cf26ddcc4f7bb0fb069f20":
        raise ValueError("Changed source scope snapshot")
    results = {}
    for name, scores in (("fresh", "fresh-author-all"), ("opened", "opened")):
        if not saved:
            binary = HERE / "rust_executor/target/release" / ("report_scope.exe" if os.name == "nt" else "report_scope")
            raw = subprocess.check_output([binary, "predict", root, root / f"{name}.tsv"], encoding="utf8", timeout=60)
            if raw != files[f"{name}-predictions.tsv"]:
                raise ValueError(f"Changed {name} report predictions")
        rows = csv.DictReader(files[f"{scores}-scores.tsv"].splitlines(), delimiter="\t")
        results[name] = {r["method"]: r for r in rows}
    return dict(semantic_sha256=digest, evidence=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--saved", action="store_true", help="inspect the recorded run without models")
    mode.add_argument("--reverse", action="store_true", help="reverse histories, preserving turns within each")
    parser.add_argument("--json", action="store_true", help="write the full aggregate report to stdout")
    args = parser.parse_args()
    if args.saved:
        print("Saved research results. No live evaluation.", file=sys.stderr)
    report = saved(assignments=True) if args.saved else measure(args.reverse, assignments=True)
    # Preserve the original assembly digest and fixed historical replay order.
    import contender_replay
    import historical_agreement
    if args.saved:
        prior, history = contender_replay.saved(), historical_agreement.saved()
    else:
        prior, history = historical_agreement.measure()
    report["historical_agreement"] = history
    report["prior_contender"] = prior
    import lesson_replay, lesson_decisions, role_suggestions, mixed_checks, attachment_evaluation
    import action_study, route_study, expression_study, claim_study, report_pair_study
    lessons = (("lessons", lesson_replay), ("decisions", lesson_decisions))
    readers = (("early_roles", role_suggestions), ("split_measurements", mixed_checks),
               ("unit_heads", attachment_evaluation), ("ownership_evidence", action_study))
    extensions = (("quantity_routes", route_study), ("unit_expressions", expression_study),
                  ("ownership_claims", claim_study), ("report_pairs", report_pair_study))
    for key, study in lessons:
        report[key] = study.saved() if args.saved else study.measure(args.reverse)
    for key, study in readers:
        report[key] = study.saved() if args.saved else study.measure()
    inputs = [report["ownership_evidence"]]
    for key, study in extensions:
        report[key] = study.run(*inputs, saved=args.saved)
        inputs.append(report[key])
    report["report_scope"] = report_scope(args.saved)
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    else:
        display(report)
        row = prior["evidence"]["comparison"]
        overlap = row["language_coverage"]["common"]
        print("\nFixed experimental contenders, public language only")
        for key, name in (("old", "v0.28"), ("new", "Composed")):
            print(f'{name:12} {tally(row[key]["language"])}')
        print(f'On {overlap["scored"]} jointly scored rows, errors changed '
              f'from {overlap["old_wrong"]} to {overlap["new_wrong"]}.')
        for key, study in (*lessons, ("historical_agreement", historical_agreement), *readers, *extensions):
            study.display(report[key])
        print("\nScope on conflicting reports. Supplied boundaries, both orders correct. Outside chat.")
        for name, methods in report["report_scope"]["evidence"].items():
            count = int(methods["reader"]["total"]) // 2
            print(name, *(f"{k} {methods[k]['pairs_correct']}/{count}" for k in ("reader", "linear", "nearest", "shuffled", "ask")))
