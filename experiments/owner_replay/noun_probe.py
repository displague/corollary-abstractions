"""Opened-set lexical diagnostic after observing plural nouns removed by a verb lookup.

Predict that dictionary lookup on the corresponding singular will keep
at least ten of thirteen previously removed types and repair two or more
answers. This cannot establish generalization or change the frozen scores.
"""
from hashlib import sha256
from io import BytesIO
import json
from os import environ
from pathlib import Path
import sys
from time import perf_counter_ns
from zipfile import ZipFile

from experiments.owner_choice import plain
from . import crossed, scope_sparse, support, support_repeat as repeat


def derive():
    """Treat regular third-person spellings as *possible* plural noun spellings.

    The frozen verb lexicon already uses this expansion. It overgenerates
    on irregular plurals. All entries remain evidence about word forms only.
    """
    data = Path(environ.get("COROLLARY_WORDNET") or repeat.lexicon._ARCHIVE).read_bytes()
    if sha256(data).hexdigest() != repeat.lexicon.SHA256:
        raise ValueError("WordNet bytes changed")
    result = {}
    with ZipFile(BytesIO(data)) as archive:
        for name in archive.namelist():
            if name.startswith("entries-") and name.endswith(".json"):
                for word, entries in json.loads(archive.read(name)).items():
                    if word.isalpha() and any(pos.partition("-")[0] == "n" for pos in entries):
                        result.setdefault(repeat.lexicon._regular(word.casefold())[0], set()).add(word)
    return result


def run():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import torch
    from dialogue import Chat
    torch.set_num_threads(1)
    excluded, _, metadata = repeat.dictionary()
    start = perf_counter_ns()
    derived = derive()
    cost = (perf_counter_ns()-start)/1e6
    baseline = json.loads((Path(__file__).resolve().parents[1]/"results/repeat_support.json").read_bytes())
    prior = baseline["chat"]["methods"]["dictionary"]["fresh"]
    kept = {word: sorted(derived[word]) for words in prior["excluded"] for word in words if word in derived}
    identify = repeat.Together(excluded - derived.keys())
    reader = support.Reader(scope_sparse.Sparse())

    def factory():
        return Chat(candidate=support.Candidate(reader, identify=identify))
    revised = repeat.evaluate(factory, identify)
    old, new = prior["scoped"], revised["fresh"]["scoped"]
    return dict(metadata=metadata, extra_load_ms=round(cost, 4), restored=kept,
                gained=sum(a != "+" and b == "+" for a, b in zip(old, new, strict=True)),
                lost=sum(a == "+" and b != "+" for a, b in zip(old, new, strict=True)),
                regressions=crossed.regressions(crossed.scripts(Chat), crossed.scripts(factory)),
                results=revised)


if __name__ == "__main__":
    with plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2))
