"""Matched positions in opened BC questions for ADR 0060. No live text normalization."""

import argparse
from collections import Counter
from dataclasses import replace
import json

import torch

from fallback_trial import (CASES, OUTPUT as SOURCE, ROOT, Probe, digest_lf, factory, models,
                            offline, persist, request, scenario)
from owner_reader import encode
from person_chat import accepted, answer, step

OUTPUT = ROOT/"class_question_probe.json"


def variants(question):
    words = question.text.split()
    if words.count("generally") != 1:
        raise ValueError("Unexpected probe input")
    words.remove("generally")
    plain = " ".join(words)
    return dict(original=question, plain=replace(question, text=plain),
                initial=replace(question, text="Generally, "+plain[0].lower()+plain[1:]))


def run(groups, source):
    if digest_lf(CASES) != source["cases_sha256_lf"]:
        raise ValueError("Changed BC reference")
    with models() as (hashes, prior, pointer, _):
        if hashes != source["hashes"]:
            raise ValueError("Changed checkpoint")
        make = factory(prior, Probe(pointer.vocab, prior["owners"], pointer))
        rows = {}
        for setup in (False, True):
            for i, c in enumerate(groups["bc"]):
                facts, _, _, questions, _ = scenario(c, i, False)
                for name, question in variants(questions[-1]).items():
                    key = ("saved" if setup else "empty")+"-"+name
                    group = rows.setdefault(key, dict(counts=Counter(), inputs={}, cases=[]))
                    chat = make()
                    saves = [accepted(step(chat, f.text, f), f) for f in facts] if setup else []
                    t = request(question.text)
                    encoded = tuple(map(tuple, encode(t, pointer.vocab)))
                    number = group["inputs"].setdefault(encoded, len(group["inputs"])+1)
                    row = step(chat, question.text, question)
                    effect = any(row[k] for k in ("write", "lex", "dispute", "pending"))
                    code = answer(row, question, None)
                    count = group["counts"]
                    count["exact"] += code == "unknown" and not effect
                    count["wrong_object"] += bool(row["decision"] and
                                                  row["decision"]["claim"]["name"] != question.name)
                    count["effects"] += effect
                    count["full_setup"] += sum(saves) == 3
                    group["cases"].append(dict(input=number, setup=saves, query=question.text,
                                               code=code, step=row))
        for name, group in rows.items():
            group["distinct"] = len(group.pop("inputs"))
            print(name, group["distinct"], group["counts"])
        return dict(results=rows, source_sha256_lf=digest_lf(SOURCE))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(json.loads(CASES.read_bytes()), json.loads(SOURCE.read_bytes())), OUTPUT, args.write)


if __name__ == "__main__":
    main()
