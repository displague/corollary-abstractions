"""Compact, reversible inquiry proposal evidence and independent decision replay."""
from hashlib import sha256
import json
import math
import re

ROSTER = tuple((arm, seed) for arm in ("ordered", "anonymous") for seed in (11, 23, 47))
TOLERANCE = 1e-4
WIDTH = 96
TOKEN = re.compile(r"[A-Za-z]+|[0-9]+|[^ \t\n\r]")
CHECKPOINTS = (
    "32ee0295296447c1b13690bb4a0c4cc052a9ff05342e8ad6987a9a890c5f623c",
    "5a5e50e4fe0df66ca177a319d87c1d505a8da4cb1c3bc6e05296ef5107d22fe2",
    "b14f8ca81bb1769af0f4e4d9d6dd83361a92f9c451ab7eea2c65e206f4f38891",
    "fbd62533f55273aa2c2723c6c0ed2f144d7edf3398b3b433f89182b219112478",
    "fb2dc60f8b3b29273d55b7c977836bd0e0574c47705e1bfbf09db575938e6a5f",
    "c97907eca3a1681ac41a536ff8ee1bb265b91ccbde09b95706c5f7fa367eed5a",
)
IDENTITY = ("arm", "seed", "checkpoint_sha256", "source", "query", "boundary_id")
PROPOSAL = (*IDENTITY, "logits", "backend", "max_qualification_error")
BASE = ("turn", "source", "query", "status")
SUPPORTED = (*BASE, "ordered_bits", "anonymous_bits", "native", "torch")
TOKEN_FIELDS = ("address", "original", "prepared", "vocab_id")


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf8")).hexdigest()


def _expect(value, fields):
    if set(value) != set(fields):
        raise ValueError(f"Unexpected evidence fields: {set(value) ^ set(fields)}")


def pack(rows):
    """Store repeated address/token projections and checkpoint identities once."""
    pool, index = [], {}

    def intern(value):
        key = json.dumps(value, sort_keys=True, allow_nan=False)
        if key not in index:
            index[key] = len(pool)
            pool.append(value)
        return index[key]

    def projection(tokens):
        values = []
        for token in tokens:
            _expect(token, TOKEN_FIELDS)
            address, ordinal = token["address"]
            values.append([intern(address), ordinal, token["original"],
                           token["prepared"], token["vocab_id"]])
        return intern(values)

    def proposal(p):
        _expect(p, PROPOSAL)
        return [p["arm"], p["seed"], intern(p["checkpoint_sha256"]),
                projection(p["source"]), projection(p["query"]), p["boundary_id"],
                p["logits"], p["backend"], p["max_qualification_error"]]

    encoded = []
    for row in rows:
        items = []
        for item in row:
            _expect(item, SUPPORTED if item["status"] == "ok" else BASE)
            cell = [item["turn"], intern(item["source"]), intern(item["query"]), item["status"]]
            if item["status"] == "ok":
                cell.extend([item["ordered_bits"], item["anonymous_bits"],
                             [proposal(p) for p in item["native"]],
                             [proposal(p) for p in item["torch"]]])
            items.append(cell)
        encoded.append(items)
    return [pool, encoded]


def unpack(compact):
    """Expand a compact receipt into its exactly round-trippable raw rows."""
    pool, encoded = compact

    def lookup(index):
        if type(index) is not int or not 0 <= index < len(pool):
            raise ValueError("Invalid evidence reference")
        return pool[index]

    def projection(index):
        return [dict(address=[lookup(address), ordinal], original=original,
                     prepared=prepared, vocab_id=vocab_id)
                for address, ordinal, original, prepared, vocab_id in lookup(index)]

    def proposal(p):
        row = dict(zip(PROPOSAL, p, strict=True))
        row["checkpoint_sha256"] = lookup(row["checkpoint_sha256"])
        for side in ("source", "query"):
            row[side] = projection(row[side])
        return row

    result = []
    for row in encoded:
        items = []
        for cell in row:
            fields = SUPPORTED if cell[3] == "ok" else BASE
            item = dict(zip(fields, cell, strict=True))
            for side in ("source", "query"):
                item[side] = lookup(item[side])
            for backend in ("native", "torch"):
                if backend in item:
                    item[backend] = [proposal(p) for p in item[backend]]
            items.append(item)
        result.append(items)
    return result


