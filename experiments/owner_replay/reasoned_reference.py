"""Prompt sensitivity check outside the main comparison.

Allowing brief reasoning may improve recall, at the cost of more time per
request and a greater risk of format failures. Keep every failure in the
denominator. Run python -B -m experiments.owner_replay.reasoned_reference
with the same pinned local GPU model used by scope_eval.
"""
import argparse
import json
import re
from time import perf_counter_ns

from experiments import long_reference
from experiments.owner_choice import plain
from . import in_chat, scope_eval


INSTRUCTION = in_chat.INSTRUCTION.rsplit("Output ", 1)[0] + (
    "You may reason briefly. End with a separate line Final: X where X is the requested "
    "nonnegative integer or MISSING if unknown."
)
# As in long_reference.decode, accept a Final or Final answer label and
# common bold formatting. Only the label is case-insensitive.
_LABEL = r"(?i:final(?: answer)?)\s*:"
_FINAL = re.compile(rf"(?:{_LABEL}|\*\*{_LABEL}\*\*)\s*(.+)", re.ASCII)


def decode(reply, cut, *, conflict=False):
    """Accept one bare answer or an explicit final line. Never mine earlier numbers."""
    if cut is not False or not isinstance(reply, str):
        return None
    lines = reply.strip().splitlines()
    if not lines:
        return None
    last = lines[-1].strip()
    match = _FINAL.fullmatch(last)
    if not match and last.startswith("**") and last.endswith("**"):
        match = _FINAL.fullmatch(last[2:-2])
    if match:
        token = match[1].strip()
        if token.startswith("**") and token.endswith("**"):
            token = token[2:-2].strip()
    elif len(lines) == 1:
        token = last
    else:
        return None
    if token == "MISSING":
        return "missing"
    if conflict and token == "CONFLICT":
        return "conflict"
    if re.fullmatch(r"[0-9]+", token):
        try:
            return int(token)
        except ValueError:
            return None
    return None


def commitment_run():
    """After opening both tests, change only the final answer instruction.

    Predict at least one increase over a single solved pair, a slower
    median, and at least one unusable response. No retries or tuning.
    """
    import torch
    from . import endorsement_trial as trial

    prompt = trial.PROMPT.rsplit("Output ", 1)[0] + (
        "You may reason briefly. End with a separate line Final: X where X is the requested "
        "nonnegative integer in digits, CONFLICT if disputed, or MISSING if unknown.")
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        pins = long_reference.files()
        torch.cuda.reset_peak_memory_stats()
        start = perf_counter_ns()
        generate, system = long_reference.load()
        torch.cuda.synchronize()
        system["load_ms"] = round((perf_counter_ns()-start)/1e6, 4)

        def ask(lines, question):
            start = perf_counter_ns()
            turns = long_reference.conversation(prompt, "\n".join([*lines, question]))
            (spoken, cut), = generate([turns])
            value = decode(spoken, cut, conflict=True)
            cuts.append(cut)
            return dict(ns=perf_counter_ns()-start, spoken=spoken, value=value, evidence=(),
                        setup_hits=0, attribute=None)

        scores = {}
        for name in ("detour", "assent"):
            cuts = []
            result = trial.evaluate(ask, name, reference=True)
            result["cuts"] = sum(cuts)
            result["format_failures"] = result["total"]["abstained"]-sum(cuts)
            scores[name] = result
        return dict(scores=scores, system=system, files=pins, prompt=prompt,
                    gpu_peak_allocated_bytes=torch.cuda.max_memory_allocated())


def reference_run():
    import torch

    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        pins = long_reference.files()
        torch.cuda.reset_peak_memory_stats()
        start = perf_counter_ns()
        generate, system = long_reference.load()
        torch.cuda.synchronize()
        load_ms = round((perf_counter_ns()-start)/1e6, 4)

        def ask(lines, question):
            start = perf_counter_ns()
            turns = long_reference.conversation(INSTRUCTION, "\n".join([*lines, question]))
            (spoken, cut), = generate([turns])
            value = decode(spoken, cut)
            return dict(ns=perf_counter_ns()-start, spoken=spoken, value=value, evidence=(),
                        setup_hits=0, reference=True, cut=cut, attribute=None)

        fresh = scope_eval.evaluate(ask, blind=True)
        total = fresh["total"]
        return dict(fresh=fresh, system=system, files=pins, prompt=INSTRUCTION,
                    format_failures=total["abstained"]-total["cut"],
                    load_ms=load_ms, gpu_peak_allocated_bytes=torch.cuda.max_memory_allocated())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commitment", action="store_true")
    run = commitment_run if parser.parse_args().commitment else reference_run
    print(json.dumps(run(), sort_keys=True, indent=2))
