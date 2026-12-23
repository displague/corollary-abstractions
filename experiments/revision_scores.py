"""ADR 0158. The evaluator sees labels only after the response and trace seals."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import re

import deferred_scores as original
import system_cases as cases

INPUT = "313165154c4f6747b0a3d9541d9f4bcd6cf81a09953268c178fc7e96431385c7"
LABELS = "822d6fdfaadc660fc05c43bcbc53f327b46cd124246ffbd165868723fa655c85"
SEALS = "c3d035508743bd4f2c543b20aca3ea667ad9b098dd877b57ea765926c0ac2abc"
FREEZE = "0c34593cd3f8cd8e3184d07b0e1adaaa28f4ba48c8b4349637b9d85e12757692"
MODES = ("edit", "retain", "unknown", "repair")


def frozen():
    return cases.suite.digest({name: sha256((cases.HERE/name).read_text(encoding="utf8").encode()).hexdigest()
                               for name in (*original.FROZEN, "revision_state.py", "revision_chat.py",
                                            "revision_worker.py", "role_mask.py", "dialogue.py",
                                            "people_chat.py", "grounded_edit.py", "binding_reader.py")})


def source(messages, address):
    turn, position = address
    if type(turn) is not int or turn not in range(1, len(messages)) or type(position) is not int:
        raise ValueError("Source must precede question")
    values = re.findall(r"\d+", messages[turn-1])
    if position not in range(1, len(values)+1):
        raise ValueError("No such source")
    return int(values[position-1])


def validate(lines, keys):
    if len(lines) != 32 or len(keys) != len(lines):
        raise ValueError("Incomplete revision test")
    for i in range(0, 32, 4):
        rows, labels = lines[i:i+4], keys[i:i+4]
        if (any(len(r) != n or r[:2] != rows[0][:2] or r[-1] != rows[0][-1]
                for r, n in zip(rows, (4, 4, 4, 5), strict=True))
                or rows[3][:3] != rows[2][:3] or len({r[2] for r in rows[:3]}) != 3
                or len({(k["unit"], k["target"]) for k in labels}) != 1
                or labels[0]["answer"] == labels[1]["answer"]):
            raise ValueError(f"Inconsistent controls at {i+1}")
        for mode, row, k in zip(MODES, rows, labels, strict=True):
            value, refs = k["answer"], k["proof"]
            if (not k["why"].strip() or not k["unit"] or not k["target"]
                    or k["target"].casefold() not in row[-1].casefold()):
                raise ValueError("Missing independent justification")
            if mode == "unknown":
                if value is not None or refs is not None:
                    raise ValueError("Withdrawal must be unresolved")
                continue
            if type(value) is not int or value < 1 or len({tuple(p) for p in refs}) != 3:
                raise ValueError("Expected positive answer and distinct addresses")
            amount, out, per = (source(row, p) for p in refs)
            if (min(amount, out, per) <= 0 or value*per != amount*out
                    or max(p[0] for p in refs) != {"edit": 3, "retain": 2, "repair": 4}[mode]):
                raise ValueError("Incorrect answer or provenance")


def load():
    if frozen() != FREEZE:
        raise ValueError("Changed revision reader after freeze")
    rows = cases.pinned(cases.HERE/"revision_inputs.json", INPUT)
    keys = cases.pinned(cases.HERE/"revision_keys.json", LABELS)
    validate(rows, keys)
    return rows, keys, cases.pinned(cases.HERE/"revision_seals.json", SEALS)


def latest(lines, *, stale=False, first_unit=False):
    """First rate, first observation. Optionally overwrite by overlapping next-token units."""
    def quantities(text):
        return {unit: int(value) for value, unit in re.findall(r"(\d+)\s+([^\W\d_]+)", text.casefold())}

    terms = quantities(lines[0])
    query = [w for w in re.findall(r"[^\W\d_]+", lines[-1].casefold()) if w in terms]
    if len(terms) != 2 or not query or (not first_unit and len(set(query)) != 1):
        return None
    wanted = query[0]
    basis, = terms.keys()-{wanted}
    amount = None
    for text in lines[1:2] if stale else lines[1:-1]:
        row = quantities(text)
        if terms.keys() <= row.keys():
            terms = {u: row[u] for u in terms}
        elif basis in row:
            amount = row[basis]
    return Fraction(amount*terms[wanted], terms[basis]) if amount is not None and terms[basis] else None


def grade(values, keys):
    codes = ""
    if len(keys) != 32:
        raise ValueError("Incomplete revision schedule")
    stale = []
    for i, (value, k) in enumerate(zip(values, keys, strict=True)):
        if k["answer"] is None:
            codes += "." if value is None else "!"
        else:
            codes += "u" if value is None else "c" if value == k["answer"] else "w"
        if codes[-1] in "w!" and value == keys[i//4*4+1]["answer"]:
            stale.append(i+1)
    return dict(codes=codes, **cases.counts("".join(c for c in codes if c in "cwu")),
                stale_value=stale, extra=codes.count("!"),
                by_kind={k: dict(Counter(codes[j::4])) for j, k in enumerate(MODES)},
                complete=sum(codes[i:i+4] == "cc.c" for i in range(0, 32, 4)))


def score(replies, states, keys):
    numbers = [cases.numeric(row[-1]) for row in replies]
    numeric = grade(numbers, keys)
    units, wrong_owner, wrong_source, proofs = "", [], [], []
    claims, provided = [], []
    for i, (code, row, trace, key) in enumerate(zip(numeric["codes"], replies, states, keys, strict=True)):
        valid = code == "c" and cases.result_unit(row[-1]) == key["unit"].casefold()
        units += "+" if valid else "-" if code in "cwu" else code
        frame = original.current(trace[-1])
        if frame and frame["claim"]:
            claims.append(i+1)
            if Fraction(frame["claim"][1]) != numbers[i]:
                raise ValueError("Claim does not match response")
            correct_owner = original.owner(frame["claim"][0]) == key["target"].casefold()
            if not correct_owner:
                wrong_owner.append(i+1)
            if "proof" in frame:
                provided.append(i+1)
                if frame["proof"] != key["proof"]:
                    wrong_source.append(i+1)
                elif valid and correct_owner:
                    proofs.append(i+1)
    return dict(numeric=numeric, unit_hits=units, number_and_unit=units.count("+"),
                complete_with_unit=sum(units[i:i+4] == "++.+" for i in range(0, 32, 4)),
                claims=claims, supplied_proofs=provided, wrong_claim_owner=wrong_owner,
                wrong_claim_source=wrong_source, verified=proofs,
                unknown_unparsed_digits=[i+1 for i in range(2, 32, 4) if cases.unparsed_number(replies[i][-1])],
                premature_answers=sum(cases.numeric(t) is not None for row in replies for t in row[:-1]),
                questions=sum(t.rstrip().endswith("?") for row in replies for t in row),
                seal=cases.suite.digest(list(zip(replies, states, strict=True))))
