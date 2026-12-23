"""Unrouted role comparison. Run python -B experiments/role_score.py reference.

Before running, predict 72 numeric questions, eight explicit refusal targets
and no solved direction pairs for a fixed operand order. Expect the greedy
GPU reference to solve fewer than half of the 16 signed pairs and at least
one controls pair, and to return fewer than 505 exact answers on all 1,000
public problems under the strict signed-integer prompt. Freeze the prompt
for both sets. Load the labels only after the corresponding predictions.
No updates, retries, per-task routing or grading by another language model.
"""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re
import sys
from time import perf_counter_ns
from unittest.mock import patch

if __package__:
    from . import public_chat
    from .operation_program import Program, Python
else:
    import public_chat
    from operation_program import Program, Python


HERE = Path(__file__).resolve().parent
BLIND = "858dd9271c80c024aee6f2b11f50824e1c716bb1fb720c6edc02af2d20e9b475"
KEYS = "156c6dd8f120037b4ec3326218e24d2af65dc01ef4cf8c712faa33560d30ce74"
SECOND = "3d3d37181626f0e382c2ab629b7abeb342932cd3792ff78e8f444ac257ab04bf"
SECOND_KEYS = "f299022a3c5a9d953e0dc49a93af576a84b9ed207da6578ec1d7dea3efc0012b"
THIRD = "620c5eec2120b63344d2882c807b50f3803367fbbc004592a28ae0dfaf3e6f6b"
THIRD_KEYS = "3413ab960d2bacae599aa079d0f9032328af18dac11536a796dcd0e2b2a9e77b"
PROMPT = ("Solve the user's word problem. Return only the signed integer answer in digits, "
          "using a minus sign for negative values. Return MISSING if the answer cannot be determined.")


def _read(name, expected):
    source = (HERE / name).read_text(encoding="utf8")
    if sha256(source.encode()).hexdigest() != expected:
        raise ValueError(f"Changed {name}")
    rows = json.loads(source)
    if [r["id"] for r in rows] != list(range(1, 41)):
        raise ValueError("Incomplete stories")
    return rows


def _predict(raw, infer):
    predictions, times = [], []
    for question in raw:
        start = perf_counter_ns()
        value, program = infer(question)
        times.append((perf_counter_ns()-start)/1e6)
        if not (value is None or type(value) is int or type(value) is str and value == "missing"):
            raise ValueError("Expected integer, missing or None")
        predictions.append((value, None if program is None else tuple(program)))
    return predictions, times


@dataclass(frozen=True)
class _Outcome:
    value: int | str | None
    proposal: tuple | None
    right: bool
    target: tuple | None

    @property
    def exact(self):
        return self.target is not None and self.proposal == self.target


def _check(output, values, answer, target):
    value, proposal = output
    if proposal is not None:
        actual = Program.decode(proposal).execute(values, Python)
        if value != actual:
            raise ValueError("Output disagrees with program")
    return _Outcome(value, proposal, value == answer, target)


def _counts(rows):
    """All results stay in the denominator. Missing is a decision, silence is not."""
    right = sum(r.right for r in rows)
    unscored = sum(r.value is None for r in rows)
    numbers = sum(type(r.value) is int for r in rows)
    return dict(total=len(rows), right=right, wrong=len(rows)-right-unscored,
                wrong_numbers=sum(type(r.value) is int and not r.right for r in rows),
                missing=sum(r.value == "missing" for r in rows), unscored=unscored,
                coverage=(len(rows)-unscored)/len(rows), numbers=numbers)


def _programs(rows):
    result = _counts(rows)
    proposed = [r for r in rows if r.proposal is not None]
    result["proposed"] = len(proposed)
    checks = dict(operation=lambda r: r.proposal[0] == r.target[0],
                  unordered=lambda r: set(r.proposal[1:]) == set(r.target[1:]),
                  ordered=lambda r: r.proposal[1:] == r.target[1:],
                  exact=lambda r: r.exact)
    for name, check in checks.items():
        result[name] = sum(check(r) for r in proposed) if proposed else None
    return result


def _complete(rows, groups):
    """Keep the original question indices even for unscored or unbound answers."""
    bound = [g for g in groups if all(rows[i].target is not None for i in g)]
    has_program = any(rows[i].proposal is not None for g in bound for i in g)
    return dict(total=len(groups), numeric=sum(all(rows[i].right for i in g) for g in groups),
                bound=len(bound),
                exact=sum(all(rows[i].exact for i in g) for g in bound) if has_program else None)


def _summary(rows, times, predictions):
    counts = _counts(rows)
    total = sum(times)
    timing = dict(first_ms=round(times[0], 4), seconds=round(total/1000, 5),
                  ms_per_right=round(total/counts["right"], 4) if counts["right"] else None,
                  **public_chat.distribution(times[1:]))
    choices = sha256(json.dumps(predictions, separators=(",", ":")).encode()).hexdigest()
    return dict(**counts, timing=timing, choices_sha256=choices)


def _fresh_key(row, values):
    if row is None:
        return "missing", None
    op, left, right, answer = row
    choice = op, left, right
    if type(answer) is not int or Program.decode(choice).execute(values, Python) != answer:
        raise ValueError("Fresh key disagrees with exact arithmetic")
    return answer, choice


