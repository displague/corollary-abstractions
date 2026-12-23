"""Capture pre-action permission evidence for every prior source/query pair."""
from collections import Counter
from dataclasses import asdict
import json
import math
from time import perf_counter

import inquiry_proposals as inquiry
import role_suggestions as roles

SEEDS = (11, 23, 47)
ARMS = ("ordered", "anonymous")
ROSTER = tuple((arm, seed) for arm in ARMS for seed in SEEDS)


def _identity(proposal):
    return (proposal.arm, proposal.seed, proposal.checkpoint_sha256,
            proposal.source, proposal.query, proposal.boundary_id)


def _permit(proposal):
    reject, permit = proposal.logits
    return permit > reject


def qualify(reference, observed):
    """Compare identity, source addresses, strict decisions and score error."""
    if tuple((p.arm, p.seed) for p in reference) != ROSTER:
        raise ValueError("Incomplete reference inquiry roster")
    if tuple((p.arm, p.seed) for p in observed) != ROSTER:
        raise ValueError("Incomplete native inquiry roster")
    tolerance = inquiry.native.native.TOLERANCE
    worst = 0.
    for ref, got in zip(reference, observed, strict=True):
        if _identity(ref) != _identity(got):
            raise ValueError("Changed addressed inquiry projection")
        if ref.backend != "torch" or got.backend != "rust":
            raise ValueError("Missing native inquiry execution")
        if (got.max_qualification_error is None
                or not 0 <= got.max_qualification_error <= tolerance):
            raise ValueError("Invalid native inquiry qualification error")
        for a, b in zip(ref.logits, got.logits, strict=True):
            delta = abs(a - b)
            if not math.isfinite(delta) or delta > tolerance:
                raise ValueError("Changed inquiry scores")
            worst = max(worst, delta)
        if _permit(ref) != _permit(got):
            raise ValueError("Changed strict inquiry decision")
    return worst


def _stable(proposal):
    row = asdict(proposal)
    for key in ("backend", "logits", "max_qualification_error"):
        del row[key]
    row["permit"] = _permit(proposal)
    return row


def _address(history, turn):
    return roles.digest([history[:turn + 1], turn])


def encode(histories):
    """Return prefixed event wire, addressed raw evidence, and timings.

    The permission prefix contains a triple per supported prior turn,
    including zero vote masks. Unsupported pairs carry no wire entry.
    The stable digest covers source projections and strict decisions only.
    """
    import quantity_native
    import torch

    histories = [list(history) for history in histories]
    if any(len(h) < 2 or h[-1] != "Why?" for h in histories):
        raise ValueError("Expected query followed by Why?")
    lines, event, clocks = roles.encode(histories)
    threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        start = perf_counter()
        reference = inquiry.Adapter()
        observed = inquiry.Adapter(quantity_native.BINARY)
        ready = perf_counter()
        elapsed, counts = Counter(), Counter()
        rows, stable, prefixed = [], [], []
        worst = 0.
        for history, line in zip(histories, lines, strict=True):
            query_turn = len(history) - 2
            query = inquiry.Message(_address(history, query_turn),
                                    inquiry.fit.tokens(history[query_turn]))
            wire, captured, decisions = [], [], []
            for turn, text in enumerate(history[:query_turn]):
                source = inquiry.Message(_address(history, turn), inquiry.fit.tokens(text))
                before = perf_counter()
                left = reference.evidence(source, query)
                middle = perf_counter()
                right = observed.evidence(source, query)
                elapsed["torch"] += middle - before
                elapsed["rust"] += perf_counter() - middle
                supported = (bool(source.tokens) and bool(query.tokens)
                             and len(source.tokens) + len(query.tokens) + 1 <= inquiry.fit.reader.WIDTH)
                if not supported:
                    if left or right:
                        raise ValueError("Unexpected evidence for unsupported input")
                    counts["unsupported"] += 1
                    item = dict(turn=turn, source=source.address, query=query.address,
                                status="unsupported")
                    captured.append(item)
                    decisions.append(item)
                    continue
                worst = max(worst, qualify(left, right))
                bits = tuple(sum(1 << SEEDS.index(p.seed) for p in right
                                 if p.arm == arm and _permit(p)) for arm in ARMS)
                wire.append((turn, *bits))
                counts["supported"] += 1
                counts["proposals"] += len(right)
                item = dict(turn=turn, source=source.address, query=query.address,
                            status="ok", ordered_bits=bits[0], anonymous_bits=bits[1])
                captured.append(dict(item, native=[asdict(p) for p in right],
                                     torch=[asdict(p) for p in left]))
                decisions.append(dict(item, proposals=[_stable(p) for p in right]))
            prefixed.append(";".join(",".join(map(str, triple)) for triple in wire) + "\t" + line)
            rows.append(captured)
            stable.append(decisions)
        # Ensure the public evidence is round-trippable data, including token addresses.
        semantic = dict(event=event, inquiry=dict(
            receipt=inquiry.frozen.PIN, counts=dict(counts), rows=rows,
            projection_sha256=roles.digest(stable)))
        semantic = json.loads(json.dumps(semantic, allow_nan=False))
        return prefixed, semantic, dict(event=clocks, inquiry=dict(
            worst_delta=worst, setup_seconds=ready-start,
            library=observed.library_hash, seconds_by_backend=dict(elapsed),
            total_seconds=perf_counter()-start))
    finally:
        torch.set_num_threads(threads)
