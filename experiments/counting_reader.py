"""Train the encoder that marks amounts, things and questions (ADR 0231).

    python experiments/counting_reader.py            about three minutes on a GPU

It tunes MiniLM on `counting_practice.json`: 1,862 conversations and short
stories that 42 authors wrote and labelled. No test question is among them, but the last ten
authors' prompt was shaped by reading SVAMP, so SVAMP is not a fair test of it. The result goes to
`data_sources/archives/counting-reader/` and is shipped with a release. Only
`encoder.rs` and `reader.rs` run it. Nothing here runs in chat.
"""
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import struct
import sys

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kind_judge  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PRACTICE = ROOT/"experiments/counting_practice.json"
OUT = ROOT/"data_sources/archives/counting-reader/counting-reader-v1.bin"
DEEDS = ["none", "have", "gain", "lose", "fix", "vague", "wish", "other"]
NUMBERS = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
              "seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety".split())
VAGUE = set("some few several many various loads lots plenty handful bunch heap numerous dozens tons".split())
WIDE, LAYERS, POINT, REACH = 384, 6, 64, 16


def tokens(text):
    text = text.replace("\u2019", "'")
    return [(m.group().lower(), m.start(), m.end())
            for m in re.finditer(r"\d+(?:[.,:/]\d+)*|[^\W\d_]+(?:'[^\W\d_]+)*|[^\w\s]|_", text)]


def number(w):
    w = w[:-2] if w.endswith("'s") else w
    return w in NUMBERS or w.isdigit() or bool(re.fullmatch(r"\d{1,3}(,\d{3})+", w))


def shape(w, first):
    return [w[0].isdigit(), number(w), w in ("a", "an", "another"), w in VAGUE, not w[0].isalnum(), w == "?",
            w in ".!;", w == ",", w.endswith("s"), first]


def example(text, label, first):
    """Which word is each amount, and which words are its thing."""
    found = tokens(text)
    begin = {a: i for i, (_, a, _) in enumerate(found)}
    end = {b: i for i, (*_, b) in enumerate(found)}

    def places(part):
        return [m.start() for m in re.finditer(re.escape(part), text)
                if m.start() in begin and m.start()+len(part) in end] if part else []
    roles, items, last = [0]*len(found), {}, 0
    for e in label["events"]:
        spots = [p for p in places(e["said"]) if not roles[begin[p]]]
        if not spots:
            continue
        near = text.find(e["item"], last) if e["item"] else -1
        p = next((p for p in spots if p >= last), spots[0])
        p = max((q for q in spots if q <= near), default=p) if near >= 0 else p
        i, last = begin[p], p
        roles[i], items[i] = DEEDS.index(e["do"]), None
        if e["item"]:
            c = min(places(e["item"]), key=lambda c: c-p if c >= p else 1.5*(p-c), default=None)
            if c is None:
                del items[i]
            else:
                items[i] = begin[c], end[c+len(e["item"])]
    asks, question = label["ask"] is not None, None
    if label["ask"]:
        cues = [m.start() for m in re.finditer("how many|count|total|number", text.lower())]
        c = min(places(label["ask"]), key=lambda c: min((c-h for h in cues if h <= c), default=999-c/9), default=None)
        question = None if c is None else (begin[c], end[c+len(label["ask"])])
    words = [w for w, *_ in found]
    return {"words": words, "roles": roles, "items": items, "asks": asks, "question": question,
            "shape": torch.tensor([[float(x) for x in shape(w, first)] for w in words])}


