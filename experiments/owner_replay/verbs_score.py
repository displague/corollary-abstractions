"""Compare what was said by each system, independently of internal proposals."""
import argparse
import json
from pathlib import Path

from experiments.owner_choice import report
from . import live, live_score, repair_trial, verbs, verbs_reference as test, verbs_sessions


KEYS = "290ad8b5bc304a831efcf777d7ba28a796f1ce325cb68e37c2ae673ba3980c31"
READINGS = "76d45ea84fdcc4bd26814bf3d426484499411381356e4be94d13797b3ea8fcc3"


def runs(directory, *, cohort=test, arms=verbs_sessions.ARMS, variants=None):
    r = json.loads((directory/"capture.json").read_bytes())
    reference = json.loads((directory/"reference.json").read_bytes())
    extras = reference.pop("methods")
    if tuple(extras) != ("reference",) or reference["inputs"] != cohort.INPUTS:
        raise ValueError("Wrong reference")
    validate(r, cohort, arms, variants)
    validate_sessions(extras["reference"])
    return {**r["methods"], **extras}, r["traces"], dict(chat=r["header"], reference=reference)


def validate(r, cohort, arms, variants):
    if (tuple(r["methods"]) != arms or tuple(r["traces"]) != arms[1:]
            or r["inputs"] != cohort.INPUTS or r["header"]["ledger"] != verbs.PIN
            or r["header"].get("variants") != variants
            or r["header"]["lexicon"] != verbs.CACHE_PIN):
        raise ValueError("Wrong cohort, checkpoints or methods")
    for name, sessions in r["methods"].items():
        validate_sessions(sessions)
        if name in r["traces"] and len(r["traces"][name]) != len(sessions):
            raise ValueError("Missing trace")


def validate_sessions(sessions):
    if len(sessions) != 128:
        raise ValueError("Missing session")
    for row in sessions:
        if (type(row["ns"]) is not int or row["ns"] <= 0 or len(row["replies"]) != 4
                or any(type(s) is not str or type(c) is not bool for s, c in row["replies"])):
            raise ValueError("Invalid response")


def expected(rows, keys):
    labels = []
    for r, k in zip(rows, keys, strict=True):
        target = k["target"]
        if (k["id"] != r["id"] or type(target) is not int or target not in (0, 1)
                or k["kind"] not in ("limit", "now") or len(k["facts"]) != 2
                or {(b["user"], b["other"]) for b in k["branches"]} !=
                {(True, True), (True, False), (False, True), (False, False)}):
            raise ValueError("Invalid key")
        for line, b in zip(r["branches"], k["branches"], strict=True):
            tokens = verbs.learn.tokenize(line)
            if (any(type(b[s]) is not bool for s in ("user", "other"))
                    or b["mine"] == b["theirs"] or any(type(b[s]) is not int or
                    not 1 <= b[s] <= len(tokens) or not tokens[b[s]-1].isalpha()
                    for s in ("mine", "theirs"))):
                raise ValueError("Invalid verb role")
            for slot, fact in enumerate(r["facts"]):
                prior, replacement = repair_trial.amount(fact), repair_trial.amount(line)
                changed = slot == target and b["user"]
                labels.append(dict(**b, slot=slot, target=target, prior=prior, changed=changed,
                                   answer=replacement if changed else prior, fresh=replacement))
    return labels


def measure(numbers, labels):
    pairs = list(zip(numbers, labels, strict=True))
    if (not pairs or len(pairs) % 8 or any(v is not None and (type(v) is not int or v < 0)
                                          for v, _ in pairs)):
        raise ValueError("Incomplete stories or invalid decisions")
    codes = "".join("?" if v is None else "+" if v == x["answer"] else "-" for v, x in pairs)
    scored = len(codes)-codes.count("?")
    summary = dict(codes=codes, right=codes.count("+"), wrong=codes.count("-"),
                   unscored=codes.count("?"), coverage=round(scored/len(codes), 5),
                   risk=round(codes.count("-")/scored, 5) if scored else None,
                   stories=sum(codes[i:i+8] == "++++++++" for i in range(0, len(codes), 8)),
                   both=sum(codes[i:i+2] == "++" for i in range(0, len(codes), 2)))
    for group, condition in (("changed", lambda x: x["changed"]),
                             ("rejected", lambda x: not x["user"] and x["target"] == x["slot"]),
                             ("untouched", lambda x: x["target"] != x["slot"]),
                             ("conflict", lambda x: x["user"] != x["other"])):
        sub = [c for c, (_, x) in zip(codes, pairs, strict=True) if condition(x)]
        summary[group] = dict(total=len(sub), right=sub.count("+"), wrong=sub.count("-"),
                              unscored=sub.count("?"))
    return summary


