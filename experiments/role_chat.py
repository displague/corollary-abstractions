"""One shadow composition for ADRs 0087 and 0088. Never selected by default."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import torch

import counted_classes
from dialogue import Chat
import expression_engine
import inventory_reader
from inventory_blind import CASES as LISTS
import noun_facts
import public_chat as public
import train_transfer_roles
from transfer_blind import CASES
from transfer_ledger import Ledger, consensus
from transfer_oracle import FRAMES
import transfer_roles
import whole_chat


def frozen(directory, manifest, variants, loader):
    weights = json.loads((public.WEIGHTS/manifest).read_bytes())["weights"]
    models = []
    for key, seed, blind in variants:
        if blind:
            continue
        path = directory/f"{key}.pt"
        if public.digest(path) != weights[key]["sha256"]:
            raise ValueError(f"Changed reader {key}")
        model = loader(path, seed, blind)
        if model.seed != seed or model.blind:
            raise ValueError("Reader identity")
        models.append(model)
    if len(models) != 3:
        raise ValueError("Missing readers")
    return tuple(models)


class Candidate:
    def __init__(self):
        self.inventory = frozen(inventory_reader.DIRECTORY, "inventory_trial.json",
                                inventory_reader.variants(), inventory_reader.load)
        self.roles = frozen(train_transfer_roles.DIRECTORY, "transfer_roles.json",
                            train_transfer_roles.variants(), lambda p, s, b: transfer_roles.load(p))
        self.index = noun_facts.load()
        self.reset()

    def reset(self):
        self.ledger = Ledger()

    def reply(self, raw):
        proposal = counted_classes.agree(model.predict(raw) for model in self.inventory)
        counted = counted_classes.count(proposal, self.index)
        if counted is not None:
            return str(counted.total), counted.explain(self.index)
        frame = consensus(model.predict(raw) for model in self.roles)
        result = self.ledger.apply(raw, frame)
        if result.status == "answered":
            return str(result.value), "I counted receipts minus payments in these turns. " + " ".join(
                event.evidence for event in result.evidence)
        if result.status == "proposed":
            event, = result.evidence
            return (f"I read that as {event.amount} {event.unit} from {event.giver} to {event.recipient}.",
                    "My reading is provisional. I used “" + event.evidence + "”.")
        return None


def dialogues(chat, cases=CASES):
    rows = {}
    for key, turns, answers in cases:
        chat.reply("reset")
        results = []
        for raw in turns:
            prior = len(chat.candidate.ledger.events) if chat.candidate else 0
            start = perf_counter()
            answer = chat.reply(raw)
            elapsed = 1000*(perf_counter()-start)
            guess = public.extract(answer)
            added = chat.candidate.ledger.events[prior:] if chat.candidate else []
            results.append(dict(value=None if guess is None else str(guess), ms=round(elapsed, 4),
                                proposals=[list(event.addresses) for event in added]))
        rows[key] = results
    return rows


def list_replay(chat):
    results = {}
    for key, raw, answer in LISTS:
        chat.reply("reset")
        response = chat.reply(raw)
        value = public.extract(response)
        if key == "control-arithmetic":
            # The inventory reader should abstain. A separate route can answer 25 minus 9.
            answer = 16
        results[key] = dict(value=None if value is None else str(value),
                            correct=value is not None and value == answer,
                            false_number=value is not None and answer is None,
                            proposed=len(chat.candidate.ledger.events) if chat.candidate else 0)
    return results


def paired(rows, field="value", cases=CASES):
    count = dict(both=0, correct=0, wrong=0, unscored=0, false_numbers=0,
                 explicit_unknown=0, interrupted=0, unsolicited=0)
    times = []
    for key, turns, answers in cases:
        records = rows[key]
        if len(records) != len(turns):
            raise ValueError("Incomplete conversation")
        times.extend(record["ms"] for record in records)
        count["unsolicited"] += sum(row[field] not in (None, "unknown") for row in records[:-len(answers)])
        readings = [r[field] for r in records[-len(answers):]]
        if answers == (None,):
            count["false_numbers"] += readings[0] not in (None, "unknown")
            count["explicit_unknown"] += readings[0] == "unknown"
            continue
        hits = 0
        for prediction, answer in zip(readings, answers, strict=True):
            if prediction in (None, "unknown"):
                count["unscored"] += 1
            elif prediction == str(answer):
                hits += 1
            else:
                count["wrong"] += 1
        count["correct"] += hits
        count["both"] += hits == 2
        count["interrupted"] += hits == 2 and len(turns) > 4
    return dict(**count, **public.distribution(times))


def measure(candidate, *, factory=None):
    start = perf_counter()
    pilot = (factory or Candidate)() if candidate else None
    chat = Chat(profile="reuse", candidate=pilot) if candidate else Chat()
    chat._load()
    chat.problems._models()
    if chat.reader != "loaded" or chat.problems.status != "loaded" or chat.profile != "reuse":
        raise ValueError("Default offline readers unavailable")
    backend = expression_engine.backend()
    setup = perf_counter()-start
    warm = chat.reply("If I walk 50 miles per day, how far could I walk in 50 days?")
    prior = json.loads((public.WEIGHTS/"public_default.json").read_bytes())
    if public.files("default") != prior["checkpoints"]:
        raise ValueError("Changed chat weights")
    by_task, all_rows = {}, []
    for task, (_, count, pin) in public.PINS.items():
        old = prior["tasks"][task]
        if pin != old["source"] or count != old["total"]:
            raise ValueError("Changed inputs")
        digest = sha256()
        records = []
        proposals = 0
        native = chat.problems.native
        calls = native.calls if native else 0
        fallbacks = native.fallbacks if native else 0
        for question, target in public.cases(task):
            chat.reply("reset")
            if not whole_chat.cleared(chat) or chat.local or (pilot and pilot.ledger.events):
                raise ValueError("Session leaked")
            start = perf_counter()
            answer = chat.reply(question)
            elapsed = (perf_counter()-start)*1000
            guess = public.extract(answer)
            status = "unscored" if guess is None else "correct" if guess == target else "wrong"
            records.append((status, elapsed))
            digest.update(json.dumps([answer, False, status]).encode()+b"\n")
            if pilot:
                proposals += len(pilot.ledger.events)
        codes = "".join(status[0] for status, _ in records)
        by_task[task] = dict(**public.summary(records), outcomes=codes,
                             native_calls=native.calls-calls if native else 0,
                             native_fallbacks=native.fallbacks-fallbacks if native else 0,
                             elapsed_us=[round(t*1000) for _, t in records],
                             source=pin, outputs_sha256=digest.hexdigest(), provisional_events=proposals,
                             lost=sum(a == "c" and b != "c" for a, b in zip(old["outcomes"], codes, strict=True)))
        all_rows.extend(records)
        print(task, codes.count("c"), codes.count("w"), codes.count("u"), proposals, flush=True)
    trials = dialogues(chat)
    lists = list_replay(chat)
    mismatches = [(k, i) for k, records in trials.items() for i, row in enumerate(records)
                  for p in row["proposals"] if tuple(p) != FRAMES[k][i]]

    def make_chat(name):
        return Chat(profile=name, candidate=pilot)

    old = json.loads((public.WEIGHTS/"whole_chat.json").read_bytes())["profiles"]["reuse"]["rounds"][0]
    check = whole_chat.exercise("reuse", factory=make_chat)
    same = {k: old[k] == check[k] for k in ("codes", "changed_capacity", "reset_failures", "local_toggle", "trace")}
    return dict(candidate=candidate, setup_seconds=round(setup, 4), backend=backend,
                warmup_correct=public.extract(warm) == 2500, tasks=by_task, overall=public.summary(all_rows),
                conversations=paired(trials), turns=trials, incorrect_events=mismatches,
                lists=lists, retention=same, scripts=check["codes"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    torch.set_num_threads(1)
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        report = measure(args.candidate)
    for key in ("overall", "conversations", "retention"):
        print(key, report[key])
    with args.out.open("x", encoding="utf8", newline="\n") as out:
        json.dump(report, out, sort_keys=True)
        out.write("\n")
