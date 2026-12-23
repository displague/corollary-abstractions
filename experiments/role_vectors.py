"""Deterministic pair readouts over frozen text features. See VECTOR-ROLES.md.

Run as python -m experiments.role_vectors. No examples, magnitudes,
identity dictionaries or label-dependent tuning in the encoder.
"""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from math import sqrt
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from unittest.mock import patch

import torch
from torch.nn.functional import normalize

from . import dictionary_search, role_score
from .operation_program import Program, Python
from .quantity_literals import NUM, parse

HERE = Path(__file__).resolve().parent
with patch.object(sys, "path", [str(HERE), *sys.path]):
    from requested_program import boundary

ARMS = ("lexical", "pooled", "context", "mentions")
DATA = "736b65f6c10c6a863271c985d4f8360b65f431fd6c6c3e32813c642701efbd1b"
BINS = 512
RIDGE = .1
# Pair i < j. Column zero means neither orientation supports this request.
CLASSES = ((0, False), (2, False), (1, False), (1, True), (3, False), (3, True))


def sample(raw, hide):
    text = parse(raw)
    if text is None or len(text.values) < 2:
        return None
    start = boundary(raw)
    if not 0 <= start < len(text.words):
        return None
    tokens = ["[MASK]" if t == NUM else "[UNK]" if hide and i >= start else t
              for i, t in enumerate(text.words)]
    return tokens, text.positions


def lexical(tokens, positions):
    def counts(words):
        indices = [*words, *(a+" "+b for a, b in zip(words, words[1:]))]
        values = [0.]*BINS
        for token, count in Counter(indices).items():
            h = int.from_bytes(sha256(token.encode()).digest()[:4], "little")
            values[h % BINS] += count if h & (1 << 31) else -count
        return values

    rows = [counts(tokens)]
    for p in positions:
        window = tokens[max(0, p-4):p+5]
        rows.append(counts(window))
    return normalize(torch.tensor(rows), dim=1)


