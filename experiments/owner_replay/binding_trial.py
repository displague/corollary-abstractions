"""Raw chat in two independent continuations, with an evidence check after inference."""
import argparse
import json
from pathlib import Path
import re
import sys
from time import perf_counter_ns

from experiments.owner_choice import plain, report
from experiments.owner_choice.records import digest
from . import crossed, in_chat, scope_eval

HISTORY = "f7ae15aece032ba30575107ad8067a850dff7984b94f7330f5c7b8e9bb59fc22"
KEYS = "27eeab868879ae1742cd518fd92daa032ecb13ae3c42803b5a3236120b6db3a9"
INSTRUCTION = (in_chat.INSTRUCTION.rsplit("Output ", 1)[0]
               + "If two statements give different values for the same requested quantity, "
                 "return CONFLICT. Output only the requested nonnegative integer in digits, "
                 "CONFLICT if disputed, or MISSING if unknown.")


def item(reply, key, lines, reference):
    kind, value, indices = key
    if (kind not in ("limit", "now") or any(type(i) is not int or not 0 <= i < len(lines)
                                           for i in indices) or len(set(indices)) != len(indices)):
        raise ValueError("Invalid source or property")
    if type(value) is int:
        if len(indices) != 1 or str(value) not in re.findall(r"\d+", lines[indices[0]]):
            raise ValueError("Bad numeric evidence")
    elif {"missing": 0, "conflict": 2}.get(value) != len(indices):
        raise ValueError("Invalid nonnumeric key")
    predicted = reply["value"]
    clear = not reply["setup_hits"] and not reply.get("unsupported", False)
    same = clear and type(value) is type(predicted) and value == predicted
    correct = same and (reference or kind == reply["attribute"])
    expected = sorted(lines[i] for i in indices)
    # Missing has no single positive witness. A matching number of the other
    # property can be useful context, but it cannot establish missingness.
    sourced = (not reference and correct and
               (value == "missing" or expected == sorted(reply["evidence"])))
    return dict(correct=correct, value=same, sourced=sourced, wrong=predicted is not None and not correct,
                wrong_numbers=type(predicted) is int and not correct, abstained=predicted is None,
                intercepted=bool(reply["setup_hits"]), unsupported=reply.get("unsupported", False),
                numeric=correct and type(value) is int, missing=correct and value == "missing",
                conflict=correct and value == "conflict")


def summarize(pairs):
    fields = pairs[0][0]
    result = {k: sum(row[k] for pair in pairs for row in pair) for k in fields}
    for label, key in (("pairs", "correct"), ("value_pairs", "value"), ("sourced_pairs", "sourced")):
        result[label] = sum(a[key] and b[key] for a, b in pairs)
    return dict(stories=len(pairs), **result)


def evaluate(run, reference=False, *, source="binding", history=HISTORY, labels=KEYS):
    stories = crossed.read(source+"_blind.json", history)
    outputs = [run(list(s["lines"]), s[branch]) for s in stories for branch in ("a", "b")]
    keys = crossed.read(source+"_keys.json", labels)
    pairs = [[item(outputs[2*i+j], key[k], s["lines"], reference) for j, k in enumerate(("a", "b"))]
             for i, (s, key) in enumerate(zip(stories, keys, strict=True))]
    by_voice = {name: summarize([pair for pair, key in zip(pairs, keys, strict=True)
                                 if key["first_person"] is first])
                for name, first in (("first", True), ("third", False))}
    def symbols(field):
        return "".join("+" if r[field] else "-" if r["abstained"] else "x" for p in pairs for r in p)
    return dict(total=summarize(pairs), **by_voice, groups=[summarize(pairs[i:i+8]) for i in (0, 8, 16)],
                timing=report.timing(outputs), scoped=symbols("correct"), values=symbols("value"),
                sourced=symbols("sourced"), digest=digest([r["spoken"] for r in outputs]))


def chat():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import torch
    from dialogue import Chat
    from . import scope_compare as sc, support
    torch.set_num_threads(1)
    models, sparse = sc.scope_native.load_all(), sc.scope_sparse.Sparse()
    methods = {k: f for k, f in sc.panel(models, sparse)
               if k in ("default", "sparse") or k.startswith("hybrid-")}

    def build(model=None, hide=False):
        reader = support.Reader(sparse, model)
        return lambda: Chat(candidate=support.Candidate(reader, hide_request=hide))

    methods.update(blind=build(hide=True), intersection=build())
    methods.update({k: build(m) for k, m in models.items() if m.arm == "words"})
    baseline = crossed.scripts(methods["default"])
    results = {}
    for k, create in methods.items():
        def run(lines, q):
            return scope_eval.chat_request(create, lines, q)
        fresh = evaluate(run)
        old = crossed.evaluate(run)
        previous = scope_eval.evaluate(run)
        changes = crossed.regressions(baseline, crossed.scripts(create))
        results[k] = dict(fresh=fresh, swaps=old["total"], properties=previous["total"],
                          previous_pairs=previous["pairs"], regressions=changes)
    return results


def reference(**source):
    import torch
    from experiments import long_reference
    from experiments.owner_choice.reference import decode
    torch.set_num_threads(1)
    with torch.inference_mode():
        pins = long_reference.files()
        generate, system = long_reference.load()

        def request(lines, q):
            start = perf_counter_ns()
            turns = long_reference.conversation(INSTRUCTION, "\n".join([*lines, q]))
            (spoken, cut), = generate([turns])
            answer = "conflict" if not cut and spoken.strip() == "CONFLICT" else decode(spoken, cut)
            if answer in ("ask", "refuse"):
                answer = None
            return dict(ns=perf_counter_ns()-start, spoken=spoken, value=answer,
                        evidence=(), setup_hits=0, attribute=None)
        return dict(files=pins, system=system, prompt=INSTRUCTION,
                    fresh=evaluate(request, reference=True, **source))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("chat", "reference"))
    args = parser.parse_args()
    with plain.offline():
        result = (chat if args.mode == "chat" else reference)()
    print(json.dumps(result, sort_keys=True, indent=2))
