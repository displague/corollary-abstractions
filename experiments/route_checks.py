"""Independent checks of route evidence and its binding to ownership frames."""

from collections import defaultdict
from functools import lru_cache
from math import isclose, isfinite
import re

from action_checks import corpus

TOKEN = re.compile(r"[^\W_]+")
TOL = 1e-7


def require(ok, message):
    if not ok:
        raise ValueError(message)


def near(a, b):
    return isclose(a, b, rel_tol=0, abs_tol=TOL)


def tokens(h):
    return [{(i, m.start(), m.end()): m.group() for m in TOKEN.finditer(turn)}
            for i, turn in enumerate(h[:-1])]


def word(rows, addr):
    require(isinstance(addr, (list, tuple)) and len(addr) == 3
            and all(type(x) is int for x in addr) and 0 <= addr[0] < len(rows),
            "invalid route address")
    require(tuple(addr) in rows[addr[0]], "route evidence is not a whole token")
    return rows[addr[0]][tuple(addr)]


def index(n, size):
    return type(n) is int and 0 <= n < size


@lru_cache(maxsize=1)
def lexical_cues():
    """Use pinned EWT directly to reconstruct identifier exclusions and singleton cues."""
    tags = defaultdict(set)
    sentences = defaultdict(set)
    singleton = defaultdict(lambda: [0, {}])
    blocks = [[]]
    for n, text in enumerate(corpus(), 1):
        if not text:
            blocks.append([])
        else:
            f = text.split("\t")
            if len(f) == 10 and f[0].isdigit():
                blocks[-1].append((n, f))
    for sent, block in enumerate(blocks):
        nouns = {f[0]: "Number=Sing" in f[5].split("|")
                 for _, f in block if f[3] == "NOUN"}
        for n, f in block:
            form = f[1].lower()
            if f[1].isalpha():
                tags[form].add(f[3])
                sentences[form].add(sent)
            if f[6] in nouns:
                entry = singleton[form]
                entry[0] += 1
                if nouns[f[6]] and (f[3] == "NUM" or (
                        f[3] == "DET" and any(x in f[5].split("|")
                                              for x in ("Definite=Ind", "PronType=Tot")))):
                    entry[1].setdefault(sent, n)
    excluded = {form for form, pos in tags.items() if len(sentences[form]) >= 8
                and pos <= {"ADP", "AUX", "CCONJ", "DET", "PART", "PRON", "SCONJ", "VERB"}}
    singular = {form: next(iter(lines.values())) for form, (seen, lines) in singleton.items()
                if len(lines) >= 8 and 3 * len(lines) >= 2 * seen}
    return excluded, singular


def links_possible(rows, heads, excluded):
    turns = [head["number"][0] for head in heads]
    nondigit = {v.lower() for row in rows[:-1]
                if not any(v.isascii() and v.isdigit() for v in row.values())
                for v in row.values()}
    for i, head in enumerate(heads):
        row = rows[turns[i]]
        own = [v.lower() for v in row.values()]
        other = {v.lower() for v in rows[turns[1-i]].values()}
        if not any(v.isalpha() and list(s) != head["word"] and v.lower() not in excluded
                   and own.count(v.lower()) == 1 and v.lower() not in other
                   and v.lower() in nondigit for s, v in row.items()):
            return False
    return True


def head_word(rows, head):
    amount = word(rows, head["number"])
    noun = word(rows, head["word"])
    require(amount.isascii() and amount.isdigit() and 0 < int(amount) < 2**64
            and noun.isalpha() and head["number"][0] == head["word"][0] < len(rows)-1
            and head["number"][2] <= head["word"][1]
            and isfinite(head["score"]), "invalid quantity head")
    return noun.lower()


