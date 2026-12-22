"""ADR 0071. Learn the claim about one amount, retaining the entire utterance."""

from collections import Counter

import torch
from torch import nn

from concepts import LIMIT
from label_binding import Binding, DIRECTORY as BASE, ROLES, SEEDS, Reader, build as frozen, fields
from owned import NoteReading, Reading, ReportReading, _addressed
from qualifier_examples import KINDS

ARMS = ("whole", "sentence")
DIRECTORY = BASE.with_name("qualifier-readers")


def encode(turn, vocab, english, arm):
    if arm not in ARMS or len(turn.quantities) != 1:
        raise ValueError("Expected one measurement")
    base = fields(turn, vocab, english)
    cut = [0]
    for w in turn.tokens:
        cut.append(cut[-1]+int(w in (".", "!", "?")))
    where = cut[turn.quantities[0][0]]
    return tuple(row+(int(arm == "sentence" and i < len(turn.tokens) and cut[i] != where),)
                 for i, row in enumerate(base))


class Qualifier(Reader):
    """After loading, individual fits use the same input and acts as the panel."""

    def classify(self, turn):
        return propose(self, turn, self.arm) if len(turn.quantities) == 1 else None


def build(root, seed):
    net, parent = frozen(root, "frozen", seed, reader_type=Qualifier)
    net.read = nn.GRU(83, 32, bidirectional=True, batch_first=True)
    net.intent[-1] = nn.Linear(48, len(KINDS))
    return net, parent


def decode(intent, links):
    if (not all(isinstance(x, torch.Tensor) and x.is_floating_point() for x in (intent, links))
            or intent.shape != (1, len(KINDS)) or links.shape != (1, LIMIT, len(ROLES))
            or not torch.isfinite(intent).all() or not torch.isfinite(links).all()):
        return None
    probability, index = intent[0].softmax(0).max(0)
    kind = KINDS[index.item()]
    if probability < .90 or kind == "skip":
        return None
    scores, positions = links[0].softmax(0).max(0)
    required = len(ROLES) if kind == "report" else len(ROLES)-1
    if (scores[:required] < .60).any():
        return None
    return Binding(kind, tuple(positions[:required].tolist()+[-1]*(len(ROLES)-required)))


@torch.inference_mode()
def propose(net, turn, arm):
    x = torch.tensor([encode(turn, net.vocab, net.english, arm)])
    return decode(*net(x))


def resolve(turn, votes):
    if len(votes) != len(SEEDS) or not all(v is None or (
            type(v) is Binding and type(v.kind) is str and v.kind in KINDS[1:]
            and type(v.positions) is tuple and len(v.positions) == len(ROLES)
            and all(type(p) is int for p in v.positions)) for v in votes):
        return None
    pick, n = Counter(votes).most_common(1)[0]
    if pick is None or 2*n <= len(votes):
        return None
    kind, positions = pick.kind, pick.positions
    if kind == "report":
        r = ReportReading("assert", "individual", "attributed", *positions, tentative=False, possible=False)
    else:
        cls = NoteReading if kind in ("contents", "assume") else Reading
        r = cls("assert" if kind == "direct" else kind, "individual", "direct", *positions)
    return r if _addressed(turn, r, "") else None


class First:
    """Shadow substitution. Existing chat still validates the proposal and owns its effects."""

    def __init__(self, arm, models, prior):
        self.arm, self.models, self.prior = arm, tuple(models), prior

    def classify(self, turn):
        if len(turn.quantities) == 1:
            winner = resolve(turn, [propose(m, turn, self.arm) for m in self.models])
            if winner is not None:
                return winner
        return self.prior.classify(turn)


def path(root, arm, seed):
    if arm not in ARMS or seed not in SEEDS:
        raise ValueError("Unknown qualifier reader")
    return root/DIRECTORY.name/f"{arm}-{seed}.pt"


def metadata(arm, seed, parent, examples):
    return dict(version=1, arm=arm, seed=seed, parent=parent, examples=examples,
                roles=ROLES, kinds=KINDS, encoder="frozen")


def load(root, arm, seed, examples):
    file = path(root, arm, seed)
    net, parent = build(root, seed)
    checkpoint = torch.load(file, weights_only=True, map_location="cpu")
    weights = checkpoint.pop("state")
    if checkpoint != metadata(arm, seed, parent, examples):
        raise ValueError("Incompatible qualifier checkpoint")
    for k, p in net.named_parameters():
        value = weights[k]
        if value.dtype != p.dtype or not torch.isfinite(value).all():
            raise ValueError("Invalid qualifier weights")
        if not p.requires_grad and not torch.equal(value, p):
            raise ValueError("Changed parent encoder")
    net.load_state_dict(weights)
    net.arm = arm
    return net.eval()


def register(registry, root, prior, audits):
    for arm in ARMS:
        def create(arm=arm, digest=audits[arm]["digest"]):
            return First(arm, [load(root, arm, seed, digest) for seed in SEEDS], prior)
        registry.register("owners", 1, "qualifier-"+arm, create)
