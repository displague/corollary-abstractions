"""Optional learned role and permission proposals for previously declined measurements."""

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256

import torch
from torch import nn

from concepts import LIMIT
import label_reader as labels
from owned import NoteReading, Reading, ReportReading, _addressed
from owner_reader import ROLES, SEEDS

DIRECTORY = labels.DIRECTORY.with_name("binding-readers")
ARMS = ("scratch", "frozen", "tuned")
KINDS = ("skip", "direct", "deny", "uncertain", "assume", "report")


@dataclass(frozen=True)
class Binding:
    kind: str
    positions: tuple[int, ...]


def fields(turn, vocab, english):
    x = labels.encode(turn.tokens, vocab, "both", english)
    return tuple(row+((int(turn.capitals[i]), int(turn.tokens[i].endswith("s")))
                       if i < len(turn.tokens) else (0, 0)) for i, row in enumerate(x))


def decode(intent, links):
    if (not all(isinstance(x, torch.Tensor) and x.is_floating_point() for x in (intent, links))
            or intent.shape != (len(KINDS),) or links.shape != (LIMIT, len(ROLES)) or
            not torch.isfinite(intent).all() or not torch.isfinite(links).all()):
        return None
    confidence, i = intent.softmax(0).max(0)
    kind = KINDS[i.item()]
    if kind == "skip" or confidence < .90:
        return None
    values, indices = links.softmax(0).max(0)
    required = len(ROLES) if kind == "report" else len(ROLES)-1
    if any(score < .60 for score in values[:required].tolist()):
        return None
    positions = indices[:required].tolist()+[-1]*(len(ROLES)-required)
    return Binding(kind, tuple(positions))


class Reader(nn.Module):
    def __init__(self, base, arm):
        super().__init__()
        if arm not in ARMS:
            raise ValueError("Invalid binding reader")
        self.vocab, self.english, self.arm = base.vocab, base.english, arm
        self.register_buffer("external", base.external.detach().clone(), persistent=False)
        self.words, self.encoder = base.words, base.gru
        if arm == "frozen":
            self.words.requires_grad_(False)
            self.encoder.requires_grad_(False)
        self.read = nn.GRU(82, 32, bidirectional=True, batch_first=True)
        self.intent = nn.Sequential(nn.Linear(128, 48), nn.Tanh(), nn.Linear(48, len(KINDS)))
        self.pointer = nn.Sequential(nn.Linear(64, 32), nn.Tanh(), nn.Linear(32, len(ROLES)))

    def forward(self, x):
        ids = x[:, :, 0]
        data = torch.cat((self.words(ids), self.external[x[:, :, 1]], x[:, :, 2:4].float()), -1)
        encoded = self.encoder(data)[0]
        h = self.read(torch.cat((encoded, x[:, :, 4:].float()), -1))[0]
        pad = ids.eq(0).unsqueeze(-1)
        summary = torch.cat((h.masked_fill(pad, -1e4).amax(1),
                             h.masked_fill(pad, 0).sum(1)/(~pad).sum(1).clamp_min(1)), -1)
        return self.intent(summary), self.pointer(h).masked_fill(pad, -1e4)

    @torch.inference_mode()
    def classify(self, turn):
        a, p = self(torch.tensor([fields(turn, self.vocab, self.english)]))
        if (not isinstance(a, torch.Tensor) or not isinstance(p, torch.Tensor)
                or a.shape != (1, len(KINDS)) or p.shape != (1, LIMIT, len(ROLES))):
            return None
        return decode(a[0], p[0])


def build(root, arm, seed, *, reader_type=Reader):
    # Each call owns a separate copy. Neither the old panel nor its files are updated.
    folder = root/labels.DIRECTORY.name
    base = labels.load(folder, "both", seed, replay_root=root)
    dependency = sha256((folder/f"both-{seed}.pt").read_bytes()).hexdigest()
    torch.manual_seed(seed)
    # Initialize the new layers identically after optional encoder randomization.
    if arm == "scratch":
        base.words.reset_parameters()
        base.gru.reset_parameters()
    torch.manual_seed(seed+100)
    net = reader_type(base, arm)
    return net, dependency


def load(root, arm, seed, signature):
    net, parent = build(root, arm, seed)
    d = torch.load(root/DIRECTORY.name/f"{arm}-{seed}.pt", weights_only=True, map_location="cpu")
    if (d["version"], d["arm"], d["seed"], d["parent"], d["examples"], d["roles"], d["kinds"]) != (
            1, arm, seed, parent, signature, ROLES, KINDS):
        raise ValueError("Wrong binding checkpoint")
    if arm == "frozen" and any(not torch.equal(p, d["state"][k])
                               for k, p in net.named_parameters() if not p.requires_grad):
        raise ValueError("Encoder differs from frozen source")
    net.load_state_dict(d["state"])
    if not all(torch.isfinite(p).all() for p in net.parameters()):
        raise ValueError("Invalid binding parameters")
    return net.eval()


class Compose:
    """Only previously declined, single-number proposals can reach this reader."""

    def __init__(self, prior, models):
        self.prior, self.models = prior, tuple(models)

    def classify(self, turn):
        prior = self.prior.classify(turn)
        if len(turn.quantities) != 1 or prior not in (None, "other"):
            return prior
        votes = [m.classify(turn) for m in self.models]
        if len(votes) != len(SEEDS) or not all(v is None or (
                type(v) is Binding and type(v.positions) is tuple and len(v.positions) == len(ROLES)
                and all(type(i) is int for i in v.positions) and type(v.kind) is str
                and v.kind in KINDS[1:]) for v in votes):
            return prior
        winner, n = Counter(votes).most_common(1)[0]
        if winner is None or n*2 <= len(votes):
            return prior
        role, at = winner.kind, winner.positions
        if role == "direct":
            label = self.prior.target.classify(turn)
            if label not in ("capacity", "contents"):
                return prior
            role = "assert" if label == "capacity" else label
        if role == "report":
            p = ReportReading("assert", "individual", "attributed", *at, tentative=False, possible=False)
        else:
            cls = NoteReading if role in ("assume", "contents") else Reading
            p = cls(role, "individual", "direct", *at)
        return p if _addressed(turn, p, "") else prior


def register(registry, root, prior, signature):
    for arm in ARMS:
        def create(arm=arm):
            return Compose(prior, [load(root, arm, s, signature) for s in SEEDS])
        registry.register("owners", 1, "binding-"+arm, create)
