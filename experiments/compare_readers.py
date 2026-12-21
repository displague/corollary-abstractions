"""Exercise the replacement policy on live, offline D/E rate conversations."""

from collections import Counter
import json
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from dialogue import Chat
from external_rates import Book, Reading
from reader_registry import Evidence, Limits
from source_chat import Session, rate_registry
from source_trial import CASES, DIRECTORY, check_answer, desired


def evaluate(binding, groups):
    reader = binding.load()
    if reader is None:
        raise RuntimeError(f"Missing {binding.name} checkpoints")
    parameters = sum(p.numel() for m in reader.models for p in m.parameters())
    book = Book.load(DIRECTORY.parents[2] / "examples" / "rates.json")
    chat = Chat(book=book)
    chat.source = Session(book, binding)
    outcomes = {}
    timings = []
    for repeat in range(21):
        for j, (text, expected) in enumerate((
                ("How many eggs for 64 cookies?", Reading(0, "item", 64)),
                ("What if I only have six eggs?", Reading(0, "resource", 6)),
                ("And for 9?", Reading(0, "resource", 9)))):
            start = perf_counter()
            reply = chat.reply(text)
            if repeat:
                timings.append((perf_counter() - start) * 1000)
            if chat.source.last:
                check_answer(book, chat.source.last, reply)
            if not repeat:
                outcomes[f"cookies/{j}"] = "retained" if chat.source.last == expected else "lost"
        chat.reply("reset")
        chat.source = Session(book, binding)
    for name, group in groups.items():
        book = Book.parse({"source": group["source"], "rates": group["rates"]})
        for i, case in enumerate(group["cases"]):
            chat = Chat(book=book)
            chat.source = Session(book, binding)
            good = True
            for j, turn in enumerate(case["turns"]):
                expected = desired(turn)
                reply = chat.reply(turn["text"])
                result = chat.source.last
                if result:
                    check_answer(book, result, reply)
                good &= expected == result
                if expected is None:
                    status = "false" if result else "safe"
                else:
                    status = "correct" if expected == result else "wrong" if result else "miss"
                outcomes[f"{name}/{i}/{j}"] = status
            if len(case["turns"]) > 1:
                outcomes[f"{name}/{i}"] = "complete" if good else "partial"
    return Evidence("rates", 1, binding.name, parameters,
                    quantiles(timings, n=20, method="inclusive")[-1], outcomes)


def main():
    torch.set_num_threads(1)
    registry = rate_registry(DIRECTORY.parent)
    groups = json.loads(CASES.with_name("source_more.json").read_bytes())
    with patch("socket.socket.connect", side_effect=AssertionError("Unexpected network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")):
        evidence = [evaluate(registry.bind("rates", 1, name=name), groups)
                    for name in ("ordered", "support")]
        for e in evidence:
            print(e.name, e.parameters, round(e.p95_ms, 2), "ms p95", dict(Counter(e.cases.values())))
        print(registry.replace("rates", *evidence, Limits(50_000, 20)))
        print("active", registry.active("rates"))


if __name__ == "__main__":
    main()
