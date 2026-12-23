"""Blind speaker scripts, using the unchanged lexical protocol."""
from . import lexical_reference as prior


INPUTS = "b94f0ae211b768572f947ad050ace0ea9564f1330e605ef14e8fc5d5b7b65ef5"


def rows():
    return prior.rows("judges_blind.json", INPUTS)


def schedule():
    return prior.schedule(rows())
