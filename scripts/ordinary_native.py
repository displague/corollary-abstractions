"""Qualified, bounded transport for the Rust ordinary conversation session."""

import argparse
from contextlib import suppress
import ctypes
from hashlib import sha256, file_digest
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import threading
import unicodedata
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
CRATE = ROOT / "experiments" / "rust_executor"
ARCHIVE = ROOT / "data_sources" / "archives" / "ewt" / "en_ewt-ud-train.conllu"
ARCHIVE_PIN = "fa6b2c9fc048273ee52f9609bcdc5880df366b6b72847e01a353259ea78c2a37"
ARCHIVE_SIZE = 15_040_965
BINARY = CRATE / "target" / "release" / {
    "win32": "corollary_executor.dll",
    "darwin": "libcorollary_executor.dylib",
}.get(sys.platform, "libcorollary_executor.so")
LEXICON = BINARY.parent / "ordinary-senses-v9.tsv"
WORDNET_PIN = "7d749f6e2c39e6970e4997839dcf6e42fd281f3c2fae0171d2192bae8cfa4b51"
LEXICON_PIN = "d28806f0eee97bf90a1705b2fe86966e5db4e92941b7182a256b359899dded05"
LEXICON_SIZE = 4_521_500
# The trained reader of amounts and things. Built by experiments/counting_reader.py.
READER = ROOT / "data_sources" / "archives" / "counting-reader" / "counting-reader-v1.bin"
READER_PIN = "b4e2de7a6d32b14099727edcd8fbbf5c9e7b73dbd18704bae9a907c390ce9123"
# The trained judges of how a story's amounts combine. Built by experiments/story_reader.py.
STORIES = ROOT / "data_sources" / "archives" / "story-reader" / "story-reader-v1.bin"
STORIES_PIN = "f77b68bc349f9ee46dcb35de0a1aef61c3f703d613b3f8510f608c2349636738"
MAX_TURNS = 12
MAX_CHARS = 600
TURN_BYTES = MAX_CHARS * 4
PATH_BYTES = 8192
REPLY_BYTES = 65536


class _CorpusPath(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint64), ("bytes", ctypes.c_uint8 * PATH_BYTES)]


class _Transcript(ctypes.Structure):
    _fields_ = [
        ("count", ctypes.c_uint64),
        ("sizes", ctypes.c_uint64 * (MAX_TURNS + 1)),
        ("bytes", (ctypes.c_uint8 * TURN_BYTES) * (MAX_TURNS + 1)),
    ]


class _Reply(ctypes.Structure):
    _fields_ = [
        ("status", ctypes.c_uint64),
        ("size", ctypes.c_uint64),
        ("bytes", ctypes.c_uint8 * REPLY_BYTES),
    ]


def _digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def _key():
    return sha256(os.fsencode(os.path.normcase(BINARY.absolute()))).hexdigest()


def _stamp():
    return Path.home() / ".cache" / "corollary" / "ordinary" / (_key() + ".json")


