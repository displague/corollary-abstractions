"""Names and simple preferences explicitly volunteered in this chat.

Predictions before testing: a prompt about what to call me should leave the
speaker's chosen name intact. Using capitalization alone would turn moods
and roles into names. A tentative introduction needs immediate confirmation,
and a correction on another topic must not rename anyone.
"""

import re
import unicodedata


_WORD = r"[^\W\d_]+(?:[-'][^\W\d_]+)*"
_NAME = rf"{_WORD}(?: {_WORD}){{0,2}}"
_INTRO = re.compile(
    rf"(?:(?:hi|hello|hey)[, ]+)?(?:i'm|i am|my name is|my name's) {_NAME}[.,] "
    rf"(?:(?:but |and )?(?:you can |please )?call me|(?P<by>i go by)) (?P<name>{_NAME})", re.I)
_EXPLICIT = re.compile(
    rf"(?:(?:hi|hello|hey|actually|no|sorry)[, ]+)?"
    rf"(?:my name is|my name's|(?P<by>i go by)|(?:please |you can |can you |could you )?call me|"
    rf"i prefer to be called|i(?:'d| would) (?:like|prefer) to be called) (?P<name>{_NAME})", re.I)
_MY_NAME = re.compile(
    r"(?:(?:what's|what is|what was|do you (?:still )?(?:know|remember)) my name|"
    r"what (?:should|do|did|will) you call me|"
    r"(?:remind me )?what we decided to call me|remind me (?:of )?my name)", re.I)
_YOUR_NAME = re.compile(
    r"(?:and )?(?:(?:what's|what is) your name|what (?:can|do|should|shall) i call you)", re.I)
_LIKE = re.compile(
    rf"(?P<edit>actually[, ]+)?i (?P<verb>like|love|enjoy|prefer) "
    rf"(?P<item>{_WORD}(?: {_WORD}){{0,5}}?)(?P<instead> instead)?", re.I)
_UNSURE = re.compile(r"\b(?:not|never|don't|if|unless|or|maybe|rather|than)\b", re.I)
_NOT_NAME = re.compile(
    r"^(?:a |an |the |at |in |on )|"
    r"\b(?:and|but|when|whenever|before|after|back|again|now|later|soon|today|tonight|"
    r"tomorrow|please|something|anything|unknown|none|private|secret)\b", re.I)


def _possible_name(word):
    # Bare "I'm ..." is ambiguous even with a capital letter.
    return (word[0].isupper() and len(word) <= 40
            and word.casefold() not in {
                "happy", "sad", "angry", "tired", "excited", "okay", "fine", "good",
                "ready", "lost", "here", "sorry", "unknown", "anonymous", "new",
                "runner", "student", "teacher", "doctor", "reading", "running",
                "no", "yes", "thanks", "hello", "actually", "hi", "ok", "bye",
            })


class Identity:
    """The preferred form of address belongs to the user, never the assistant."""

    def __init__(self):
        self.name = ""
        self.forgetting = False
        self._likes = []
        self._naming = False
        self._suggested = ""
        self._last_like = ""

    def summary(self) -> str:
        parts = [f"You asked me to call you {self.name}."] if self.name else []
        parts.extend(f"You {item}." for item in self._likes)
        return " ".join(parts)

    def _use(self, name):
        name = re.sub(r" (?:instead|please)$", "", name, flags=re.I)
        if len(name) > 60 or _UNSURE.search(name) or _NOT_NAME.search(name):
            return None
        changed = self.name and self.name != name
        self.name = name
        self._naming = True
        if changed:
            return f"I'll call you {name} from now on in this chat."
        return f"Hi, {name}. I'll call you that in this chat."

    def reply(self, raw: str) -> str | None:
        naming, suggested, last_like = self._naming, self._suggested, self._last_like
        self.forgetting = self._naming = False
        self._suggested = self._last_like = ""
        if len(raw) > 240:
            return None
        text = " ".join(unicodedata.normalize("NFC", raw).replace("’", "'").split())
        question = text.rstrip("!.").endswith("?")
        text = text.rstrip(".!?")
        key = text.casefold()

        if _YOUR_NAME.fullmatch(text):
            return "You can call me Corollary."
        if _MY_NAME.fullmatch(text):
            self._naming = True
            if self.name:
                return f"You asked me to call you {self.name}."
            return "I don't have a name for you in this chat. What should I call you?"
        if key in {"what do i like", "what do i enjoy", "what are my preferences"}:
            if self._likes:
                return " ".join(f"You {item}." for item in self._likes)
            return "I don't know your preferences yet."
        if question and not key.startswith(("can you call me ", "could you call me ")):
            return None

        if key.removeprefix("please ") in {"forget my name", "forget my preferences"}:
            self.forgetting = True
            if key.endswith("name"):
                self.name = ""
                return "I've cleared your name from this chat."
            self._likes.clear()
            return "I've cleared your preferences from this chat."

        if match := _INTRO.fullmatch(text) or _EXPLICIT.fullmatch(text):
            # "I go by ..." also describes transportation.
            if match["by"] and (not _possible_name(match["name"]) or match["name"].casefold() in {
                "bike", "train", "bus", "car", "plane", "boat", "taxi", "tram", "bicycle", "subway"
            }):
                return None
            return self._use(match["name"])
        if suggested and key in {"yes", "yeah", "sure", "that's right"}:
            return self._use(suggested)
        if naming:
            correction = re.fullmatch(
                rf"(?:(?:actually|no)[, ]+it's |(?:(?:actually|no)[, ]+)?"
                rf"(?:let's go with |i meant ))({_WORD})", text, re.I)
            if correction and _possible_name(correction[1]):
                return self._use(correction[1])
        bare = re.fullmatch(rf"(?:hi[, ]+)?(?:i'm|i am) ({_WORD})", text, re.I)
        if naming and not bare:
            bare = re.fullmatch(rf"(?:actually[, ]+|no[, ]+)?({_WORD})", text, re.I)
        if bare and _possible_name(bare[1]):
            self._suggested = bare[1]
            return f"Would you like me to call you {bare[1]}?"

        if match := _LIKE.fullmatch(text):
            item = f"{match['verb'].casefold()} {match['item']}"
            if _UNSURE.search(item) or len(item) > 80:
                return None
            if last_like and (match["edit"] or match["instead"]):
                self._likes.remove(last_like)
            if item not in self._likes:
                if len(self._likes) >= 4:
                    return "I already have four preferences. Say 'forget my preferences' to clear them."
                self._likes.append(item)
            self._last_like = item
            return f"I'll remember that you {item} in this chat."
        return None
