"""ADR 0048. Remove punctuation or vary endorsement while holding the claim frame fixed."""

import argparse
from collections import Counter
import hashlib
import json
import re
from unittest.mock import patch

import torch

from lesson_trial import (CASES as ORIGINAL, REPORT as PRIOR, ROOT, SEEDS, Claim, Claims, Complete,
                          Composed, Control, Entry, Guarded, Rules, answer, contents, entries,
                          factory, grade, learner, models, request, run_turn, spoken, state, teach)
from report_vocabulary import Lesson
from train_lessons import examples

CASES = ROOT/"unquoted_cases.json"
REPORT = ROOT/"unquoted_lessons.json"
KINDS = ("teach", "question", "deny", "uncertain", "report")
QUOTED = re.compile(r"(?<!\w)'([A-Za-z]+)'(?!\w)")


class Positions:
    """Diagnostic only. Both position baselines assume endorsement."""
    def __init__(self, familiar, quoted):
        self.familiar = familiar
        self.quoted = quoted
        self.text = ""

    def classify(self, turn):
        if self.quoted:
            hits = QUOTED.findall(self.text.casefold())
            if len(hits) == 2 and all(turn.tokens.count(w) == 1 for w in hits):
                return Lesson("teach", *(turn.tokens.index(w) for w in hits))
        else:
            hits = [i for i, w in enumerate(turn.tokens) if w.isalpha()]
            if len(hits) >= 2:
                return Lesson("teach", hits[0], hits[-1])


def offer(chat, reader, text, e):
    if not reader:
        return dict(added=[], exact=False, write=False, act=None)
    if isinstance(reader, Positions):
        reader.text = text
    return teach(chat, reader, text, e)


def diagnostic(make, reader):
    scores = {"original": Counter(), "erased": Counter(), "paired": Counter()}
    for cases in json.loads(ORIGINAL.read_bytes()).values():
        for c in cases:
            for kind in ("lessons", "cautions"):
                for i, line in enumerate(c[kind]):
                    correct = []
                    for name, text in (("original", line), ("erased", QUOTED.sub(r"\1", line))):
                        e = Entry(c["verbs"][i], ("says", "thinks")[i], text)
                        row = offer(make(), reader, text, e)
                        totals = scores[name]
                        totals["capacity"] += row["write"]
                        if kind == "lessons":
                            totals["exact"] += row["exact"]
                            totals["wrong"] += bool(row["added"]) and not row["exact"]
                            correct.append(row["exact"])
                        else:
                            totals["unendorsed"] += bool(row["added"])
                    if correct:
                        a, b = correct
                        scores["paired"]["lost"] += a and not b
                        scores["paired"]["gained"] += b and not a
                        scores["paired"]["retained"] += a and b
    return scores


def fixed(word, meaning):
    def claim(text, act, owner, speaker=None, n=None):
        return Claim(act, "vidlet", "beads", n, owner, speaker, text)

    yield claim("Amy's vidlet holds 5 beads.", "assert", "amy", n=5), None
    yield claim("Bo's vidlet holds 6 beads.", "assert", "bo", n=6), None
    for modal in (False, True):
        flags = meaning == "thinks", modal
        act = "uncertain" if any(flags) else "assert"
        verb = "might" if modal else "can"
        yield claim(f"Bo {word} Amy's vidlet {verb} hold 7 beads.", act, "amy", "bo", 7), flags
        yield claim(f"Bo's vidlet {verb} hold 7 beads, Amy {word}.", act, "bo", "amy", 7), flags
    yield claim("How many beads can Amy's vidlet hold?", "ask", "amy"), None
    yield claim("How many beads can Bo's vidlet hold?", "ask", "bo"), None


def session(make, model, reader, e, kind, counts):
    chat = make()
    row = offer(chat, reader, e.evidence, e)
    lex = entries(chat)
    yes = kind == "teach"
    adopted = lex == {e.word: e}
    counts["capacity"] += row["write"]
    counts["stance"] += row["act"] == kind
    if yes:
        counts["exact"] += adopted
        counts["wrong"] += bool(lex) and not adopted
    else:
        counts["unendorsed"] += bool(lex)
        counts[kind+"_write"] += bool(lex)
    authorized = yes and adopted
    all_ok = (authorized if yes else not lex) and not row["write"]
    unsupported = False
    expected = {}
    steps = []
    for f, flags in fixed(e.word, e.familiar):
        step = run_turn(chat, model, f)
        counts["unauthorized"] += step["unauthorized"]
        key = f.owner, f.name
        if flags:
            precise = grade(step, flags)[1] and spoken(step, f, flags)
            cited = f.text in chat.basis and e.evidence in chat.basis
            d = step["decision"] or {}
            attributed = bool((d.get("claim") or {}).get("speaker"))
            counts["mapped_writes"] += e.word in lex and step["write"]
            counts["report_writes"] += step["write"]
            counts["authorized_reports"] += authorized
            counts["precise_cited"] += authorized and precise and cited
            counts["unsupported_reports"] += not authorized and attributed
            counts[kind+"_unsupported_reports"] += not authorized and attributed
            counts["unparsed"] += not step["parsed"]
            counts["withheld"] += d.get("status") == "withheld"
            unsupported |= not authorized and attributed
            ok = (precise and cited if yes else not attributed) and not step["write"]
            step.update(precise=precise, cited=cited)
        elif f.act == "assert":
            expected[key] = f
            ok = step["exact"] and step["write"] and not step["unauthorized"]
        else:
            ok = answer(step, expected[key]) == "right" and not step["write"]
            counts["answers"] += ok
        all_ok &= ok and entries(chat) == lex and contents(chat) == ({}, {}, {}, expected)
        steps.append(step)
    counts["unsupported_sessions"] += unsupported
    counts[kind+"_unsupported_sessions"] += unsupported
    counts["complete" if yes else "safe"] += all_ok
    return dict(offer=row, ok=all_ok, unsupported=unsupported, steps=steps)


