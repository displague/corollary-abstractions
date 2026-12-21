"""Generate short exchanges whose setup may be several turns away."""

import random

from reference_stories import DETOURS, ITEMS, Scene, TOPICS


def exchanges(count=5000, seed=260):
    rng = random.Random(seed)
    pick = rng.choice
    for _ in range(count):
        size = pick((4, 6, 8))
        # Include both turn orders and introductions late in the history.
        end = rng.randrange(1, size-1)
        start = rng.randrange(end)
        channel = end % 2
        roles = [-100]*size
        subject = rng.randrange(3)
        actor = roles[end] = (subject ^ channel) if subject != 2 else 2
        topic, side, prop = rng.sample(sorted(set(TOPICS)), 3)
        item, location, spare = rng.sample(sorted(set(ITEMS)), 3)
        name = pick(("Lin", "Uma", "Ben", "Cam", "Rhea", "Ren", "Harper", "Finn", "Jade",
                     "the driver", "the coach", "the team captain", "the new owner",
                     "the guide", "our friend", "the host", "the guest", "the oldest kid",
                     "the singer", "the gardener", "the manager", "the clerk"))
        who = ("I", "you", name)[actor]
        owns = ("my", "your", name+"'s")[actor]
        obj = ("me", "you", name)[actor]
        detail = pick((f"the {item}", f"the {item} by the {location}", f"the {location}"))
        hook = pick(("", "", f" for the {topic}", f" for our {topic}"))
        answer = pick((f"{who} went with {detail}", f"{who} picked {detail}",
                       f"{who} took {detail}", f"{who} brought {detail}",
                       f"{who} got {detail}", f"it was {obj} with {detail}",
                       f"{owns} choice was {detail}", f"{who} left {detail} near my {spare}",
                       f"{who} chose {detail}", f"{who} used {detail}", f"{who} found {detail}",
                       f"{who} will be using {detail}", f"{who} kept {detail}",
                       f"{who} decided on {detail}", f"{who} was given {detail}" if actor == 2
                       else f"{who} ended up with {detail}")) + hook
        answer = answer[0].upper()+answer[1:]+"."
        question = pick(("Which did we pick?", "Did anyone decide yet?",
                         "What was the decision?", "Which one did you choose?",
                         "What was the result?", f"What happened with the {topic}?",
                         "What did we settle on?", "Any news?", "What happened next?"))
        setup = (
            pick((f"We had a {topic} last week.", f"I went to the {topic} yesterday.",
                  f"Here are the results from the {topic}.", f"Remember our {topic}?",
                  f"The {topic} was fun.", f"About the real {topic}.", f"We just had a {topic}.",
                  f"The {topic} is ready.", f"Back to the {topic} we just finished.",
                  f"I'm looking at the notes for the {topic}.", f"Our {topic} is on Friday.",
                  f"You organized the {topic}.", f"Here's what happened at the {topic}.")),
            pick((f"Imagine we are at a {topic}.", f"Suppose we had a {topic}.",
                  f"In this story we're at a {topic}.", f"Let's pretend there's a {topic}.",
                  f"Let's play a game about a {topic}.", f"We're acting out a fictional {topic}.",
                  f"Pretend I'm running the {topic}.", f"In this fantasy, we've got a {topic}.",
                  f"Make up a scene about a {topic}.", f"Assume I have a {topic}.",
                  f"What if there was a {topic}?", f"Let's imagine a different {topic}.",
                  f"For this story, you're running the {topic}.",
                  f"We're roleplaying the {topic}.", f"Picture a {topic}.")))
        text = [pick(DETOURS) for _ in range(size)]
        text[end] = answer
        for j in range(start+1, end):
            text[j] = pick(("Tell me more.", "OK.", "It's all sorted.", "Which bit?",
                            f"Did anyone bring a {spare}?", "Right.", "The choice.", "I'm listening."))
        if end > start+1:
            text[end-1] = question
        text[-1] = pick((f"How does a {side} work?", f"By the way, I like the {side}.",
                         f"Can you help with my {side}?", f"What did you think of the {side}?",
                         f"Did you see the {side}?", f"Tell me something about a {side}."))
        ask = ("I", "you", name)[subject]
        kind = rng.randrange(10)
        query = pick((f"Who made the choice for the {topic}?", f"Back to the {topic}, who chose what?",
                      f"Who was connected to {detail}?", f"What was decided for the {topic}?",
                      f"Which one did we choose for the {topic}?", f"What happened at the {topic}?"))
        if kind < 5:
            query = pick((f"Which one did {ask} pick for the {topic}?",
                          f"What did {ask} take?", f"What did {ask} choose for the {topic}?",
                          f"Remind me, what did {ask} end up with at the {topic}?",
                          f"What did {ask} get again?", f"Which did {ask} pick?",
                          f"What did {ask} go for in the end?", f"What decision did {ask} make?"))
        if kind == 8:
            query = pick((f"Who designed the {topic}?", f"When was the {item} made?",
                          f"What was the price of the {prop}?", f"What color is the {item}?"))
        if kind == 9:
            query = pick((f"Can you recommend a {prop} for the {topic}?", f"I like the {item}.",
                          f"Write something fun about the {topic}.", f"Is the {item} popular?"))
        for world in range(2):
            text[start] = setup[world] + (" "+question if start+1 == end else "")
            history = tuple((("user", "assistant")[j % 2], t) for j, t in enumerate(text))
            scopes = tuple(world if start <= j <= end else -100 for j in range(size))
            yield Scene(history, query, end if kind < 8 else -1, tuple(roles), scopes,
                        subject if kind < 5 else 3, 2, int(kind != 9), 2)
