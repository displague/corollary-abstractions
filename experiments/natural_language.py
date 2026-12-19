"""Common, deterministic English cues for all scaling policies.

Names, amounts, morphology and formula applicability are external. No cue
contains the identity of an input or the size of a proposed change.
"""

from dataclasses import dataclass
from fractions import Fraction
import re

from scale_reader import Clarify, Reading, VERBS


WORDS = {
    "HOLD": "keep keeps keeping hold holds holding held kept leaving leave remains remain stays stay maintain maintaining",
    "FIX": "fixed steady constant unchanged alone same untouched identical still stable",
    "NOT": "not never without except",
    "DROP": "ignore ignoring disregard disregarding forget forgetting discard excluding exclude scratch cancel abandon drop skip rejected",
    "INSTEAD": "ratherthan insteadof",
    "CORRECT": "actually correction meant sorry instead oops revise",
    "BUT": "but however whereas",
    "AND": "and while also simultaneously plus whilst then",
    "IF": "if when suppose assuming assume say imagine given whenever after once with as",
    "ASK": "what how which tell show find calculate determine predict where",
    "BE": "is are was were being gets get got has have had",
    "AUX": "will would should can could did does do might",
    "PREP": "to on for in about at by of from under into",
    "I": "i we you me us",
    "CHANGE": "affect affects impact effect happen happens changes change changed result become becomes respond varies vary scale scales",
}
CUE = {w: tag for tag, words in WORDS.items() for w in words.split()}
TAGS = dict(zip(("do", "does", "done", "doing"), ("F", "S", "P", "G")))
EXTRA = {
    "twice": ("F", 2), "half": ("F", Fraction(1, 2)), "thrice": ("F", 3),
    "twofold": ("S", 2), "threefold": ("S", 3), "fourfold": ("S", 4),
}
ALIASES = {
    "duration": "time", "travel time": "time", "travel distance": "distance",
    "length of the trip": "distance", "distance travelled": "distance",
    "distance traveled": "distance", "separation distance": "distance",
    "distance between them": "distance", "distance between the masses": "distance",
    "gravitational attraction": "gravitational force", "gravitational pull": "gravitational force",
    "gravity force": "gravitational force", "attraction": "gravitational force",
    "pull of gravity": "gravitational force", "electric potential difference": "voltage",
    "mass one": "first mass", "mass two": "second mass",
    "mass of the first object": "first mass", "mass of the second object": "second mass",
    "amount of substance": "moles", "solute amount": "moles",
    "volume of the solution": "volume", "mole count": "moles",
    "ke": "kinetic energy", "speed of the object": "speed",
    "wide": "width", "long": "length", "tall": "height",
}
SKIP = set("a an the its my your our this that it these those just only now all please really exactly much factor originally original new old".split())
DEC = r"(?:\d+(?:\.\d+)?|\.\d+)"
NUMBER = rf"(?:{DEC}(?:/\d+)?)"
UP = r"(?:rais\w*|grow\w*|increas\w*|boost\w*|up|add\w*|ris\w*|gain\w*|expand\w*|go(?:es)? up)"
DOWN = r"(?:reduc\w*|decreas\w*|drop\w*|shrink\w*|down|lower\w*|fall\w*|cut\w*|lose\w*|go(?:es)? down)"
PERCENT = re.compile(
    rf"(?:(?P<up>{UP})|(?P<down>{DOWN}))?(?:\s+by)?\s*(?P<num>{DEC})\s*(?:%|percent\b)"
    r"(?:\s+(?P<suffix>more|less|higher|lower|larger|smaller|longer|shorter|faster|slower|"
    r"bigger|wider|increase|decrease|reduction|drop|greater|extra|of))?"
)


@dataclass(frozen=True)
class Question:
    output: str
    tokens: tuple[str, ...]
    names: dict[int, str]
    factors: dict[int, Fraction]

    def reading(self, links):
        if not links:
            raise Clarify("Which quantity should change, and by how much?")
        if not links.keys() <= self.factors.keys() or not set(links.values()) <= self.names.keys():
            raise Clarify("I couldn't match those changes to inputs.")
        changed = {self.names[j]: self.factors[i] for i, j in links.items()}
        if len(changed) != len(links):
            raise Clarify("I heard competing changes to one quantity. Which one should I use?")
        contrast = {"NOT", "DROP", "INSTEAD", "CORRECT"}.intersection(self.tokens)
        if len(links) < len(self.factors) and not contrast:
            raise Clarify("I couldn't account for every change. Which ones apply?")
        if len(links) == len(self.factors) and contrast and len(self.names) <= len(links):
            raise Clarify("Which change did you want to keep?")
        if set(self.names.values()) - changed.keys() and not (
                contrast or {"HOLD", "FIX"}.intersection(self.tokens)):
            raise Clarify("What happens to the other input? Should it stay fixed?")
        return Reading(self.output, changed)


