"""Build the table that says whether a tulip is a flower (ADR 0230).

    python experiments/kind_judge.py build    needs WordNet, MiniLM and a GPU
    python experiments/kind_judge.py folds    leave six of the thirty authors out
    python experiments/kind_judge.py score FILE   [{"kind", "yes", "no"}]

It learns from links the dictionary states and from thirty authors' everyday
lists. What they said
about a pair is kept as said and outranks the score: they dispute a tomato as
a vegetable. A dictionary pair whose definition mentions the kind, without a link,
is neither true nor false. The session
reads the table from `experiments/kind_judge.bin`; nothing here runs in chat.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import struct
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"experiments/kind_judge.bin"
LISTS = ROOT/"experiments/kind_judge_lists.json"
NAMES = ROOT/"experiments/kind_judge_names.json"
DEV = ROOT/"experiments/kind_judge_dev.json"
WORDNET = ROOT/"data_sources/archives/english-wordnet-2025-json.zip"
MINILM = Path.home()/".cache/huggingface/hub/models--sentence-transformers--all-MiniLM-L6-v2/snapshots"
MINILM_PIN = "53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db"
CONCRETE = {"animal", "plant", "food", "artifact", "object", "body", "substance", "communication", "possession"}
# Too broad for anyone to ask about.
BROAD = {"entity", "object", "whole", "matter", "thing", "unit", "part", "abstraction", "artifact",
         "instrumentality", "organism", "being"}
# Chosen by evolution on kinds and things that training never saw.
RANK, DROP, HARD, STEPS, SEED, RATE = (48, 0.5, 5, 9000, 13, 0.0045000000000000005)
YES, NO = 1.0, -1.0


def dictionary():
    senses, words = {}, {}
    with ZipFile(WORDNET) as z:
        for n in z.namelist():
            if n.startswith("noun."):
                for k, v in json.loads(z.read(n)).items():
                    senses[k] = v["definition"][0], v.get("hypernym", []), n[5:-5], v["members"]
        for n in z.namelist():
            if n.startswith("entries-"):
                for w, e in json.loads(z.read(n)).items():
                    if re.fullmatch("[a-z]+( [a-z]+)?", w):
                        found = [x["synset"] for p, q in e.items() if p[0] == "n" for x in q["sense"]]
                        words[w] = [x for x in found if x in senses]
    return senses, {w: s for w, s in words.items() if any(senses[x][2] in CONCRETE for x in s)}


class MiniLM:
    """The published encoder, in the few operations it needs."""

    def __init__(self):
        import torch
        self.t = torch
        folder = next(MINILM.iterdir())
        raw = (folder/"model.safetensors").read_bytes()
        if sha256(raw).hexdigest() != MINILM_PIN:
            raise SystemExit("A different MiniLM is installed.")
        size = struct.unpack("<Q", raw[:8])[0]
        self.w = {}
        for name, v in json.loads(raw[8:8+size]).items():
            if name != "__metadata__" and v["dtype"] == "F32":
                a, b = v["data_offsets"]
                self.w[name] = torch.frombuffer(bytearray(raw[8+size+a:8+size+b]), dtype=torch.float32).reshape(v["shape"]).cuda()
        lines = (folder/"vocab.txt").read_text(encoding="utf-8").split("\n")
        self.vocab = {x: i for i, x in enumerate(lines)}

    def pieces(self, text):
        out = []
        for w in re.findall(r"\w+|[^\w\s]", text.lower()):
            i, found = 0, []
            while i < len(w):
                j = next((j for j in range(len(w), i, -1) if ("##" if i else "")+w[i:j] in self.vocab), i)
                if j == i:
                    found = [self.vocab["[UNK]"]]
                    break
                found.append(self.vocab[("##" if i else "")+w[i:j]])
                i = j
            out += found
        return [self.vocab["[CLS]"], *out[:60], self.vocab["[SEP]"]]

    def __call__(self, texts):
        t, F, g = self.t, self.t.nn.functional, self.w
        rows = [self.pieces(x) for x in texts]
        order, out = sorted(range(len(rows)), key=lambda i: len(rows[i])), t.zeros(len(rows), 384)
        norm = lambda h, n: F.layer_norm(h, (384,), g[n+".weight"], g[n+".bias"], 1e-12)
        line = lambda h, n: F.linear(h, g[n+".weight"], g[n+".bias"])
        for a in range(0, len(order), 512):
            at = order[a:a+512]
            m = max(len(rows[i]) for i in at)
            x = t.tensor([rows[i]+[0]*(m-len(rows[i])) for i in at]).cuda()
            k = t.tensor([[1.]*len(rows[i])+[0.]*(m-len(rows[i])) for i in at]).cuda()
            h = norm(g["embeddings.word_embeddings.weight"][x]+g["embeddings.position_embeddings.weight"][:m]
                     + g["embeddings.token_type_embeddings.weight"][0], "embeddings.LayerNorm")
            for n in range(6):
                q = f"encoder.layer.{n}."
                s = lambda n: line(h, q+"attention.self."+n).view(len(at), m, 12, 32).transpose(1, 2)
                z = F.scaled_dot_product_attention(s("query"), s("key"), s("value"), attn_mask=k[:, None, None] == 1)
                h = norm(h+line(z.transpose(1, 2).reshape(len(at), m, 384), q+"attention.output.dense"), q+"attention.output.LayerNorm")
                h = norm(h+line(F.gelu(line(h, q+"intermediate.dense")), q+"output.dense"), q+"output.LayerNorm")
            out[t.tensor(at)] = F.normalize((h*k[..., None]).sum(1)/k.sum(1, keepdim=True), dim=1).cpu()
        return out


class Lessons:
    """Links, and which pairs are unknown."""

    def __init__(self, senses, words, held=.1, lists=()):
        R, self.above, seen = random.Random(5), {}, {}

        def up(s):
            if s not in seen:
                seen[s] = set()
                for p in senses[s][1]:
                    if p in senses:
                        seen[s] |= {p} | up(p)
            return seen[s]
        near = {}
        for w, ss in words.items():
            ss = [s for s in ss if senses[s][2] in CONCRETE]
            self.above[w] = {m.lower() for s in ss for a in up(s) for m in senses[a][3]}
            near[w] = set(re.findall("[a-z]+", " ".join(senses[s][0] for s in ss)))
        self.lists = lists
        told = {x for q in lists for x in (q["kind"], *q["yes"], *q["no"], *q.get("argue", ()))}
        for w in sorted(told-words.keys()):
            self.above[w], near[w] = set(), set()
        self.words = [*words, *sorted(told-words.keys())]
        count = Counter(k for w in words for k in self.above[w] if k in words)
        self.kinds = sorted(k for k, c in count.items() if c >= 6 and k not in BROAD and " " not in k)
        self.kinds = sorted({*self.kinds, *(q["kind"] for q in lists)})
        self.place = {k: i for i, k in enumerate(self.kinds)}
        self.unseen_kinds = set(R.sample(self.kinds, int(len(self.kinds)*held)))
        self.unseen_things = {w for w in self.words if R.random() < held}
        links = [(w, k) for w in self.words for k in sorted(self.above[w] & self.place.keys()) if k != w]
        self.train = [(w, k) for w, k in links if w not in self.unseen_things and k not in self.unseen_kinds]
        fresh = [(w, k) for w, k in links if w in self.unseen_things and k in self.unseen_kinds]
        self.true = R.sample(fresh, min(2500, len(fresh)))
        self.maybe = {}
        for w in self.words:
            told = {f for g in near[w] for f in (g, g[:-1], g[:-2])}
            self.maybe[w] = {self.place[k] for k in (self.above[w] | told | {w}) & self.place.keys()}
        pool = sorted(self.unseen_kinds)
        self.false = []
        for w, _ in self.true:
            k = R.choice(pool)
            while self.place[k] in self.maybe[w]:
                k = R.choice(pool)
            self.false.append((w, k))
        self.weight = [max(1, count[k])**-.5 for _, k in self.train]
        # What the authors said, true and false.
        self.said = [(w, q["kind"], y) for q in lists if q["kind"] in self.place
                     for y in ("yes", "no", "argue") for w in q.get(y, ())]
        votes = Counter(self.said)
        self.told = {}
        for w, k in {(w, k) for w, k, _ in votes}:
            yes, no, argue = (votes[w, k, y] for y in ("yes", "no", "argue"))
            self.told[w, k] = "yes" if yes > no+argue else "no" if no > yes+argue else "argue"


def fit(x, L, rank, drop, hard, steps, seed, rate):
    import torch
    F, index = torch.nn.functional, {w: i for i, w in enumerate(L.words)}
    torch.manual_seed(seed)
    P, Q, B = (torch.nn.Linear(768, n).cuda() for n in (rank, rank, 1))
    kinds = x[torch.tensor([index[k] for k in L.kinds]).cuda()]
    unknown = torch.zeros(len(L.words), len(L.kinds), dtype=torch.bool)
    for i, w in enumerate(L.words):
        unknown[i, list(L.maybe[w])] = True
    unknown = unknown.cuda() | torch.tensor([k in L.unseen_kinds for k in L.kinds]).cuda()
    things = torch.tensor([index[w] for w, _ in L.train]).cuda()
    goals = torch.tensor([L.place[k] for _, k in L.train]).cuda()
    weight = torch.tensor(L.weight)
    if L.said:
        near, at = (torch.tensor([i[x[n]] for x in L.said]).cuda() for n, i in ((0, index), (1, L.place)))
        good = torch.tensor([{"yes": 1., "no": 0., "argue": .5}[x[2]] for x in L.said]).cuda()
    o = torch.optim.AdamW([*P.parameters(), *Q.parameters(), *B.parameters()], lr=rate, weight_decay=.05)
    plan = torch.optim.lr_scheduler.OneCycleLR(o, rate, total_steps=steps)
    for _ in range(steps):
        j = torch.multinomial(weight, 1024, replacement=True).cuda()
        z = P(F.dropout(x[things[j]], drop)) @ Q(F.dropout(kinds, drop)).T + B(kinds).T
        y = torch.zeros_like(z)
        y[torch.arange(1024), goals[j]] = 1
        skip = unknown[things[j]] & (y == 0)
        loss = F.binary_cross_entropy_with_logits(z, y, reduction="none").masked_fill(skip, 0)
        wrong = loss*(1-y)
        total = (loss*y).sum(1) + wrong.sum(1)/(~skip).sum(1)*4 + wrong.topk(hard, 1).values.mean(1)
        total = total.mean()
        if L.said:
            j = torch.randint(len(near), (1024,)).cuda()
            a, b = P(F.dropout(x[near[j]], drop)), kinds[at[j]]
            z = (a*Q(F.dropout(b, drop))).sum(1)+B(b)[:, 0]
            total = total + 4*F.binary_cross_entropy_with_logits(z, good[j])
        o.zero_grad()
        total.backward()
        o.step()
        plan.step()
    with torch.no_grad():
        return P(x).cpu().numpy(), Q(kinds).cpu().numpy(), B(kinds)[:, 0].cpu().numpy()


def spellings(word):
    out = [word]
    if word.endswith("ies"):
        out.append(word[:-3]+"y")
    if word.endswith("es"):
        out.append(word[:-2])
    if word.endswith("s"):
        out.append(word[:-1])
    return out


class Judge:
    """The same arithmetic as `kind_judge.rs`."""

    def __init__(self, path=OUT):
        import numpy as np
        raw, at = path.read_bytes(), 0

        def take(n):
            nonlocal at
            at += n
            return raw[at-n:at]
        rank, self.step, self.yes, self.no = struct.unpack("<Ifff", take(16))

        def table():
            count, size = struct.unpack("<II", take(8))
            names = take(size).decode().split("\n")
            return {w: i for i, w in enumerate(names)}, np.frombuffer(take(count*rank), np.int8).reshape(count, rank).astype(int)
        self.things, self.a = table()
        self.kinds, self.b = table()
        self.breadth = np.frombuffer(take(4*len(self.kinds)), "<f4")
        rows = lambda: [x.split("\t") for x in take(struct.unpack("<I", take(4))[0]).decode().split("\n")]
        self.told = {(w, k): y for k, w, y in rows()}
        self.names = dict(rows())

    def spelled(self, kind):
        ways = spellings(kind)
        return [*ways, *(self.names[k] for k in ways if k in self.names)]

    def said(self, thing, kind):
        """y, n or a (argued) when the authors named this very pair."""
        return next((self.told[t, k] for t in spellings(thing) for k in self.spelled(kind) if (t, k) in self.told), None)

    def belongs(self, thing, kind, linked):
        """What people said, then the dictionary's links, then the learned score."""
        said, score = self.said(thing, kind), self.score(thing, kind)
        if said:
            return {"y": "yes", "n": "no", "a": "unsure"}[said]
        if linked:
            return "yes"
        return "unsure" if score is None else "yes" if score >= self.yes else "no" if score <= self.no else "unsure"

    def score(self, thing, kind):
        found = [float(self.a[self.things[w]] @ self.b[self.kinds[k]])*self.step+float(self.breadth[self.kinds[k]])
                 for w in spellings(thing) if w in self.things for k in self.spelled(kind) if k in self.kinds]
        return max(found, default=None)


