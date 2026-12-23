"""Opened component substitutions. Preserve original sessions and evidence."""
from dataclasses import replace
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from event_roles import TOKEN
from observation_bounds import writers
from observation_capture import capture, grade, loss, methods, old, plain, schedule, study
from observation_score import KEY, evidence, labels
from event_replay import ROLE


ARMS = ("overlap", "last", "gate", "any", "unlinked", "novel", "project", "linked_edit")


def project(raw, values, *, hide):
    """Candidate-specific counterfactual after scoring the unmodified query."""
    digits = [w for w in study.fit.tokens(raw) if w.isdigit()]
    if any(len(w) > 8 or int(w) not in values for w in digits):
        return None
    if digits and hide:
        return TOKEN.sub(lambda m: " " if m.group().isdigit() else m.group(), raw)
    return raw


class Attempt(study.Attempt):
    def resolve(self, raw, candidates):
        mode = self.method.name
        if mode == "linked_edit":
            result = study.decide(self.method, candidates, study.fit.tokens(raw))
            if result and project(raw, result[0][3], hide=False) is not None:
                return result
            return None
        query = study.fit.tokens(raw)
        terms = {w.lower() for w in query}
        row = (candidates[0] if mode == "last" else max(
            candidates, key=lambda x: len(terms.intersection(w.lower() for w in x[2]))))
        if mode in ("gate", "any", "unlinked"):
            panels = [(m,) for m in self.method.models] if mode == "any" else [self.method.models]
            if not any(study.decide(replace(self.method, models=panel), [row], query)
                       for panel in panels):
                return None
        if mode in ("novel", "project"):
            raw = project(raw, row[3], hide=mode == "project")
            if raw is None:
                return None
        return study.Attempt(replace(self.method, name="overlap")).resolve(raw, [row])


def reader(method):
    instance = study.Trial(method)
    instance.candidate = Attempt(method)
    return instance


def run():
    models, _ = methods()
    histories = schedule()
    groups = [(name, rows, [dict(y, source=0 if y["value"] is not None else None) for y in keys])
              for name, rows, keys in writers()]
    groups.append(("third", histories, labels(histories, old.pinned("observation_keys.json", KEY))))
    result = {}
    suite = loss.whole_chat
    _, frozen = ROLE._scripts(study.factory, models["frozen"], suite)
    initial = json.loads((study.ROOT/"observation_grade.json").read_bytes())
    for mode in (*ARMS, "linked"):
        name = "unlinked" if mode == "unlinked" else "linked"
        policy = replace(models[name], name=mode)
        instance = study.factory(policy) if mode == "linked" else reader(policy)
        output = {}
        for writer, rows, keys in groups:
            records = [capture.session(instance, lines) for lines in rows]
            values = grade.numbers(records, loss.public_chat.extract, -1)[0]
            marks = grade.marks(values, keys)
            proof = evidence(records, rows, keys)
            # Only the new memory calculation attaches a distance.
            bypass = [i for i, (row, v) in enumerate(zip(records, values, strict=True), 1)
                      if v is not None and "distance" not in (row["traces"][-1] or {})]
            if writer == "third" and mode == "overlap":
                prior = initial["split"]["overlap"]
                if proof != prior["evidence"] or any(v != prior["strict"][k] for k, v in marks.items()):
                    raise ValueError("Overlap control changed")
            output[writer] = dict(**marks, proof=proof, other_numbers=bypass,
                                  digest=ROLE._digest([dict(r, ns=None) for r in records]))
            if writer == "third":
                output[writer]["selectors"] = [
                    dict(id=i, replies=r["replies"], basis=r["basis"])
                    for i, (r, y) in enumerate(zip(records, keys, strict=True), 1)
                    if y["group"] == "number"]
        _, observed = ROLE._scripts(study.factory if mode == "linked" else lambda candidate: reader(candidate),
                                    policy, suite)
        output["scripts"] = {case.name: replies for case, replies in zip(suite.CASES, observed, strict=True)
                             if case.name == "catalog_subtraction"}
        output["changed_replies"] = [
            dict(script=case.name, turn=i, frozen=a, candidate=b)
            for case, first, second in zip(suite.CASES, frozen, observed, strict=True)
            for i, (a, b) in enumerate(zip(first, second, strict=True), 1) if a != b]
        result[mode] = output
    return result


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
