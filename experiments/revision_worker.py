"""Run a replacement in the unchanged ADR 0155 replay harness."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

import system_worker as base

PROFILES = {name.replace("expanded", variant): name for variant in ("reviewed", "masked")
            for name in base.POINTERS if name.startswith("expanded")}


def run(name, histories):
    factory = base.assembly

    def install(original):
        import deferred_chat
        import revision_chat
        with patch.object(deferred_chat, "Trial", revision_chat.Trial):
            session, guards = factory(original)
        if not isinstance(session, revision_chat.Trial):
            raise ValueError("Missing replacement")
        if name.startswith("masked"):
            import role_mask
            session.interpret = role_mask.vote
        return session, guards

    with patch.object(base, "assembly", install):
        result = base.run(PROFILES[name], histories)
    result["name"] = name
    result["runtime"]["evidence"] = "occurrences-v1"
    result["runtime"]["mask"] = name.startswith("masked")
    return result


if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
    print(json.dumps(run(sys.argv[1], json.load(sys.stdin)), allow_nan=False))