def other_names(kinds):
    """"writing tools" for "writing implements", when only one kind has that name."""
    found, known = {}, {x for k in kinds for x in (k, k+"s")}
    for kind, names in json.loads(NAMES.read_text(encoding="utf-8")).items():
        kind = next((k for k in spellings(kind)[::-1] if k in kinds), None)
        for name in names if kind else ():
            if not known.intersection(spellings(name)):
                found.setdefault(name, set()).add(kind)
    return sorted((name, *kind) for name, kind in found.items() if len(kind) == 1)


def save(L, P, Q, B):
    import numpy as np
    told = {w for w, *_ in L.said}
    one = [i for i, w in enumerate(L.words) if " " not in w or w in told]
    things, order = zip(*sorted((L.words[i], i) for i in one))
    small, large = np.abs(P[list(order)]).max(), np.abs(Q).max()
    a, b = np.round(P[list(order)]/small*127).astype(np.int8), np.round(Q/large*127).astype(np.int8)
    out = struct.pack("<Ifff", P.shape[1], small*large/127**2, YES, NO)
    for names, rows in ((things, a), (L.kinds, b)):
        text = "\n".join(names).encode()
        out += struct.pack("<II", len(names), len(text)) + text + rows.tobytes()
    text = "\n".join(sorted(f"{k}\t{w}\t{y[0]}" for (w, k), y in L.told.items())).encode()
    names = "\n".join("\t".join(x) for x in other_names(L.place)).encode()
    OUT.write_bytes(out+B.astype("<f4").tobytes()+struct.pack("<I", len(text))+text+struct.pack("<I", len(names))+names)