class Encoder:
    """One verified external model, never connected to a generation service."""

    def __init__(self):
        from huggingface_hub import snapshot_download
        import transformers
        files = dictionary_search.FILES
        path = Path(snapshot_download(dictionary_search.MODEL,
                                    revision=dictionary_search.REVISION, allow_patterns=list(files),
                                    local_files_only=True, token=False))
        for name, expected in files.items():
            if sha256((path/name).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Unexpected encoder file {name}")
        self.tokenize = transformers.AutoTokenizer.from_pretrained(
            path, local_files_only=True, trust_remote_code=False)
        self.model = transformers.AutoModel.from_pretrained(
            path, local_files_only=True, trust_remote_code=False,
            use_safetensors=True).cpu().eval().requires_grad_(False)
        self.info = dict(model=dictionary_search.MODEL, revision=dictionary_search.REVISION,
                         transformers=transformers.__version__,
                         parameter_bytes=sum(p.numel()*p.element_size() for p in self.model.parameters()))

    @torch.inference_mode()
    def __call__(self, samples):
        encoded = self.tokenize([" ".join(tokens) for tokens, _ in samples],
                                padding=True, truncation=False, return_tensors="pt")
        if encoded.input_ids.shape[1] > 256:
            raise ValueError("Would truncate request")
        h = self.model(**encoded).last_hidden_state
        keep = encoded.attention_mask.unsqueeze(-1)
        pooled = (h*keep).sum(dim=1) / keep.sum(dim=1)
        output = []
        for i, (_, pos) in enumerate(samples):
            slots = h[i][encoded.input_ids[i].eq(self.tokenize.mask_token_id)]
            if len(slots) != len(pos):
                raise ValueError("Lost a mention")
            output.append(normalize(torch.cat((pooled[i:i+1], slots)), dim=1))
        return output


def candidates(tokens, positions, features, pooled):
    pairs = list(combinations(range(len(positions)), 2))
    n, k = len(tokens), len(positions)
    layout = torch.tensor([[1., i/k, j/k, k/10, positions[i]/n, positions[j]/n]
                           for i, j in pairs])
    rows = [layout, features[:1].expand(len(pairs), -1)]
    if not pooled:
        indices = torch.tensor(pairs)+1
        rows.append(features[indices].flatten(1))
    return pairs, torch.cat(rows, 1)


def label(pair, program):
    if program is None:
        return 0
    op, a, b = program
    if pair != tuple(sorted((a, b))):
        return 0
    return 1 + CLASSES.index((op, a > b))


def fit(samples, bank, programs, pooled=False):
    # Equal total weight per problem, regardless of how many pairs it contains.
    matrix, labels = [], []
    eye = torch.eye(7)
    for (tokens, pos), features, program in zip(samples, bank, programs, strict=True):
        pairs, x = candidates(tokens, pos, features, pooled)
        y = [label(pair, program) for pair in pairs]
        if sum(t != 0 for t in y) != int(program is not None):
            raise ValueError("Lost the supervised pair")
        matrix.append(x/sqrt(len(y)))
        labels.append(eye[y]/sqrt(len(y)))
    x, y = torch.cat(matrix).double(), torch.cat(labels).double()
    gram = x.T @ x
    gram.diagonal().add_(RIDGE)
    weights = torch.linalg.solve(gram, x.T @ y)
    if not weights.isfinite().all():
        raise ValueError("Invalid fitted weight")
    return weights.contiguous()


def decode(values, pairs, logits, *, allow_missing=True):
    if logits.shape != (len(pairs), 7) or not logits.isfinite().all():
        return None, None
    margins = logits[:, 1:]-logits[:, :1]
    if allow_missing and margins.max() <= 0:
        return "missing", None
    row, column = divmod(int(margins.argmax()), len(CLASSES))
    op, reverse = CLASSES[column]
    i, j = pairs[row]
    program = (op, j, i) if reverse else (op, i, j)
    return Program.decode(program).execute(values, Python), program


def reader(arm, weights, encoder, *, allow_missing=True):
    def infer(raw):
        parsed = sample(raw, arm == "context")
        if parsed is None:
            return None, None
        vec = lexical(*parsed) if arm == "lexical" else encoder([parsed])[0]
        pairs, x = candidates(*parsed, vec, arm == "pooled")
        return decode(parse(raw).values, pairs, x.double() @ weights, allow_missing=allow_missing)
    return infer


def train(rows, encoder, directory):
    if sha256(json.dumps(rows).encode()).hexdigest() != DATA:
        raise ValueError("Unexpected source")
    directory.mkdir(parents=True, exist_ok=False)
    ledger = {}
    raw, programs = zip(*rows, strict=True)
    for arm in ("lexical", "context", "mentions", "pooled"):
        start = perf_counter()
        # The pooled ablation reuses the exact mention bank, without local states.
        if arm != "pooled":
            samples = [sample(t, arm == "context") for t in raw]
            if arm == "lexical":
                bank = [lexical(*s) for s in samples]
            else:
                bank = [v for i in range(0, len(samples), 32)
                        for v in encoder(samples[i:i+32])]
        features_s = perf_counter()-start
        start = perf_counter()
        weights = fit(samples, bank, programs, arm == "pooled")
        path = directory/(arm+".pt")
        with path.open("xb") as stream:
            torch.save(dict(arm=arm, source=DATA, ridge=RIDGE, weights=weights), stream)
        ledger[arm] = dict(sha256=sha256(path.read_bytes()).hexdigest(),
                           bytes=path.stat().st_size, parameters=weights.numel(),
                           features_s=round(features_s, 4), fit_s=round(perf_counter()-start, 4))
        print(arm, ledger[arm]["features_s"], ledger[arm]["fit_s"], file=sys.stderr, flush=True)
    return ledger


def examples(python):
    # Local Arrow and transformer environments differ. Only verified rows
    # cross the pipe. Do not print or persist the training questions.
    source = "import json,fit_role_sources as f;print(json.dumps(f.data('third')[0]))"
    data = subprocess.check_output([python, "-B", "-X", "utf8", "-c", source], cwd=HERE)
    return json.loads(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--training-python", required=True)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("network")) as dial:
        rows = examples(args.training_python)
        start = perf_counter()
        encoder = Encoder()
        load_s = perf_counter()-start
        records = train(rows, encoder, args.directory)
        dial.assert_not_called()
        print(json.dumps(dict(encoder=encoder.info, load_s=round(load_s, 4), torch=str(torch.__version__),
                              source=DATA, weights=records), sort_keys=True, indent=2))