class Reader(nn.Module):
    def __init__(self, drop=.1):
        super().__init__()
        core = kind_judge.MiniLM()
        self.pieces, self.vocab, self.drop = core.pieces, core.vocab, drop
        self.core = nn.ParameterDict({k.replace(".", "/"): nn.Parameter(v.clone()) for k, v in core.w.items()
                                      if k.startswith(("embeddings", "encoder.layer"))})
        self.shape = nn.Linear(10, WIDE)
        self.role, self.asks = nn.Linear(WIDE, len(DEEDS)), nn.Linear(WIDE, 1)
        self.start_from, self.end_from, self.start_to, self.end_to = (nn.Linear(WIDE, POINT) for _ in range(4))
        self.no_item, self.question, self.no_question = nn.Linear(WIDE, 1), nn.Linear(WIDE, 2), nn.Linear(WIDE, 1)
        self.distance = nn.Embedding(2*REACH+1, 2)
        for x in (self.shape.weight, self.shape.bias, self.distance.weight):
            nn.init.zeros_(x)

    def g(self, name):
        return self.core[name.replace(".", "/")]

    def ends(self):
        return (self.role, self.asks, self.start_from, self.end_from, self.start_to, self.end_to, self.no_item, self.question,
                self.no_question)

    def encode(self, x, at, seen, shapes, real):
        """The message as a whole, and each of its words."""
        n, m, drop = *x.shape, lambda z: F.dropout(z, self.drop, self.training)
        norm = lambda h, k: F.layer_norm(h, (WIDE,), self.g(k+".weight"), self.g(k+".bias"), 1e-12)
        line = lambda h, k: F.linear(h, self.g(k+".weight"), self.g(k+".bias"))
        h = (self.g("embeddings.word_embeddings.weight")[x]+self.g("embeddings.position_embeddings.weight")[:m]
             + self.g("embeddings.token_type_embeddings.weight")[0])
        place = at[..., None].expand(-1, -1, WIDE)
        h = drop(norm(h.scatter_add(1, place, self.shape(shapes)*real[..., None]), "embeddings.LayerNorm"))
        for i in range(LAYERS):
            q = f"encoder.layer.{i}."
            heads = lambda k: line(h, q+"attention.self."+k).view(n, m, 12, 32).transpose(1, 2)
            z = F.scaled_dot_product_attention(heads("query"), heads("key"), heads("value"), attn_mask=seen[:, None, None])
            h = norm(h+drop(line(z.transpose(1, 2).reshape(n, m, WIDE), q+"attention.output.dense")), q+"attention.output.LayerNorm")
            h = norm(h+drop(line(F.gelu(line(h, q+"intermediate.dense")), q+"output.dense")), q+"output.LayerNorm")
        return h[:, 0], drop(h.gather(1, place))

    def forward(self, x, at, seen, shapes, real):
        whole, h = self.encode(x, at, seen, shapes, real)
        r = torch.arange(h.shape[1], device=x.device)
        far = self.distance((r[None]-r[:, None]).clamp(-REACH, REACH)+REACH)
        point = lambda a, b, k: (a(h)@b(h).transpose(1, 2)/8+far[None, ..., k]).masked_fill(~real[:, None], -1e9)
        return (self.role(h), point(self.start_from, self.start_to, 0), point(self.end_from, self.end_to, 1), self.no_item(h),
                self.asks(whole)[:, 0], self.question(h).masked_fill(~real[..., None], -1e9), self.no_question(whole))


def batch(net, group):
    rows = []
    for e in group:
        if "ids" not in e:
            e["ids"], e["at"] = [net.vocab["[CLS]"]], []
            for w in e["words"]:
                e["at"].append(len(e["ids"]))
                e["ids"] += net.pieces(w)[1:-1]
            e["ids"].append(net.vocab["[SEP]"])
        rows.append((e["ids"], e["at"]))
    n, m, k = len(rows), max(len(a) for a, _ in rows), max(len(b) for _, b in rows)
    x, at = torch.zeros(n, m, dtype=torch.long), torch.zeros(n, k, dtype=torch.long)
    seen, real, shapes = torch.zeros(n, m, dtype=torch.bool), torch.zeros(n, k, dtype=torch.bool), torch.zeros(n, k, 10)
    for i, ((a, b), e) in enumerate(zip(rows, group)):
        x[i, :len(a)], at[i, :len(b)], seen[i, :len(a)], real[i, :len(b)] = torch.tensor(a), torch.tensor(b), True, True
        shapes[i, :len(b)] = e["shape"]
    return [z.cuda() for z in (x, at, seen, shapes, real)]


