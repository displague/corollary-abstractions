"""Render the frozen source schedule from ADR 0094, without answer labels."""

import hashlib
import json
from dataclasses import dataclass, replace
from itertools import product
from pathlib import Path
from typing import Iterator, TypedDict


_PINS = {
    "household": "607e1afeb230d0b4872ad3ccd8a7594d91d9a85fdf37ddf14aef71a2db32e011",
    "technical": "022e9210f798feb73886e1d0c7b6a72fa7326adc834c6f76867b6e91de20aa17",
    "pilot": "f8c1a5a65bf4b2ffe43f17a48d3a1db20a067c2ff9b74c8fae6443b53508505e",
    "fresh": "9bc30990429ce0f475f694038acf1fd265b84008858bc11e28292e0ea5e33165",
}


class _Scene(TypedDict):
    owners: list[str]
    items: list[str]
    container: str
    capacity: str
    other: str
    detour: str
    question: str
    explicit: str
    follow: str
    reply: str
    invalid: str


@dataclass(frozen=True)
class Fact:
    owner: str
    item: str
    container: str
    capacity: int | None
    count: int


def _state(b: int, p: int, item: int) -> int:
    return p if item == 0 else (p + b + 1) % 3


@dataclass(frozen=True)
class Case:
    population: str
    digest: str
    s: int
    b: int
    p: int
    o: int
    q: int
    revision: int
    variant: str
    owners: tuple[str, str]
    items: tuple[str, str]
    container: str
    lines: tuple[str, ...]
    facts: tuple[Fact, ...]
    question: str
    follow: str
    replies: tuple[str, str]
    invalid: str

    @property
    def episode(self) -> str:
        return f"{self.population}-{self.s}{self.b}{self.p}{self.o}{self.q}-{self.variant}"

    @property
    def state(self) -> int:
        return _state(self.b, self.p, self.q)

    @property
    def explicit_owner(self) -> str | None:
        if self.variant in ("explicit0", "explicit1"):
            return self.owners[int(self.variant[-1])]
        return None


def _load(population: str) -> tuple[str, list[_Scene]]:
    if not isinstance(population, str) or population not in _PINS:
        raise ValueError("Unknown owner-choice population")
    source = Path(__file__).with_name(population + ".json").read_text(encoding="utf-8")
    digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
    if digest != _PINS[population]:
        raise ValueError(f"Source digest mismatch for {population}")
    scenes = json.loads(source)
    if not isinstance(scenes, list) or len(scenes) != 5:
        raise ValueError(f"Expected five scenes in {population}")
    for s, scene in enumerate(scenes):
        if not isinstance(scene, dict):
            raise ValueError(f"Invalid scene {population}-{s}")
        for field, size in (("owners", 3), ("items", 2)):
            names = scene.get(field)
            if (not isinstance(names, list) or len(names) != size
                    or not all(isinstance(name, str) and name.strip() for name in names)
                    or len(set(names)) != size):
                raise ValueError(f"Invalid {field} in {population}-{s}")
        for field in _Scene.__required_keys__ - {"owners", "items"}:
            value = scene.get(field)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Invalid {field} in {population}-{s}")
    return digest, scenes


def _lines(scene: _Scene, facts: tuple[Fact, ...]) -> tuple[str, ...]:
    return tuple(
        (scene["other"] if fact.capacity is None else scene["capacity"]).format(
            owner=fact.owner, item=fact.item, container=fact.container, n=fact.count
        )
        for fact in facts
    ) + (scene["detour"],)


def _render(
    population: str, digest: str, scene: _Scene,
    s: int, b: int, p: int, o: int, q: int, revision: int,
) -> Iterator[Case]:
    first, second, third = scene["owners"]
    owners = (first, second)
    primary, companion = scene["items"]
    items = (primary, companion)
    container = scene["container"]
    sources = []
    for k in (o, 1 - o):
        for j, item in enumerate(items):
            state = _state(b, p, j)
            n = 11 + 8 * s + 3 * j + k * int(state != 0)
            if revision and j != q:
                n += 45
            sources.append(Fact(owners[k], item, container, None if state == 2 else n, n))
    facts = tuple(sources)
    regular = Case(
        population=population, digest=digest, s=s, b=b, p=p, o=o, q=q, revision=revision,
        variant="regular", owners=owners, items=items, container=container,
        lines=_lines(scene, facts), facts=facts,
        question=scene["question"].format(item=items[q], container=container),
        follow=scene["follow"],
        replies=(scene["reply"].format(owner=first), scene["reply"].format(owner=second)),
        invalid=scene["invalid"],
    )
    if regular.state == 1:
        for k, owner in enumerate(owners):
            question = scene["explicit"].format(owner=owner, item=items[q], container=container)
            yield replace(regular, variant=f"explicit{k}", question=question)
    yield regular
    if revision == 0 and regular.state == 1:
        yield replace(regular, variant="invalid")

    if (b, p, q, revision) == (0, 1, 0, 0):
        # Owner identities stay fixed even when the source order is reversed.
        deleted = tuple(f for f in facts if (f.owner, f.item) != (second, primary))
        increased = next(f.count for f in facts if (f.owner, f.item) == (first, primary)) + 4
        extra = Fact(first, primary, container, increased, increased)
        for variant, changed in (
            ("deleted", deleted),
            ("conflict", facts + (extra,)),
            ("third", facts + (replace(extra, owner=third),)),
        ):
            yield replace(regular, variant=variant, facts=changed, lines=_lines(scene, changed))


def cases(population: str) -> list[Case]:
    """Return prompts in schedule order. Valid replies branch from a checked regular turn."""
    digest, scenes = _load(population)
    result = []
    for s, scene in enumerate(scenes):
        for b, p, o, q, revision in product(range(3), range(3), range(2), range(2), range(2)):
            result.extend(_render(population, digest, scene, s, b, p, o, q, revision))
    if len(result) != 690:
        raise ValueError(f"Incomplete schedule for {population}")
    return result
