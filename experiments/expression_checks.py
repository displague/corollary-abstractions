"""Independently reconstruct every supported unit span and source address."""
from functools import lru_cache
from math import isfinite

import action_checks
import expression_measurement as reader
from route_checks import require, tokens

ARMS = ("token", "text", "cheap", "seed11", "seed23", "seed47", "panel", "guarded", "agreement")


@lru_cache(maxsize=1)
def verifier():
    import edge_checks
    action_checks.corpus()
    return edge_checks.load(action_checks.EWT.read_bytes(), reader.frozen())


def anchors(pool, path):
    result = [path["unit"]]
    result += [pool["heads"][i]["word"] for i, via in zip(path["heads"],path["via"],strict=True)
               if not via]
    if path["rate"] is not None:
        result.append(pool["heads"][path["rate"]]["word"])
    return result


def audit_term(history, indexes, refs, proposal, external):
    rows = [list(indexes[ref[0]]) for ref in refs]
    centers = [row.index(tuple(ref)) for row,ref in zip(rows,refs,strict=True)]

    def token(i, n):
        at = centers[i]+n
        return rows[i][at] if 0 <= at < len(rows[i]) else None

    def adjacent(i, n):
        a, b = token(i,n), token(i,n+1)
        if not a or not b or not history[a[0]][a[2]:b[1]].isspace():
            return None
        pair = (indexes[a[0]][a], indexes[b[0]][b])
        return pair if all(t.isalpha() for t in pair) else None

    def addresses(left, right):
        return [[row[pos][0], row[pos+left][1], row[pos+right][2]]
                for row,pos in zip(rows,centers,strict=True)]

    scores = {}
    shared = set()
    errors = []
    visible = [(n,adjacent(0,n)) for n in range(-4,4) if adjacent(0,n)]
    for (n,pair), (a,b,values) in zip(visible,proposal["edges"],strict=True):
        require(tuple(a)==token(0,n) and tuple(b)==token(0,n+1), "changed edge addresses")
        require(len(values)==4 and all(isfinite(v) and 0<=v<=1 for v in values), "edge score")
        if external:
            target = verifier()(*pair)
            errors.extend(abs(v-t) for v,t in zip(values,target,strict=True))
            require(max(errors) <= 1e-10, "neural edge drift")
        scores[n] = [v>=.5 for v in values] + [sum(v>=.5 for v in values[1:])>=2]
        if all((other:=adjacent(i,n)) and tuple(map(str.lower,other))==tuple(map(str.lower,pair))
               for i in range(1,len(rows))):
            shared.add(n)

    def extent(edges):
        lo = next((i for i in range(0,-4,-1) if i-1 not in edges), -4)
        hi = next((i for i in range(4) if i not in edges), 4)
        return lo, min(hi,lo+4)

    l,r = extent(shared)
    over = r-l>=4
    require(proposal["shared"]==addresses(l,r) and proposal["overflow"] is over, "shared unit drift")
    expected = [(proposal["shared"], not over, 1)]
    for i in range(5):
        x,y = extent({n for n,v in scores.items() if v[i]})
        allowed = not over and l<=x and y<=r
        expected.append((addresses(x,y) if allowed else
                         [[refs[0][0], token(0,x)[1], token(0,y)[2]]], allowed, 2))
    for (spans, valid, lineage), choice in zip(expected,proposal["choices"],strict=True):
        term = spans[0] if valid else None
        families = {family for cited,ok,family in expected if ok and cited[0]==term}
        require(choice == dict(term=term,sources=spans,lineage=lineage,families=len(families)),
                "changed expression hypothesis")
    require(proposal["guarded"]==(addresses(l,r)[0] if expected[-1][1] else None),
            "unsupported expression")
    return max(errors,default=0)


def term(row, variant, arm):
    idx = row["routes"]["selected"]
    if idx is None:
        return None
    if arm == "token":
        return row["routes"]["paths"][idx]["unit"]
    item = variant["paths"][idx]
    if arm == "agreement":
        return item["agreement"]
    chosen = item["query"]
    if arm == "guarded":
        return chosen["guarded"]
    return chosen["choices"][ARMS.index(arm)-1]["term"]


def audit(history, row, variant, *, external):
    indexes = tokens(history)
    errors = []
    for path,item in zip(row["routes"]["paths"],variant["paths"],strict=True):
        refs = anchors(row["pool"],path)
        readings = [item["query"], *item["measurements"]]
        require(len(readings)==len(refs), "lost source")
        for i, proposal in enumerate(readings):
            errors.append(audit_term(history,indexes,refs[i:]+refs[:i],proposal,external))
        agree = all(r["choices"][-1]["term"] == r["shared"][0] for r in readings)
        expected = readings[0]["shared"][0] if agree else None
        require(item["agreement"] == expected, "source agreement drift")
    addr = term(row,variant,"guarded")
    speak = row["spoken"] is not None and addr is not None
    require(bool(variant["spoken"]) == speak != bool(variant["ask"]), "expression speech gate")
    if speak:
        f = row["frames"][row["selected"]["review"]]
        claim = f["answers"][2][f["who"]]
        unit = action_checks.text(history,addr)
        verify_reply(history,f,claim,unit,variant["spoken"])
    elif row["ask"] is not None:
        require(variant["ask"] == row["ask"], "changed earlier clarification")
    return max(errors,default=0)


def verify_reply(h, frame, claim, unit, spoken):
    owner, amount, result, converted = claim
    sources = frame["sources"]
    i = [sources[6],sources[8]].index(amount)
    name, label, raw = [action_checks.text(h,a) for a in (owner,frame["marks"][i],amount)]
    source_unit = action_checks.text(h,sources[7+2*i]) if converted else unit
    why = (f"I paired {name} with {label} in message {owner[0]+1}. "
           f"Message {amount[0]+1} gives {raw} {source_unit}.")
    condition = ""
    if converted:
        rate = int(action_checks.text(h,sources[4]))
        base = action_checks.text(h,sources[3])
        condition = f" and the rate for “{base}” is {rate} {unit} per unit"
        why += f" With the rate from message {sources[4][0]+1}, {raw} × {rate} = {result} {unit}."
    require(spoken == [f"If {name} received {label}{condition}, I get {result} {unit}.",why],
            "changed conditional claim or explanation")
