"""ADR 0080. Unassisted public questions, full-reply timing and strict answer coverage.

Run each mode in a separate process. No benchmark text or predictions are published.
Only --fetch may access the network, and it accepts only pinned data, never code.
"""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from math import ceil
import os
from pathlib import Path
import platform
import re
from statistics import median
import sys
from time import perf_counter
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data_sources/archives/public-chat"
WEIGHTS = ROOT / "experiments/results"
BBH = "suzgunmirac/BIG-Bench-Hard/9ee07bd481feebf959a6b59d61ea57bdcf30964d/bbh"
SVAMP = "arkilpatel/SVAMP/78e727689e1c1bebfc4be39c446898e8e10b0518"
PINS = {
    "SVAMP": (SVAMP, 1000, "5be77703a6d891ae476d7c082787ad361392aa02453b132516cdd5f4e7934e3e"),
    "object_counting": (BBH, 250, "8acef14dbbdd40d2326ef7755750b6b5fe919fef06276af1bab3f1c297f022ff"),
    "multistep_arithmetic_two": (BBH, 250, "c9d5a6433c9b78256422a15c78463949c8bec8d85607aa28b52d7234ad4a8595"),
    "boolean_expressions": (BBH, 250, "ea6c754ec005e2d3f2d085d349a740f593b5764f32ea4638ffed4cfc0061b12a"),
}
QWEN = (Path.home() / ".cache/huggingface/hub/models--Qwen--Qwen2.5-0.5B-Instruct"
        / "snapshots/7ae557604adf67be50417f59c2c2f167def9a775")
QWEN_PIN = "fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe"
FORMAT = "Give only the final answer as a number or True or False. Do not show steps."
NUMBER = r"[+-]?(?:\d+/\d+|\d+(?:\.\d+)?)"
SPAN = rf"(?:{NUMBER}|(?:half|{NUMBER} of) (?:a|an)) (?:minute|hour|day|week)s?"
RATE = rf"{NUMBER} [a-z]+ per (?:minute|hour|day|week)"
# Evaluation only. Never count a number in the input, a question, or a worked expression.
RESULTS = (
    rf"I get ({NUMBER})(?: [^\W\d_]+)? from \d+ × \d+(?: ÷ \d+)?\.",
    rf"At {RATE} for {SPAN}, that would be ({NUMBER}) [a-z]+\.",
    rf"That's ({NUMBER}) [a-z]+ in {SPAN} at {RATE}\.",
)


def cases(task, *, fetch=False):
    repo, expected, pin = PINS[task]
    file = DATA / (task+".json")
    if not file.exists() and fetch:
        from urllib.request import urlopen
        with urlopen(f"https://raw.githubusercontent.com/{repo}/{file.name}", timeout=30) as response:
            raw = response.read(2_000_000)
        if sha256(raw).hexdigest() != pin:
            raise ValueError(f"Unexpected download for {task}")
        file.parent.mkdir(parents=True, exist_ok=True)
        with file.open("xb") as out:
            out.write(raw)
    data = file.read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError(f"Wrong input bytes for {task}")
    source = json.loads(data)
    if task == "SVAMP":
        rows = [(r["Body"].strip()+" "+r["Question"].strip(), str(r["Answer"])) for r in source]
    else:
        rows = [(r["input"], r["target"]) for r in source["examples"]]
    rows = [(q, parse(a)) for q, a in rows]
    if len(rows) != expected or any(not q.strip() or a is None for q, a in rows):
        raise ValueError(f"Missing input or unsupported label in {task}")
    return rows


def parse(text):
    """Use strings for Booleans so Python never equates True to 1."""
    text = text.strip().removesuffix(".")
    if text.casefold() in ("true", "false"):
        return text.casefold()
    if re.fullmatch(NUMBER, text):
        try:
            return Fraction(text)
        except (ValueError, ZeroDivisionError):
            return None
    return None


def extract(reply):
    for pattern in RESULTS:
        match = re.fullmatch(pattern, reply)
        if match:
            return parse(match[1])
    return parse(reply)


