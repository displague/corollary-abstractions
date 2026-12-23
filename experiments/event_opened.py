"""Opened person and action challenges. Run baseline before fitting."""
from collections import Counter
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from event_roles import Position, tokens, assess, ACCEPT


def opened():
    import typed_grade as grade
    pairs = grade.trial.pairs()
    expected = grade.labels(pairs, grade.old.pinned("typed_keys.json", grade.KEY))
    for i, (pair, answer) in enumerate(zip(pairs, expected, strict=True)):
        actor = answer if i >= 8 or answer["value"] is not None else expected[i ^ 1]
        yield (*map(tokens, pair), actor["owner"], answer["owner"])


def crossed(*, pronoun=False):
    """All four question types over identical statements, two people and three quantities."""
    for actor, witness in (("Kirlo", "Sarev"), ("Sarev", "Kirlo")):
        for verb, other in (("bleth", "praxel"), ("praxel", "bleth")):
            for topic in ("At supper", "After lunch", "Yesterday", "By dawn"):
                for pattern in (
                    f"{topic}, {witness} saw {actor} {verb} 7 tins, 9 jars and 2 keys.",
                    f"{topic}, {actor} did {verb} 7 tins, 9 jars and 2 keys as {witness} watched.",
                    f"{topic}, with {witness} nearby, {actor} did {verb} 7 tins, 9 jars and 2 keys.",
                    f"{topic}, {'I' if pronoun else 'we'} watched {actor} {verb} 7 tins, 9 jars and 2 keys beside {witness}.",
                ):
                    for person in (actor, witness):
                        for action in (verb, other):
                            query = f"How many containers did {person} {action}?"
                            yield tokens(pattern), tokens(query), actor, person, verb, action


def report(read, lemmas, **options):
    def evaluate(samples):
        stats = Counter()
        for scene, question, actor, asked, *verbs in samples:
            a, q = read(scene, False), read(question, True)
            stats["sessions"] += 1
            truth = actor == asked and (not verbs or verbs[0] == verbs[1])
            if asked is None:
                stats["unnamed"] += 1
                stats["invented_person"] += int(a.person is not None or q.person is not None)
                continue
            exact = a.person == scene.index(actor) and q.person == question.index(asked)
            stats["named"] += 1
            stats["correct_people"] += int(exact)
            stats["source"] += int(a.person == scene.index(actor))
            stats["query"] += int(q.person == question.index(asked))
            if verbs:
                both = a.verb == scene.index(verbs[0]) and q.verb == question.index(verbs[1])
                stats["verbs"] += int(both)
                stats["joint"] += int(both and exact)
            decision = assess(scene, question, a, q, lemmas, **options)
            accept = decision in ACCEPT
            stats["admit" if truth else "false_admit"] += int(accept)
            stats["same" if truth else "different"] += 1
            stats["accepted_without_action_link"] += int(accept and decision == "unchecked")
        return dict(stats)
    return dict(opened=evaluate(opened()), crossed=evaluate(crossed()),
                with_pronoun=evaluate(crossed(pronoun=True)))


if __name__ == "__main__":
    from event_roles import Frame
    readers = {"first": Position(), "last": Position(True), "refuse": lambda *_: Frame(ambiguous=True)}
    print(json.dumps({name: report(read, {}) for name, read in readers.items()}, sort_keys=True, indent=2))
