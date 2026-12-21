"""Legacy learned reader. Import only when using the original checkpoints."""

from itertools import combinations

import torch
from torch import nn

if __package__:
    from .scale_reader import BOUND, IDS, Q, VOCAB, Reading, Turn, Clarify, interpret
else:
    from scale_reader import BOUND, IDS, Q, VOCAB, Reading, Turn, Clarify, interpret


class Reader(nn.Module):
    """Each verb chooses a quantity position or the null pointer at index 0."""

    def __init__(self):
        super().__init__()
        self.embed = nn.Embedding(len(VOCAB), 16, padding_idx=0)
        self.context = nn.GRU(16, 32, bidirectional=True, batch_first=True)
        self.role = nn.Linear(64, 4)
        self.key = nn.Linear(64, 32)
        self.query = nn.Linear(64, 32)
        self.null = nn.Linear(64, 1)

    def forward(self, x):
        h, _ = self.context(self.embed(x))
        scores = self.query(h) @ self.key(h).transpose(1, 2) / (32 ** 0.5)
        index = torch.arange(x.size(1), device=x.device)
        scores = scores - (index[:, None] - index).abs()
        scores = scores.masked_fill((x != Q)[:, None, :], -1e4)
        return self.role(h), torch.cat([self.null(h), scores], -1)


@torch.inference_mode()
def propose(model: Reader, turn: Turn, control=None) -> Reading:
    if control is not None:
        y, p = control(turn.tokens)
        return interpret(turn, {i: y[i] for i in turn.names},
                         {i: p[i]-1 if p[i] > 0 else None for i in turn.factors})
    role, pointer = model(torch.tensor([turn.tokens]))
    roles = {i: int(role[0, i].argmax()) for i in turn.names}
    links = {i: int(pointer[0, i].argmax()) - 1 for i in turn.factors}
    return interpret(turn, roles, {i: j if j >= 0 else None for i, j in links.items()})


@torch.inference_mode()
def offer(model, turn: Turn, output: str, control=None) -> Reading:
    """Rank complete, distinct mention bindings for a *clarifying question*.

    The law already fixes the output. A dropped verb requires a contrast
    cue. Offer nothing if tied between different highest-ranked readings.
    """
    inputs = [i for i, name in turn.names.items() if name != output]
    verbs = list(turn.factors)
    if not 1 <= len(verbs) <= 4 or len(inputs) > 6:
        raise Clarify("Please give one change per input.")
    if control is None:
        roles, pointers = model(torch.tensor([turn.tokens]))
        bound = {j: float(roles[0, j, BOUND] - roles[0, j].logsumexp(0)) for j in inputs}
        scores = {(i, j): float(pointers[0, i, j+1] - pointers[0, i, 0])
                  for i in verbs for j in inputs}
    else:
        y, p = control(turn.tokens)
        bound = {j: int(y[j] == BOUND) for j in inputs}
        scores = {(i, j): int(p[i] == j+1) - int(p[i] == 0) for i in verbs for j in inputs}
    contrast = {IDS["not"], IDS["instead"]}.intersection(turn.tokens)
    candidates = {}
    for size in range(max(1, len(verbs)-bool(contrast)), len(verbs)+1):
        for v in combinations(verbs, size):
            for q in combinations(inputs, size):
                pairs = list(zip(v, q))
                changes = tuple(sorted((turn.names[j], turn.factors[i]) for i, j in pairs))
                if len({name for name, _ in changes}) == size:
                    value = sum(scores[i, j] + bound[j] for i, j in pairs)
                    candidates[changes] = max(candidates.get(changes, -float("inf")), value)
    highest = max(candidates.values(), default=None)
    best = [c for c, score in candidates.items() if score == highest]
    if len(best) != 1:
        raise Clarify("Please spell out which change goes with which input.")
    return Reading(output, dict(best[0]))
