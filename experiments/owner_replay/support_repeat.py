"""ADR 0103 follow-up. Same judge on new histories and the now open first test."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from os import environ
from pathlib import Path
import sys
from time import perf_counter_ns
from zipfile import ZipFile

from experiments import participant_lexicon as lexicon
from experiments.owner_choice import plain
from . import binding_trial as study, crossed, scope_eval


SOURCE = dict(source="transfer", history="b23a1558fd64433a758f95fb577af67830658e64e95627674bc4365e82b10d0a",
              labels="c35163e0c5200f81c39e0a350a32f1ca0ecf694e46506c254656a9d392134423")


def dictionary():
    start = perf_counter_ns()
    data = Path(environ.get("COROLLARY_WORDNET") or lexicon._ARCHIVE).read_bytes()
    if sha256(data).hexdigest() != lexicon.SHA256:
        raise ValueError("WordNet bytes changed")
    verbs = frozenset(lexicon._index(data))
    nouns = set()
    with ZipFile(BytesIO(data)) as archive:
        for name in archive.namelist():
            if not name.startswith("entries-") or not name.endswith(".json"):
                continue
            for lemma, entries in json.loads(archive.read(name)).items():
                for pos, entry in entries.items():
                    if pos.partition("-")[0] == "n":
                        nouns.update(w.casefold() for w in (lemma, *entry.get("form", ())) if w.isalpha())
    filtered = verbs.difference(nouns)
    return filtered, verbs, dict(source=lexicon.SHA256, possible_verb=len(verbs),
                                 noun_forms=len(nouns), no_noun=len(filtered),
                                 load_ms=round((perf_counter_ns()-start)/1e6, 4))


class Together:
    """Trace the external filter. No future decision uses the recorded terms."""
    def __init__(self, excluded=()):
        self.excluded = frozenset(excluded)
        self.removed = []

    def __call__(self, rows, query):
        if len(rows) < 2:
            return frozenset()
        terms = query.terms.intersection(frozenset().union(*(row.terms for row in rows)))
        self.removed.append(sorted(terms & self.excluded))
        return terms - self.excluded


def evaluate(factory, identify=None):
    def run(lines, q):
        return scope_eval.chat_request(factory, lines, q)
    fresh = study.evaluate(run, **SOURCE)
    if identify is not None:
        fresh["excluded"] = identify.removed.copy()
        identify.removed.clear()
    opened = study.evaluate(run)
    if identify is not None:
        opened["excluded"] = identify.removed.copy()
        identify.removed.clear()
    swaps = crossed.evaluate(run)
    return dict(fresh=fresh, opened=opened, swap_pairs=swaps["total"]["pairs"],
                swap_false=swaps["total"]["false_number"])


def chat():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import torch
    from dialogue import Chat
    from . import scope_compare as sc, support
    torch.set_num_threads(1)
    models, sparse = sc.scope_native.load_all(), sc.scope_sparse.Sparse()
    no_noun, verbs, meta = dictionary()
    methods = {}

    def add(name, factory, identify=None):
        methods[name] = evaluate(factory, identify)
        methods[name]["regressions"] = crossed.regressions(baseline, crossed.scripts(factory))

    baseline = crossed.scripts(Chat)
    add("default", Chat)
    add("sparse", sc.factory(None, sparse))

    def use(name, model=None, *, identify=None, blind=False):
        reader = support.Reader(sparse, model)
        def build():
            return Chat(candidate=support.Candidate(
                reader, hide_request=blind,
                identify=support.discriminators if identify is None else identify))
        add(name, build, identify)

    use("blind", blind=True)
    use("intersection")
    use("together", identify=Together())
    use("dictionary", identify=Together(no_noun))
    use("all_verbs", identify=Together(verbs))
    for key, model in models.items():
        if model.arm == "words":
            use(key, model)
            use("together-"+key, model, identify=Together())
    return dict(methods=methods, lexicon=meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("chat", "reference"))
    args = parser.parse_args()
    with plain.offline():
        result = chat() if args.mode == "chat" else study.reference(**SOURCE)
    print(json.dumps(result, sort_keys=True, indent=2))