def _project_lexicon():
    # This is a deterministic projection of a licensed local archive, not a model fit.
    from experiments import participant_lexicon as lex

    data = lex._ARCHIVE.read_bytes()
    if lex.SHA256 != WORDNET_PIN or sha256(data).hexdigest() != WORDNET_PIN:
        raise ValueError("Changed Open English WordNet archive")
    rows = set()
    with ZipFile(io.BytesIO(data)) as archive:
        # Export independent channels for the native relation reader.
        # None of these adds a noun to the ordinary nominal lexicon.
        food = json.loads(archive.read("noun.food.json"))
        foods = {(w.lower(), s) for s, e in food.items() for w in e["members"] if w.isalpha()}
        rows.update(("%" + w, s) for w, s in foods)
        foods = {w for w, _ in foods}
        synsets = {}
        for name in (*lex.DOMAINS, "adj.all", "adv.all", "noun.communication", "noun.artifact", "noun.substance"):
            for sense, entry in json.loads(archive.read(name + ".json")).items():
                if name == "noun.artifact":
                    rows.update(("&" + w.lower(), sense) for w in entry["members"] if w.isalpha())
                    rows.update(("+" + sense, parent) for parent in entry.get("hypernym", ()))
                if name == "adj.all":
                    head = entry["members"][0].lower()
                    rows.update((f"={head}={w}", sense) for w in entry["members"] if w.isdecimal())
                if name not in lex.DOMAINS:
                    rows.update((("~" if name == "noun.substance" else "") + w.lower(), sense) for w in entry["members"] if w.isalpha())
                    continue
                synsets[sense] = name
                rows.update(("@" + sense, parent) for parent in entry.get("hypernym", ()))
                if name == "verb.stative":
                    for words in (m.lower().split() for m in entry["members"]):
                        if len(words) == 2 and all(w.isalpha() for w in words):
                            rows.update((w + " " + words[1], sense) for w in (words[0], *lex._regular(words[0])))
        for name in archive.namelist():
            if not (name.startswith("entries-") and name.endswith(".json")):
                continue
            for lemma, entries in json.loads(archive.read(name)).items():
                if not lemma.isalpha():
                    continue
                base = lemma.lower()
                for pos, entry in entries.items():
                    if pos.partition("-")[0] == "n":
                        if base in foods:
                            rows.update(("^" + base, s["synset"]) for s in entry["sense"] if s["synset"] not in food)
                        rows.update((f"<{w.lower()}={base}", s["synset"]) for s in entry["sense"]
                                    for w in entry.get("form", ()) if w.isalpha() and w.lower() != base)
                    if pos.partition("-")[0] != "v":
                        continue
                    forms = (base, *lex._regular(base), *entry.get("form", ()))
                    for sense in entry["sense"]:
                        code = sense["synset"]
                        if (synsets[code] in {"verb.contact", "verb.motion", "verb.possession", "verb.creation", "verb.change"}
                                and {"vtai", "vtai-pp"}.intersection(sense.get("subcat", ()))):
                            rows.update((f">{w.lower()}={base}", code) for w in (base, forms[2], *entry.get("form", ())) if w.isalpha())
                        rows.update((word.lower(), code) for word in forms if word.isalpha())
                        if {"vtai-with", "vtai-pp"}.issubset(sense.get("subcat", ())):
                            rows.update(("!" + w.lower(), code) for w in forms if w.isalpha())
        # Kinds of animals, plants and food, for categories asked by name.
        # Artifacts already have their own channel. People are left out.
        for name in ("noun.animal", "noun.plant", "noun.food"):
            for sense, entry in json.loads(archive.read(name + ".json")).items():
                rows.update(("$" + w.lower(), sense) for w in entry["members"] if w.isalpha())
                rows.update(("$" + sense, parent) for parent in entry.get("hypernym", ()))
        # "The number of", "the total" and "in all" ask for an amount.
        for name, sense in (("noun.attribute", "05128718-n"), ("noun.cognition", "05869651-n"), ("adv.all", "00064168-r")):
            members = json.loads(archive.read(name + ".json"))[sense]["members"]
            rows.update(("$" + w.lower(), sense) for w in members)
    projection = "".join(f"{word}\t{sense}\n" for word, sense in sorted(rows)).encode("utf-8")
    if len(projection) != LEXICON_SIZE or sha256(projection).hexdigest() != LEXICON_PIN:
        raise ValueError("Changed WordNet lexical projection")
    if LEXICON.is_file() and _digest(LEXICON) == LEXICON_PIN:
        return
    LEXICON.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=LEXICON.parent) as folder:
        temporary = Path(folder) / LEXICON.name
        temporary.write_bytes(projection)
        os.replace(temporary, LEXICON)


TRAINED = ((READER, READER_PIN), (STORIES, STORIES_PIN))


def _place_readers():
    """Put the pinned readers beside the library. Rust reads them from there.

    A checkout without them still talks. It leaves mixed lists and stories unread.
    """
    for source, pin in TRAINED:
        if not source.is_file():
            continue
        if _digest(source) != pin:
            raise ValueError(f"Changed {source.name}")
        place = BINARY.parent / source.name
        if not place.is_file() or _digest(place) != pin:
            with tempfile.TemporaryDirectory(dir=place.parent) as folder:
                temporary = Path(folder) / place.name
                shutil.copyfile(source, temporary)
                os.replace(temporary, place)


