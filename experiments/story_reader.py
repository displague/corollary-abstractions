"""Train the encoder that says how the amounts in a story combine (ADR 0234).

    python experiments/story_reader.py            about twelve minutes on a GPU

It tunes MiniLM to judge three things: can this be answered from what is
written, is each amount needed, and how does each pair of needed amounts
combine. It never calculates. `stories.rs` builds every calculation those
judgments allow, works each one out exactly and compares the answers.

Practice: GSM8K's training split and MAWPS (both open, kept out of git) and
`story_practice.json`, written for this by separate authors, and pairs that a
story does and does not answer in `story_matched.json` (ADR 0235),
and stories a word turns in `story_turns.json` (ADR 0237). ASDiv-A, SVAMP and
GSM8K's test split are never read here except to remove MAWPS rows like them.
"""
from __future__ import annotations

import ast
import csv
from fractions import Fraction as F
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from counting_reader import NUMBERS, shape, tokens  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PRACTICE = ROOT/"experiments/story_practice.json"
MATCHED = ROOT/"experiments/story_matched.json"
TURNS = ROOT/"experiments/story_turns.json"
SOURCES = ROOT/"data_sources/archives"
OUT = SOURCES/"story-reader/story-reader-v3.bin"
ONES = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
    "eighteen nineteen twenty".split())}
TENS = {w: 10*i+20 for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split())}
TIMES = {"twice": F(2), "double": F(2), "doubled": F(2), "doubles": F(2), "triple": F(3), "tripled": F(3), "triples": F(3),
         "thrice": F(3), "half": F(1, 2), "halves": F(1, 2)}
PARTS = {"third": 3, "thirds": 3, "quarter": 4, "quarters": 4, "fourth": 4, "fourths": 4, "fifth": 5, "fifths": 5,
         "sixth": 6, "sixths": 6, "eighth": 8, "eighths": 8, "tenth": 10, "tenths": 10}
BIG = {"hundred": 100, "thousand": 1000, "million": 10**6}
MOST = 7
OPS = ["add", "sub", "rsub", "mul", "div", "rdiv"]


def digits(w):
    if re.fullmatch(r"\d+(\.\d+)?|\d{1,3}(,\d{3})+(\.\d+)?", w) and len(w) < 16:
        return F(w.replace(",", ""))
    m = re.fullmatch(r"(\d{1,6})/(\d{1,6})", w)
    return F(int(m[1]), int(m[2])) if m and int(m[2]) else None


def amounts(ws):
    """Every exact amount: where it starts, how many words it takes and its value."""
    out, i, g = [], 0, lambda k: ws[k] if k < len(ws) else ""
    named = {"dozen": F(12), "couple": F(2), "pair": F(2), "half": F(1, 2), **{w: F(1, n) for w, n in PARTS.items() if w[-1] != "s"}}
    while i < len(ws):
        w, k = ws[i], i+1
        if w == "half" and g(k) in ("a", "of", "dozen"):
            j = k+(g(k) in ("a", "of"))
            if g(j) == "dozen":
                out.append((i, j+1-i, F(6)))
                i = j+1
                continue
        if w in ("a", "one", "another") and g(k) in named:
            out.append((i, 2, named[g(k)]))
            i += 2
            continue
        if w in TIMES or w == "dozen":
            out.append((i, 1, TIMES.get(w, F(12))))
            i += 1
            continue
        n = digits(w)
        if n is None and w in TENS:
            n = F(TENS[w])
            j = k+(g(k) == "-")
            if 0 < ONES.get(g(j), 0) < 10:
                n, k = n+ONES[g(j)], j+1
        elif n is None and w in ONES:
            n = F(ONES[w])
        elif n is None and w == "a" and g(k) in BIG:
            n = F(1)
        if n is None:
            i += 1
            continue
        while g(k) in BIG:
            n, k = n*BIG[g(k)], k+1
            j = k+(g(k) == "and")
            if g(j) in ONES or g(j) in TENS:
                _, long, more = amounts(ws[j:j+3])[0]
                if more < 1000 and more.denominator == 1:
                    n, k = n+more, j+long
        if g(k) == "dozen":
            n, k = n*12, k+1
        elif g(k) in PARTS and g(k)[-1] == "s" and w in ONES:
            n, k = n/PARTS[g(k)], k+1
        if g(k) in ("%", "percent"):
            n, k = n/100, k+1
        elif g(k) == "and" and g(k+1) == "a" and g(k+2) in ("half", "quarter"):
            n, k = n+named[g(k+2)], k+3
        out.append((i, k-i, n))
        i = k
    return out


