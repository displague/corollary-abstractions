"""Frozen event-tag hypotheses at every token address, before any selection.

The scores are uncalibrated. They carry no authority to assert a role, bind an
actor or action, write a fact, or interpret a turn's purpose.
"""
import ctypes
from hashlib import sha256
import json
from pathlib import Path

import torch

import event_reader
from event_roles import TOKEN, tokens
import inventory_native as native


ARM = "joint"
MODES = ("source", "query", "pos")
TAGS = ("other", "proper_name_or_actor", "verb_or_predicate", "bystander")
SCHEMA = "event-proposals-v1"
_ERRORS = (ValueError, OverflowError, ctypes.ArgumentError, OSError)


class EventProposals:
    """One existing three-seed joint panel, retained without its decision gate."""

    def __init__(self, library=None):
        self.models = event_reader.load(ARM)
        receipt = (event_reader.BASE / "event_fit.json").read_text(encoding="utf8")
        if sha256(receipt.encode()).hexdigest() != event_reader.PIN:
            raise ValueError("Changed event training receipt")
        weights = json.loads(receipt)[ARM]["weights"]
        self.pins = tuple(weights[f"mention-{m.seed}"]["sha256"] for m in self.models)

        self.native = ()
        self.library_sha256 = None
        if library is not None:
            path = Path(library).resolve(strict=True)
            self.library_sha256 = sha256(path.read_bytes()).hexdigest()
            self.native = tuple(native.qualify(m, path) for m in self.models)
            if sha256(path.read_bytes()).hexdigest() != self.library_sha256:
                raise ValueError("Changed native library during qualification")

    @staticmethod
    def _scores(model, ids, backend):
        """Keep the gate as evidence too. A close tie is a valid hypothesis."""
        if backend is not None:
            try:
                good, logits = native._arrays(backend.logits(ids[0].tolist()))
                return good.tolist(), logits.tolist(), "rust"
            except _ERRORS:
                # Invalid native buffers may be retried through the pinned model.
                used = "torch-retry"
        else:
            used = "torch"
        good, logits = model(ids)
        if not bool(torch.isfinite(good).all() and torch.isfinite(logits).all()):
            raise ValueError("Non-finite event logits")
        return good[0].tolist(), logits[0].T.tolist(), used

    @torch.inference_mode()
    def propose(self, raw, *, source_id, mode):
        """Return scores by source token index, with half-open character offsets.

        The caller supplies the source identity and the interpretation context:
        no mode is inferred from text, and every valid token carries all four
        scores from each independent seed. The source text stays with the caller.
        """
        if not isinstance(raw, str) or not isinstance(source_id, str) or not source_id:
            raise ValueError("Expected raw text and a nonempty source identity")
        if mode not in MODES:
            raise ValueError("Unknown event mode")
        result = dict(schema=SCHEMA, source_id=source_id, mode=mode, status="unsupported",
                      token_addresses=[], seeds=[], tag_order=list(TAGS),
                      trace=dict(arm=ARM, receipt_sha256=event_reader.PIN,
                                 library_sha256=self.library_sha256,
                                 width=event_reader.fit.reader.WIDTH,
                                 native_tolerance=native.TOLERANCE if self.native else None))
        # Preserve the original tokenizer and bounds. A missing proposal is
        # explicit rather than silently truncating or changing its context.
        if not raw.isascii():
            result["reason"] = "non_ascii"
            return result
        if len(raw) > 600:
            result["reason"] = "character_limit"
            return result
        words = tokens(raw)
        if not words:
            result["reason"] = "token_limit" if TOKEN.search(raw) else "empty"
            return result
        matches = tuple(TOKEN.finditer(raw))
        if words != tuple(m.group() for m in matches):
            raise ValueError("Source token alignment changed")

        vocabulary = self.models[0].vocab
        prepared = event_reader.fit.prepare(words, mode, vocabulary)
        ids = event_reader.fit.reader.inputs([prepared], vocabulary, False)
        n = len(words)
        result["status"] = "ok"
        result["token_addresses"] = [
            dict(index=i, start=match.start(), end=match.end(), input_id=ids[0, i+1].item())
            for i, match in enumerate(matches)
        ]
        result["trace"]["mode_input_id"] = ids[0, 0].item()
        for i, (model, pin) in enumerate(zip(self.models, self.pins, strict=True)):
            backend = self.native[i] if self.native else None
            good, tags, used = self._scores(model, ids, backend)
            result["seeds"].append(dict(seed=model.seed, weights_sha256=pin, backend=used,
                                        qualification_max_abs=(backend.qualification_error
                                                               if backend is not None else None),
                                        presence_logits=good, mode_logits=tags[0],
                                        token_logits=tags[1:n+1]))
        return result
