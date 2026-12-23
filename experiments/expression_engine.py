"""Explicit, per-checkout qualification for the optional expression library.

Nothing builds or loads on import. A new process resolves the backend on
first use. A stale, missing or incompatible local build uses Python.
"""
import argparse
from contextlib import suppress
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import tempfile
import threading

if __package__:
    from . import expression_parity, formal_expression
    from .operation_program import library_path
else:
    import expression_parity, formal_expression
    from operation_program import library_path

BINARY = library_path()
_ROOT = Path(__file__).resolve().parent
_RUST = _ROOT/"rust_executor"/"src"/"expression.rs"
_ABI = _RUST.with_name("lib.rs")
_PYTHON = _ROOT/"formal_expression.py"
_INVALID = -(1 << 63)
_START = re.compile(r"[ \t]*(?:[0-9(+\-]|(?:true|false|not)\b)", re.ASCII | re.I)


def _key():
    return sha256(os.fsencode(os.path.normcase(BINARY.absolute()))).hexdigest()


def _stamp():
    return Path.home()/".cache"/"corollary"/"expressions"/(_key()+".json")


def _receipt():
    def source(path):
        return sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()

    fields = dict(version=1, checkout=_key(), binary=sha256(BINARY.read_bytes()).hexdigest(),
                  python=source(_PYTHON), rust=source(_RUST), abi=source(_ABI),
                  bridge=source(Path(__file__)), controls=source(Path(expression_parity.__file__)))
    return (json.dumps(fields, sort_keys=True)+"\n").encode("ascii")


def _qualify():
    receipt = _receipt()
    native = Native(BINARY)
    counts = expression_parity.qualify(expression_parity.BINARY, native.evaluate)
    publish_qualification(_stamp, _receipt, receipt)
    return counts


def publish_qualification(stamp, receipt, expected):
    """Write one checkout-local approval after the component's own parity run."""
    path = stamp()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temporary = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with temporary:
            temporary.write(expected)
        if receipt() != expected:
            raise ValueError("Files changed during qualification")
        os.replace(temporary.name, path)
    finally:
        Path(temporary.name).unlink(missing_ok=True)


def select_panel(stamp, receipt, native, models):
    with suppress(AttributeError, ImportError, OSError, RuntimeError, TypeError, ValueError):
        with stamp().open("rb") as approval:
            saved = approval.read(4096)
        if saved == receipt():
            return native(models)
    return None


class Native:
    """The C interface copies a bounded value. No borrowed buffer or process state."""
    def __init__(self, path):
        import ctypes

        class Text(ctypes.Structure):
            _fields_ = [("size", ctypes.c_uint64), ("data", ctypes.c_char*1024)]

        self._text = Text
        self._call = ctypes.CDLL(str(path.resolve(strict=True))).corollary_expression_v1
        self._call.argtypes = [Text]
        self._call.restype = ctypes.c_int64

    def evaluate(self, raw):
        if not isinstance(raw, str) or len(raw) > 1024 or not raw.isascii() or "\0" in raw:
            return None
        result = self._call(self._text(len(raw), raw.encode("ascii")))
        if result == _INVALID:
            return None
        if result in (_INVALID+1, _INVALID+2):
            return str(result == _INVALID+2)
        if abs(result) > 10**15:
            raise ValueError("Invalid native result")
        return str(result)


_lock = threading.Lock()
_selected = False
_native = None


def _select():
    global _selected, _native
    with _lock:
        if not _selected:
            with suppress(AttributeError, OSError, ValueError, RuntimeError):
                with _stamp().open("rb") as approval:
                    saved = approval.read(4096)
                if saved == _receipt():
                    _native = Native(BINARY)
            _selected = True
        return _native


def backend():
    return "rust" if _select() is not None else "python"


def evaluate(raw):
    global _native
    if (not isinstance(raw, str) or len(raw) > 1024 or not raw.isascii()
            or "\r" in raw or "\n" in raw or not _START.match(raw)):
        return None
    native = _select()
    if native is not None:
        try:
            return native.evaluate(raw)
        except (OSError, ValueError):
            with _lock:
                _native = None
    return formal_expression.evaluate(raw)


def qualification_cli(description, qualify, stamp, disabled):
    parser = argparse.ArgumentParser(description=description)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--qualify", action="store_true")
    mode.add_argument("--disable", action="store_true")
    if parser.parse_args().qualify:
        print(json.dumps(qualify(), sort_keys=True))
    else:
        stamp().unlink(missing_ok=True)
        print(disabled)


if __name__ == "__main__":
    qualification_cli(__doc__, _qualify, _stamp, "Native expressions disabled for new sessions.")
