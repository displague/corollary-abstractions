"""ADR 0070. New fits use the existing frozen reader architecture and proposal policy."""

import torch

import label_binding as binding
from scope_examples import ARMS

DIRECTORY = binding.DIRECTORY.with_name("scope-readers")
SEEDS = binding.SEEDS


def path(root, arm, seed):
    if arm not in ARMS or seed not in SEEDS:
        raise ValueError("Unknown scope checkpoint")
    return root/DIRECTORY.name/f"{arm}-{seed}.pt"


def identity(arm, seed, parent, examples):
    return dict(version=1, arm=arm, seed=seed, parent=parent, examples=examples,
                roles=binding.ROLES, kinds=binding.KINDS, encoder="frozen")


def load(root, arm, seed, examples):
    file = path(root, arm, seed)
    net, parent = binding.build(root, "frozen", seed)
    d = torch.load(file, weights_only=True, map_location="cpu")
    weights = d.pop("state")
    if d != identity(arm, seed, parent, examples):
        raise ValueError("Scope checkpoint belongs to a different run")
    for k, p in net.named_parameters():
        value = weights[k]
        if value.dtype != p.dtype or not torch.isfinite(value).all():
            raise ValueError("Invalid scope parameters")
        if not p.requires_grad and not torch.equal(value, p):
            raise ValueError("Changed frozen encoder")
    net.load_state_dict(weights, strict=True)
    return net.eval()


def register(registry, root, prior, audits):
    for arm in ARMS:
        signature = audits[arm]["digest"]

        def create(arm=arm, signature=signature):
            return binding.Compose(prior, [load(root, arm, s, signature) for s in SEEDS])
        registry.register("owners", 1, "scope-"+arm, create)
