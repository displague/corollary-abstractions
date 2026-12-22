"""Versioned, local selection for default chat. A profile never names executable code."""
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SELECTION = HERE / "chat_selection.json"
REPORT = HERE / "results/whole_chat.json"
BASELINE = {"schema": 1, "profile": "standard", "previous": None, "evidence": None}


def selection(data, evidence):
    if not isinstance(data, dict) or type(data.get("schema")) is not int:
        raise ValueError("Invalid profile schema")
    if data == BASELINE:
        return "standard"
    raw = evidence.read_bytes().replace(b"\r\n", b"\n")
    if data != dict(schema=1, profile="reuse", previous="standard",
                    evidence=sha256(raw).hexdigest()):
        raise ValueError("Unrecognized chat profile or evidence")
    report = json.loads(raw)
    if (not isinstance(report, dict) or type(report.get("schema")) is not int or report.get("schema") != 1
            or not isinstance(report.get("decisions"), dict)
            or report["decisions"].get("reuse") != dict(accepted=True, reasons=[], lost_turns=[])):
        raise ValueError("No accepted comparison")
    return "reuse"


def selected(path=SELECTION, evidence=REPORT):
    """Resolve once per Chat. A missing or damaged deployment uses the previous behavior."""
    try:
        return selection(json.loads(path.read_bytes()), evidence)
    except (OSError, ValueError, RecursionError):
        return "standard"
