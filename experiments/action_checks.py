"""Independent audits of conditional ownership proposals, with no answer keys."""
import attachment_evaluation as heads
from functools import lru_cache
from hashlib import sha256
from math import isclose, isfinite
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
EWT = ROOT / "data_sources/archives/ewt/en_ewt-ud-train.conllu"
EWT_PIN = "fa6b2c9fc048273ee52f9609bcdc5880df366b6b72847e01a353259ea78c2a37"
TOKEN = re.compile(r"[^\W_]+")


def check(ok, why):
    if not ok:
        raise ValueError(why)


def text(h, s):
    check(isinstance(s, (list, tuple)) and len(s) == 3 and
          all(type(x) is int for x in s), "invalid address")
    turn, start, end = s
    check(0 <= turn < len(h)-1 and 0 <= start < end <= len(h[turn]), "source outside history")
    return h[turn][start:end]


def key(h, s):
    return text(h, s).casefold()


@lru_cache(maxsize=1)
def corpus():
    data = EWT.read_bytes()
    check(sha256(data).hexdigest() == EWT_PIN, "changed training corpus")
    return data.decode("utf-8").splitlines()


def witness(h, span, line, predicate):
    word = key(h, span)
    c = corpus()
    check(type(line) is int and 1 <= line <= len(c), "invalid training line")
    f = c[line-1].split("\t")
    check(len(f) == 10 and f[0].isdigit() and f[1].casefold() == word
          and predicate(f), "incorrect training witness")


@lru_cache(maxsize=1)
def supports():
    counts = {}
    for row in corpus():
        fields = row.split("\t")
        if len(fields) == 10 and fields[0].isdigit() and fields[1].isalpha():
            pair = counts.setdefault(fields[1].lower(), [0, 0])
            pair[0] += fields[3] in ("VERB", "AUX")
            pair[1] += 1
    return counts


def validate_pool(h, pool):
    heads = pool["heads"]
    pairs = set()
    for p in heads:
        a, b = p["number"], p["word"]
        check(text(h, a).isascii() and text(h, a).isdigit() and text(h, b).isalpha()
              and a[0] == b[0] and a[2] <= b[1], "invalid head evidence")
        tokens = [(m.start(), m.end()) for m in TOKEN.finditer(h[a[0]])]
        offset = tokens.index(tuple(b[1:])) - tokens.index(tuple(a[1:]))
        check(1 <= offset <= 4 and offset == p["offset"], "incorrect head offset")
        check(isfinite(p["score"]) and isclose(sum(cost for _, cost in p["features"]),
              p["score"], abs_tol=1e-7, rel_tol=0), "head score changed")
        pair = (tuple(a), tuple(b))
        check(pair not in pairs, "duplicate head")
        pairs.add(pair)
    for j in pool["joins"]:
        check(all(type(j[k]) is int and 0 <= j[k] < len(heads)
                  for k in ("rate", "source", "direct")), "invalid join indices")
        a, b, c = (heads[j[k]] for k in ("rate", "source", "direct"))
        unit, base = key(h, j["requested"]), key(h, j["base"])
        check(len({x["number"][0] for x in (a, b, c)}) == 3 and
              j["requested"][0] == len(h)-2 and j["base"][0] == a["number"][0] and
              key(h, a["word"]) == key(h, c["word"]) == unit and key(h, b["word"]) != unit,
              "invalid unit join")
        if key(h, b["word"]) == base:
            check(not j["witnesses"], "unexpected morphology evidence")
        else:
            check(any(p["source"] == j["source"] and p["base"] == j["base"]
                      and p["selected"] and p["exact"] + p["related"] == j["witnesses"]
                      and (len(p["exact"]) >= 2 or len(p["related"]) >= 4)
                      for p in pool["morphology"]), "missing unit evidence")


def rank_matches(h, frame, pool):
    s = frame["sources"]
    _, top = heads.pick(pool, "ranked")
    check(top is not None, "no unique top join")
    converted, direct = (6, 8) if key(h, s[7]) != key(h, s[1]) else (8, 6)
    check(any(j["requested"] == s[1] and j["base"] == s[3] and
              all(pool["heads"][j[k]]["number"] == s[i] and
                  pool["heads"][j[k]]["word"] == s[i+1]
                  for k, i in (("rate", 4), ("source", converted), ("direct", direct)))
              for j in [top]), "no supported conversion join")


