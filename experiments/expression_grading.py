"""Strict two-owner and expression scoring. Proposals never receive labels."""
from collections import Counter

import action_study as owner
import expression_checks as checks
from route_checks import require


def outcome(h,k,row,v,policy,arm):
    frame, claims = owner.answer(row,policy)
    addr = checks.term(row,v,arm)
    if claims is None or addr is None:
        return "a" if k["answer"] is None else "u"
    if k["answer"] is None:
        return "x"
    if claims[frame["who"]][2] != k["answer"]:
        return "w"
    cited = owner.checks.values(h, frame, claims)
    sources = frame["sources"]
    required = {k["target"]:(k["target_source"], k["answer"]),
                k["other"]:(k["other_source"], k["other_answer"])}
    rate_ok = (sources[4][0] == k["rate_source"] if sources[4] is not None
               else not any(c[3] for c in claims))
    if cited != required or not rate_ok or owner.checks.text(h,sources[0]) != k["target"]:
        return "b"
    return "c" if owner.checks.text(h,addr) == k["unit"] else "f"


def score(histories, keys, records, variants):
    data = {}
    pairs = [i//2 for i in range(0,len(keys),2) if all(k["answer"] is not None
             and k["other_answer"] is not None for k in keys[i:i+2])]
    for policy in ("review","local","event","filtered"):
        results = {}
        base = owner.score(histories,keys,records,policy)
        old = set(base["both_sources"])
        for arm in checks.ARMS:
            grades = "".join(outcome(*row,policy,arm) for row in
                             zip(histories,keys,records,variants,strict=True))
            total = Counter(grades)
            hits = {i for i,c in enumerate(grades) if c=="c"}
            if arm == "token":
                require(hits == old and total["x"] == base["extra"] and total["w"] == base["wrong"],
                        "changed prior grade")
            results[arm] = dict(outcomes=grades, counts=dict(total), strict=len(hits),
                                questions=total["a"]+total["u"], extra=total["x"],
                                losses=sorted(old-hits), gains=sorted(hits-old),
                                pairs=[p for p in pairs if grades[2*p:2*p+2]=="cc"])
        data[policy]=results
    return dict(eligible=pairs, policies=data)


def read_verified(keys, second):
    for a,b in zip(keys,second,strict=True):
        require(all(a[k]==b[k] for k in ("answer","other_answer","unit","target","other",
                                         "target_source","other_source","rate_source")),
                "reference disagreement")
    return keys