def loss(net, group):
    with torch.autocast("cuda", dtype=torch.bfloat16):
        out = [z.float() for z in net(*batch(net, group))]
    role, start, end, none, asks, question, no_question = out
    n, total, weight = role.shape[1], 0, torch.ones(len(DEEDS), device="cuda")
    weight[0] = .6
    goal = torch.full(role.shape[:2], -1)
    for i, e in enumerate(group):
        goal[i, :len(e["roles"])] = torch.tensor(e["roles"])
    total = F.cross_entropy(role.flatten(0, 1), goal.flatten().cuda(), ignore_index=-1, weight=weight)
    spots = [(i, w, *(s or (n, n))) for i, e in enumerate(group) for w, s in e["items"].items()]

    def pick(rows, scores):
        return F.cross_entropy(scores, torch.tensor(rows).cuda()) if rows else 0
    if spots:
        i, w, a, b = (list(z) for z in zip(*spots))
        total = total+pick(a, torch.cat([start[i, w], none[i, w]], 1))
        real = [k for k, x in enumerate(b) if x < n]
        if real:
            total = total+pick([b[k] for k in real], end[[i[k] for k in real], [w[k] for k in real]])
    total = total+.5*F.binary_cross_entropy_with_logits(asks, torch.tensor([float(e["asks"]) for e in group]).cuda())
    q = [i for i, e in enumerate(group) if e["asks"]]
    if q:
        goals = [group[i]["question"] or (n, n) for i in q]
        total = total+pick([a for a, _ in goals], torch.cat([question[q][..., 0], no_question[q]], 1))
        real = [k for k, (_, b) in enumerate(goals) if b < n]
        if real:
            total = total+pick([goals[k][1] for k in real], question[[q[k] for k in real]][..., 1])
    return total


def fit(examples, steps=1800, seed=1, rate=8e-5):
    torch.manual_seed(seed)
    pick, net = random.Random(seed), Reader().cuda().train()
    ends = [p for k, p in net.named_parameters() if not k.startswith("core.")]
    o = torch.optim.AdamW([{"params": list(net.core.parameters()), "lr": rate}, {"params": ends, "lr": rate*15}], weight_decay=.01)
    plan = torch.optim.lr_scheduler.OneCycleLR(o, [rate, rate*15], total_steps=steps, pct_start=.15)
    for _ in range(steps):
        error = loss(net, pick.sample(examples, 32))
        o.zero_grad()
        error.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.)
        o.step()
        plan.step()
    return net.eval()


def save(net, path):
    """Whole numbers from -127 to 127, one scale for each row."""
    def floats(x):
        return x.detach().float().cpu().numpy().astype("<f4").tobytes()

    def small(x):
        x = x.detach().float().cpu()
        scale = x.abs().amax(1).clamp(min=1e-9)/127
        return struct.pack("<II", *x.shape)+floats(scale)+(x/scale[:, None]).round().numpy().astype(np.int8).tobytes()
    line = lambda k: small(net.g(k+".weight"))+floats(net.g(k+".bias"))
    norm = lambda k: floats(net.g(k+".weight"))+floats(net.g(k+".bias"))
    end = lambda x: small(x.weight)+floats(x.bias)
    size = net.g("embeddings.word_embeddings.weight").shape[0]
    names = "\n".join(sorted(net.vocab, key=net.vocab.get)[:size]).encode()
    out = b"CRE1"+struct.pack("<II", size, len(names))+names+struct.pack("<I", LAYERS)
    out += small(net.g("embeddings.word_embeddings.weight"))+small(net.g("embeddings.position_embeddings.weight")[:256])
    out += small(net.g("embeddings.token_type_embeddings.weight"))+norm("embeddings.LayerNorm")
    for i in range(LAYERS):
        q = f"encoder.layer.{i}."
        out += b"".join(line(q+k) for k in ("attention.self.query", "attention.self.key", "attention.self.value", "attention.output.dense"))
        out += norm(q+"attention.output.LayerNorm")+line(q+"intermediate.dense")+line(q+"output.dense")+norm(q+"output.LayerNorm")
    out += end(net.shape)+b"".join(end(x) for x in net.ends())
    if hasattr(net, "distance"):
        out += small(net.distance.weight)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out)
    print(path.name, len(out), sha256(out).hexdigest())


def main():
    practice = json.loads(PRACTICE.read_text(encoding="utf-8"))
    held = int(sys.argv[1]) if len(sys.argv) > 1 else None  # leave one author in four out
    use = [e for c in practice if held is None or c["src"] % 4 != held
           for i, (t, a) in enumerate(zip(c["turns"], c["labels"])) for e in [example(t, a, i == 0)] if e["words"]]
    save(fit(use), OUT if held is None else OUT.with_name(f"without-{held}.bin"))


if __name__ == "__main__":
    main()
