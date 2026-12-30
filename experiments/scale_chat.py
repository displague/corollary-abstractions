"""Chat with Corollary. Type 'help' for examples."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
import re
import sys

from scale_reader import Clarify, Reading, VERBS, WORDS, tokenize
from scale_laws import ALIASES, Law, laws

HERE = Path(__file__).resolve().parent
CHECKPOINT = HERE / "results" / "scale_reader_v2.pt"

HELP = """Try one of these questions
  If mass doubles and volume triples, what happens to density?
  What if I halve the volume instead?
  Does that transfer to speed?
  If time doubles, what happens to kinetic energy?
  Why?
  Call the radius reach
  What happens to the area of a circle if I triple reach?
Use double, halve, triple or quadruple. Each new question replaces the changes.
Type 'laws' for names, 'reset' to clear this session, or 'quit' to leave."""


@dataclass(frozen=True)
class Step:
    law: Law
    changes: dict[str, Fraction]
    factor: Fraction


def calculate(reading: Reading, library: dict[str, Law]) -> list[Step]:
    """Use each supplied assumption or decline. No inversion or implicit fitting."""
    if reading.output not in library:
        raise Clarify("Which result do you want? Type 'laws' for the choices.")
    steps = []
    used = set()

    def visit(name: str, ancestors: tuple[str, ...]) -> Fraction:
        if name in ancestors:
            raise Clarify("The formulas form a cycle.")
        law = library[name]
        changes = {}
        for key in law.inputs:
            if key in reading.changes:
                changes[key] = reading.changes[key]
                used.add(key)
            elif key in reading.fixed:
                used.add(key)
            elif key in library:
                before = len(steps)
                factor = visit(key, ancestors + (name,))
                if len(steps) != before:
                    changes[key] = factor
        if not changes:
            return Fraction(1)
        factor = law.factor(changes)
        steps.append(Step(law, changes, factor))
        return factor

    visit(reading.output, ())
    unused = (reading.changes.keys() | set(reading.fixed)) - used
    if unused:
        raise Clarify(f"I can't use {', '.join(sorted(unused))} to derive {reading.output} "
                      "with these formulas. Check 'laws'.")
    if not steps:
        raise Clarify("Which input should change?")
    return steps


def multiplier(factor):
    if factor < 1 and factor != Fraction(1, 2):
        return f"falls to {factor} of its original value"
    return {1: "stays the same", 2: "doubles", 3: "triples", 4: "quadruples",
            Fraction(1, 2): "halves"}.get(factor, f"becomes {factor} times its original value")


def describe(steps: list[Step]) -> str:
    parts = []
    for step in steps:
        changed = ", ".join(f"{key} × {value}" for key, value in step.changes.items())
        fixed = [key for key in step.law.inputs if key not in step.changes]
        clause = f"With {changed}"
        if fixed:
            clause += f" and {', '.join(fixed)} fixed"
        parts.append(f"{clause}, {step.law.output} {multiplier(step.factor)}.")
    if len(steps) > 1 and steps[-1].law.output == "kinetic energy" and "speed" in steps[-1].changes:
        parts.insert(0, "I assume uniform speed on each trip so I can use average speed.")
    return "\n".join(parts)


def explain(steps: list[Step]) -> str:
    lines = []
    for step in steps:
        terms = []
        for name, f in step.changes.items():
            power = step.law.powers[name]
            terms.append(f"({f})^{power}" if power != 1 else str(f))
        conditions = "\n".join(f"  - {item}" for item in step.law.conditions)
        lines.append(f"{step.law.formula}  [{step.law.statement_id}]\n"
                     f"  {' × '.join(terms)} = {step.factor} for the output multiplier.\n"
                     f"  This assumes\n{conditions}")
    return "\n".join(lines)


def transfer(step: Step, target: Law) -> tuple[Step, str]:
    """Compare a scaling rule under a unique alignment of the changed roles."""
    if step.law.typed != target.typed:
        raise Clarify(f"{step.law.output.capitalize()} and {target.output} have different "
                      f"typed formulas ({step.law.formula} vs {target.formula}). "
                      "Ask a fresh question with the new inputs.")
    changes, mapping = {}, []
    for key, value in step.changes.items():
        power = step.law.powers[key]
        matches = [name for name, degree in target.powers.items()
                   if degree == power and target.classes[name] == step.law.classes[key]]
        if len(matches) != 1:
            raise Clarify(f"Several inputs of {target.output} have the same power. "
                          "Please name the one you want to change.")
        changes[matches[0]] = value
        mapping.append(f"{key} to {matches[0]}")
    factor = target.factor(changes)
    if factor != step.factor:
        raise Clarify("The target formula gives a different multiplier.")
    return Step(target, changes, factor), " and ".join(mapping)


class Session:
    def __init__(self, model):
        self.model = model
        self.library = {law.output: law for law in laws()}
        names = set(self.library).union(*(law.inputs for law in self.library.values()))
        self.lexicon = {**ALIASES, **{name: name for name in names}}
        self.steps = []
        self.pending = None

    def read(self, text: str, control=None, *, strict=False) -> tuple[Reading, bool]:
        """Return a checked reading and whether confirmation is required."""
        from scale_network import offer, propose
        try:
            turn = tokenize(text, self.lexicon)
            reading = propose(self.model, turn, control)
            if reading.output is None and self.steps:
                reading = Reading(self.steps[-1].law.output, reading.changes, reading.fixed)
            calculate(reading, self.library)
            return reading, False
        except Clarify as original:
            if strict:
                raise
            try:
                turn = tokenize(text, self.lexicon, tentative=True)
                names = set(turn.names.values())
                choices = [law for law in self.library.values() if law.output in names
                           and names - {law.output} <= set(law.inputs)]
                if len(choices) == 1:
                    reading = offer(self.model, turn, choices[0].output, control)
                    return reading, True
            except Clarify:
                pass
            raise original

    def reply(self, text: str) -> str:
        text = " ".join(text.lower().strip(" .?!").split())
        pending, self.pending = self.pending, None
        if text in {"yes", "no"}:
            if pending is None:
                return "There is no pending question."
            if text == "no":
                return "Discarded. Please restate the changes."
            self.steps = calculate(pending, self.library)
            return describe(self.steps)
        if text == "help":
            return HELP
        if text == "laws":
            return "\n".join(f"{key} from {', '.join(law.inputs)}"
                             for key, law in self.library.items())
        if text == "reset":
            self.__init__(self.model)
            return "Cleared the previous question and custom names."
        if text in {"why", "explain", "show your work"}:
            return explain(self.steps) if self.steps else "Ask a scaling question first."
        if match := re.fullmatch(r"call (?:the )?(.+) ([a-z]{2,32})", text):
            name, alias = match.groups()
            if (name not in self.lexicon or alias in WORDS or alias in VERBS
                    or alias in {"call", "why", "help", "reset", "laws", "quit", "exit", "explain",
                                 "yes", "no", "or", "either", "unless", "unknown", "unspecified",
                                 "twice", "half", "twofold", "percent"}
                    or any(alias in phrase.split() for phrase in self.lexicon)):
                return "Use a known quantity and a fresh one-word name."
            self.lexicon[alias] = self.lexicon[name]
            return f"I'll read '{alias}' as {self.lexicon[name]} in this session."
        try:
            if match := re.fullmatch(
                r"(?:does (?:that|this) (?:transfer|apply) to|what about|how about) (.+)", text
            ):
                name = self.lexicon.get(match[1])
                if not self.steps or name not in self.library:
                    raise Clarify("Ask a scaling question first, then name another output.")
                if len(self.steps) != 1:
                    raise Clarify("Only single-law comparisons are supported.")
                result, mapping = transfer(self.steps[-1], self.library[name])
                self.steps = [result]
                return f"The same scaling applies if we map {mapping}.\n" + describe(self.steps)
            reading, confirm = self.read(text)
            if confirm:
                self.pending = reading
                changes = ", ".join(f"{k} × {v}" for k, v in reading.changes.items())
                return (f"I could only read part of that. Calculate {reading.output} with "
                        f"{changes} and all other inputs fixed? (yes/no)")
            self.steps = calculate(reading, self.library)
            return describe(self.steps)
        except Clarify as exc:
            return str(exc)


def load_model(path: Path):
    import torch
    from scale_network import Reader
    model = Reader()
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    return model.eval()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, help="load a legacy reader checkpoint")
    parser.add_argument("--legacy", action="store_true", help="use the original 14,405-parameter reader")
    parser.add_argument("--compare", action="store_true", help="show the rule and tiny readings")
    parser.add_argument("--assist", action="store_true", help="try a local model on unread questions")
    parser.add_argument("--local", action="store_true", help="allow open conversation via a local model")
    parser.add_argument("--facts", type=Path, help="load a local JSON source of constant rates")
    parser.add_argument("--concepts", action="store_true",
                        help="teach container names and rules about their contents offline")
    parser.add_argument("--lessons", action="store_true",
                        help="try offline speaker reports and word meanings (experimental, includes --concepts)")
    parser.add_argument("--participants", action="store_true",
                        help="try identifying speakers and listeners offline (experimental, includes --lessons)")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("questions", nargs="*")
    args = parser.parse_args()
    legacy = args.legacy or args.checkpoint is not None
    if args.participants and (legacy or args.assist or args.local):
        parser.error("--participants cannot be combined with --legacy, --checkpoint, --assist or --local")
    if args.lessons and legacy:
        parser.error("--lessons requires the conversational reader")
    if legacy and (args.facts or args.concepts):
        parser.error("--facts and --concepts require the conversational reader")
    if legacy and (args.compare or args.assist or args.local):
        parser.error("--compare, --assist and --local require the conversational reader")
    if legacy:
        import torch
        torch.set_num_threads(2)
    if not legacy:
        from dialogue import Chat
        book = None
        if args.facts:
            from external_rates import Book
            try:
                book = Book.load(args.facts)
            except (OSError, ValueError, RecursionError) as exc:
                parser.error(f"Cannot load rates: {exc}")
        try:
            session = Chat(compare=args.compare, assist=args.assist, local=args.local, book=book,
                           concepts=args.concepts, lessons=args.lessons, participants=args.participants)
        except ValueError as exc:
            parser.error(str(exc))
        if args.lessons or args.participants:
            import torch
            torch.set_num_threads(1)
        if args.participants and (args.questions or args.demo):
            from dialogue import PARTICIPANT_WARNING
            print(PARTICIPANT_WARNING, file=sys.stderr)
    elif not (args.checkpoint or CHECKPOINT).is_file():
        if args.checkpoint and args.checkpoint != CHECKPOINT:
            parser.error("checkpoint not found")
        from train_scale import fit, training_data
        print("Training the small reader locally for the first session...", flush=True)
        model = fit(11, training_data(), "cuda" if torch.cuda.is_available() else "cpu")
        CHECKPOINT.parent.mkdir(parents=True, exist_ok=True)
        torch.save(model.state_dict(), CHECKPOINT)
        session = Session(model)
    else:
        session = Session(load_model(args.checkpoint or CHECKPOINT))
    questions = args.questions if not args.demo else [
        "If mass doubles and volume triples, what happens to density?",
        "Does that transfer to molarity?", "Why?", "Does that transfer to speed?",
        "What happens to kinetic energy if I double distance and triple time?",
        "Why?", "Call the radius reach",
        "If I triple reach, what happens to the area of a circle?",
        "What about sphere volume?",
    ]
    if args.demo and not legacy:
        questions = [
            "I'm a distance runner that can run 20 miles per day.",
            "I've been running for 3 days, how far have I travelled?",
            "I ran twice as far and took 50% more time. How did my average speed change?",
            "Would that also work for density?",
            "What about my distance?",
            "Why?",
            "What would twice my distance be?",
            "If time doubles, what happens to speed?",
            "Actually, make the time 25% longer.", "How did you get that?",
            "Would that also work for density?", "And if I also triple the volume?",
            "If a sphere's radius grows by half, how much bigger is its volume?",
            "For the new sphere I wrote down 'double the radius'. Sorry, I meant 'quadruple it'. "
            "How does the new volume compare to the original?",
        ]
    if questions:
        for line in questions:
            print(f"> {line}\n{session.reply(line)}")
        return
    print(session.reply("help") if legacy else session.welcome())
    if args.assist:
        print("Unread questions and the last accepted plan may go to a local model for confirmation.")
    while True:
        try:
            text = input("> ")
        except (EOFError, KeyboardInterrupt):
            break
        if text.strip().lower() in {"quit", "exit"}:
            break
        print(session.reply(text))


if __name__ == "__main__":
    main()
