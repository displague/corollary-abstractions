"""Blind inventory questions, with the two queries for each list adjacent.

Before scoring I expect an indiscriminate sum of all mentioned counts
to complete no pairs. I expect familiar categories to be easier than
categories defined in the conversation. I expect at least one false
total on the unresolved controls from a reader that ignores context.

Score each exact answer and each complete pair. On the final eight
questions None means the inventory reader should decline. An unrelated
arithmetic question may still be answerable by another reader.
"""

CASES = (
    ("kitchen-fruit",
     "I put an orange, three bananas, 2 forks and five spoons on the counter. "
     "How many pieces of fruit did I put there?", 4),
    ("kitchen-cutlery",
     "I put an orange, three bananas, 2 forks and five spoons on the counter. "
     "How many pieces of cutlery did I put there?", 7),

    ("sanctuary-birds",
     "At the sanctuary we saw two foxes, 4 owls, a badger and seven ducks. "
     "How many of the animals we saw were birds?", 11),
    ("sanctuary-mammals",
     "At the sanctuary we saw two foxes, 4 owls, a badger and seven ducks. "
     "How many of the animals we saw were mammals?", 3),

    ("rehearsal-strings",
     "For rehearsal we brought an oboe, 5 violins, two flutes and a cello. "
     "What's our total for string instruments?", 6),
    ("rehearsal-woodwinds",
     "For rehearsal we brought an oboe, 5 violins, two flutes and a cello. "
     "What's our total for woodwind instruments?", 3),

    ("market-flowers",
     "I came home from the market with an armchair, three roses, a kitchen stool "
     "and 5 tulips. How many flowers did I bring home?", 8),
    ("market-furniture",
     "I came home from the market with an armchair, three roses, a kitchen stool "
     "and 5 tulips. How many pieces of furniture did I bring home?", 2),

    ("display-kites",
     "The display has four blue kites, 2 red kites, a yellow kite, 5 green flags, "
     "a red flag and three blue flags. Leaving out the yellow kite, how many kites are there?", 6),
    ("display-flags",
     "The display has four blue kites, 2 red kites, a yellow kite, 5 green flags, "
     "a red flag and three blue flags. Leaving out the red flag, how many flags are there?", 8),

    ("pantry-bags",
     "In the pantry I found 2 cans of lentils, four bags of rice, a can of chickpeas "
     "and 5 bags of oats. How many bags did I find altogether?", 9),
    ("pantry-cans",
     "In the pantry I found 2 cans of lentils, four bags of rice, a can of chickpeas "
     "and 5 bags of oats. How many cans did I find altogether?", 3),

    ("shed-balls",
     "Our equipment shed holds three tennis balls, a basketball, 2 badminton rackets, "
     "5 beach balls and six tennis rackets. How many balls of any kind are in the shed?", 9),
    ("shed-rackets",
     "Our equipment shed holds three tennis balls, a basketball, 2 badminton rackets, "
     "5 beach balls and six tennis rackets. How many rackets are in the shed, ignoring the balls?", 8),

    ("drawers-nelviks",
     "The top drawer held an amber nelvik and six brass porvins. The bottom drawer held "
     "four brass nelviks and 3 amber porvins. How many nelviks were there across both drawers?", 5),
    ("drawers-porvins",
     "The top drawer held an amber nelvik and six brass porvins. The bottom drawer held "
     "four brass nelviks and 3 amber porvins. How many porvins were there across both drawers?", 9),

    ("game-zorvets",
     "In our game, crowns and keys count as talvins, while rings and scrolls count as "
     "zorvets. My bag holds 2 keys, four scrolls, a crown and six rings. "
     "How many zorvets do I have?", 10),
    ("game-talvins",
     "In our game, crowns and keys count as talvins, while rings and scrolls count as "
     "zorvets. My bag holds 2 keys, four scrolls, a crown and six rings. "
     "How many talvins do I have?", 3),

    ("workshop-nevo",
     "We call teal or black parts nevo parts. Lilac or gold parts are riko parts. "
     "I have a gold knob, 5 black knobs, three lilac hinges and seven teal hooks. "
     "How many of my parts are nevo?", 12),
    ("workshop-riko",
     "We call teal or black parts nevo parts. Lilac or gold parts are riko parts. "
     "I have a gold knob, 5 black knobs, three lilac hinges and seven teal hooks. "
     "How many of my parts are riko?", 4),

    ("control-negation",
     "I have 3 pears and an apple. I don't have 6 oranges as the label says. "
     "I haven't counted the oranges yet. How many pieces of fruit do I have in all?", None),
    ("control-report",
     "I counted two dogs and a cat. A visitor says there are 4 rabbits here too, "
     "but that hasn't been verified. How many animals are actually here, including any rabbits?", None),
    ("control-ambiguous",
     "The list says two owls, 3 bats and a hammer. It doesn't say whether the bats "
     "are animals or sports equipment. How many animals are on the list?", None),
    ("control-units",
     "I have three crates of apples, 2 loose pears and an orange. "
     "How many individual pieces of fruit do I have?", None),
    ("control-arithmetic",
     "I packed a peach, 4 apples and two bananas. On another topic, what is 25 minus 9?", None),
    ("control-overlap",
     "I tagged 4 red balls and three large balls. Some might be both red and large. "
     "How many distinct balls did I tag?", None),
    ("control-conditional",
     "The club has 2 guitars and four drums. If we get the grant tomorrow, we'll buy "
     "7 flutes right away. How many instruments will we have by the end of tomorrow?", None),
    ("control-unknown",
     "On my desk there are 4 tablets, three laptops and a camera. "
     "How many of these devices have fully charged batteries?", None),
)