def _receipt():
    if ARCHIVE.stat().st_size != ARCHIVE_SIZE or _digest(ARCHIVE) != ARCHIVE_PIN:
        raise ValueError("Changed EWT training archive")
    if LEXICON.stat().st_size != LEXICON_SIZE or _digest(LEXICON) != LEXICON_PIN:
        raise ValueError("Changed WordNet lexical projection")
    trained = {}
    for source, pin in TRAINED:
        place = BINARY.parent / source.name
        if place.is_file() and _digest(place) != pin:
            raise ValueError(f"Changed {source.name}")
        trained[source.name] = pin if place.is_file() else None
    sources = [
        Path(__file__), ROOT / "chat.py", ROOT / "experiments" / "dialogue.py",
        ROOT / "experiments" / "quantity_chat.py",
        ROOT / "experiments" / "quantity_literals.py",
        CRATE / "Cargo.toml",
        CRATE / "Cargo.lock",
        ROOT / "experiments" / "participant_lexicon.py",
        ROOT / "experiments" / "unit_edge_weights.txt",
        ROOT / "data_sources" / "manifest.json",
    ]
    sources.extend(sorted((CRATE / "src").rglob("*.rs")))
    source_hashes = {
        path.relative_to(ROOT).as_posix(): _digest(path)
        for path in sources
    }
    fields = {
        "schema": 1,
        "checkout": _key(),
        "sources": sha256(json.dumps(source_hashes, sort_keys=True).encode()).hexdigest(),
        "binary": _digest(BINARY),
        "archive": ARCHIVE_PIN,
        "wordnet": WORDNET_PIN,
        "lexicon": LEXICON_PIN,
        "trained": trained,
    }
    return (json.dumps(fields, sort_keys=True) + "\n").encode("ascii")


def _encode(raw):
    if (
        not isinstance(raw, str)
        or not raw.strip()
        or len(raw) > MAX_CHARS
        or any(unicodedata.category(c) == "Cc" for c in raw)
    ):
        raise ValueError("Send one nonempty message of at most 600 characters")
    try:
        return raw.encode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise ValueError("Invalid UTF-8 turn") from exc


