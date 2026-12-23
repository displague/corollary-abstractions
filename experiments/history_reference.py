"""Offline Qwen capture for independent histories of two to five user turns.

Pipe a JSON array of arrays of strings into
python -B -m experiments.history_reference --prompt shared
or run separately with --prompt numeric. No answer keys are needed.

Expect each turn to see only its own prior exchange, including verbatim
truncated replies. Expect turn times to sum to session time, and two-turn
input digests to agree with count_source_reference under either prompt.
"""
import argparse
from itertools import pairwise
import json
import sys
from time import perf_counter_ns

from experiments import long_reference as reference
from experiments.count_source_reference import digest
from experiments.owner_choice import plain

PROMPTS = {"shared": reference.FORMAT, "numeric": reference.NUMERIC}


def _session(generate, history, instruction):
    replies, cuts = [], []
    times = [perf_counter_ns()]
    messages = [dict(role="system", content=instruction)]
    for user in history:
        messages.append(dict(role="user", content=user))
        (reply, cut), = generate([messages.copy()])
        messages.append(dict(role="assistant", content=reply))
        replies.append(reply)
        cuts.append(cut)
        times.append(perf_counter_ns())
    return dict(input=digest(history), replies=replies, cuts=cuts, ns=times[-1]-times[0],
                turn_ns=[end-start for start, end in pairwise(times)])


def run(schedule, prompt):
    """Use one loaded model per schedule and one named prompt, shared or numeric."""
    if not isinstance(prompt, str) or prompt not in PROMPTS:
        raise ValueError("Expected shared or numeric prompt")
    instruction = PROMPTS[prompt]
    if (not isinstance(schedule, (tuple, list)) or not schedule
            or any(not isinstance(history, (tuple, list)) or not 2 <= len(history) <= 5
                   or not all(isinstance(s, str) and s.strip() for s in history)
                   for history in schedule)):
        raise ValueError("Expected histories of two to five nonempty user messages")

    import torch
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        files = reference.files()
        start = perf_counter_ns()
        generate, system = reference.load()
        torch.cuda.synchronize()
        setup = perf_counter_ns()-start
        if (system.get("revision") != reference.REV or system.get("mode") != "greedy"
                or system.get("cap") != reference.CAP):
            raise ValueError("Unexpected reference revision or decoder")
        torch.cuda.reset_peak_memory_stats()
        records = []
        for i, history in enumerate(schedule, 1):
            records.append(_session(generate, history, instruction))
            if i % 5 == 0:
                print(i, file=sys.stderr, flush=True)
        if files != reference.files():
            raise ValueError("Changed reference checkpoint")
        return dict(files=files, system=system, instruction=instruction, setup_ns=setup,
                    gpu_peak_allocated=torch.cuda.max_memory_allocated(), records=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prompt", choices=PROMPTS, required=True)
    args = parser.parse_args()
    print(json.dumps(run(json.load(sys.stdin.buffer), args.prompt)))
