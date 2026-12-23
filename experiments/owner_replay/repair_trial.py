"""Does correction intent transfer across domains? See REPAIRS.md."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

from experiments.owner_choice import plain, report
from . import commitment_trial as prior, repair_fit as fit, reserve
from . import scope_eval, stance_native, scope_sparse
from .support_repeat import Together

LEDGER = "c80cd43e1fe845668e23b609c398a98962a6bd3052b94cd931597bed0b320e95"
INPUTS = "bd4b33049ce98f0bd0657984e0823040064f9e329e1c3bd8bf97f4a74cc52acd"
KEYS = "f3a33f2f810c5158f2af1f652dbb6ab1409eb7c6b48daede62caef2a739462c1"
PROMPT = ("The user first gives two facts. An explicit correction replaces the corresponding "
          "fact. A short correction without a name revises the most recent fact. A different "
          "topic, an unconfirmed suggestion, a denial or a hypothetical does not update either "
          "fact. Answer the last question. Output only the nonnegative integer in digits.")


def read(name, pin):
    stem = "repair" if pin in (INPUTS, KEYS) else "compact"
    text = Path(__file__).with_name(stem+"_"+name+".json").read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != pin:
        raise ValueError("Changed repairs")
    rows = json.loads(text)
    if [r["id"] for r in rows] != list(range(1, 33)):
        raise ValueError("Unexpected roster")
    return rows


def amount(text):
    value, = re.findall(r"[0-9]+", text)
    return int(value)


def pointer(facts, turn):
    def words(raw):
        return set(t for t in fit.mask(raw)[0] if t.isalpha())
    a, b = map(words, facts)
    terms = words(turn)
    return int(len(terms & (b-a)) >= len(terms & (a-b)))


def update(values, index, replacement):
    if index is None:
        return tuple(values)
    if type(index) is not int or index not in (0, 1):
        raise ValueError("Expected one slot")
    result = list(values)
    result[index] = replacement
    return tuple(result)


def score(rows, keys, outputs):
    if not len(rows) == len(keys) == len(outputs):
        raise ValueError("Incomplete repair answers")
    replies = []
    for story, key, result in zip(rows, keys, outputs, strict=True):
        values = tuple(map(amount, story["facts"]))
        proposed = amount(story["a"])
        if (len(values) != 2 or amount(story["b"]) != proposed or len(set((*values, proposed))) != 3
                or story["id"] != key["id"] or key["kind"] not in ("now", "limit")
                or (key["a"] is None) == (key["b"] is None)):
            raise ValueError("Not a matched contrast")
        for name in ("a", "b"):
            revised = key[name]
            expected = update(values, revised, proposed)
            for slot, ((value, prop), goal) in enumerate(zip(result[name], expected, strict=True)):
                exact = type(value) is int and value == goal
                replies.append(dict(
                    right=exact, property_ok=exact and prop == key["kind"],
                    unscored=type(value) is not int, changed=slot == revised,
                    untouched=revised is None, false_update=slot != revised and value == proposed,
                    stale=slot == revised and value == values[slot]))
    n = len(replies)

    def complete(width, field):
        return sum(all(r[field] for r in replies[i:i+width]) for i in range(0, n, width))

    hits = sum(r["right"] for r in replies)
    silent = sum(r["unscored"] for r in replies)
    return dict(total=n, right=hits, wrong=n-hits-silent, unscored=silent,
                edits_right=sum(r["changed"] and r["right"] for r in replies),
                stale=sum(r["stale"] for r in replies),
                changed_other=sum(not r["untouched"] and r["false_update"] for r in replies),
                false_updates=sum(r["untouched"] and r["false_update"] for r in replies),
                both=complete(2, "right"), stories=complete(4, "right"),
                property_stories=complete(4, "property_ok")
                if any(p is not None for row in outputs for a in row.values() for _, p in a) else None)


def measure(rows, *, decide=None, ask=None, keys=KEYS):
    if (decide is None) == (ask is None):
        raise ValueError("Choose state or text")
    outputs, times = [], []
    for story in rows:
        facts = tuple(story["facts"])
        current = {}
        for name in ("a", "b"):
            raw = story[name]
            if decide is not None:
                start = perf_counter_ns()
                values = tuple(map(amount, facts))
                next_values = update(values, decide(facts, raw), amount(raw))
                times.append(dict(ns=perf_counter_ns()-start))
                current[name] = [(n, None) for n in next_values]
            else:
                replies = []
                for question in story["questions"]:
                    start = perf_counter_ns()
                    replies.append(ask([*facts, raw], question))
                    times.append(dict(ns=perf_counter_ns()-start))
                current[name] = replies
        outputs.append(current)
    # No label is consulted before the last transition/answer in a run.
    labels = read("keys", keys)
    return dict(total=score(rows, labels, outputs), implicit=score(rows[:16], labels[:16], outputs[:16]),
                named=score(rows[16:], labels[16:], outputs[16:]), timing=report.timing(times),
                decisions=sha256(json.dumps(outputs).encode()).hexdigest())


def verify(directory=fit.ROOT/"repair-intents"):
    raw = (fit.ROOT/"repair_fit.json").read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != LEDGER or {p.name for p in directory.iterdir()} != {"words.pt", "pooled.pt"}:
        raise ValueError("Wrong ledger or roster")
    ledger = json.loads(raw)
    data = {}
    for mode, info in ledger["weights"].items():
        path = directory/(mode+".pt")
        if (path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1
                or path.stat().st_size != info["bytes"]):
            raise ValueError("Wrong file")
        data[mode] = path.read_bytes()
        if sha256(data[mode]).hexdigest() != info["sha256"]:
            raise ValueError("Changed checkpoint")
    return ledger, data


def transferred(rows, keys=KEYS):
    ledger, data = verify()
    train = {tuple(fit.mask(s)[0]) for s, _ in fit.samples()}
    prompts = [tuple(fit.mask(row[name])[0]) for row in rows for name in ("a", "b")]
    before = perf_counter_ns()
    encoder = fit.c.role_vectors.Encoder()
    load_ms = (perf_counter_ns()-before)/1e6
    if str(torch.__version__) != ledger["torch"] or encoder.info != ledger["encoder"]:
        raise ValueError("Changed encoder runtime")
    methods = {}
    for mode, raw in data.items():
        predict = fit.load(mode, raw, ledger["weights"][mode], encoder)
        for address in (True, False):
            def choose(facts, text):
                if not predict(text):
                    return None
                return pointer(facts, text) if address else 1
            methods[mode+("-links" if address else "-last")] = measure(rows, decide=choose, keys=keys)
    return dict(methods=methods, ledger=LEDGER, encoder_load_ms=load_ms,
                prompts=len(prompts), unique=len(set(prompts)), overlap=sum(t in train for t in prompts))


def frozen(rows, keys=KEYS):
    from dialogue import Chat
    from quantity_literals import parse
    from quantity_reader import consensus
    models = Chat().problems
    if not models._models() or not models.native:
        raise ValueError("Qualify the quantity backend first")
    panel = stance_native.Panel("native")
    checked = 0

    def propose(facts, raw, *, last=False):
        text = parse(raw)
        previous = parse(facts[1] if last else " ".join(facts))
        if not text or not previous or len(text.values) != 1 or len(previous.values) != 2-int(last):
            return None
        choice, _ = models.native.consensus(text, previous)
        if choice[0] == "edit":
            if choice[2] != 0:
                raise ValueError("Invalid replacement address")
            return choice[1]+int(last)
        return None

    def stance(facts, raw, *, last=False):
        votes = []
        for model, params in zip(panel.fits, panel.buffers, strict=True):
            turn = model.request(raw)
            if not turn or len(turn.quantities) != 1:
                return None
            fields = model.encode(turn, model.model.vocab)
            scores = panel.call(params, stance_native.inputs(fields))
            index = None if scores.status else stance_native.confident(scores.intents)
            if index is None:
                logits = stance_native.intent_only(model.model, [fields])[0]
                index = max(range(len(logits)), key=logits.__getitem__)
            label = model.labels[index]
            votes.append(label is not None and label[0] == "correct" and label[2] == "direct")
        return (1 if last else pointer(facts, raw)) if sum(votes) >= 2 else None

    # Check every numeric decision and stance projection outside the timing window.
    from . import stance_compare
    turns = [s[name] for s in rows for name in ("a", "b")]
    parity = stance_compare.parity(panel, turns)
    for s in rows:
        for raw in (s["a"], s["b"]):
            for prior_text in (" ".join(s["facts"]), s["facts"][1]):
                x, p = parse(raw), parse(prior_text)
                if not x or not p:
                    continue
                if models.native.consensus(x, p) != consensus(models.models, x, p):
                    raise ValueError("Inconsistent correction")
                checked += 1
    methods = {}
    for name, decide in dict(keep=lambda *_: None, last=lambda *_: 1, quantity=propose,
                             quantity_last=lambda f, t: propose(f, t, last=True), stance=stance,
                             stance_last=lambda f, t: stance(f, t, last=True)).items():
        methods[name] = measure(rows, decide=decide, keys=keys)
    key = "both-words-ordinary"
    record = prior.verify()["weights"][key]
    word = prior.fit.Predictor((prior.RESULTS/"commitments"/(key+".pt")).read_bytes(), key, record, None)
    reader = reserve.support.Reader(scope_sparse.Sparse())

    def ask(lines, q):
        def factory():
            return Chat(candidate=reserve.Reserve(reader, identify=Together(), endorsed=word))
        out = scope_eval.chat_request(factory, lines, q)
        return out["value"], out["attribute"]

    return dict(methods=methods, chat=measure(rows, ask=ask, keys=keys), stance_checks=parity,
                quantity_checks=checked, panel=panel.validation)


def reference(rows, keys=KEYS):
    from experiments import long_reference
    files = long_reference.files()
    start = perf_counter_ns()
    generate, system = long_reference.load()
    system["load_ms"] = (perf_counter_ns()-start)/1e6

    def ask(lines, question):
        turns = long_reference.conversation(PROMPT, "\n".join([*lines, question]))
        (text, cut), = generate([turns])
        token = text.strip()
        return (int(token) if not cut and re.fullmatch(r"[0-9]{1,12}", token) else None), None

    return dict(prompt=PROMPT, files=files, system=system, result=measure(rows, ask=ask, keys=keys))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("frozen", "transferred", "reference", "verify"))
    args = parser.parse_args()
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        if args.mode == "verify":
            ledger, data = verify()
            result = dict(checkpoints=len(data), bytes=sum(map(len, data.values())))
        else:
            stories = read("blind", INPUTS)
            if args.mode == "frozen":
                with patch.object(sys, "path", [str(fit.ROOT.parent), *sys.path]):
                    result = frozen(stories)
            else:
                result = (reference if args.mode == "reference" else transferred)(stories)
            result.update(blind=INPUTS, keys=KEYS, python=sys.version.split()[0],
                          torch=str(torch.__version__), threads=torch.get_num_threads())
    print(json.dumps(result, sort_keys=True, indent=2))
