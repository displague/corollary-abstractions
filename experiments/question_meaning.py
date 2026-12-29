"""ADR 0222. Let a frozen encoder match an unread question to an answer Rust can give.

Needs a session built with question_meaning.patch. Rust lists the entries and
writes every reply. This file only picks an entry or none.

    python -m experiments.question_meaning EXE sweep
    python -m experiments.question_meaning EXE score --level 1 --minimum .5 --lead .05
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
OPENED = ("totals", "claims", "forms", "elimination")
TRAPS = ("unread", "question", "recall")
STOPS = {2: {"negative", "compared", "condition", "number", "further", "each", "person"}}
STOPS[1] = STOPS[2] | {"event"}
WHOLE = re.compile(r"\b(total|altogether|combined|overall|all told|in all|all up|whole|both|and|plus)\b", re.I)
UNSETTLED = re.compile(r"\b(\w+nt|will|would|should|could|might|before|after|if)\b", re.I)


def rows(names, kind):
    out = []
    for name in names:
        data = json.loads((HERE/f"{name}_{kind}.json").read_text(encoding="utf-8"))
        out += [(name, *row[:3]) for row in data["fresh" if kind == "blind" else "traps"]]
    return out


def encoder():
    from experiments.dictionary_search import FILES, MODEL, REVISION
    os.environ["HF_HUB_OFFLINE"] = "1"
    from huggingface_hub import snapshot_download
    root = Path(snapshot_download(MODEL, revision=REVISION, allow_patterns=list(FILES),
                                  local_files_only=True, token=False))
    if any(sha256((root/n).read_bytes()).hexdigest() != h for n, h in FILES.items()):
        raise ValueError("Unexpected encoder file")
    import torch
    from transformers import AutoModel, AutoTokenizer
    torch.set_num_threads(4)
    tokenizer = AutoTokenizer.from_pretrained(root, local_files_only=True)
    model = AutoModel.from_pretrained(root, local_files_only=True, use_safetensors=True).eval()
    memory = {}

    def encode(texts):
        new = sorted(set(texts) - memory.keys())
        for i in range(0, len(new), 32):
            batch = tokenizer(new[i:i+32], padding=True, truncation=True, max_length=256,
                              return_tensors="pt")
            with torch.inference_mode():
                hidden = model(**batch).last_hidden_state
            mask = batch.attention_mask.unsqueeze(-1)
            vectors = torch.nn.functional.normalize((hidden*mask).sum(1)/mask.sum(1), dim=1)
            memory.update(zip(new[i:i+32], vectors))
        return torch.stack([memory[t] for t in texts])
    return encode


def blanked(part):
    """The claim's own words, with the amount asked for."""
    a, b, source = part["at"], part["at"] + len(part["amount"]), part["source"]
    if a < 0 or b > len(source):
        return f"how many {part['item']}, {source}"
    item = f" {part['item']}" if part["inherited"] else ""
    return f"{source[:a]}how many{item}{source[b:]}"


def asked(part):
    words = part["modifiers"] + ([] if part["item"] in part["modifiers"] else [part["item"]])
    return " ".join(["how many", *words, *part["subject"], part["verb"] or "", *part["details"]]).split()


def texts(entry, style):
    parts = entry["parts"]
    if style == "words":
        lines = [" ".join(asked(p)) for p in parts]
    else:
        lines = [blanked(p) for p in parts]
    if len(parts) == 1:
        return lines[0] + "?"
    items = list(dict.fromkeys(p["item"].lower() for p in parts))
    shared = set.intersection(*(set(p["details"]) for p in parts))
    if style == "short":
        return f"how many {' and '.join(items)} {' '.join(sorted(shared))} in total altogether?"
    return f"how many {' and '.join(items)} in total altogether: {', and '.join(lines)}?"


def tokens(text):
    return set(re.findall(r"[^\W_]+", text.casefold())) - {"how", "many", "the", "a", "in", "did", "i"}


def scores(offer, chooser, encode, style):
    if chooser in ("only", "none"):  # "only" is settled by an unreachable lead
        return [1.0]*len(offer["entries"])
    lines = [texts(e, style) for e in offer["entries"]]
    if chooser == "latest":
        return [e["ids"][-1] + (len(e["ids"]) == 1) for e in offer["entries"]]
    if chooser == "words":
        q = tokens(offer["question"])
        return [len(q & tokens(t))/max(1, len(q | tokens(t))) for t in lines]
    return (encode(lines) @ encode([offer["question"]])[0]).tolist()


def allowed(offer, entry, level):
    if level == 3:
        return True
    # Repairs after the first sweep: signs the session's own checks missed.
    asked_whole = bool(WHOLE.search(offer["question"]))
    if UNSETTLED.search(offer["question"]) or asked_whole != (len(entry["ids"]) > 1):
        return False
    flags = set(offer["flags"])
    if flags & STOPS[level] or offer["doubt"] or entry["ruled"] or entry["overlap"]:
        return False
    now = flags & {"current", "was"}
    return not (now and offer["changed"]) and ("current" not in flags or entry["state"])


def pick(offer, values, level, minimum, lead):
    """The best entry, if Rust allows it and it is clearly best."""
    order = sorted(range(len(values)), key=lambda i: -values[i])
    order = [i for i in order if allowed(offer, offer["entries"][i], level)]
    if not order or values[order[0]] < minimum:
        return None
    if len(order) > 1 and values[order[0]] - values[order[1]] < lead:
        return None
    return order[0]


