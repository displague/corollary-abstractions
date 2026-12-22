"""ADR 0076. Training-only examples where the two statements are related."""

from dataclasses import replace
from hashlib import sha256
from random import Random

import numpy as np
import torch

import amount_attention as reader
from concepts import LIMIT
from owned import request
from qualifier_examples import KINDS, examples
from train_bindings import fit

DIRECTORY = reader.DIRECTORY.with_name("linked-readers")
LINKED = "linked-1"
DIRECTION = "direction-1"
FOLDERS = {LINKED: DIRECTORY, DIRECTION: DIRECTORY.with_name("direction-readers")}


def frames(rng, person, after):
    # Draw a proposition reference once, independently of the label.
    noun = rng.choice(("statement", "claim", "sentence", "detail", "report", "assertion", "idea"))
    direction = rng.choice(("last", "preceding", "previous") if after else ("next", "following"))
    ref = rng.choice((f"the {direction} {noun}", f"this {noun}", "that" if after else "this"))
    source = rng.choice(("the evidence", "the information", "our records", "the data", "our notes"))
    direct = (f"I know {ref} is true", f"I can confirm {ref}", f"I verified {ref}",
              f"{ref} is true", f"{ref} is correct", f"I am sure about {ref}",
              f"I can verify {ref} from {source}", f"{ref} is a fact", f"I stand by {ref}")
    return (
        (direct, (f"{ref} is false", f"{ref} is incorrect", f"I deny {ref}", f"I reject {ref}",
                  f"{ref} is not true", f"I reject {ref} based on {source}", f"{ref} is wrong",
                  f"I know {ref} is false")),
        (direct, (f"{ref} might be true", f"I am unsure about {ref}", f"{ref} is uncertain",
                  f"{ref} is only a guess", f"{source} only suggests {ref}" if source in ("the evidence", "the information") else f"{source} only suggest {ref}",
                  f"I doubt {ref}", f"I am not sure about {ref}", f"maybe {ref} is true")),
        (direct, (f"suppose {ref} is true", f"assume {ref} for now", f"{ref} is hypothetical",
                  f"{ref} is only an assumption", f"pretend {ref} is true",
                  f"imagine {ref}", f"take {ref} as an assumption", f"let us assume {ref}")),
        ((f"I told {person} {ref}", f"I confirmed {ref} to {person}",
          f"I verified {ref} for {person}", f"I know {ref} independently of {person}",
          f"I explained {ref} to {person}", f"I informed {person} of {ref}"),
         (f"{person} told me {ref}", f"{person} said {ref}", f"{person} reported {ref}",
          f"{person} explained {ref} to me", f"{ref} is a claim by {person}",
          f"I heard {ref} from {person}", f"{person} informed me of {ref}")))


def related(group, rng):
    fact, _, pos = group[0]
    other, _, named = group[7]
    person = other.tokens[named[-1]].capitalize()
    claim, offset = reader.view(fact, "local")
    after = offset == 0
    for kind, pair in zip(("deny", "uncertain", "assume", "report"), frames(rng, person, after), strict=True):
        for label, options in zip(("direct", kind), pair, strict=True):
            line = rng.choice(options)
            context = request(line[0].upper()+line[1:]+".")
            if not context or context.quantities:
                raise ValueError("Context contains a quantity")
            a, b = (claim, context) if after else (context, claim)
            at = 0 if after else len(context.tokens)
            t = replace(claim, tokens=a.tokens+b.tokens, capitals=a.capitals+b.capitals,
                        quantities=((claim.quantities[0][0]+at, claim.quantities[0][1]),))
            roles = tuple(p-offset+at for p in pos[:-1])
            speaker = t.tokens.index(person.casefold()) if label == "report" else -1
            if (len(t.tokens) > LIMIT or t.tokens.count(person.casefold()) != int(kind == "report")
                    or any(t.tokens[p] != fact.tokens[q] for p, q in zip(roles, pos[:-1], strict=True))):
                raise ValueError("Invalid linked training roles")
            yield t, KINDS.index(label), (*roles, speaker)


def rows(n):
    rng, source = Random(76001), iter(examples(n))
    for index in range(n):
        group = [next(source) for _ in range(12)]
        if index % 4 < 2:
            yield from related(group, rng)
            yield from group[8:]
        else:
            yield from group


def arrays(vocab, english, n=4800, *, source=None):
    x, y = [], []
    for t, label, positions in (source or rows)(n):
        x.append(reader.encode(t, vocab, english, "attention")[0])
        y.append((label, *positions))
    x, y = (np.asarray(a, dtype="<i2") for a in (x, y))
    counts = np.bincount(y[:, 0], minlength=len(KINDS)).tolist()
    if counts != [2*n, 4*n, n, n, n, n, 2*n]:
        raise ValueError("Unbalanced training")
    seen, conflicts = {}, set()
    for a, b in zip(x, y, strict=True):
        key, value = a.tobytes(), b.tobytes()
        if seen.setdefault(key, value) != value:
            conflicts.add(key)
    h = sha256(x.tobytes())
    h.update(y.tobytes())
    return x, y, dict(counts=counts, distinct=len(seen), conflicts=len(conflicts), digest=h.hexdigest())


def path(root, seed, version=LINKED):
    if seed not in reader.SEEDS:
        raise ValueError("Unknown seed")
    return root/FOLDERS[version].name/f"attention-{seed}.pt"


def metadata(seed, parent, digest, version=LINKED):
    return dict(reader.metadata("attention", seed, parent, digest), training=version)


def load(root, seed, digest, version=LINKED):
    net, parent = reader.build(root, "attention", seed)
    checkpoint = torch.load(path(root, seed, version), weights_only=True, map_location="cpu")
    weights = checkpoint.pop("state")
    if checkpoint != metadata(seed, parent, digest, version):
        raise ValueError("Different linked reader")
    for k, p in net.named_parameters():
        value = weights[k]
        if value.dtype != p.dtype or not torch.isfinite(value).all() or (not p.requires_grad and not torch.equal(value, p)):
            raise ValueError("Invalid or changed reader")
    net.load_state_dict(weights)
    return net.eval()


def train(device, *, version=LINKED, source=None):
    directory = FOLDERS[version]
    root = directory.parent
    if any(path(root, seed, version).exists() for seed in reader.SEEDS):
        raise FileExistsError("Refusing to overwrite linked readers")
    ref, _ = reader.build(root, "attention", reader.SEEDS[0])
    x, y, audit = arrays(ref.vocab, ref.english, source=source)
    if audit["conflicts"]:
        raise ValueError("Conflicting training labels")
    print(audit, flush=True)
    directory.mkdir(exist_ok=True)
    for seed in reader.SEEDS:
        net, parent = reader.build(root, "attention", seed)
        if (net.vocab, net.english) != (ref.vocab, ref.english):
            raise ValueError("Changed vocabulary")
        fit(net, seed, x, y, device)
        with path(root, seed, version).open("xb") as f:
            torch.save(dict(metadata(seed, parent, audit["digest"], version), state=net.state_dict()), f)
        saved = load(root, seed, audit["digest"], version)
        if (not torch.equal(net.external, saved.external)
                or any(not torch.equal(p, saved.get_parameter(k)) for k, p in net.named_parameters())):
            raise AssertionError("Changed reader on reload")
        print(seed, "verified", flush=True)


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    train(p.parse_args().device)
