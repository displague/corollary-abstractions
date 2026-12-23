"""Contrastive training-only modifications for the deferred reader. No inference imports."""
from random import Random

import deferred_reader as r


def expand(rows, units_list, names, label):
    """Preserve literal and unit supervision through filler and counterfactual edits."""
    rng = Random(5399)
    prefixes = ("", "on the docks", "well", "for this run", "when we checked",
                "this spring", "back in the shop", "in our room", "this time")
    tails = ("", "at the store", "during the day", "in the end", "on the trip",
             "for this project", "at that speed", "before work", "after lunch")
    activities = ("hired", "will build", "tied", "harvested", "ordered", "will finish",
                  "made", "will use", "needed", "checked in", "sold", "received",
                  "signed up for", "paid for", "took", "prepared", "picked up")
    for i in range(2200):
        x, y = rng.sample(units_list, 2)
        a, b = rng.sample(names, 2)
        m, n, k = rng.sample(range(2, 110), 3)
        left, right = rng.choice(prefixes), rng.choice(tails)
        verb = rng.choice(activities)
        who, tag = rng.choice(((a, a), ("I", "user"), ("we", "group")))
        variant = i % 11
        units = (x, y)
        if variant < 3:
            body = f"{who} {verb} {m} {x}"
            action, roles = "hold", [tag]
            if variant:
                other = rng.choice(("", x))
                body += f" and {b} {verb} {n} {other}"
                roles.append(b)
            elif rng.random() < .5:
                body = f"{who} actually {verb} {m} {x}"
        elif variant == 3:
            body = f"{a} has {m} {x} but {b} only has {n}. All those {x} are going together."
            action, roles = "hold", [a, b]
        elif variant == 4:
            body = f"{who} {verb} {m} {x}"
            body = rng.choice(("suppose ", "if ", "I doubt ", "I only imagined ",
                               "I don't know if ", "what if ", "it isn't true that "))+body
            action, roles = "skip", ["other"]
        elif variant == 5:
            body = rng.choice(("actually ", "correction ", "I was mistaken. ", "the new figure is that "))
            body += f"{who} {verb} {m} {x}"
            action, roles = "revise", [tag]
        elif variant == 6:
            body = f"the corrected count is {m} {x} for every {n} {y}"
            action, roles = "replace_pair", ["term", "term"]
            if rng.random() < .65:
                body += f" with {k} {y} as before"
                roles.append("other")
        elif variant < 10:
            adj = rng.choice(("", "red", "colored", "plastic", "regular", "new"))
            modifier = rng.choice(("", "of grain", "of water", "of fabric"))
            join = rng.choice(("require", "in exchange for", "earn", "per", "for",
                               "cost", "contain", "represent", "take", "need", "produce"))
            body = f"{m} {adj} {x} {modifier} {join} {n} {y} {modifier}"
            units = ()
            action, roles = "pair", ["term", "term"]
        else:
            body = f"how many {y} would {who} need for those {x}?"
            action, roles = "ask:"+tag, []
        raw = " ".join((left, body, right)).strip()
        line = r.scan(raw, units)
        if line and len(line.numbers) == len(roles):
            if action == "skip":
                yield line, r.ACTIONS.index(action), [-100]*r.WIDTH
            else:
                yield label(line, action, roles, (y,) if variant == 10 else (x, y))

    for line, action, tags in rows:
        if r.ACTIONS[action] == "skip":
            yield line, action, [-100]*r.WIDTH
        else:
            yield line, action, tags
