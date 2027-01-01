"""Gate the shared Rust session on every opened conversation set and trap.

    python scripts/session_gate.py            check against the record
    python scripts/session_gate.py --record   write the record after a decision
    python scripts/session_gate.py --exe X    score another build

It fails if a recorded right answer is lost, or a wrong answer appears that
the record does not already admit.
"""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT/"experiments/rust_executor/target/release"/("ordinary.exe" if sys.platform == "win32" else "ordinary")
RECORD = ROOT/"experiments/session_gate.json"
SETS = ("totals_blind", "claims_blind", "forms_blind", "elimination_blind", "roles_blind", "omitted_blind",
        "elimination_traps", "recall_traps", "unread_traps", "kind_traps", "story_traps")
SCALING = ("natural_a", "natural_b", "natural_c", "natural_d", "natural_e",
           "natural_f", "natural_g")
# Two people receive something and a third only looks on (ADR 0226).
OBSERVERS = {"links_blind": "links_keys", "links_repeat": "links_repeat_keys"}
RATES = ("rates_a", "rates_b", "rates_c")
# Mixed lists and what belongs (ADR 0231).
COUNTING = tuple(f"counting_{x}" for x in "abcdef")
# Whole word problems by two authors, and corrections by a third (ADR 0234).
STORIES = ("story_blind",)
AMOUNT = re.compile(r"(?:that.s|comes to|gives) (\d+)", re.I)
STATED = re.compile(r"(?:that.s|comes to|gives|takes) (?:about )?(?:day )?(\d+ \d+/\d+|\d+/\d+|\d+(?:\.\d+)?)", re.I)

ENDS = re.compile(r"(?:is|=) (\d+(?:\.\d+)?)\.$")


def score(exe):
    asked = []
    for name in SETS:
        data = json.loads((ROOT/f"experiments/{name}.json").read_text(encoding="utf-8"))
        for group, rows in data.items():
            asked += [(f"{name}/{group}/{r[0]}", r[1], r[2]) for r in rows]
    for name in SCALING:
        rows = json.loads((ROOT/f"experiments/{name}.json").read_text(encoding="utf-8"))
        asked += [(f"{name}/{r['kind']}/{i}", [r["question"]], [r]) for i, r in enumerate(rows)]
    for name in (*RATES, *COUNTING, *STORIES):
        data = json.loads((ROOT/f"experiments/{name}.json").read_text(encoding="utf-8"))
        for group, rows in data.items():
            asked += [(f"{name}/{group}/{i}", [" ".join(t.split()) for t in r["turns"]], r["want"]) for i, r in enumerate(rows)]
    for name, keys in OBSERVERS.items():
        rows, keys = (json.loads((ROOT/f"experiments/{f}.json").read_text(encoding="utf-8")) for f in (name, keys))
        for i, (r, k) in enumerate(zip(rows, keys, strict=True)):
            amounts = re.findall(r"\d+", r["text"])
            for who in k["names"]:
                want = amounts[k["owners"].index(who)] if who in k["owners"] and len(amounts) > 1 else "no share"
                asked.append((f"{name}/{'owner' if want != 'no share' else 'observer'}/{i}/{who}",
                              [r["text"], f"How many {r['source']} does {who.capitalize()} have?"], [None, want]))
    text = "".join("reset\n" + "\n".join(turns) + "\n" for _, turns, _ in asked)
    done = subprocess.run([str(exe)], input=text, capture_output=True, encoding="utf-8", cwd=ROOT)
    lines, at, out = [json.loads(x) for x in done.stdout.splitlines()], 0, {}
    if len(lines) != sum(1 + len(turns) for _, turns, _ in asked):
        raise SystemExit("The session stopped early: " + done.stderr[-400:])
    for key, turns, wants in asked:
        for n, (want, reply) in enumerate(zip(wants, lines[at+1:at+1+len(turns)])):
            if want is None:
                continue
            verdict = "none"
            if isinstance(want, dict):
                law = reply["evidence"].get("scaling")
                if reply["kind"] == "answer":
                    same = law and (law["output"], law["changes"]) == (want["output"], want["changes"])
                    verdict = "right" if same else "wrong"
            elif key.startswith(("rates_", *STORIES)):
                if reply["kind"] == "answer":
                    found = STATED.search(reply["text"]) or ENDS.search(reply["text"])
                    same = found and want != "ASK" and sum(map(Fraction, found[1].split())) == Fraction(want)
                    verdict = "right" if same else "wrong"
            elif reply["kind"] == "answer":
                found = AMOUNT.search(reply["text"])
                verdict = "right" if found and found[1] == str(want) else "wrong"
            out[f"{key}/{n}"] = verdict
        at += 1 + len(turns)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--exe", default=EXE)
    p.add_argument("--record", action="store_true")
    a = p.parse_args()
    subprocess.run([sys.executable, ROOT/"scripts/export_laws.py", "--check"], check=True)
    got = score(a.exe)
    for name in (*SETS, *SCALING, *RATES, *COUNTING, *STORIES, *OBSERVERS):
        mine = [v for k, v in got.items() if k.startswith(name)]
        print(f"{name:20}" + "  ".join(f"{v} {mine.count(v):3}" for v in ("right", "wrong", "none")))
    if a.record:
        kept = {v: sorted(k for k in got if got[k] == v) for v in ("right", "wrong")}
        RECORD.write_text(json.dumps(kept, indent=1) + "\n", encoding="utf-8", newline="\n")
        return 0
    want = json.loads(RECORD.read_text(encoding="utf-8"))
    lost = [k for k in want["right"] if got.get(k) != "right"]
    wrong = [k for k, v in got.items() if v == "wrong" and k not in want["wrong"]]
    gained = [k for k, v in got.items() if v == "right" and k not in want["right"]]
    print("gained", gained, "\nlost", lost, "\nnew wrong", wrong)
    return bool(lost or wrong)


if __name__ == "__main__":
    sys.exit(main())
