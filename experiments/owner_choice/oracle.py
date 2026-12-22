"""ADR 0094 private expectations for the source freeze at 5250215.

Use the design's state table directly. Never infer a label from a line,
a reader proposal, a candidate decision or a previous generated record.
Expect 420 supported turns per revision and 90 separate refusals per file.
"""

from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path


PINS = {
    "household": "607e1afeb230d0b4872ad3ccd8a7594d91d9a85fdf37ddf14aef71a2db32e011",
    "technical": "022e9210f798feb73886e1d0c7b6a72fa7326adc834c6f76867b6e91de20aa17",
    "pilot": "f8c1a5a65bf4b2ffe43f17a48d3a1db20a067c2ff9b74c8fae6443b53508505e",
    "fresh": "9bc30990429ce0f475f694038acf1fd265b84008858bc11e28292e0ea5e33165",
}
# Columns are primary states. Each row lists companion states in one block.
COMPANION = ((1, 2, 0), (2, 0, 1), (0, 1, 2))
BASE = ((11, 14), (19, 22), (27, 30), (35, 38), (43, 46))
POLICY = ("answer", "ask", "missing")
ORDER = ((0, 1), (1, 0))


def _digest(obj):
    text = json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return sha256(text.encode("utf-8")).hexdigest()


def _key(row):
    return row["episode"], row["revision"], row["turn"], row["branch"]


def _group(population, scene, s, b, p, o, q, revision):
    owners, items, container = scene["owners"], scene["items"], scene["container"]
    states = (p, COMPANION[b][p])
    target = states[q]
    question = scene["question"].format(item=items[q], container=container)
    pending = [question, scene["follow"]]
    replies = [scene["reply"].format(owner=name) for name in owners[:2]]

    def line(k, j, number, template="capacity"):
        return scene[template].format(owner=owners[k], item=items[j], container=container, n=number)

    facts = []
    for k in ORDER[o]:
        for j, state in enumerate(states):
            low = BASE[s][j] + (45 if revision and j != q else 0)
            value = low if state == 0 else low + k
            facts.append(line(k, j, value, "other" if state == 2 else "capacity"))

    def reading(k):
        index = ORDER[o].index(k) * 2 + q
        pair = [owners[k], items[q]]
        capacity = (BASE[s][q], BASE[s][q] + k, None)[target]
        return dict(owner=owners[k], item=items[q], container=container, capacity=capacity,
                    source_ids=[index], spans=[facts[index]], missing=[pair] if target == 2 else [])

    def record(variant, query, decision, *, who=None, branch="-", reason=None, evidence=facts):
        lines = [*evidence, scene["detour"]]
        turn = 1 if branch == "-" else 2
        ask = decision == "ask"
        readings = [] if reason else [reading(k) for k in ((0, 1) if who is None else (who,))]
        value = readings[0]["capacity"] if decision == "answer" else None
        follow = scene["follow"] if ask else None
        reply = str(value) if value is not None else follow or decision
        partition = {r: [owners[k], items[q]] for k, r in enumerate(replies)} if ask else {}
        before = pending if turn == 2 else None
        after = pending if ask or branch == "invalid" else None
        return dict(format="reference_decision/1", manifest_sha256=PINS[population],
                    episode=f"{population}-{s}{b}{p}{o}{q}-{variant}", revision=revision,
                    turn=turn, branch=branch, parent_turn=1 if turn == 2 else None,
                    query_span=query, reply=reply, decision=decision, refusal_reason=reason,
                    value=value, follow_up=follow, partition=partition, readings=readings,
                    history_before=_digest([lines, before]), history_after=_digest([lines, after]))

    if target == 1:
        for k in (0, 1):
            explicit = scene["explicit"].format(owner=owners[k], item=items[q], container=container)
            yield record(f"explicit{k}", explicit, "answer", who=k)
    yield record("regular", question, POLICY[target])
    if target == 1:
        for k in (0, 1):
            yield record("regular", replies[k], "answer", who=k, branch=str(k))
        if revision == 0:
            yield record("invalid", scene["invalid"], "refuse", branch="invalid",
                         reason="unrecognized reply")
    if (revision, b, p, q) == (0, 0, 1, 0):
        reduced = facts.copy()
        del reduced[ORDER[o].index(1) * 2]
        yield record("deleted", question, "refuse", reason="one unknown", evidence=reduced)
        for variant, k, reason in (("conflict", 0, "conflict"), ("third", 2, "third owner")):
            added = line(k, 0, BASE[s][0] + 4)
            yield record(variant, question, "refuse", reason=reason, evidence=[*facts, added])


def build(population: str) -> list[dict]:
    if population not in PINS:
        raise ValueError("Unknown source population")
    text = Path(__file__).with_name(population + ".json").read_text(encoding="utf-8")
    if sha256(text.encode("utf-8")).hexdigest() != PINS[population]:
        raise ValueError("Changed source freeze")
    scenes = json.loads(text)
    if len(scenes) != len(BASE):
        raise ValueError("Missing scene")
    records = []
    for s, scene in enumerate(scenes):
        for b, p, o, q, rev in product(range(3), range(3), range(2), range(2), range(2)):
            records.extend(_group(population, scene, s, b, p, o, q, rev))
    if len(records) != 930 or len(set(map(_key, records))) != 930:
        raise ValueError("Unexpected or duplicated key")
    expected = Counter({(r, 1, "answer"): 180 for r in (0, 1)})
    for rev in (0, 1):
        expected[rev, 1, "ask"] = expected[rev, 1, "missing"] = 60
        expected[rev, 2, "answer"] = 120
    expected[0, 1, "refuse"], expected[0, 2, "refuse"] = 30, 60
    if Counter((v["revision"], v["turn"], v["decision"]) for v in records) != expected:
        raise ValueError("Incomplete decision coverage")
    return sorted(records, key=_key)


if __name__ == "__main__":
    for name in PINS:
        print(name, _digest(build(name)))
