"""Blind speaker scripts, using the unchanged lexical protocol."""
from . import lexical_reference as prior


INPUTS = "6d710fbb321734ebe45030899ff7affc74374e672f461b75517aa30a8a730a7d"


def rows():
    return prior.rows("unseen_blind.json", INPUTS)


def schedule():
    return prior.schedule(rows())
