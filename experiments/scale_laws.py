"""Read exact multiplicative changes from a named subset of corpus equations.

Predictions registered before the first run:
* The twenty named outputs below compile from four disciplines. Speed,
  density and molarity share one typed skeleton and one change rule.
* Doubling a length can halve curvature, double circumference, quadruple
  area or multiply volume by eight. A policy that echoes the input factor
  must fail, even with the right input name.
* Doubling separation quarters both inverse-square forces. Altering the
  exponent in a copied node changes the result without changing its name.

The lexicon binds slots to English. Only the parsed template supplies the
arithmetic. Factors compare two instances of the same law under its stated
conditions, with fixed constants and unchanged unmentioned inputs.
"""

from __future__ import annotations

import json
import sys
from copy import deepcopy
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import match_signatures as ms  # noqa: E402


_DATA = Path(__file__).resolve().parents[1] / "data"

# Include the output slot so a reversed or renamed template fails visibly.
# A parameter can vary between instances (e.g. two different masses).
# Only slots declared constant are fixed by the schema.
_NAMES = {
    "physics.materials.mass_density":
        dict(RATE="density", QUANTITY="mass", INTERVAL="volume"),
    "physics.kinematics.average_speed":
        dict(RATE="speed", QUANTITY="distance", INTERVAL="time"),
    "chemistry.solutions.molarity_definition":
        dict(CONCENTRATION="molarity", AMOUNT="moles", VOLUME="volume"),
    "physics.mechanics.newton_second_law":
        dict(FORCE="force", INERTIA="mass", RESPONSE="acceleration"),
    "physics.circuits.ohms_law":
        dict(POTENTIAL="voltage", FLOW="current", RESISTANCE="resistance"),
    "geometry.area_formulas.circle_area_formula":
        dict(AREA="circle area", RADIUS="radius"),
    "geometry.surface_area_formulas.sphere_surface_area":
        dict(AREA="sphere surface area", RADIUS="radius"),
    "geometry.volume_formulas.sphere_volume_formula":
        dict(VOLUME="sphere volume", RADIUS="radius"),
    "geometry.area_formulas.rectangle_area_formula":
        dict(AREA="rectangle area", DIM1="length", DIM2="width"),
    "geometry.area_formulas.triangle_area_formula":
        dict(AREA="triangle area", BASE="base", HEIGHT="height"),
    "physics.gravitation.newton_universal_gravitation":
        dict(COUPLING="gravitational force", SOURCE1="first mass",
             SOURCE2="second mass", SEPARATION="distance"),
    "physics.electromagnetism.coulombs_law":
        dict(COUPLING="electric force", SOURCE1="first charge",
             SOURCE2="second charge", SEPARATION="distance"),
    "physics.mechanics.kinetic_energy":
        dict(ENERGY="kinetic energy", MASS="mass", SPEED="speed"),
    "geometry.circle_formulas.circle_circumference_formula":
        dict(CIRCUMFERENCE="circumference", RADIUS="radius"),
    "geometry.area_formulas.square_area_formula":
        dict(AREA="square area", SIDE="side"),
    "geometry.volume_formulas.cube_volume_formula":
        dict(VOLUME="cube volume", SIDE="side"),
    "geometry.surface_area_formulas.cube_surface_area":
        dict(AREA="cube surface area", SIDE="side"),
    "geometry.volume_formulas.rectangular_prism_volume":
        dict(VOLUME="prism volume", DIM1="length", DIM2="width", DIM3="height"),
    "chemistry.spectroscopy.beer_lambert_law":
        dict(ABSORBANCE="absorbance", ABSORPTIVITY="absorptivity",
             PATHLENGTH="path length", CONCENTRATION="molarity"),
    "diffgeo.curves.circle_curvature":
        dict(CURVATURE="circle curvature", RADIUS="radius"),
}

ALIASES = {
    "mass density": "density",
    "average speed": "speed",
    "elapsed time": "time",
    "concentration": "molarity",
    "molar concentration": "molarity",
    "solute concentration": "molarity",
    "amount of solute": "moles",
    "moles of solute": "moles",
    "number of moles": "moles",
    "solution volume": "volume",
    "volume of solution": "volume",
    "molar absorptivity": "absorptivity",
    "optical path length": "path length",
    "net force": "force",
    "electric current": "current",
    "potential difference": "voltage",
    "electrical resistance": "resistance",
    "gravity": "gravitational force",
    "force of gravity": "gravitational force",
    "electrostatic force": "electric force",
    "coulomb force": "electric force",
    "separation": "distance",
    "circle circumference": "circumference",
    "curvature": "circle curvature",
    "sphere area": "sphere surface area",
    "cube area": "cube surface area",
    "rectangular prism volume": "prism volume",
    "side length": "side",
    "edge length": "side",
}

