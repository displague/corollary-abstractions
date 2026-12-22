"""ADR 0090. Learn a requested item address independently of transfer extraction."""
from copy import copy
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from string import ascii_lowercase

import torch
from torch import nn

import transfer_roles
from transfer_ledger import Ledger, Result
from transfer_roles import WIDTH, tokens


SEEDS = (11, 23, 47)
IMPLICIT, REJECT = -1, -2
DIRECTORY = Path(transfer_roles.__file__).resolve().parent/"results/requested-units"
FORMAT = "requested-unit-v1"
BATCH, EPOCHS = 64, 8

# Only the synthetic training renderer uses these fragments. @ is a person,
# # the requested item, % a distractor and & a second, conflicting item.
PAIRS = (
    ("How did @'s # count change", "How did @'s total count change"),
    ("What is @'s # balance", "What is @'s current balance"),
    ("How many # did @ get", "How many more did @ get"),
    ("What was the # change for @", "What was the overall change for @"),
    ("What's @'s net # count", "What's @'s net item count"),
    ("How many # has @ lost", "How many more has @ lost"),
    ("Give @'s change in #", "Give @'s change in total"),
    ("And @'s # total", "And @'s final total"),
    ("How much did @ gain in #", "How much did @ gain in all"),
)
EXPLICIT = (
    "In # how did @ do", "How many # did @ gain or lose",
    "How did @ do in #", "How many # was @ up or down", "For @ what changed in #",
    "How did the number of # held by @ change", "What's the net change in # for @",
    "Tell me the difference in # for @", "How many more # does @ have now",
    "What was the change in @'s # stock", "How many fewer # does @ hold",
    "What's the change to @'s supply of #", "How many # has @ now",
    "What is the difference in @'s #", "And for # how much did @ gain",
    "How did @ come out for #", "Did @ end up with more or fewer #",
    "What about @ in #", "For # how did @ fare", "Where does @ stand on #",
    "What was @'s # gain", "Count @'s #", "Which way did @'s # total go",
    "How many # did @ receive", "What's @'s change measured in #",
    "Ignoring % how many # did @ lose", "How many # did @ gain besides the %",
    "For # instead of % what did @ gain", "What is @'s # total excluding %",
    "In terms of # how much did @ lose", "What's @'s change in # not %",
    "Give me @'s total for #", "How much did @ gain in # after the trades",
    "What's the change in the amount of # @ has", "What's @'s balance of #",
    "How many # does that leave @ with", "How many # did @ spend",
)
INHERITED = (
    "What about @", "And @", "Now @", "And @'s", "What's the net change for @",
    "How many did @ gain or lose", "How much did @ lose", "And @'s net gain",
    "How much is @ up", "How about @", "What does that mean for @",
    "And what about @", "What was the difference for @", "Did @ gain or lose",
    "Can you do the same for @", "What is @'s net gain", "What was @'s",
    "How did @ come out", "What's the change for @", "What was @'s net change",
    "What happened to @'s balance", "Give me the figure for @ too",
    "What does @ have left", "How much did @ end up with",
    "How many fewer did @ have in the end", "Repeat that for @",
    "For @ how much did that change", "What is @'s new total",
    "How did @ do after the exchange", "What was the final difference for @",
)
UNUSABLE = (
    "How many & and % did @ gain", "What's @'s total in & or %",
    "Did @ gain more & than %", "How did @ do with & and %",
    "How many more & than % does @ hold", "What about both & and % for @",
    "What about @'s & and %", "What's @'s balance in both & and %",
)
PREFIX = ("", "", "", "Please ", "Can you tell me ", "So ", "Now ",
          "Afterwards ", "At the end ", "In the % round ", "After the % ")
SUFFIX = ("", "", "", " overall", " in total", " after both trades",
          " at the end", " after the exchange", " in the % round",
          " Show a loss with a minus sign", " Please give a signed number",
          " A negative number means a loss", " Count losses as negative")


def variants():
    for seed in SEEDS:
        for blind in (False, True):
            yield f"{'shape' if blind else 'words'}-{seed}", seed, blind


def grammar():
    # Build the vocabulary only from scaffolding, before inserting names or items.
    literals = (*EXPLICIT, *INHERITED, *UNUSABLE, *PREFIX, *SUFFIX,
                *(s for pair in PAIRS for s in pair))
    words = sorted({w.lower() for s in literals for w in tokens(s)})
    return {w: i for i, w in enumerate(words, 2)}