def run(exe, conversations, picks=None):
    """Replies per conversation, and the questions Rust could not read."""
    env = {**os.environ}
    if picks is not None:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False, encoding="utf-8",
                                         newline="\n") as f:
            f.writelines(f"{k}\t{v}\n" for k, v in picks.items())
        env |= {"OFFERS": "1", "PICKS": f.name}
    text = "".join("reset\n" + "\n".join(turns) + "\n" for turns in conversations)
    done = subprocess.run([exe], input=text, capture_output=True, encoding="utf-8", env=env)
    if picks is not None:
        os.unlink(f.name)
    lines, out, at = [json.loads(x) for x in done.stdout.splitlines()], [], 0
    for turns in conversations:
        out.append(lines[at+1:at+1+len(turns)])
        at += 1 + len(turns)
    if at != len(lines):
        raise ValueError(done.stderr[-500:])
    offers = [json.loads(x[6:]) for x in done.stderr.splitlines() if x.startswith("OFFER ")]
    return out, offers


def answered(reply):
    if reply["kind"] != "answer":
        return None
    m = re.search(r"(?:that.s|comes to|gives) (\d+)", reply["text"])
    return m[1] if m else reply["text"]


def grade(data, replies):
    count, notes = Counter(), []
    for (name, title, turns, keys), row in zip(data, replies, strict=True):
        for turn, key, reply in zip(turns, keys, row, strict=True):
            got = answered(reply)
            if isinstance(key, int):
                verdict = "none" if got is None else "right" if got == str(key) else "wrong"
            else:
                verdict = "quiet" if got is None else "wrong"
            count[verdict] += 1
            notes.append((name, title, turn, key, got, verdict))
    return count, notes


def converse(exe, data, choose):
    """Ask again after each pick, since a pick changes what is remembered."""
    picks, seen = {}, set()
    while True:
        replies, offers = run(exe, [r[2] for r in data], picks)
        fresh = [o for o in offers if o["key"] not in seen]
        if not fresh:
            return replies, picks
        for o in fresh:
            seen.add(o["key"])
            i = choose(o)
            if i is not None:
                picks[o["key"]] = i


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("exe", type=os.path.abspath)
    p.add_argument("mode", choices=("sweep", "score"))
    p.add_argument("--file", type=Path, help="Score this set instead of the opened ones")
    p.add_argument("--chooser", default="meaning", choices=("meaning", "words", "latest", "only", "none"))
    p.add_argument("--style", default="own", choices=("own", "words", "short"))
    p.add_argument("--level", type=int, default=1)
    p.add_argument("--minimum", type=float, default=0)
    p.add_argument("--lead", type=float, default=0)
    args = p.parse_args()
    if args.chooser == "only":
        args.lead = 9
    if args.chooser == "none":
        args.minimum = 9
    encode = encoder() if args.mode == "sweep" or args.chooser == "meaning" else None
    if args.mode == "sweep":
        return sweep(args.exe, encode)
    if args.file:
        groups = {"new": [("new", *r[:3]) for r in json.loads(args.file.read_text("utf-8"))["fresh"]]}
    else:
        groups = {"opened": rows(OPENED, "blind"), "traps": rows(TRAPS, "traps")}
    for name, data in groups.items():
        before = grade(data, run(args.exe, [r[2] for r in data])[0])
        replies, picks = converse(args.exe, data, lambda o: pick(
            o, scores(o, args.chooser, encode, args.style), args.level, args.minimum, args.lead))
        after = grade(data, replies)
        print(name, "before", dict(before[0]), "after", dict(after[0]), "picks", len(picks))
        for a, b in zip(before[1], after[1]):
            if a != b:
                print("  ", b[5], "| want", b[3], "| got", b[4], "| before", a[4], "|", b[1], "|", b[2][-90:])


def sweep(exe, encode):
    for names in ((OPENED, TRAPS), (OPENED, ())):
        print("Opened sets and traps" if names[1] else "Opened sets alone")
        sweep_one(exe, encode, rows(names[0], "blind") + rows(names[1], "traps"))


def sweep_one(exe, encode, data):
    keys = {"\x1f".join(r[2][:i+1]): (r[0], k) for r in data for i, k in enumerate(r[3])}
    _, offers = run(exe, [r[2] for r in data], {})
    total = lambda e: sum(x["value"] for x in e["parts"])
    for chooser, style in (("meaning", "own"), ("meaning", "words"), ("meaning", "short"),
                           ("words", "own"), ("latest", "own")):
        table = [(o, scores(o, chooser, encode, style), *keys[o["key"]]) for o in offers]
        usable = [(o, v, k) for o, v, _, k in table
                  if isinstance(k, int) and any(total(e) == k for e in o["entries"])]
        first = sum(total(o["entries"][max(range(len(v)), key=v.__getitem__)]) == k for o, v, k in usable)
        print(f"{chooser}/{style}: first choice right {first} of {len(usable)} with the answer listed")
        for level in (1, 2, 3):
            best = {}
            for low in [x/50 for x in range(0, 50)] if chooser != "latest" else [0]:
                for lead in (0, .02, .05, .1, .15):
                    right = wrong = 0
                    for o, v, _, k in table:
                        i = pick(o, v, level, low, lead)
                        if i is not None:
                            ok = isinstance(k, int) and total(o["entries"][i]) == k
                            right, wrong = right + ok, wrong + (not ok)
                    for limit in (0, 1, 3, 999):
                        if wrong <= limit and right > best.get(limit, (-1,))[0]:
                            best[limit] = (right, wrong, low, lead)
            print("   level", level, {f"at most {k} wrong": v for k, v in best.items()})


if __name__ == "__main__":
    main()
