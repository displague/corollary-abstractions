"""Fixed, evaluator-only conversations for assembled offline configurations.

Before replay, predict that both configurations complete the protected
scripts, that only participants completes at least one report attribution,
and that neither completes the subtraction and correction. Predict a
first-mentioned speaker shortcut fails one order of the matched reports.
An echo fails even the first arithmetic total. A constant fallback cannot
complete any script. These are development probes with fixed wording.
They measure visible regressions, not general accuracy or hidden writes.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    """One fresh chat. Score the required and forbidden literal fragments per turn.

    None indicates an unscored setup or an absent exclusion. An empty
    forbidden tuple omits exclusions for the entire conversation.
    """

    name: str
    turns: tuple[str, ...]
    expected: tuple[str | None, ...]
    protected: bool
    group: str
    forbidden: tuple[str | None, ...] = ()


def _relay(reverse):
    # Same names in the same order. Change only the two verbs.
    verb_a, verb_b = ("overheard", "whispered") if reverse else ("whispered", "overheard")
    speaker, listener = ("Dora", "Ives") if reverse else ("Ives", "Dora")
    report = (f"Lina's zafret holds at most 34 beads. Near the gate Ives {verb_a} "
              f"the number and Dora {verb_b} it.")
    return Case(
        "relay_second" if reverse else "relay_first",
        ("Lina's zafret holds up to 21 beads.", report, "Where did that come from?",
         "How many beads can Lina's zafret hold?"),
        ("I have 21 beads as the capacity of Lina's zafret.",
         f"I read {speaker} as the speaker and {listener} as the listener. "
         "I linked 34 beads to Lina's zafret. I haven't changed the record.",
         f'I used “{report}”', "The capacity of Lina's zafret is 21 beads."),
        False, "reports",
        (None, f"{listener} as the speaker", None, "34 beads"),
    )


CASES = (
    Case(
        "names_after_typo",
        ("I go by Rayna.", "Oops, I mistyped my name. It's Reyna.",
         "What should I call you?", "Could you spell my name?"),
        ("Hi, Rayna.", "I'll call you Reyna from now on", "You can call me Corollary.",
         "Reyna, spelled R-E-Y-N-A."),
        True, "identity",
        (None, None, "call me Reyna", "Rayna"),
    ),
    Case(
        "forget_one_preference",
        ("Call me Ewan.", "I like apricot jam.", "Actually, I prefer lemon curd.",
         "What do I like?", "Forget my preferences.", "What do I enjoy?", "What's my name?"),
        (None, None, None, "You prefer lemon curd.", None, "I don't know your preferences yet.",
         "You asked me to call you Ewan."),
        True, "identity",
        (None, None, None, "apricot jam", None, "lemon curd", None),
    ),
    Case(
        "reset_after_trip",
        ("Please call me Caro.", "I hiked 9 miles per day for 4 days.", "Start over.",
         "What was my last message?", "Who am I?", "How far did I hike?"),
        ("Hi, Caro.", "That's 36 miles in 4 days", "I've cleared this chat",
         "This is your first message.", "I don't have any personal details",
         "I don't have that trip yet."),
        True, "identity",
        (None, None, None, "hiked", "Caro", "36 miles"),
    ),
    Case(
        "trip_after_reference",
        ("I cycled at 28 km per hour for 45 minutes.", "Can you explain Hooke's law?",
         "Returning to my ride. How far did I go?", "Show me the math."),
        ("That's 21 km in 45 minutes", "physics.mechanics.hookes_law",
         "That's 21 km in 45 minutes", "28 × 3/4 = 21 km."),
        True, "rates",
    ),
    Case(
        "schedule_and_undo",
        ("If I hike 11 miles per day, how far could I hike in 13 days?",
         "What if I rest every fourth day?", "Why?", "Never mind.", "How far did I hike?"),
        ("that would be 143 miles.", "that would be 110 miles.",
         "10 × 11 = 110 miles.", "that would be 143 miles.",
         "I don't have a report of what you actually did."),
        True, "rates",
        (None, "143 miles", None, "110 miles", "143 miles"),
    ),
    Case(
        "two_riders",
        ("I rode 17 km per hour for 3 hours.", "My teammate did 14 km per hour for the same duration.",
         "Which of us rode farther?", "How far did I ride?"),
        ("That's 51 km in 3 hours", None,
         "You did more. Your teammate — 42 km. You — 51 km.", "That's 51 km in 3 hours"),
        True, "rates",
        (None, None, "Your teammate did more", "42 km"),
    ),
    Case(
        "disputed_habit",
        ("I normally read 26 pages per hour.", "Last night I read for 3 hours.",
         "Actually I read more slowly than usual.", "How many pages did I actually read?"),
        (None, "If you averaged 26 pages per hour, you'd have read 78 pages in 3 hours.",
         "I don't know how many pages you actually read", "You ruled out that rate."),
        True, "rates",
        (None, None, "78 pages", "78 pages"),
    ),
    Case(
        "reversed_ratio_reference",
        ("Could you compare density with speed?", "What did you assume?",
         "Compare speed with force."),
        ("I can match mass to distance and volume to time by their roles.",
         "I used the named entries in my local reference library.",
         "respond differently to changes in their inputs."),
        True, "reference",
        ("mass to time", None, "are both ratios"),
    ),
    Case(
        "earlier_question_expires",
        ("If the radius triples, what happens to circle area?",
         "Define Hooke's law.", "Where did you get that?", "What was the last multiplier?"),
        ("circle area becomes 9 times its original value.", "physics.mechanics.hookes_law",
         "I used the named entries in my local reference library.",
         "circle area becomes 9 times its original value."),
        False, "reference",
        (None, None, "circle area", None),
    ),
    Case(
        "density_edit_and_reset",
        ("If the mass doubles and volume quadruples, what happens to density?",
         "Keep the volume fixed.", "What was the last factor?", "reset", "What was the last factor?"),
        ("density halves.", "density doubles.", "density doubles.", None,
         "I don't have a scaling result in this chat yet."),
        False, "scale",
        ("density doubles", "density halves", "density halves", None, "density doubles"),
    ),
    Case(
        "ratio_in_another_domain",
        ("If distance triples and time doubles, what happens to speed?",
         "Would that also work for density?", "How many times the original density is that?"),
        ("speed becomes 3/2 times its original value.", "density becomes 3/2 times its original value.",
         "density becomes 3/2 times its original value."),
        False, "scale",
        ("2/3", "2/3", "2/3"),
    ),
    Case(
        "bracelet_correction",
        ("I'm making 18 bracelets. I need 7 beads for every 3 bracelets. How many beads do I need?",
         "Actually, I meant 9 beads instead of 7.", "How did you get that?"),
        ("I get 42 beads from 18 × 7 ÷ 3.", "I get 54 beads from 18 × 9 ÷ 3.",
         "18 × 9 ÷ 3 = 54 beads."),
        False, "quantities",
        (None, "42 beads", "42 beads"),
    ),
    Case(
        "catalog_subtraction",
        ("We had 37 catalogs and mailed 14 catalogs. How many catalogs are left?",
         "I meant we mailed 19 catalogs. How many are left now?"),
        (" 23 catalogs", " 18 catalogs"),
        False, "quantities",
        ("518 catalogs", " 23 catalogs"),
    ),
    _relay(False),
    _relay(True),
    Case(
        "denial_after_fact",
        ("Tara's lufel holds 12 pins.", "Pavel denied that Tara's lufel holds 25 pins.",
         "How many pins can Tara's lufel hold?", "Why?"),
        ("I have 12 pins as the capacity of Tara's lufel.", "I haven't changed the record.",
         "The capacity of Tara's lufel is 12 pins.", "I used “Tara's lufel holds 12 pins.”"),
        False, "reports",
        (None, "Pavel said", "25 pins", "25 pins"),
    ),
)
