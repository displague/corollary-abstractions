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
    "DROP": "ignore ignoring disregard disregarding forget forgetting discard excluding exclude scratch cancel abandon skip rejected",
    "INSTEAD": "ratherthan insteadof",
    "CORRECT": "actually correction meant sorry instead oops revise wait",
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
    "far apart": "distance", "apart": "distance", "farther apart": "distance",
    "length of time": "time", "trip time": "time", "trip distance": "distance",
    "number of moles of solute": "moles", "amount of time": "time",
    "speed of the cart": "speed", "light path": "path length",
    "distance between the charges": "distance", "amount in moles": "moles",
    "length of the path": "path length", "absorption": "absorbance",
    "space between": "distance", "distance apart": "distance",
    "as far": "distance", "as far apart": "distance",
    "how fast": "speed", "how much faster": "speed", "how much slower": "speed",
    "how dense": "density", "how much denser": "density",
    "how concentrated": "molarity",
}
SKIP = set("a an the its my your our this that it these those just only now all please really exactly much factor originally original new old".split())
DEC = r"(?:\d+(?:\.\d+)?|\.\d+)"
NUMBER = rf"(?:{DEC}(?:/\d+)?)"
UP = r"(?:rais\w*|grow\w*|increas\w*|boost\w*|up|add\w*|ris\w*|gain\w*|expand\w*|go(?:es)? up)"
DOWN = r"(?:reduc\w*|decreas\w*|drop\w*|shrink\w*|down|lower\w*|fall\w*|fell|cut\w*|los(?:e|t|ing)\w*|go(?:es)? down)"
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
    inherited: bool = False
    mentioned: frozenset[str] = frozenset()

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
    text = re.sub(r"\b(?:the )?first of (?:those|them|the two)\b", "former", text)
    text = re.sub(r"\b(?:the )?second of (?:those|them|the two)\b", "latter", text)
    if re.search(r"\bfixed and (?:also |then )?(?:(?:double|halve|triple) (?:it|that)|cut in half)\b", text):
        raise Clarify("Is that input fixed or changing?")
    if re.search(r"\b(?:other (?:route|one)|other (?:doubles?|halves?|triples?)|"
                 r"half again|one of the two|a few percent|a little more|somewhat)\b", text):
        raise Clarify("Which change should I use? Please give the final amount for each input.")
    text = re.sub(r"\b(?:sticking with|stuck with|stick with) (?:my |the |our )?(?:usual|old|original)\b",
                  "keep the same", text)
    text = re.sub(r"\b(?:its|the|our|my) current (?=width|length|radius|volume|mass|speed|height)\b",
                  "original ", text)
    text = re.sub(r"\b(first|second) (?:positive|negative|point) charge\b", r"\1 charge", text)
    text = re.sub(r"\b(?:one|a) and a half\b", "1.5", text)
    text = re.sub(r"\b(?:a|one) fifth\b", "1/5", text)
    text = re.sub(r"\b(more or less|stronger or weaker|larger or smaller|higher or lower)\b", "much", text)
    if re.search(r"\b(former|latter|(?:first|second) (?:one|option|change))\b", text):
        text = re.sub(r"\b(either|or)\b", " ", text)
    if re.search(r"\b(either|or|unknown|unspecified|unclear|unless|undecided|somehow|maybe|"
                 r"whether|conflict\w*|disagree\w*|different|forgot|missed|a bit|a little|"
                 r"shortened|larger volume|some amount|don't know|can't remember|"
                 r"instructions? says? .+other says?)\b", text):
        raise Clarify("I need one definite scenario. Which change should I use?")
    text = re.sub(r"\b(?:won't|don't|doesn't|isn't|didn't|wasn't|wouldn't|can't)\b", " not ", text)
    text = re.sub(r"\b(?:what's|how's)\b", lambda m: m[0][:-2] + " is", text)
    text = re.sub(r"\b(\w+)'(?:s|ve|d|re|m|ll)\b", r"\1", text)
    text = re.sub(r"\b(?:not|without|no) chang(?:e|ing)(?: to| in)?\b", " fixed ", text)
    text = re.sub(r"\bif (?:it )? *(?:does )? *not\s*,\s*(?=how\b)", "", text)
    text = re.sub(r"\b(?:settled on|changed my mind to|make that|on second thought)\b", "actually", text)
    text = re.sub(r"\b(?:stick to|stay with|keep to|leave at)\b", "keep", text)
    text = re.sub(r"\b(?:rectangular|triangular|circular|spherical|cubical)\b",
                  lambda m: {"rectangular": "rectangle", "triangular": "triangle",
                             "circular": "circle", "spherical": "sphere", "cubical": "cube"}[m[0]], text)
    text = re.sub(r"\bround\b", "circle", text)
    text = re.sub(r"\b(?:floor space|square footage|areas)\b", "area", text)
    text = re.sub(r"\b(?:slow(?:s|ed|ing)? down|decelerates)\b", "speed decreases", text)
    text = re.sub(r"\bspeed(?:s|ing|ed) up\b", "speed increases", text)
    text = re.sub(r"\b(?:a|one) quarter\b", "1/4", text)
    text = re.sub(r"\b(?:a|one) third\b", "1/3", text)
    text = re.sub(r"\btwo thirds\b", "2/3", text)
    text = re.sub(r"\bthree quarters\b", "3/4", text)
    text = re.sub(r"\b(?:shav\w*|tak\w*|took|cut\w*) (\d+/\d+|half|\d+%) off\b",
                  r"reduce by \1", text)
    text = re.sub(r"\badd(?:ed|ing)? (\d+/\d+|half) to\b", r"increase by \1", text)
    text = re.sub(r"\b(\d+/\d+|half) (farther|further) apart\b",
                  r"increase distance by \1", text)
    text = re.sub(r"\b(?:farther|further) apart by (\d+/\d+|half)\b",
                  r"increase distance by \1", text)
    text = re.sub(r"\b(\d+(?:\.\d+)?%) (?:farther|further) apart\b", r"\1 more distance", text)
    text = re.sub(r"\b(\d+(?:\.\d+)?%) closer (?:to each other|together)\b", r"\1 less distance", text)
    if re.search(r"\b(?:slightly|considerably) (?:longer|shorter|wider|narrower|faster)\b", text):
        raise Clarify("How large is the change?")
    text = re.sub(r"\b(?:just|only) (?:the )?(former|first one|first option|first change)\b", "former", text)
    text = re.sub(r"\b(?:just|only) (?:the )?(latter|second one|second option|second change)\b", "latter", text)
    text = re.sub(r"\b(?:decided against|leave out|never mind|rule out)\b", " ignore ", text)
    text = text.replace("instead of", "insteadof").replace("rather than", "ratherthan")
    text = re.sub(r"\binstead(?=\s*(?:[.?!]|$))", "postinstead", text)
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
        if not (m["up"] or m["down"]) and suffix in {None, "of"}:
            prefix = text[:m.start()]
            if re.search(r"\bto$", prefix) or (suffix == "of" and "by" not in m[0]):
                return ref(amount, "F" if suffix else "S")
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
    # Keep the direction of a comparative adjective and the quantity it names.
    for adjective, dimension in (("wider", "width"), ("narrower", "width"),
                                 ("faster", "speed"), ("slower", "speed"),
                                 ("longer", "length"), ("shorter", "length"),
                                 ("taller", "height")):
        if dimension == "length" and not re.search(r"\b(?:rectangle|prism)\b", text):
            continue
        if dimension not in text:
            rel = "less" if adjective in {"narrower", "slower", "shorter"} else "more"
            text = re.sub(rf"(%|percent) {adjective}\b", rf"\1 {rel} {dimension}", text)
    text = PERCENT.sub(percent, text)
    text = re.sub(rf"\b({NUMBER}) (?:less|more)\b",
                  lambda m: ref(1 + (-1 if "less" in m[0] else 1)*Fraction(m[1]), "F"), text)
    def fractional_delta(m):
        sign = -1 if re.fullmatch(DOWN, m[1]) else 1
        return m[2] + ref(1 + sign * Fraction(m[3]), "S")
    text = re.sub(rf"\b({UP}|{DOWN})((?: [a-z]+){{0,4}}) by (\d+/\d+|half)\b",
                  lambda m: fractional_delta(m) if m[3] != "half" else
                  m[2]+ref(Fraction(1 if re.fullmatch(DOWN, m[1]) else 3, 2), "S"), text)
    text = re.sub(r"\b\d+/\d+\b(?!\s+times)", lambda m: ref(Fraction(m[0]), "F"), text)
    text = re.sub(rf"\bfrom\s+({NUMBER})\s+to\s+({NUMBER})(?![\d/]|[.]\d)",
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
    if "radius" in text and "area" in text and "sphere" not in text and "area" not in names:
        names["area"] = "circle area"
    if "gravitational" in text or "gravity" in text:
        names["force"] = "gravitational force"
    return names


class MissingResult(Clarify):
    """The next turn can supply just the name of the requested result."""


def _target(names, library, previous):
    def inputs(key):
        items = set(library[key].inputs)
        for child in library[key].inputs:
            if child in library:
                items.update(library[child].inputs)
        return items
    if previous and len(names) == 1 and names <= inputs(previous):
        return previous
    choices = [key for key in library if key in names and names - {key} <= inputs(key)]
    if len(choices) == 1:
        return choices[0]
    if previous and names and names <= inputs(previous):
        return previous
    if not choices:
        options = [name for name in library if names and names <= inputs(name)]
        if options:
            raise MissingResult("Which result do you want to know about? Try " + " or ".join(options[:4]) + ".")
    raise Clarify("I need a result and its inputs from the same formula. Type 'laws' for examples.")


def resolve_references(items):
    """Apply explicit edits before masking. Match repeated names by identity.

    Only edit a previous assignment when its argument is unambiguous by
    order. Keep ordinary attachment and local exclusions for each policy.
    """
    tags = [t for t, _ in items]
    verbs = [i for i, t in enumerate(tags) if t in TAGS.values()]
    nouns = [i for i, t in enumerate(tags) if t == "Q"]
    if not nouns or not verbs:
        raise Clarify("Which input should change, and by how much?")
    if "former" in tags or "latter" in tags:
        if len(verbs) != 2 or len(nouns) != 2 or ("former" in tags and "latter" in tags):
            raise Clarify("Which alternative should I use?")
        j = int("latter" in tags)
        return [items[verbs[j]], items[nouns[j]]]
    # A final 'instead' replaces an earlier proposal, unless we already
    # have an explicit correction or negative.
    if "postinstead" in tags:
        if len(verbs) == 2 and not set(tags) & {"NOT", "DROP", "CORRECT", "INSTEAD"}:
            if len(nouns) == 1:
                return [items[verbs[-1]], items[nouns[0]]]
            if len(nouns) == 2 or (len(nouns) > 2 and items[nouns[-1]] == items[nouns[-2]]):
                return [items[verbs[-1]], items[nouns[-1]]]
        items = [item for item in items if item[0] != "postinstead"]
        return resolve_references(items)

    # A later clause can retract one named part of a compound request.
    # "Double A and triple B. Ignore the change to A." Keep B's factor.
    for boundary in reversed(range(len(tags))):
        if tags[boundary] not in ("SEP", "BUT", "IF"):
            continue
        before = [i for i in nouns if i < boundary]
        after = [i for i in nouns if i > boundary]
        earlier = [i for i in verbs if i < boundary]
        later = [i for i in verbs if i > boundary]
        if len(after) != 1 or not earlier or not before or len(later) > 1:
            continue
        key = items[after[0]][1]
        if key not in {items[j][1] for j in before}:
            continue
        cues = set(tags[boundary+1:])
        if not later and cues & {"DROP", "FIX", "HOLD"}:
            if len(earlier) == 1 and len(before) == 2 and "AND" in tags[:boundary]:
                earlier = earlier * 2
            if len(earlier) == len(before):
                kept = [(v, n) for v, n in zip(earlier, before) if items[n][1] != key]
                if not kept:
                    raise Clarify("What should change after that correction?")
                return [item for v, n in kept for item in (items[v], items[n])]
        if later and "CORRECT" in cues and len(earlier) == len(before):
            return [item for v, n in zip(earlier, before)
                    for item in (items[later[0]] if items[n][1] == key else items[v], items[n])]
        if later and len(earlier) == 1 and len(before) == 2 and "AND" in tags[:boundary]:
            if "IF" in tags[boundary:]:
                return [items[later[0]], items[after[0]]]
    return items


def _coordinate(items):
    """Expand a shared multiplier in 'double both A and B' and 'A and B double'."""
    cues = [key for key, _ in items]
    verbs = [i for i, k in enumerate(cues) if k in TAGS.values()]
    args = [i for i, k in enumerate(cues) if k == "Q"]
    if len(args) == 2 and len(verbs) == 1 and not set(cues).intersection(
            {"FIX", "HOLD", "DROP", "NOT", "INSTEAD", "CORRECT"}):
        a, b = args
        if [t for t in cues[a+1:b] if t != "OTHER"] == ["AND"] and (verbs[0] < a or verbs[0] > b):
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
    if any(re.search(rf"\b{unit}\b", text) for unit in ("radius", "base", "height", "time", "distance")):
        text = text.replace("as long", "")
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
                if word in {"postinstead", "former", "latter"}:
                    items.append((word, None))
                elif word not in SKIP and word != "both":
                    items.append((CUE.get(word, "OTHER"), None))
        elif items and items[-1][0] != "SEP":
            items.append(("SEP", None))
        i += 1
    while items and items[-1][0] == "SEP":
        items.pop()
    names = {value for tag, value in items if tag == "Q"}
    output = _target(names, library, previous)
    items = [("T", None) if t == "Q" and v == output else (t, v) for t, v in items]
    items = resolve_references(items)
    items = _coordinate(items)
    items = [item for item in items if item[0] != "OTHER"]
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
    return Question(output, tokens, args, factors, output not in names, frozenset(names - {output}))
