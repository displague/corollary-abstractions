"""Optional conversational prose from an already installed loopback model.

The caller owns facts, calculations and history. Returned text is unverified.
Predictions before testing: malformed, partial, numerical and tool responses
will return None. One synthetic open turn should get a relevant reply within
the socket timeout if Ollama has the model ready. This is a smoke check only.
"""

from __future__ import annotations

import http.client
import json
import re
import unicodedata


MODEL = "qwen3:4b-instruct"
_TIMEOUT = 6
_LIMIT = 16_384
_PROMPT = """You're Corollary, a thoughtful, easygoing conversation partner.
Answer the latest message directly in a couple of short sentences. Match
the mood. You can be playful, suggest something specific or make an
imaginary choice in the first person. You have no real personal history,
senses, tools or memory beyond this chat. Never promise actions or claim
to have done things. Leave numbers and arithmetic to the calculator.

Follow the thread. Reuse earlier details exactly when they're relevant.
Keep track of who said what, whose perspective you're writing from,
what is still undecided and what the user changed. Respect uncertainty.
When asked for wording, give just the draft in quotes. Skip commentary
on your reply. Ask a short question if you need missing information."""


def bounded_turns(text, history, context, *, extra=None):
    if (not isinstance(text, str) or not text.strip() or not isinstance(context, str)
            or not isinstance(history, list)):
        raise ValueError
    # Keep the newest complete pairs. Dropping only half a correction or
    # truncating the source facts could reverse the meaning of a turn.
    data = {"verified_session_facts": context, "current_turn": text}
    remaining = 4096 - len(text.encode()) - len(context.encode())
    if extra:
        remaining -= len(json.dumps(extra, ensure_ascii=False).encode())
        data.update(extra)
    if remaining < 0:
        raise ValueError
    recent = []
    for pair in reversed(history[-4:]):
        if (not isinstance(pair, (tuple, list)) or len(pair) != 2
                or any(not isinstance(item, str) for item in pair)):
            raise ValueError
        remaining -= sum(len(item.encode()) for item in pair)
        if remaining < 0:
            break
        recent.append(pair)
    return recent[::-1], data


def request_body(text, history, context):
    recent, data = bounded_turns(text, history, context)
    prompt = _PROMPT
    if context:
        prompt += ("\nAnswer current_turn. Treat verified_session_facts as background data "
                   "about what the user said, including any uncertainty.")
    messages = [{"role": "system", "content": prompt}]
    for user, assistant in recent:
        messages.append({"role": "user", "content": user})
        messages.append({"role": "assistant", "content": assistant})
    # Keep an ordinary dialogue in the model's native turn format. Only
    # attach the structured envelope when we have separate session facts.
    current = json.dumps(data, ensure_ascii=False) if context else text
    messages.append({"role": "user", "content": current})
    return {
        "model": MODEL, "messages": messages, "stream": False,
        "options": {"num_predict": 128, "temperature": 0.4, "seed": 11},
    }


# A conservative filter for common numerical answers and claims of action.
# It cannot verify arbitrary prose. No model response enters the calculator.
_UNSUPPORTED = re.compile(
    r"\b(?:zero|one(?! (?:of|another)\b)|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
    r"thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|"
    r"thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|"
    r"billion|trillion|half|quarter|double|triple|twice|percent)\b|[%=]|"
    r"\b(?:i|we)(?:['’]ve| have)? (?:(?:just|already|now) )?"
    r"(?:calculated|computed|verified|measured|"
    r"recorded|saved|stored|updated|deleted|sent|accessed|checked|looked up)\b|"
    r"<(?:/?(?:think|tool_call|tool_response)\b|\|)", re.I,
)

# Decline a few common ways of contradicting the chat's own boundaries.
# A lexical screen cannot establish the truth of arbitrary generated text.
_FIRSTHAND = re.compile(
    r"\b(?:when i was|i grew up|i was born|i used to|i lived|i live in|"
    r"my name is (?!corollary\b)|i (?:love|enjoy|adore|hate)|i like (?!the (?:idea|sound|way))|"
    r"i(?:'ve| have) (?:personally |also )?(?:been to|visited|tasted|tried|lived|felt)|"
    r"my (?:own |first )?(?:parents|mother|father|childhood|family|hometown|pet|dog|cat)|"
    r"i (?:can |could )?(?:see|hear|watch|track) (?:you|your(?! point\b)|what you)|"
    r"i(?:'ll| will) (?:always )?(?:call you|remember|save|record|store|update))\b", re.I,
)
_OUTBOUND = re.compile(
    r"\b(?:i|we)(?:'ll|'ve|'m|'re| will| have| can| am| are)?"
    r" (?:(?:just|already|now|going to) )?(?:send(?:ing)?|sent|e-?mail(?:ed|ing)?|"
    r"text(?:ed|ing)?|messag(?:e[ds]?|ing)|contact(?:ed|ing)?|forward(?:ed|ing)?|"
    r"post(?:ed|ing)?|reach(?:ed|ing)? out to|"
    r"(?:reply|replying|replied|respond(?:ed|ing)?) to (?!you\b))\b", re.I,
)


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def message_content(raw):
    if len(raw) > _LIMIT:
        return None
    envelope = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    msg = envelope["message"]
    if ("error" in envelope or envelope["model"] != MODEL or envelope["done"] is not True
            or envelope["done_reason"] != "stop" or msg["role"] != "assistant"
            or msg.get("tool_calls") or msg.get("thinking")):
        return None
    text = msg["content"]
    return text if _valid_text(text) else None


def _valid_text(text):
    return (isinstance(text, str) and bool(text.strip()) and len(text) <= 800
            and not any(c not in "\r\n\t" and unicodedata.category(c) in {"Cc", "Cf", "Cs"}
                        for c in text))


def prose(text):
    """Reject numerical answers and unsupported personal or external actions."""
    if not _valid_text(text):
        return None
    text = " ".join(text.split())
    normalized = text.replace("’", "'")
    if (any(c.isnumeric() for c in text) or _UNSUPPORTED.search(text)
            or _FIRSTHAND.search(normalized) or _OUTBOUND.search(normalized)):
        return None
    return text


def request(body):
    """Request bounded text once. Never start a service, redirect or dispatch actions."""
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=_TIMEOUT)
    try:
        conn.request("POST", "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
        reply = conn.getresponse()
        if reply.status != 200:
            return None
        return message_content(reply.read(_LIMIT + 1))
    finally:
        conn.close()


def respond(text: str, history: list[tuple[str, str]], context: str) -> str | None:
    try:
        body = request_body(text, history, context)
        first = request(body)
        answer = prose(first)
        if answer is not None or first is None:
            return answer
        # A complete but unsuitable answer gets one different instruction.
        # Do not echo the rejected text, retry a network error or relax checks.
        body["messages"][0]["content"] += (
            "\nRewrite your answer in a single concise sentence. Avoid all numbers, "
            "even number words used as pronouns. Name the object directly. "
            "No action promises or autobiographical claims.")
        body["options"]["temperature"] = 0
        return prose(request(body))
    except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError,
            AttributeError, RecursionError):
        return None
