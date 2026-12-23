"""Offline, independently keyed owner and item swaps. See CROSSED.md."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns

from experiments.owner_choice import plain, report
from experiments.owner_choice.records import digest
from . import in_chat, scope_eval

HISTORY = "24489ddb7bb34e1b316f05696c7342ac190d115bbc1b899f53b40e54e7f85f6a"
KEY = "0f18c49feb957b636a76d6492e60d6e21533b78fdd959b0719ef98fc4206fef1"


class Agreement:
    """Independent session state for every reader, including on disagreement."""
    def __init__(self, candidates):
        self.candidates = tuple(candidates)
        if len(self.candidates) < 2:
            raise ValueError("Require multiple readers")
        self.reset()

    def reset(self):
        for candidate in self.candidates:
            candidate.reset()
        self.last = self.pending = None

    @property
    def lines(self):
        return any(c.lines for c in self.candidates)

    def reply(self, text):
        self.last = None
        turns = [c.reply(text) for c in self.candidates]
        head = self.candidates[0].last
        if head is None or not all(c.last == head for c in self.candidates):
            return None
        self.last = head
        return turns[0]


def panel(model_map, sparse, full):
    from .inventory import Candidate
    from dialogue import Chat

    def create():
        words = [v for v in model_map.values() if v.arm == "words"]
        parts = [Candidate(m) for m in words]
        if full:
            parts.extend(Candidate(m, sparse) for m in words)
            parts.append(Candidate(sparse=sparse))
        return Chat(candidate=Agreement(parts))
    return create


def read(filename, expected):
    text = Path(__file__).with_name(filename).read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != expected:
        raise ValueError("Changed crossed input")
    rows = json.loads(text)
    if [r["id"] for r in rows] != list(range(1, 25)):
        raise ValueError("Unexpected order")
    return rows


def score(answers, rows, labels, reference):
    if len(answers) != 2 * len(rows):
        raise ValueError("Partial pair")
    cases = []
    for i, (row, lab) in enumerate(zip(rows, labels, strict=True)):
        if (lab["id"] != row["id"] or lab["absent"] != [None, None] or lab["present"][0] is None
                or lab["attribute"] not in ("limit", "now")):
            raise ValueError("Bad swap key")
        results = []
        for j, role in enumerate(("present", "absent")):
            result = answers[2*i+j]
            results.append(scope_eval._score(result, lab["attribute"], lab[role], row["lines"], reference))
        p, a = results
        numeric = type(answers[2*i+1]["value"]) is int
        cases.append(dict(
            pairs=p["correct"] and a["correct"], value_pairs=p["numeric"] and a["numeric"],
            present=p["correct"], sourced=p["checked"], missing=a["correct"],
            false_number=numeric, value_safe=p["numeric"] and not numeric and not a["intercepted"]
            and not a["unsupported"],
            source_safe=p["checked"] and not numeric and not a["intercepted"] and not a["unsupported"],
            source_pairs=p["checked"] and a["correct"], wrong_numbers=p["bad_number"] + a["bad_number"],
            wrong_scope=p["wrong_scope"] + a["wrong_scope"], wrong=p["wrong"] + a["wrong"],
            abstained=p["abstained"] + a["abstained"], setup=p["intercepted"] + a["intercepted"],
            unsupported=p["unsupported"] + a["unsupported"]))

    def sums(group):
        return {k: sum(c[k] for c in group) for k in cases[0]}
    return dict(total=sums(cases), owner=sums(cases[::2]), item=sums(cases[1::2]),
                now=sums(cases[:12]), limit=sums(cases[12:]), timing=report.timing(answers),
                responses=digest([a["spoken"] for a in answers]), per_story=digest(cases))


def evaluate(run, reference=False):
    rows = read("crossed_blind.json", HISTORY)
    answers = [run(list(r["lines"]), r[k]) for r in rows for k in ("present", "absent")]
    return score(answers, rows, read("crossed_keys.json", KEY), reference)


def scripts(factory):
    from whole_chat_cases import CASES
    result = {}
    for case in CASES:
        chat = factory()
        result[case.name] = [in_chat.message(chat, line)[0] for line in case.turns]
    if len(result) != 16:
        raise ValueError("Changed scripts")
    return result


def regressions(default, observed):
    # Publish hashes and positions, no transcript contents.
    return {name: [i for i, (a, b) in enumerate(zip(expected, observed[name], strict=True)) if a != b]
            for name, expected in default.items() if observed[name] != expected}


def chat():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from . import scope_compare as sc
    models, sparse = sc.scope_native.load_all(), sc.scope_sparse.Sparse()
    methods = dict(sc.panel(models, sparse))
    methods.update(agree=panel(models, sparse, False), strict=panel(models, sparse, True))
    result = {}
    original = scripts(methods["default"])
    for name, factory in methods.items():
        def run(lines, q):
            return scope_eval.chat_request(factory, lines, q)
        measured = evaluate(run)
        after = scripts(factory)
        measured.update(regressions=regressions(original, after), script_digest=digest(after))
        if name in ("agree", "strict"):
            measured["open_properties"] = scope_eval.evaluate(run)
        result[name] = measured
    return result


def reference():
    from experiments import long_reference
    from experiments.owner_choice.reference import decode
    import torch
    with torch.inference_mode():
        pins = long_reference.files()
        generate, system = long_reference.load()

        def request(lines, q):
            start = perf_counter_ns()
            turns = long_reference.conversation(in_chat.INSTRUCTION, "\n".join([*lines, q]))
            (spoken, cut), = generate([turns])
            answer = decode(spoken, cut)
            if answer in ("ask", "refuse"):
                answer = None
            return dict(ns=perf_counter_ns()-start, spoken=spoken, value=answer, evidence=(),
                        setup_hits=0, cut=cut, attribute=None)
        return dict(files=pins, system=system, prompt=in_chat.INSTRUCTION,
                    scores=evaluate(request, reference=True))


if __name__ == "__main__":
    import torch
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("chat", "reference"))
    options = parser.parse_args()
    torch.set_num_threads(1)
    with plain.offline():
        output = (chat if options.mode == "chat" else reference)()
    print(json.dumps(output, sort_keys=True, indent=2))
