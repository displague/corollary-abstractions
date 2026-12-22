"""Offline single-request Qwen comparison for ADR 0094. No access to study data."""
from hashlib import sha256
import re
from time import perf_counter
from unittest.mock import patch

from experiments import long_reference

INSTRUCTION = (
    "Use only the user's statements about the requested item. Ignore unrelated remarks. "
    "A current count gives no exact maximum. A stated capacity of zero is valid. "
    "REFUSE if there is a third owner, a missing owner's statement, conflicting capacities "
    "for the same owner and item, or a maximum for only one owner. "
    "If both owners have statements but neither states a maximum, return MISSING. "
    "Otherwise give the named owner's capacity. If no owner is specified, give the common "
    "capacity when equal or ASK when the capacities differ. "
    "After ASK, answer the original question for the owner selected by the reply. "
    "REFUSE if the reply does not identify exactly one of those owners. "
    "Output exactly one nonnegative integer in digits or one of ASK, MISSING, REFUSE. "
    "No units, explanation or other text."
)


def decode(raw, truncated):
    """Only complete, single-answer responses qualify. Preserve a real zero."""
    if truncated is not False or not isinstance(raw, str):
        return None
    token = raw.strip()
    if token in ("ASK", "MISSING", "REFUSE"):
        return token.lower()
    if re.fullmatch(r"[0-9]+", token):
        try:
            return int(token)
        except ValueError:  # Python's integer conversion limit
            return None
    return None


def _messages(lines, question, pending):
    original = question if pending is None else pending[0]
    turns = long_reference.conversation(INSTRUCTION, "\n".join([*lines, original]))
    if pending is not None:
        turns.extend((dict(role="assistant", content=pending[1]),
                      dict(role="user", content=question)))
    return turns


def _offline(*args, **kwargs):
    raise AssertionError("Network access during offline reference")


def load():
    """Load the pinned local snapshot once. Every call reconstructs only its own history."""
    import torch

    if long_reference.CAP != 192:
        raise ValueError("Changed reference generation cap")
    torch.set_num_threads(1)
    files = long_reference.files()
    # long_reference already uses local_files_only. Avoid replacing the
    # process environment in tests that run before the Git history checks.
    with torch.inference_mode(), patch("socket.socket.connect", _offline):
        start = perf_counter()
        generate, system = long_reference.load()
        system["load_s"] = round(perf_counter() - start, 3)
    if files != long_reference.files():
        raise ValueError("Changed reference snapshot during loading")

    def run(lines, question, pending):
        messages = _messages(lines, question, pending)
        with torch.inference_mode(), patch("socket.socket.connect", _offline):
            (raw, truncated), = generate([messages])
        return raw.strip(), truncated

    return run, dict(model="Qwen/Qwen2.5-1.5B-Instruct", files=files, system=system,
                     instruction=INSTRUCTION, instruction_sha256=sha256(INSTRUCTION.encode()).hexdigest(),
                     batch_size=1, template="native", history="LF-joined evidence and first question")
