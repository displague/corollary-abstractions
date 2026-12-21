"""Post-study guard replay. C/D are development, E is the next writer."""
from argparse import ArgumentParser
from collections import Counter
import json

from compare_revisions import (Conversation, FrozenConversation, RESULTS, SAMPLES,
                               cases, chat, load_weights, natural_model, torch)

NEW = (
    ("What happens to force if mass triples and acceleration doubles?", "force",
     {"mass": 3, "acceleration": 2}, 6, {"mass": 2, "acceleration": 3}),
    ("What happens to triangle area if base doubles and height triples?", "triangle area",
     {"base": 2, "height": 3}, 6, {"base": 3, "height": 2}),
)
REPORT = RESULTS / "revision_scope.json"


def sample():
    items = json.loads((SAMPLES / "e.json").read_bytes())
    if [r[0] for r in items] != list(range(1, 17)) or len({r[1] for r in items}) != 16:
        raise ValueError("expected sixteen distinct follow-ups")
    for i, start in enumerate(NEW):
        group = items[i*8:i*8+8]
        expected = {name: 2 for name in (*start[2], "unclear", "other")}
        if Counter(r[2] for r in group) != expected:
            raise ValueError("unexpected author targets")
        for n, text, target in group:
            yield "e"+str(n), text, target, start


class Guard(Conversation):
    """Guard at f4bc075, before the E4 fix."""
    def _repeated_change(self, text, active):
        return None


def measure(show, current=False):
    torch.set_num_threads(1)
    rows = {}
    for seed, model in load_weights(RESULTS, natural_model.WEIGHTS.stem, natural_model.Binder, {}):
        for group, turns in (("development", cases()), ("fresh", sample())):
            readers = {"preview": FrozenConversation, "guard": Guard}
            if current:
                readers["current"] = Conversation
            counts = {k: Counter() for k in readers}
            for key, text, target, start in turns:
                row = rows.setdefault(key, dict(text=text, target=target))
                for label, cls in readers.items():
                    status, reply = chat(cls(model), text, target, start)
                    counts[label][status] += 1
                    row[label+seed] = [status, reply]
                if show and (group == "fresh" or row["guard"+seed] != row["preview"+seed]):
                    print(seed, key, target, row["preview"+seed][0], *row["guard"+seed])
                if current and row["current"+seed] != row["guard"+seed]:
                    print(seed, key, "development change", *row["current"+seed])
            print(group, seed, {k: dict(v) for k, v in counts.items()})
    return rows


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--show", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--current", action="store_true", help="also replay later development changes")
    args = parser.parse_args()
    rows = measure(args.show, args.current)
    if args.write:
        REPORT.write_text(json.dumps(rows, indent=2)+"\n", encoding="utf8")
    if args.check and json.loads(REPORT.read_bytes()) != rows:
        raise ValueError("different scope predictions")