def controls(rows):
    constant = last = 0
    for question, gold in rows:
        choice = "true" if isinstance(gold, str) else Fraction(1)
        constant += choice == gold
        literals = re.findall(rf"\b(?:True|False)\b|{NUMBER}", question, flags=re.I)
        last += bool(literals) and parse(literals[-1]) == gold
    return {"constant_one_or_true": constant, "last_literal": last}


def distribution(times):
    if not times:
        return None
    ordered = sorted(times)
    return dict(p50_ms=round(median(ordered), 4), p95_ms=round(ordered[ceil(.95*len(times))-1], 4))


def summary(records):
    counts = Counter(status for status, _ in records)
    times = [ms for _, ms in records]
    right = [ms for status, ms in records if status == "correct"]
    return dict(total=len(records), correct=len(right), wrong=counts["wrong"],
                unscored=counts["unscored"], all_replies=distribution(times),
                correct_only=distribution(right),
                total_ms_per_correct=round(sum(times)/len(right), 3) if right else None)


def digest(path):
    from hashlib import file_digest
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def files(mode):
    if mode == "qwen":
        hashes = {f.name: digest(f) for f in QWEN.iterdir() if f.suffix in (".safetensors", ".json", ".txt")}
        if hashes.get("model.safetensors") != QWEN_PIN:
            raise ValueError("Missing or changed reference checkpoint")
        return hashes
    names = ["natural_reader_v2.pt"]
    names += [f"quantity-identity/{kind}-{seed}.pt"
              for kind in ("mixed", "links") for seed in (11, 23, 47)]
    hashes = {name: digest(WEIGHTS/name) for name in names}
    if mode == "participants":
        import participant_lexicon
        hashes["wordnet"] = participant_lexicon.SHA256
        for name, expected in json.loads((WEIGHTS/"participant_history.json").read_bytes())["hashes"].items():
            if name.startswith("participant-readers/closed-"):
                continue
            if digest(WEIGHTS/name) != expected:
                raise ValueError("Participant dependency changed")
            hashes[name] = expected
    return hashes


