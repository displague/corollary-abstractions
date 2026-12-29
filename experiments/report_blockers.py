"""ADR 0223. What stops the shared session reading a report.

Each lost report is reworded one blocker at a time, by hand. A blocker is
confirmed when the amounts the question needs are read once every listed
blocker is reworded, and are still not read when any one of them is left.

    python experiments/report_blockers.py experiments/rust_executor/target/release/ordinary.exe
"""
from collections import Counter, defaultdict
from itertools import combinations
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CLASS, NOUN, NUMBER, ASIDE, CHANGE = "wrong word class", "item left out", "number word", \
    "unread clause beside it", "part, change or correction"
OUTER, MARK, OTHER = "amount inside another phrase", "missing apostrophe or comma", "other wording"

# (set, conversation): numbers lost, then (blocker, old words, new words).
LOST = {
    ("totals", "t06-plants"): ([13], [(NUMBER, "a couple of ferns, exactly two", "2 ferns")]),
    ("totals", "t07-cupcakes"): ([42, 18], [(ASIDE, ", no cupcake got both", "")]),
    ("totals", "t10-mugs"): ([26, 5, 18], [(NOUN, "Office mug census: thirteen in the cupboard, eight in the dishwasher, and five abandoned", "There are thirteen mugs in the cupboard, eight mugs in the dishwasher, and five mugs")]),
    ("totals", "t13-shirts"): ([20, 5], [(NUMBER, "a dozen", "twelve"), (NOUN, "three more", "three shirts")]),
    ("totals", "x02-nested"): ([20], [(CHANGE, "10 of those 30 are", "There are 10 screws")]),
    ("totals", "x03-eaten"): ([6], [(CHANGE, "4 of them", "4 yoghurts"), (CLASS, "Since then", "Today")]),
    ("totals", "x05-guess"): ([16], [(OTHER, "I know there", "There"), (ASIDE, "My flatmate reckons there might be around 8 more in the basement but hasn't looked.", "")]),
    ("claims", "x01-updated"): ([7], [(CHANGE, "3 of them", "3 muffins")]),
    ("claims", "x02-plan"): ([4], [(ASIDE, "I'm planning to buy 6 new chairs next month. ", ""), (NOUN, "have 4", "have 4 chairs")]),
    ("claims", "x03-guess"): ([8], [(ASIDE, "there's maybe 40 or 50 marbles in that jar, not really sure. and 8 dice", "there are 8 dice")]),
    ("claims", "x04-neighbor"): ([2], [(OTHER, " of my own", "")]),
    ("claims", "x07-correction"): ([52], [(CHANGE, "sorry, typo, I meant 52 candles", "the box has 52 candles")]),
    ("claims", "x08-subset"): ([12, 7], [(CHANGE, "5 of those are succulents", "5 succulents in the hall")]),
    ("forms", "p01-pantry"): ([11], [(CLASS, "just did a pantry check", "just checked the pantry")]),
    ("forms", "p03-desk"): ([2], [(MARK, "theres", "there are"), (OUTER, "a stack of 8 plates", "8 plates")]),
    ("forms", "p04-kidsart"): ([4, 7], [(CLASS, "drew", "painted")]),
    ("forms", "p06-commute"): ([3], [(OTHER, "walked to work 3 times", "walked 3 miles"), (OTHER, "rode the bus twelve times", "rode twelve buses"), (OTHER, "cycled twice", "rode 2 bikes")]),
    ("forms", "p07-bakery"): ([15], [(NUMBER, "two dozen", "24")]),
    ("forms", "p08-library"): ([2], [(ASIDE, " My partner returned them... no wait, not yet, they're still on the shelf.", "")]),
    ("forms", "p09-fishtank"): ([6], [(OTHER, "its got", "the tank has")]),
    ("forms", "p12-stamps"): ([17], [(OUTER, "My grandad left me a tin with 62 foreign stamps in it; there was also an envelope holding seventeen old coins", "The tin has 62 foreign stamps; the envelope has seventeen old coins")]),
    ("forms", "t03-emails"): ([68], [(NOUN, "tuesday it was twenty-seven. wednesday only 9, meetings all day", "tuesday I answered twenty-seven emails. wednesday I answered 9 emails")]),
    ("forms", "t04-knitting"): ([8], [(ASIDE, "my neighbour dropped round and ", ""), (ASIDE, "plus two pairs of mittens, so that's 2 pairs", "plus two mittens")]),
    ("forms", "t09-moving"): ([22, 13], [(OTHER, "Also 2 suitcases", "We've also filled 2 suitcases")]),
    ("forms", "t10-run"): ([20], [(CLASS, "did 6 laps before breakfast", "ran 6 laps in the morning"), (NOUN, "I squeezed in another 10, then 4 more before bed", "I ran 10 laps, then 4 laps in the evening")]),
    ("forms", "x01-changed"): ([6], [(CHANGE, "update: two of them died in the frost and i threw them out", "two plants died")]),
    ("forms", "x02-guess"): ([4], [(ASIDE, "There's maybe around 50 paperclips in that drawer, haven't counted. And exactly", "There are exactly")]),
    ("forms", "x03-plan"): ([3], [(ASIDE, " I'm planning to buy 6 more next week.", "")]),
    ("forms", "x05-neighbour"): ([2, 7], [(CLASS, "I own", "I have"), (OTHER, "his 5 bikes", "5 bikes")]),
    ("forms", "x07-correction"): ([5], [(CHANGE, "Sorry, typo, it was 5 pizzas", "We ordered 5 pizzas"), (OTHER, "Also 24 cans of soda", "We also ordered 24 cans of soda")]),
    ("elimination", "terse_packing"): ([10], [(MARK, "6 shirts 4", "6 shirts, 4")]),
    ("elimination", "chatty_bake_sale"): ([24, 36], [(CLASS, "bake sale", "school fair")]),
    ("elimination", "marbles_colours"): ([15, 50], [(NOUN, "My son counted his marbles tonight: 27 green, 15 clear and 8 red", "My son counted 27 green marbles, 15 clear marbles and 8 red marbles")]),
    ("elimination", "office_chairs"): ([7], [(NOUN, "7 more", "7 chairs")]),
    ("elimination", "farmers_market"): ([8, 12], [(NUMBER, "a dozen", "12")]),
    ("elimination", "neighbour_ownership"): ([3], [(CLASS, "I own", "I have"), (NUMBER, "a couple of", "2")]),
}


