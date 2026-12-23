"""Regression checks on the delivered offline Chat, separate from blind scoring."""

from pathlib import Path
import re
import sys
from unittest.mock import patch


def exchanges(recipe):
    """Known examples with expected mentions. Only the user's text enters Chat."""
    return {
        "runner": (
            ("I'm a distance runner that can run 20 miles per day.", "20 miles per day"),
            ("I've been running for 3 days, how far have I travelled?", "60 miles"),
            ("I ran twice as far and took 50% more time. How did my average speed change?", "4/3"),
            ("Would that also work for density?", "4/3"),
            ("what about my distance?", "60 miles"),
        ),
        "pace": (
            ("If I walk 50 miles per day, how far could I walk in 50 days?", "2500 miles"),
            ("What If I took a break every 3rd day?", "1700 miles"),
            ("ok, scratch that. What if I only travel at half pace.", "1250 miles"),
            ("ok. what if I only walk half as many days?", "625 miles"),
        ),
        "recipe": (
            (recipe, "16 eggs"),
            ("Do you like cookies?", None),
            ("Assume you do", None),
            ("How many cookies would you like from the batch?", None),
            ("come on", None),
            ("answer me", None),
            ("Assume you want 12 cookies", None),
            ("how many eggs will be needed for your cookies?", "3 eggs"),
        ),
    }


def probes(factory, chat, suite, replay):
    """Report visible quantities, routing and state. A mention alone cannot certify an answer."""
    results = {}
    for name, script in exchanges(suite.QUESTION).items():
        session = chat(candidate=factory())
        turns = []
        for text, expected in script:
            answer, proposal = replay.message(session, text)
            row = dict(user=text, reply=answer, proposed=proposal is not None)
            if expected:
                pattern = r"(?<![\w.,/+−-])" + re.escape(expected) + r"(?![\w/])"
                row.update(expected=expected, mentioned=bool(re.search(pattern, answer)))
            if name == "recipe":
                p = session.problems
                row.update(batch=p.summary() if p.problem else None,
                           share=list(p.share) if p.share else None)
            turns.append(row)
        replay.reset(session)
        if not suite.cleared(session):
            raise ValueError(f"Chat retained state after {name}")
        checks = [t["mentioned"] for t in turns if "mentioned" in t]
        results[name] = dict(turns=turns, mentions=sum(checks), expected=len(checks), reset=True)
    return results


def run(factory):
    """Supply a fresh fallback reader per session using already frozen models."""
    import torch
    from experiments.owner_choice import plain

    here = str(Path(__file__).resolve().parents[1])
    with patch.object(sys, "path", [here, *sys.path]), plain.offline(), torch.inference_mode():
        from dialogue import Chat
        import expression_engine
        import whole_chat
        from experiments import role_session
        from . import in_chat, reserve

        return dict(
            public=role_session._run(factory(), Chat, whole_chat),
            detour=reserve.snapshot(Chat, factory, "detour"),
            assent=reserve.snapshot(Chat, factory, "assent"),
            probes=probes(factory, Chat, whole_chat, in_chat),
            expressions=expression_engine.backend(),
            threads=torch.get_num_threads(), torch=str(torch.__version__), python=sys.version.split()[0],
        )
