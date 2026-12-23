"""Public and previously opened controls. No new independent histories here."""
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import event_replay as prior
import inquiry_bounds as bounds
from inquiry_capture import chat, plain, previous, reader


PUBLIC = ("ordered", "typed", "guarded", "auxiliary")
ROOT = chat.study.ROOT


def scripts(policy, original):
    suite = prior.loss.whole_chat
    scores, replies = prior.ROLE._scripts(chat.factory, policy, suite)
    changed = [dict(script=case.name, turn=i, frozen=a, current=b)
               for case, left, right in zip(suite.CASES, original, replies, strict=True)
               for i, (a, b) in enumerate(zip(left, right, strict=True), 1) if a != b]
    return dict(scores=scores, changed=changed)


def replay(policy, baseline):
    with patch.object(prior.baseline.boundary, "factory", chat.factory):
        result, _, _ = prior.baseline.public(policy)
    for arm in ("default", "candidate"):
        actual = result["report"]["overall"][arm]
        expected = baseline["report"]["overall"][arm]
        if actual["outputs_sha256"] != expected["outputs_sha256"] or result["traces"] != baseline["traces"]:
            raise ValueError("Public answers or provenance changed")
    instance = chat.factory(policy)
    controls = [prior.capture.session(instance, [s]) for _, s, _ in prior.loss.CASES]
    earlier = [dict(digest=prior.ROLE._digest(dict(r, ns=None)),
                    value=str(prior.loss.public_chat.extract(r["replies"][0]))) for r in controls]
    if earlier != baseline["older"]:
        raise ValueError("Changed standalone controls")
    result["controls"] = prior.ROLE._digest(earlier)
    return result


def run():
    models, _ = previous.methods()
    options, _ = reader.compose(models)
    baseline = json.loads((ROOT/"typed_replay.json").read_bytes())["runs"]["words"]
    public = {}
    for name in PUBLIC:
        public[name] = replay(options[name], baseline)
        print(name, file=sys.stderr, flush=True)
    a = prior.old.labels(prior.old.fresh.rows(), prior.old.pinned("inventory_context_keys.json", prior.old.KEY))
    b = prior.score.key(prior.old.pinned("count_source_blind.json", prior.score.INPUT),
                        prior.old.pinned("count_source_keys.json", prior.score.KEY))
    typed = prior.grade.trial.pairs()
    keys = prior.grade.labels(typed, prior.old.pinned("typed_keys.json", prior.grade.KEY))
    frozen, original = prior.ROLE._scripts(chat.factory, models["frozen"], prior.loss.whole_chat)
    if frozen != baseline["report"]["scripts"]["candidate"]:
        raise ValueError("Changed Words responses")
    opened, retained, history = {}, {}, {}
    bounds_report = json.loads((ROOT/"inquiry_bounds.json").read_bytes())
    groups = list(bounds.opened())
    for name, method in options.items():
        opened[name] = {label: bounds.measure(method, lines, truth) for label, lines, truth in groups}
        history[name] = scripts(method, original)
        if name in PUBLIC:
            if public[name]["report"]["scripts"]["candidate"] != history[name]["scores"]:
                raise ValueError("Unstable script replies")
        for k in opened[name]:
            if name in bounds_report[k] and opened[name][k] != bounds_report[k][name]:
                raise ValueError("Changed baseline")
        if name in (*PUBLIC, "overlap", "frozen"):
            instance = chat.factory(method)
            with patch.object(prior.chat, "factory", return_value=instance):
                retained[name] = dict(
                    earlier=prior.retained(method, prior.old.fresh.schedule(), *a),
                    recent=prior.retained(method, prior.capture.pairs(prior.ROOT/"count_source_blind.json"), *b),
                    typed=prior.typed_history(method, typed, keys))
    if opened["ordered"] != opened["typed"] or history["ordered"] != history["typed"]:
        raise ValueError("Backend changed a decision")
    for key, group in retained["ordered"].items():
        for mode, row in group.items():
            if row["digest"] != retained["typed"][key][mode]["digest"]:
                raise ValueError("Backend changed a prior history")
    return dict(weights=reader.PIN, public=public, opened=opened, retained=retained, scripts=history)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2))
