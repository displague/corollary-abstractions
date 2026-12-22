"""Bounded semantic operations for ADR 0085. No inference, implicit casts, or text routing."""
from dataclasses import dataclass
from enum import IntEnum
from pathlib import Path
import sys

LIMIT = 99_999_999
INVALID = -(1 << 63)
EMPTY = -1


class Op(IntEnum):
    ADD = 0
    SUBTRACT = 1
    MULTIPLY = 2
    DIVIDE = 3


class Tag(IntEnum):
    ASSERTION = 0
    REPORT = 1
    HYPOTHESIS = 2


def integers(x, y, z):
    # ctypes will otherwise wrap an arbitrary-size integer at the ABI boundary.
    return (type(x) is int and type(y) is int and type(z) is int
            and INVALID <= x < -INVALID and INVALID <= y < -INVALID and INVALID <= z < -INVALID)


class Python:
    @staticmethod
    def calculate(op, a, b):
        if not integers(op, a, b) or not (0 <= a <= LIMIT and 0 <= b <= LIMIT):
            return INVALID
        if op == 0:
            return a + b
        if op == 1:
            return a - b
        if op == 2:
            return a * b
        if op == 3 and b and a % b == 0:
            return a // b
        return INVALID

    @staticmethod
    def transition(tag, old, payload):
        if not integers(tag, old, payload) or not (EMPTY <= old <= LIMIT and 0 <= payload <= LIMIT):
            return INVALID
        if tag == 0:
            return payload
        return old if tag in (1, 2) else INVALID


def library_path():
    filename = {"win32": "corollary_executor.dll", "darwin": "libcorollary_executor.dylib"}
    return (Path(__file__).resolve().parent / "rust_executor/target/release"
            / filename.get(sys.platform, "libcorollary_executor.so"))


class Rust:
    """Use only in an explicit local experiment after building the trusted crate."""

    def __init__(self):
        from ctypes import CDLL, c_int64

        lib = CDLL(str(library_path().resolve(strict=True)))
        abi = lib.corollary_abi
        abi.argtypes = []
        abi.restype = c_int64
        if abi() != 1:
            raise ValueError("Incompatible executor")
        self._calculate = lib.corollary_calculate
        self._transition = lib.corollary_transition
        for f in (self._calculate, self._transition):
            f.argtypes = [c_int64]*3
            f.restype = c_int64

    def calculate(self, op, a, b):
        return self._calculate(op, a, b) if integers(op, a, b) else INVALID

    def transition(self, tag, old, payload):
        return self._transition(tag, old, payload) if integers(tag, old, payload) else INVALID


@dataclass(frozen=True)
class Program:
    op: Op
    left: int
    right: int

    def __post_init__(self):
        if (not isinstance(self.op, Op) or type(self.left) is not int or type(self.right) is not int
                or self.left == self.right or min(self.left, self.right) < 0
                or max(self.left, self.right) >= 10
                or (self.op in (Op.ADD, Op.MULTIPLY) and self.left > self.right)):
            raise ValueError("Invalid mention addresses")

    @classmethod
    def decode(cls, choice):
        op, i, j = choice
        if type(op) is not int:
            raise ValueError("Invalid operation")
        return cls(Op(op), i, j)

    def _bind(self, values):
        if not 2 <= len(values) <= 10 or max(self.left, self.right) >= len(values):
            raise ValueError("Unbound mention")

    def execute(self, values, engine):
        self._bind(values)
        result = engine.calculate(int(self.op), values[self.left], values[self.right])
        return None if result == INVALID else result

    def inspect(self, text):
        self._bind(text.values)
        positions = text.positions
        return {"operation": self.op.name.lower(),
                "operands": [dict(mention=i, token=positions[i], value=text.values[i],
                                  following_word=text.unit(i)) for i in (self.left, self.right)]}


@dataclass(frozen=True)
class Proposal:
    """The upstream reader has already supplied the tag, speaker and source text."""
    tag: Tag
    value: int
    evidence: str
    speaker: str | None = None

    def apply(self, old, engine):
        if (not isinstance(self.tag, Tag) or not isinstance(self.evidence, str)
                or not self.evidence.strip()
                or (self.tag == Tag.REPORT and not (isinstance(self.speaker, str) and self.speaker.strip()))
                or (self.tag != Tag.REPORT and self.speaker is not None)):
            raise ValueError("Unbound proposal")
        result = engine.transition(int(self.tag), old, self.value)
        if result == INVALID:
            raise ValueError("Invalid fact")
        return result
