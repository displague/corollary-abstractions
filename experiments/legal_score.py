"""Score all openings and audit covered roles, blind commitments and forced controls."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from experiments import legal_reference as reference
import legal_capture as capture
import portion_score as grade
from portion_capture import digest, pinned, HERE, chat


KEYS = "6cf285f3f3a93150afb1ad522f20a1d58380b6d1f98e3087f17c833686d0fe10"
REVIEW = "f9881f53569e847d2dcea7aa3818b8189eb21f95ee43820edfcb51536593d799"
PINS = {
    "legal_dialog": "40cfa1911622e1789a43cb1288cde0a30921627f600462c205a6cada3ec376d3",
    "legal_reference": "78014ac4c9ec484b737abe7547852ac0a1bf04cdf7d6f24b8d8a1ed2a58bfe6d",
    "preserve_dialog": "ec8649f75b65a9b6ebb5f27869795fd4491225129968b03e6166f4d6f3e44117"
}


def number(value):
    return value if type(value) is Fraction else None


def labels(lines):
    keys = pinned(HERE/"legal_keys.json", KEYS)
    for key, text in zip(keys, lines, strict=True):
        kind = key["kind"]
        terms = chat.parse(text).values
        d = key["divisor"]
        if (not key["reason"].strip() or (kind == "missing") != (key["answer"] is None)
                or (kind == "rate") != (d is not None)):
            raise ValueError("Invalid independent key")
        if d is not None:
            if d not in (1, 2, 3) or len(terms) != 3 or len(set(terms)) != 3:
                raise ValueError("Expected three distinct addresses")
            if fixed(terms, d) != Fraction(key["answer"]):
                raise ValueError("Incorrect divisor key")
        if kind == "product" and (len(terms) != 2 or terms[0]*terms[1] != Fraction(key["answer"])):
            raise ValueError("Incorrect product key")
    if Counter(k["divisor"] for k in keys) != {None: 24, 1: 8, 2: 8, 3: 8}:
        raise ValueError("Unbalanced opening schedule")
    return keys


def fixed(terms, d):
    i, j = [n for n in range(3) if n != d-1]
    return Fraction(terms[i]*terms[j], terms[d-1])


def summarize(values, keys):
    codes = []
    for value, key in zip(values, keys, strict=True):
        if key["kind"] == "missing":
            codes.append("!" if value is not None else ".")
        else:
            codes.append("?" if value is None else "+" if value == Fraction(key["answer"]) else "-")
    def totals(subset):
        c = Counter(subset)
        return dict(correct=c["+"], wrong=c["-"], unanswered=c["?"], extra=c["!"], quiet=c["."])
    return dict(codes="".join(codes), **totals(codes),
                kinds={name: totals(c for c, k in zip(codes, keys) if k["kind"] == name)
                       for name in sorted({k["kind"] for k in keys})},
                rates=[totals(c for c, k in zip(codes, keys) if k["divisor"] == d) for d in (1, 2, 3)])


def read(directory):
    files = {}
    for name, pin in PINS.items():
        data = json.loads((directory/(name+".json")).read_bytes())
        if data["inputs"] != reference.INPUT or chat.fit.digest(grade.stable(data)) != pin:
            raise ValueError("Changed captures require a fresh review")
        files[name] = data
    system = files["legal_reference"]["system"]
    if (system["revision"] != grade.qwen.REV or system["mode"] != "greedy"
            or system["cap"] != grade.qwen.CAP or system["dtype"] != "float16"
            or files["legal_reference"]["files"]["model.safetensors"] != grade.qwen.FILE
            or files["legal_reference"]["instructions"] != reference.history.PROMPTS):
        raise ValueError("Changed public reference")
    return files


def score(rows, lines, keys, review, llm):
    strict, reviewed, elapsed = [], [], []
    cuts = 0
    for row, line in zip(rows, lines, strict=True):
        if (row["input"] != digest([line]) or row["turn_ns"] != [row["ns"]]
                or row["ns"] <= 0 or len(row["replies" if llm else "turns"]) != 1):
            raise ValueError("Misaligned history")
        reply = grade.final(row)
        value = grade.qwen.decode(reply) if llm else grade.public.extract(reply)
        if llm and row["cuts"][0]:
            cuts += 1
            value = None
        strict.append(number(value))
        reviewed.append(review[reply])
        elapsed.append(row["ns"]/1e6)
    return dict(strict=summarize(strict, keys), reviewed=summarize(reviewed, keys),
                median_ms=median(elapsed), p95_ms=sorted(elapsed)[45], total_ms=sum(elapsed), cuts=cuts)


def run(directory):
    files = read(directory)
    llm = files["legal_reference"]
    prior = files["legal_dialog"]["runs"]
    second = files["preserve_dialog"]["runs"]
    lines = reference.schedule(HERE)
    keys = labels(lines)
    for group in prior:
        for arm in ("plain", "base"):
            if grade.stable(prior[group][arm]) != grade.stable(second[group][arm]):
                raise ValueError("Changed control sessions")
    methods = {**prior["blind"], **llm["records"]}
    anonymous = {grade.final(r) for rows in methods.values() for r in rows}
    reviews = pinned(HERE/"legal_review.json", REVIEW)
    order = sorted(anonymous, key=lambda text: sha256(text.encode()).hexdigest())
    commitments = {}
    for text, (value, reason) in zip(order, reviews, strict=True):
        if not reason.strip() or value is not None and type(value) is not str:
            raise ValueError("Invalid commitment")
        commitments[text] = Fraction(value) if value is not None else None
    # An opened follow-up may reuse labels only for byte-identical replies.
    methods["preserve"] = second["blind"]["legal"]
    results = {k: score(rows, lines, keys, commitments, k in llm["records"]) for k, rows in methods.items()}
    screen = {**prior["screen"], "preserve": second["screen"]["legal"]}
    opened = {k: sum(number(grade.public.extract(grade.final(row))) == 24 for row in rows)
              for k, rows in screen.items()}
    rates = [chat.parse(t).values for t, k in zip(lines, keys, strict=True) if k["kind"] == "rate"]
    targets = [k for k in keys if k["kind"] == "rate"]
    controls = {d: summarize([fixed(r, d) for r in rates], targets) for d in (1, 2, 3)}
    return dict(inputs=reference.INPUT, keys=KEYS, review=REVIEW, pins=PINS, methods=results,
                fixed_on_rates=controls, screen=opened, setup_ms=llm["setup_ns"]/1e6,
                gpu_peak_allocated=llm["gpu_peak_allocated"],
                stats={n: files[n]["stats"] for n in ("legal_dialog", "preserve_dialog")})


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, indent=2, allow_nan=False))