def cohort(second, third):
    if second and third:
        raise ValueError("Select one cohort")
    if third:
        return "vector_role", THIRD, THIRD_KEYS
    if second:
        return "second_role", SECOND, SECOND_KEYS
    return "role", BLIND, KEYS


def fresh(infer, *, second=False, third=False):
    """Independent calls on all 80 questions. No targets or story IDs reach infer."""
    name, blind, labels = cohort(second, third)
    stories = _read(name+"_blind.json", blind)
    prompts = [s["body"].strip()+" "+s[q].strip() for s in stories for q in ("a", "b")]
    predictions, times = _predict(prompts, infer)
    keys = _read(name+"_keys.json", labels)
    rows = []
    for i, (story, key) in enumerate(zip(stories, keys, strict=True)):
        values = tuple(map(int, re.findall(r"[0-9]+", story["body"])))
        for j, q in enumerate(("a", "b")):
            answer, target = _fresh_key(key[q], values)
            rows.append(_check(predictions[2*i+j], values, answer, target))
    numeric = [r for r in rows if r.target is not None]
    controls = [r for r in rows if r.target is None]
    if len(numeric) != 72 or len(controls) != 8:
        raise ValueError("Unexpected fresh roster")
    pairs = [(i, i+1) for i in range(0, len(rows), 2)]
    groups = {}
    for label, subset in (("direction", pairs[:16]), ("pair", pairs[16:24]),
                          ("operation", pairs[24:32]), ("control", pairs[32:])):
        counts = _counts([rows[i] for p in subset for i in p])
        complete = _complete(rows, subset)
        groups[label] = dict(**counts, pairs=complete["numeric"], exact_pairs=complete["exact"])
    return dict(**_summary(rows, times, predictions), numeric=_programs(numeric),
                controls=_counts(controls), pairs=sum(g["pairs"] for g in groups.values()),
                groups=groups, status="".join("+" if r.right else "-" if r.value is None else "x"
                                             for r in rows))


def public(infer):
    """All SVAMP questions in pinned source order. Never publish individual outputs."""
    _, size, pin = public_chat.PINS["SVAMP"]
    data = (public_chat.DATA / "SVAMP.json").read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError("SVAMP source changed")
    prompts = [s["Body"].strip()+" "+s["Question"].strip() for s in json.loads(data)]
    if len(prompts) != size:
        raise ValueError("Incomplete SVAMP archive")
    predictions, times = _predict(prompts, infer)

    with patch.object(sys, "path", [str(HERE), *sys.path]):
        import question_families as families
        labels, counts = families.public_rows()
        audit, _, groups = families.public_audit(labels, counts)
    if (audit["total"], counts["bound"], len(groups), audit["pairs"]["direction"]) != (1000, 755, 117, 63):
        raise ValueError("Changed public contrasts")
    rows = [_check(out, r.sample[0].values, r.answer, r.target)
            for out, r in zip(predictions, labels, strict=True)]
    pairs = defaultdict(list)
    for group in groups:
        for i, j in combinations(group, 2):
            kind = families.change(rows[i].target, rows[j].target)
            if kind != "same":
                pairs[kind].append((i, j))
    return dict(**_summary(rows, times, predictions), groups=_complete(rows, groups),
                bound=_programs([r for r in rows if r.target is not None]),
                matched=_programs([rows[i] for g in groups for i in g]),
                pairs={name: _complete(rows, part) for name, part in pairs.items()},
                groups_sha256=audit["groups_sha256"], labels_sha256=audit["labels_sha256"])


def strict(text, cut):
    if cut:
        return None
    token = text.strip()
    if token == "MISSING":
        return "missing"
    return int(token) if re.fullmatch(r"[+-]?[0-9]+", token) else None


def reference(*, second=False, third=False):
    # Avoid shadowing Hugging Face's tokenizers package with experiments/tokenizers.py.
    clean = [str(HERE.parent), *(p for p in sys.path if Path(p).resolve() != HERE)]
    with (patch.object(sys, "path", clean),
          patch("socket.socket.connect", side_effect=AssertionError("network")) as connect,
          patch("socket.socket.connect_ex", side_effect=AssertionError("network")) as connect_ex):
        import torch
        from experiments import long_reference as ref
        torch.set_num_threads(1)
        pins = ref.files()
        start = perf_counter_ns()
        with torch.inference_mode():
            generate, system = ref.load()
            system["load_ms"] = round((perf_counter_ns()-start)/1e6, 4)
            result = dict(system=system, files=pins, prompt=PROMPT, blind=BLIND, keys=KEYS,
                          svamp=public_chat.PINS["SVAMP"][2])

            def ask(question):
                (text, cut), = generate([ref.conversation(PROMPT, question)])
                replies.append((text, cut))
                return strict(text, cut), None

            if second or third:
                _, blind, labels = cohort(second, third)
                result.update(blind=blind, keys=labels)
                del result["svamp"]
            for score in ((fresh,) if second or third else (fresh, public)):
                replies = []
                report = score(ask, second=second, third=third) if score is fresh else score(ask)
                report.update(cuts=sum(cut for _, cut in replies),
                              replies_sha256=sha256(json.dumps(replies).encode()).hexdigest())
                result[score.__name__] = report
        connect.assert_not_called()
        connect_ex.assert_not_called()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["reference", "replication", "vector"])
    args = parser.parse_args()
    print(json.dumps(reference(second=args.mode == "replication", third=args.mode == "vector"),
                     indent=2, sort_keys=True))
