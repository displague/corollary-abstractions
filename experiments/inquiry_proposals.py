"""Source-addressed inquiry head evidence before any vote or action."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

import inquiry_reader as frozen
from inquiry_reader import fit, native

ARMS = ("ordered", "anonymous")


@dataclass(frozen=True)
class Message:
    address: str
    tokens: tuple[str, ...]


@dataclass(frozen=True)
class TokenEvidence:
    address: tuple[str, int]
    original: str
    prepared: str
    vocab_id: int


@dataclass(frozen=True)
class Proposal:
    arm: str
    seed: int
    checkpoint_sha256: str
    source: tuple[TokenEvidence, ...]
    query: tuple[TokenEvidence, ...]
    boundary_id: int
    logits: tuple[float, float]
    backend: str
    max_qualification_error: float | None


def _valid(message):
    return (isinstance(message, Message) and type(message.address) is str
            and bool(message.address) and type(message.tokens) is tuple
            and bool(message.tokens)
            and all(type(w) is str and w for w in message.tokens))


def _projection(message, words, ids):
    return tuple(TokenEvidence((message.address, index), original, prepared, vocab_id)
                 for index, (original, prepared, vocab_id) in
                 enumerate(zip(message.tokens, words, ids, strict=True)))


class Adapter:
    """Frozen heads only. Callers supply stable message identities and original tokens."""
    def __init__(self, library=None):
        self.common, all_panels = frozen.load()
        receipt = (frozen.ROOT / 'inquiry_fit.json').read_text(encoding='utf8')
        if sha256(receipt.encode()).hexdigest() != frozen.PIN:
            raise ValueError('Changed training receipt')
        self.receipt = json.loads(receipt)
        self.models = {arm: all_panels[arm] for arm in ARMS}
        self.library_hash = sha256(Path(library).read_bytes()).hexdigest() if library is not None else None
        self.panels = {arm: native.qualify(models, library) if library is not None else native.typed(models)
                       for arm, models in self.models.items()}

    def evidence(self, source, query):
        """One pooled head per seed. Addresses refer to zero-based original token ordinals."""
        if (not _valid(source) or not _valid(query)
                or len(source.tokens) + len(query.tokens) + 1 > fit.reader.WIDTH):
            return ()
        result = []
        for arm in ARMS:
            words, _ = fit.prepared(source.tokens, query.tokens, self.common, arm)
            ids = native._ids(words, self.models[arm][0])
            n = len(source.tokens)
            left = _projection(source, words[:n], ids[:n])
            right = _projection(query, words[n+1:], ids[n+1:len(words)])
            panel = self.panels[arm]
            scores, backend = panel.raw(words)
            errors = getattr(panel, 'qualification_errors', (None,) * len(fit.SEEDS))
            for seed, pair, error in zip(fit.SEEDS, scores, errors, strict=True):
                digest = self.receipt['weights'][f'{arm}-{seed}']['sha256']
                result.append(Proposal(arm, seed, digest, left, right, ids[n], pair, backend, error))
        return tuple(result)
