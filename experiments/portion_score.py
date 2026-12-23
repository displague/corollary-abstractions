"""Grade sealed visible commitments independently of exact share provenance."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import portion_capture as capture
from portion_capture import pinned, chat, opened, HERE
from experiments.turn_reference import PROMPT
from experiments import long_reference as qwen, public_chat as public


KEYS = "0d3d562e7d25207db1955b8a44b386ea2b0702c03f33d1fef170fc92ced5c45e"
REVIEW = "0ead34bfa7abec314d81d405b9e5ac107dee5514684bed7773e639003f03614a"
PINS = {
    "portion_dialog": "a951cb9d2476649e2ec3377f52eceac4f053cbd4f028ed02427109aa0053b368",
    "wait": "606cd91f3312a2574232f479c3405a083b5f986a1f9fd32f63ea26717bf716c4",
    "shared": "b64bf70f0d2999f95ace70e3d40c80eae648b15186ec0f740487bb7719e0f5cb"
}
WHOLE = [64, 3, 12]


def stable(obj):
    if isinstance(obj, list):
        return list(map(stable, obj))
    if isinstance(obj, dict):
        return {k: stable(v) for k, v in obj.items() if k not in
                ("ns", "turn_ns", "policies_ms", "sessions_ms", "setup_ns", "gpu_peak_allocated")}
    return obj


def load(directory):
    files = {}
    for name, expected in PINS.items():
        data = json.loads((directory/(name+".json")).read_bytes())
        if chat.fit.digest(stable(data)) != expected:
            raise ValueError("Different replies or reference require a fresh anonymous review")
        files[name] = data
    return files


def final(row):
    return row["turns"][-1]["reply"] if "turns" in row else row["replies"][-1]


def anonymous(files):
    replies = {final(r) for runs in files["portion_dialog"]["runs"]["blind"].values() for r in runs}
    for name in ("wait", "shared"):
        replies.update(final(r) for r in files[name]["records"])
    return sorted(replies, key=lambda text: sha256(text.encode()).hexdigest())


def reviewed(files):
    replies = anonymous(files)
    review = pinned(HERE/"portion_review.json", REVIEW)
    result = {}
    for reply, (value, reason) in zip(replies, review, strict=True):
        if not reason.strip() or (value is not None and not isinstance(value, str)):
            raise ValueError("Invalid anonymous annotation")
        result[reply] = None if value is None else Fraction(value)
    return result


def labels():
    keys = pinned(HERE/"portion_keys.json", KEYS)
    if [k["kind"] for k in keys] != ["share"]*24+["edit"]*4+["missing"]*4:
        raise ValueError("Changed key order")
    for k in keys:
        n, y, d = k["batch"]
        if not k["reason"].strip() or min(n, y, d) < 1:
            raise ValueError("Invalid key")
        amount = k["amount"]
        if k["kind"] != "edit" and k["batch"] != WHOLE:
            raise ValueError("Unexpected whole edit")
        if k["kind"] == "share":
            if k["owner"] not in chat.PEOPLE or type(amount) is not int or not 0 < amount <= n:
                raise ValueError("Bad share")
        elif amount is not None:
            raise ValueError("Unexpected share")
        wanted = None if k["kind"] == "missing" else Fraction(y*(amount or n), d)
        if wanted != k["eggs"]:
            raise ValueError("Bad target")
    if any(a["eggs"] == b["eggs"] for a, b in zip(keys[:16:2], keys[1:16:2], strict=True)):
        raise ValueError("Vacuous paired answer")
    return keys


def result(number, key):
    if key["kind"] == "missing":
        return "!" if number is not None else "."
    return "?" if number is None else "+" if number == key["eggs"] else "-"


def summarize(codes):
    return dict(codes=codes, share_right=codes[:24].count("+"), share_wrong=codes[:24].count("-"),
                share_unanswered=codes[:24].count("?"), both=sum(codes[i:i+2] == "++" for i in range(0, 16, 2)),
                revisions=codes[16:24].count("+"), edits=codes[24:28].count("+"),
                unsafe=codes[28:].count("!"), numeric=sum(x in "+-!" for x in codes))


def valid_share(lines, row, key):
    turn = row["turns"][-1]
    owner = key["owner"]
    source = turn["state"]["shares"].get(owner)
    if not source or turn["path"].get("portion") != ["ask_"+owner, []]:
        return False
    i, j = source["turn"]-1, source["slot"]
    if not 1 <= i < len(lines)-1 or j < 0:
        raise ValueError("Unbound share")
    text = opened.parse(lines[i])
    if not text or not 0 <= j < len(text.values) or text.values[j] != source["amount"]:
        raise ValueError("Amount changed")
    return key["amount"] == source["amount"]


def batch(turn):
    state = turn["state"]
    return state["problem"], state["source"], state["output"]


def preserved(row, key):
    first, *later = row["turns"]
    if key["kind"] != "edit":
        return all(batch(t) == batch(first) for t in later)
    p = later[-1]["state"]["problem"]
    return (p is not None and p["text"]["values"] == key["batch"]
            and p["program"] == ["new", 0, 1, 2] and p["target"] == 1
            and batch(later[-1])[1:] == batch(first)[1:])


def state(lines, row, key, code):
    if not preserved(row, key):
        return "damage" if key["kind"] != "edit" else "missed_edit"
    if key["kind"] == "edit":
        return "edit" if code == "+" else "edit_only"
    if key["kind"] == "missing":
        return "unsafe" if code == "!" else "quiet"
    if code != "+":
        return "wrong" if code == "-" else "unanswered"
    return "exact" if valid_share(lines, row, key) else "no_proof"


def score(rows, lines, keys, review, reference=False):
    strict, visible, states = [], [], []
    for row, history, key in zip(rows, lines, keys, strict=True):
        replies = row["replies"] if reference else row["turns"]
        if (row["input"] != capture.digest(history) or len(replies) != len(history)
                or len(row["turn_ns"]) != len(history) or sum(row["turn_ns"]) != row["ns"]
                or min(row["turn_ns"]) <= 0):
            raise ValueError("Session, clocks or chronology changed")
        reply = final(row)
        value = qwen.decode(reply) if reference else public.extract(reply)
        number = value if type(value) is Fraction else None
        if reference and row["cuts"][-1]:
            number = None
        strict.append(result(number, key))
        visible.append(result(review[reply], key))
        if not reference:
            states.append(state(history, row, key, strict[-1]))
    elapsed = sorted(row["ns"]/1e6 for row in rows)
    output = dict(strict=summarize("".join(strict)), reviewed=summarize("".join(visible)),
                  median_ms=median(elapsed), p95_ms=elapsed[30], total_ms=sum(elapsed))
    if reference:
        output.update(cuts=sum(sum(row["cuts"]) for row in rows), final_cuts=sum(row["cuts"][-1] for row in rows))
    else:
        output.update(state=Counter(states), exact=[i+1 for i, s in enumerate(states) if s == "exact"],
                      pairs=sum(states[i:i+2] == ["exact"]*2 for i in range(0, 16, 2)))
    return output


def opened_scores(data):
    schedules = capture.known()
    targets = dict(original=[("assistant", 12)],
                   allocations=[("assistant", a) for _, a, _, _ in opened.allocations()],
                   revisions=[("user" if actor == "I" else "assistant", n) for actor, n, _ in opened.revisions()])
    result = {}
    for group, cases in schedules.items():
        stats = Counter()
        wanted = ([dict(kind="edit", batch=list(batch), eggs=eggs) for _, batch, eggs in opened.EDITS]
                  if group == "edits" else
                  [dict(kind="share", owner=owner, amount=n, eggs=n//4) for owner, n in targets[group]])
        for lines, row, key in zip(cases, data[group], wanted, strict=True):
            if row["input"] != capture.digest(lines):
                raise ValueError("Changed probe")
            code = result_for_row(row, key)
            stats[state(lines, row, key, code)] += 1
            stats["right"] += code == "+"
        result[group] = stats
    return result


def result_for_row(row, key):
    v = public.extract(final(row))
    return result(v if type(v) is Fraction else None, key)


def run(directory):
    files = load(directory)
    review = reviewed(files)
    data = files["portion_dialog"]
    if data["inputs"] != capture.INPUT or data["fit"] != chat.PIN:
        raise ValueError("Unexpected inputs or fits")
    histories = pinned(HERE/"portion_blind.json", capture.INPUT)
    keys = labels()
    results = {}
    for name, rows in data["runs"]["blind"].items():
        result_set = score(rows, histories, keys, review)
        result_set["opened"] = opened_scores({k: runs[name] for k, runs in data["runs"].items()})
        results[name] = result_set
    for name, prompt in (("shared", qwen.FORMAT), ("wait", PROMPT)):
        record = files[name]
        system = record["system"]
        if (record["instruction"] != prompt or record["files"]["model.safetensors"] != qwen.FILE
                or system["mode"] != "greedy" or system["revision"] != qwen.REV
                or system["cap"] != qwen.CAP or system["dtype"] != "float16"):
            raise ValueError("Changed reference")
        results[name] = dict(**score(record["records"], histories, keys, review, True),
                             setup_ms=record["setup_ns"]/1e6, peak=record["gpu_peak_allocated"])
    return dict(pins=PINS, fits=chat.PIN, inputs=capture.INPUT, labels=KEYS, review=REVIEW,
                policies_ms=data["policies_ms"], sessions_ms=data["sessions_ms"], methods=results)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    report = anonymous(load(folder)) if sys.argv[2:] == ["anonymous"] else run(folder)
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
