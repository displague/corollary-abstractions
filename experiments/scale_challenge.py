"""End-to-end evaluation on the separately authored challenge, including misses."""

import hashlib
import json
from pathlib import Path
import re

from scale_chat import Clarify, Session, calculate
from scale_reader import tokenize

SAMPLES = Path(__file__).with_name("scale_samples")
QUESTIONS = {
    "development": SAMPLES / "scale_questions.json",
    "fresh": SAMPLES / "scale_transfer_questions.json",
    "dialogue": SAMPLES / "scale_dialogue_questions.json",
}


def score(model, seen, method=None):
    return {split: evaluate(model, seen, method, path) for split, path in QUESTIONS.items()}


def evaluate(model, seen, method, path):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    questions = json.loads(raw)
    session = Session(model)
    phrases = sorted(session.lexicon, key=len, reverse=True)
    pattern = re.compile(r"\b(?:" + "|".join(map(re.escape, phrases)) + r")\b", re.I)
    aliases = {name: "zorb" + chr(97 + i // 26) + chr(97 + i % 26)
               for i, name in enumerate(sorted(set(session.lexicon.values())))}
    for name, alias in aliases.items():
        session.lexicon[alias] = name

    def read(text):
        try:
            reading, confirm = session.read(text, method)
            steps = calculate(reading, session.library)
        except Clarify as e:
            return None, str(e), False
        requested = (reading.output, {k: str(v) for k, v in reading.changes.items()})
        return requested, str(steps[-1].factor), confirm

    solved = offered = declined = swaps = 0
    errors, overlap, lexical_misses = [], [], []
    for i, row in enumerate(questions, start=1):
        question = row["question"]
        try:
            if tokenize(question, session.lexicon).tokens in seen:
                overlap.append(i)
        except Clarify:
            lexical_misses.append(i)
        expected = (row["output"], row["changes"]) if row["changes"] else None
        actual, detail, confirm = read(question)
        swapped = pattern.sub(lambda m: aliases[session.lexicon[m[0].lower()]], question)
        if swapped == question:
            raise ValueError(f"no vocabulary to swap in row {i}")
        swaps += (actual, detail, confirm) == read(swapped)
        if actual != expected:
            errors.append({"row": i, "proposal": actual, "detail": detail, "offer": confirm})
        elif confirm:
            offered += 1
        elif expected:
            solved += 1
        else:
            declined += 1
    return {"sha256_lf": hashlib.sha256(raw).hexdigest(), "solved": solved,
            "correct_offers": offered, "seen_inputs": overlap, "strict_tokenizer_stops": lexical_misses,
            "correct_declines": declined, "same_after_swap": swaps, "errors": errors}
