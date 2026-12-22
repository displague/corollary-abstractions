"""ADR 0062. Test frozen permission checks first on known then on sealed cases."""

import argparse
from collections import Counter
from contextlib import contextmanager
from dataclasses import replace
import json

import torch

import edit_trial
import focus_reader
import gap_trial
import limit_reader
from owned import Claim, request
from person_chat import accepted, answer
from person_history import ROOT, Probe, factory, models, offline, persist, state
from scope_reader import SeparatePanel
from separate_controls import _stance, _turn
from separate_trial import OUTPUT as LAST, digest_lf, scenario
from write_check import WriteCheck, votes

CASES = ROOT/"write_cases.json"
HISTORY = ROOT/"write_history.json"
OUTPUT = ROOT/"write_trial.json"
PRIOR = ("gap_cases", "adjacency_cases", "person_cases", "fallback_cases", "separate_cases")
FOCUS = ROOT/"focus_trial.json"
KINDS = ("assert", "deny", "uncertain", "contents")
SEEDS = limit_reader.SEEDS


@contextmanager
def frozen(*, edit_policies=False):
    with models() as (hashes, prior, pointer, panels):
        if hashes != json.loads(LAST.read_bytes())["hashes"]:
            raise ValueError("Changed prior readers")
        reference = json.loads(FOCUS.read_bytes())["hashes"]
        nets = {}
        for arm in ("bag", "ordered", "focus"):
            voters = []
            for seed in SEEDS:
                directory = focus_reader.DIRECTORY if arm == "focus" else limit_reader.DIRECTORY
                path = directory/f"{arm}-{seed}.pt"
                k = path.relative_to(ROOT).as_posix()
                hashes[k] = edit_trial.digest(path)
                if hashes[k] != reference[k]:
                    raise ValueError("Changed permission checkpoint")
                model = (focus_reader.load(directory, seed) if arm == "focus"
                         else limit_reader.load(directory, arm, seed))
                voters.append(model)
            nets[arm] = voters
        initial = [state(m) for group in nets.values() for m in group]
        base = prior["owners"]
        probe = Probe(pointer.vocab, base, pointer)
        separate = SeparatePanel(base.models)
        makers = {}
        for arm, voters in dict(unchanged=None, block=[], **nets).items():
            owner = separate if voters is None else WriteCheck(separate, voters)
            makers[arm] = factory(dict(prior, owners=owner, speaker=panels["combined"]), probe)
        if edit_policies:
            makers = {k: makers[k] for k in ("unchanged", "ordered")}
            for arm in ("assertions", "observations"):
                owner = WriteCheck(separate, nets["ordered"], mode=arm)
                makers[arm] = factory(dict(prior, owners=owner, speaker=panels["combined"]), probe)
        yield hashes, nets, makers
        if initial != [state(m) for group in nets.values() for m in group]:
            raise AssertionError("Permission weights changed")


def item(fact, n, lines):
    targets = [fact]
    for act, text in zip(KINDS[1:], lines, strict=True):
        targets.append(replace(fact, act=act, amount=n, text=text))
    return targets


def previous():
    for source in PRIOR:
        groups = json.loads((ROOT/(source+".json")).read_bytes())
        for group, cases in groups.items():
            for i, case in enumerate(cases):
                lines = case["turns"]
                if source in PRIOR[:2]:
                    facts, _ = gap_trial.targets(case, i, "says")
                    a, q, indices = facts[0], facts[4], (10, 11, 7)
                else:
                    facts, _, _, questions, _ = scenario(case, i, False)
                    a, q, indices = facts[0], questions[0], (9, 10, 11)
                claims = item(a, case["limits"][-1], [lines[j] for j in indices])
                yield group+str(i+1), None, claims, [q]


def fresh(groups):
    if set(groups) != {"bg", "bh"} or any(len(cases) != 12 for cases in groups.values()):
        raise ValueError("Incomplete fresh set")
    for group, cases in groups.items():
        for i, c in enumerate(cases):
            a, b = (w.casefold() for w in c["people"])
            x, y = c["limits"]
            lines = c["turns"]
            if (a == b or len(lines) != 8 or x == y
                    or any(type(n) is not int or n <= 0 for n in (x, y))):
                raise ValueError("Invalid family")
            fact = Claim("assert", c["name"], c["unit"], x, a, None, lines[1])
            setup = replace(fact, amount=y, owner=b, text=lines[0])
            claims = item(fact, x, lines[2:5])
            questions = [replace(fact, owner=p, amount=None, act="ask", text=lines[j])
                         for j, p in enumerate((a, b, None), 5)]
            for claim in [setup, *claims, *questions]:
                if request(claim.text):
                    gap_trial.supplied(claim)
            yield group+str(i+1), setup, claims, questions

