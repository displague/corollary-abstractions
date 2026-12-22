"""More negative training examples. Keep uncertainty out of exact session memory."""

from random import Random

from concepts import LIMIT, tokenize


def examples():
    rng = Random(4808)
    pick = rng.choice
    rows = {}
    for _ in range(5000):
        lead = pick(("", "", "in this game ", "today ", "for now ", "in our setup, ",
                     "well, ", "also ", "to be clear, ", "okay, ", "here ", "usually "))
        noun = pick(("a ziv", "each ziv", "our ziv", "one ziv", "the ziv"))
        amount = pick(("about", "around", "roughly", "perhaps", "nearly", "approximately",
                       "almost", "maybe", "something like", "more or less", "at least"))
        verb = pick(("holds", "fits", "takes", "can hold", "has room for", "has space for"))
        modal = pick(("might", "could", "may", "should", "would", "will probably",
                      "probably could", "used to", "will", "seems to", "doesn't"))
        fact = f"{noun} {verb} 7 pebs"
        values = pick(("7, 7 and 7 pebs", "7 pebs and 7 pebs", "7, 7, 7 and 7 pebs"))
        report = pick((f"my zivs have {values}", f"there are {values} in the zivs",
                       f"my 3 zivs contain {values}",
                       "my zivs have 7 pebs in the third, 7 in the second and 7 in the first",
                       "of my zivs the second has 7 pebs and the first has 7"))
        text = pick((
            f"{noun} {verb} {amount} 7 pebs", f"{noun} {modal} hold 7 pebs",
            f"{noun} {modal} fit 7 pebs", f"{noun} is a box for {amount} 7 pebs",
            f"i think {fact}", f"maybe {fact}", f"i was told {fact}", f"can you check if {fact}",
            f"could you confirm that {fact}", f"i heard that {fact}", f"i guess {fact}",
            f"imagine {report}", f"is it possible that {report}", f"if {report}, which qualify",
            f"could you check whether {report}", f"i'm guessing {report}", f"my friend says {report}",
            f"i want the zivs to have {values}", f"the zivs should contain {values}",
            f"my zivs {modal} hold {values}", f"i plan to put {values} in my zivs",
            f"i might put {values} into my zivs", f"i will put {values} in those zivs",
            f"the picture shows {values} beside my zivs", f"i found {values} near the zivs",
            f"the label reads '{report}'", f"did someone tell you {report}",
            f"she asked whether {report}", f"i didn't mean that {report}",
            f"i'm not saying {report}", f"don't assume {report}", f"my zivs hold {amount} {values}",
        ))
        t = tokenize(lead + text + pick(("", ".", ".", "?")))
        if len(t) <= LIMIT:
            rows[t] = ("pass", ("none",)*len(t))
    return [(t, *row) for t, row in rows.items()]