# --- calculations ------------------------------------------------------------
# ("n", i) is amount i. ("+", [(sign, part)...]) and ("*", [(sign, part)...]) are flat.

def value(t, vs):
    if t[0] == "n":
        return vs[t[1]]
    total = F(t[0] == "*")
    for sign, part in t[1]:
        v = value(part, vs)
        if t[0] == "+":
            total += sign*v
        elif sign > 0:
            total *= v
        elif v == 0:
            raise ZeroDivisionError
        else:
            total /= v
    return total


def join(kind, parts):
    flat = []
    for sign, p in parts:
        flat += [(sign*s, q) for s, q in p[1]] if p[0] == kind else [(sign, p)]
    return (kind, flat)


def leaves(t):
    return [t[1]] if t[0] == "n" else [x for _, p in t[1] for x in leaves(p)]


def pairs(t, out=None):
    """How each pair of amounts combines, seen from the earlier one."""
    out = {} if out is None else out
    if t[0] == "n":
        return out
    sides = [(s, leaves(p)) for s, p in t[1]]
    for a in range(len(sides)):
        pairs(t[1][a][1], out)
        for b in range(a):
            for i in sides[a][1]:
                for j in sides[b][1]:
                    si, sj = sides[a][0], sides[b][0]
                    if i > j:
                        x, y, sx, sy = j, i, sj, si
                    else:
                        x, y, sx, sy = i, j, si, sj
                    out[x, y] = 3*(t[0] == "*")+(0 if sx == sy else 1 if sx > 0 else 2)
    return out


class No(Exception):
    pass


def tree(expression, vs, made, used):
    """Read a written calculation. `made` holds earlier results not yet used."""
    def leaf(v):
        for k in range(len(made)-1, -1, -1):
            if made[k][0] == v:
                return made.pop(k)[1]
        for i, x in enumerate(vs):
            if x == v and i not in used:
                used.add(i)
                return ("n", i)
        return ("c", v)

    def walk(x):
        if isinstance(x, ast.Constant):
            return leaf(F(str(x.value)))
        if isinstance(x, ast.UnaryOp) and isinstance(x.op, ast.UAdd):
            return walk(x.operand)
        if not isinstance(x, ast.BinOp):
            raise No("form")
        a, b = walk(x.left), walk(x.right)
        kind = {ast.Add: ("+", 1), ast.Sub: ("+", -1), ast.Mult: ("*", 1), ast.Div: ("*", -1)}.get(type(x.op))
        if kind is None:
            raise No("form")
        return join(kind[0], [(1, a), (kind[1], b)])

    def settle(t):
        """Constants: x/2 is half of x, and 20/100 is 20%."""
        if t[0] in "nc":
            if t[0] == "c":
                raise No("constant")
            return t
        parts = [(s, p) for s, p in t[1]]
        loose = [(s, p[1]) for s, p in parts if p[0] == "c"]
        if loose and t[0] == "*":
            v = F(1)
            for s, c in loose:
                v = v*c if s > 0 else v/c
            keep = [(s, p) for s, p in parts if p[0] != "c"]
            for sign, want in ((1, v), (-1, 1/v if v else None)):
                i = next((i for i, x in enumerate(vs) if x == want and i not in used), None)
                if i is not None:
                    used.add(i)
                    parts, v = [*keep, (sign, ("n", i))], None
                    break
            if v is not None and v != 1:
                raise No("constant")
            parts = keep if v == 1 else parts
        if not parts or len(parts) == 1 and parts[0][0] < 0:
            raise No("constant")
        return (t[0], [(s, settle(p)) for s, p in parts]) if len(parts) > 1 else settle(parts[0][1])
    try:
        return settle(walk(ast.parse(expression.strip(), mode="eval").body))
    except (SyntaxError, ValueError, ZeroDivisionError, RecursionError):
        raise No("form") from None


