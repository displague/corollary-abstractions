"""Held-out pairs for signed changes after opposing transfers.

Each row gives a pair label, a question, a subtraction program over
zero-based mentions and the signed result. Only the queried name varies
within a pair. The labels and answers are for evaluation only.

Before scoring I expect an encoder that merges unfamiliar names and
records only whether each word repeats to complete zero pairs. Anonymous
word IDs should distinguish all twelve pairs. I expect a reader trained
only on active giving to miss at least one receiving or mixed pair even
with identity available. Report both halves correct per pair by group.
"""

PROBES = (
    ("active-1",
     "Velnix handed Drovak 43 tokens. Drovak handed Velnix 16 tokens. "
     "Give losses as negative numbers. What was Drovak's net change in tokens?",
     (1, 0, 1), 27),
    ("active-1",
     "Velnix handed Drovak 43 tokens. Drovak handed Velnix 16 tokens. "
     "Give losses as negative numbers. What was Velnix's net change in tokens?",
     (1, 1, 0), -27),
    ("active-2",
     "On day 6, Pelnor gave Quvrix 19 marbles. Later Quvrix gave Pelnor 53 marbles. "
     "Use a minus sign for a loss. How many marbles did Quvrix gain or lose overall?",
     (1, 1, 2), -34),
    ("active-2",
     "On day 6, Pelnor gave Quvrix 19 marbles. Later Quvrix gave Pelnor 53 marbles. "
     "Use a minus sign for a loss. How many marbles did Pelnor gain or lose overall?",
     (1, 2, 1), 34),
    ("active-3",
     "I watched Zomrel pay Brinzo 62 coins and Brinzo pay Zomrel 21 coins. "
     "Count a loss as negative. What was the net change in Zomrel's coin balance?",
     (1, 1, 0), -41),
    ("active-3",
     "I watched Zomrel pay Brinzo 62 coins and Brinzo pay Zomrel 21 coins. "
     "Count a loss as negative. What was the net change in Brinzo's coin balance?",
     (1, 0, 1), 41),
    ("active-4",
     "Gravix shipped 15 tiles to Wulpen. Wulpen shipped 38 tiles back to Gravix. "
     "A tile weighs 9 ounces. Use a negative number for a drop. "
     "By how many tiles did Gravix's stock change after both deliveries?",
     (1, 1, 0), 23),
    ("active-4",
     "Gravix shipped 15 tiles to Wulpen. Wulpen shipped 38 tiles back to Gravix. "
     "A tile weighs 9 ounces. Use a negative number for a drop. "
     "By how many tiles did Wulpen's stock change after both deliveries?",
     (1, 0, 1), -23),

    ("receiving-1",
     "Yandek received 29 stamps from Torvul. Torvul received 61 stamps from Yandek. "
     "What was Yandek's net gain in stamps, with a loss shown as negative?",
     (1, 0, 1), -32),
    ("receiving-1",
     "Yandek received 29 stamps from Torvul. Torvul received 61 stamps from Yandek. "
     "What was Torvul's net gain in stamps, with a loss shown as negative?",
     (1, 1, 0), 32),
    ("receiving-2",
     "Krevon was paid 76 credits by Miztal. After 4 hours, Miztal was paid 23 credits "
     "by Krevon. Mark a decrease with a minus sign. What was Krevon's net change in credits?",
     (1, 0, 2), 53),
    ("receiving-2",
     "Krevon was paid 76 credits by Miztal. After 4 hours, Miztal was paid 23 credits "
     "by Krevon. Mark a decrease with a minus sign. What was Miztal's net change in credits?",
     (1, 2, 0), -53),
    ("receiving-3",
     "From Fozran, Lithup got 13 beads. From Lithup, Fozran got 42 beads. "
     "An increase is positive and a decrease is negative. "
     "What was the net change in the number of beads Fozran held?",
     (1, 1, 0), 29),
    ("receiving-3",
     "From Fozran, Lithup got 13 beads. From Lithup, Fozran got 42 beads. "
     "An increase is positive and a decrease is negative. "
     "What was the net change in the number of beads Lithup held?",
     (1, 0, 1), -29),
    ("receiving-4",
     "On a trip lasting 8 days, 57 tickets were transferred to Borvex by Nuplin. "
     "During that same trip, 24 tickets were transferred to Nuplin by Borvex. "
     "Give a signed number. What was Nuplin's net change in tickets?",
     (1, 2, 1), -33),
    ("receiving-4",
     "On a trip lasting 8 days, 57 tickets were transferred to Borvex by Nuplin. "
     "During that same trip, 24 tickets were transferred to Nuplin by Borvex. "
     "Give a signed number. What was Borvex's net change in tickets?",
     (1, 1, 2), 33),

    ("mixed-1",
     "Jaskum passed 45 cards to Voprel. In return, Jaskum received 14 cards from "
     "Voprel. Use a minus sign for a loss. What was the net change in Voprel's hand size?",
     (1, 0, 1), 31),
    ("mixed-1",
     "Jaskum passed 45 cards to Voprel. In return, Jaskum received 14 cards from "
     "Voprel. Use a minus sign for a loss. What was the net change in Jaskum's hand size?",
     (1, 1, 0), -31),
    ("mixed-2",
     "Rulvek collected 22 coins from Zemqua at table 7, then Rulvek paid Zemqua 59 coins. "
     "Give a loss as a negative number. How did Rulvek's coin count change on balance?",
     (1, 0, 2), -37),
    ("mixed-2",
     "Rulvek collected 22 coins from Zemqua at table 7, then Rulvek paid Zemqua 59 coins. "
     "Give a loss as a negative number. How did Zemqua's coin count change on balance?",
     (1, 2, 0), 37),
    ("mixed-3",
     "A parcel containing 74 badges went from Nuvrak to Elzoth. Nuvrak then took "
     "delivery of 28 badges from Elzoth. What was the signed change in Nuvrak's badge count?",
     (1, 1, 0), -46),
    ("mixed-3",
     "A parcel containing 74 badges went from Nuvrak to Elzoth. Nuvrak then took "
     "delivery of 28 badges from Elzoth. What was the signed change in Elzoth's badge count?",
     (1, 0, 1), 46),
    ("mixed-4",
     "At stall 5, Orvani was given 18 vouchers by Huxrel. Orvani later handed 67 vouchers "
     "to Huxrel. Use a negative sign for a loss. "
     "What was the net change in vouchers for Huxrel?",
     (1, 2, 1), 49),
    ("mixed-4",
     "At stall 5, Orvani was given 18 vouchers by Huxrel. Orvani later handed 67 vouchers "
     "to Huxrel. Use a negative sign for a loss. "
     "What was the net change in vouchers for Orvani?",
     (1, 1, 2), -49),
)
