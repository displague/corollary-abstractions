"""The public shared and numeric instructions, one independent history at a time."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch
from experiments import history_reference as history


INPUT = "45558a115b153849a485a590b16dab769d079cb6c32aaf218f57276394e25896"


def schedule(directory):
    text = (directory/"plans_blind.json").read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != INPUT:
        raise ValueError("Changed opening questions")
    rows = json.loads(text)
    if ([len(h) for h in rows] != [1]*48+[3]*16
            or any(type(h) is not list or any(type(t) is not str or not t.strip() for t in h)
                   for h in rows)):
        raise ValueError("Unexpected history")
    return rows


def run(directory, *, reader=schedule, inputs=INPUT):
    schedule_rows = reader(directory)
    reference = history.reference
    files = reference.files()
    start = perf_counter_ns()
    generate, system = reference.load()
    torch.cuda.synchronize()
    setup = perf_counter_ns()-start
    torch.cuda.reset_peak_memory_stats()
    names = list(history.PROMPTS)
    results = {k: [] for k in names}
    for i, line in enumerate(schedule_rows):
        for name in names[::1 if i % 2 else -1]:
            results[name].append(history._session(generate, line, history.PROMPTS[name]))
    if files != reference.files():
        raise ValueError("Changed model")
    return dict(inputs=inputs, system=system, files=files, instructions=history.PROMPTS,
                records=results, setup_ns=setup, gpu_peak_allocated=torch.cuda.max_memory_allocated())


if __name__ == "__main__":
    torch.set_num_threads(1)
    with history.plain.offline(), torch.inference_mode():
        print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, allow_nan=False))
