"""Qualify the larger output layout separately from the original portion reader."""
import ctypes as c

import people_chat as chat
import people_fit as fit
import portion_native as prior


class Scores(c.Structure):
    _fields_ = [("status", c.c_int32), ("action", c.c_float*11), ("roles", (c.c_float*8)*40)]


class Guarded(prior.Guarded):
    panel_type = chat.Panel
    labels = fit
    dimensions = (40, 11, 8)
    symbol = "corollary_people_v1"
    scores = Scores

    @staticmethod
    def pack(model):
        return prior.pack_convolutions(model, fit.Reader, 21699, 24)
