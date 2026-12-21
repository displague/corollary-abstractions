"""Extra training stories. The same assertion can belong to different worlds."""

import random

from reference_stories import Scene, TOPICS, ITEMS, DETOURS


def introductions(topic, rng):
    return (
        rng.choice((
            f"Here is what actually happened with the {topic}.",
            f"Did we ever finish sorting out the {topic}?",
            f"Let's go over the plans for the {topic}.",
            f"I'm describing our real {topic}.",
            f"Back to the {topic} we had last week.",
            f"What did we decide about the {topic}?",
            f"The {topic} was here this morning.",
            f"Here's the real situation with the {topic}.",
            f"Tell me about the {topic}.", f"Remember that {topic}?",
            f"We need to organize the {topic}.",
        )),
        rng.choice((
            f"What if we had our own {topic}?",
            f"Imagine we had to share a {topic}.",
            f"Let's make up a story about a {topic}.",
            f"We're pretending to be in charge of the {topic}.",
            f"Here's an imaginary situation with a {topic}.",
            f"Suppose the {topic} was yours.",
            f"For this roleplay, we have a {topic}.",
            f"In a pretend world where we have a {topic}, what happens next?",
            f"Let's say we have to help at a {topic}.",
            f"Picture a fictional {topic} for a moment.",
            f"We're inventing a scene about a {topic}.",
            f"Assume for a second that there is a {topic}.",
            f"Let's play a game. We have a {topic}.",
            f"In this hypothetical example there's a {topic}.",
        )))


def continuations(count=4000, seed=176):
    """Create matched pairs with the introduction one or two turns back."""
    rng = random.Random(seed)
    pick = rng.choice
    for _ in range(count):
        topic, other = rng.sample(sorted(set(TOPICS)), 2)
        obj, place, extra = rng.sample(sorted(set(ITEMS)), 3)
        n = pick((4, 6, 8))
        role = rng.randrange(3)
        j = rng.randrange(1, n-1)
        k = j - (2 if j >= 2 and rng.random() < .35 else 1)
        pair = introductions(topic, rng)
        person = pick(("Lena", "Bryce", "Matt", "Niamh", "Kai", "Sana", "Ray", "Fran",
                       "the carpenter", "the winner", "the artist", "the mechanic",
                       "the manager", "the baker", "our guide", "the cook", "the passenger",
                       "the cousin", "our friend", "the older brother", "the oldest child", "our guest"))
        who = ("I", "you", person)[role]
        possessive = ("my", "your", person + "'s")[role]
        recipient = ("me", "you", person)[role]
        aux = ("am", "are", "is")[role]
        hook = pick((f"at the {topic}", f"for the {topic}", "", ""))
        part = pick((f"{who} chose the {obj} {hook}", f"{who} left the {obj} inside my {place} {hook}",
                     f"the {obj} is {possessive} {place} {hook}", f"{who} took the {obj} {hook}",
                     f"{who} {aux} in charge of the {obj} {hook}", f"{who} got my {obj} {hook}",
                     f"{possessive} decision was the {obj} {hook}",
                     f"we gave the {obj} to {recipient} {hook}", f"{who} brought a {obj} {hook}",
                     f"{who} will use the {obj} {hook}", f"{who} found the {obj} near the {place} {hook}",
                     f"{who} can carry the {obj} for us {hook}", f"{who} will handle the {obj} {hook}",
                     f"{who} decided on the {obj} {hook}", f"{who} put my {obj} by the {place} {hook}"))
        part = part[0].upper()+part[1:].rstrip()+"."
        actors = [-100]*n
        actors[j] = role
        text = [pick(DETOURS) for _ in range(n)]
        text[j] = part
        text[-1] = pick((f"What is a {other}?", f"I found a {extra} in the {other}.",
                         f"Can you explain the {other}?", f"How about the {other} instead?",
                         f"By the way, which {extra} do you like?", pick(DETOURS)))
        ask = role ^ (j%2) if role != 2 else role
        person_q = ("I", "you", person)[ask]
        pronoun = ("me", "you", person)[ask]
        key = pick((topic, obj))
        kind = rng.randrange(10)
        if kind < 4:
            q = pick((f"Back to the {topic}, what did {person_q} do?",
                      f"What did we say about {pronoun} and the {topic}?",
                      f"Wait, remind me how {person_q} got involved with the {topic}.",
                      f"What about {pronoun} and the {key}?",
                      f"What did {person_q} do with the {obj} again?",
                      f"How was the {key} connected to {pronoun}?"))
        elif kind < 8:
            q = pick((f"At the {topic}, who was associated with the {obj}?",
                      f"Do you recall who had the {obj}?", f"Who was involved with the {key}?",
                      f"Going back a bit, what was decided about the {topic}?",
                      f"What happened with the {obj}?", f"Who was it with the {obj} at the {topic}?",
                      f"Remind me of the decision about our {topic}."))
        elif kind == 8:
            q = pick((f"When was that {topic} manufactured?", f"What color was the {obj}?",
                      f"How expensive was that {obj}?", f"What's the date of the {topic}?",
                      f"How old is the {obj}?", f"How heavy is that {obj}?"))
        else:
            q = pick((f"Give me an idea for a new {topic}.", f"Can you draw a {obj}?",
                      f"Would a {obj} be a good birthday gift?", f"I like that {topic}.",
                      f"I brought a {obj} home.", f"Explain the history of the {topic}."))
        for s, intro in enumerate(pair):
            text[k] = intro
            scopes = [-100]*n
            scopes[j] = scopes[k] = s
            history = tuple((("user", "assistant")[i%2], line) for i, line in enumerate(text))
            yield Scene(history, q, j if kind < 8 else -1, tuple(actors), tuple(scopes),
                        ask if kind < 4 else 3, 2, int(kind != 9), 2)
