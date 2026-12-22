"""Independent final-answer transfer holdout. Evaluation only.

Each case contains a unique key, standalone question, program and answer.
A program is (operation, left, right). Operations 0 through 3 denote
addition, subtraction, multiplication and exact division respectively.
Offsets refer to zero-based digit mentions. Commutative programs use
ascending offsets. Each control has no determined arithmetic answer.

Predict before scoring that a quantity-only reader will complete zero
pairs, and that changing the requested operands while retaining the
operation will cause at least one missed pair for a word-aware reader.
Score both questions correct per pair and numerical answers to controls
separately. Only the question is supplied for inference.
"""

CASES = (
    ("pair-01a",
     "I picked 24 plums on Friday and 57 on Saturday. How many fewer did I pick on Friday?",
     (1, 1, 0), 33),
    ("pair-01b",
     "I picked 24 plums on Friday and 57 on Saturday. How many plums did I pick over those "
     "days?",
     (0, 0, 1), 81),
    ("pair-02a",
     "We have 17 morning swimmers and 11 evening swimmers. They each pay 8 dollars. How much "
     "money comes in from the morning group?",
     (2, 0, 2), 136),
    ("pair-02b",
     "We have 17 morning swimmers and 11 evening swimmers. They each pay 8 dollars. How much "
     "money comes in from the evening group?",
     (2, 1, 2), 88),
    ("pair-03a",
     "My rectangular notice board is 31 inches tall and 13 inches wide. By how many inches "
     "does its height exceed its width?",
     (1, 0, 1), 18),
    ("pair-03b",
     "My rectangular notice board is 31 inches tall and 13 inches wide. How many square "
     "inches of cork would cover the front?",
     (2, 0, 1), 403),
    ("pair-04a",
     "My call log shows 11 calls on Monday, 26 on Tuesday and 43 on Wednesday. Of those "
     "calls, how many came in before Wednesday?",
     (0, 0, 1), 37),
    ("pair-04b",
     "My call log shows 11 calls on Monday, 26 on Tuesday and 43 on Wednesday. Of those "
     "calls, how many came in after Monday?",
     (0, 1, 2), 69),
    ("pair-05a",
     "We booked 6 rooms at the lodge for 54 dollars in total. Split evenly, what's the bill "
     "per room?",
     (3, 1, 0), 9),
    ("pair-05b",
     "We booked 6 rooms at the lodge for 54 dollars each. What's the bill for all the rooms?",
     (2, 0, 1), 324),
    ("pair-06a",
     "To frame my print, Lake quoted 92 dollars, Elm quoted 37 and Union quoted 58. What "
     "would I save by picking Union over Lake?",
     (1, 0, 2), 34),
    ("pair-06b",
     "To frame my print, Lake quoted 92 dollars, Elm quoted 37 and Union quoted 58. What "
     "would I save by picking Elm over Union?",
     (1, 2, 1), 21),
    ("pair-07a",
     "My design app offers 14 fonts and 9 text colors. How many choices are listed across "
     "those menus altogether?",
     (0, 0, 1), 23),
    ("pair-07b",
     "My design app offers 14 fonts and 9 text colors. If every font works with every color, "
     "how many font and color combinations can I try?",
     (2, 0, 1), 126),
    ("pair-08a",
     "I've got 96 beads. A short bracelet takes 6 beads and a long bracelet takes 12. How "
     "many long bracelets could I make if I made no short ones?",
     (3, 0, 2), 8),
    ("pair-08b",
     "I've got 96 beads. A short bracelet takes 6 beads and a long bracelet takes 12. How "
     "many short bracelets could I make if I made no long ones?",
     (3, 0, 1), 16),
    ("pair-09a",
     "The bus ride used to take 60 minutes. Now it takes 12 minutes. How many of the shorter "
     "rides fit in the time the old ride took?",
     (3, 0, 1), 5),
    ("pair-09b",
     "The bus ride used to take 60 minutes. Now it takes 12 minutes. How many minutes am I "
     "saving per ride?",
     (1, 0, 1), 48),
    ("pair-10a",
     "I packed 15 rye rolls, 38 plain rolls and 22 seeded rolls in separate bags. How many "
     "rolls weren't plain?",
     (0, 0, 2), 37),
    ("pair-10b",
     "I packed 15 rye rolls, 38 plain rolls and 22 seeded rolls in separate bags. How many "
     "rolls weren't rye?",
     (0, 1, 2), 60),
    ("pair-11a",
     "I stocked the lounge with 6 decaf coffee pods and 84 regular coffee pods. How many "
     "times as many regular pods did I put out as decaf ones?",
     (3, 1, 0), 14),
    ("pair-11b",
     "I stocked the lounge with 6 decaf coffee pods and 84 regular coffee pods. How many "
     "coffee pods did I put out in all?",
     (0, 0, 1), 90),
    ("pair-12a",
     "My leg took 28 minutes, Pat's took 4 minutes and the whole relay took 84 minutes. How "
     "many times as long was my leg as Pat's?",
     (3, 0, 1), 7),
    ("pair-12b",
     "My leg took 28 minutes, Pat's took 4 minutes and the whole relay took 84 minutes. How "
     "many times as long was the whole relay as my leg?",
     (3, 2, 0), 3),
    ("pair-13a",
     "I'm making a grid with 7 rows and 19 columns. I need a label for each row and each "
     "column. How many labels should I print?",
     (0, 0, 1), 26),
    ("pair-13b",
     "I'm making a grid with 7 rows and 19 columns. How many cells will I have?",
     (2, 0, 1), 133),
    ("pair-14a",
     "It was 8 degrees at dawn, 36 at noon and 23 at sunset. How many degrees warmer was it "
     "at sunset than at dawn?",
     (1, 2, 0), 15),
    ("pair-14b",
     "It was 8 degrees at dawn, 36 at noon and 23 at sunset. How many degrees did it cool off "
     "from noon to sunset?",
     (1, 1, 2), 13),
    ("pair-15a",
     "The recipe calls for 5 grams of salt. I tipped in 45 grams. How many times the "
     "recommended amount did I use?",
     (3, 1, 0), 9),
    ("pair-15b",
     "The recipe calls for 5 grams of salt. I tipped in 45 grams. How many grams over did I "
     "go?",
     (1, 1, 0), 40),
    ("pair-16a",
     "I hired a kayak for 3 hours at 17 dollars an hour and a bike for 5 hours at 12 dollars "
     "an hour. What did the bike hire cost me?",
     (2, 2, 3), 60),
    ("pair-16b",
     "I hired a kayak for 3 hours at 17 dollars an hour and a bike for 5 hours at 12 dollars "
     "an hour. What did the kayak hire cost me?",
     (2, 0, 1), 51),
    ("pair-17a",
     "The printer made 63 stickers across 7 equal runs. How many stickers came out per run?",
     (3, 0, 1), 9),
    ("pair-17b",
     "The printer made 63 stickers per run for 7 runs. How many stickers came out altogether?",
     (2, 0, 1), 441),
    ("pair-18a",
     "I'm putting together 4 snack platters with 13 olives and 7 crackers on each. How many "
     "crackers do I need?",
     (2, 0, 2), 28),
    ("pair-18b",
     "I'm putting together 4 snack platters with 13 olives and 7 crackers on each. How many "
     "olives do I need?",
     (2, 0, 1), 52),
    ("pair-19a",
     "Our choir has 8 altos and 23 sopranos. How many different duets could we form by "
     "pairing an alto with a soprano?",
     (2, 0, 1), 184),
    ("pair-19b",
     "Our choir has 8 altos and 23 sopranos. How many more sopranos than altos are there?",
     (1, 1, 0), 15),
    ("pair-20a",
     "In 6 mornings I packed 90 parcels and I processed 36 returns over 4 afternoons. How "
     "many returns did I process per afternoon on average?",
     (3, 2, 3), 9),
    ("pair-20b",
     "In 6 mornings I packed 90 parcels and I processed 36 returns over 4 afternoons. How "
     "many parcels did I pack per morning on average?",
     (3, 1, 0), 15),
    ("pair-21a",
     "My podcast trailer runs 38 seconds and my theme runs 17 seconds. How long would they "
     "play back to back, in seconds?",
     (0, 0, 1), 55),
    ("pair-21b",
     "My podcast trailer runs 38 seconds and my theme runs 17 seconds. How many seconds "
     "longer is the trailer than the theme?",
     (1, 0, 1), 21),
    ("pair-22a",
     "My costs were 34 dollars for parts, 13 for parking, 47 for labor and 6 for gas. What "
     "did the parking and gas cost me together?",
     (0, 1, 3), 19),
    ("pair-22b",
     "My costs were 34 dollars for parts, 13 for parking, 47 for labor and 6 for gas. What "
     "did the parts and labor cost me together?",
     (0, 0, 2), 81),
    ("pair-23a",
     "I scanned 72 color photos and 8 black and white photos. How many color photos did I "
     "scan for every black and white photo?",
     (3, 0, 1), 9),
    ("pair-23b",
     "I scanned 72 color photos and 8 black and white photos. How many photos did I scan "
     "altogether?",
     (0, 0, 1), 80),
    ("pair-24a",
     "My suitcase weighs 7 pounds empty and 33 pounds packed. The airline allows 52 pounds. "
     "How many pounds do the contents weigh?",
     (1, 1, 0), 26),
    ("pair-24b",
     "My suitcase weighs 7 pounds empty and 33 pounds packed. The airline allows 52 pounds. "
     "How much more weight can I pack, in pounds?",
     (1, 2, 1), 19),
    ("control-1",
     "I worked 7 shifts and drove 18 miles to get there each day. How much was I paid for the "
     "shifts?",
     None, None),
    ("control-2",
     "At our club, 22 members play tennis and 17 play squash. Some play both. How many "
     "distinct members play at least one of those sports?",
     None, None),
    ("control-3",
     "My notebook says I used 8 rolls of wallpaper and the invoice says I used 12. I'm unsure "
     "which is right. How many did I actually use?",
     None, None),
    ("control-4",
     "I've sold 31 prints. A customer might buy another 7 tomorrow, but hasn't decided. What "
     "will my exact sales count be tomorrow night?",
     None, None),
    ("control-5",
     "We seated 34 guests inside and 23 outside. Who organized the dinner?",
     None, None),
    ("control-6",
     "I have 4 crates of bottles and 7 loose bottles. What's my total count of individual "
     "bottles?",
     None, None),
    ("control-7",
     "My statement shows 53 dollars and 19 dollars. I can't tell which was a charge and which "
     "was a refund. By how much did my balance go up or down?",
     None, None),
    ("control-8",
     "The garden measures 15 feet across and 32 feet long. How many bushes are growing there?",
     None, None),
)

PAIRS = (
    ("pair-01a", "pair-01b"),
    ("pair-02a", "pair-02b"),
    ("pair-03a", "pair-03b"),
    ("pair-04a", "pair-04b"),
    ("pair-05a", "pair-05b"),
    ("pair-06a", "pair-06b"),
    ("pair-07a", "pair-07b"),
    ("pair-08a", "pair-08b"),
    ("pair-09a", "pair-09b"),
    ("pair-10a", "pair-10b"),
    ("pair-11a", "pair-11b"),
    ("pair-12a", "pair-12b"),
    ("pair-13a", "pair-13b"),
    ("pair-14a", "pair-14b"),
    ("pair-15a", "pair-15b"),
    ("pair-16a", "pair-16b"),
    ("pair-17a", "pair-17b"),
    ("pair-18a", "pair-18b"),
    ("pair-19a", "pair-19b"),
    ("pair-20a", "pair-20b"),
    ("pair-21a", "pair-21b"),
    ("pair-22a", "pair-22b"),
    ("pair-23a", "pair-23b"),
    ("pair-24a", "pair-24b"),
)
