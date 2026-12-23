"""Fresh inventory stimuli. The Qwen reference uses the shared public prompt."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import argparse
from time import perf_counter_ns

import torch

from experiments import long_reference as reference
from experiments.owner_choice import plain


INPUTS = "bad197bc7a42d1c2caee60466fd53d98500823828f39dfe4d90053861f83424f"


def rows():
    raw = Path(__file__).with_name("inventory_context_blind.json").read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != INPUTS:
        raise ValueError("Changed inventory writer")
    cases = json.loads(raw)
    if [r["id"] for r in cases] != list(range(1, 25)):
        raise ValueError("Invalid story roster")
    for r in cases:
        q = r["questions"]
        if (set(r) != {"id", "scene", "questions"} or len(set(q)) != len(q)
                or len(q) != (2 if r["id"] <= 16 else 1) or not r["scene"].strip()
                or not all(s.strip() for s in q)):
            raise ValueError("Invalid inventory question")
    return cases


def schedule():
    items = [(r["scene"], q) for r in rows() for q in r["questions"]]
    if len(set(items)) != 40:
        raise ValueError("Repeated test question")
    return items


def run(prompt=reference.FORMAT):
    files = reference.files()
    start = perf_counter_ns()
    generate, system = reference.load()
    setup = perf_counter_ns()-start
    torch.cuda.reset_peak_memory_stats()
    records = []
    for i, pair in enumerate(schedule(), 1):
        messages = reference.conversation(prompt, " ".join(pair))
        (text, cut), ms = reference.timed(generate, messages)
        records.append(dict(reply=text, cut=cut, ns=round(ms*1e6)))
        if i % 5 == 0:
            print(i, file=sys.stderr, flush=True)
    return dict(inputs=INPUTS, system=system, files=files, instruction=prompt,
                setup_ns=setup, gpu_peak_allocated=torch.cuda.max_memory_allocated(), records=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--numeric", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(reference.NUMERIC if args.numeric else reference.FORMAT)))
