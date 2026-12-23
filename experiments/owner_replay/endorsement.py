"""Test the frozen owner intent head as evidence for a quantity, without training."""

from hashlib import sha256

import torch


PINS = {
    11: "bd9784507d770630895613b83bf03f022440c02e2e0de5a08bc63e50960adc5a",
    23: "177a20ade87946a8e66e2e750c51fa39b33098a88eff914d3ea8dea23a01d571",
    47: "f2d7899865e66e6d148dadf23a93cce7e36043277acba86dfcbea1005b631588",
}


def direct(label):
    if label is None:
        return None
    act, _, source = label
    if act == "ask":
        return None
    if act in ("deny", "uncertain") or source == "attributed":
        return False
    if act in ("assert", "correct") and source == "direct":
        return True
    return None


def majority(values):
    for option in (True, False):
        if sum(v is option for v in values) >= 2:
            return option
    return None


class Stance:
    """No pointers or owner classes supplied by the evaluator."""

    def __init__(self, seed):
        import stance_reader
        from owner_reader import encode
        from owned import request
        from scope_reader import LABELS

        path = stance_reader.DIRECTORY / f"balanced-{seed}.pt"
        if sha256(path.read_bytes()).hexdigest() != PINS[seed]:
            raise ValueError("Changed balanced stance checkpoint")
        self.model = stance_reader.load(path.parent, "balanced", seed).requires_grad_(False)
        self.request, self.encode, self.labels = request, encode, LABELS

    @torch.inference_mode()
    def __call__(self, text):
        turn = self.request(text)
        if not turn or len(turn.quantities) != 1:
            return None
        fields = self.encode(turn, self.model.vocab)
        scores, _ = self.model(*(torch.tensor([x]) for x in fields))
        if not scores.isfinite().all():
            return None
        return direct(self.labels[int(scores[0].argmax())])


def methods(head=Stance):
    fits = {f"balanced-{s}": head(s) for s in PINS}
    return dict(accept=lambda text: True, short=lambda text: len(text.split()) <= 8,
                panel=lambda text: majority([f(text) for f in fits.values()]), **fits)
