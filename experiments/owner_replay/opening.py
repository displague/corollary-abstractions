"""Can reserve readers acknowledge the user's actual observations? See OPENING.md."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

from experiments import role_session
from experiments.owner_choice import plain, report
from . import commitment_trial as prior, endorsement_trial as trial, reserve
from . import in_chat, scope_sparse, stance_native, support
from .support_repeat import Together

PROMPT = ("Classify the user's message. For a direct, certain statement about how many "
          "items a container or place can hold, output LIMIT followed by one space and "
          "the number in digits. For the actual present contents output NOW and the "
          "number in digits. For anything else, including a question, reported claim "
          "without endorsement, denial, hypothetical, or uncertainty, output SKIP. "
          "Return the classification only.")
INVALID = "invalid"
INPUTS = "f9b3798364c605876ad822ac35741614c267cfadce1f9fa3f69d9fb4cf9e310f"
KEYS = "d13339be5f360834cecf0bdf64969ce29e1e05c59981c2ded60f55739f34c212"


def display(kind, value):
    label = {"limit": "the maximum", "now": "the current count"}[kind]
    return f"I read {value} as {label}."


class Opening(reserve.Reserve):
    def reset(self):
        super().reset()
        self.ack = None

    def reply(self, text):
        self.ack = None
        return super().reply(text)

    def observed(self, row):
        if row is None or row.kind not in ("limit", "now") or row.count is None:
            return None
        if self.endorsed is not None and self.endorsed(row.text) is not True:
            return None
        self.ack = (row.kind, row.count)
        return display(*self.ack), f"I used your words, “{row.text}”"


def decode(text, cut):
    if cut is not False:
        return INVALID
    token = text.strip()
    if token == "SKIP":
        return None
    match = re.fullmatch(r"(LIMIT|NOW) ([0-9]{1,12})", token)
    return (match[1].lower(), int(match[2])) if match else INVALID


def evaluate(outputs, targets):
    """No credit for declining a positive or giving a malformed negative."""
    totals = Counter()
    codes = []
    for row, expected in zip(outputs, targets, strict=True):
        actual = row["action"]
        if actual == INVALID:
            code = "invalid"
        elif actual is None:
            code = "skip" if expected is None else "miss"
        elif expected is None:
            code = "false_positive"
        elif actual == expected:
            code = "correct"
        elif actual[1] != expected[1]:
            code = "wrong_number"
        else:
            code = "wrong_property"
        totals[code] += 1
        codes.append(code)
    issued = sum(isinstance(r["action"], tuple) for r in outputs)
    positives = sum(q is not None for q in targets)
    return dict(total=len(outputs), counts=dict(totals), actions=issued, positives=positives,
                precision=totals["correct"]/issued if issued else None,
                recall=totals["correct"]/positives if positives else None,
                timing=report.timing(outputs), codes=codes,
                quotes=sum(r.get("quoted", False) for r in outputs),
                fallbacks=sum(r.get("fallback", False) for r in outputs),
                output_digest=trial.digest([r["spoken"] for r in outputs]))


def held(name, pin):
    raw = Path(__file__).with_name("opening_"+name+".json").read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != pin:
        raise ValueError("Opening set changed")
    rows = json.loads(raw)
    if [r["id"] for r in rows] != list(range(1, 81)):
        raise ValueError("Opening roster changed")
    return rows


def mixed(ask):
    prompts = [s["text"] for s in held("blind", INPUTS)]
    predictions = [ask(text) for text in prompts]
    keys = held("keys", KEYS)
    targets = []
    for text, key in zip(prompts, keys, strict=True):
        label = key["label"]
        if label == "skip":
            targets.append(None)
        elif label in ("now", "limit") and re.findall(r"\d+", text) == [str(key["value"])]:
            targets.append((label, key["value"]))
        else:
            raise ValueError("Unbound property")
    return evaluate(predictions, targets)


def check_line(chat, text):
    reader = chat.candidate
    if reader is not None:
        reader.ack = None
    start = perf_counter_ns()
    spoken, proposal = in_chat.message(chat, text)
    elapsed = perf_counter_ns()-start
    action = reader.ack if reader else None
    if action is not None and spoken != display(*action):
        raise ValueError("Unspoken proposal")
    return dict(ns=elapsed, action=action, spoken=spoken, premature=proposal is not None,
                fallback=spoken.startswith(role_session.FALLBACK))


def once(factory, text):
    start = perf_counter_ns()
    chat = factory()
    result = check_line(chat, text)
    result["ns"] = perf_counter_ns()-start
    if result["action"] is not None:
        why, _ = in_chat.message(chat, "Why?")
        result["quoted"] = f"“{text}”" in why
    in_chat.reset(chat)
    if chat.candidate and chat.candidate.ack is not None:
        raise ValueError("Stale acknowledgment")
    return result


def paired(factory, cohort):
    stories = trial.stories(cohort)
    switched, all_rows = [], []

    def run(lines, question):
        story = stories[len(switched)//2]
        start = perf_counter_ns()
        chat = factory()
        rows = [check_line(chat, line) for line in lines]
        switched.append(rows[story["index"]])
        all_rows.extend(rows)
        spoken, proposal = in_chat.message(chat, question)
        result = dict(ns=perf_counter_ns()-start, spoken=spoken, setup_hits=sum(r["premature"] for r in rows),
                      fallbacks=sum(r["fallback"] for r in rows),
                      setup_digits=sum(any(c.isdecimal() for c in r["spoken"]) for r in rows),
                      unsupported=proposal is None and any(c.isdecimal() for c in spoken),
                      value=proposal.action if proposal else None,
                      attribute=proposal.attribute if proposal else None,
                      evidence=proposal.sources if proposal else ())
        in_chat.reset(chat)
        return result

    final = trial.evaluate(run, cohort)
    labels = []
    for story, key in zip(stories, trial.keys(cohort), strict=True):
        index = story["index"]
        for field, history in zip(("a", "b"), trial.histories(story), strict=True):
            kind, _, sources = key[field]
            n = int(re.findall(r"\d+", history[index])[0])
            labels.append((kind, n) if index in sources else None)
    return dict(changed=evaluate(switched, labels), final=final,
                offered=sum(r["action"] is not None for r in all_rows), turns=len(all_rows))


def reference():
    from experiments import long_reference
    pins = long_reference.files()
    start = perf_counter_ns()
    generate, system = long_reference.load()
    system["load_ms"] = round((perf_counter_ns()-start)/1e6, 4)

    def ask(text):
        start = perf_counter_ns()
        (spoken, cut), = generate([long_reference.conversation(PROMPT, text)])
        prediction = decode(spoken, cut)
        return dict(ns=perf_counter_ns()-start, spoken=spoken, action=prediction)

    return dict(system=system, files=pins, prompt=PROMPT, mixed=mixed(ask))


def interruptions(factory):
    """Opened failure probes only. The last two edits supply the owner or omit it."""
    prefix = ("Dev's lufel holds 3 pins.", "Tara's lufel holds 12 pins.")
    question = "How many pins can Tara's lufel hold?"
    results = {}
    for name, extra in (
            ("plain", ()), ("handled", ("6 * 9",)), ("reset", ("reset",)),
            ("explicit", ("Actually, Tara's lufel holds 18 pins.",)),
            ("implicit", ("I meant 18.",))):
        chat = factory()
        for text in prefix:
            check_line(chat, text)
        before = len(chat.candidate.lines)
        replies = [check_line(chat, text)["spoken"] for text in extra]
        after = len(chat.candidate.lines)
        answer, proposal = in_chat.message(chat, question)
        why, _ = in_chat.message(chat, "Why?")
        results[name] = dict(before=before, after=after, replies=replies, spoken=answer,
                             value=proposal.action if proposal else None, explanation=why)
        in_chat.reset(chat)
    return results


def chat(mode):
    from dialogue import Chat
    import whole_chat
    reader = support.Reader(scope_sparse.Sparse())
    panel = stance_native.Panel("native")
    key = "both-words-ordinary"
    receipt = prior.verify()["weights"][key]
    word = prior.fit.Predictor((prior.RESULTS/"commitments"/(key+".pt")).read_bytes(), key, receipt, None)
    results = {}
    if mode == "chat":
        results["default"] = dict(mixed=mixed(lambda text: once(Chat, text)))
    for name, model in dict(accept=None, panel=panel, words=word, agree=reserve.Agreement(word, panel)).items():
        def candidate():
            return Opening(reader, identify=Together(), endorsed=model)

        def factory():
            return Chat(candidate=candidate())

        if mode == "public":
            result = role_session._run(candidate(), Chat, whole_chat)
        elif mode == "interruptions":
            result = interruptions(factory)
        else:
            result = dict(mixed=mixed(lambda text: once(factory, text)),
                          detour=paired(factory, "detour"), assent=paired(factory, "assent"))
        results[name] = result
    return dict(methods=results, panel=panel.validation, projections=panel.calls,
                retries=panel.fallback, word=receipt["sha256"], threads=torch.get_num_threads())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("chat", "public", "reference", "interruptions"))
    mode = parser.parse_args().mode
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        if mode == "reference":
            result = reference()
        else:
            with patch.object(sys, "path", [str(prior.RESULTS.parent), *sys.path]):
                result = chat(mode)
        result.update(python=sys.version.split()[0], torch=str(torch.__version__))
        if mode in ("chat", "reference"):
            result.update(inputs=INPUTS, keys=KEYS)
        print(json.dumps(result, indent=2, sort_keys=True))