def values(h, frame, pair):
    s = frame["sources"]
    check(len(pair) == 2 and [p[0] for p in pair] == s[10:12]
          and sorted(p[1] for p in pair) == sorted([s[6], s[8]]), "incomplete ownership")
    labels = {}
    for owner, amount, result, via in pair:
        name = text(h, owner)
        n = int(text(h, amount))
        unit = key(h, s[7 if amount == s[6] else 9])
        check(type(via) is bool and via == (unit != key(h, s[1])), "changed conversion direction")
        rate = int(text(h, s[4])) if via else 1
        check(type(result) is int and 0 < result < 2**64 and min(n, rate) > 0 and
              divmod(result, rate) == (n, 0), "changed arithmetic or inverse")
        check(name not in labels, "repeated owner")
        labels[name] = (amount[0], result)
    return labels


def alignment(link):
    """Identify two local disjoint dyads, irrespective of label order."""
    ordered = sorted(range(4), key=link.__getitem__)
    dyads = []
    for l, r in zip(ordered[::2], ordered[1::2]):
        a, b = link[l], link[r]
        if l//2 == r//2 or a[0] != b[0] or a[2] > b[1]:
            return None
        dyads.append((l, r))
    if (dyads[0][0]//2 != dyads[1][0]//2 or
            (dyads[0][0] ^ dyads[0][1]) & 1 != (dyads[1][0] ^ dyads[1][1]) & 1):
        return None
    return (dyads[0][0] ^ dyads[0][1]) & 1, dyads


def audit_frame(h, frame, pool, routed=False):
    s = frame["sources"]
    check(len(s) == 12 and frame["who"] in (0, 1), "invalid frame")
    words = [text(h, a) if a is not None else None for a in s]
    check(s[0][0] == s[1][0] == len(h)-2 and words[10+frame["who"]] == words[0],
          "query or output binding")
    needs = sum(key(h, s[i]) != key(h, s[1]) for i in (7, 9))
    if not routed:
        check(needs == 1, "ambiguous unit direction")
        rank_matches(h, frame, pool)
    if needs:
        check(words[5].casefold() == words[1].casefold() and
              len({s[i][0] for i in (4, 6, 8)}) == 3 and
              s[2][0] == s[3][0] == s[4][0] == s[5][0], "rate scope")
        check(s[2] == s[3] or words[2].casefold() in ("1", "one") or words[2].isalpha(),
              "invalid conditional singleton premise")
    else:
        check(s[2:6] == [None]*4, "unexpected rate")
    check(all(s[i][0] == s[i+1][0] and words[i].isascii() and words[i].isdigit()
              and 0 < int(words[i]) < 2**64 for i in ((4, 6, 8) if needs else (6, 8))), "invalid measurements")
    check(key(h, s[10]) != key(h, s[11]), "identical owners")
    marks = frame["marks"]
    check(len(marks) == 2 and all(m[0] == s[6+2*i][0] and m != s[7+2*i]
              for i, m in enumerate(marks)) and key(h, marks[0]) != key(h, marks[1]), "invalid markers")
    check(len(frame["links"]) == 1 and len(frame["links"][0]) == 4, "invalid link pool")
    link = frame["links"][0]
    check(link[:2] == s[10:12] and [key(h, a) for a in link[2:]] ==
          [key(h, a) for a in marks], "broken marker chain")
    check(len(set(map(tuple, link))) == 4, "repeated link evidence")
    local = alignment(link)
    for (a, b, line), counts in zip(frame["predicates"], frame["support"], strict=True):
        check(local is not None and key(h, a) == key(h, b), "predicate correspondence")
        dyads = local[1]
        check(any(link[l][0] == p[0] == link[r][0] and link[l][2] <= p[1] < p[2] <= link[r][1]
                  and link[m][0] == q[0] == link[n][0] and link[m][2] <= q[1] < q[2] <= link[n][1]
                  for p, q in ((a, b), (b, a))
                  for (l, r), (m, n) in (dyads,)), "predicate outside its dyad")
        witness(h, a, line, lambda f: f[3] in ("VERB", "AUX"))
        witness(h, b, line, lambda f: f[3] in ("VERB", "AUX"))
        check(counts == supports().get(key(h, b)), "incorrect tag counts")
    order, zero, review, direct = frame["answers"]
    for bit, candidate in enumerate(frame["alternatives"]):
        values(h, frame, candidate)
        check([c[1] for c in candidate] == [s[6+2*(i ^ bit)] for i in (0, 1)],
              "changed alternative assignment")
    check(len(frame["alternatives"]) == 2 and frame["alternatives"][0] == order, "lost branch")
    check(zero is None and review == direct, "changed controls")
    for pair in frame["answers"]:
        if pair is not None:
            values(h, frame, pair)
    if order:
        check([p[1] for p in order] == [s[6], s[8]], "changed ordering control")
    first, trace = frame["traces"]
    check(first is not None and trace is not None, "missing review trace")
    empty = {"stop": "Budget", "requests": 0, "checks": 2, "revised": [],
             "removed": [], "failed": [], "pending": [], "live": [0, 1]}
    check(all(first.get(k) == v for k, v in empty.items()), "incomplete alternatives")
    if review is None:
        expected = dict(empty, stop="NoEvidence", requests=1)
        check(all(trace.get(k) == v for k, v in expected.items()), "unexplained abstention trace")
    else:
        check(local is not None, "acceptance without local support")
        bit = local[0]
        expected = dict(empty, stop="Equivalent", requests=1, checks=3,
                        revised=[[0, bit]], removed=[[1-bit, 1]], live=[bit])
        check(all(trace.get(k) == v for k, v in expected.items()), "invalid revision")
        check([p[1] for p in review] == [s[6+2*(i ^ bit)] for i in (0, 1)],
              "swapped provenance")