def qwen(max_tokens=16):
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(QWEN, local_files_only=True, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(
        QWEN, local_files_only=True, trust_remote_code=False, use_safetensors=True,
        dtype=torch.float16).to("cuda").eval()
    eos = model.generation_config.eos_token_id
    ends = {eos} if isinstance(eos, int) else set(eos)

    def reply(question):
        messages = [dict(role="system", content=FORMAT), dict(role="user", content=question)]
        prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        x = tokenizer(prompt, add_special_tokens=False, return_tensors="pt").to("cuda")
        generated = model.generate(**x, do_sample=False, max_new_tokens=max_tokens, num_beams=1,
                                   pad_token_id=tokenizer.eos_token_id)
        ids = generated[0, x.input_ids.shape[1]:].tolist()
        return tokenizer.decode(ids, skip_special_tokens=True), ids[-1] not in ends

    return lambda: reply, dict(device=torch.cuda.get_device_name(0), dtype="fp16",
                               transformers=transformers.__version__, instruction=FORMAT,
                               revision=QWEN.name, max_tokens=max_tokens, decoding="greedy")


def format_check(rows):
    """Separate short-answer compliance from an exploratory last-literal count."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    import torch

    torch.set_num_threads(1)
    hashes = files("qwen")
    outputs = sha256()
    cut = strict = last = 0
    sample = rows[::10]
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        fresh, system = qwen(160)
        for question, gold in sample:
            reply, truncated = fresh()(question)
            outputs.update(json.dumps([reply, truncated]).encode()+b"\n")
            if truncated:
                cut += 1
                continue
            strict += parse(reply) == gold
            last += controls([(reply, gold)])["last_literal"]
    if files("qwen") != hashes:
        raise ValueError("Changed weights")
    return dict(mode="format", system=system, checkpoints=hashes, python=platform.python_version(),
                torch=str(torch.__version__), source=PINS["SVAMP"][2], stride=10,
                total=len(sample), truncated=cut, strict=strict, last_literal=last,
                outputs_sha256=outputs.hexdigest())


def corollary(mode):
    from dialogue import Chat

    # Replay the original pre-expression baseline from ADR 0080.
    chat = Chat(participants=mode == "participants", profile="standard", expression=None)
    chat._load()
    chat.problems._models()
    if chat.reader != "loaded" or chat.problems.status != "loaded":
        raise ValueError("Missing offline weights")
    frozen = chat.problems

    def fresh():
        chat.reply("reset")
        chat.problems.models, chat.problems.links = frozen.models, frozen.links
        chat.problems.status = "loaded"
        if chat.recent or chat.local or chat.problems.problem:
            raise AssertionError("Chat not reset")
        return lambda question: (chat.reply(question), False)

    return fresh, dict(device="cpu", threads=1)


def measure(mode, datasets):
    os.environ["HF_HUB_OFFLINE"] = "1"
    import torch

    torch.set_num_threads(1)
    hashes = files(mode)
    results, total = {}, []
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        start = perf_counter()
        fresh, system = qwen() if mode == "qwen" else corollary(mode)
        load_seconds = perf_counter()-start
        # Unscored warm-up and known positive control, separate from the four public sets.
        probe = "If I walk 50 miles per day, how far could I walk in 50 days?"
        warm, truncated = fresh()(probe)
        scorer = parse if mode == "qwen" else extract
        control = not truncated and scorer(warm) == 2500
        print(mode, "setup", round(load_seconds, 2), "warm-up correct", control, flush=True)
        for task, rows in datasets.items():
            records, outputs = [], sha256()
            cut = 0
            for question, gold in rows:
                respond = fresh()
                start = perf_counter()
                reply, truncated = respond(question)
                ms = 1000*(perf_counter()-start)
                cut += truncated
                guess = None if truncated else scorer(reply)
                status = "unscored" if guess is None else "correct" if guess == gold else "wrong"
                records.append((status, ms))
                outputs.update(json.dumps([reply, truncated, status]).encode()+b"\n")
            total.extend(records)
            results[task] = dict(**summary(records), truncated=cut, outputs_sha256=outputs.hexdigest(),
                                 controls=controls(rows), source=PINS[task][2])
            print(task, results[task], flush=True)
            results[task]["outcomes"] = "".join(status[0] for status, _ in records)
            results[task]["elapsed_us"] = [round(ms*1000) for _, ms in records]
    if files(mode) != hashes:
        raise ValueError("Changed weights")
    return dict(mode=mode, system=system, checkpoints=hashes, python=platform.python_version(),
                torch=str(torch.__version__), setup_seconds=round(load_seconds, 4),
                warmup_correct=control, tasks=results, overall=summary(total))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Verify or fetch only the four JSON data files")
    parser.add_argument("--mode", choices=("default", "participants", "qwen", "format"))
    parser.add_argument("--output", type=Path, help="Write aggregate measurements to a new file")
    args = parser.parse_args()
    if not args.mode and (not args.fetch or args.output):
        parser.error("Choose --mode to measure or --fetch to prepare data")
    datasets = {k: cases(k, fetch=args.fetch) for k in PINS}
    for k, rows in datasets.items():
        print(k, len(rows), controls(rows))
    if args.mode:
        # The research tree has its own tokenizers.py. Keep it off Transformers'
        # import path, and support both script and module invocation.
        here = Path(__file__).resolve().parent
        if args.mode in ("qwen", "format"):
            sys.path[:] = [entry for entry in sys.path if Path(entry).resolve() != here]
        elif __package__:
            sys.path.insert(0, str(here))
        report = format_check(datasets["SVAMP"]) if args.mode == "format" else measure(args.mode, datasets)
        print(report.get("overall", report))
        if args.output:
            with args.output.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(report, f, indent=2, sort_keys=True)
                f.write("\n")


if __name__ == "__main__":
    main()