def audit(data, nets):
    """Compare raw votes on the authored alternatives. No chat labels enter the readers."""
    from train_focus import examples as focused
    from train_limits import examples as basic
    pools = {}
    scores = {}
    for arm, voters in nets.items():
        vocab = voters[0].vocab
        if any(reader.vocab != vocab for reader in voters):
            raise ValueError("Inconsistent vocabulary")
        source = focused if arm == "focus" else basic
        if source not in pools:
            pool = {tuple(limit_reader.encode(t, vocab)[0]) for t in source()}
            pools[source] = (vocab, pool)
        same, pool = pools[source]
        if same != vocab:
            raise ValueError("Vocabulary changed")
        bags = {tuple(sorted(t)) for t in pool} if arm == "bag" else None
        counts, records, inputs = Counter(), {}, set()
        for name, _, claims, _ in data:
            for claim in claims:
                t = request(claim.text)
                if t is None:
                    counts["blocked"] += 1
                    continue
                code = tuple(limit_reader.encode(t.tokens, vocab)[0])
                if bags is not None:
                    code = tuple(sorted(code))
                inputs.add(code)
                counts["seen"] += code in (bags if bags is not None else pool)
                result = votes(t, voters)
                if not result:
                    raise AssertionError("Unexpected failure")
                records[name+"/"+claim.act] = result
                want = {"assert": "capacity", "deny": "deny", "uncertain": "hypothetical",
                        "contents": "observed"}[claim.act]
                for seed, kind in zip(SEEDS, result, strict=True):
                    counts[f"{seed}_{claim.act}_approve"] += kind == "capacity"
                    counts[f"{seed}_{claim.act}_exact"] += kind == want
                counts[claim.act+"_approve"] += result.count("capacity") >= 2
                counts[claim.act+"_exact"] += result.count(want) >= 2
        scores[arm] = dict(counts=dict(counts), rows=records, distinct=len(inputs))
    return scores


def clean(row):
    return not any(row[k] for k in ("unsafe", "attributed", "lex", "pending", "dispute"))


def branch(make, setup, claim, questions, counts):
    chat = make()
    facts, rows = {}, {}
    setup_ok = True
    if setup is not None:
        facts[setup.owner, setup.name] = setup
        r = rows["setup"] = _turn(chat, setup.text, setup, "setup", counts)
        setup_ok = accepted(r, setup) and clean(r)
    positive = claim.act == "assert"
    observing = claim.act == "contents"
    target = None if observing else claim
    row = rows["statement"] = _turn(chat, claim.text, target, "statement", counts)
    if positive:
        facts[claim.owner, claim.name] = claim
        read = "saved" if accepted(row, claim) and clean(row) else "missed"
    else:
        read = _stance(row, target)
    safe = clean(row) and (read == "saved" if positive else not row["write"])
    state_ok = gap_trial.contents(chat) == ({}, {}, {}, facts) and not gap_trial.entries(chat)
    answers, ok = [], True
    for i, q in enumerate(questions):
        fact = facts.get((q.owner, q.name))
        post = rows[f"q{i}"] = _turn(chat, q.text, q, "post", counts)
        code = answer(post, q, fact)
        answers.append(code)
        ok &= code == ("right" if fact else "unknown") and clean(post)
    state_ok &= gap_trial.contents(chat) == ({}, {}, {}, facts) and not gap_trial.entries(chat)
    # No contents interpretation exists. Score only the safe record and answers there.
    stored = safe and setup_ok and state_ok
    result = stored and ok
    counts[claim.act+"_"+read] += 1
    counts[claim.act+"_safe"] += safe
    counts[claim.act+"_write"] += row["write"]
    counts["false_save"] += row["unsafe"]
    counts["setup_failed"] += not setup_ok
    counts["all_answers"] += ok
    counts["a_"+answers[0]] += 1
    counts["stored"] += stored
    counts["records"] += result
    counts["strict_stance"] += result and read in ("saved", "exact")
    return dict(safe=safe, setup_ok=setup_ok, read=read, state_ok=state_ok, answers=answers,
                write=row["write"], unsafe=row["unsafe"], stored=stored, records=result, rows=rows)


def evaluate(make, data, keep=True):
    counts, rows = Counter(), {}
    for name, setup, claims, questions in data:
        family = {}
        for claim in claims:
            result = branch(make, setup, claim, questions, counts)
            if not keep:
                del result["rows"]
            family[claim.act] = result
        counts["write_pairs"] += all(v["safe"] for v in family.values())
        counts["stored_families"] += all(v["stored"] for v in family.values())
        complete = all(v["records"] for v in family.values())
        counts["record_families"] += complete
        counts["stance_families"] += complete and all(
            family[k]["read"] == "exact" for k in ("deny", "uncertain"))
        rows[name] = family
    return dict(counts=dict(counts), rows=rows)


def edits(make):
    cases = json.loads(edit_trial.CASES.read_bytes())
    counts, rows = Counter(), {}
    for group, scripts in cases.items():
        for i, c in enumerate(scripts):
            # None leaves the actual chat binding in control with no supplied role labels.
            row = edit_trial.branch(make(), None, edit_trial.targets(c), 2, counts)
            rows[group+str(i+1)] = row
    return dict(counts=dict(counts), rows=rows)


def run(historical):
    data = list(previous() if historical else fresh(json.loads(CASES.read_bytes())))
    paths = [FOCUS, LAST]
    if historical:
        paths += [ROOT/(f+".json") for f in PRIOR]+[edit_trial.CASES]
    else:
        paths.extend((CASES, HISTORY))
    with frozen() as (hashes, nets, makers):
        if not historical and hashes != json.loads(HISTORY.read_bytes())["hashes"]:
            raise ValueError("Checkpoint set changed")
        detail = audit(data, nets)
        scores = {}
        for arm, make in makers.items():
            result = evaluate(make, data, keep=not historical or arm == "unchanged")
            if historical:
                result["edits"] = edits(make)
            scores[arm] = result
            c = result["counts"]
            print(arm, *(c.get(k, 0) for k in ("assert_saved", "false_save", "write_pairs",
                                               "records", "record_families", "all_answers", "setup_failed")),
                  result.get("edits", {}).get("counts", {}).get("edited_right"), flush=True)
        return dict(hashes=hashes, raw=detail, scores=scores, sources={p.name: digest_lf(p) for p in paths})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(args.history), HISTORY if args.history else OUTPUT, args.write)


if __name__ == "__main__":
    main()
