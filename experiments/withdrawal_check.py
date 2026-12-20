"""One follow-up per fresh conversation, including unanswered and ambiguous turns."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
START = (
    ("What happens to kinetic energy if mass triples and speed doubles?",
     "kinetic energy", {"mass": 3, "speed": 2}, {"mass": 4, "speed": 3}),
    ("If mass triples and volume quadruples, what happens to density?",
     "density", {"mass": 3, "volume": 4}, {"mass": Fraction(1, 4), "volume": 3}),
)


def judge(session, item):
    number, followup, withdrawn = item
    question, output, before, ratios = START[number > 6]
    session.reply(question)
    if not session.last or session.last.output != output or session.last.changes != before:
        raise ValueError(f"no accepted starting point for {number}")
    expected = {k: v for k, v in before.items() if k != withdrawn}
    last = session.last
    episode = getattr(session, "episode", None)
    history = episode.history if episode else ()
    reply = session.reply(followup)
    accepted = session.last is not last or (episode and episode.history != history)
    if accepted:
        result = ("right" if withdrawn and session.last.output == output
                  and session.last.changes == expected and session.steps[-1].factor == ratios[withdrawn]
                  else "wrong")
    elif session.pending or session.options:
        offers = [session.pending] if session.pending else session.options.values()
        result = ("right_offer" if withdrawn and all(p.output == output and p.changes == expected
                                                   for p in offers) else "wrong_offer")
    elif not withdrawn:
        result = "asked" if getattr(session, "awaiting_withdrawal", False) and "?" in reply else "declined"
    else:
        result = "miss"
    return number, result, reply


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=HERE.parent, help="reader checkout")
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--sample", choices=("first", "second"), default="first")
    args = parser.parse_args()
    source = args.source.resolve() / "experiments"
    sys.path.insert(0, str(source))
    import torch
    import natural_model as model
    from natural_chat import Conversation
    from visibility_audit import load_weights

    torch.set_num_threads(1)
    name = "withdrawals.json" if args.sample == "first" else "withdrawals_second.json"
    inputs = (HERE / name).read_bytes().replace(b"\r\n", b"\n")
    items = json.loads(inputs)
    if [item[0] for item in items] != list(range(1, 13)) or len({r[1] for r in items}) != 12:
        raise ValueError("expected twelve different turns in order")
    for i, group in enumerate((items[:6], items[6:])):
        expected = {name: 2 for name in START[i][2]}
        if Counter(row[2] for row in group) != {**expected, None: 2}:
            raise ValueError("unbalanced sample")
    print("utterances", sha256(inputs).hexdigest())
    for seed, binder in load_weights(HERE / "results", model.WEIGHTS.stem, model.Binder, {}):
        results = [judge(Conversation(binder), item) for item in items]
        print(seed, dict(Counter(r for _, r, _ in results)))
        if args.show:
            for n, result, reply in results:
                print(n, result, reply)


if __name__ == "__main__":
    main()
