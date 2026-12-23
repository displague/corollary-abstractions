"""Read two judgments and use an external vocabulary to interpret them."""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from random import Random

from experiments.owner_choice import learn
from . import observer, observer_model as model, observer_vote as vote, verbs_fit as fit


CACHE = learn.ROOT/"data_real"/"verb-cache"/"scores.dat"
CACHE_PIN = "8e617e7418f8cdbe32e874a96af90bedfa04ccfb8fd64fa5a84c8b0ac3ecc702"
PIN = "e92e29d9ab17feaf58f11b00ec0b061076e6ce3efc2faf7a65beb149e53ac248"
SINGLES = tuple(f"words-{s}" for s in learn.SEEDS)
COLUMNS = ("minilm", "trigrams", "domains", "identity")
VARIANTS = (*COLUMNS, "absent", "shuffled", "other", "sparse", *SINGLES, "layered")


@dataclass(frozen=True)
class Frame:
    act: str | None
    owner: int | None
    box: int | None
    mine: int | None
    theirs: int | None

    def resolve(self, tokens, role):
        pos = getattr(self, role)
        if pos and tokens[pos-1].isalpha():
            return tokens[pos-1].casefold()


def load(directory=fit.DIRECTORY):
    rows = list(fit.examples())
    return model.load_files(directory, "verbs_fit.json", PIN, rows, fit.vocabulary(rows),
                            set(SINGLES), fit.ROLES, fit.ACTS)


def readers(directory=fit.DIRECTORY):
    models = model.qualify_files(load(directory))
    earlier, panel = vote.qualify_panels(models, fit.ARM, acts=fit.ACTS, reading=Frame)["words"]
    singles = {k: model.Panel([models[k]], acts=fit.ACTS, reading=Frame) for k in SINGLES}
    return earlier, panel, singles


class Dictionary:
    def __init__(self, path=CACHE):
        ledger = (model.fit.ROOT/"verbs_cache.json").read_text(encoding="utf8")
        if sha256(ledger.encode()).hexdigest() != CACHE_PIN:
            raise ValueError("Changed external vocabulary receipt")
        meta = json.loads(ledger)
        raw = Path(path).read_bytes()
        if len(raw) != meta["bytes"] or sha256(raw).hexdigest() != meta["sha256"]:
            raise ValueError("Changed vocabulary table")
        self.rows = {w: tuple(values) for w, *values in json.loads(raw)}
        if len(self.rows) != meta["words"]:
            raise ValueError("Repeated external vocabulary entry")
        shuffled = list(self.rows)
        Random(917).shuffle(shuffled)
        self.permutation = dict(zip(self.rows, shuffled, strict=True))

    def score(self, word, method):
        if method == "absent" or word not in self.rows:
            return None
        if method == "shuffled":
            return self.rows[self.permutation[word]][0]
        return self.rows[word][COLUMNS.index(method)]


class Candidate(observer.Candidate):
    """A frame proposes a revision. Only a resolved, endorsed change can replace a fact."""
    def __init__(self, prior, reader, dictionary, method="minilm"):
        if method not in VARIANTS:
            raise ValueError("Unknown judgment variant")
        super().__init__(prior.panel, prior.sparse)
        self.reader, self.dictionary, self.method = reader, dictionary, method

    def reset(self):
        super().reset()
        self.frame = self.judgment = None

    def reply(self, text):
        self.frame = self.judgment = None
        tokens = learn.tokenize(text)
        value = observer.digits(tokens, text) if 0 < len(tokens) < learn.WIDTH else None
        if value is None:
            return super().reply(text)
        self.frame = f = self.reader(tokens)
        if (self.method == "layered" and f.act in ("now", "limit", "other")
                and f.mine == 0 and f.theirs == 0):
            return super().reply(text)
        self.last = self.heard = self.addresses = None
        self.selected = ()
        self.index += 1
        # Only the exploratory layer above allows an outside reading to
        # reach the earlier last-owner edit. Never delegate a split act.
        if f.act in (None, "other"):
            return self.advance(None)
        kind = f.act.removeprefix("review_")
        owner, box = (f.resolve(tokens, key) for key in ("owner", "box"))
        event = observer.Event(self.index, text, kind, "assert", value, owner, None, None, box,
                               self.content(tokens), ((self.index, text),))
        if not owner or not box or owner == box:
            return self.advance(None)
        if kind == f.act:
            if f.mine != 0 or f.theirs != 0:
                return self.advance(None)
            self.heard = event
            self.advance(event)
            name = "limit" if kind == "limit" else "current count"
            return f"I read {value} as the {name}.", f"I used your observation “{text}”"

        mine, theirs = (f.resolve(tokens, key) for key in ("mine", "theirs"))
        method = self.method if self.method in (*COLUMNS, "absent", "shuffled") else "minilm"
        scores = [self.dictionary.score(word, method) for word in (mine, theirs)]
        score = scores[int(self.method == "other")]
        if self.method == "sparse":
            score = {"edit": 1, "assert": 1, "unconfirmed": -1}.get(self.sparse.scores(tokens)[1])
        self.judgment = dict(mine=mine, theirs=theirs, scores=scores, used=score)
        matches = [s for s in self.lines[-6:] if s and s.supported
                   and (s.owner, s.box, s.kind) == (owner, box, kind)]
        if (len(matches) != 1 or not score or (self.method != "sparse" and
                (not mine or not theirs or len({f.owner, f.box, f.mine, f.theirs}) != 4))):
            self.advance(None)
            return "I can't tell which figure to use.", f"Your message was “{text}”"
        if score < 0:
            self.advance(None)
            return "I'll keep the earlier figure.", self.basis((matches[0], event))
        return self.replace_fact(event, matches)


class Factory:
    def __init__(self, *, prior=None, panel=None, singles=None, dictionary=None):
        self.prior = prior if prior is not None else vote.Factory()
        self.dictionary = dictionary if dictionary is not None else Dictionary()
        if panel is None:
            try:
                _, panel, singles = readers()
            except (AttributeError, OSError, ValueError, vote.c.ArgumentError):
                models = load()
                panel = model.Panel(list(models.values()), acts=fit.ACTS, reading=Frame)
                singles = {k: model.Panel([m], acts=fit.ACTS, reading=Frame) for k, m in models.items()}
        self.panel, self.singles = panel, singles

    def __call__(self, method="minilm"):
        return Candidate(self.prior(), self.singles[method] if method in SINGLES else self.panel,
                         self.dictionary, method)
