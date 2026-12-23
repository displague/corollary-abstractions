"""Run frozen weight checks or evaluate all four readouts, without a generator.

Use python -B -m experiments.vector_role_trial [--verify] from the root.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import sys
from time import perf_counter
from unittest.mock import patch

import torch

from . import role_score as score
from . import role_vectors as vectors


RESULTS = score.HERE/"results"
PIN = "a2754746dc39b4f7cc9fe76657ac64726e44f3a0fc22f7e8bcbd9d74b06a3ca0"
WIDTHS = dict(lexical=1542, pooled=390, context=1158, mentions=1158)


def read(arm, row, raw):
    if len(raw) != row["bytes"] or sha256(raw).hexdigest() != row["sha256"]:
        raise ValueError("Changed readout")
    data = torch.load(BytesIO(raw), map_location="cpu", weights_only=True)
    weights = data.pop("weights")
    if data != dict(arm=arm, source=vectors.DATA, ridge=vectors.RIDGE):
        raise ValueError("Wrong readout identity")
    if (weights.dtype != torch.float64 or weights.shape != (WIDTHS[arm], 7)
            or weights.numel() != row["parameters"] or not weights.isfinite().all()):
        raise ValueError("Invalid readout parameters")
    return weights


def verify(directory=RESULTS/"role-vectors", manifest=RESULTS/"vector_role_training.json"):
    raw = manifest.read_bytes().replace(b"\r\n", b"\n")
    if sha256(raw).hexdigest() != PIN:
        raise ValueError("Changed fit receipt")
    ledger = json.loads(raw)
    rows = ledger["weights"]
    if (ledger["source"] != vectors.DATA or set(rows) != set(vectors.ARMS)
            or {p.name for p in directory.iterdir()} != {arm+".pt" for arm in rows}):
        raise ValueError("Unexpected readout roster")
    models = {}
    for arm, row in rows.items():
        path = directory/(arm+".pt")
        if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
            raise ValueError("Expected independent files")
        models[arm] = read(arm, row, path.read_bytes())
    return models, ledger


def checked_encoder(ledger):
    encoder = vectors.Encoder()
    if encoder.info != ledger["encoder"] or str(torch.__version__) != ledger["torch"]:
        raise ValueError("Encoder mismatch")
    return encoder


def run(check_only):
    start = perf_counter()
    models, ledger = verify()
    report = dict(verified=len(models), bytes=sum(r["bytes"] for r in ledger["weights"].values()),
                  verify_load_s=round(perf_counter()-start, 4), pin=PIN)
    if check_only:
        return report
    start = perf_counter()
    encoder = checked_encoder(ledger)
    report.update(encoder_load_s=round(perf_counter()-start, 4), encoder=encoder.info,
                  python=sys.version.split()[0], torch=str(torch.__version__),
                  threads=torch.get_num_threads(), blind=score.THIRD, keys=score.THIRD_KEYS,
                  methods={})
    for arm in vectors.ARMS:
        infer = vectors.reader(arm, models[arm], encoder)
        report["methods"][arm] = dict(fresh=score.fresh(infer, third=True),
                                      public=score.public(infer),
                                      first=score.fresh(infer),
                                      second=score.fresh(infer, second=True))
        print(arm, file=sys.stderr, flush=True)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with (patch("socket.socket.connect", side_effect=AssertionError("network")) as dial,
          patch("socket.socket.connect_ex", side_effect=AssertionError("network")) as dial_ex):
        result = run(args.verify)
        dial.assert_not_called()
        dial_ex.assert_not_called()
    print(json.dumps(result, indent=2, sort_keys=True))