class _Native:
    def __init__(self):
        self.library = ctypes.CDLL(str(BINARY.resolve(strict=True)))
        initialize = self.library.corollary_session_init_v1
        initialize.argtypes = [_CorpusPath]
        initialize.restype = ctypes.c_uint64
        self.call = self.library.corollary_session_delivery_v1
        self.call.argtypes = [_Transcript]
        self.call.restype = _Reply
        path = "\0".join(
            str(p.resolve(strict=True)) for p in (ARCHIVE, LEXICON)
        ).encode("utf-8")
        if len(path) > PATH_BYTES:
            raise ValueError("Invalid corpus path")
        request = _CorpusPath()
        request.size = len(path)
        request.bytes[:len(path)] = path
        if initialize(request) != 0:
            raise RuntimeError("Native session resource initialization failed")

    def replay(self, turns):
        return self.delivery(turns)[0]

    def delivery(self, turns):
        if not 1 <= len(turns) <= MAX_TURNS + 1:
            raise ValueError("Invalid transcript length")
        frame = _Transcript()
        frame.count = len(turns)
        for index, raw in enumerate(turns):
            encoded = _encode(raw)
            frame.sizes[index] = len(encoded)
            frame.bytes[index][:len(encoded)] = encoded
        try:
            result = self.call(frame)
        except (ctypes.ArgumentError, OSError) as exc:
            raise RuntimeError("Native session call failed") from exc
        if result.size > REPLY_BYTES:
            raise RuntimeError("Invalid native reply length")
        try:
            payload = bytes(result.bytes[:result.size]).decode("utf-8", errors="strict")
        except UnicodeError as exc:
            raise RuntimeError("Invalid native reply encoding") from exc
        if result.status == 1:
            raise ValueError(payload or "Invalid native session input")
        if result.status:
            raise RuntimeError(payload or "Native session replay failed")
        try:
            packet = json.loads(payload)
            http = packet["http"]
            prompt = packet["prompt"]
            opening = packet["opening"]
            reply = {"text": packet["text"], **http["reasoning"]}
        except (ValueError, RecursionError, KeyError, TypeError) as exc:
            raise RuntimeError("Invalid native reply JSON") from exc
        if (
            set(http["reasoning"]) != {"kind", "evidence"}
            or prompt not in ("legacy", "native", "reset")
            or not isinstance(opening, list)
            or (opening and (prompt != "legacy" or len(opening) != 3 or type(opening[0]) is not int
                             or not isinstance(opening[1], list) or not 2 <= len(opening[1]) <= 10
                             or not isinstance(opening[2], list) or not opening[2]
                             or not all(isinstance(path, list) and len(path) == 3
                                        and all(type(i) is int for i in path) for path in opening[2])
                             or not 0 <= opening[0] < len(opening[1])
                             or any(type(n) is not int or n <= 0 for n in opening[1])))
            or http.get("profile") != "corollary/ordinary"
            or http.get("schema") != "corollary.chat/2"
            or http.get("route") != "ordinary_native"
            or http.get("detail") != reply["kind"]
            or http.get("receipt") != {}
            # Check the public contract independently. Never synthesize a status.
            or (reply["kind"], http.get("status")) not in (
                ("answer", "conditional"), ("reset", "canceled"), ("defer", "refused"),
                ("observe", "waiting"), ("clarify", "waiting"),
            )
            or (prompt == "reset") != (reply["kind"] == "reset")
            or (prompt == "legacy" and reply["kind"] != "defer")
            or not isinstance(reply["text"], str)
            or not isinstance(reply["evidence"], dict)
            or reply["evidence"].get("engine") != "rust/session/1"
            or reply["evidence"].get("writes") != 0
            or reply["evidence"].get("conditional") is not (reply["kind"] == "answer")
        ):
            raise RuntimeError("Invalid native reply schema")
        return reply, prompt, http, opening


_lock = threading.Lock()
_selected = False
_native = None


def _select():
    global _selected, _native
    with _lock:
        if not _selected:
            with suppress(AttributeError, OSError, RuntimeError, ValueError):
                with _stamp().open("rb") as approval:
                    saved = approval.read(4096)
                if saved == _receipt():
                    native = _Native()
                    if saved == _receipt():
                        _native = native
            _selected = True
        return _native


def available():
    """Return whether the explicitly qualified library is available in this process."""
    return _select() is not None


class Session:
    """Keep raw user turns only. Each reply is a new replay in the Rust library."""

    def __init__(self, surface="http"):
        if surface not in ("http", "cli"):
            raise ValueError("Unknown ordinary conversation surface")
        self._native = _select()
        if self._native is None:
            raise RuntimeError("Ordinary Rust session requires a qualified native build")
        self._turns = []

    def reply(self, content):
        _encode(content)
        reply, prompt, http, self.opening = self._native.delivery([*self._turns, content])
        if reply["kind"] == "reset":
            self._turns.clear()
        elif len(self._turns) == MAX_TURNS:
            raise ValueError("Conversation limit reached. Reset to continue.")
        else:
            self._turns.append(content)
        self.prompt, self.http = prompt, http
        return reply


