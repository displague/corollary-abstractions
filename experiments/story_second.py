"""Train the second story reader, on MPNet (ADR 0244, 0245).

    python experiments/story_second.py FOLDER        about eight minutes on a GPU

FOLDER holds `model.safetensors` and `vocab.txt` of
sentence-transformers/all-mpnet-base-v2 (Apache 2.0), kept in
`data_sources/archives/all-mpnet-base-v2`. Practice, ends and steps
are those of `story_reader.py`. Only the core differs: twelve layers of 768 and a
learned preference for how far apart two pieces are. `encoder.rs` runs the result
beside the first reader, and the session answers where the two agree.
"""
from hashlib import sha256
import json
import math
from pathlib import Path
import random
import struct
import sys

import torch
import torch.nn as nn
import torch.nn.functional as F

sys.path.insert(0, str(Path(__file__).resolve().parent))
import counting_reader as cr  # noqa: E402
import kind_judge  # noqa: E402
import story_reader as sr  # noqa: E402

PIN = "78c0197b6159d92658e319bc1d72e4c73a9a03dd03815e70e555c5ef05615658"
OUT = sr.SOURCES/"story-reader/story-second-v1.bin"
WIDE, LAYERS, HEADS, RATE = 768, 12, 12, 3e-5
BIAS = "encoder.relative_attention_bias.weight"


class MPNet:
    """The published weights, in the place of `kind_judge.MiniLM`."""
    folder = None
    pieces = kind_judge.MiniLM.pieces

    def __init__(self):
        raw = (self.folder/"model.safetensors").read_bytes()
        if sha256(raw).hexdigest() != PIN:
            raise SystemExit("A different MPNet is in that folder.")
        size, self.w = struct.unpack("<Q", raw[:8])[0], {}
        for name, v in json.loads(raw[8:8+size]).items():
            if name != "__metadata__" and v["dtype"] == "F32":
                a, b = v["data_offsets"]
                self.w[name] = torch.frombuffer(bytearray(raw[8+size+a:8+size+b]), dtype=torch.float32).reshape(v["shape"]).cuda()
        lines = (self.folder/"vocab.txt").read_text(encoding="utf-8").split("\n")
        self.vocab = {x: i for i, x in enumerate(lines)}
        self.vocab["[CLS]"], self.vocab["[SEP]"] = self.vocab["<s>"], self.vocab["</s>"]


def buckets(m):
    """Which of 32 distances lies between two pieces: 16 back, 16 ahead."""
    r = torch.arange(m)
    far = r[None]-r[:, None]
    n = far.abs()
    long = (8+(torch.log(n.clamp(min=1).float()/8)/math.log(16)*8).long()).clamp(max=15)
    return ((far > 0)*16+torch.where(n < 8, n, long)).cuda()


def encode(self, x, at, seen, shapes, real):
    n, m, drop = *x.shape, lambda z: F.dropout(z, self.drop, self.training)
    norm = lambda h, k: F.layer_norm(h, (WIDE,), self.g(k+".weight"), self.g(k+".bias"), 1e-5)
    line = lambda h, k: F.linear(h, self.g(k+".weight"), self.g(k+".bias"))
    h = self.g("embeddings.word_embeddings.weight")[x]+self.g("embeddings.position_embeddings.weight")[2:m+2]
    place = at[..., None].expand(-1, -1, WIDE)
    h = drop(norm(h.scatter_add(1, place, self.shape(shapes)*real[..., None]), "embeddings.LayerNorm"))
    mask = self.g(BIAS)[buckets(m)].permute(2, 0, 1)[None].masked_fill(~seen[:, None, None], -1e9)
    for i in range(LAYERS):
        q = f"encoder.layer.{i}."
        heads = lambda k: line(h, q+"attention.attn."+k).view(n, m, HEADS, WIDE//HEADS).transpose(1, 2)
        a, b, c = heads("q"), heads("k"), heads("v")
        z = F.scaled_dot_product_attention(a, b, c, attn_mask=mask.to(a.dtype))
        h = norm(h+drop(line(z.transpose(1, 2).reshape(n, m, WIDE), q+"attention.attn.o")), q+"attention.LayerNorm")
        h = norm(h+drop(line(F.gelu(line(h, q+"intermediate.dense")), q+"output.dense")), q+"output.LayerNorm")
    return h[:, 0], drop(h.gather(1, place))


def use(folder):
    """Build every reader made after this on MPNet."""
    MPNet.folder, kind_judge.MiniLM = Path(folder), MPNet
    cr.WIDE, cr.Reader.encode, first = WIDE, encode, cr.Reader.__init__

    def made(self, drop=.1):
        first(self, drop)
        self.core[BIAS.replace(".", "/")] = nn.Parameter(MPNet().w[BIAS].clone())
    cr.Reader.__init__ = made


def save(net, path):
    """As `counting_reader.save`, with the distances where the types were."""
    def floats(x):
        return x.detach().float().cpu().numpy().astype("<f4").tobytes()

    def small(x):
        x = x.detach().float().cpu()
        scale = x.abs().amax(1).clamp(min=1e-9)/127
        return struct.pack("<II", *x.shape)+floats(scale)+(x/scale[:, None]).round().to(torch.int8).numpy().tobytes()
    line = lambda k: small(net.g(k+".weight"))+floats(net.g(k+".bias"))
    norm = lambda k: floats(net.g(k+".weight"))+floats(net.g(k+".bias"))
    words = net.g("embeddings.word_embeddings.weight")
    names = "\n".join((MPNet.folder/"vocab.txt").read_text(encoding="utf-8").split("\n")[:len(words)]).encode()
    out = b"CRE2"+struct.pack("<II", len(words), len(names))+names+struct.pack("<I", LAYERS)
    out += small(words)+small(net.g("embeddings.position_embeddings.weight")[2:258])+small(net.g(BIAS))+norm("embeddings.LayerNorm")
    for i in range(LAYERS):
        q = f"encoder.layer.{i}."
        out += b"".join(line(q+"attention.attn."+k) for k in "qkvo")+norm(q+"attention.LayerNorm")
        out += line(q+"intermediate.dense")+line(q+"output.dense")+norm(q+"output.LayerNorm")
    out += b"".join(small(x.weight)+floats(x.bias) for x in (net.shape, *net.ends()))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out)
    print(path.name, len(out), sha256(out).hexdigest())


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    use(sys.argv[1])
    rows = sr.written(json.loads(sr.PRACTICE.read_text(encoding="utf-8")))
    (g, gb), (m, mb) = sr.collect(sr.gsm(), {}), sr.collect(sr.mawps(), {})
    random.Random(0).shuffle(gb)
    rows = sr.dressed(torch, g+m*2+gb[:300]+mb+rows)
    print(len(rows), "problems")
    save(sr.fit(rows, seed=1, rate=RATE), OUT)


if __name__ == "__main__":
    main()