def example(text, steps, answer=None):
    """steps: calculations in order, where a later one may use an earlier result."""
    ws = [w for w, *_ in tokens(text)]
    found = amounts(ws)
    vs = [v for *_, v in found]
    if not 1 <= len(vs) <= MOST or len(ws) > 150:
        raise No("size")
    made, used = [], set()
    for s in steps:
        t = tree(s, vs, made, used)
        made.append((value(t, vs), t))
    if len(made) != 1:
        raise No("loose step")
    t = made[0][1]
    if answer is not None and value(t, vs) != answer:
        raise No("answer")
    if len(set(leaves(t))) != len(leaves(t)):
        raise No("twice")
    return {"words": ws, "where": [(i, k) for i, k, _ in found], "values": vs, "ok": True, "answer": value(t, vs),
            "used": sorted(leaves(t)), "pairs": pairs(t), "text": text}


def cannot(text):
    ws = [w for w, *_ in tokens(text)]
    found = amounts(ws)
    if not 1 <= len(found) <= MOST or not ws or len(ws) > 150:
        raise No("size")
    return {"words": ws, "where": [(i, k) for i, k, _ in found], "values": [v for *_, v in found], "ok": False, "answer": None,
            "used": None, "pairs": {}, "text": text}


# --- where practice comes from -----------------------------------------------

def gsm():
    import pyarrow.parquet as pq
    for r in pq.read_table(SOURCES/"gsm8k/main/train-00000-of-00001.parquet").to_pylist():
        steps = [re.sub(r"[$,]", "", s) for s in re.findall(r"<<([^=<>]+)=", r["answer"])]
        yield r["question"], steps, F(r["answer"].rsplit("####", 1)[1].strip().replace(",", ""))


def masked(text):
    return ["#" if w[0].isdigit() or w in NUMBERS or w.startswith("number") else w
            for w, *_ in tokens(re.sub(r"number\d+", "7", text))]


def grams(text):
    ws = masked(text)
    return {tuple(ws[i:i+3]) for i in range(len(ws)-2)}


def table(name):
    for part in ("train", "dev"):
        with (SOURCES/"role-source"/name/f"{part}.csv").open(encoding="utf-8", newline="") as f:
            yield from csv.DictReader(f)


def infix(prefix):
    """MAWPS writes calculations operator first."""
    it = iter(prefix.split())

    def read():
        x = next(it)
        return f"({read()} {x} {read()})" if x in "+-*/" else x
    return read()


def filled(row):
    ns = [f"{float(n):g}" if float(n) < 1e6 else str(int(float(n))) for n in row["Numbers"].split()]
    put = lambda s: re.sub(r"number(\d+)", lambda m: ns[int(m[1])], s)
    text = re.sub(r" ([.,?!;:%)])", r"\1", put(row["Question"]))
    return re.sub(r" '(s|t|ll|re|ve)\b", r"'\1", text), put(infix(row["Equation"]))


def mawps():
    """Leave out anything close to ASDiv-A or SVAMP, which are tests."""
    tests = [grams(r["Question"]) for r in table("cv_asdiv-a")]
    svamp = json.loads((SOURCES/"public-chat/SVAMP.json").read_bytes())
    tests += [grams(r["Body"]+" "+r["Question"]) for r in svamp]
    index = {}
    for k, g in enumerate(tests):
        for x in g:
            index.setdefault(x, []).append(k)
    seen = set()
    for row in table("cv_mawps"):
        g, hits = grams(row["Question"]), {}
        for x in g:
            for k in index.get(x, ()):
                hits[k] = hits.get(k, 0)+1
        near = any(n/len(g | tests[k]) >= 1/3 for k, n in hits.items())
        key = " ".join(masked(row["Question"]))
        if near or key in seen:
            continue
        seen.add(key)
        text, calc = filled(row)
        yield text, [calc], None


def collect(rows, why):
    good, bad = [], []
    for text, steps, answer in rows:
        try:
            good.append(example(text, steps, answer))
        except No as e:
            why[str(e)] = why.get(str(e), 0)+1
            if str(e) in ("constant", "twice"):
                try:
                    bad.append(cannot(text))
                except No:
                    pass
    return good, bad