def _tokens(text):
    if not text.isascii() or len(text) > 600:
        return []
    words = TOKEN.findall(text)
    return words if len(words) < WIDTH else []


def _verify_projection(tokens, words, address):
    for ordinal, (token, expected) in enumerate(zip(tokens, words, strict=True)):
        _expect(token, TOKEN_FIELDS)
        if token["address"] != [address, ordinal] or token["original"] != expected:
            raise ValueError("Wrong source token address or surface")
        if (type(token["vocab_id"]) is not int or token["vocab_id"] < 0
                or not isinstance(token["prepared"], str) or not token["prepared"]):
            raise ValueError("Invalid prepared token")


def _verify_scores(reference, native):
    _expect(reference, PROPOSAL)
    _expect(native, PROPOSAL)
    if any(reference[k] != native[k] for k in IDENTITY):
        raise ValueError("Changed proposal identity")
    if reference["backend"] != "torch" or native["backend"] != "rust":
        raise ValueError("Wrong score backend")
    error = native["max_qualification_error"]
    if reference["max_qualification_error"] is not None or not (
            type(error) in (int, float) and 0 <= error <= TOLERANCE):
        raise ValueError("Invalid qualification error")
    if len(reference["logits"]) != 2 or len(native["logits"]) != 2:
        raise ValueError("Wrong score shape")
    for left, right in zip(reference["logits"], native["logits"], strict=True):
        if not math.isfinite(left) or not math.isfinite(right) or abs(left - right) > TOLERANCE:
            raise ValueError("Changed raw scores")
    permit = native["logits"][1] > native["logits"][0]
    if permit != (reference["logits"][1] > reference["logits"][0]):
        raise ValueError("Changed strict decision")
    return permit


def replay(histories, rows):
    """Recalculate decision projection and wire prefixes from qualified raw pairs."""
    stable, headers = [], []
    for history, row in zip(histories, rows, strict=True):
        history = list(history)
        if len(history) < 2 or history[-1] != "Why?":
            raise ValueError("Unexpected history")
        query_turn = len(history) - 2
        query = _tokens(history[query_turn])
        query_address = digest([history[:query_turn + 1], query_turn])
        decisions, triples = [], []
        for turn, item in zip(range(query_turn), row, strict=True):
            source = _tokens(history[turn])
            address = digest([history[:turn + 1], turn])
            supported = bool(source and query) and len(source) + len(query) + 1 <= WIDTH
            _expect(item, SUPPORTED if supported else BASE)
            base = dict(turn=turn, source=address, query=query_address,
                        status="ok" if supported else "unsupported")
            if any(item[k] != v for k, v in base.items()):
                raise ValueError("Changed history address or support")
            if not supported:
                decisions.append(base)
                continue
            native, reference = item["native"], item["torch"]
            for proposals in (native, reference):
                if tuple((p["arm"], p["seed"]) for p in proposals) != ROSTER:
                    raise ValueError("Incomplete proposal roster")
            permits, proposals = [], []
            for i, (left, right) in enumerate(zip(reference, native, strict=True)):
                permit = _verify_scores(left, right)
                if right["checkpoint_sha256"] != CHECKPOINTS[i] or right["boundary_id"] != 9:
                    raise ValueError("Changed checkpoint or boundary")
                _verify_projection(right["source"], source, address)
                _verify_projection(right["query"], query, query_address)
                if i % 3:
                    for side in ("source", "query"):
                        if right[side] != native[i - i % 3][side]:
                            raise ValueError("Changed token projection within panel")
                permits.append(permit)
                proposals.append(dict({k: right[k] for k in IDENTITY}, permit=permit))
            ordered = sum(1 << i for i in range(3) if permits[i])
            anonymous = sum(1 << i for i in range(3) if permits[i + 3])
            if item["ordered_bits"] != ordered or item["anonymous_bits"] != anonymous:
                raise ValueError("Changed permission vote")
            triples.append(f"{turn},{ordered},{anonymous}")
            decisions.append(dict(base, ordered_bits=ordered, anonymous_bits=anonymous,
                                  proposals=proposals))
        stable.append(decisions)
        headers.append(";".join(triples))
    return digest(stable), headers
