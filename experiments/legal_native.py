"""Rank colliding ratios on the CPU, or delegate borderline votes to Torch."""
import ctypes as c

import quantity_native


class RatioInput(c.Structure):
    _fields_ = [("length", c.c_uint32), ("nonzero", c.c_uint32),
                ("factors", c.c_float*10), ("divisors", c.c_float*11), ("units", c.c_float*10)]


def unpack(code, values):
    if code == -1:
        return None
    if code == 0:
        return ("pass",), -1
    target, rest = divmod(code-1, 1000)
    d, pair = divmod(rest, 100)
    j, i = divmod(pair, 10)
    if (not 0 <= i < j < len(values) or not 0 <= d < len(values)
            or target not in (i, j) or d in (i, j) or not values[d]):
        raise ValueError("Invalid ratio result")
    return ("new", i, j, d), target


class Rank:
    def __init__(self, library):
        if (library.resolve() != quantity_native.BINARY.resolve()
                or not quantity_native.stamp().is_file()
                or quantity_native.stamp().read_bytes() != quantity_native.receipt()):
            raise ValueError("Qualify the local quantity build before loading")
        fn = c.CDLL(str(library.resolve(strict=True))).corollary_ratio_v1
        fn.argtypes = [c.POINTER(RatioInput)]
        fn.restype = c.c_int32
        if fn(None) != -2 or fn(RatioInput()) != -2:
            raise ValueError("Invalid ratio contract")
        self.fn = fn

    def __call__(self, row, values):
        if len(row) != 54 or not 3 <= len(values) <= 10:
            raise ValueError("Invalid quantity layout")
        mask = sum(1 << i for i, n in enumerate(values) if n)
        item = RatioInput(len(values), mask, tuple(row[3:13]), tuple(row[13:24]), tuple(row[24:34]))
        return unpack(self.fn(item), values)
