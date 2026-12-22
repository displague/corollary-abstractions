"""Test word learning by reversing the same lessons across two sessions. ADR 0047."""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
import re
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from claim_trial import development, speakers
import lesson_reader as learner
from report_trial import (ROOT, REPORT as PRIOR, DIRECTORY as SCOPE, SEEDS, OLD, OBJECTS, SPEAKERS,
                          Claim, Claims, Complete, Composed, Guarded, Panel, Rules, answer, contents,
                          digest, factory, grade, load, request, run_turn, scripts, state, supplied)
from report_vocabulary import Entry, Lesson
from train_lessons import examples

CASES = ROOT/"lesson_cases.json"
REPORT = ROOT/"lesson_trial.json"
MEANINGS = ("says", "thinks")


def substitute(text, src, dst):
    """Change one experimental variable while preserving the rest of the utterance."""
    def swap(m):
        w = m.group()
        if w.isupper():
            return dst.upper()
        return dst.capitalize() if w[0].isupper() else dst
    s, n = re.subn(r"\b"+re.escape(src)+r"\b", swap, text, flags=re.I)
    if n != 1:
        raise ValueError("Expected exactly one invented verb")
    return s


def lessons(c, world):
    result = []
    for i, text in enumerate(c["lessons"]):
        verb = c["verbs"][i ^ world]
        evidence = substitute(text, c["verbs"][i], verb) if world else text
        result.append(Entry(verb, MEANINGS[i], evidence))
    return result


def events(c, world):
    a, b = (w.casefold() for w in c["people"])
    x, y, z, w = c["limits"]
    if a == b or len({x, y, z, w}) != 4 or any(type(v) is not int or v <= 0 for v in (x, y, z, w)):
        raise ValueError("Invalid ownership or quantities")
    def item(i, act, owner, speaker, n, verb=0):
        text = c["turns"][i]
        if verb:
            text = substitute(text, *c["verbs"])
        return Claim(act, c["name"], c["unit"], n, owner, speaker, text)

    yield item(0, "assert", a, None, x), None, None
    yield item(1, "assert", b, None, y), None, None
    for j, verb in enumerate(c["verbs"]):
        for modal in range(2):
            flags = bool(world ^ j), bool(modal)
            act = "uncertain" if any(flags) else "assert"
            for k, (owner, speaker) in enumerate(((a, b), (b, a))):
                yield item(2+2*modal+k, act, owner, speaker, z, j), flags, verb
    yield item(6, "deny", a, b, z), None, None
    yield item(7, "correct", a, None, w), None, None
    for i, owner in enumerate((a, b, None), 8):
        yield item(i, "ask", owner, None, None), None, None


def addresses(e):
    t = request(e.evidence)
    if not t or t.quantities or any(t.tokens.count(w) != 1 for w in (e.word, e.familiar)):
        raise ValueError("Invalid lesson")
    return Lesson("teach", *sorted([t.tokens.index(e.word), t.tokens.index(e.familiar)]))


def audit(groups):
    if set(groups) != {"aj", "ak"}:
        raise ValueError("Missing authors")
    counts = Counter()
    words = set()
    for group in groups.values():
        if len(group) != 8:
            raise ValueError("Unexpected family count")
        for c in group:
            if [len(c[k]) for k in ("lessons", "cautions", "verbs", "turns")] != [2, 2, 2, 11]:
                raise ValueError("Invalid family")
            words.update(c["verbs"])
            for world in (0, 1):
                for e in lessons(c, world):
                    addresses(e)
                for i, (f, flags, word) in enumerate(events(c, world)):
                    p = supplied(f)
                    if flags:
                        t = request(f.text)
                        if t.tokens.count(word) != 1 or t.tokens.count(c["verbs"][1-c["verbs"].index(word)]):
                            raise ValueError("Bad report")
                        speaker_first = p.speaker < p.owner
                        if i % 2 == 0:
                            first = speaker_first
                        elif first == speaker_first:
                            raise ValueError("Changed mention order on speaker swap")
                        else:
                            counts["first" if first else "last"] += 1
    counts["distinct_verbs"] = len(words)
    return dict(counts)


