"""Source sensitivity and the new independent replication. See ROLE-SOURCES.md."""
import argparse
import json
from time import perf_counter_ns
from unittest.mock import patch

import torch

from role_trial import RESULTS, roles, verify
import role_score


PINS = {"third": ("0519f51f598b6eb77a2ca8be9c3e1d5a8857af997187e2b26a1426775c10a957",
                  ("linked", "zero", "context")),
        "half": ("090281825ec68c608d1ccb5379846dfb594f745223b3ead1f45384af2325ed4b",
                 ("linked",))}


def records(name):
    pin, arms = PINS[name]
    return verify(RESULTS/("roles-"+name), RESULTS/("roles_"+name+".json"), pin=pin, arms=arms)


def repeat_screen(*, third=False):
    """Post-fit audit. Use prompts only, never change a row after opening the cohort."""
    from fit_role_sources import data
    import role_data
    import role_mawps
    group, blind, _ = role_score.cohort(not third, third)
    rows = role_data._held(role_score.HERE/(group+"_blind.json"), blind, 40, "body", ("a", "b"))
    counts = {}
    for name in ("original", *PINS):
        train, info = role_data.dataset() if name == "original" else data(name)
        if name != "original":
            ledger = json.loads((RESULTS/("roles_"+name+".json")).read_bytes())
            if info != ledger["training"]:
                raise ValueError("Changed training source")
        inputs = [(raw, program, role_data.project(raw)) for raw, program in train]
        _, check = role_mawps._screen(inputs, {"third" if third else "second": rows}, True)
        counts[name] = check
    return counts


def evaluate():
    methods = {}
    for name in ("original", *PINS):
        for key, (path, row) in (verify() if name == "original" else records(name)).items():
            start = perf_counter_ns()
            model = roles.load(path.read_bytes(), key, row)
            load_ms = round((perf_counter_ns()-start)/1e6, 4)
            scores = dict(load_ms=load_ms, replication=role_score.fresh(model.infer, second=True))
            if name != "original":
                scores.update(opened=role_score.fresh(model.infer), public=role_score.public(model.infer))
            methods[name+"-"+key] = scores
    return dict(methods=methods, second=role_score.SECOND, pins=PINS,
                torch=str(torch.__version__), threads=torch.get_num_threads())


def vector_controls():
    controls = {}
    for name, files in (("original", verify()), ("strict", records("third"))):
        for seed in roles.SEEDS:
            key = f"linked-{seed}"
            path, row = files[key]
            model = roles.load(path.read_bytes(), key, row)
            controls[name+"-"+key] = role_score.fresh(model.infer, third=True)
    return dict(controls=controls, blind=role_score.THIRD, keys=role_score.THIRD_KEYS,
                audit=repeat_screen(third=True), torch=str(torch.__version__))


def session():
    import role_session
    start = perf_counter_ns()
    files = records("third")
    models = []
    for seed in roles.SEEDS:
        key = f"linked-{seed}"
        path, row = files[key]
        models.append(roles.load(path.read_bytes(), key, row))
    load_ms = round((perf_counter_ns()-start)/1e6, 4)
    return dict(**role_session.measure(models), manifest=PINS["third"][0],
                seeds=roles.SEEDS, verify_and_load_ms=load_ms)


def summary():
    files = [*verify().values(), *(r for name in PINS for r in records(name).values())]
    if len(files) != 24 or len({r["sha256"] for _, r in files}) != 24:
        raise ValueError("Unexpected role weights")
    return dict(checkpoints=len(files), bytes=sum(r["bytes"] for _, r in files))


if __name__ == "__main__":
    actions = dict(screen=repeat_screen, evaluate=evaluate, session=session, verify=summary,
                   vector=vector_controls)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=actions)
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("network")) as dial:
        result = actions[parser.parse_args().action]()
        dial.assert_not_called()
    print(json.dumps(result, indent=2, sort_keys=True))
