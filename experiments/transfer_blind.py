"""Blind conversations about two opposing transfers.

The final len(answers) turns are requests. A loss is negative. None means
the conversation does not establish a single confirmed net change.

Before scoring, I expect a reader that loses the identities of unfamiliar
names to fail at least one reversal in each group. I expect more complete
pairs on active language than on mixed transfers. I also expect a reader
that remembers only the previous turn to fail every interrupted pair.
Report both answers correct per conversation and count any committed
number on the six unresolved cases separately.
"""

CASES = (
    ("active-1", (
        "Pelvra sent Omvick 38 buttons.",
        "Later Omvick sent Pelvra 15 buttons.",
        "I'm sorting out my sewing box.",
        "How many buttons did Omvick gain or lose on balance? Use a minus sign for a loss.",
        "And what about Pelvra?",
    ), (23, -23)),
    ("active-2", (
        "Nespri gave Dumrek 17 stickers.",
        "Then Dumrek gave 46 stickers to Nespri.",
        "What's the net change in Dumrek's sticker count? Show a loss as negative.",
        "How about Nespri?",
    ), (-29, 29)),
    ("active-3", (
        "Sovlen handed 54 tickets to Zaryth.",
        "Zaryth handed 13 tickets back to Sovlen.",
        "My phone battery is dying.",
        "Can you work out Sovlen's net change in tickets? I'd like a signed number.",
        "What was the change for Zaryth?",
    ), (-41, 41)),
    ("active-4", (
        "Frevlo passed Bimrex 22 cards.",
        "Bimrex passed 56 cards to Frevlo.",
        "Did Frevlo gain or lose cards overall, and by how many? Put a minus sign on losses.",
        "Could you do the same for Bimrex?",
    ), (34, -34)),
    ("active-5", (
        "At rehearsal, Rovlin paid Caxven 63 tokens.",
        "After the show Caxven paid Rovlin 28 tokens.",
        "Those costumes were amazing.",
        "What was the overall change in Rovlin's token balance, with losses negative?",
        "And Caxven's?",
    ), (-35, 35)),
    ("active-6", (
        "Javlek shipped 79 tiles to Vexura.",
        "After that, Vexura shipped 12 tiles back to Javlek.",
        "How much did Vexura's tile count change after both shipments? A loss should be negative.",
        "What's the net change for Javlek?",
    ), (67, -67)),

    ("receiving-1", (
        "Denvik received 27 envelopes from Cormaz.",
        "Cormaz received 72 envelopes from Denvik.",
        "How did Denvik's envelope count change in total? A decrease is negative.",
        "What about Cormaz?",
    ), (-45, 45)),
    ("receiving-2", (
        "Kivato was given 41 pencils by Lupren.",
        "Later, Lupren was given 16 pencils by Kivato.",
        "I'm using these for a school project.",
        "What was Kivato's net gain in pencils? If it was a loss, show it as negative.",
        "And what's Lupren's net gain?",
    ), (25, -25)),
    ("receiving-3", (
        "Tazvok got 18 ribbons from Wepnar.",
        "Wepnar got 64 ribbons from Tazvok later on.",
        "How many ribbons was Wepnar up or down at the end? Use a negative sign for down.",
        "How did Tazvok come out?",
    ), (46, -46)),
    ("receiving-4", (
        "During the cleanup, 82 crates were delivered to Beldix by Yokven.",
        "Then 21 crates were delivered to Yokven by Beldix.",
        "Well, it's finally stopped raining.",
        "For Yokven, what was the net change in crates? Mark a drop with a minus sign.",
        "And what about Beldix?",
    ), (-61, 61)),
    ("receiving-5", (
        "Ovrune collected 16 beads from Draxil.",
        "Later Draxil collected 43 beads from Ovrune.",
        "What's Ovrune's net change in beads? Please count a loss as negative.",
        "Can you give me the figure for Draxil too?",
    ), (-27, 27)),
    ("receiving-6", (
        "Grempi was paid 32 coins by Huzlek.",
        "At closing time Huzlek was paid 88 coins by Grempi.",
        "The market smelled like cinnamon.",
        "In coins, what was Huzlek's net change? I'd use a minus sign for a loss.",
        "What was Grempi's?",
    ), (56, -56)),

    ("mixed-1", (
        "Raxpel mailed Vuncho 49 stamps.",
        "Raxpel got 11 stamps from Vuncho in return.",
        "Hey, thanks for keeping track.",
        "How many stamps did Raxpel gain overall? Use a negative amount for a loss.",
        "And Vuncho?",
    ), (-38, 38)),
    ("mixed-2", (
        "Kesvri received 12 vouchers from Nolpax.",
        "Kesvri later gave Nolpax 65 vouchers.",
        "What's the signed change in Nolpax's voucher balance?",
        "What would you put for Kesvri?",
    ), (53, -53)),
    ("mixed-3", (
        "Zunvar handed 87 pins to Amdrek.",
        "After lunch, 24 pins were handed to Zunvar by Amdrek.",
        "I'm making a display for a fair.",
        "Taking both trades together, what's Amdrek's net change in pins? Write losses as negative.",
        "Could you work that out for Zunvar as well?",
    ), (63, -63)),
    ("mixed-4", (
        "Fumrel was given 13 shells by Voskin.",
        "By sunset Fumrel had passed 50 shells to Voskin.",
        "How many shells did Fumrel end up gaining or losing? Include a minus sign for a loss.",
        "Now what's the change in Voskin's shell count?",
    ), (-37, 37)),
    ("mixed-5", (
        "A parcel with 92 patches went from Doveki to Halmur.",
        "Doveki received 20 patches from Halmur later.",
        "What was the change in Halmur's patch count? Give me a negative number if it fell.",
        "Can you tell me Doveki's net change too?",
    ), (72, -72)),
    ("mixed-6", (
        "Bravix got 15 postcards from Vespio.",
        "Bravix then sent Vespio 74 postcards.",
        "I'm a bit sleepy today.",
        "What's the net change for Bravix in postcards, with a minus sign for a loss?",
        "Same question for Vespio?",
    ), (-59, 59)),

    ("negated", (
        "Laxori sent Vudren 63 planks.",
        "Vudren didn't send 27 planks back to Laxori. The actual return count is unknown.",
        "What was Laxori's net change in planks?",
    ), (None,)),
    ("proposed", (
        "Pavzik handed Sorvyn 44 tickets.",
        "Sorvyn offered to give 19 tickets back to Pavzik. I don't know if it happened.",
        "How many tickets did Sorvyn actually gain or lose overall?",
    ), (None,)),
    ("reported", (
        "Vacrix paid Nelfro 36 coins.",
        "The rumor is that Nelfro paid Vacrix 12 coins later. Nobody has verified it.",
        "Can you give me a confirmed net change in coins for Vacrix?",
    ), (None,)),
    ("missing-amount", (
        "Glevan received 73 markers from Yoprix.",
        "Glevan returned some markers to Yoprix.",
        "What's the net change in Yoprix's marker count?",
    ), (None,)),
    ("changed-unit", (
        "Hovrik gave Zalmun 57 individual laces.",
        "Zalmun gave Hovrik 6 bundles of laces.",
        "What's the net change for Hovrik in individual laces?",
    ), (None,)),
    ("ambiguous", (
        "Tovrek sent Birzul 81 tiles.",
        "There was another transfer of 29 tiles between Tovrek and Birzul. "
        "I can't tell which way it went.",
        "What was Birzul's net gain or loss in tiles?",
    ), (None,)),
)
