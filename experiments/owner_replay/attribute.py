"""Two fixed contrasts for already located statements, trained on learn.examples() only.

Use every adjacent capacity/other pair, ignoring the other intents and all role
positions. A raw sum of pairwise unigram differences with threshold zero called
2,634 of 3,600 training negatives capacity. To account for correlated words and
the score offset, fit a unit ridge penalty to the paired differences and center
at the training midpoint. This choice used training errors alone. The external
alternative compares nearest cosine neighbors in the same two training classes,
using the frozen MiniLM encoder pinned in dictionary_search. Ties go to other.
"""

from hashlib import sha256
import json
from pathlib import Path

import torch

from experiments.owner_choice import learn


def _normalize(tokens):
    return " ".join("0" if t.isdecimal() else t.lower() for t in tokens)


def _sparse(train, meta):
    rows = [text.split() for text in train]
    vocab = sorted({t for row in rows for t in row})
    x = torch.tensor([[row.count(t) for t in vocab] for row in rows], dtype=torch.float64)
    # Minimize ||D w - 1||² + ||w||². Shared tokens cancel within each pair.
    d = x[::2] - x[1::2]
    w = torch.linalg.solve(d.T @ d + torch.eye(len(vocab), dtype=x.dtype), d.sum(0))
    midpoint = (x.mean(0) @ w).item()
    weights = dict(zip(vocab, w.tolist()))
    meta.update(algorithm="paired unigram count ridge", penalty=1, threshold=midpoint,
                vocabulary=len(vocab))

    def classify(texts):
        return [sum(weights.get(t, 0.) for t in text.split()) > midpoint for text in texts]

    return classify


def _encoder(meta):
    from experiments.dictionary_search import FILES, MODEL, REVISION

    from huggingface_hub import snapshot_download
    import transformers

    root = Path(snapshot_download(MODEL, revision=REVISION, allow_patterns=list(FILES),
                                  local_files_only=True, token=False))
    for name, digest in FILES.items():
        if sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected model file {name}")
    tokenizer = transformers.AutoTokenizer.from_pretrained(
        root, local_files_only=True, trust_remote_code=False)
    model = transformers.AutoModel.from_pretrained(
        root, local_files_only=True, use_safetensors=True, trust_remote_code=False).cpu().eval()
    meta["parameter_bytes"] = sum(p.numel() * p.element_size() for p in model.parameters())
    meta.update(model=MODEL, revision=REVISION, transformers=transformers.__version__)

    @torch.inference_mode()
    def encode(texts):
        batch = tokenizer(texts, padding=True, truncation=True, max_length=256,
                          return_tensors="pt")
        vectors = model(**batch).last_hidden_state
        mask = batch.attention_mask.unsqueeze(-1)
        return torch.nn.functional.normalize((vectors * mask).sum(1) / mask.sum(1), dim=1)

    return encode


def _minilm(positive, negative, meta):
    encode = _encoder(meta)
    texts = positive + negative
    split = len(positive)
    index = torch.cat([encode(texts[i:i+16]) for i in range(0, len(texts), 16)])
    meta.update(algorithm="nearest cosine by class", index_rows=len(texts), dimensions=index.size(1),
                index_bytes=index.numel() * index.element_size())

    def classify(texts):
        if not texts:
            return []
        scores = encode(texts) @ index.T
        return (scores[:, :split].amax(1) > scores[:, split:].amax(1)).tolist()

    return classify


def load(method="sparse"):
    """Return classify(list[str]) -> list[bool] and metadata. True means capacity."""
    if method not in ("sparse", "minilm"):
        raise ValueError(f"Unknown attribute method {method}")
    torch.set_num_threads(1)
    rows = [(learn.INTENTS[label], _normalize(tokens))
            for tokens, (label, *_) in learn.examples()
            if learn.INTENTS[label] in ("capacity", "other")]
    if not rows or [label for label, _ in rows] != ["capacity", "other"] * (len(rows) // 2):
        raise ValueError("Expected capacity/other training pairs")
    train = [text for _, text in rows]
    positive, negative = sorted(set(train[::2])), sorted(set(train[1::2]))
    if set(positive).intersection(negative):
        raise ValueError("Ambiguous normalized training sentence")
    meta = dict(method=method, torch=str(torch.__version__), training_pairs=len(rows) // 2,
                unique_capacity=len(positive), unique_other=len(negative),
                training_sha256=sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest(),
                normalization="learn.tokenize, lowercase, decimal tokens to 0", tie="other")
    predict = _sparse(train, meta) if method == "sparse" else _minilm(positive, negative, meta)

    def classify(texts):
        return predict([_normalize(learn.tokenize(text)) for text in texts])

    return classify, meta
