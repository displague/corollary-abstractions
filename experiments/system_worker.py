"""Replay a fixed offline assembly. stdin is a list of unlabeled conversations."""

from dataclasses import replace
import json
import os
from pathlib import Path
import sys
from time import perf_counter_ns
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PROFILES = ("default", "participants", "people", "composed")
POINTERS = {"deferred": None, "unconstrained": None,
            "expanded": None, "expanded-11": 11, "expanded-23": 23, "expanded-47": 47}


def peak_bytes():
    """OS process high-water mark including libraries, fixtures and capture buffers."""
    if sys.platform == "win32":
        import ctypes as c
        from ctypes import wintypes as w

        class Memory(c.Structure):
            _fields_ = [("size", w.DWORD), ("faults", w.DWORD),
                        ("peak", c.c_size_t), ("others", c.c_size_t * 7)]

        counters = Memory()
        current = c.windll.kernel32.GetCurrentProcess
        current.restype = w.HANDLE
        query = c.windll.psapi.GetProcessMemoryInfo
        query.argtypes = [w.HANDLE, c.POINTER(Memory), w.DWORD]
        if not query(current(), c.byref(counters), c.sizeof(counters)):
            raise c.WinError()
        return counters.peak
    import resource
    n = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return n if sys.platform == "darwin" else 1024*n


def assembly(name):
    from dialogue import Chat

    if name == "default":
        return Chat(), {}
    if name == "participants":
        return Chat(participants=True), {}
    if name not in ("people", "composed") and name not in POINTERS:
        raise ValueError("Unregistered assembly")
    import people_capture
    import people_native
    import plan_native

    policy = people_capture.policies()["ordered"]
    library = plan_native.quantity_native.BINARY
    opening = plan_native.Guarded(policy.opening, library)
    panel = people_native.Guarded(policy.panel, library)
    opening.audit = panel.audit = False
    installed = replace(policy, opening=opening, panel=panel)
    if name in POINTERS:
        from deferred_chat import Trial
        session = Trial(installed, POINTERS[name], constrained=name != "unconstrained",
                        expanded=name.startswith("expanded"))
    elif name == "composed":
        from grounded_edit import Trial
        session = Trial(installed)
    else:
        session = people_capture.chat.factory(installed)
    return session, dict(opening=opening, followup=panel)


def reset(session):
    from whole_chat import cleared

    start = perf_counter_ns()
    session.reply("reset")
    duration = perf_counter_ns()-start
    if (not cleared(session) or session.local or session.scale.assist
            or getattr(session.problems, "shares", {}) or getattr(session.problems, "focus", None)
            or getattr(getattr(session.problems, "frame", None), "history", ())):
        raise ValueError("Session reset failed")
    return duration


def replay(session, histories):
    results = []
    for lines in histories:
        elapsed = reset(session)
        replies, ns, states = [], [], []
        for text in lines:
            start = perf_counter_ns()
            answer = session.reply(text)
            ns.append(perf_counter_ns()-start)
            if session.local or session.scale.assist or not isinstance(answer, str):
                raise ValueError("Expected an offline text response")
            replies.append(answer)
            p = session.problems
            if getattr(getattr(p, "frame", None), "history", ()):
                if p.problem is not None:
                    raise ValueError("Two simultaneous problems")
                frame = p.frame.trace()
                claim = p.claim
                frame["claim"] = [claim.owner, str(claim.value)] if claim else None
                states.append(("deferred", frame))
            else:
                states.append(None if p.problem is None else
                              (p.problem.text.values, p.problem.program, p.problem.target, p.source,
                               p.output, p.problem.text.words))
        results.append((elapsed, ns, replies, states))
    reset(session)
    return results


def run(name, histories):
    start = perf_counter_ns()
    import torch
    import expression_engine
    from public_chat import digest, files, WEIGHTS
    from whole_chat import QUESTION

    torch.set_num_threads(1)
    with (torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        base = "participants" if name == "participants" else "default"
        expected = json.loads((WEIGHTS/f"public_{base}.json").read_bytes())["checkpoints"]
        if files(base) != expected:
            raise ValueError(f"Changed released readers for {name}")
        session, guards = assembly(name)
        session._load()
        session.problems._models()
        warm = session.reply(QUESTION)
        if session.reader != "loaded" or session.problems.status != "loaded":
            raise ValueError("Missing frozen readers")
        info = dict(profile=session.profile, expression=expression_engine.backend(),
                    quantity="rust" if session.problems.native is not None else "python",
                    warm=warm == "I get 16 eggs from 64 × 3 ÷ 12.", torch=str(torch.__version__),
                    released_inputs=expected)
        if guards or "rust" in (info["expression"], info["quantity"]):
            info["library"] = digest(expression_engine.BINARY)
        if name in POINTERS:
            import deferred_chat
            info["deferred_fit"] = deferred_chat.EXPANDED if name.startswith("expanded") else deferred_chat.FIT
            info["seed"] = POINTERS[name]
        ready = perf_counter_ns()
        results = replay(session, histories)
        end = perf_counter_ns()
        if files(base) != expected or info["expression"] != expression_engine.backend():
            raise ValueError("Dependencies changed during replay")
        for key, guard in guards.items():
            if guard.failures:
                raise ValueError(f"Native failure in {key}")
            info[key] = dict(calls=guard.calls, retries=guard.retries, packed_bytes=guard.bytes)

    return dict(name=name, rows=results, runtime=info, peak_bytes=peak_bytes(),
                setup_ms=(ready-start)/1e6, replay_ms=(end-ready)/1e6)


if __name__ == "__main__":
    sys.path.append(str(HERE.parent))
    os.environ["HF_HUB_OFFLINE"] = "1"
    print(json.dumps(run(sys.argv[1], json.load(sys.stdin)), allow_nan=False))