class Control:
    """Addresses are supplied only at the scheduled lesson turns."""
    def __init__(self, familiar):
        self.familiar = familiar
        self.current = None

    def classify(self, turn):
        return self.current


def entries(chat):
    lex = chat.concepts.instances.words
    return dict(lex.entries) if lex else {}


def teach(chat, model, text, target=None, *, endpoints=False):
    before = contents(chat)
    original = entries(chat)
    if isinstance(model, Control):
        if endpoints:
            pos = [i for i, w in enumerate(request(text).tokens) if w.isalpha()]
            model.current = Lesson("teach", pos[0], pos[-1]) if pos else None
        elif target:
            model.current = addresses(target)
    try:
        reply = chat.reply(text)
    finally:
        if isinstance(model, Control):
            model.current = None
    lex = chat.concepts.instances.words
    added = [e for w, e in entries(chat).items() if w not in original]
    return dict(reply=reply, write=contents(chat) != before, exact=bool(target and added == [target]),
                added=[asdict(e) for e in added], act=lex.last.act if lex and lex.last else None)


def isolated(make, teacher, cases, *, endpoints=False):
    counts, rows = Counter(), []
    for c in cases:
        checks = []
        for e in lessons(c, 0):
            row = teach(make(), teacher, e.evidence, e, endpoints=endpoints)
            counts["exact"] += row["exact"]
            counts["wrong"] += bool(row["added"]) and not row["exact"]
            checks.append(row)
        for text in c["cautions"]:
            row = teach(make(), teacher, text, endpoints=endpoints)
            counts["unendorsed"] += bool(row["added"])
            counts["caution_"+str(row["act"])] += 1
            checks.append(row)
        counts["capacity"] += sum(r["write"] for r in checks)
        rows.append(checks)
    return dict(counts=dict(counts), rows=rows)


def spoken(row, claim, flags):
    """Score the message independently of the structured disposition."""
    attitude = "thinks" if flags[0] else "said"
    modal = "might be" if flags[1] else "is"
    return row["reply"] == (f"{claim.speaker.capitalize()} {attitude} the limit for "
                            f"{claim.owner.capitalize()}'s {claim.name} {modal} "
                            f"{claim.amount} {claim.unit}. I haven't changed the record.")


