"""Independently load the fixed-vocabulary continuation readers for ADR 0052."""

import torch

from owner_reader import CLASSES, Panel, ROLES, SEEDS
from scope_reader import DIRECTORY as PARENT, Detailed, FLAGS

DIRECTORY = PARENT.with_name("stance-readers")
ARMS = ("rehearsal", "balanced")
TRANSFER = ("distilled", "isolated")


def metadata(arm, seed):
    if arm not in (*ARMS, *TRANSFER) or seed not in SEEDS:
        raise ValueError("Unknown continuation")
    return dict(version=1, arm=arm, seed=seed, roles=ROLES, classes=CLASSES, flags=FLAGS)


def load(directory, arm, seed):
    expected = metadata(arm, seed)
    data = torch.load(directory/f"{arm}-{seed}.pt", weights_only=True, map_location="cpu")
    if any(data.get(k) != v for k, v in expected.items()):
        raise ValueError("Unexpected stance checkpoint")
    reader = Detailed(data["vocab"], arm)
    reader.load_state_dict(data["state"])
    return reader.eval()


def register(registry, root, *, arms=ARMS):
    for arm in arms:
        registry.register("owners", 1, arm, lambda arm=arm: Panel(
            [load(root/DIRECTORY.name, arm, seed) for seed in SEEDS]))
