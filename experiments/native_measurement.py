"""Shared timing for the isolated Rust evidence workers."""
import os
import subprocess
from time import perf_counter


def peak_bytes(proc):
    """Peak working set of this worker only. Leave unavailable OS counters null."""
    if os.name != "nt":
        return None
    import ctypes as c
    from ctypes import wintypes as w

    class Memory(c.Structure):
        _fields_ = [("size", w.DWORD), ("faults", w.DWORD),
                    ("peak", c.c_size_t), ("others", c.c_size_t * 7)]

    counters = Memory()
    query = c.windll.psapi.GetProcessMemoryInfo
    query.argtypes = [w.HANDLE, c.POINTER(Memory), w.DWORD]
    if not query(int(proc._handle), c.byref(counters), c.sizeof(counters)):
        raise c.WinError()
    return counters.peak


def execute(binary, wire, *args, cwd=None):
    start = perf_counter()
    with subprocess.Popen([str(binary), *args], cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            raw, _ = proc.communicate(input=wire, timeout=30)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            raise
        elapsed = perf_counter()-start
        if proc.returncode:
            raise ValueError("native worker failure")
        peak = peak_bytes(proc)
    return raw, elapsed, peak
