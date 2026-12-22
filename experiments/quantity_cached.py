"""Warm, single-row CPU control for the frozen quantity_reader.Reader.

Cache the backward GRU state reached after each possible zero suffix.
Only Reader.forward may consume this adapter. It masks inactive outputs
and discards the final states. Never train, save or change weights after
wrapping. Reload a separate reader to test the unseeded negative control.
"""
import torch
from torch import nn

WIDTH = 128


class _ActivePrefix(nn.Module):
    def __init__(self, gru, unseeded):
        super().__init__()
        self.gru = gru
        self.input_size = gru.input_size
        h = gru.hidden_size
        states = gru.weight_ih_l0.new_zeros(WIDTH + 1, 2, 1, h)
        if not unseeded:
            out, _ = gru(states.new_zeros(1, WIDTH, self.input_size))
            # Position n in a backward pass has consumed WIDTH - n zeros.
            states[:WIDTH, 1, 0, :] = out[0, :, h:]
        self.register_buffer("initial", states, persistent=False)

    def forward(self, x):
        if self.training or torch.is_grad_enabled() or x.shape != (1, WIDTH, self.input_size):
            raise ValueError("Expected one padded quantity question in inference mode")
        # Reader pads both embeddings and extra features with zero.
        active = x[0].ne(0).any(dim=1).nonzero()
        if active.numel() == 0:
            raise ValueError("Empty quantity question")
        n = int(active[-1, 0]) + 1
        output, hidden = self.gru(x[:, :n], self.initial[n])
        return nn.functional.pad(output, (0, 0, 0, WIDTH - n)), hidden


@torch.inference_mode()
def wrap(model, unseeded=False):
    """Replace just this loaded reader's encoder and return the same object."""
    gru = model.encoder
    if (model.training or not isinstance(gru, nn.GRU) or gru.training
            or not gru.bidirectional or not gru.batch_first or gru.num_layers != 1
            or gru.weight_ih_l0.device.type != "cpu"):
        raise ValueError("Expected a frozen one-layer bidirectional quantity GRU on CPU")
    nonzero = model.embed.weight.ne(0).any(dim=1)
    if nonzero[0] or not nonzero[1:].all():
        raise ValueError("Only the padding embedding may be zero")
    model.encoder = _ActivePrefix(gru, unseeded).eval()
    return model
