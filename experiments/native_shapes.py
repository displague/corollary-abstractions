"""Bounded, offline native comparison for untyped skeletons (ADR 0165)."""
from __future__ import annotations

from itertools import permutations, product
from math import factorial
import os
from pathlib import Path
import subprocess

from .shape_probe import match, render_once

ROOT = Path(__file__).resolve().parent
EXE = ROOT / "rust_executor" / "target" / "release" / (
    "shape_search.exe" if os.name == "nt" else "shape_search"
)
LIMIT = 4096


def _groups(node, calls):
    """Runs of permutable positions, computed on the original children."""
    kind, head, args = node
    if kind == "rel":
        if head in match.SYMMETRIC_RELATIONS and match.shape_key(args[0]) == match.shape_key(args[1]):
            return (2,)
    elif match._is_commutative(kind, head, calls):
        return tuple(map(len, match._tie_blocks(args)))
    return (1,) * len(args)


def _settings(calls):
    if match.SHAPE_ARRANGEMENT_BUDGET != LIMIT:
        raise ValueError("Unexpected search budget")
    return match.COMMUTATIVE_CALL_HEADS if calls is None else calls


def plan(tree, calls=None):
    """Render numbers in Python. Only anonymized slot IDs cross the pipe."""
    calls = _settings(calls)
    count = match._arrangement_count(tree, calls)
    if count > LIMIT:
        raise ValueError("Above search budget")
    tokens = []
    slots = {}

    def emit(node, depth):
        if depth > 64 or len(tokens) >= 512:
            raise ValueError("Tree exceeds probe limits")
        kind, head = node[:2]
        if kind == "slot":
            tokens.append("s" + str(slots.setdefault(head, len(slots))))
        elif kind == "num":
            tokens.append("n" + match.format_num(head).encode().hex())
        else:
            prefix = {"rel": "r", "op": "o", "call": "c"}[kind]
            runs = ",".join(map(str, _groups(node, calls)))
            tokens.append(prefix + head.encode().hex() + ":" + runs)
            for child in node[2]:
                emit(child, depth + 1)

    emit(tree, 1)
    request = f"v1 {count} {' '.join(tokens)}\n".encode("ascii")
    if len(request) > 65537:
        raise ValueError("Request too long")
    return count, request


def arrange(tree, rank, calls=None):
    """Invert itertools.product in reverse order, then unrank each tied run."""
    calls = _settings(calls)
    count = match._arrangement_count(tree, calls)
    if count > LIMIT or type(rank) is not int or not 0 <= rank < count:
        raise ValueError("Invalid arrangement index")

    def choose(node, index):
        if index == 0:
            return node
        kind, head, args = node
        order = list(range(len(args)))
        end = len(args)
        for size in reversed(_groups(node, calls)):
            start = end - size
            index, offset = divmod(index, factorial(size))
            if offset:
                unused = list(range(start, end))
                for i in range(start, end):
                    j, offset = divmod(offset, factorial(end - i - 1))
                    order[i] = unused.pop(j)
            end = start
        children = list(args)
        for i in reversed(range(len(args))):
            if index == 0:
                break
            index, child_rank = divmod(index, match._arrangement_count(args[i], calls))
            children[i] = choose(args[i], child_rank)
        if index:
            raise ValueError("Unconsumed rank")
        return (kind, head, tuple(children[i] for i in order))

    return choose(tree, rank)


def _enumerate(node, calls):
    """Python rival with the same fixed tie blocks and ordinary product order."""
    if node[0] in {"num", "slot"}:
        yield node
        return
    kind, head, args = node
    ranges = []
    start = 0
    for size in _groups(node, calls):
        ranges.append(slice(start, start + size))
        start += size
    for children in product(*(_enumerate(a, calls) for a in args)):
        if len(ranges) == len(args):
            yield kind, head, children
        else:
            for blocks in product(*(permutations(children[r]) for r in ranges)):
                yield kind, head, tuple(child for block in blocks for child in block)


def python_search(tree, commutative_calls=None):
    calls = _settings(commutative_calls)
    count = match._arrangement_count(tree, calls)
    if count == 1 or count > LIMIT:
        return tree
    return min(_enumerate(tree, calls), key=render_once)


def decode(tree, calls, count, response):
    if not response.endswith(b"\n") or len(response) > 131072:
        raise ValueError("Invalid native response framing")
    version, total, ordinal, rendered = response[:-1].split(b" ")
    if (version != b"v1" or total != str(count).encode() or
            not ordinal.isdigit() or ordinal != str(int(ordinal)).encode()):
        raise ValueError("Invalid native response")
    winner = arrange(tree, int(ordinal), calls)
    if match.render_skeleton(winner).encode().hex().encode() != rendered:
        raise ValueError("Winning tree does not render as claimed")
    return winner


class NativeSearch:
    """One private subprocess for one serial measurement. No automatic fallback."""
    def __init__(self):
        self.sent = self.single = self.above = 0
        self.child = None

    def __enter__(self):
        if self.child is not None:
            raise ValueError("Worker already started")
        self.child = subprocess.Popen([EXE], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        return self

    def __exit__(self, exc_type, exc, tb):
        child = self.child
        try:
            if exc_type is not None:
                child.kill()
            else:
                child.stdin.close()
                if child.wait(timeout=5) or child.stdout.read(1):
                    raise ValueError("Unexpected native worker exit or extra output")
        finally:
            if child.poll() is None:
                child.kill()
            child.wait()
            child.stdout.close()
            child.stdin.close()

    def __call__(self, tree, commutative_calls=None):
        calls = _settings(commutative_calls)
        count = match._arrangement_count(tree, calls)
        if count > LIMIT:
            self.above += 1
            return tree
        if count == 1:
            self.single += 1
            return tree
        _, line = plan(tree, calls)
        self.child.stdin.write(line)
        self.child.stdin.flush()
        response = self.child.stdout.readline(131073)
        winner = decode(tree, calls, count, response)
        self.sent += 1
        return winner
