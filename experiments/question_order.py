"""ADR 0098. Unrouted, single-question decisions on fixed pairs and opened public groups."""
import argparse
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import platform
import re
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

import question_contrasts as contrasts
import question_families as families
import train_addresses as addresses
import train_requested

HERE = Path(__file__).resolve().parent
with patch.object(sys, "path", [str(HERE.parent), *sys.path]):
    from experiments import public_chat

PIN = "739e58680b6417287725ba0befe6c2e3f0d4fdfe8a943b4ed43b51c5dd048732"
PROMPT = ("Solve the user's word problem. Return only the signed integer answer in digits, "
          "using a minus sign for negative values. Return MISSING if the answer cannot be determined.")


def challenge():
    text = (HERE / "direction_pairs.json").read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != PIN:
        raise ValueError("Changed direction pairs")
    raw, gold = [], []
    for i, row in enumerate(json.loads(text)):
        a, b = row["positive"], row["negative"]
        for key, left, right in (("forward", a, b), ("reverse", b, a)):
            raw.append(row["facts"].strip() + " " + row[key].strip())
            sample = addresses.prepare(raw[-1])
            if sample is None or len(sample[0].values) != 2 + (i >= 12):
                raise ValueError("Changed input coverage")
            p = (1, left, right)
            gold.append((p, contrasts.execute(sample, p)))
        if not gold[-1][1] or gold[-1][1] != -gold[-2][1]:
            raise ValueError("Vacuous signed comparison")
    if len(set(raw)) != 48 or sum(y > 0 for _, y in gold[::2]) != 12:
        raise ValueError("Expected 24 unique balanced pairs")
    return raw, gold


def strict(text, cut):
    if not cut and re.fullmatch(r"[+-]?[0-9]+", text.strip()):
        return int(text)
    return None


def signed(raw, gold, infer):
    timed, predictions = [], []
    for q in raw:
        start = perf_counter_ns()
        output = infer(q)
        timed.append((perf_counter_ns()-start)/1e6)
        predictions.append(output)
    symbols, exact = "", ""
    for (value, selected), (program, target) in zip(predictions, gold, strict=True):
        symbols += "-" if value is None else "+" if value == target else "x"
        if selected is not None:
            exact += "+" if program == selected else "x"

    def pairs(s):
        return sum(a == b == "+" for a, b in zip(s[::2], s[1::2], strict=True))

    return dict(right=symbols.count("+"), wrong=symbols.count("x"), unanswered=symbols.count("-"),
                pairs=pairs(symbols), clean=pairs(symbols[:24]), distractor=pairs(symbols[24:]),
                exact=exact.count("+") if exact else None, programs=pairs(exact) if exact else None,
                status=symbols, choices=families.digest(predictions),
                timing=dict(first_ms=round(timed[0], 4), seconds=round(sum(timed)/1000, 5),
                            **public_chat.distribution(timed[1:])))


def solve(model, raw):
    sample = addresses.prepare(raw)
    program = model.predict(sample)
    return contrasts.execute(sample, program), program


def reference(raw, gold):
    # The local tokenizers.py would otherwise shadow Hugging Face's package.
    clean = [str(HERE.parent), *(p for p in sys.path if Path(p).resolve() != HERE)]
    with patch.object(sys, "path", clean):
        return _reference(raw, gold)


def _reference(raw, gold):
    from experiments import long_reference as ref
    pins = ref.files()
    generate, system = ref.load()
    responses = []

    def ask(question):
        (text, cut), = generate([ref.conversation(PROMPT, question)])
        responses.append((text, cut))
        return strict(text, cut), None

    result = signed(raw, gold, ask)
    result.update(cuts=sum(cut for _, cut in responses), system=system, files=pins,
                  prompt=PROMPT, replies=families.digest(responses))
    return result


def collisions(model, rows, groups):
    # Include actual padding and all floats. No rounding, learned vocabulary or
    # model output can tell two rows apart when all four tensors coincide.
    inputs = addresses.encode([r.sample for r in rows], model.vocab, model.arm)
    counts = dict.fromkeys(contrasts.CHANGES, 0)
    for group in groups:
        for i, j in combinations(group, 2):
            kind = families.change(rows[i].target, rows[j].target)
            if kind != "same" and all(torch.equal(t[i], t[j]) for t in inputs):
                counts[kind] += 1
    return counts


def tiny(raw, gold):
    _, rows, groups, originals = families.roster()
    new = addresses.load_all()
    if json.loads(addresses.REPORT.read_bytes())["inputs"] != json.loads(train_requested.REPORT.read_bytes())["inputs"]:
        raise ValueError("Unmatched training records")
    train, *_ = addresses.dataset()
    opened = {addresses.prepare(q)[0].words for q, _ in train}
    if any(addresses.prepare(q)[0].words in opened for q in raw):
        raise ValueError("Repeated training question")
    samples = [row.sample for row in rows]
    source = {**originals, **new}
    if len(source) != 18:
        raise ValueError("Missing fit")
    result = dict(system=dict(python=platform.python_version(), torch=str(torch.__version__),
                              threads=torch.get_num_threads()), signed={}, svamp={})
    for name, model in source.items():
        result["signed"][name] = signed(raw, gold, lambda q: solve(model, q))
        if name in originals:
            continue
        logits = torch.cat([model.scores(samples[i:i+addresses.BATCH])
                            for i in range(0, len(samples), addresses.BATCH)])
        direct, count = contrasts.decode(samples, logits)
        reversed_raw = list(model.predict_many(samples[::-1]))[::-1]
        result["svamp"][name] = dict(
            collisions=collisions(model, rows, groups), raw=contrasts.score(rows, groups, direct),
            count=contrasts.score(rows, groups, count),
            changed_on_reversal=sum(a != b for a, b in zip(direct, reversed_raw, strict=True)))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["tiny", "reference"])
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    torch.set_num_threads(1)
    with (patch("socket.socket.connect", side_effect=AssertionError("network")) as connect,
          patch("socket.socket.connect_ex", side_effect=AssertionError("network")) as connect_ex,
          torch.inference_mode()):
        result = (tiny if args.mode == "tiny" else reference)(*challenge())
        connect.assert_not_called()
        connect_ex.assert_not_called()
    with args.out.open("x", encoding="utf8", newline="\n") as out:
        json.dump({"source": PIN, args.mode: result}, out, sort_keys=True, indent=2)
        out.write("\n")