def written(rows):
    out = []
    for r in rows:
        try:
            out.append({**(example(r["text"], [r["calc"]]) if r["calc"] else cannot(r["text"])), "src": r.get("src"), "why": r.get("why"),
                        **({"pair": (r["src"], r["story"], r["pair"])} if "pair" in r else {}),
                        **({"turn": (r["src"], r["group"])} if "group" in r else {})})
        except No as e:
            print("skipped:", e, r["calc"], "|", r["text"][:110]) if "-v" in sys.argv else None
    return out


# --- every calculation, compared by its answer -------------------------------

KEEP = 12


def readings(ok, used, how, vs):
    """Best score of each distinct answer. `how[i][j][k]` is ln p for i before j."""
    n = len(vs)
    left = [0.0]*(1 << n)
    for s in range(1, 1 << n):
        left[s] = sum(used[i][1] if s >> i & 1 else used[i][0] for i in range(n))
    best = [None]*(1 << n)  # subset: {(value, top): (score, shown)}; top is 0 amount, 1 +, 2 -, 3 *, 4 /
    for s in range(1, 1 << n):
        if s & (s-1) == 0:
            i = s.bit_length()-1
            best[s] = {(vs[i], 0): (0.0, i)}
            continue
        here, a = {}, (s-1) & s
        while a:
            b = s ^ a
            cross = [0.0]*6
            for i in range(n):
                if a >> i & 1:
                    for j in range(n):
                        if b >> j & 1:
                            row = how[min(i, j)][max(i, j)]
                            for k in range(6):
                                cross[k] += row[k if i < j else (0, 2, 1, 3, 5, 4)[k]]
            for (x, p), (sx, tx) in best[a].items():
                for (y, q), (sy, ty) in best[b].items():
                    base = sx+sy
                    # One shape for each calculation: a+b-c-d is (a+b)-(c+d).
                    if a > b:
                        if p != 2 and q != 2:
                            put(here, x+y, 1, base+cross[0], ("+", tx, ty))
                        if p != 4 and q != 4:
                            put(here, x*y, 3, base+cross[3], ("*", tx, ty))
                    if p != 2 and q != 2:
                        put(here, x-y, 2, base+cross[1], ("-", tx, ty))
                    if p != 4 and q != 4 and y:
                        put(here, x/y, 4, base+cross[4], ("/", tx, ty))
            a = (a-1) & s
        best[s] = dict(sorted(here.items(), key=lambda r: -r[1][0])[:KEEP])
    out = {}
    for s in range(1, 1 << n):
        for (v, _), (score, shown) in best[s].items():
            if v >= 0 and (v not in out or out[v][0] < score+left[s]):
                out[v] = score+left[s], shown
    return sorted(((ok+score, v, shown) for v, (score, shown) in out.items()), reverse=True, key=lambda r: r[0])


def put(here, v, top, score, shown):
    if v >= 0 and (v, top) not in here or v >= 0 and here[v, top][0] < score:
        here[v, top] = score, shown


def chance(rows):
    """How much of the weight of all answers the first one holds."""
    from math import exp
    return 1/sum(exp(r[0]-rows[0][0]) for r in rows) if rows else 0.0


# --- the network --------------------------------------------------------------

def network():
    import torch
    import torch.nn as nn
    import torch.nn.functional as f
    import counting_reader as cr

    class Story(cr.Reader):
        """The same core as the counting reader with three ends of its own."""
        def __init__(self, drop=.1):
            super().__init__(drop)
            for gone in ("role", "asks", "start_from", "end_from", "start_to", "end_to", "no_item", "question", "no_question", "distance"):
                delattr(self, gone)
            self.can, self.need = nn.Linear(cr.WIDE, 1), nn.Linear(cr.WIDE, 1)
            self.meet, self.how = nn.Linear(4*cr.WIDE, 192), nn.Linear(192, 6)

        def ends(self):
            return self.can, self.need, self.meet, self.how

        def forward(self, x, at, seen, shapes, real, spots):
            whole, h = self.encode(x, at, seen, shapes, real)
            e = h.gather(1, spots[..., None].expand(-1, -1, cr.WIDE))
            k = e.shape[1]
            a, b = e[:, :, None].expand(-1, -1, k, -1), e[:, None].expand(-1, k, -1, -1)
            c = whole[:, None, None].expand(-1, k, k, -1)
            return self.can(whole)[:, 0], self.need(e)[..., 0], self.how(torch.tanh(self.meet(torch.cat([a, b, a*b, c], -1))))
    return Story, torch, f, cr


