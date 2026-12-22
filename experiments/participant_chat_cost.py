"""ADR 0093. Differential replay of the real participant profile after reset."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from unittest.mock import patch

import torch

from dialogue import Chat
from direction_checks import matched
from gap_trial import contents, entries, pending
import participant_checks
import participant_native
import participant_parity
from participant_reader import ROOT
from qualifier_checks import family
import role_chat
import whole_chat


def check(ok, message):
    if not ok:
        raise ValueError(message)


def stats(samples):
    return dict(n=len(samples), total_ms=round(sum(samples)/1e6, 4),
                median_ms=round(median(samples)/1e6, 4),
                p95_ms=round(sorted(samples)[ceil(.95*len(samples))-1]/1e6, 4))


class Observed(Chat):
    """Time Chat.reply alone. Include explanations, pending state and session facts in parity."""

    def reply(self, text):
        start = perf_counter_ns()
        reply = super().reply(text)
        elapsed = perf_counter_ns()-start
        if self.group:
            self.times[self.group].append(elapsed)
            memory = self.concepts.instances
            row = (self.group, text, reply, self.basis, self._memory(), contents(self),
                   memory.last, memory.pending_word, entries(self), pending(self))
            self.trace.update((repr(row)+"\n").encode())
        return reply

    def fresh(self, *_):
        super().reply("reset")
        check(whole_chat.cleared(self) and not entries(self) and not pending(self)
              and not self.concepts.instances.pending_word, "Dirty reset")
        check(self.participant_binding.load().native is self.engine, "Lost panel on reset")
        return self


def exercise(mode):
    start = perf_counter_ns()
    chat = Observed(participants=True)
    panel = chat.participant_binding.load()
    check(isinstance(panel.native, participant_native.Native), "Qualify the participant build first")
    if mode == "full":
        panel.native = None
    elif mode == "cached":
        panel.native = participant_parity.Cached(panel.models)
    chat.engine = panel.native
    chat.group, chat.times, chat.trace = "", defaultdict(list), sha256()
    chat.fresh()
    warm = "Rita's rilona holds at most 27 marbles. Backstage Alan whispered the figure and Molly overheard it."
    check("Molly" in chat.reply(warm), "Missing positive control")
    setup = (perf_counter_ns()-start)/1e6
    before = panel.native.calls if panel.native else 0
    complete = {}
    for group in ("direction", "participant", "alignment", "linked"):
        chat.group = group
        cases = json.loads((ROOT / f"{group}_cases.json").read_bytes())
        passes = 0
        for key, rows in cases.items():
            after = key in ("b", "d")
            for case in rows:
                if group == "linked":
                    (facts, _), targets, _, _ = family(case, keep_unreadable=True)
                    for claim in (*facts, *targets.values()):
                        chat.fresh().reply(claim.text)
                    continue
                if group == "direction":
                    case = dict(matched(case, after), sender_verb="said", listener_verb="heard")
                for pair in participant_checks.reversals(case, after):
                    results = [participant_checks.live(chat.fresh, case, claim, other.speaker, known)["complete"]
                               for claim, other in (pair, pair[::-1]) for known in (False, True)]
                    passes += all(results)
        if group != "linked":
            complete[group] = passes
        check(len(chat.times[group]) == (240 if group == "linked" else 768), "Incomplete replay")
    timings = {g: stats(t) for g, t in chat.times.items()}
    timings["overall"] = stats([dt for values in chat.times.values() for dt in values])
    # Each registered report is followed immediately by three separate questions.
    groups = ("direction", "participant", "alignment")
    timings["reports"] = stats([dt for g in groups for dt in chat.times[g][::4]])
    timings["questions"] = stats([dt for g in groups for i, dt in enumerate(chat.times[g]) if i % 4])
    check(not panel.native or panel.native.calls - before > panel.native.fallbacks,
          "No effective native/cached calls after reset")

    chat.group = "scripts"
    scripts = whole_chat.exercise("participants", factory=chat.fresh)
    parity = {key: value for key, value in scripts.items() if key not in ("script_ns", "repeat_ns")}
    check(len(parity["codes"]) == 16 and not parity["reset_failures"], "Lost retained scripts")
    return dict(setup_with_warmup_ms=round(setup, 3), timings=timings,
                calls=panel.native.calls-before if panel.native else None,
                fallback_total=panel.native.fallbacks if panel.native else None,
                complete_pairs=complete, transcript_sha256=chat.trace.hexdigest(), scripts=parity)


def compare(reverse=False):
    # Covers file pins even for the content outside the panel's single-quantity domain.
    check(sum(1 for _ in participant_parity.opened()) == 527, "Changed eligible set")
    results = {}
    order = ("rust", "cached", "full") if reverse else ("full", "cached", "rust")
    for mode in order:
        row = results[mode] = exercise(mode)
        print(mode, row["timings"]["overall"], row["complete_pairs"], flush=True)
        for key in ("transcript_sha256", "scripts", "complete_pairs"):
            check(row[key] == results[order[0]][key], f"Changed {mode} {key}")
    check(results["rust"]["calls"] == results["cached"]["calls"], "Different panel coverage")
    plain = role_chat.measure(False)
    previous = json.loads((ROOT/"expression_default.json").read_bytes())
    outputs = {k: v["outputs_sha256"] for k, v in plain["tasks"].items()}
    check(outputs == {k: v["outputs_sha256"] for k, v in previous["tasks"].items()}
          and all(plain["retention"].values()), "Default chat changed")
    return dict(order=order, participants=results, public_hashes=outputs, default=plain["overall"],
                default_retained=plain["retention"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--reverse", action="store_true")
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    torch.set_num_threads(1)
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("network")):
        result = compare(args.reverse)
    with args.out.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