def _normalize(text):
    if len(text) > 600:
        raise Clarify("Please ask one question at a time.")
    text = text.casefold().replace("’", "'").replace("×", "x")
    if re.search(r"\b(either|or|unknown|unspecified|unclear|unless|undecided|somehow|maybe)\b", text):
        raise Clarify("I need one definite scenario. Which change should I use?")
    text = re.sub(r"\b(?:won't|don't|doesn't|isn't|didn't|wasn't|wouldn't|can't)\b", " not ", text)
    text = re.sub(r"\b(?:what's|how's)\b", lambda m: m[0][:-2] + " is", text)
    text = re.sub(r"\b(\w+)'(?:s|ve|d|re|m|ll)\b", r"\1", text)
    text = re.sub(r"\b(?:not|without|no) chang(?:e|ing)(?: to| in)?\b", " fixed ", text)
    text = re.sub(r"\b(?:decided against|leave out|never mind|rule out)\b", " ignore ", text)
    text = text.replace("instead of", "insteadof").replace("rather than", "ratherthan")
    text = re.sub(r"\binstead(?=\s*(?:[.?!]|$))", "", text)
    text = re.sub(r"\b(?:cut|cutting|reduce|reducing) ((?:the )?[a-z ]{1,36}?) (?:in|by) half\b",
                  r"halve \1", text)
    text = re.sub(r"\b(?:cut|reduced) in half\b", "halved", text)
    text = re.sub(r"\b(?:both|the two) masses\b", "first mass and second mass", text)
    text = re.sub(r"\b(?:both|the two) charges\b", "first charge and second charge", text)
    text = re.sub(r"\b(?:gravity|gravitational) force\b", "gravitational force", text)
    text = re.sub(r"\b(?:an? )?(?:factor of )?one half\b", "half", text)
    for name, value in zip(("two", "three", "four", "five", "six", "ten"), (2, 3, 4, 5, 6, 10)):
        text = re.sub(rf"\b{name}(?= times\b|fold\b)", str(value), text)
    return text


def _amounts(text):
    """Replace explicit positive multipliers with local references."""
    values = []

    def ref(value, tag):
        if not 0 < value <= 1_000_000:
            raise Clarify("I need a positive scale factor up to a million.")
        values.append((tag, Fraction(value)))
        return f" @{len(values)-1} "

    def percent(m):
        amount = Fraction(m["num"]) / 100
        suffix = m["suffix"]
        if suffix == "of":
            return ref(amount, "F")
        if not (suffix or m["up"] or m["down"]):
            prefix = text[:m.start()]
            direction = re.search(rf"\b({UP}|{DOWN})(?:\s+[a-z]+){{1,5}}$", prefix)
            if not direction:
                raise Clarify("Should that percentage be added, removed, or used as the new level?")
            down = re.fullmatch(DOWN, direction[1])
        else:
            down = m["down"] or suffix in {"less", "lower", "smaller", "shorter", "slower",
                                         "decrease", "reduction", "drop"}
        return ref(1-amount if down else 1+amount, "S" if m["up"] or m["down"] else "F")

    if re.search(r"[@]|[-−]\s*\d|\d{10}|(?:times|twice|x)\s+(?:more|less)\b", text):
        raise Clarify("Use a positive multiplier, for example 'twice as much'.")
    text = PERCENT.sub(percent, text)
    text = re.sub(rf"\bfrom\s+({NUMBER})\s+to\s+({NUMBER})(?![\d./])",
                  lambda m: ref(Fraction(m[2]) / Fraction(m[1]), "S"), text)
    text = re.sub(rf"(?:\b(?:factor of|multiplied by|scaled by)\s+({NUMBER})|"
                  rf"({NUMBER})\s*(?:times\b|x\b|[- ]?fold\b)|\bx\s*({NUMBER})\b)",
                  lambda m: ref(Fraction(m[1] or m[2] or m[3]), "F"), text)
    if re.search(r"\d|[%/]", re.sub(r"@\d+", "", text)):
        raise Clarify("What multiplier or percentage change should I apply?")
    return text, values