def spots(torch, group):
    out = torch.zeros(len(group), max(len(e["where"]) for e in group), dtype=torch.long)
    for i, e in enumerate(group):
        out[i, :len(e["where"])] = torch.tensor([a for a, _ in e["where"]])
    return out.cuda()


def dressed(torch, rows):
    for e in rows:
        amount = {a for a, _ in e["where"]}
        e["shape"] = torch.tensor([[*map(float, shape(w, True)[:9]), float(i in amount)] for i, w in enumerate(e["words"])])
    return rows


def varied(e, pick, others):
    """Change plain amounts, add a sentence whose amount is not needed, or
    turn a needed amount into "some" so that nothing can be worked out."""
    if not e["ok"] or pick.random() > .6:
        return e
    if pick.random() < .2 and len(e["where"]) > 1 and len(e["used"]) > 1:
        gone = pick.choice(e["used"])
        i, k = e["where"][gone]
        start = i-(i > 0 and e["words"][i-1] == "$")
        put = [pick.choice(("some", "some", "a few", "several", "many"))][0].split()
        shift = len(put)-(i+k-start)
        return {**{k: v for k, v in e.items() if k not in ("ids", "at", "shape")}, "ok": False, "used": None, "pairs": {},
                "words": e["words"][:start]+put+e["words"][i+k:],
                "where": [(a+shift*(a > i), b) for a, b in e["where"] if a != i]}
    if pick.random() < .5 and len(e["where"]) < MOST:
        extra = pick.choice(others)
        ws, at = extra["words"], extra["where"]
        ends = [i for i, w in enumerate(ws) if w in (".", "?", "!")]
        if ends and ends[0] < 25 and ws[ends[0]] == ".":
            cut = ends[0]+1
            add = [(i, k) for i, k in at if i < cut]
            if add and len(add)+len(e["where"]) <= MOST and len(e["words"])+cut < 150:
                n = len(add)
                return {**{k: v for k, v in e.items() if k not in ("ids", "at", "shape")}, "words": ws[:cut]+e["words"],
                        "where": add+[(i+cut, k) for i, k in e["where"]], "used": [i+n for i in e["used"]],
                        "pairs": {(a+n, b+n): k for (a, b), k in e["pairs"].items()}}
    ws = list(e["words"])
    for i, k in e["where"]:
        if k == 1 and ws[i].isdigit() and 1 < len(ws[i]) < 5:
            ws[i] = str(max(2, round(int(ws[i])*pick.uniform(.7, 1.4))))
    return {**{k: v for k, v in e.items() if k not in ("ids", "at", "shape")}, "words": ws}


def matched(rows):
    """Two messages that differ by a few words, where the story answers only one."""
    met = {}
    for e in rows:
        if "pair" in e:
            met.setdefault(e["pair"], {})[e["ok"]] = e
    return [(p[True], p[False]) for p in met.values() if len(p) == 2]


def turning(rows):
    """Stories told several ways with the same numbers, in groups by answer."""
    met = {}
    for e in rows:
        if "turn" in e:
            met.setdefault(e["turn"], {}).setdefault(e["answer"], []).append(e)
    return [list(g.values()) for g in met.values() if len(g) > 1]


