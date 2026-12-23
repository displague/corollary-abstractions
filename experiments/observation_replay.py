"""Opened controls and public tasks. No third-writer inputs."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import event_replay as prior
from observation_bounds import writers
from observation_capture import methods, plain, study


PUBLIC = ("linked", "typed", "native", "inventory")


def run(*, legacy=False):
    models, setup = methods(legacy=legacy)
    results, opened = {}, {}
    for name in PUBLIC:
        with patch.object(prior.baseline.boundary, "factory", study.factory):
            public, _, _ = prior.baseline.public(models[name])
        results[name] = public
        print(name, file=sys.stderr, flush=True)
    baseline = json.loads((study.ROOT/"typed_replay.json").read_bytes())["runs"]["words"]
    for row in results.values():
        if not legacy:
            a = baseline["report"]["scripts"]["candidate"]["codes"]
            b = row["report"]["scripts"]["candidate"]["codes"]
            if a.keys() != b.keys():
                raise ValueError("Changed script roster")
            row["changed_script_codes"] = {k: [a[k], b[k]] for k in a if a[k] != b[k]}
        for arm in ("default", "candidate"):
            actual = row["report"]["overall"][arm]
            expected = baseline["report"]["overall"][arm]
            if actual["outputs_sha256"] != expected["outputs_sha256"] or row["traces"] != baseline["traces"]:
                raise ValueError("Public results or provenance changed")
    a = prior.old.labels(prior.old.fresh.rows(), prior.old.pinned("inventory_context_keys.json", prior.old.KEY))
    b = prior.score.key(prior.old.pinned("count_source_blind.json", prior.score.INPUT),
                        prior.old.pinned("count_source_keys.json", prior.score.KEY))
    typed = prior.grade.trial.pairs()
    keys = prior.grade.labels(typed, prior.old.pinned("typed_keys.json", prior.grade.KEY))
    events = list(writers())
    for name, method in models.items():
        reader = study.factory(method)
        if name in PUBLIC:
            controls = [prior.capture.session(reader, [s]) for _, s, _ in prior.loss.CASES]
            earlier = [dict(digest=prior.ROLE._digest(dict(r, ns=None)),
                            value=str(prior.loss.public_chat.extract(r["replies"][0]))) for r in controls]
            if earlier != baseline["older"]:
                raise ValueError("Changed standalone control")
            if not legacy:
                results[name]["controls"] = prior.ROLE._digest(earlier)
        with patch.object(prior.chat, "factory", return_value=reader):
            group = {label: prior.typed_history(method, lines, truth) for label, lines, truth in events}
            if name in PUBLIC or name in ("unlinked", "frozen"):
                group["earlier"] = prior.retained(method, prior.old.fresh.schedule(), *a)
                group["recent"] = prior.retained(method, prior.capture.pairs(prior.ROOT/"count_source_blind.json"), *b)
                group["typed"] = prior.typed_history(method, typed, keys)
        opened[name] = group
    for name in ("typed", "native"):
        if results["linked"]["report"]["scripts"] != results[name]["report"]["scripts"]:
            raise ValueError("Changed script")
        for k, modes in opened[name].items():
            for mode, row in modes.items():
                if row["digest"] != opened["linked"][k][mode]["digest"]:
                    raise ValueError("Changed control")
    return dict(fits=study.LEGACY if legacy else study.PIN, setup=setup, public=results, opened=opened)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        import argparse
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--legacy", action="store_true")
        print(json.dumps(run(legacy=parser.parse_args().legacy), sort_keys=True, indent=2))
