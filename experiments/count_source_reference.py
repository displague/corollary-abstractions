"""Offline two-turn Qwen capture for COUNT-SOURCE.md, without answer keys.

Pass a JSON array of [scene, question] pairs on standard input to
python -B -m experiments.count_source_reference or call run(schedule).
"""
from hashlib import sha256
import json
import sys
from time import perf_counter_ns

from experiments import long_reference as reference
from experiments.owner_choice import plain


def digest(pair):
    """Bind both user messages, including whitespace and the turn boundary."""
    return sha256(json.dumps(pair).encode()).hexdigest()


def _session(generate, pair):
    scene, question = pair
    start = perf_counter_ns()
    messages = reference.conversation(reference.FORMAT, scene)
    (first, first_cut), = generate([messages])
    middle = perf_counter_ns()
    # Even a truncated first reply is what the user saw. Replay it verbatim.
    history = [*messages, dict(role="assistant", content=first), dict(role="user", content=question)]
    (final, final_cut), = generate([history])
    end = perf_counter_ns()
    return dict(input=digest(pair), replies=[first, final], cuts=[first_cut, final_cut],
                first_ns=middle-start, final_ns=end-middle, ns=end-start)


def run(schedule):
    """Use one loaded model and a fresh history for every scheduled pair."""
    schedule = list(schedule)
    if not schedule or any(not isinstance(pair, (tuple, list)) or len(pair) != 2
                           or not all(isinstance(s, str) and s.strip() for s in pair)
                           for pair in schedule):
        raise ValueError("Expected nonempty scene and question pairs")

    import torch
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        files = reference.files()
        start = perf_counter_ns()
        generate, system = reference.load()
        torch.cuda.synchronize()
        setup = perf_counter_ns()-start
        torch.cuda.reset_peak_memory_stats()
        records = []
        for i, pair in enumerate(schedule, 1):
            records.append(_session(generate, pair))
            if i % 5 == 0:
                print(i, file=sys.stderr, flush=True)
        if files != reference.files():
            raise ValueError("Changed reference checkpoint")
        return dict(files=files, system=system, instruction=reference.FORMAT, setup_ns=setup,
                    gpu_peak_allocated=torch.cuda.max_memory_allocated(), records=records)


if __name__ == "__main__":
    print(json.dumps(run(json.load(sys.stdin.buffer))))