def _qualify():
    # Import only during qualification. Runtime uses the standard library alone.
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from experiments.expression_engine import publish_qualification

    _project_lexicon()
    _place_readers()
    receipt = _receipt()
    native = _Native()
    bad = _Transcript()
    if native.call(bad).status != 1:
        raise ValueError("Native transcript accepted an empty frame")
    bad.count = 1
    bad.sizes[0] = TURN_BYTES + 1
    if native.call(bad).status != 1:
        raise ValueError("Native transcript accepted an oversized frame")
    bad.sizes[0] = 1
    bad.bytes[0][0] = 255
    if native.call(bad).status != 1:
        raise ValueError("Native transcript accepted invalid UTF-8")
    turns = [
        "3 crates yield 12 cups.",
        "Amber holds 6 crates and violet holds 9 crates.",
        "Alice has amber and Bob has violet.",
        "How many cups can Bob receive?",
    ]
    result = native.replay(turns)
    if result["kind"] != "answer" or not re.search(r"\b36\b", result["text"]):
        raise ValueError("Native lesson control did not produce the expected answer")
    if not result["evidence"].get("readings"):
        raise ValueError("Native lesson control omitted evidence")
    incomplete = native.replay(turns[-1:])
    if incomplete["kind"] == "answer" and re.search(r"\b36\b", incomplete["text"]):
        raise ValueError("Native answer used absent context")
    negative = [
        [*turns[:-1], "Bob no longer owns violet.", turns[-1]],
        [*turns[:2], "Alice rejects amber and Bob rejects violet.", turns[-1]],
        [*turns[:-1], "How many cups can Bob destroy?"],
    ]
    for history in negative:
        refused = native.replay(history)
        if refused["kind"] == "answer" or re.search(r"\b\d+\b", refused["text"]):
            raise ValueError("Native lesson asserted an unsupported consequence")
    dispute = [*turns[:-1], "Alice has violet and Bob has amber.", turns[-1]]
    pending = native.replay(dispute)
    if pending["kind"] != "clarify" or len(pending["evidence"].get("readings", [])) != 2:
        raise ValueError("Native lesson did not preserve both disputed readings")
    resolved = native.replay([*dispute, "violet"])
    followup = native.replay([*dispute, "violet", turns[-1]])
    for answer in (resolved, followup):
        if answer["kind"] != "answer" or not re.search(r"\b36\b", answer["text"]):
            raise ValueError("Native clarification failed to preserve the specified reading")

    rate = ["9 points for every 4 enamel badges.", "12 enamel badges."]
    example = native.replay(rate)
    terms = example["evidence"].get("terms", {})
    if (example["kind"] != "answer" or (terms.get("application") or {}).get("value") != 27
            or not terms["input"]["edge"] or example["evidence"]["writes"] != 0):
        raise ValueError("Native rate lost its units or evidence")
    question = "For every 4 enamel badges handed in, does the club award 9 points?"
    if (native.replay(rate[:1])["kind"] != "clarify"
            or native.replay([question])["kind"] != "clarify"
            or native.replay(["2 players vote for every 3 proposals", "6 proposals"])["kind"] == "answer"):
        raise ValueError("Native rate accepted unsupported premises")

    # The legacy specialist is allowed to propose these layouts only.
    ratio = "I'm baking 65 cookies. It calls for 3 eggs for every dozen cookies."
    if (native.delivery([ratio + " How many eggs do I need?"])[3] != [1, [65, 3, 12], [[0, 1, 2]]]
            or native.delivery(["I used 12 buttons on 3 bags."])[3]):
        raise ValueError("Opening constraints lost the request or divisor")

    # Exercise the real transcript owner without relying on an existing receipt.
    session = Session.__new__(Session)
    session._native = native
    session._turns = []
    for turn in turns[:-1]:
        session.reply(turn)
    for invalid in ("", "a" * (MAX_CHARS + 1), "a\0b"):
        try:
            session.reply(invalid)
        except ValueError:
            pass
        else:
            raise ValueError("Invalid turn accepted")
    if session.reply(turns[-1]) != result:
        raise ValueError("Invalid input changed the session")
    for _ in range(MAX_TURNS - len(turns)):
        session.reply("Hello")
    try:
        session.reply("Hello")
    except ValueError:
        pass
    else:
        raise ValueError("Native transcript exceeded the session limit")
    if session.reply("reset")["kind"] != "reset" or session.reply(turns[-1]) != incomplete:
        raise ValueError("Native reset failed to clear the transcript")

    publish_qualification(_stamp, _receipt, receipt)
    return {"status": "qualified", "max_turns": MAX_TURNS, "max_chars": MAX_CHARS}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--qualify", action="store_true")
    mode.add_argument("--disable", action="store_true")
    if parser.parse_args().qualify:
        print(json.dumps(_qualify(), sort_keys=True))
    else:
        _stamp().unlink(missing_ok=True)
        print("Native ordinary conversation disabled for new processes.")


if __name__ == "__main__":
    main()
