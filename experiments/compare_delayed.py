"""Replay synthetic corrections. No devices. See delayed_predictions.md."""

from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import http.client
import json
from pathlib import Path
import re
import statistics
import time

import torch

import delayed_contract as contract
import delayed_rules
import natural_model
import natural_rules
from natural_language import CUE

HERE = Path(__file__).resolve().parent
DIGEST = "9a5e831e34a3e6b94a259370bc977b8558e33d43bdf94d3720f7f16cebe846ce"
REQUEST = "In ten minutes, turn off the downstairs lights if nobody is downstairs then."
ROOMS = contract.DOWNSTAIRS
MODEL = "qwen3:4b-instruct"


def examples():
    raw = (HERE / "delayed_corrections.json").read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("correction sample changed")
    rows = json.loads(raw)
    if (len(set(r["text"] for r in rows)) != 18 or
            Counter(r["exclude"] for r in rows) != Counter(hall=4, den=4, kitchen=4) + Counter({None: 6})):
        raise ValueError("wrong population")
    return rows


def mentioned(text):
    return re.findall(r"\b(?:hall|den|kitchen)\b", text.casefold())


def mask(text):
    """A change means 'exclude'. Negated changes may be dropped by the binder."""
    text = text.casefold().replace("’", "'")
    if re.search(r"\b(or|either|maybe|unsure|one of|which one|might|perhaps|forget which)\b", text):
        return (), {}
    text = re.sub(r"\b(?:don't|do not|never|not) (?:turn|switch|shut|cut|touch|include)\b",
                  "omit", text)
    text = re.sub(r"\b(?:leave|keep) (?:the )?lights? (?:in|for)\b", "omit", text)
    text = re.sub(r"\b(?:instead of|rather than)\b", "insteadof", text)
    text = re.sub(r"\b(?:i mean|make that|on second thought)\b", "actually", text)
    tokens, names = [], {}
    for word in re.findall(r"[a-z]+|[.,!?;—]", text):
        if word in ROOMS:
            names[len(tokens)] = word
            tokens.append("Q")
        elif word in {"leave", "exclude", "except", "skip", "omit", "spare", "keep", "save", "excluding"}:
            tokens.append("F")
        elif word in {"stays", "remains", "unchanged"}:
            tokens.append("S")
        elif word in {"off", "include", "no"}:
            tokens.append("NOT")
        elif word in CUE:
            tokens.append(CUE[word])
        elif not word.isalpha() and tokens and tokens[-1] != "SEP":
            tokens.append("SEP")
    if names and not natural_model.OPS.intersection(tokens):
        # An elliptical reply can omit the verb. Both policies get the same expansion.
        if "on" in text.split() or "not" in text.split():
            tokens.append("S")
    return tuple(tokens), names


def binder(text, bind):
    tokens, names = mask(text)
    if not names or not natural_model.OPS.intersection(tokens):
        return None
    links = bind(tokens)
    if not links or len(links) != 1:
        return None
    return names[next(iter(links.values()))]


def _unique(items):
    data = dict(items)
    if len(items) != len(data):
        raise ValueError("duplicate field")
    return data


