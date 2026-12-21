"""Training only. Compose labeled speaker changes without parsing the English."""

from dataclasses import dataclass
import random


@dataclass(frozen=True)
class Scene:
    history: tuple
    query: str
    index: int
    actors: tuple      # relative to each utterance's channel
    scopes: tuple
    requested: int     # user / assistant / third / unspecified
    mood: int          # reported / imagined / unspecified
    recall: int
    speaker: int       # requested channel or neither


TOPICS = """boat letter bicycle garden game book concert lunch necklace delivery clock
classroom poster meeting birthday painting breakfast festival concert race station song
library notebook ticket trip dog scarf suitcase workshop design house camera badge
table train movie notebook pie desk cafe weekend trip contest bridge map key sandwich
truck workshop speech museum bus cabin flower project sketch gift parcel interview
television picnic football contest machine garage tower player wheel laptop factory
lamp coat flight school dance hat trophy pet dinner ring trip band recipe box card
guitar story experiment sign package lesson team bicycle drum message cafe watch
invitation race practice bench backpack runway orchard village exhibit fair trip market
piano party team dress yard pen team seat horse pencil tent photograph meal castle""".split()
ITEMS = """ruby chalk feather silver globe banner coral birch azure apple cloud
fan fork button leaf river shell kite yellow pouch compass mouse jersey crown
spoon pillow silver helmet medal curtain anchor bottle door basket paper mirror
sail ball tree horse coffee badge bread cat doll frame basket towel quilt chain
thread ladder cup candle ribbon planet stone flag peach branch plum walnut""".split()
NAMES = "Mira Max Neil Pip Jo Ari Lee Dee Jay Ali Raj Mia Ava Ravi Rae Gus Mo Ed".split()
DETOURS = (
    "Thanks!", "That's an interesting idea.", "What's a good story?", "I have no idea.",
    "Sure, let's change the subject.", "It depends.", "I'd rather talk about that later.",
    "How was the trip?", "Can we talk about something else?", "Which did you want?",
    "I'm not sure how to answer that yet.", "That's your call.", "How does that work?",
    "Was that what you meant?", "I can't tell from here.", "That sounds familiar.",
    "Interesting.", "Let's do that.", "That's a great question.", "Sounds fun!",
    "What can I help with?", "Why?", "No problem.", "Maybe we can try it.",
    "What do you mean by that?", "I understand.", "OK.", "Tell me more.",
)


def _statement(rng, actor, scope, name, topic, item):
    """First person denotes the speaker on either channel."""
    pick = rng.choice
    person = ("I", "you", name)[actor]
    poss = ("my", "your", name + "'s")[actor]
    obj = ("me", "you", name)[actor]
    auxiliary = ("am", "are", "is")[actor]
    clause = pick((
        f"{person} picked the {item} for the {topic}",
        f"{person} brought a {item} to the {topic}",
        f"{person} kept the {topic} by the {item}",
        f"{person} got the {item} at the {topic}",
        f"{person} {auxiliary} responsible for the {topic}",
        f"{person} left the {item} near the {topic}",
        f"{person} chose {item} as the name for the {topic}",
        f"{poss} {topic} was beside the {item}",
        f"{poss} favorite {topic} is the {item}",
        f"the {item} for the {topic} belongs to {obj}",
        f"the {topic} was assigned to {obj}",
        f"{person} {auxiliary} looking after the {topic}",
        f"{person} wanted a {item} for the {topic}",
        f"{person} called the {topic} {item}",
        f"{person} found a {item} in the {topic}",
        f"it was {obj} who had the {item} for the {topic}",
    ))
    if scope:
        clause = pick((
            f"pretend {clause}", f"let's say {clause}", f"assume {clause}",
            f"for the sake of argument, {clause}", f"in the story, {clause}",
            f"imagine that {clause}", f"suppose {clause}", f"what if {clause}?",
            f"if {clause}, that would be funny", f"just for fun, imagine {clause}",
            f"in a made-up world {clause}", f"let's imagine {clause} instead",
            f"{person} would choose the {item} for the {topic}",
            f"in this imaginary version {clause}", f"in our game of pretend {clause}",
            f"hypothetically, {clause}", f"let's pretend for a moment that {clause}",
            f"if we had a {topic}, {person} would bring a {item}",
            f"as a thought experiment, {clause}", f"picture this: {clause}",
            f"in this scenario {clause}", f"just playing along, {clause}",
        ))
    else:
        clause = pick((clause, clause, clause, f"yesterday {clause}", f"actually {clause}",
                       f"it turns out {clause}", f"for the record, {clause}",
                       f"in real life {clause}", f"by the way, {clause}",
                       f"remember that {clause}", f"just so you know, {clause}"))
    return clause[0].upper() + clause[1:] + ("" if clause.endswith("?") else ".")