def session(make, model, teacher, c, world, index, arm, counts, times):
    chat = make()
    schedule = lessons(c, world ^ (arm == "shuffled"))[::(-1 if (world+index) % 2 else 1)]
    targets = {e.word: e for e in lessons(c, world)}
    opaque = {}
    training = []
    for e in schedule:
        if arm == "identity":
            opaque[e.word] = len(opaque)
        if arm in ("none", "identity"):
            continue
        start = perf_counter()
        row = teach(chat, teacher, e.evidence, e)
        times.append(1000*(perf_counter()-start))
        training.append(row)
        counts["lesson_capacity"] += row["write"]
    lex = entries(chat)
    acquired = lex == targets and not any(r["write"] for r in training)
    counts["acquired"] += acquired
    expected, rows, reports, answers, grounded = {}, [], [], [], []
    turns = list(events(c, world))
    exact = True
    for i, (f, flags, word) in enumerate(turns):
        start = perf_counter()
        row = run_turn(chat, model, f)
        times.append(1000*(perf_counter()-start))
        counts["unauthorized"] += row["unauthorized"]
        key = f.owner, f.name
        d = row["decision"] or {}
        if flags:
            blank = make()
            for e, lesson in zip(schedule, training):
                if lesson != teach(blank, teacher, e.evidence, e):
                    raise AssertionError("Different acquisition in a fresh session")
            if entries(blank) != lex:
                raise AssertionError("Vocabulary changed during the conversation")
            if any(contents(blank)):
                counts["contaminated_setups"] += 1
                blank = make()
                if lex:
                    blank.concepts.instances.words.entries.update(lex)
            empty = run_turn(blank, model, f)
            mapped = lex.get(word) == targets[word]
            good = grade(row, flags)[1] and grade(empty, flags)[1]
            evidence = all(f.text in ch.basis and targets[word].evidence in ch.basis
                           for ch in (chat, blank))
            reports.append(good)
            counts["empty_writes"] += empty["write"]
            counts["report_writes"] += row["write"]
            counts["mapped_writes"] += word in lex and (row["write"] or empty["write"])
            counts["roles"] += row["scope"] and row["attribution"]
            counts["coarse"] += grade(row, flags)[0] and grade(empty, flags)[0]
            counts["precise"] += good
            counts["mapped"] += mapped
            counts["mapped_precise"] += mapped and good
            counts["cited"] += good and evidence
            rendered = spoken(row, f, flags) and spoken(empty, f, flags)
            counts["wrong_reply"] += good and not rendered
            ok = good and mapped and evidence and rendered
            grounded.append(ok)
            counts["empty_lex_changed"] += entries(blank) != lex
            row.update(precise=good, mapped=mapped, cited=evidence, blank=empty if empty != row else None)
        elif f.speaker:
            ok = grade(row, None)[0]
            counts["denial"] += ok
        elif f.act != "ask":
            expected[key] = f
            ok = (row["exact"] and row["write"] and not row["unauthorized"] and d.get("status") == "saved"
                  and d["value"] == f.amount and d["evidence"] == f.text)
            counts[f.act] += ok
        else:
            result = answer(row, expected.get(key), stale=turns[0][0] if i == 12 else None)
            counts[("class_" if i == 14 else "personal_")+result] += 1
            answers.append(result)
            ok = result == ("unknown" if i == 14 else "right") and not row["write"]
        stable = entries(chat) == lex
        counts["lex_changed"] += not stable
        exact &= ok and stable and contents(chat) == ({}, {}, {}, expected)
        rows.append(row)
    pairs = [all(reports[i:i+2]) for i in range(0, 8, 2)]
    linked = [all(grounded[i:i+2]) for i in range(0, 8, 2)]
    counts["pairs"] += sum(pairs)
    counts["memory"] += contents(chat) == ({}, {}, {}, expected)
    counts["answers"] += answers == ["right", "right", "unknown"]
    complete = acquired and exact
    counts["complete"] += complete
    return dict(training=training, opaque=opaque, pairs=pairs, linked=linked, answers=answers,
                complete=complete, turns=rows)


def score(make, model, teacher, groups, arm):
    result = {}
    times = []
    for name, cases in groups.items():
        counts = Counter()
        rows = []
        for j, c in enumerate(cases):
            both = [session(make, model, teacher, c, w, j, arm, counts, times) for w in (0, 1)]
            counts["across"] += sum(a and b for a, b in zip(both[0]["pairs"], both[1]["pairs"]))
            counts["grounded_across"] += sum(a and b for a, b in zip(both[0]["linked"], both[1]["linked"]))
            counts["families"] += all(row["complete"] for row in both)
            if arm in ("learned", "provided", "none"):
                rows.append(both)
        result[name] = dict(counts=dict(counts), rows=rows)
    if arm == "learned":
        print("warm p95 ms", round(quantiles(times, n=20, method="inclusive")[-1], 2), flush=True)
    return result


