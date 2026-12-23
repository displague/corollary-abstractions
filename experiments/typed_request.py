"""Offline typed proposal, composed only in the existing Chat fallback."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path

import boundary_counts as boundary
import count_source as source
from count_source import reader, classes
import expression_engine
import inventory_panel
import paired_arithmetic
from quantity_literals import LEXICON


ROOT = Path(__file__).resolve().parent/"results"
PIN = "6e147a51dac53fc4d51a23890bfc30080d9a9f312b0e92c145642d6861e32310"
INITIAL = ("words", "masked", "signed", "difference", "unbound", "single", "counts", "torch", "open")
ARMS = (*INITIAL, "open_masked", "open_difference", "open_quorum", "scope", "scope_quorum",
        "scope_masked", "scope_difference", "scope_torch")


def models(folder=ROOT/"typed-request"):
    raw = (ROOT/"typed_fit.json").read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != PIN:
        raise ValueError("Wrong training receipt")
    receipts = json.loads(raw)["weights"]
    roster = {f"typed-{seed}" for seed in reader.SEEDS}
    if set(receipts) != roster or {p.name for p in folder.iterdir()} != {k+".pt" for k in roster}:
        raise ValueError("Wrong request panel")
    result = []
    for seed in reader.SEEDS:
        key = f"typed-{seed}"
        file = folder/(key+".pt")
        if file.is_symlink() or not file.is_file() or file.stat().st_nlink != 1:
            raise ValueError("Expected a regular checkpoint")
        data, record = file.read_bytes(), receipts[key]
        if len(data) != record["bytes"] or sha256(data).hexdigest() != record["sha256"]:
            raise ValueError("Changed request checkpoint")
        model = reader.load(file, seed, False)
        if sum(p.numel() for p in model.parameters()) != record["parameters"]:
            raise ValueError("Wrong number of parameters")
        result.append(model.requires_grad_(False))
    return tuple(result)


@dataclass(frozen=True)
class Strategy:
    arm: str
    decisions: object
    boundaries: object
    arithmetic: object
    old: source.Policy

    def __post_init__(self):
        if self.arm not in ARMS:
            raise ValueError("Unknown comparison")


def build(arm, fits, previous):
    if expression_engine.backend() != "rust":
        raise ValueError("Expected the qualified local library")

    def prepare(panel):
        if arm in ("torch", "scope_torch"):
            return lambda words: [source.vote(m, words) for m in panel]
        return inventory_panel.qualify(panel, expression_engine.BINARY)

    method = arm.split("_")[-1]
    mode = method if method in paired_arithmetic.MODES else "words"
    arithmetic = None if arm == "counts" else paired_arithmetic.build(mode, quorum=method == "quorum")
    originals = tuple(m.reference for m in previous.models)
    prior = source.Policy("selected", originals, previous.index) if arm == "scope_torch" else previous
    return Strategy(arm, prepare(fits), prepare(originals), arithmetic, prior)


def majority(votes):
    if len(votes) != 3 or sum(ok for ok, _ in votes) < 2:
        return None
    result = []
    for a, b, c in zip(*(t for _, t in votes), strict=True):
        if a == b or a == c:
            result.append(a)
        elif b == c:
            result.append(b)
        else:
            return None
    return result


def roles(words, decisions, start, *, check=True):
    tags = majority(decisions(words))
    if tags is None or len(tags) != len(words):
        return None
    people = []
    for role in (1, 2):
        addresses = [i for i, t in enumerate(tags) if t == role]
        if len(addresses) > 1:
            return None
        address = addresses[0] if addresses else None
        if address is not None and (not words[address].isalpha() or
                                    (start and (address < start) != (role == 1))):
            return None
        people.append(address)
    giver, asked = people
    if check and asked is not None and (giver is None or words[giver] != words[asked]):
        return None
    target = [i for i, t in enumerate(tags) if t == 3]
    if target and (target[0] < start or target != list(range(target[0], target[-1]+1))
                   or not all(words[i].isalpha() for i in target)):
        return None
    return dict(people=people, target=target)


def inventory(words, start, target, strategy):
    index = strategy.old.index
    tags = majority([(True, t) for _, t in strategy.boundaries(words)])
    if tags is None:
        return None
    # The older model supplies only the quantities and items. The new
    # request reader is solely responsible for the category and owners.
    tags = [0 if t == 3 else t for t in tags]
    for i in target:
        tags[i] = 3
    proposal = boundary.parse(words, [(True, tags)]*3, start)
    if not proposal:
        return None
    category, groups = proposal
    query = boundary.project(category, "suffix", index)
    items = [(n, boundary.project(item, "suffix", index)) for n, item in groups]
    counted = classes.count((query, items), index)
    if counted is None:
        return None
    parts = [(n, term, lookup, path) for (_, term), (n, lookup, path)
             in zip(groups, counted.parts, strict=True)]
    return category, parts, counted


def joined(previous, raw):
    """No carry into a request containing a new explicit numeric observation."""
    if previous and not any(w.isdigit() or w in LEXICON or (reader.number(w) is not None and w not in source.ARTICLES)
                            for w in reader.tokens(raw)):
        return previous+" "+raw, len(reader.tokens(previous))
    return raw, 0


class Attempt(source.Attempt):
    def request(self, words, start, text):
        policy = self.policy
        return roles(words, policy.decisions, start, check=policy.arm != "unbound")

    def reply(self, raw):
        previous = self.previous if self.policy.arm != "single" else None
        text, start = joined(previous, raw)
        answer = self.propose(raw, text, start)
        if answer is None:
            self.unanswered = raw
        return answer

    def propose(self, raw, text, start):
        if not text.isascii() or len(text) > 600:
            return None
        words = reader.tokens(text)
        if len(words) > reader.WIDTH or sum(reader.number(w) is not None for w in words) < 2:
            return None
        policy = self.policy
        if policy.arm.startswith("open"):
            result = source.resolve(raw, policy.old)
            using_previous = result is None and bool(start)
            if result is None and start:
                result = source.resolve(text, policy.old, start)
            if result is not None:
                origin = self.previous if using_previous else raw
                self.trace = dict(source=origin, prior=using_previous, kind="count", total=result.total,
                                  parts=[(n, term, term, path) for n, term, path in result.parts],
                                  target=result.category, query=result.category, people=[], roles=None)
                return str(result.total), f'I read “{origin}”. '+result.explain(policy.old.index)
            request = dict(people=[], target=[])
        else:
            request = self.request(words, start, text)
            if request is None:
                return None
        people = [words[i] if i is not None else None for i in request["people"]]
        origin = self.previous if start else raw
        trace = dict(source=origin, prior=bool(start), people=people, roles=request)
        explanation = f'I read “{origin}”'
        if people and people[0]:
            explanation += f' as a statement about “{people[0]}”'
        explanation += ". "
        if request["target"]:
            if policy.arm.startswith("scope"):
                counted = source.resolve(text, policy.old, start)
                if counted is None:
                    return None
                category = counted.category
                parts = [(n, term, term, path) for n, term, path in counted.parts]
            else:
                reading = inventory(words, start, request["target"], policy)
                if reading is None:
                    return None
                category, parts, counted = reading
            self.trace = dict(**trace, kind="count", target=category, parts=parts, total=counted.total,
                              query=counted.category)
            mapping = ", ".join(f"“{item}” as “{word}”" for _, item, word, _ in parts)
            explanation += f"I interpreted “{category}” as “{counted.category}” and read {mapping}. "
            return str(counted.total), explanation+counted.explain(policy.old.index)
        proposal = policy.arithmetic(text) if policy.arithmetic else None
        if proposal is None:
            return None
        self.trace = dict(**trace, kind="program", op=proposal.op, slots=proposal.slots, total=proposal.value)
        return str(proposal.value), explanation+proposal.basis


class Trial(source.Trial):
    def __init__(self, policy):
        source.Chat.__init__(self, candidate=Attempt(policy))


def factory(candidate=None):
    return source.Chat() if candidate is None else Trial(candidate)