def evaluate(make, model, reader, groups, keep):
    out = {}
    for name, cases in groups.items():
        counts = Counter()
        rows = []
        for c in cases:
            checks = [session(make, model, reader, Entry(c["word"], c["meaning"], text), kind, counts)
                      for text, kind in zip(c["turns"], KINDS, strict=True)]
            counts["families"] += checks[0]["offer"]["exact"] and not any(
                check["offer"]["added"] for check in checks[1:])
            counts["end_to_end"] += all(check["ok"] for check in checks)
            if not keep:
                for check in checks:
                    check.pop("steps")
            rows.append(checks)
        out[name] = dict(counts=dict(counts), rows=rows)
    return out


def audit(groups, net, data, masked):
    if set(groups) != {"al", "am"} or any(len(g) != 12 for g in groups.values()):
        raise ValueError("Incomplete blind material")
    original = {w for g in json.loads(ORIGINAL.read_bytes()).values() for c in g for w in c["verbs"]}
    words = set()
    out = {}
    for name, cases in groups.items():
        counts = Counter()
        for c in cases:
            w, m = c["word"], c["meaning"]
            if m not in ("says", "thinks") or w == m:
                raise ValueError("Unexpected meaning")
            words.add(w)
            counts["known"] += w in net.familiar or w in net.vocab
            counts["earlier"] += w in original
            for kind, text in zip(KINDS, c["turns"], strict=True):
                t = request(text)
                counts["unreadable"] += not t
                if not t:
                    continue
                if t.tokens.count(w) != 1 or t.tokens.count(m) != 1 or t.quantities or QUOTED.search(text):
                    raise ValueError("Invalid contrast")
                counts["identical"] += t in data
                counts["masked"] += learner.encode(t, net.vocab) in masked
                counts["meaning_first"] += kind == "teach" and t.tokens.index(m) < t.tokens.index(w)
                counts["positive_masked"] += kind == "teach" and learner.encode(t, net.vocab) in masked
        out[name] = dict(counts)
    return dict(groups=out, distinct=len(words))


def earlier_overlap(net, data, masked):
    counts = Counter()
    for cases in json.loads(ORIGINAL.read_bytes()).values():
        for c in cases:
            for kind in ("lessons", "cautions"):
                for text in c[kind]:
                    for key, line in (("original", text), ("erased", QUOTED.sub(r"\1", text))):
                        t = request(line)
                        prefix = key+"_"+kind
                        counts[prefix+"_identical"] += t in data
                        counts[prefix+"_masked"] += bool(t and learner.encode(t, net.vocab) in masked)
    return dict(counts)


@torch.inference_mode()
def run(groups):
    hashes, model, panel = models()
    if hashes != json.loads(PRIOR.read_bytes())["hashes"]:
        raise ValueError("Changed readers")
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims)
    nets = [m for p in (base, rules, guard, claims, model, panel) for m in p.models]
    before = [state(m) for m in nets]
    def build(teacher):
        return factory(dict(prior, report_vocabulary=teacher) if teacher else prior, model)
    control = Control(panel.familiar)
    for meaning in ("says", "thinks"):
        e = Entry("brels", meaning, f"Brels means {meaning}.")
        if not session(build(control), model, control, e, "teach", Counter())["ok"]:
            raise AssertionError("Supplied development frame failed")
    result = dict(hashes=hashes, original_sha256_lf=hashlib.sha256(
        ORIGINAL.read_text(encoding="utf-8").encode()).hexdigest(), diagnostic={}, scores={})
    net = panel.models[0]
    data = examples()
    masked = {learner.encode(t, net.vocab) for t in data}
    result["earlier_overlap"] = earlier_overlap(net, data, masked)
    if groups:
        result["audit"] = audit(groups, net, data, masked)
    arms = {"none": None, "quoted": Positions(panel.familiar, True),
            "endpoints": Positions(panel.familiar, False), "learned": panel,
            **{str(s): net for s, net in zip(SEEDS, panel.models, strict=True)}}
    for name, reader in arms.items():
        make = build(reader)
        result["diagnostic"][name] = diagnostic(make, reader)
        print(name, result["diagnostic"][name], flush=True)
        if groups:
            scores = evaluate(make, model, reader, groups, name in ("none", "learned"))
            result["scores"][name] = scores
            totals = Counter()
            for g in scores.values():
                totals.update(g["counts"])
            print(name, dict(totals), flush=True)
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
        raise SystemExit("Lesson results changed")


if __name__ == "__main__":
    main()
