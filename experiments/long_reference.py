"""Offline longer-answer baseline. Run as python -m experiments.long_reference."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
from time import perf_counter
from unittest.mock import patch

from . import public_chat as public

REV = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
FILE = "dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee"
MODEL = public.QWEN.parents[2]/"models--Qwen--Qwen2.5-1.5B-Instruct"/"snapshots"/REV
FORMAT = ("Answer the user's question. You may reason briefly. Finish with a line of the "
          "form 'Final: X' where X is just the number, True or False, without units.")
TRANSFER = ("Track the exchange across messages. Acknowledge observations briefly. "
            "For net change give a signed number, positive for gains, negative for losses. "
            "Use Unknown when the evidence is insufficient. "
            "Finish answers with a line 'Final: X' where X is just the number or Unknown.")
CAP = 192
NUMERIC = ("Solve the user's word problem. You may reason briefly. Finish with a line "
           "of the form 'Final: X' where X is just the number without units. "
           "When the facts are insufficient, use 'Final: Unknown'.")


def decode(reply):
    last = reply.strip().splitlines()
    if not last:
        return None
    match = re.fullmatch(r"(?:\*\*)?final(?: answer)?\s*:\s*(?:\*\*)?(.+?)\s*", last[-1], re.I)
    if not match and len(last) != 1:
        return None
    token = (match[1] if match else last[0]).strip().strip("*").strip()
    if token.lower().rstrip(".") == "unknown":
        return "unknown"
    return public.parse(token)


def last_literal(reply):
    literals = re.findall(rf"\b(?:true|false)\b|{public.NUMBER}", reply, re.I)
    return public.parse(literals[-1]) if literals else None


def files():
    hashes = {f.name: public.digest(f) for f in MODEL.iterdir()
              if f.suffix in (".safetensors", ".json", ".txt")}
    if hashes.get("model.safetensors") != FILE:
        raise ValueError("Missing or changed reference weights")
    return hashes


def conversation(prompt, question):
    return [dict(role="system", content=prompt), dict(role="user", content=question)]


def load():
    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True, trust_remote_code=False,
                                        padding_side="left")
    model = AutoModelForCausalLM.from_pretrained(
        MODEL, local_files_only=True, trust_remote_code=False, use_safetensors=True,
        dtype=torch.float16).to("cuda").eval()
    eos = model.generation_config.eos_token_id
    ends = {eos} if isinstance(eos, int) else set(eos)

    def generate(messages):
        prompts = [tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True)
                   for m in messages]
        x = tok(prompts, add_special_tokens=False, padding=True, return_tensors="pt").to("cuda")
        output = model.generate(**x, do_sample=False, num_beams=1, max_new_tokens=CAP,
                                pad_token_id=tok.pad_token_id)
        rows = output[:, x.input_ids.shape[1]:].tolist()
        return [(tok.decode(ids, skip_special_tokens=True), not any(i in ends for i in ids))
                for ids in rows]

    return generate, dict(revision=REV, device=torch.cuda.get_device_name(0),
                          python=platform.python_version(), transformers=transformers.__version__,
                          torch=str(torch.__version__), dtype="float16", cap=CAP, mode="greedy")


def timed(generate, messages):
    start = perf_counter()
    answer, = generate([messages])
    return answer, (perf_counter()-start)*1000


def outcome(raw, cut, gold):
    guess = None if cut else decode(raw)
    return "u" if guess is None or guess == "unknown" else "c" if guess == gold else "w"


def benchmark(generate, task, rows, prompt=FORMAT):
    digest = sha256()
    codes, permissive, samples = "", "", []
    cut_count = 0
    start = perf_counter()
    for i in range(0, len(rows), 32):
        chunk = rows[i:i+32]
        responses = generate([conversation(prompt, q) for q, _ in chunk])
        for (_, gold), (raw, cut) in zip(chunk, responses, strict=True):
            digest.update(json.dumps([raw, cut]).encode()+b"\n")
            cut_count += cut
            codes += outcome(raw, cut, gold)
            guess = None if cut else last_literal(raw)
            permissive += "u" if guess is None else "c" if guess == gold else "w"
        print(task, len(codes), "correct", codes.count("c"), "truncated", cut_count, flush=True)
    seconds = perf_counter()-start
    for i in range(0, len(rows), 50):
        q, gold = rows[i]
        (raw, cut), ms = timed(generate, conversation(prompt, q))
        samples.append([i, outcome(raw, cut, gold), round(ms, 4)])
    return dict(total=len(rows), correct=codes.count("c"), wrong=codes.count("w"),
                unscored=codes.count("u"), outcomes=codes, truncated=cut_count,
                last_hits=permissive.count("c"), last_outcomes=permissive,
                answers=digest.hexdigest(), source=public.PINS[task][2], batch_size=32,
                batch_seconds=round(seconds, 3), samples=samples)


def dialogues(generate, *, units=False):
    if units:
        from .unit_blind import CASES
    else:
        from .transfer_blind import CASES
    digest = sha256()
    results = {}
    for label, turns, answers in CASES:
        messages = [dict(role="system", content=TRANSFER)]
        records = []
        for turn in turns:
            messages.append(dict(role="user", content=turn))
            (reply, cut), ms = timed(generate, messages)
            digest.update(json.dumps([reply, cut]).encode()+b"\n")
            messages.append(dict(role="assistant", content=reply))
            guess = None if cut else decode(reply)
            records.append(dict(value=None if guess is None else str(guess), cut=cut, ms=round(ms, 4),
                                last=None if cut or last_literal(reply) is None else str(last_literal(reply))))
        results[label] = records
        print(label, len(records), "turns", flush=True)
    return dict(dialogues=results, digest=digest.hexdigest(), instruction=TRANSFER,
                cases=sha256(json.dumps(CASES).encode()).hexdigest())


def requests(generate, prompt=FORMAT):
    """Complete fresh single requests, using the same prompt as the public benchmark."""
    from .word_blind import CASES
    digest = sha256()
    predictions = {}
    for key, question, _, _ in CASES:
        (raw, cut), ms = timed(generate, conversation(prompt, question))
        digest.update(json.dumps([raw, cut]).encode()+b"\n")
        guess = None if cut else decode(raw)
        last = None if cut else last_literal(raw)
        predictions[key] = dict(value=None if guess is None else str(guess),
                                last=None if last is None else str(last),
                                ms=round(ms, 4), cut=cut)
    return dict(predictions=predictions, digest=digest.hexdigest(), instruction=prompt,
                cases=sha256(json.dumps(CASES).encode()).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--dialogues", action="store_true")
    group.add_argument("--units", action="store_true")
    group.add_argument("--requests", action="store_true")
    group.add_argument("--numeric", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TOKENIZERS_PARALLELISM"] = "false"
    import torch
    torch.set_num_threads(1)
    hashes = files()
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        start = perf_counter()
        generate, system = load()
        system["load_s"] = round(perf_counter()-start, 3)
        (warm, cut), _ = timed(generate, conversation(NUMERIC if args.numeric else FORMAT, "What is 7 times 3?"))
        system["warmup_correct"] = not cut and decode(warm) == 21
        if args.numeric:
            result = requests(generate, NUMERIC)
            result["svamp"] = benchmark(generate, "SVAMP", public.cases("SVAMP"), NUMERIC)
        elif args.requests:
            result = requests(generate)
        elif args.dialogues or args.units:
            result = dialogues(generate, units=args.units)
        else:
            results = {k: benchmark(generate, k, public.cases(k)) for k in public.PINS}
            result = dict(tasks=results, instruction=FORMAT)
    if hashes != files():
        raise ValueError("Changed LLM checkpoint")
    with args.out.open("x", encoding="utf8", newline="\n") as out:
        json.dump(dict(**result, system=system, files=hashes), out, indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
