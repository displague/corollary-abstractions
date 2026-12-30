"""Score the running session, plain chat or a small local model on public tests.

    python scripts/session_benchmarks.py --fetch            get and pin the AIME files
    python scripts/session_benchmarks.py                    the Rust session, as the APIs serve it
    python scripts/session_benchmarks.py --chat             plain chat, with its Python fallback
    python scripts/session_benchmarks.py --qwen AIME        Qwen2.5-1.5B-Instruct on this GPU
    ... --record                                            keep the counts

Questions stay in data_sources/archives, which Git ignores. Only counts are kept.
A reply is right if its stated answer equals the key. A refusal is "none".
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiments import public_chat as public  # noqa: E402

EXE = ROOT/"experiments/rust_executor/target/release"/("ordinary.exe" if sys.platform == "win32" else "ordinary")
RECORD = ROOT/"experiments/session_benchmarks.json"
FOLDER = ROOT/"data_sources/archives/aime"
HUB = "https://huggingface.co/datasets/math-ai/{0}/resolve/{1}/{2}"
AIME = {  # 2025 and 2026. Apache-2.0 on the dataset cards. The contest text stays local.
    "aime25": ("563bb8404243c5f09de6ec262f2db674fe5bce9b", "test.jsonl", 
               "b4e273c02d3e7fe1b74b59eae768fc8230bfb0f79539890cb56f4361caac0331"),
    "aime26": ("79037aebdb6580008fb960d17cb21fd3099083e3", "aime2026.jsonl", 
               "52822957957a3f577d1e9706c36a66a8108a3f99b6aff424cfb72dff0094a9ee"),
}
STATED = re.compile(r"(?:that.s|comes to|gives|takes|would be|I get)\s+(?:about )?(?:day )?(\d+ \d+/\d+|\d+/\d+|\d+(?:\.\d+)?|true|false)", re.I)


def fetch():
    from urllib.request import urlopen
    FOLDER.mkdir(parents=True, exist_ok=True)
    for name, (revision, file, pin) in AIME.items():
        path = FOLDER/f"{name}{Path(file).suffix}"
        if not path.exists():
            with urlopen(HUB.format(name, revision, file), timeout=30) as f:
                raw = f.read(2_000_000)
            if sha256(raw).hexdigest() != pin:
                raise SystemExit(f"{name} is not the pinned file: {sha256(raw).hexdigest()}")
            path.write_bytes(raw)


def asdiv():
    """One-step story problems, from the files `fetch_sources.py` pins. Opened on 2026-12-30."""
    import csv
    pins = {f["id"]: f["sha256"] for f in json.loads((ROOT/"data_sources/manifest.json").read_text(encoding="utf-8"))["sources"]
            if f["id"].startswith("roles-asdiv-a-")}
    out = []
    for part in ("train", "dev"):
        path = ROOT/f"data_sources/archives/role-source/cv_asdiv-a/{part}.csv"
        if not path.exists():
            raise SystemExit(f"Fetch roles-asdiv-a-{part} with scripts/fetch_sources.py")
        if sha256(path.read_bytes()).hexdigest() != pins[f"roles-asdiv-a-{part}"]:
            raise SystemExit(f"ASDiv-A {part} changed")
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                numbers, plain = row["Numbers"].split(), lambda n: n.removesuffix(".0")
                q = re.sub(r"\bnumber(\d)\b", lambda m: plain(numbers[int(m[1])]), row["Question"])
                # The file rounds a third to 0.333.
                out.append((re.sub(r" (?=[.,?!;:'])", "", q), public.parse(plain(row["Answer"])).limit_denominator(100)))
    return out


def cases(task):
    if task == "ASDiv-A":
        return asdiv()
    if task != "AIME":
        return public.cases(task)
    out = []
    for name, (_, file, pin) in AIME.items():
        path = FOLDER/f"{name}{Path(file).suffix}"
        if not path.exists():
            raise SystemExit("The AIME files are missing. Run with --fetch.")
        if sha256(path.read_bytes()).hexdigest() != pin:
            raise SystemExit(f"{path.name} changed")
        rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]
        for r in rows:
            out.append((r["problem"], public.parse(str(r["answer"]))))
    if len(out) != 60 or any(a is None for _, a in out):
        raise SystemExit("Expected 60 AIME questions with keys")
    return out


TASKS = ("AIME", "ASDiv-A", *public.PINS)


def stated(text):
    if (value := public.extract(text)) is not None:
        return value
    if not (m := STATED.search(text)):
        return None
    found = m[1].casefold()
    if found in ("true", "false"):
        return found
    return sum(map(public.parse, found.split()))


def session(rows, exe=EXE):
    """The same library both APIs and plain chat load."""
    flat = [" ".join(q.split()) for q, _ in rows]
    # The session refuses a message over 600 characters.
    long = [i for i, q in enumerate(flat) if len(q) > 600]
    flat = ["?" if i in long else q for i, q in enumerate(flat)]

    def run(part):
        done = subprocess.run([str(exe)], input="".join(f"reset\n{q}\n" for q in part),
                              capture_output=True, encoding="utf-8", cwd=ROOT)
        got = [json.loads(x) for x in done.stdout.splitlines()][1::2]
        if len(got) != len(part):
            raise SystemExit("The session stopped early: " + done.stderr[-300:])
        return got

    # Every question starts from a reset, so four sessions can share them.
    size = max(1, -(-len(flat) // 4))
    with ThreadPoolExecutor(4) as pool:
        lines = [x for part in pool.map(run, [flat[i:i+size] for i in range(0, len(flat), size)]) for x in part]
    return [x["text"] if x["kind"] == "answer" and i not in long else None
            for i, x in enumerate(lines)]


def chat(rows):
    sys.path.insert(0, str(ROOT/"experiments"))
    from dialogue import Chat
    from scripts import ordinary_native
    native, other = ordinary_native.Session("cli"), Chat()
    if not other.weights.is_file():
        raise SystemExit(f"Plain chat needs {other.weights}")
    out = []
    for q, _ in rows:
        for text in ("reset", " ".join(q.split())):
            try:
                reply = native.reply(text)
                legacy = native.prompt == "legacy"
            except ValueError:
                reply, legacy = {"text": ""}, False
            if text == "reset" or legacy:
                old = other.reply(text)
        out.append((old or "") if legacy else reply["text"])
    return out


def release(rows, session):
    """A whole-session setup from the v0.29 comparison, all of it our own."""
    out = []
    for q, _ in rows:
        session.reply("reset")
        out.append(session.reply(" ".join(q.split())))
    return out


def qwen(rows, cap):
    from experiments import long_reference as reference
    here = str(ROOT/"experiments")
    sys.path[:] = [p for p in sys.path if p != here]
    reference.files()
    reference.CAP = cap
    generate, system = reference.load()
    out = []
    for i in range(0, len(rows), 15):
        part = generate([reference.conversation(reference.FORMAT, q) for q, _ in rows[i:i+15]])
        for raw, cut in part:
            boxed = re.findall(r"\\boxed\{([^{}]*)\}", raw)
            guess = None if cut else reference.decode(raw)
            out.append(guess if guess is not None else public.parse(boxed[-1]) if boxed and not cut else None)
    return out, system


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--chat", action="store_true")
    p.add_argument("--setup", choices=("default", "people", "composed"),
                   help="replay a v0.29 setup; needs its weights and approved libraries")
    p.add_argument("--qwen", metavar="TASK", choices=TASKS)
    p.add_argument("--cap", type=int, default=2048)
    p.add_argument("--exe", default=EXE)
    p.add_argument("--record", action="store_true")
    a = p.parse_args()
    if a.fetch:
        fetch()
        return
    kept = json.loads(RECORD.read_text(encoding="utf-8")) if RECORD.exists() else {}
    who = "qwen2.5-1.5b" if a.qwen else "plain chat" if a.chat else f"v0.29 {a.setup}" if a.setup else "session"
    if a.setup:
        sys.path.insert(0, str(ROOT/"experiments"))
        from system_worker import assembly
        old, _ = assembly(a.setup)
    for task in [a.qwen] if a.qwen else TASKS:
        rows = cases(task)
        start = perf_counter()
        if a.qwen:
            values, system = qwen(rows, a.cap)
        else:
            replies = chat(rows) if a.chat else release(rows, old) if a.setup else session(rows, a.exe)
            values = [r and stated(r) for r in replies]
        seconds = perf_counter()-start
        count = Counter("none" if v in (None, "", "unknown") else "right" if v == k else "wrong"
                        for v, (_, k) in zip(values, rows))
        row = {k: count[k] for k in ("right", "wrong", "none")}
        print(f"{who:15}{task:26}{row}  {seconds:.1f}s", flush=True)
        kept.setdefault(who, {})[task] = row | ({"new_tokens": a.cap} if a.qwen else {})
    if a.record:
        # Another run may have finished meanwhile.
        kept = (json.loads(RECORD.read_text(encoding="utf-8")) if RECORD.exists() else {}) | {who: kept[who]}
        RECORD.write_text(json.dumps(kept, indent=1)+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