def fit(rows, steps=8000, seed=1, rate=6e-5, share=.65, twins=0, gap=0., turns=0):
    """`share` of each batch comes from the authors, who write as people chat.
    `twins` matched pairs are then added, side by side (ADR 0235), and `turns`
    pairs that a word or two sends to different calculations (ADR 0237)."""
    Story, torch, f, cr = network()
    torch.manual_seed(seed)
    pick, net = random.Random(seed), Story().cuda().train()
    both, bends = matched(rows), turning(rows)
    ours, open_ = [e for e in rows if e.get("src") is not None and "pair" not in e and "turn" not in e], [e for e in rows if e.get("src") is None]
    ends = [p for k, p in net.named_parameters() if not k.startswith("core.")]
    o = torch.optim.AdamW([{"params": list(net.core.parameters()), "lr": rate}, {"params": ends, "lr": rate*12}], weight_decay=.01)
    plan = torch.optim.lr_scheduler.OneCycleLR(o, [rate, rate*12], total_steps=steps, pct_start=.12)
    for _ in range(steps):
        k = round(32*share) if ours and open_ else 32*bool(ours)
        group = pick.sample(ours, k)+pick.sample(open_, 32-k)+[e for p in pick.sample(both, twins) for e in p]
        group += [pick.choice(told) for g in pick.sample(bends, turns) for told in pick.sample(g, 2)]
        group = [x if "shape" in x else dressed(torch, [x])[0] for e in group for x in [varied(e, pick, rows)]]
        with torch.autocast("cuda", dtype=torch.bfloat16):
            can, need, how = net(*cr.batch(net, group), spots(torch, group))
        can, need, how = can.float(), need.float(), how.float()
        error = .5*f.binary_cross_entropy_with_logits(can, torch.tensor([float(e["ok"]) for e in group]).cuda())
        if gap:
            side = [i for i in range(32, 32+2*twins, 2) if group[i]["ok"] and not group[i+1]["ok"]]
            if side:
                error = error+gap*f.softplus(2-(can[side]-can[[i+1 for i in side]])).mean()
        at = [(i, a, float(a in e["used"])) for i, e in enumerate(group) if e["ok"] for a in range(len(e["where"]))]
        if at:
            i, a, y = zip(*at)
            error = error+f.binary_cross_entropy_with_logits(need[list(i), list(a)], torch.tensor(y).cuda())
        at = [(i, a, b, k) for i, e in enumerate(group) for (a, b), k in e["pairs"].items()]
        if at:
            i, a, b, y = zip(*at)
            error = error+f.cross_entropy(how[list(i), list(a), list(b)], torch.tensor(y).cuda(), label_smoothing=.06)
        o.zero_grad()
        error.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 1.)
        o.step()
        plan.step()
    return net.eval()


def judge(nets, rows, size=64):
    """Mean judgments of one or more networks, as ln p."""
    _, torch, f, cr = network()
    out = []
    with torch.no_grad():
        for z in range(0, len(rows), size):
            group, total = rows[z:z+size], None
            for net in nets:
                can, need, how = net(*cr.batch(net, group), spots(torch, group))
                now = torch.sigmoid(can), torch.sigmoid(need), torch.softmax(how, -1)
                total = now if total is None else tuple(a+b for a, b in zip(total, now))
            can, need, how = ((x/len(nets)).clamp(1e-6, 1-1e-6).cpu() for x in total)
            for i, e in enumerate(group):
                k = len(e["where"])
                out.append((float(can[i]), [(float((1-p).log()), float(p.log())) for p in need[i, :k]], how[i, :k, :k].log().tolist()))
    return out


def score(nets, rows):
    done = []
    for e, (can, need, how) in zip(rows, judge(nets, rows)):
        r = readings(0.0, need, how, e["values"])
        done.append((can*chance(r), can, r[0][1] if r else None, e))
    return done


def table_of(done, lines=(0, .5, .7, .8, .9)):
    n, m = sum(e["ok"] for *_, e in done), sum(not e["ok"] for *_, e in done)
    return "  ".join(f"{t}: {sum(p >= t and e['ok'] and v == e['answer'] for p, _, v, e in done)}/{n} right "
                     f"{sum(p >= t and (not e['ok'] or v != e['answer']) for p, _, v, e in done)} wrong ({sum(p >= t and not e['ok'] for p, _, v, e in done)} of {m} unanswerable)"
                     for t in lines)


def main():
    """Three networks, trained apart, in one file."""
    import counting_reader as cr
    import torch
    rows = written([r for p in (PRACTICE, MATCHED, TURNS) for r in json.loads(p.read_text(encoding="utf-8"))])
    (g, gb), (m, mb) = collect(gsm(), {}), collect(mawps(), {})
    random.Random(0).shuffle(gb)
    rows = dressed(torch, g+m*2+gb[:300]+mb+rows)
    print(len(rows), "problems")
    parts = []
    for seed in (1, 2, 3):
        cr.save(fit(rows, seed=seed, twins=4, gap=.5, turns=8), OUT.with_name(f"part-{seed}.bin"))
        parts.append(OUT.with_name(f"part-{seed}.bin"))
    out = b"".join(p.read_bytes() for p in parts)
    OUT.write_bytes(out)
    for p in parts:
        p.unlink()
    print(OUT.name, len(out), sha256(out).hexdigest())


if __name__ == "__main__":
    main()