def audit(h, row):
    pool = row["pool"]
    validate_pool(h, pool)
    frames = row["frames"]
    check(not pool["incomplete"] or not frames, "frames from incomplete pool")
    if "routes" in row:
        from route_checks import audit_routes
        audit_routes(h,row,external=True)
    for frame in frames:
        audit_frame(h, frame, pool, "routes" in row)
    for span, line in row["cautions"]:
        witness(h, span, line, lambda f: f[3] == "SCONJ" or f[4] == "MD" or
                any(x in f[5].split("|") for x in ("Polarity=Neg", "PronType=Neg")))
    selected = row["selected"]
    check(all(i is None or type(i) is int and 0 <= i < len(frames)
              for i in selected.values()), "invalid selection address")
    review = selected["review"]
    if review is None:
        if len(frames) == 1 and not row["cautions"] and row["gap"] != "limit":
            f = frames[0]
            check(not f["answers"][2] or not any(n >= 2 and 2*n > all_n for n, all_n in f["support"]),
                  "unjustified abstention")
        check(row["spoken"] is None and isinstance(row["gap"], str) and bool(row["gap"]),
              "unexplained abstention")
        return
    check(len(frames) == 1 and not row["cautions"] and row["gap"] is None,
          "selected despite competing evidence")
    frame = frames[review]
    answer = frame["answers"][2]
    check(bool(answer) and any(n >= 2 and 2*n > total for n, total in frame["support"]),
          "selected without local support")
    s = frame["sources"]
    reply, why = row["spoken"]
    check(isinstance(reply, str) and isinstance(why, str) and bool(why), "invalid explanation")
    owner, number, unit = text(h, s[0]), answer[frame["who"]][2], text(h, s[1])
    check(re.search(r"\b" + re.escape(owner) + r"\b", reply) and
          re.search(r"\b" + str(number) + r"\s+" + re.escape(unit) + r"\b", reply)
          and re.findall(r"\d+", reply) == ([text(h,s[4])] if answer[frame["who"]][3] else []) + [str(number)]
          and owner in why and str(answer[frame["who"]][1][0]+1) in why,
          "spoken result changed")


def policies(row, source_tags, inquiry):
    """Recompute all policy decisions given the recorded frame proposals."""
    expected = {}
    clear = not row["cautions"]
    frames = row["frames"]
    def unique(choose, which=2):
        hits = [i for i,f in enumerate(frames) if choose(f)]
        if len(hits) == 1 and frames[hits[0]]["answers"][which] and row["gap"] != "limit":
            return hits[0]
        return None
    def repeated(f):
        return any(n >= 2 and 2*n > total for n,total in f["support"])
    for name, index in (("zero",1),("order",0),("simple",3),("local",2)):
        expected[name] = unique(lambda f: True, index)
    base = expected["local"]
    if base is not None:
        f = frames[base]
        strong, possible = repeated(f), bool(f["predicates"])
    else:
        strong = possible = False
    expected.update(scope=base if clear else None, repeated=base if strong else None,
                    attested=base if clear and possible else None,
                    review=base if clear and strong else None,
                    direct=expected["simple"] if clear and strong else None,
                    filtered=unique(lambda f: clear and repeated(f)))
    for f in frames:
        owners = f["sources"][10:12]
        check(f["names"] == [source_tags.get(tuple(s),0) for s in owners], "changed owner votes")
        check(f["permissions"] == [inquiry.get(s[0],[0,0]) for s in owners],
              "changed permission votes")
    for i, suffix in enumerate(("11","23","47","")):
        def vote(bits):
            return bits.bit_count() >= 2 if i == 3 else bits & (1 << i)
        event = unique(lambda f: all(vote(bits) for bits in f["names"]))
        expected["event"+suffix] = event
        expected["event_scope"+suffix] = event if clear else None
        for j,arm in enumerate(("ordered","anonymous")):
            take = base if base is not None and all(vote(x[j]) for x in frames[base]["permissions"]) else None
            expected[arm+suffix] = take
            expected[arm+"_scope"+suffix] = take if clear else None
    check(expected == row["selected"], "changed arm decision")