def _query(rng, actor, scope, name, topic):
    pick = rng.choice
    person = ("I", "you", name, "we")[actor]
    poss = ("my", "your", name + "'s", "our")[actor]
    obj = ("me", "you", name, "us")[actor]
    lead = pick(("", "", "", "Hold on, ", "Back to that, ", "Sorry, ",
                 "Can you remind me, ", "One more thing, ", "Earlier, "))
    if actor == 3:
        q = pick((f"what about the {topic}?", f"what was that about the {topic} again?",
                  f"what did we say about the {topic}?", f"who mentioned the {topic}?",
                  f"whose {topic} was it?", f"remind me about the {topic}",
                  f"who was it with the {topic}?", f"remember the {topic}?",
                  f"can we go back to the {topic}?", f"what happened with the {topic}?"))
    else:
        q = pick((f"what did {person} do about the {topic}?", f"remind me about {poss} {topic}",
                  f"the {topic} involving {obj}, what happened?", f"what about {obj} and the {topic}?",
                  f"how did {person} fit into the {topic}?", f"what was {poss} {topic} again?",
                  f"what was the part about {obj} and the {topic}?", f"what was {poss} role with the {topic}?",
                  f"back to {poss} {topic}, what was that?", f"the {topic} connected to {obj}?",
                  f"what did {person} do with the {topic}?", f"do you recall {poss} {topic}?"))
    if scope == 1:
        lead += pick(("in that made-up version, ", "in our pretend game, ", "hypothetically, ",
                      "in the imaginary story, ", "in that scenario, ", "in our thought experiment, "))
    elif scope == 0:
        lead += pick(("in reality, ", "in real life, ", "actually, ", "for real, ", "in the real version, "))
    return lead + q


def _varied(rng, actor, scope, name, topic, item):
    """Alternative realizations including another voice within a turn."""
    pick = rng.choice
    person = ("I", "you", name)[actor]
    subject = ("I'm", "you're", name + "'s")[actor]
    possessive = ("my", "your", name + "'s")[actor]
    action = pick(("taking", "looking after", "carrying", "choosing", "bringing",
                   "getting", "keeping", "using", "packing", "holding", "watching"))
    voice = (person if actor != 2 else
             pick(("", "my sister ", "your neighbor ", "our friend ", "my dad ",
                   "the driver ", "the new teacher ", "my friend ")) + name)
    if scope:
        line = pick((
            f"{person}'d go with the {item} for the {topic}.",
            f"Let's pretend {subject} {action} the {topic}.",
            f"Imagine {subject} {action} a {item} for the {topic}.",
            f"Just suppose {person} had a {topic} of {possessive} own.",
            f"In a different world {voice} would have the {topic}.",
            f"If we could, {person} would be {action} a {item} to the {topic}.",
            f"If {person} had the {item}, {person} could use it at the {topic}.",
            f"Assume {subject} {action} the {topic} instead.",
            f'In this fictional scene {voice} said, "I have the {topic}."',
            f"Let's play. {subject} {action} the {topic}.",
            f"For this roleplay, {voice} will get the {topic} and the {item}.",
            f"Imagine a {topic}. The {item} is {possessive} responsibility.",
        ))
    else:
        line = pick((
            f'{voice} said, "I left the {topic} in the {item}."',
            f'{voice} wrote, "My {topic} is missing."',
            f"{voice} told us about the {topic} near the {item}.",
            f"Earlier today {person} had been busy with the {topic}.",
            f"The {topic} is {possessive} responsibility.",
            f"On the subject of the {topic}, {subject} {action} the {item}.",
            f"{subject} {action} the {topic} today.",
            f"That was {possessive} idea for the {topic}, the {item}.",
            f"By the way, {voice} bought the {topic}.",
            f"At the {topic}, {voice} ended up with the {item}.",
            f"{voice} received the {topic}.",
        ))
    return line[0].upper() + line[1:]