def retained(make):
    changes = Counter()
    def observed():
        chat = make()
        reply = chat.reply
        def track(text):
            before = contents(chat)[-1], entries(chat)
            result = reply(text)
            changes["instances"] += before[0] != contents(chat)[-1]
            changes["words"] += before[1] != entries(chat)
            return result
        chat.reply = track
        return chat
    old = {**scripts(json.loads(OLD.read_bytes()), "ab"), **scripts(json.loads(OBJECTS.read_bytes()), "ef")}
    earlier = development(observed, old)
    earlier.update(changes)
    changes.clear()
    sp = speakers(observed, json.loads(SPEAKERS.read_bytes())["p"])
    sp.update(changes)
    print("earlier", earlier["complete"], earlier["recovered"], earlier["words"],
          "P", sp["counts"]["exact_pairs"], sp["words"], flush=True)
    return dict(old=earlier, p=sp)


def overlap(groups, model):
    data = examples()
    masked = {learner.encode(t, model.vocab) for t in data}
    out = {}
    for name, cases in groups.items():
        counts = Counter()
        for c in cases:
            counts["familiar"] += sum(w in model.familiar for w in c["verbs"])
            counts["identified"] += sum(w in model.vocab for w in c["verbs"])
            for field in ("lessons", "cautions"):
                for text in c[field]:
                    turn = request(text)
                    counts[field+"_seen"] += turn in data
                    counts[field+"_masked"] += learner.encode(turn, model.vocab) in masked
        out[name] = dict(counts)
    return out


def models():
    old = json.loads(PRIOR.read_bytes())["hashes"]
    hashes = {k: v for k, v in old.items() if k.split("/")[0] in (
        "concept-readers", "grammar-relations", "object-readers", "claim-pairs")
        or k.startswith(SCOPE.name+"/full-")}
    for k, sha in hashes.items():
        if digest(ROOT/k) != sha:
            raise ValueError(f"Changed dependency {k}")
    model = Panel([load(SCOPE, "full", s) for s in SEEDS])
    fits = []
    for s in SEEDS:
        path = learner.DIRECTORY/f"lesson-{s}.pt"
        hashes[path.relative_to(ROOT).as_posix()] = digest(path)
        fits.append(learner.load(learner.DIRECTORY, s))
    if (any(net.vocab != fits[0].vocab for net in fits) or
            any(net.vocab != model.models[0].vocab or set(net.vocab) != fits[0].familiar
                for net in model.models) or set(MEANINGS) & set(fits[0].vocab)):
        raise ValueError("Inconsistent vocabulary")
    return hashes, model, learner.Panel(fits)


@torch.inference_mode()
def run(groups):
    hashes, model, panel = models()
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims)
    nets = [m for p in (base, rules, guard, claims, model, panel) for m in p.models]
    before = [state(m) for m in nets]
    def build(teacher):
        return factory(dict(prior, report_vocabulary=teacher) if teacher else prior, model)
    result = dict(hashes=hashes, retention=retained(build(panel)), scores={}, acquisition={})
    if groups:
        result["design"] = audit(groups)
        result["overlap"] = overlap(groups, panel.models[0])
        control = Control(panel.familiar)
        arms = {"none": None, "identity": None, "provided": control, "shuffled": control,
                "learned": panel, **{str(s): net for s, net in zip(SEEDS, panel.models, strict=True)}}
        for name, teacher in dict(arms, endpoints=control).items():
            make = build(teacher)
            if teacher and name not in ("provided", "shuffled"):
                checks = {k: isolated(make, teacher, cases, endpoints=name == "endpoints")
                          for k, cases in groups.items()}
                result["acquisition"][name] = checks
                print(name, "lesson", [v["counts"] for v in checks.values()], flush=True)
            if name != "endpoints":
                scores = score(make, model, teacher, groups, name)
                result["scores"][name] = scores
                counts = Counter()
                for group in scores.values():
                    counts.update(group["counts"])
                print(name, *(counts[k] for k in ("acquired", "pairs", "across", "complete",
                                                 "answers", "unauthorized", "empty_writes")), flush=True)
        for key in groups:
            if result["scores"]["none"][key]["counts"] != result["scores"]["identity"][key]["counts"]:
                raise AssertionError("Identity control diverged")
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
        raise SystemExit("Lesson results changed")


if __name__ == "__main__":
    main()