def reports(key):
    data = json.loads((HERE/f"{key[0]}_blind.json").read_text(encoding="utf-8"))["fresh"]
    _, turns, keys = next(r for r in data if r[0] == key[1])[:3]
    out = []
    for turn, want in zip(turns, keys):
        if want is not None:
            turn = turn[:turn.find("How many")] if turn.find("How many") > 0 else ""
        out.append(turn.strip())
    return [t for t in out if t]


def reword(turns, changes):
    text = "\n".join(turns)
    for _, old, new in changes:
        if text.count(old) != 1:
            raise ValueError((old, text))
        text = text.replace(old, new)
    return [t.strip() for t in text.split("\n") if t.strip()]


def main():
    exe, plan, asked = os.path.abspath(sys.argv[1]), [], []
    for key, (numbers, blockers) in LOST.items():
        turns = reports(key)
        plan.append((key, "all", None, reword(turns, blockers)))
        plan.append((key, "none", None, turns))
        if len(blockers) > 1:
            plan += [(key, "left", b[0], reword(turns, [x for x in blockers if x is not b])) for b in blockers]
    text = "".join("reset\n" + "\n".join(p[3]) + "\n" for p in plan)
    done = subprocess.run([exe], input=text, capture_output=True, encoding="utf-8")
    lines, at, read = [json.loads(x) for x in done.stdout.splitlines()], 0, {}
    for n, (key, kind, blocker, turns) in enumerate(plan):
        last = lines[at+len(turns)]
        at += 1 + len(turns)
        held = [c["value"] for c in (last["evidence"].get("tally") or {}).get("claims", ())]
        reach = set(held)
        for size in (2, 3, 4):
            reach |= {sum(c) for c in combinations(held, size)}
        reach |= {abs(a - b) for a, b in combinations(held, 2)}
        read[n] = (held, [k for k in LOST[key][0] if k in reach])
    if at != len(lines):
        raise ValueError("The session stopped early")
    tally = defaultdict(Counter)
    for key, (numbers, blockers) in LOST.items():
        mine = {n: p for n, p in enumerate(plan) if p[0] == key}
        full = next(read[n] for n, p in mine.items() if p[1] == "all")
        none = next(read[n] for n, p in mine.items() if p[1] == "none")
        left = [(p[2], read[n][1]) for n, p in mine.items() if p[1] == "left"]
        kinds = sorted({b[0] for b in blockers})
        print(key[0][:5], key[1], numbers, "| as written", none[0], "| reworded", full[0],
              "READ" if full[1] == numbers else "STILL LOST", "|", " + ".join(kinds),
              "| not needed:" if any(r == numbers for _, r in left) else "",
              ", ".join(b for b, r in left if r == numbers))
        for kind in kinds:
            row = tally[kind]
            row["numbers"] += len(numbers)
            row["conversations"] += 1
            row["alone"] += len(numbers)*(len(kinds) == 1 and full[1] == numbers)
            row[key[0]] += 1
    for kind, row in sorted(tally.items(), key=lambda x: -x[1]["numbers"]):
        authors = sum(row[s] > 0 for s in ("totals", "claims", "forms", "elimination"))
        print(f"{kind:32} numbers {row['numbers']:2} alone {row['alone']:2} conversations {row['conversations']:2} authors {authors}")
    print("numbers", sum(len(v[0]) for v in LOST.values()), "conversations", len(LOST))
    answers(exe)


def answers(exe):
    """Reword the report only, then ask the author's own questions."""
    first = {CLASS, NOUN, NUMBER}
    plan = []
    for key, (numbers, blockers) in LOST.items():
        data = json.loads((HERE/f"{key[0]}_blind.json").read_text(encoding="utf-8"))["fresh"]
        _, turns, keys = next(r for r in data if r[0] == key[1])[:3]
        joined = "\n".join(turns)
        for _, old, new in blockers:
            joined = joined.replace(old, new)
        plan.append((key, [t or "ok" for t in joined.split("\n")], keys, {b[0] for b in blockers} <= first))
    text = "".join("reset\n" + "\n".join(p[1]) + "\n" for p in plan)
    done = subprocess.run([exe], input=text, capture_output=True, encoding="utf-8")
    lines, at, total = [json.loads(x) for x in done.stdout.splitlines()], 0, Counter()
    for key, turns, keys, easy in plan:
        for want, reply in zip(keys, lines[at+1:at+1+len(turns)]):
            if want in LOST[key][0]:
                m = re.search(r"(?:that.s|comes to|gives) (\d+)", reply["text"])
                got = int(m[1]) if m and reply["kind"] == "answer" else None
                verdict = "none" if got is None else "right" if got == want else "wrong"
                total["all", verdict] += 1
                total["first three causes only", verdict] += easy
        at += 1 + len(turns)
    if at != len(lines):
        raise ValueError("The session stopped early")
    print("own questions, report reworded:", dict(total))


if __name__ == "__main__":
    main()
