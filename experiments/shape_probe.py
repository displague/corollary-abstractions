"""Time the isolated untyped shape search. See docs/SHAPE-PROBE.md."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import match_signatures as match  # noqa: E402


def _render(node, indices):
    kind, head = node[:2]
    if kind == "num":
        return match.format_num(head)
    if kind == "slot":
        return f"?{indices.setdefault(head, len(indices))}"
    if kind == "rel":
        left, right = node[2]
        return f"{_render(left, indices)} {head} {_render(right, indices)}"
    inner = ", ".join(_render(child, indices) for child in node[2])
    if kind == "op":
        return f"{head}({inner})"
    return f"{head}⟨{inner}⟩"


def render_once(node):
    """Untyped render_skeleton without revisiting either side of a relation."""
    return _render(node, {})


def shadow(node, commutative_calls=None):
    calls = match.COMMUTATIVE_CALL_HEADS if commutative_calls is None else commutative_calls
    if match._arrangement_count(node, calls) > match.SHAPE_ARRANGEMENT_BUDGET:
        return node
    return min(match._shape_arrangements(node, calls), key=render_once)


def rows():
    for path in sorted((ROOT / "data").glob("*/nodes.json")):
        corpus = json.loads(path.read_text(encoding="utf-8"))
        for item in corpus["statement_nodes"]:
            text = item["structural_signature"]["anonymized_template"]
            tree = match.canonicalize(match.Parser(match.tokenize(text)).parse())
            count = match._arrangement_count(tree, match.COMMUTATIVE_CALL_HEADS)
            yield item["statement_id"], tree, count


def run(full=False):
    if match.SHAPE_ARRANGEMENT_BUDGET != 4096:
        raise ValueError("shape budget changed")
    groups = [0] * 4
    seconds = [0., 0.]
    total = arrangements = moved = different_shapes = 0
    digest = sha256()
    for sid, tree, count in rows():
        group = 0 if count == 1 else 1 if count < 1024 else 2 if count <= 4096 else 3
        if not full and groups[group] == 8:
            continue
        groups[group] += 1
        if count <= 4096:
            arrangements += count

        winners = [None, None]
        for i in ((0, 1) if total % 2 == 0 else (1, 0)):
            search = (match.shape_resort, shadow)[i]
            start = perf_counter()
            winners[i] = search(tree)
            seconds[i] += perf_counter() - start

        expected, actual = winners
        # Plain tuple equality can hide 1 versus 1.0.
        text = match.render_skeleton(expected)
        if (repr(expected) != repr(actual) or text != render_once(actual)
                or text != match.render_skeleton(actual)):
            raise ValueError(f"shape disagreement at {sid}")
        if count > 4096 and (expected is not tree or actual is not tree):
            raise ValueError(f"budget fallback changed at {sid}")
        moved += repr(tree) != repr(expected)
        different_shapes += match.render_skeleton(tree) != text
        digest.update((repr((sid, expected, text)) + "\n").encode("utf-8"))
        total += 1
        if not full and total == 32:
            break

    if total != (12777 if full else 32) or (full and arrangements != 4186860):
        raise ValueError("unexpected census")
    return dict(nodes=total, groups=groups, arrangements=arrangements,
                canonical_tree_misses=moved, canonical_shape_misses=different_shapes,
                original_s=round(seconds[0], 6), shadow_s=round(seconds[1], 6),
                result_sha256=digest.hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true")
    print(json.dumps(run(parser.parse_args().full), indent=2))