def generated():
    rng = Random(9001)

    def render(pattern, prefix, suffix):
        raw = prefix + pattern + suffix + "?"
        names = {k: "".join(rng.choices(ascii_lowercase, k=10)) for k in "@#%&"}
        names["@"] = names["@"].title()
        for key, value in names.items():
            raw = raw.replace(key, value)
        words = tokens(raw)
        label = words.index(names["#"]) if "#" in pattern else REJECT if "&" in pattern else IMPLICIT
        return raw, label

    rows = []
    for _ in range(384):
        pre, post = rng.choice(PREFIX), rng.choice(SUFFIX)
        for template in rng.choice(PAIRS):
            rows.append(render(template, pre, post))
    for templates, size in ((EXPLICIT, 1408), (INHERITED, 640), (UNUSABLE, 256)):
        for _ in range(size):
            rows.append(render(rng.choice(templates), rng.choice(PREFIX), rng.choice(SUFFIX)))
    rng.shuffle(rows)
    return rows


def fingerprint(rows):
    return sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def encode(rows, vocab, blind):
    ids, features = [], []
    for words in rows:
        n = len(words)
        if not 1 <= n <= WIDTH:
            raise ValueError("Unsupported unit request length")
        ids.append([1 if blind else vocab.get(w.lower(), 1) for w in words] + [0]*(WIDTH-n))
        features.append([(w[0].isupper(), w.isdigit(), i/n, (n-i)/WIDTH)
                         for i, w in enumerate(words)] + [(0,)*4]*(WIDTH-n))
    return torch.tensor(ids), torch.tensor(features, dtype=torch.float32)


class Reader(nn.Module):
    def __init__(self, vocab, seed, blind):
        super().__init__()
        self.vocab, self.seed, self.blind = vocab, seed, blind
        self.embed = nn.Embedding(len(vocab)+2, 12, padding_idx=0)
        self.local = nn.Conv1d(16, 24, 5, padding=2)
        self.context = nn.ModuleList(nn.Conv1d(24, 24, 5, dilation=d, padding=2*d) for d in (2, 4))
        self.dropout = nn.Dropout(.1)
        self.item = nn.Conv1d(24, 1, 1)
        self.other = nn.Linear(24, 2)

    def forward(self, ids, shape):
        pad = ids == 0
        if self.training:
            # Unknown context words should not look like a uniquely marked noun.
            missing = (torch.rand_like(shape[:, :, 0]) < .08) & ~pad
            ids = ids.masked_fill(missing, 1)
        x = torch.cat((self.embed(ids), shape), dim=-1)
        h = self.local(x.transpose(1, 2)).relu().masked_fill(pad[:, None], 0)
        for layer in self.context:
            h = (h+layer(self.dropout(h))).relu().masked_fill(pad[:, None], 0)
        item = self.item(h).squeeze(1).masked_fill(pad | (shape[:, :, 1] > 0), -1e9)
        return torch.cat((item, self.other(h.amax(-1))), dim=1)

    @torch.inference_mode()
    def predict(self, raw):
        if not isinstance(raw, str) or len(raw) > 600 or not raw.isascii():
            return REJECT
        words = tokens(raw)
        if not 1 <= len(words) <= WIDTH:
            return REJECT
        scores = self(*encode([words], self.vocab, self.blind))[0]
        if not torch.isfinite(scores).all() or (scores == scores.max()).sum() != 1:
            return REJECT
        index = int(scores.argmax())
        return index if index < WIDTH else (IMPLICIT, REJECT)[index-WIDTH]


def train(rows, seed, blind=False):
    examples = [tokens(q) for q, _ in rows]
    vocab = grammar()
    labels = []
    for words, (_, p) in zip(examples, rows, strict=True):
        if p in (IMPLICIT, REJECT):
            labels.append(WIDTH + (IMPLICIT, REJECT).index(p))
        elif 0 <= p < len(words) and words[p].lower() not in vocab:
            labels.append(p)
        else:
            raise ValueError("Training target must be an invented noun")
    x, shape = encode(examples, vocab, blind)
    y = torch.tensor(labels)
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        model = Reader(vocab, seed, blind)
        optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
        for _ in range(EPOCHS):
            for ix in torch.randperm(len(rows)).split(BATCH):
                loss = nn.functional.cross_entropy(model(x[ix], shape[ix]), y[ix])
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                optimizer.step()
    return model.eval()


def load(path, seed, blind):
    bundle = torch.load(path, map_location="cpu", weights_only=True)
    if (bundle["format"] != FORMAT or bundle["vocab"] != grammar()
            or type(bundle["seed"]) is not int or bundle["seed"] != seed or bundle["blind"] is not blind):
        raise ValueError("Unexpected requested-unit reader")
    with torch.random.fork_rng(devices=[]):
        model = Reader(bundle["vocab"], seed, blind)
        model.load_state_dict(bundle["weights"], strict=True)
    if not all(torch.isfinite(t).all() for t in model.parameters()):
        raise ValueError("Nonfinite requested-unit parameters")
    return model.eval()


