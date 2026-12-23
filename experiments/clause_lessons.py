"""Training turns about who did or will do how much of an active task.

Predict 3,800 to 3,900 distinct masked allocations and over 1,300 controls,
with equal counts of each owner in each position. Reversing the pronouns
alone should force at least 1,900 errors for a person-blind reader. Expect
better transfer to paired verb clauses than to clauses with an intervening
speaker or a count in the middle. New arithmetic and changes to the whole
problem still belong to the original problem solver.
"""
from random import Random
import re

from portion_lessons import _OTHER, _PARTNER, _SCENES, _USER


# Past, past participle and progressive of the activities in _SCENES.
_FORMS = {
    "string": ("strung", "strung", "stringing"),
    "sew": ("sewed", "sewn", "sewing"),
    "launch": ("launched", "launched", "launching"),
    "mount": ("mounted", "mounted", "mounting"),
    "hem": ("hemmed", "hemmed", "hemming"),
    "print": ("printed", "printed", "printing"),
    "pitch": ("pitched", "pitched", "pitching"),
    "ship": ("shipped", "shipped", "shipping"),
    "test": ("tested", "tested", "testing"),
    "restring": ("restrung", "restrung", "restringing"),
    "assemble": ("assembled", "assembled", "assembling"),
    "lay": ("laid", "laid", "laying"),
    "lash together": ("lashed together", "lashed together", "lashing together"),
    "frame": ("framed", "framed", "framing"),
    "restore": ("restored", "restored", "restoring"),
    "true": ("trued", "trued", "truing"),
    "complete": ("completed", "completed", "completing"),
    "sort": ("sorted", "sorted", "sorting"),
    "build": ("built", "built", "building"),
    "weave": ("wove", "woven", "weaving"),
    "present": ("presented", "presented", "presenting"),
    "embroider": ("embroidered", "embroidered", "embroidering"),
    "refit": ("refitted", "refitted", "refitting"),
    "host": ("hosted", "hosted", "hosting"),
    "sand": ("sanded", "sanded", "sanding"),
    "install": ("installed", "installed", "installing"),
    "fasten": ("fastened", "fastened", "fastening"),
    "unload": ("unloaded", "unloaded", "unloading"),
    "swim": ("swam", "swum", "swimming"),
    "lead": ("led", "led", "leading"),
}


def _predicates(verb):
    """An activity and a shorter way to refer to the same work."""
    past, done, ongoing = _FORMS[verb]
    return (
        (verb, "handle"),
        (past, "did"),
        ("have "+done, "have done"),
        ("will "+verb, "will take"),
        ("'ll "+verb, "'ll do"),
        ("plan to "+verb, "plan to handle"),
        ("will be "+ongoing, "will be doing"),
        ("ended up "+ongoing, "ended up doing"),
    )


def _clause(person, predicate, n, unit):
    space = "" if predicate.startswith("'") else " "
    return f"{person.subject}{space}{predicate} {n}{unit}"


def _start(text):
    return text[:1].upper()+text[1:]


def _pass(text):
    return text, "pass", ("ignore",)*len(re.findall(r"\d+", text))


def _pairs(i, s, verb, a, b, c, p, q):
    """Vary the length and form of each side independently of who goes first."""
    links = (p.link, q.link)
    for j, (work, short) in enumerate(_predicates(verb)):
        # Rotate where the activity is implicit and where its unit is missing.
        k = (i+j) % 4
        first = short if k == 0 else work
        second = short if k == 2 else work
        u = (i//4+j) % 4
        left = _clause(p, first, a, " "+s if u & 1 else "")
        right = _clause(q, second, b, " "+s if u & 2 else "")
        join = (" and ", ", while ", " and ", ", whereas ")[(i//2+j) % 4]
        pair = left+join+right
        speaker = (p, q)[(i+j) % 2]
        intro = (f"According to {speaker.possessive} notes,", "For this job,",
                 f"As {speaker.subject} said,", "Suppose")[u]
        aside = (f"as {speaker.subject} mentioned", f"as {speaker.subject} recall",
                 f"as {speaker.subject} suggested", "as we agreed")[k]
        background = (f"according to page {c} of the schedule", f"on day {c}",
                      f"as it says on line {c}", f"for round {c}")[(i+2*j) % 4]
        follow = (_start(right), "Meanwhile, "+right, "For the rest, "+right,
                  "After a short break, "+right)[(i//3+j) % 4]

        yield f"{pair}.", "allocate", links
        yield f"{intro} {pair}.", "allocate", links
        yield f"{left}, {aside}, and {right}.", "allocate", links
        yield f"{left}. {follow}.", "allocate", links
        yield f"Out of the {a+b} {s}, {pair}.", "allocate", ("ignore",)+links
        yield (f"{left}, and {background}, {right}.",
               "allocate", (p.link, "ignore", q.link))
        yield f"{pair}, making {a+b} {s} in all.", "allocate", links+("ignore",)
        yield f"{left} rather than {c}, and {right}.", "allocate", (p.link, "ignore", q.link)

        # Reuse the very same claims when the speaker doubts the assignment
        # or gives a new arithmetic problem about the input quantities.
        doubt = (
            f"I might be wrong. {_start(pair)}. Or do I have us backwards?",
            f"I'm not sure whether {left} and {right}, or vice versa.",
            f"Either {left} or {right}. I don't know which.",
            f"My guess is that {pair}. I might be mixing us up.",
        )[(i//3+j) % 4]
        yield doubt, "unclear", ("ignore", "ignore")
        problem = (
            f"Let's compare counts. {_start(pair)}. What is the difference?",
            f"New problem. {_start(pair)}. How many {s} does that add up to?",
            f"In a different job, {pair}. How many {s} are left out of {a+b+c}?",
            f"Another example. {_start(pair)}. What fraction of the {a+b} {s} is {p.independent}?",
        )[(i+3*j) % 4]
        yield _pass(problem)


def _contrasts(s, out, verb, a, b, c, p, q, name):
    past, _, _ = _FORMS[verb]
    for raw in (
        f"{p.subject} and {q.subject} together {past} {a} {s}.",
        f"{p.subject} and {q.subject} each agreed to {verb} {b} {s}.",
        f"{p.subject} told {q.obj} that {name} would {verb} {c} {s}.",
        f"{p.subject} didn't {verb} {b} {s} and neither did {q.subject}.",
    ):
        yield raw, "unclear", ("ignore",)
    for raw in (
        f"{p.subject} have {a} {out} and {q.subject} have {b} to spare. Can we {verb} {c} {s}?",
        f"{p.subject} counted {a} {out} and {q.subject} counted {b} for the {s} we {past}.",
        f"{p.subject} said we should {verb} {a} {s} in all. Change the total to {b}.",
        f"{p.subject} wrote down the wrong rate. We use {a} {out} for every {b} {s} we {verb}.",
    ):
        yield _pass(raw)


def lessons():
    """Yield matched sets in the field order used by portion_fit.examples."""
    rng = Random(87613)
    for i, (s, out, verb) in enumerate(_SCENES):
        a, b, c = rng.sample(range(2, 50), 3)
        name = _OTHER[i % len(_OTHER)]
        for p, q in ((_USER, _PARTNER), (_PARTNER, _USER)):
            for text, action, links in (
                *_pairs(i, s, verb, a, b, c, p, q),
                *_contrasts(s, out, verb, a, b, c, p, q, name),
            ):
                yield _start(text), s, out, action, links
