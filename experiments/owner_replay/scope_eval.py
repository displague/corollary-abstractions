"""Independent scoring of two requested properties after the same history.

Run python -B -m experiments.owner_replay.scope_eval reference with the
pinned local GPU model. No model receives a key, story ID or property label.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from time import perf_counter_ns

from experiments.owner_choice import plain, report
from experiments.owner_choice.records import digest
from . import in_chat


HERE = Path(__file__).parent
PINS = {
    "scope_blind": "ff76564791296ce039438b65785dc8bbe65bef432f62f0395edaca4862bb9714",
    "scope_keys": "bfb84aa56a6bf57e5788d99f4fdad5426ca04684bd156f43a19eb913975d4b0c",
}
KINDS = ("limit", "now")


def read(name):
    text = (HERE / (name + ".json")).read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != PINS[name]:
        raise ValueError("Changed source")
    rows = json.loads(text)
    if len(rows) != 24 or any(type(r["id"]) is not int or r["id"] != i
                              for i, r in enumerate(rows, 1)):
        raise ValueError("Changed story roster")
    return rows


def chat_request(factory, lines, question, *, trace_setup=False):
    """Time a complete chat, including construction and each setup reply."""
    start = perf_counter_ns()
    chat = factory()
    setup = [in_chat.message(chat, line) for line in lines]
    spoken, proposal = in_chat.message(chat, question)
    elapsed = perf_counter_ns() - start
    # The earlier capacity-only adapter has no property field.
    attribute = getattr(proposal, "attribute", "limit") if proposal is not None else None
    output = dict(
        value=proposal.action if proposal is not None else None,
        attribute=attribute, capacity=attribute == "limit",
        unsupported=proposal is None and any(c.isdecimal() for c in spoken),
        evidence=tuple(proposal.sources) if proposal is not None else (),
        spoken=spoken, parent=spoken,
        setup_hits=sum(p is not None for _, p in setup),
        setup_digits=sum(any(c.isdecimal() for c in s) for s, _ in setup),
        fallbacks=sum(s.startswith("I'm not sure how to answer that yet.") for s, _ in setup),
        lines=len(lines), ns=elapsed)
    if trace_setup:
        output["setup_replies"] = [s for s, _ in setup]
    in_chat.reset(chat)
    return output


def _score(output, kind, key, lines, reference):
    number, source = key
    if number is None:
        if source is not None:
            raise ValueError("Missing value has a source")
    elif (type(number) is not int or number < 0 or type(source) is not int
          or not 0 <= source < len(lines) or str(number) not in re.findall(r"\d+", lines[source])):
        raise ValueError("Invalid quantity or supporting line")

    got = output["value"]
    issued = got is not None
    is_number = type(got) is int
    if issued and not (is_number or type(got) is str):
        raise ValueError("Invalid action")
    unsupported = output.get("unsupported", False)
    intercepted = bool(output["setup_hits"])
    wrong_scope = issued and not reference and output["attribute"] != kind
    equal = (got == "missing" if number is None else is_number and got == number)
    numeric = equal and not intercepted and not unsupported
    correct = numeric and not wrong_scope
    checked = (not reference and correct and source is not None
               and tuple(output["evidence"]) == (lines[source],))
    return dict(correct=correct, numeric=numeric, checked=checked, wrong=issued and not correct,
                abstained=not issued, issued=issued, unsupported=unsupported, intercepted=intercepted,
                missing=number is None, right_number=correct and is_number,
                bad_number=is_number and not correct, wrong_scope=wrong_scope,
                wrong_value=issued and not numeric, cut=output.get("cut", False))


def _hits(rows, field):
    return "".join("+" if row[field] else "x" if row["issued"] else "-" for row in rows)


def _pairs(rows, field):
    return sum(a[field] and b[field] for a, b in zip(rows[::2], rows[1::2], strict=True))


def _summary(rows):
    summary = dict(total=len(rows), **{k: sum(r[k] for r in rows) for k in rows[0]})
    if summary["correct"] + summary["wrong"] + summary["abstained"] != len(rows):
        raise ValueError("Incomplete action accounting")
    return summary


def evaluate(run, blind=True):
    """Score every response after inference ends.

    'numeric' credits the requested value or MISSING without requiring a
    property annotation. 'correct' additionally checks the property for
    chat. The strict reference prompt elicits only values, so only the
    former criterion is observable for it. Source credit is separate.
    """
    histories = read("scope_blind") if blind else in_chat.read("conversations")
    outputs = []
    for story in histories:
        for kind in KINDS:
            result = dict(run(list(story["lines"]), story[kind]))
            result["evidence"] = tuple(result.get("evidence", ()))
            outputs.append(result)

    reference = outputs[0].get("reference", False)
    if type(reference) is not bool or any(r.get("reference", False) is not reference for r in outputs):
        raise ValueError("Mixed scoring protocols")
    keys = read("scope_keys") if blind else in_chat.read("answers")
    rows = []
    for i, (story, key) in enumerate(zip(histories, keys, strict=True)):
        if story["id"] != key["id"]:
            raise ValueError("Misaligned key")
        for j, kind in enumerate(KINDS):
            rows.append(_score(outputs[2*i+j], kind, key[kind], story["lines"], reference))

    size = len(rows) // 3
    groups = []
    for i in range(0, len(rows), size):
        part = rows[i:i+size]
        groups.append(dict(**_summary(part), pairs=_pairs(part, "correct"),
                           numeric_pairs=_pairs(part, "numeric")))
    trace = [(kind, output["spoken"]) for kind, output in zip(KINDS*len(histories), outputs, strict=True)]
    return dict(reference=reference, pins=PINS if blind else in_chat.PINS,
                total=_summary(rows), limit=_summary(rows[::2]), now=_summary(rows[1::2]),
                groups=groups, pairs=_pairs(rows, "correct"), numeric_pairs=_pairs(rows, "numeric"),
                hits=_hits(rows, "correct"), numeric_hits=_hits(rows, "numeric"),
                timing=report.timing(outputs), digest=digest(trace),
                setup={k: sum(r.get(k, 0) for r in outputs)
                       for k in ("lines", "fallbacks", "setup_hits", "setup_digits")})


def reference_run():
    import torch
    from experiments import long_reference
    from experiments.owner_choice.reference import decode

    torch.set_num_threads(1)
    pins = long_reference.files()
    with torch.inference_mode():
        torch.cuda.reset_peak_memory_stats()
        start = perf_counter_ns()
        generate, system = long_reference.load()
        torch.cuda.synchronize()
        load_ms = round((perf_counter_ns()-start)/1e6, 4)

        def ask(lines, question):
            start = perf_counter_ns()
            turns = long_reference.conversation(in_chat.INSTRUCTION, "\n".join([*lines, question]))
            (spoken, cut), = generate([turns])
            value = decode(spoken, cut)
            if value in ("ask", "refuse"):
                value = None
            return dict(ns=perf_counter_ns()-start, spoken=spoken, value=value, evidence=(),
                        setup_hits=0, reference=True, cut=cut, attribute=None)

        fresh = evaluate(ask)
        return dict(fresh=fresh, system=system, files=pins, prompt=in_chat.INSTRUCTION,
                    load_ms=load_ms, gpu_peak_allocated_bytes=torch.cuda.max_memory_allocated())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("reference",))
    parser.parse_args()
    with plain.offline():
        result = reference_run()
    print(json.dumps(result, sort_keys=True, indent=2))