def morphology(pool, rows, head_index, base):
    head = pool["heads"][head_index]
    if head_word(rows, head) == word(rows, base).lower():
        return []
    support = [item for item in pool["morphology"] if item["source"] == head_index
               and item["base"] == base and item["selected"] is True]
    if not support:
        return None
    require(len(support) == 1, "duplicate selected inflection")
    item = support[0]
    witness = item["exact"] + item["related"]
    require((len(item["exact"]) >= 2 or len(item["related"]) >= 4)
            and all(type(n) is int and n > 0 for n in witness), "unsupported inflection")
    return witness


def tied(paths, eligible):
    choices = [i for i, path in enumerate(paths) if eligible(path)]
    if not choices:
        return []
    best = max(paths[i]["score"] for i in choices)
    return [i for i in choices if near(paths[i]["score"], best)]


def audit_path(rows, pool, path, external):
    heads = pool["heads"]
    pair = path["heads"]
    require(len(pair) == 2 and all(index(i, len(heads)) for i in pair)
            and pair[0] < pair[1], "invalid route head indices")
    a, b = (heads[i] for i in pair)
    unit = word(rows, path["unit"])
    require(unit.isalpha() and path["unit"][0] == len(rows)-1, "invalid requested unit")
    spellings = [head_word(rows, h) for h in (a, b)]
    turns = {a["number"][0], b["number"][0]}
    require(len(turns) == 2, "both quantities occupy one message")
    via = [x != unit.lower() for x in spellings]
    require(len(path["via"]) == 2 and all(type(x) is bool for x in path["via"])
            and path["via"] == via, "incorrect conversion flags")
    other = [head for head in heads if head["number"][0] not in turns]
    if not any(via):
        require(path["rate"] is None and path["base"] is None and path["witnesses"] == [],
                "direct route cites an unnecessary rate")
        extra = max((head["score"] for head in other), default=0)
    else:
        r = path["rate"]
        require(index(r, len(heads)), "invalid rate head index")
        rate = heads[r]
        base = path["base"]
        require(rate in other and head_word(rows, rate) == unit.lower()
                and word(rows, base).isalpha() and base[0] == rate["number"][0]
                and base != rate["word"], "incorrect rate unit or base occurrence")
        expected = []
        for i, converted in zip(pair, via):
            if converted:
                support = morphology(pool, rows, i, base)
                require(support is not None, "missing converted-unit evidence")
                expected.extend(support)
        require(path["witnesses"] == expected, "route morphology citations changed")
        extra = rate["score"]
    require(isfinite(path["score"]) and near(path["score"], a["score"] + b["score"] + extra),
            "incorrect route score")
    require(type(path["linked"]) is bool, "invalid linked flag")
    excluded = lexical_cues()[0] if external else set()
    possible = links_possible(rows, (a, b), excluded)
    require(path["linked"] == possible if external else not path["linked"] or possible,
            "changed identifier linkage")


def audit_binding(rows, pool, path, frame, external):
    s = frame["sources"]
    require(len(s) == 12 and s[1] == path["unit"], "frame changed requested unit")
    heads = sorted((pool["heads"][i] for i in path["heads"]), key=lambda head: head["number"])
    expected = [addr for head in heads for addr in (head["number"], head["word"])]
    require(s[6:10] == expected, "frame changed quantity head")
    if path["rate"] is None:
        require(s[2:6] == [None] * 4 and frame["line"] == 0, "direct frame introduced rate")
    else:
        rate = pool["heads"][path["rate"]]
        require(s[3:6] == [path["base"], rate["number"], rate["word"]],
                "frame changed rate or base occurrence")
        base = tuple(path["base"])
        source_tokens = list(rows[base[0]])
        offset = source_tokens.index(base)
        previous = source_tokens[offset-1] if offset else None
        line = frame["line"]
        require(type(line) is int and line >= 0, "invalid singleton line")
        if line:
            require(previous is not None and s[2] == list(previous),
                    "singleton evidence is not adjacent to quoted base")
        else:
            require(s[2] == path["base"], "unattested singleton cites another token")
        if external:
            singular = lexical_cues()[1]
            expected_line = singular.get(rows[base[0]][previous].lower(), 0) if previous else 0
            require(line == expected_line, "changed singleton evidence")


