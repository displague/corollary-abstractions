"""Exact, read-only reference questions inside chat.

Use corpus-authored explanations and formula spellings, and scale_laws
for the parsed scaling structures. Do not open the bulk workbooks, claim a
theorem was proved, or treat an analogous formula as a change of subject.
The caller still owns the current calculation and all personal context.

Predictions registered before measuring:
* Every named scaling law has an authored explanation and formula. Exact
  title lookup also reaches Hooke's law, which isn't a scaling command.
* Speed and density have a typed match with unique roles. Rectangle area
  and force have the same response to scaling the two factors but do not
  determine a unique assignment by exponent. Speed and force do not match.
* On targeted controls a bare substring match will steal a change question.
  The reference path must ignore all five turns in the running dialogue.
* No tensor import. Expect a cold CPU lookup under 200 ms excluding interpreter
  startup and a warm definition to take less than 5 ms on this checkout.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

if __package__:
    from . import scale_laws
else:
    import scale_laws

from decompose import INGESTED_CORPUS_PREFIXES  # noqa: E402


def _key(text: str) -> str:
    return " ".join(text.casefold().replace("’", "'").split())


@lru_cache(maxsize=1)
def _library():
    """Index only authored data, retaining no node trees or conversation history."""
    laws = scale_laws.laws()
    by_id = {law.statement_id: law for law in laws}
    names = {}
    entries = {}
    root = Path(__file__).resolve().parents[1] / "data"
    for path in sorted(root.glob("*/nodes.json")):
        if path.parent.name.startswith(INGESTED_CORPUS_PREFIXES):
            continue
        corpus = json.loads(path.read_text(encoding="utf-8"))
        if corpus.get("corpus_id", "").startswith(INGESTED_CORPUS_PREFIXES):
            continue
        for node in corpus["statement_nodes"]:
            sid = node["statement_id"]
            semantic = node["semantic_interpretation"]
            meaning = semantic["statement_meaning"].rstrip(".")
            formula = node["formal_statement"]["canonical_ascii"]
            scope = ". ".join(semantic.get("regularity_conditions", []))
            entries[sid] = (
                f"{meaning}.  {formula}"
                + (f"\n{scope.rstrip('.')}." if scope else "")
                + f"\n[{sid}, {node['epistemic_status']}]"
            )
            for name in (_key(node["title"]), _key(sid)):
                if names.setdefault(name, sid) != sid:
                    names[name] = None  # Ambiguous titles require an exact id.
    for law in laws:
        names[law.output] = law.statement_id
    return entries, names, by_id


def _resolve(subject: str) -> tuple[str | None, scale_laws.Law | None]:
    entries, names, by_id = _library()
    name = subject.removeprefix("the ")
    sid = names.get(subject, names.get(scale_laws.ALIASES.get(name, name)))
    return entries.get(sid), by_id.get(sid)


def _degrees(law: scale_laws.Law) -> list[int]:
    # Constants count in a skeleton, but are fixed in a scaling comparison.
    return sorted(law.powers.values())


def _compare(left: scale_laws.Law, right: scale_laws.Law) -> str:
    formulas = (f"{left.output.capitalize()} ({left.formula}) and "
                f"{right.output} ({right.formula})")
    if _degrees(left) != _degrees(right):
        return f"{formulas} respond differently to changes in their inputs."
    result = f"{formulas} scale the same way under their respective assumptions. "
    if left.typed != right.typed:
        if len(set(left.powers.values())) < len(left.inputs):
            return result + "The powers alone don't tell me which factors to pair."
        return result + "Their constants or input roles differ."
    if _degrees(left) == [-1, 1]:
        result = f"{formulas} are both ratios. "
    pairs = []
    for source in left.inputs:
        matches = [target for target in right.inputs
                   if left.powers[source] == right.powers[target]
                   and left.classes[source] == right.classes[target]]
        if len(matches) != 1:
            return result + "More than one pairing is possible."
        pairs.append(f"{source} to {matches[0]}")
    return result + "I can match " + " and ".join(pairs) + " by their roles."


def reply(text: str) -> str | None:
    """Require a whole reference request. Leave changes and follow-ups to chat."""
    query = _key(text).rstrip(" ?!.")
    query = re.sub(r"^(?:please |(?:can|could|would) you (?:please )?)", "", query)
    query = re.sub(r",? please$", "", query)

    pair = (re.fullmatch(r"(?:how )?are (.+?) and (.+) (?:related|similar|alike)", query)
            or re.fullmatch(r"what(?: is|'s) the relationship between (.+?) and (.+)", query)
            or re.fullmatch(r"what do (.+?) and (.+) have in common", query)
            or re.fullmatch(r"compare (.+?) (?:and|to|with) (.+)", query))
    if pair:
        _, left = _resolve(pair[1])
        _, right = _resolve(pair[2])
        if left and right and left != right:
            return _compare(left, right)
        return None

    similar = re.fullmatch(
        r"(?:(?:which|what) (?:other )?(?:formulas|equations|laws) "
        r"(?:are (?:structurally )?similar to|scale like)|what else (?:works|scales) like) (.+)",
        query,
    )
    if similar:
        _, law = _resolve(similar[1])
        if not law:
            return None
        laws = _library()[2]
        peers = [other.output for other in laws.values()
                 if other != law and _degrees(other) == _degrees(law)]
        if not peers:
            return f"I found no other scaling match for {law.output} among my {len(laws)} formulas."
        return (f"Among my {len(laws)} scaling formulas, these respond like {law.output} "
                f"when corresponding inputs change by the same factors — {', '.join(peers)}.")

    subject = (re.fullmatch(
        r"(?:what is|what's|explain|define|tell me about|show me|give me|look up|"
        r"how (?:do (?:i|you|we)|can i|to) (?:calculate|find|compute)) (.+)", query,
    ) or re.fullmatch(r"what does (.+) mean", query))
    if subject:
        # Try exact titles first. "Definition of pH" is itself a title.
        query = subject[1]
        entry, _ = _resolve(query)
        if entry:
            return entry
    formula = re.fullmatch(r"(?:the )?(?:formula|equation|definition) (?:for|of) (.+)", query)
    if formula:
        return _resolve(formula[1])[0]
    if re.fullmatch(r"[\w-]+(?:\.[\w-]+){2,}", query):
        return _resolve(query)[0]
    return None