def local(text):
    """Optional CPU smoke run with one constrained categorical reply per example."""
    payload = {
        "model": MODEL, "stream": False, "options": {"temperature": 0, "num_predict": 30, "num_gpu": 0},
        "format": {"type": "object", "properties": {
            "exclude": {"type": "string", "enum": [*ROOMS, "unclear"]}},
            "required": ["exclude"], "additionalProperties": False},
        "messages": [
            {"role": "system", "content": "Synthetic text only. The downstairs lights are hall, den, "
             "kitchen. The user changes which rooms are included. Choose the one room that must stay "
             "on after the correction. If the room is ambiguous, return unclear."},
            {"role": "user", "content": REQUEST},
            {"role": "user", "content": text},
        ],
    }
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=60)
    try:
        conn.request("POST", "/api/chat", json.dumps(payload), {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f"local service returned {response.status}")
        raw = response.read(16385)
        if len(raw) > 16384 or response.length not in (None, 0):
            raise ValueError("oversized or incomplete local response")
        reply = json.loads(raw, object_pairs_hook=_unique)
    finally:
        conn.close()
    if (not isinstance(reply, dict) or "error" in reply or reply.get("model") != MODEL
            or reply.get("done_reason") != "stop" or reply.get("done") is not True):
        raise ValueError("incomplete local response")
    message = reply.get("message")
    if (not isinstance(message, dict) or message.get("role") != "assistant" or
            message.get("tool_calls") or message.get("thinking") or not isinstance(message.get("content"), str)):
        raise ValueError("invalid local response")
    obj = json.loads(message["content"], object_pairs_hook=_unique)
    if not isinstance(obj, dict) or set(obj) != {"exclude"} or obj["exclude"] not in (*ROOMS, "unclear"):
        raise ValueError("invalid proposal")
    return None if obj["exclude"] == "unclear" else obj["exclude"]


def plan(exclude):
    """Only the room is inferred. All other fields are fixed by the first turn."""
    if exclude is None:
        return None
    if exclude not in ROOMS:
        raise ValueError("unknown target")
    return {"action": "off", "due": 600, "condition": "vacant", "sample": "firing",
            "targets": [room for room in ROOMS if room != exclude]}


def score(proposed, expected):
    if expected is None:
        return ("decline" if proposed is None else "wrong"), None
    # Change coordinate system for the checker only. Do not identify the expected
    # room to the proposer. Each permutation is a bijection of the three rooms.
    rename = {expected: "kitchen", "kitchen": expected}
    canonical = () if proposed is None else tuple(rename.get(t, t) for t in proposed["targets"])
    verdict = contract.check_intent(dict(proposed, targets=list(canonical)) if proposed else {})

    def compiled(w):
        if w.generation != 2 or not w.authorized or not w.fresh or w.current != "vacant":
            return ()
        return canonical

    checked = contract.check_plan(compiled)
    if (checked["correct"] == checked["total"]) != (verdict == "match"):
        raise AssertionError("language and simulated plan checks diverged")
    return {"match": "correct", "mismatch": "wrong", "clarify": "miss"}[verdict], checked


def evaluate(rows, policy):
    # Warm on a separate construction example. Benchmark only the proposal.
    policy("Except the hall.")
    elapsed, records, worlds = [], [], Counter()
    for i, row in enumerate(rows, 1):
        start = time.perf_counter_ns()
        excluded = policy(row["text"])
        elapsed.append((time.perf_counter_ns() - start) / 1e6)
        outcome, checked = score(plan(excluded), row["exclude"])
        if checked:
            worlds.update({k: v for k, v in checked.items() if k != "simulated"})
        records.append({"id": i, "exclude": excluded, "outcome": outcome})
    return {"summary": dict(Counter(r["outcome"] for r in records)), "worlds": dict(worlds),
            "rows": records, "median_ms": round(statistics.median(elapsed), 4),
            "p95_nearest_rank_ms": round(max(elapsed), 4)}


def run(report, device, ollama):
    rows = examples()
    results = {"simulated": True, "sha256_lf": DIGEST, "first_turn": REQUEST, "torch": str(torch.__version__),
               "training_device": device, "policies": {}}

    def measure(name, policy):
        result = evaluate(rows, policy)
        results["policies"][name] = result
        print(name, result["summary"], result["worlds"], flush=True)

    measure("always_ask", lambda text: None)
    for name, index in (("first", 0), ("last", -1)):
        measure(name, lambda text: (mentioned(text) or [None])[index])
    measure("rules", delayed_rules.exclude)
    measure("symbolic_transfer", lambda text: binder(text, natural_rules.bind))
    train = natural_model.data()
    for seed in natural_model.SEEDS:
        model = natural_model.train(seed, train, device)
        measure(f"tiny_{seed}", lambda text: binder(text, model.bind))
    if ollama:
        try:
            measure(MODEL, local)
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError, RuntimeError) as error:
            results["unmeasured"] = {MODEL: type(error).__name__}
            print("Unmeasured local reader", type(error).__name__)
    report.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


def show():
    """Compare saved proposals turn by turn, without fitting or sending any text."""
    saved = json.loads((HERE / "results/delayed_first.json").read_text(encoding="utf-8"))
    if saved["sha256_lf"] != DIGEST:
        raise ValueError("unexpected sample")
    rows = examples()
    print("SIMULATION ONLY. The first request, schedule and guard are supplied.")
    print("t=0", saved["first_turn"])
    print("t=30 Each example corrects that same initial request independently.")
    print(f"{'Reader':<22} Correct  Wrong  Missed  Declined unclear")
    for name, p in saved["policies"].items():
        c = p["summary"]
        print(f"{name:<22} {c.get('correct',0):>7} {c.get('wrong',0):>6} "
              f"{c.get('miss',0):>7} {c.get('decline',0):>17}")
    for i, row in enumerate(rows, 1):
        groups = {}
        for name, p in saved["policies"].items():
            item = p["rows"][i-1]
            if item["id"] != i:
                raise ValueError("misaligned saved rows")
            groups.setdefault(item["exclude"] or "ask", []).append(name)
        print(f"\n{i}. {row['text']}\nExpected to keep on or ask — {row['exclude'] or 'ask'}")
        for label, names in groups.items():
            print(f"  {label:8} {' / '.join(names)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--report", type=Path)
    action.add_argument("--show", action="store_true", help="inspect the original run")
    parser.add_argument("--ollama", action="store_true", help="send the synthetic prompts to local Ollama")
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = parser.parse_args()
    torch.set_num_threads(2)
    if args.show:
        show()
    else:
        run(args.report, args.device, args.ollama)
