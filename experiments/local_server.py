"""Find a language model already running on this computer and ask it once.

Tried in order: Unsloth on 8888, LM Studio on 1234, Ollama on 11434. Nothing
here starts a server, loads a model or leaves loopback. LM Studio drops a load
when the caller stops waiting, so only a model it has loaded is used, unless
COROLLARY_LOCAL_MODEL names one. A server that needs a key reads it from
COROLLARY_LOCAL_KEY.

What comes back is prose or a proposal from somebody else's model. It never
counts towards our own scores and never replaces one of our readers.
"""
from __future__ import annotations

from dataclasses import dataclass
import http.client
import json
import os

OLLAMA = "qwen3:4b-instruct"
HOST = "127.0.0.1"
PROBE = 0.5


@dataclass(frozen=True)
class Server:
    name: str
    port: int
    model: str | None  # None: it runs, with no model loaded


_found: Server | None = None


def _headers():
    key = os.environ.get("COROLLARY_LOCAL_KEY")
    return {"Content-Type": "application/json", **({"Authorization": f"Bearer {key}"} if key else {})}


def _get(port, path):
    conn = http.client.HTTPConnection(HOST, port, timeout=PROBE)
    try:
        conn.request("GET", path, headers=_headers())
        reply = conn.getresponse()
        if reply.status != 200:
            return None
        rows = json.loads(reply.read(1 << 20))
        return rows if isinstance(rows, dict) else None
    except (OSError, http.client.HTTPException, ValueError):
        return None
    finally:
        conn.close()


def _names(rows, key="id"):
    return [r[key] for r in rows if isinstance(r, dict) and isinstance(r.get(key), str)
            and "embed" not in r[key].lower() and r.get("type") != "embeddings"]


def _look():
    wanted = os.environ.get("COROLLARY_LOCAL_MODEL")
    for name, port, path, field in (("Unsloth", 8888, "/v1/models", "data"),
                                    ("LM Studio", 1234, "/api/v0/models", "data"),
                                    ("Ollama", 11434, "/api/tags", "models")):
        listing = _get(port, path)
        rows = listing.get(field) if listing else None
        if not isinstance(rows, list):
            continue
        names = _names(rows, "name" if name == "Ollama" else "id")
        if wanted in names:
            yield Server(name, port, wanted)
        elif name == "Ollama":
            yield Server(name, port, OLLAMA if OLLAMA in names else None)
        elif name == "LM Studio":
            ready = _names([r for r in rows if isinstance(r, dict) and r.get("state") == "loaded"])
            yield Server(name, port, ready[0] if ready else None)
        else:
            yield Server(name, port, names[0] if names else None)


def find():
    """The first server with a model ready, or else the first one running."""
    global _found
    if _found is None:
        idle = None
        for server in _look():
            if server.model:
                _found = server
                return server
            idle = idle or server
        return idle
    return _found


def forget():
    global _found
    _found = None


def missing():
    """Why no answer came, in words for the person chatting."""
    server = find()
    if server is None:
        return "I can't find a local model. Start Unsloth, LM Studio or Ollama and load one."
    if server.model is None:
        return f"{server.name} is running with no model loaded. Load one there and try again."
    return None


def _standard(body, model):
    options = body.get("options", {})
    sent = {"model": model, "messages": body["messages"], "stream": False,
            "max_tokens": options.get("num_predict", 128), "temperature": options.get("temperature", 0)}
    if "seed" in options:
        sent["seed"] = options["seed"]
    if "format" in body:
        sent["response_format"] = {"type": "json_schema", "json_schema": {
            "name": "reply", "strict": True, "schema": body["format"]}}
    return sent


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


def ask(body, *, timeout, limit):
    """Send one request. Return a reply in the shape the readers already check, or None."""
    server = find()
    if server is None or server.model is None:
        return None
    native = server.name == "Ollama"
    path, sent = ("/api/chat", {**body, "model": server.model}) if native else (
        "/v1/chat/completions", _standard(body, server.model))
    conn = http.client.HTTPConnection(HOST, server.port, timeout=timeout)
    try:
        conn.request("POST", path, json.dumps(sent).encode(), _headers())
        reply = conn.getresponse()
        if reply.status != 200:
            forget()
            return None
        raw = reply.read(limit + 1)
    except (OSError, http.client.HTTPException):
        forget()
        raise
    finally:
        conn.close()
    if native or len(raw) > limit:
        return raw
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    choice, = data["choices"]
    message = {k: v for k, v in choice["message"].items() if k in ("role", "content") or k == "tool_calls" and v}
    return json.dumps({"model": body["model"] if data.get("model") == server.model else None, "message": message,
                       "done": True, "done_reason": choice["finish_reason"],
                       **({"error": True} if data.get("error") else {})}).encode()