def load_models(directory=DIRECTORY, manifest=None):
    if manifest is None:
        manifest = DIRECTORY.parent/"requested_units.json"
    metadata = json.loads(Path(manifest).read_bytes())
    if metadata["train_sha256"] != fingerprint(generated()):
        raise ValueError("Changed synthetic training questions")
    models = {}
    for key, seed, blind in variants():
        path = Path(directory)/f"{key}.pt"
        if sha256(path.read_bytes()).hexdigest() != metadata["weights"][key]["sha256"]:
            raise ValueError("Changed requested-unit checkpoint")
        models[key] = load(path, seed, blind)
    return models


def fit(directory, manifest):
    from collections import Counter
    from time import perf_counter

    if manifest.exists():
        raise FileExistsError(manifest)
    rows = generated()
    labels = Counter("explicit" if p >= 0 else "implicit" if p == IMPLICIT else "reject"
                     for _, p in rows)
    record = dict(format=FORMAT, train_sha256=fingerprint(rows), labels=dict(labels),
                  rows=len(rows), epochs=EPOCHS, batch=BATCH, weights={})
    directory.mkdir(exist_ok=False, parents=True)
    for key, seed, blind in variants():
        start = perf_counter()
        model = train(rows, seed, blind)
        dest = directory/f"{key}.pt"
        with dest.open("xb") as stream:
            torch.save(dict(format=FORMAT, seed=seed, blind=blind, vocab=model.vocab,
                            weights=model.state_dict()), stream)
        record["weights"][key] = dict(sha256=sha256(dest.read_bytes()).hexdigest(),
                                      bytes=dest.stat().st_size,
                                      parameters=sum(p.numel() for p in model.parameters()))
        print(key, round(perf_counter()-start, 3), record["weights"][key], flush=True)
    with manifest.open("x", encoding="utf8", newline="\n") as out:
        json.dump(record, out, sort_keys=True, indent=2)
        out.write("\n")


def request(raw, readers):
    votes = [m.predict(raw) for m in readers]
    if not votes or any(type(v) is not int or v != votes[0] for v in votes):
        return REJECT
    return votes[0]


def compatible(asked, recorded, policy):
    if asked == recorded:
        return True
    return policy == "regular" and (asked+"s" == recorded or recorded+"s" == asked)


class UnitLedger(Ledger):
    """Apply only a question gate. Event recognition and arithmetic remain frozen."""
    def __init__(self, readers=(), *, policy="strict"):
        super().__init__()
        self.readers = tuple(readers)
        self.policy = policy
        if policy not in ("strict", "regular", "mention", "mention_regular"):
            raise ValueError("Unknown unit policy")
        if policy.startswith("mention") == bool(self.readers):
            raise ValueError("Mention control uses no readers. Learned gates require readers.")
        self.reset()

    def reset(self):
        super().reset()
        self.last_unit = self.last_reason = None
        self.previous = None
        self.blocked = False

    def apply(self, raw, proposal):
        self.last_unit = self.last_reason = None
        result = super().apply(raw, proposal)
        if result.status != "answered":
            if proposal and proposal[0] == 2:
                self.blocked = True
            return result
        words = tuple(w.casefold() for w in tokens(raw))
        recorded = result.evidence[0].unit
        comparison = "regular" if self.policy == "mention_regular" else self.policy
        if self.policy.startswith("mention"):
            p = next((i for i, word in enumerate(words) if compatible(word, recorded, comparison)), REJECT)
        else:
            p = request(raw, self.readers)
        self.last_unit = p
        if p == IMPLICIT:
            if self.blocked or (self.previous is not None and self.previous != recorded):
                self.last_reason = "unresolved prior request"
            else:
                self.last_reason = "implicit"
        elif (type(p) is not int or not 0 <= p < len(words)
              or p == proposal[5] or not words[p].isalpha()):
            self.last_reason = "unresolved item"
        elif compatible(words[p], recorded, comparison):
            self.last_reason = "match"
        else:
            self.last_reason = "different item"
        self.blocked = self.last_reason not in ("implicit", "match")
        if self.blocked:
            return Result("unresolved")
        self.previous = recorded
        return result


class Candidate:
    """Wrap a role_chat.Candidate without modifying its frozen weights or state."""
    def __init__(self, base, readers=(), *, policy="strict"):
        self.base = copy(base)
        self.ledger = UnitLedger(readers, policy=policy)
        self.base.ledger = self.ledger

    def reset(self):
        self.ledger.reset()

    def reply(self, raw):
        self.ledger.last_reason = self.ledger.last_unit = None
        reply = self.base.reply(raw)
        if reply is None and self.ledger.last_reason is not None:
            return ("Which item do you mean?",
                    "I couldn't match the requested item to the recorded transfers.")
        return reply


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DIRECTORY)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    torch.set_num_threads(1)
    fit(args.directory, args.manifest)