def stories(count=12000, seed=817, varied=False):
    rng = random.Random(seed)
    variant = random.Random(seed+1)
    for _ in range(count):
        n = rng.choice((4, 6, 8))
        topics = rng.sample(sorted(set(TOPICS)), n+1)
        items = rng.sample(sorted(set(ITEMS)), n)
        names = rng.sample(NAMES, n)
        actors = [rng.randrange(3) for _ in range(n)]  # absolute
        scopes = [rng.randrange(2) for _ in range(n)]
        target = rng.randrange(n)
        other = rng.choice([j for j in range(n) if j != target])
        a, s = actors[target], scopes[target]
        ask_a = a if rng.random() < .54 else 3
        ask_s = s if rng.random() < .35 else 2
        mode = rng.randrange(12)
        speaker = 2
        if mode == 1:
            other = rng.choice([j for j in range(n) if j % 2 != target % 2])
            speaker = target % 2
        if mode in (0, 1, 2, 3, 4, 5):
            # Same topic, competing person, world or corrected assignment.
            topics[other], names[other] = topics[target], names[target]
            if mode == 1:
                ask_a, ask_s = 3, 2
            elif mode == 0:
                actors[other] = (a+rng.randrange(1, 3)) % 3
                scopes[other], ask_a = s, a
            elif mode < 4:
                scopes[other], actors[other], ask_s = 1-s, a, s
            else:
                actors[other], scopes[other] = a, s
                target, other = max(target, other), min(target, other)
        history, relative = [], []
        for j in range(n):
            channel = j % 2
            role = ("user", "assistant")[channel]
            actor = actors[j] ^ channel if actors[j] != 2 else 2
            if j not in (target, other) and rng.random() < .45:
                line = rng.choice(DETOURS)
                actor, scopes[j] = -100, -100
            else:
                args = actor, scopes[j], names[j], topics[j], items[j]
                line = _statement(rng, *args)
                if varied and variant.random() < .50:
                    line = _varied(variant, *args)
                if j == target and mode in (4, 5):
                    line = rng.choice(("Correction. ", "Actually, ", "I've got that wrong. ")) + line
            history.append((role, line))
            relative.append(actor)
        topic = topics[target]
        recall = int(mode not in (10, 11))
        if recall:
            q = _query(rng, ask_a, ask_s, names[target], topics[-1] if mode == 9 else topic)
            if speaker != 2:
                who = ("I", "you")[speaker]
                q = rng.choice((f"What did {who} say about the {topic}?",
                                f"Earlier, what did {who} tell you about the {topic}?" if not speaker
                                else f"Earlier, what did you tell me about the {topic}?",
                                f"Can we go back to what {who} said about the {topic}?",
                                f"How did {who} describe the {topic}?",
                                f"Remind me what {who} mentioned about the {topic}."))
            if varied and mode in (6, 7, 8) and variant.random() < .65:
                # Revisit a different mention in the same source.
                ask_a, ask_s = 3, 2
                key = variant.choice((items[target], topic))
                if key not in history[target][1].casefold():
                    key = topic
                q = variant.choice((f"Wait, who was it with the {key}?",
                                    f"Didn't someone mention a {key} earlier?",
                                    f"Whose idea was the {key} again?",
                                    f"About that {key} from before...",
                                    f"What happened with that {key}?",
                                    f"That {key}, was that real or imaginary?",
                                    f"Who said something about a {key}?",
                                    f"Do you remember the {key}?"))
        else:
            q = rng.choice((rng.choice(DETOURS), f"can you help me design a {topic}?",
                            f"the {topic} looks great", f"have you ever seen a {topic}?",
                            f"tell me a joke about the {topic}", f"let's change the {topic}",
                            f"how do I make a {topic}?", f"what is a {topic}?",
                            f"what do you think of the {topic}?", f"I like the {topic}"))
        yield Scene(tuple(history), q, -1 if mode >= 9 else target,
                    tuple(relative), tuple(scopes), ask_a if recall else -100,
                    ask_s if recall else -100, recall, speaker if recall else -100)