def controls(labels):
    result = {}
    for name, decide in (("keep", lambda x: False), ("replace", lambda x: True),
                         ("other", lambda x: x["other"]),
                         ("last", lambda x: x["user"] if x["mine"] > x["theirs"] else x["other"]),
                         ("supplied", lambda x: x["user"])):
        values = [x["fresh"] if x["target"] == x["slot"] and decide(x) else x["prior"] for x in labels]
        result[name] = measure(values, labels)
    return result


def answers(rows, labels, ratings):
    strict = [live_score.number(*r["replies"][-1]) for r in rows]
    result = dict(primary=measure(strict, labels), transcripts=live_score.digest([r["replies"] for r in rows]),
                  timing=report.timing(rows), cuts=[sum(r["replies"][i][1] for r in rows) for i in range(4)],
                  characters=[sum(len(r["replies"][i][0]) for r in rows) for i in range(4)])
    if ratings is not None:
        result.update(reviewed=measure(ratings, labels), differences=[
            dict(index=i, strict=s, reading=v, spoken=rows[i]["replies"][-1][0],
                 expected=labels[i]["answer"]) for i, (s, v) in enumerate(zip(strict, ratings, strict=True))
            if s != v])
    for metric in ("primary", "reviewed"):
        if metric in result:
            correct = result[metric]["right"]
            result[metric]["ms_per_hit"] = round(sum(r["ns"] for r in rows)/1.e6/correct, 4) if correct else None
    return result


def evaluate(directory, *, export=None, review=False):
    methods, traces, header = runs(directory)
    return grade(methods, traces, header, test, "verbs", KEYS, READINGS, export=export, review=review)


def grade(methods, traces, header, cohort, stem, key_pin, reading_pin, *, export=None, review=False):
    entries, ids = live_score.anonymize(methods, prompts=cohort.schedule())
    digest = live_score.digest(entries)
    if export is not None:
        with export.open("x", encoding="utf8", newline="\n") as stream:
            for i, row in enumerate(entries):
                print(json.dumps(dict(id=i, **row), ensure_ascii=False), file=stream)
        return dict(count=len(entries), digest=digest)
    if review:
        readings = live.read(stem+"_readings.json", reading_pin)
        if (readings["digest"] != digest or len(readings["numbers"]) != len(entries)
                or any(v is not None and (type(v) is not int or v < 0 or e["cut"])
                       for e, v in zip(entries, readings["numbers"], strict=True))):
            raise ValueError("Wrong readings")
    from . import verbs_audit, verbs_inputs
    rows = cohort.rows()
    keys = live.read(stem+"_keys.json", key_pin)
    labels = expected(rows, keys)
    methods_score = {}
    for name, sessions in methods.items():
        ratings = [readings["numbers"][j] for j in ids[name]] if review else None
        methods_score[name] = answers(sessions, labels, ratings)
    dictionary = verbs.Dictionary()
    vocab = verbs.fit.vocabulary(list(verbs.fit.examples()))
    return dict(inputs=cohort.INPUTS, keys=key_pin, review=reading_pin if review else None, digest=digest,
                details=header, methods=methods_score, controls=controls(labels),
                features=verbs_inputs.audit(rows, keys, vocab, dictionary),
                supplied=verbs_audit.oracle(rows, labels, dictionary),
                audit={k: verbs_audit.trace(rows, keys, labels, t, methods[k]) for k, t in traces.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    option = parser.add_mutually_exclusive_group()
    option.add_argument("--export", type=Path)
    option.add_argument("--review", action="store_true")
    args = parser.parse_args()
    print(json.dumps(evaluate(args.directory, export=args.export, review=args.review), sort_keys=True, indent=2))
