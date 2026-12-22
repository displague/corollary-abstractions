"""Compare both typed implementations on identical requests before enabling native chat."""
import json
from statistics import median
from time import perf_counter_ns

import expression_engine as engines
from expression_parity import BINARY, qualify
from public_chat import cases, digest, extract, PINS


def measure():
    native = engines.Native(engines.BINARY)
    result = dict(binary=digest(engines.BINARY), checks=qualify(BINARY, native.evaluate))
    methods = {"rust": native.evaluate, "python": engines.formal_expression.evaluate}
    tasks = ("boolean_expressions", "multistep_arithmetic_two")
    rows = [row for k in tasks for row in cases(k)]
    times = {name: [] for name in methods}
    for turn in range(6):
        for i, (raw, expected) in enumerate(rows):
            values = []
            for name in (methods if (i+turn) % 2 else reversed(methods)):
                method = methods[name]
                start = perf_counter_ns()
                answer = method(raw)
                elapsed = perf_counter_ns()-start
                if turn:
                    times[name].append(elapsed)
                values.append(answer)
            if values[0] != values[1]:
                raise ValueError(f"Disagreement on question {i}")
            if turn == 0 and (values[0] is None or extract(values[0]) != expected):
                raise ValueError(f"Wrong formal result on question {i}")
    result["items"] = len(rows)
    result["rounds"] = 5
    result["sources"] = [PINS[t][2] for t in tasks]
    for name, timings in times.items():
        result[name] = dict(median_ns=median(timings),
                            by_task_ns={t: median(v for k, v in enumerate(timings)
                                                 if k % len(rows)//250 == j) for j, t in enumerate(tasks)},
                            round_ns=[sum(timings[i:i+len(rows)]) for i in range(0, len(timings), len(rows))])
    return result


if __name__ == "__main__":
    print(json.dumps(measure(), indent=2))
