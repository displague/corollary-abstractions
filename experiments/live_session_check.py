"""Collect ungraded replies from the qualified ordinary session's live surfaces.

Usage: python experiments/live_session_check.py histories.json results.json
Each input is a list of user-message lists. Each HTTP surface replays its own
actual assistant replies. A difference is recorded even when the CLI falls back.
"""

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
MODEL = "corollary/ordinary"
TIMEOUT = 120
RUST = ROOT / "experiments" / "rust_executor" / "target" / "release" / (
    "ordinary.exe" if os.name == "nt" else "ordinary"
)


def process(command, messages):
    start = time.perf_counter()
    completed = subprocess.run(
        command, cwd=ROOT, input="\n".join(messages) + "\n",
        capture_output=True, encoding="utf-8", timeout=TIMEOUT,
    )
    return completed.stdout, {
        "seconds": time.perf_counter() - start,
        "returncode": completed.returncode,
        "stderr": completed.stderr,
    }


def request(base, path, payload=None):
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(base + path, data=data,
                                 headers={"Content-Type": "application/json"})
    start = time.perf_counter()
    try:
        response = urllib.request.urlopen(req, timeout=TIMEOUT)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        status = response.code
        body = json.load(response)
    return {"seconds": time.perf_counter() - start, "status": status, "body": body}


def api_turn(base, path, history, user):
    history.append({"role": "user", "content": user})
    key = "messages" if path.endswith("completions") else "input"
    reply = request(base, path, {"model": MODEL, key: history})
    body = reply["body"]
    if reply["status"] == 200:
        if key == "messages":
            reply["text"] = body["choices"][0]["message"]["content"]
        else:
            reply["text"] = "".join(
                part["text"] for item in body["output"]
                if item["type"] == "message" and item["role"] == "assistant"
                for part in item["content"] if part["type"] == "output_text"
            )
        reply["reasoning"] = body.get("x_corollary", {}).get("reasoning")
        history.append({"role": "assistant", "content": reply["text"]})
    return reply


def compare(user, native, cli, chat, responses):
    expected = (
        {key: native[key] for key in ("kind", "evidence")}
        if isinstance(native, dict) and {"kind", "evidence"} <= native.keys()
        else None
    )
    text = native.get("text") if isinstance(native, dict) else None
    return {
        "user": user, "rust": native, "cli": cli,
        "chat_completions": chat, "responses": responses,
        "cli_text_match": text is not None and cli == text,
        "chat_text_match": text is not None and chat.get("text") == text,
        "responses_text_match": text is not None and responses.get("text") == text,
        "chat_reasoning_match": expected is not None and chat.get("reasoning") == expected,
        "responses_reasoning_match": expected is not None and responses.get("reasoning") == expected,
    }


def check_history(base, history):
    rust_out, rust_process = process([str(RUST)], history)
    native = []
    for line in rust_out.splitlines():
        try:
            native.append(json.loads(line))
        except json.JSONDecodeError:
            native.append({"invalid_json": line})
    cli_out, cli_process = process([sys.executable, "chat.py"], [*history, "quit"])
    # Interactive stdin is a pipe, so input text is not echoed. The prompts
    # delimit responses (including multiline replies) after the welcome text.
    chunks = re.split(r"(?m)^> ", cli_out)
    cli = [chunk.removesuffix("\n") for chunk in chunks[1:]]
    if cli and cli[-1] == "":
        cli.pop()  # prompt that received quit
    chat_history, responses_history = [], []
    rows = []
    for index, user in enumerate(history):
        chat = api_turn(base, "/v1/chat/completions", chat_history, user)
        responses = api_turn(base, "/v1/responses", responses_history, user)
        rows.append(compare(user, native[index] if index < len(native) else None,
                            cli[index] if index < len(cli) else None, chat, responses))
    return {"rust_process": rust_process, "cli_process": cli_process,
            "rust_count": len(native), "cli_count": len(cli),
            "rust_stdout": rust_out, "cli_stdout": cli_out, "turns": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("histories", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    histories = json.loads(args.histories.read_text(encoding="utf-8"))
    if not isinstance(histories, list) or any(
        not isinstance(history, list) or not history or any(
            not isinstance(turn, str) or "\n" in turn or "\r" in turn
            or turn.strip().lower() in {"quit", "exit"} for turn in history
        ) for history in histories
    ):
        parser.error("expected nonempty lists of single-line user strings (excluding quit/exit)")

    sys.path.insert(0, str(ROOT / "scripts"))
    import ordinary_native

    if not ordinary_native.available() or not RUST.is_file():
        parser.error("ordinary native session or release binary is unavailable; qualify first")

    import serve_chat

    start = time.perf_counter()
    server, _ = serve_chat.build_server(ROOT, 0)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    result = {"server_start_seconds": time.perf_counter() - start}
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        result["models"] = request(base, "/v1/models")
        result["capabilities"] = request(base, "/v1/capabilities")
        result["histories"] = [check_history(base, history) for history in histories]
    finally:
        server.shutdown()
        server.server_close()
        worker.join()
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")


if __name__ == "__main__":
    main()
