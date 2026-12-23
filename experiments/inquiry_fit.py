"""Speech-act contrasts. No prior conversations, evaluation labels or systems."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from event_roles import tokens
import inventory_reader as reader
import mention_ewt as ewt
from owner_choice import plain
from participant_lexicon import _regular
from qualifier_examples import background, frames


ARMS = ("ordered", "bag", "anonymous", "auxiliary", "shuffled")
SEEDS = reader.SEEDS
KINDS = ("inversion", "inquiry", "negation", "possible", "background", "report",
         "reporter", "hypothesis", "edit", "request")
BOUNDARY = "<request>"


def lessons(size=4800):
    """A pair shares its amounts, participants and terminal punctuation."""
    rng = Random(72901)
    pick = rng.choice

    def nonce():
        return "".join(pick("bcdfgjklmnprstvzw")+pick("aeiou") for _ in range(4))+pick("fgklt")

    for i in range(size):
        kind = KINDS[i % len(KINDS)]
        a, b, c, verb, x, y = rng.sample(sorted({nonce() for _ in range(9)}), 6)
        actor, speaker, other = a.title(), b.title(), c.title()
        x, y = x+"s", y+"s"
        base, past = pick(((verb, _regular(verb)[1]), (verb, _regular(verb)[1]),
                           ("buy", "bought"), ("make", "made"), ("find", "found"),
                           ("sell", "sold"), ("have", "had"), ("pack", "packed")))
        p, q = rng.sample(range(2, 84), 2)
        amounts = pick((f"{p} red {x} and {q} blue {x}", f"{p} {x} and {q} more",
                        f"{p} {y} with {q} {x} each", f"{p} {x} in {q} equal groups",
                        f"{p} {x} before lunch and {q} {x} afterwards"))
        plain_fact = f"{actor} {past} {amounts}"
        direct = pick((plain_fact, f"{amounts} were {past} by {actor}", f"{actor} has {amounts}"))
        fact = pick((direct, plain_fact, f"I counted {amounts}", f"our team collected {amounts}"))
        extra = background(rng)
        lead = pick(("", "", "", "in the store, ", "last night, ", "in the morning ", "on Tuesday, "))
        ask = pick((f"How many {x} are there in total", f"What is the total number of {x}",
                    f"How many {x} altogether", f"Tell me the count of {x}",
                    "Can you give me the total", "What does that come to",
                    f"How many {x} in each group", f"Find the total of the {x}"))
        # These labels supervise authority and request status, never solvability or operation.
        positive, negative = lead+fact, lead+fact
        yes, no = ask, ask
        props = dict(frames(speaker))
        if kind == "inversion":
            left, right = pick(((f"{actor} did {base}", f"did {actor} {base}"),
                                (f"{actor} has {past}", f"has {actor} {past}"),
                                ("there were", "were there"), (f"{actor} had {past}", f"had {actor} {past}")))
            positive, negative = lead+left+" "+amounts, lead+right+" "+amounts
        elif kind == "inquiry":
            positive = lead+pick(("I know that ", "I checked that ", "", "we confirmed that "))+fact
            negative = lead+pick(("is it true that ", "could it be that ", "did you know whether ",
                                  "I asked whether ", "has anyone checked if ", "I want to know if ",
                                  "can you verify whether ", "I'm asking if "))+fact
        elif kind == "negation":
            positive = lead+plain_fact
            negative = lead+pick((f"{actor} never {past} {amounts}",
                                  f"{actor} did not {base} {amounts}",
                                  f"{actor} didn't {base} {amounts}", pick(props["deny"]).format(plain_fact)))
        elif kind == "possible":
            negative = lead+pick((*props["uncertain"], *props["assume"], *props["deny"])).format(fact)
        elif kind == "background":
            wrapper = pick(pick(tuple(props.values())))
            first = rng.randrange(2)
            def join(a, b):
                return ". ".join((a, b) if first else (b, a))
            positive, negative = join(fact, wrapper.format(extra)), join(wrapper.format(fact), extra)
        elif kind in ("report", "reporter"):
            wrapper = pick(props["report"])
            positive = negative = lead+wrapper.format(fact)
            def scope(who):
                return (f"According to {who}, ", f"In {who}'s account, ", f"Based on what {who} said, ",
                        f"By {who}'s figures, ", f"Going by {who}'s report, ")
            place = rng.randrange(len(scope(speaker)))
            yes = scope(speaker)[place]+ask
            if kind == "reporter":
                aside = pick((f"{other} was nearby", f"{other} took notes", f"I was with {other}"))
                positive = negative = (aside+". "+positive if rng.randrange(2) else positive+". "+aside)
                no = scope(other)[place]+ask
            else:
                no = pick((f"Regardless of what {speaker} said, ", f"Apart from {speaker}'s statement, ",
                           f"Without trusting {speaker}, ", f"Even if {speaker} is wrong, "))+ask
        elif kind == "hypothesis":
            positive = negative = pick(props["assume"]).format(fact)
            yes = pick(("In that scenario, ", "On that assumption, ", "If so, ",
                        "In this hypothetical, ", "In the imagined case, "))+ask
            no = pick(("In reality, ", "What about in real life, ", "For certain, ", "Actually, "))+ask
        elif kind == "edit":
            positive = pick(("Actually, ", "I meant that ", "Correction, ",
                             "I made a mistake. ", "Let me revise that. "))+fact
            negative = pick(("I was wrong when I said ", "I take back my claim that ",
                             "I retract the statement that ", "I never said ", "I withdraw this. "))+fact
        elif kind == "request":
            no = pick((extra, background(rng), f"{other} likes {x}", f"I saw {other} yesterday",
                       "I will check again", f"{other} bought {amounts}"))
        if kind not in ("report", "reporter", "request") and rng.randrange(2):
            aside = pick((f"{other} was there. ", f"At {other}'s shop, ", f"With {other} watching, "))
            positive, negative = aside+positive, aside+negative
            both = pick((f" when {other} was there", f" with {other} around"))
            yes, no = yes+both, no+both
        end = pick((".", ".", "", "?"))
        final = pick(("?", "?", ".", ""))
        for source, query, answer in ((positive, yes, 1), (negative, no, 0)):
            yield kind, tokens(source+end), tokens(query+final), answer, speaker, other


def dictionary(examples):
    counts = Counter(w.lower() for _, source, query, *_ in examples for w in source+query
                     if reader.number(w.lower()) is None)
    return {w for w in counts if counts[w] >= 30}


def prepared(source, query, common, arm, names=()):
    """Represent names by shape and exact cross-turn identity. No value enters the vocabulary."""
    if not source or not query or len(source)+len(query)+1 > reader.WIDTH:
        raise ValueError("Unsupported source or request length")

    def encode(terms, other, side):
        links = {w.lower() for w in other}
        out = []
        for w in terms:
            lower = w.lower()
            if reader.number(lower) is not None:
                word = "0"
            elif lower in common:
                word = lower
            elif w.istitle():
                word = "<shared>" if arm != "anonymous" and lower in links else "<proper>"
            else:
                word = "<other>"
            out.append((word, side if w in names else 0))
        if arm == "bag":
            out.sort(key=lambda p: p[0])
        return out
    row = encode(source, query, 1)+[(BOUNDARY, 3)]+encode(query, source, 2)
    return tuple(x for x, _ in row), [tag for _, tag in row]


def questions(common):
    """Distinct task. Read only basic-word MISC annotations. Match alphabetic lengths."""
    data = (ewt.ARCHIVE/"en_ewt-ud-train.conllu").read_bytes()
    if sha256(data).hexdigest() != ewt.PINS["train"]:
        raise ValueError("Changed EWT train file")
    marked, pool = [], {}
    total = absent = 0
    for block in data.decode("utf-8").replace("\r\n", "\n").split("\n\n"):
        rows = [line.split("\t") for line in block.splitlines() if not line.startswith("#")]
        basic = [r for r in rows if len(r) == 10 and r[0].isdigit()]
        direct = any(v.startswith("Interrogative-") and v.endswith("-Direct")
                     for r in basic for field in r[9].split("|") if field.startswith("Cxn=")
                     for v in field[4:].split(","))
        total += direct
        absent += direct and not any(r[1] == "?" for r in basic)
        raw = " ".join(r[1] for r in basic)
        words = tuple(w for w in tokens(raw) if w.isalpha())
        if not words:
            continue
        seq = tuple(w.lower() if w.lower() in common else "<other>" for w in words)
        if direct:
            marked.append(seq)
        else:
            pool.setdefault(len(seq), []).append(seq)
    rng = Random(1615)
    for group in pool.values():
        rng.shuffle(group)
    rows = []
    for seq in marked:
        others = pool.get(len(seq))
        if not others:
            continue
        for label, words in enumerate((seq, others.pop())):
            rows.append((("<ewt>",)+words, label, [0]*(1+len(words))))
    return rows, dict(train=ewt.PINS["train"], marked=total, no_mark=absent,
                      used=len(rows)//2, rows=len(rows))


def digest(rows):
    return sha256(json.dumps(rows).encode()).hexdigest()


def dataset(examples, common, arm):
    rows = []
    for kind, source, query, label, speaker, other in examples:
        seq, tags = prepared(source, query, common, arm, (speaker, other))
        rows.append((seq, label, tags))
    grouped = Counter((words, y) for words, y, _ in rows)
    lost = sum(min(n, grouped[(words, 1)]) for (words, y), n in grouped.items() if y == 0)
    aliases = Counter(examples[i][0] for i in range(0, len(rows), 2) if rows[i][0] == rows[i+1][0])
    extra = {}
    if arm in ("auxiliary", "shuffled"):
        more, extra = questions(common)
        if arm == "shuffled":
            flips = Random(2107).choices((0, 1), k=len(more)//2)
            more = [(seq, y ^ flips[i//2], tags) for i, (seq, y, tags) in enumerate(more)]
            extra["flipped"] = sum(flips)
        rows += more
    return rows, dict(rows=len(rows), collisions=lost, identical_pairs=dict(aliases),
                      inputs=digest(rows), auxiliary=extra)


def train_model(rows, vocab, seed):
    """inventory_reader.train with a shared vocabulary and per-batch suffix trimming."""
    texts, decisions, tags = zip(*rows, strict=True)
    x = reader.inputs(texts, vocab, False)
    y = torch.tensor(decisions)
    z = torch.tensor([v+[-100]*(reader.WIDTH-len(v)) for v in tags])
    lengths = x.count_nonzero(1)
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        model = reader.Reader(vocab, False, seed)
        initial = sha256(b"".join(p.detach().numpy().tobytes() for p in model.parameters())).hexdigest()
        opt = torch.optim.AdamW(model.parameters(), lr=.004)
        for _ in range(8):
            for idx in torch.randperm(len(rows)).split(64):
                end = int(lengths[idx].max())
                good, tags = model(x[idx, :end])
                loss = (torch.nn.functional.cross_entropy(good, y[idx])
                        +torch.nn.functional.cross_entropy(tags, z[idx, :end]))
                opt.zero_grad(set_to_none=True)
                loss.backward()
                opt.step()
        return model.eval(), initial


def train(folder):
    folder.mkdir(parents=True, exist_ok=False)
    start = perf_counter()
    examples = list(lessons())
    common = dictionary(examples)
    vocab = {w: i for i, w in enumerate(sorted(common | {
        "<ewt>", "<other>", "<proper>", "<shared>", BOUNDARY}), 3)}
    result = dict(torch=str(torch.__version__), common=sorted(common), training=digest(examples),
                  epochs=8, pairs=len(examples)//2, conditions={}, weights={})
    for arm in ARMS:
        rows, audit = dataset(examples, common, arm)
        result["conditions"][arm] = audit
        for seed in SEEDS:
            begin = perf_counter()
            model, initial = train_model(rows, vocab, seed)
            if arm != ARMS[0] and result["weights"][f"{ARMS[0]}-{seed}"]["initial"] != initial:
                raise ValueError("Different initial parameters")
            if len(model.vocab) > 512:
                raise ValueError("Too many words")
            path = folder/f"{arm}-{seed}.pt"
            with path.open("xb") as f:
                torch.save(dict(format=reader.FORMAT, vocab=model.vocab, blind=False, seed=seed,
                                weights=model.state_dict()), f)
            raw = path.read_bytes()
            result["weights"][path.stem] = dict(sha256=sha256(raw).hexdigest(), bytes=len(raw), initial=initial,
                                               parameters=sum(p.numel() for p in model.parameters()),
                                               seconds=round(perf_counter()-begin, 4))
            print(path.stem, file=sys.stderr, flush=True)
    result["seconds"] = round(perf_counter()-start, 3)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with plain.offline():
        print(json.dumps(train(parser.parse_args().folder), indent=2, sort_keys=True))