def report(rows, dictionary_says, judge):
    """Right and wrong for the dictionary alone and with the judge."""
    out = {}
    for name, says in (("dictionary", dictionary_says),
                       ("with the judge", lambda t, k: judge.belongs(t, k, dictionary_says(t, k)) == "yes")):
        out[name] = {"found": sum(says(t, r["kind"]) for r in rows for t in r["yes"]), "true": sum(len(r["yes"]) for r in rows),
                     "wrong": sum(says(t, r["kind"]) for r in rows for t in r["no"]), "false": sum(len(r["no"]) for r in rows)}
    return out


def main():
    senses, words = dictionary()
    L = Lessons(senses, words)
    says = lambda t, k: any(b in L.above.get(a, ()) for a in spellings(t) for b in spellings(k))
    if sys.argv[1] in ("build", "folds"):
        import torch
        encode, lists = MiniLM(), json.loads(LISTS.read_text(encoding="utf-8"))
        known = {k for q in lists if q["by"] < 10 for k in [q["kind"]]} | words.keys()
        for q in lists:  # "pets" and "pet" are one kind
            q["kind"] = next((k for k in spellings(q["kind"])[1:] if k in known), q["kind"])
            for y in ("yes", "no", "argue"):
                q[y] = [next((w for w in spellings(t)[1:] if w in words), t) for t in q.get(y, ())]

        def learn(lists, held):
            L = Lessons(senses, words, held, lists)
            gloss = {w: senses[next((x for x in s if senses[x][2] in CONCRETE), s[0])][0] for w, s in words.items()}
            x = torch.cat([encode(L.words), encode([f"{w}: {gloss[w]}" if w in gloss else w for w in L.words])], 1).cuda()
            return L, fit(x, L, RANK, DROP, HARD, STEPS, SEED, RATE)
        if sys.argv[1] == "folds":
            seen = []
            for f in range(5):
                L, table = learn([q for q in lists if q["by"]//2 % 5 != f], 0)
                save(L, *table)
                judge, known = Judge(), {k for q in lists if q["by"]//2 % 5 != f for k in [q["kind"]]}
                seen += [(judge.score(w, q["kind"]), y == "yes", says(w, q["kind"]), q["kind"] in known)
                         for q in lists if q["by"]//2 % 5 == f for y in ("yes", "no") for w in q[y]]
            OUT.unlink()
            print("no score", sum(s is None for s, *_ in seen), "of", len(seen))
            for c in (-4, -3, -2, -1.5, -1, -.5, 0, .5, 1, 1.5, 2, 3):
                up = [(y, d) for s, y, d, _ in seen if s is not None and s >= c]
                print(c, "true at or above", sum(y for y, _ in up), "of", sum(y for _, y, *_ in seen),
                      "false", sum(not y for y, _ in up), "of", sum(not y for _, y, *_ in seen),
                      "| dictionary or judge: true", sum(y and (d or (s or -99) >= c) for s, y, d, _ in seen),
                      "false", sum((not y) and (d or (s or -99) >= c) for s, y, d, _ in seen))
            print("dictionary alone: true", sum(y and d for _, y, d, _ in seen), "false", sum((not y) and d for _, y, d, _ in seen))
            return
        L, table = learn(lists, 0)
        save(L, *table)
        judge = Judge()
        print("things", len(judge.things), "kinds", len(judge.kinds), "bytes", OUT.stat().st_size)
        rows = json.loads(DEV.read_text(encoding="utf-8"))
    else:
        judge, rows = Judge(), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    print(json.dumps(report(rows, says, judge), indent=1))
    if "--show" in sys.argv:
        for r in rows:
            print(r["kind"], *(f"{t}:{judge.score(t, r['kind']) or -99:.1f}{'*' if says(t, r['kind']) else ''}" for t in r["yes"]),
                  "| not", *(f"{t}:{judge.score(t, r['kind']) or -99:.1f}{'*' if says(t, r['kind']) else ''}" for t in r["no"]))


if __name__ == "__main__":
    main()