def audit_routes(h, row, external=False):
    rows = tokens(h)
    pool, graph = row["pool"], row["routes"]
    paths = graph["paths"]
    require(type(graph["incomplete"]) is bool and len(paths) <= 256, "invalid route bound")
    require(not pool["incomplete"] or (graph["incomplete"] and not paths),
            "routes from incomplete head pool")
    seen = set()
    for path in paths:
        audit_path(rows, pool, path, external)
        identity = (tuple(path["heads"]), tuple(path["unit"]), path["rate"],
                    tuple(path["base"]) if path["base"] is not None else None)
        require(identity not in seen, "duplicate route")
        seen.add(identity)
    unrestricted = tied(paths, lambda p: True)
    linked = tied(paths, lambda p: p["linked"])
    expected_top = unrestricted[0] if len(unrestricted) == 1 and not graph["incomplete"] else None
    expected_initial = linked[0] if len(linked) == 1 and not graph["incomplete"] else None
    for name in ("top", "selected", "initial"):
        if name in graph:
            require(graph[name] is None or index(graph[name], len(paths)), "invalid route index")
    require(graph["top"] == expected_top, "incorrect highest route")
    initial = graph.get("initial", graph["selected"])
    require(initial == expected_initial, "incorrect initial route")
    selected = graph["selected"]
    review = graph.get("review")
    if review is not None:
        require(initial is None and len(linked) > 1 and not graph["incomplete"]
                and review["ties"] == linked, "review changed tied route pool")
    if selected != initial:
        require(graph.get("review") is not None and not graph["incomplete"]
                and initial is None and len(linked) > 1 and selected in linked,
                "final route is not a justified tied contender")
    if selected is None:
        require(not row["frames"], "frames without a selected route")
    else:
        for frame in row["frames"]:
            audit_binding(rows, pool, paths[selected], frame, external)


def audit_request(h, row):
    """Trace branch ids are offsets in ties. Support ids index the full graph."""
    from action_checks import alignment
    graph = row["routes"]
    trace = graph["review"]
    if trace is None:
        require(graph["initial"] == graph["selected"], "untracked choice")
        return
    ties = trace["ties"]
    heads, rows = row["pool"]["heads"], tokens(h)
    supported = []
    for idx, spans in trace["found"]:
        require(idx in ties and idx not in supported and len(spans) == 7, "invalid evidence id")
        path = graph["paths"][idx]
        names = [word(rows, s).lower() for s in spans]
        require(names[0] != names[1] and names[6] in names[:2] and spans[6][0] == len(rows)-1
                and names[2:4] == names[4:6] and alignment(spans[:4]) is not None, "wrong participant")
        for mark, head in zip(spans[4:6], path["heads"], strict=True):
            require(mark[0] == heads[head]["number"][0] and mark != heads[head]["word"],
                    "wrong cited amount")
        supported.append(idx)
    size = len(ties)
    all_ids = list(range(size))
    chosen = None
    if size > 16:
        expected = ("Budget", 0, 0, [], all_ids, [])
    elif trace["truncated"] or not supported:
        expected = ("NoEvidence", 1, size, [], [], all_ids)
    else:
        keep = [ties.index(i) for i in supported]
        excluded = [[i,1] for i in all_ids if i not in keep]
        if len(keep) == 1:
            expected = ("Equivalent", 1, size+1, excluded, [], keep)
            chosen = supported[0]
        elif len(keep) == size:
            expected = ("Repeated", 1, size, [], [], all_ids)
        else:
            expected = ("Budget", 1, size+len(keep), excluded, [], keep)
    require(tuple(trace[k] for k in ("stop","requests","checks","excluded","pending","live")) == expected
            and chosen == graph["selected"], "inconsistent route trace")
