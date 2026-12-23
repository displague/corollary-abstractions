"""Install the frozen argument scorer for a whole offline Chat comparison."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

import revision_worker as prior

FIT = "f190fe3ec29313cb85a7b8e3a396ca1317e7c7cd36bedc7faef3698ee1cc4e92"
PROFILES = {k.replace("reviewed", "learned"): k for k in prior.PROFILES if k.startswith("reviewed")}


def run(name, histories):
    base = prior.base
    factory = base.assembly

    def install(original):
        import assignment_fit as fit
        folder = fit.HERE/"results"
        raw = (folder/"assignment_fit.json").read_text(encoding="utf8").encode()
        if sha256(raw).hexdigest() != FIT:
            raise ValueError("Assignment receipt changed")
        scorers = fit.load(folder/"assignments", json.loads(raw))
        seed = base.POINTERS[original]
        if seed is not None:
            scorers = (scorers[fit.common.SEEDS.index(seed)],)
        session, guards = factory(original)
        session.interpret = fit.net.Panel(scorers)
        return session, guards

    with patch.object(base, "assembly", install):
        result = prior.run(PROFILES[name], histories)
    result["name"] = name
    result["runtime"].update(assignment_fit=FIT, mask=True)
    return result


if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
    print(json.dumps(run(sys.argv[1], json.load(sys.stdin)), allow_nan=False))
