"""Check the qualified ordinary session's live surfaces.

Usage: python experiments/live_session_check.py histories.json results.json
Each input is a list of user-message lists. Each HTTP surface replays its own
actual assistant replies. A difference is recorded even when the CLI falls back.

Public regression: python experiments/live_session_check.py --public results.json
Requires the four local pinned public_chat inputs and a qualified release build.
Use a private output path. Public mode reports indexed grades and fails on
transport parity differences or a formal miss. Routed legacy CLI replies are
graded separately. Standalone turns cannot verify internal follow-up state.
"""

import argparse
from collections import Counter
from hashlib import sha256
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
        env={**os.environ, "PYTHONUTF8": "1"},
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


def cli_batch(history):
    out, timing = process([sys.executable, "chat.py"], [*history, "quit"])
    # Interactive stdin is a pipe, so input text is not echoed. The prompts
    # delimit responses (including multiline replies) after the welcome text.
    chunks = re.split(r"(?m)^> ", out)
    cli = [chunk.removesuffix("\n") for chunk in chunks[1:]]
    if cli and cli[-1] == "":
        cli.pop()  # prompt that received quit
    return cli, out, timing


def check_history(base, history):
    rust_out, rust_process = process([str(RUST)], history)
    native = []
    for line in rust_out.splitlines():
        try:
            native.append(json.loads(line))
        except json.JSONDecodeError:
            native.append({"invalid_json": line})
    cli, cli_out, cli_process = cli_batch(history)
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


def timed_reply(session, user):
    start = time.perf_counter()
    reply = session.reply(user)
    return reply, time.perf_counter() - start


def check_public(base, native_session):
    import public_chat as grade

    paths = {
        "chat_completions": "/v1/chat/completions",
        "responses": "/v1/responses",
    }
    names = ("cli", "native", *paths)
    tasks = {}
    for task, (_, _, pin) in grade.PINS.items():
        cases = grade.cases(task)
        questions = [q for q, _ in cases]
        if not valid_histories([questions]) or any(q.strip().casefold() == "reset" for q in questions):
            raise ValueError(f"{task} cannot be replayed as standalone CLI lines")
        cli, _, batch = cli_batch([turn for q in questions for turn in ("reset", q)])
        if batch["returncode"] or len(cli) != 2 * len(cases):
            raise RuntimeError(f"Invalid CLI transcript for {task}: {batch}")
        outcomes = {name: [] for name in names}
        clocks = {name: [] for name in names[1:]}
        hashes = {name: sha256() for name in names}
        evidence = {name: sha256() for name in names[1:]}
        status, kinds, routes, mismatches = Counter(), Counter(), Counter(), {}
        for index, (user, gold) in enumerate(cases):
            reset = native_session.reply("reset")
            reset_cleared = not native_session._turns
            native, elapsed = timed_reply(native_session, user)
            http = {name: api_turn(base, path, [], user) for name, path in paths.items()}
            texts = {"cli": cli[2 * index + 1], "native": native["text"]}
            clocks["native"].append(elapsed * 1000)
            kinds[native["kind"]] += 1
            reasoning = {"native": {key: native[key] for key in ("kind", "evidence")}}
            checks = {
                "reset": reset["kind"] == "reset" and reset_cleared and
                cli[2 * index] == reset["text"] and native_session._turns == [user],
                "cli_text": native_session.prompt == "legacy" or texts["cli"] == texts["native"],
                "native_no_writes": native["evidence"].get("writes") == 0,
            }
            for name, api in http.items():
                ext = api["body"].get("x_corollary") or {}
                status[f"{name}:{api['status']}"] += 1
                clocks[name].append(api["seconds"] * 1000)
                texts[name] = api.get("text")
                reasoning[name] = api.get("reasoning")
                checks[name] = (
                    api["status"] == 200 and texts[name] == texts["native"] and
                    reasoning[name] == reasoning["native"] and
                    all(ext.get(key) == value for key, value in native_session.http.items())
                )
            for name, passed in checks.items():
                if not passed:
                    mismatches.setdefault(name, []).append(index)
            for name, packet in reasoning.items():
                evidence[name].update(json.dumps(packet, sort_keys=True).encode() + b"\n")
            for name, text in texts.items():
                value = grade.extract(text) if text is not None else None
                code = "u" if value is None else "c" if value == gold else "w"
                outcomes[name].append(code)
                hashes[name].update(json.dumps([text, code]).encode() + b"\n")
            routes[(native_session.prompt, outcomes["cli"][-1])] += 1
        tasks[task] = {
            "source_sha256": pin, "rows": len(cases), "cli_batch": batch,
            "grades": {name: dict(Counter(codes)) for name, codes in outcomes.items()},
            "outcomes": {name: "".join(codes) for name, codes in outcomes.items()},
            "reply_grade_sha256": {name: digest.hexdigest() for name, digest in hashes.items()},
            "reasoning_sha256": {name: digest.hexdigest() for name, digest in evidence.items()},
            "reply_ms": {name: grade.distribution(times) for name, times in clocks.items()},
            "http_status": dict(status), "native_kinds": dict(kinds),
            "cli_grade_by_reconstructed_route": {
                f"{route}:{grade_code}": count for (route, grade_code), count in routes.items()
            },
            "mismatch_indices": mismatches,
        }
        print(f"{task}: {len(cases)} rows", flush=True)
    formal = ("multistep_arithmetic_two", "boolean_expressions")
    passed = not any(task["mismatch_indices"] for task in tasks.values()) and all(
        grades.get("c") == tasks[task]["rows"]
        for task in formal for grades in tasks[task]["grades"].values()
    )
    return {"public_tasks": tasks, "public_regression_passed": passed}


def valid_histories(histories):
    return isinstance(histories, list) and all(
        isinstance(history, list) and history and all(
            isinstance(turn, str) and "\n" not in turn and "\r" not in turn
            and turn.strip().lower() not in {"quit", "exit"} for turn in history
        ) for history in histories
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", action="store_true")
    parser.add_argument("histories", type=Path, nargs="?")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.public == (args.histories is not None):
        parser.error("provide a histories file or --public")
    if not args.public:
        histories = json.loads(args.histories.read_text(encoding="utf-8"))
        if not valid_histories(histories):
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
        if args.public:
            result.update(check_public(base, ordinary_native.Session("cli")))
        else:
            result["histories"] = [check_history(base, history) for history in histories]
    finally:
        server.shutdown()
        server.server_close()
        worker.join()
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    return int(args.public and not result["public_regression_passed"])


if __name__ == "__main__":
    sys.exit(main())