def _entities(text, lexicon):
    names = {**ALIASES, **lexicon}
    for shape in ("circle", "rectangle", "triangle", "square", "sphere", "cube"):
        if re.search(rf"\b{shape}\b", text):
            if shape + " area" in names:
                names["area"] = names[shape + " area"]
            if shape + " volume" in names:
                names["volume"] = names[shape + " volume"]
    if "gravitational" in text or "gravity" in text:
        names["force"] = "gravitational force"
    return names


def _target(names, library, previous):
    def inputs(key):
        items = set(library[key].inputs)
        for child in library[key].inputs:
            if child in library:
                items.update(library[child].inputs)
        return items
    choices = [key for key in library if key in names and names - {key} <= inputs(key)]
    if len(choices) == 1:
        return choices[0]
    if previous and names <= inputs(previous):
        return previous
    if not choices:
        options = [name for name in library if names and names <= inputs(name)]
        if options:
            raise Clarify("Which result do you want to know about? Try " + " or ".join(options[:4]) + ".")
    raise Clarify("I need a result and its inputs from the same formula. Type 'laws' for examples.")


def _coordinate(items):
    """Expand a shared multiplier in 'double both A and B' and 'A and B double'."""
    cues = [key for key, _ in items]
    verbs = [i for i, k in enumerate(cues) if k in TAGS.values()]
    args = [i for i, k in enumerate(cues) if k == "Q"]
    if len(args) == 2 and len(verbs) == 1 and not set(cues).intersection(
            {"FIX", "HOLD", "DROP", "NOT", "INSTEAD", "CORRECT"}):
        a, b = args
        if cues[a+1:b] == ["AND"] and (verbs[0] < a or verbs[0] > b):
            i = verbs[0]
            return items[:min(i, a)] + [items[i], items[a], ("AND", None),
                                        items[i], items[b]] + items[max(i, b)+1:]
    return items


def scan(text, lexicon, library, previous=None):
    text = _normalize(text)
    if re.search(r"\b(?:twice|triple|double|half|halve|quadruple)\s+(?:more|less|as many more)\b", text):
        raise Clarify("Do you mean the new amount or the increase? Give a multiplier.")
    try:
        text, values = _amounts(text)
    except (ValueError, ZeroDivisionError) as error:
        if isinstance(error, Clarify):
            raise
        raise Clarify("I need positive amounts with nonzero denominators.") from error
    vocab = _entities(text, lexicon)
    pieces = re.findall(r"@\d+|[a-z]+|[.,;:!?—]", text)
    items = []
    i = 0
    while i < len(pieces):
        word = pieces[i]
        if word.startswith("@"):
            items.append(values[int(word[1:])])
        elif word in VERBS or word in EXTRA:
            if word in VERBS:
                form, factor = VERBS[word]
                items.append((TAGS[form], factor))
            else:
                form, factor = EXTRA[word]
                items.append((form, Fraction(factor)))
        elif word[0].isalpha():
            for size in range(min(6, len(pieces)-i), 0, -1):
                phrase = " ".join(pieces[i:i+size])
                if phrase in vocab:
                    items.append(("Q", vocab[phrase]))
                    i += size-1
                    break
            else:
                if word not in SKIP and word != "both":
                    items.append((CUE.get(word, "OTHER"), None))
        elif items and items[-1][0] != "SEP":
            items.append(("SEP", None))
        i += 1
    while items and items[-1][0] == "SEP":
        items.pop()
    names = {value for tag, value in items if tag == "Q"}
    output = _target(names, library, previous)
    items = _coordinate([("T", None) if t == "Q" and v == output else (t, v) for t, v in items])
    tokens = tuple(tag for tag, _ in items)
    args = {i: v for i, (tag, v) in enumerate(items) if tag == "Q"}
    factors = {i: v for i, (tag, v) in enumerate(items) if tag in TAGS.values()}
    if not args or not factors:
        raise Clarify(f"What changes should I apply to {', '.join(library[output].inputs)}?")
    if len(tokens) > 80 or len(factors) > 5:
        raise Clarify("Please give one scenario at a time.")
    if not set(tokens).intersection({"NOT", "DROP", "INSTEAD", "CORRECT"}):
        if len(factors) > len(set(args.values())):
            raise Clarify("There are competing changes. Which one should apply?")
        if len(args) > len(set(args.values())) and {"HOLD", "FIX"}.intersection(tokens):
            raise Clarify("One input occurs more than once. Is it fixed or changing?")
    return Question(output, tokens, args, factors)