for _shape, _quantity in (
    ("circle", "area"), ("circle", "circumference"), ("circle", "curvature"),
    ("sphere", "surface area"), ("sphere", "volume"), ("triangle", "area"),
    ("rectangle", "area"), ("square", "area"), ("cube", "surface area"),
    ("cube", "volume"), ("rectangular prism", "volume"),
):
    _name = f"{_shape} {_quantity}"
    for _article in ("", "a ", "the "):
        ALIASES[f"{_quantity} of {_article}{_shape}"] = ALIASES.get(_name, _name)


@dataclass(frozen=True)
class Law:
    statement_id: str
    output: str
    inputs: tuple[str, ...]
    formula: str
    powers: dict[str, int]
    classes: dict[str, str]
    typed: str
    conditions: tuple[str, ...]

    def factor(self, changes: dict[str, Fraction]) -> Fraction:
        """Return the output multiplier for exact positive input multipliers."""
        if not changes:
            raise ValueError("specify at least one input change")
        result = Fraction(1)
        for name, change in changes.items():
            if name not in self.powers:
                raise ValueError(f"{name!r} is not an input of {self.output}")
            if (isinstance(change, bool) or not isinstance(change, (int, Fraction))
                    or change <= 0):
                raise ValueError("expected a positive rational multiplier")
            result *= Fraction(change) ** self.powers[name]
        return result


def _powers(tree: tuple) -> dict[str, int]:
    """Collect degrees in a product, adding repeated factors with their signs."""
    powers: dict[str, int] = {}

    def visit(term: tuple, degree: int) -> None:
        kind, head = term[:2]
        if kind == "slot":
            powers[head] = powers.get(head, 0) + degree
        elif kind == "num" and isinstance(head, int) and head > 0:
            return
        elif kind == "op" and head == "*":
            for child in term[2]:
                visit(child, degree)
        elif kind == "op" and head == "inv":
            visit(term[2][0], -degree)
        elif kind == "op" and head == "^":
            base, exponent = term[2]
            if exponent[0] != "num" or not isinstance(exponent[1], int):
                raise ValueError("expected an integer literal exponent")
            visit(base, degree * exponent[1])
        else:
            raise ValueError(f"unsupported monomial term {head!r}")

    visit(tree, 1)
    return powers


def _compile(node: dict, names: dict | None = None) -> Law:
    sid = node["statement_id"]
    if names is None:
        names = _NAMES[sid]
    signature = node["structural_signature"]
    parser = ms.Parser(ms.tokenize(signature["anonymized_template"]))
    tree = parser.parse()
    if parser.rewrites or tree[:2] != ("rel", "="):
        raise ValueError(f"{sid}: expected an equality without parser rewrites")
    lhs, rhs = tree[2]
    if lhs != ("slot", next(iter(names))):
        raise ValueError(f"{sid}: unexpected output slot")
    categories = {s["slot_id"]: s["syntactic_category"] for s in signature["slot_schema"]}
    constants = {s for s, category in categories.items() if category == "constant"}
    if (ms.template_slots(tree) != categories.keys()
            or names.keys() != categories.keys() - constants
            or len(set(names.values())) != len(names)):
        raise ValueError(f"{sid}: slot declarations and lexicon disagree")
    degrees = _powers(rhs)
    if lhs[1] in degrees or not all(degrees.values()):
        raise ValueError(f"{sid}: recursive output or cancelling inputs")
    powers = {name: degrees[slot] for slot, name in names.items() if slot in degrees}
    classes = ms.slot_classes(node)
    return Law(
        statement_id=sid,
        output=names[lhs[1]],
        inputs=tuple(powers),
        formula=node["formal_statement"]["canonical_ascii"],
        powers=powers,
        classes={names[s]: classes[s] for s in names if s in degrees},
        typed=ms.skeleton(ms.canonicalize(tree), classes),
        conditions=tuple(node["semantic_interpretation"]["regularity_conditions"]),
    )


@lru_cache(maxsize=1)
def _from_sources(sources, declarations) -> tuple[Law, ...]:
    """Private templates only. Use the same ordered declarations for the key and parser."""
    names = {sid: dict(slots) for sid, slots in declarations}
    nodes = {}
    for source in sources:
        corpus = json.loads(source.decode("utf-8"))
        for node in corpus["statement_nodes"]:
            sid = node["statement_id"]
            if sid in names:
                if sid in nodes:
                    raise ValueError(f"duplicate statement {sid}")
                nodes[sid] = node
    return tuple(_compile(nodes[sid], slots) for sid, slots in names.items())


def laws() -> tuple[Law, ...]:
    """Re-read the four corpora on each call. Only reuse identical compiled knowledge."""
    sources = tuple((_DATA / domain / "nodes.json").read_bytes()
                    for domain in ("physics", "chemistry", "geometry", "differential_geometry"))
    declarations = tuple((sid, tuple(names.items())) for sid, names in _NAMES.items())
    # A frozen Law still contains mutable dictionaries. A caller can also
    # supply structured conditions in a modified corpus.
    return tuple(replace(law, powers=law.powers.copy(), classes=law.classes.copy(), formula=deepcopy(law.formula),
                         conditions=deepcopy(law.conditions))
                 for law in _from_sources(sources, declarations))
