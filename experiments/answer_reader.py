"""Train the encoder that says whether a sentence answers a question (ADR 0254).

    python experiments/answer_reader.py FOLDER [blind | MPNET]

FOLDER holds `train-00000-of-00001.parquet` of rajpurkar/squad_v2 (CC BY-SA 4.0), kept out
of git. It tunes MiniLM to judge one thing and mark another: does the sentence answer, and
which of its words do. `blind` trains the control, which sees two words of the question.
MPNET
is the folder of all-mpnet-base-v2, as for `story_second.py`, and trains the larger reader.
Nothing here runs in chat: `encoder.rs` runs the result.
"""
import bisect
from hashlib import sha256
from pathlib import Path
import random
import re
import sys

import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
import counting_reader as cr  # noqa: E402

OUT = cr.ROOT/"data_sources/archives/answer-reader/answer-reader-v1.bin"
PIN = "f6da32ffb482ff463ad056477740d1bb284b96a45db3a08bee6a225ca6abf291"
LONGEST = 110


class Answers(cr.Reader):
    """The core of the counting reader with two ends of its own."""
    def __init__(self, drop=.1):
        super().__init__(drop)
        for gone in ("role", "asks", "start_from", "end_from", "start_to", "end_to", "no_item", "question", "no_question", "distance"):
            delattr(self, gone)
        self.can, self.place = nn.Linear(cr.WIDE, 1), nn.Linear(cr.WIDE, 2)

    def ends(self):
        return self.can, self.place

    def forward(self, x, at, seen, shapes, real):
        whole, h = self.encode(x, at, seen, shapes, real)
        inside = real & (shapes[..., 2] > 0)
        return self.can(whole)[:, 0], self.place(h).masked_fill(~inside[..., None], -1e9)


def sentences(text):
    """Where each sentence starts and ends."""
    cuts = [m.end() for m in re.finditer(r"(?<![A-Z])(?<!\b[A-Z][a-z])(?<!\bSt)[.!?][\"')\]]*\s+(?=[\"'(\[]?[A-Z0-9])", text)]
    return list(zip([0, *cuts], [*cuts, len(text)]))


def example(question, title, sentence, answer=None, blind=False):
    """`answer` is where the answer starts and ends in the sentence, or None."""
    found = cr.tokens(sentence)
    q, t, s = [w for w, *_ in cr.tokens(question)], [w for w, *_ in cr.tokens(title)], [w for w, *_ in found]
    if not q or not s or len(q)+len(t)+len(s) > LONGEST:
        return None
    if blind:
        q = q[:2]
    words, span = [*q, "|", *t, ":", *s], None
    if answer:
        a = [i for i, (_, _, end) in enumerate(found) if end > answer[0]]
        b = [i for i, (_, start, _) in enumerate(found) if start < answer[1]]
        if not a or not b or b[-1] < a[0]:
            return None
        span = len(q)+len(t)+2+a[0], len(q)+len(t)+2+b[-1]
    asked, told, rows = set(q), {*t, *s}, []
    for i, w in enumerate(words):
        side = (i < len(q), len(q) < i <= len(q)+len(t), i > len(q)+len(t)+1)
        shared = side[0] and w in told or any(side[1:]) and w in asked
        rows.append([*side, shared and w[0].isalnum() and not blind, w[0].isdigit(), cr.number(w), not w[0].isalnum(),
                     side[2] and found[i-len(q)-len(t)-2][1] < len(sentence) and sentence[found[i-len(q)-len(t)-2][1]].isupper(), 0, 0])
    return {"words": words, "span": span, "shape": torch.tensor([[float(x) for x in r] for r in rows])}


def practice(rows):
    """For each question: the sentence that answers, if any, and the others of its paragraph."""
    for r in rows:
        where, title, text = sentences(r["context"]), r["title"].replace("_", " "), r["context"]
        right, span = None, None
        if r["answers"]["text"]:
            at = r["answers"]["answer_start"][0]
            right = bisect.bisect_right([a for a, _ in where], at)-1
            at -= where[right][0]
            span = at, at+len(r["answers"]["text"][0])
        every = [(r["question"], title, text[a:b].rstrip(), span if i == right else None) for i, (a, b) in enumerate(where)]
        yield {"yes": every[right] if right is not None else None, "no": [e for i, e in enumerate(every) if i != right]}


def made(pick, blind, find):
    """An example that fits. People often leave the question mark out."""
    while True:
        question, *rest = find()
        e = example(question.rstrip("? ") if pick.random() < .4 else question, *rest, blind)
        if e:
            return e


def error_of(net, group):
    with torch.autocast("cuda", dtype=torch.bfloat16):
        can, place = net(*cr.batch(net, group))
    can, place = can.float(), place.float()
    total = F.binary_cross_entropy_with_logits(can, torch.tensor([float(e["span"] is not None) for e in group]).cuda())
    at = [i for i, e in enumerate(group) if e["span"]]
    if at:
        for end in (0, 1):
            total = total+.25*F.cross_entropy(place[at][..., end], torch.tensor([group[i]["span"][end] for i in at]).cuda())
    return total


def fit(groups, blind=False, steps=9000, seed=1, rate=6e-5, size=48):
    """Half of each batch answers. Half of the rest goes with a question made to look answered."""
    torch.manual_seed(seed)
    pick, net = random.Random(seed), Answers().cuda().train()
    yes, trick = [g for g in groups if g["yes"] and g["no"]], [g for g in groups if not g["yes"]]
    ends = [p for k, p in net.named_parameters() if not k.startswith("core.")]
    o = torch.optim.AdamW([{"params": list(net.core.parameters()), "lr": rate}, {"params": ends, "lr": rate*12}], weight_decay=.01)
    plan = torch.optim.lr_scheduler.OneCycleLR(o, [rate, rate*12], total_steps=steps, pct_start=.1)
    for step in range(steps):
        group = [made(pick, blind, lambda: pick.choice(yes)["yes"]) for _ in range(size//2)]
        group += [made(pick, blind, lambda: pick.choice(pick.choice(yes)["no"])) for _ in range(size//4)]
        group += [made(pick, blind, lambda: pick.choice(pick.choice(trick)["no"])) for _ in range(size//4)]
        error = error_of(net, group)
        o.zero_grad()
        error.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.)
        o.step()
        plan.step()
        if step % 500 == 499:
            print(step+1, round(error.item(), 3), flush=True)
    return net.eval()


def main():
    import pyarrow.parquet as pq
    blind, large = sys.argv[2:] == ["blind"], sys.argv[2:] not in ([], ["blind"])
    if large:
        import story_second as ss
        ss.use(sys.argv[2])
    path = Path(sys.argv[1])/"train-00000-of-00001.parquet"
    if sha256(path.read_bytes()).hexdigest() != PIN:
        raise SystemExit("A different SQuAD 2.0 is in that folder.")
    rows = pq.read_table(path).to_pylist()
    groups = list(practice(rows))
    print(len(groups), "questions", sum(bool(g["yes"]) for g in groups), "answered", flush=True)
    if large:
        ss.save(fit(groups, rate=3e-5), OUT.with_name("answer-second-v1.bin"))
    else:
        cr.save(fit(groups, blind), OUT.with_name("blind.bin") if blind else OUT)


if __name__ == "__main__":
    main()
