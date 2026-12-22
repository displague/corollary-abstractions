"""Held-out conversations for checking the requested unit of a net change.

Each script starts with an empty ledger. Only the last len(answers) turns
are questions. A negative result denotes a loss. None means there is no
supported numerical answer to the question. An unmentioned unit has no
known history, so a balance in a different unit cannot justify a zero.

Before scoring I expect a system that retains people and quantities but
ignores the requested unit to give at least one unsupported number. Score
both matching queries together, and report wrong-unit and unrelated
answers separately. Keep all episodes of a pair in the same split.
"""

CASES = (
    ("exchange-01", (
        "Velmur delivered 37 lanterns to Rispel.",
        "Rispel delivered 9 lanterns to Velmur later.",
        "The garden looked lovely afterward.",
        "By how many lanterns did Rispel's stock rise or fall? Write losses as negative.",
        "What was the change in Velmur's lantern count, including the sign?",
    ), (28, -28)),
    ("exchange-02", (
        "Ondrax gave Bulvyn 16 clips.",
        "By lunchtime, Bulvyn had given 52 clips to Ondrax.",
        "How many clips did Bulvyn gain or lose across the trades? Use a minus for a loss.",
        "How much did Ondrax's clip count change on balance, with losses negative?",
    ), (-36, 36)),
    ("exchange-03", (
        "Fradek handed Silvot 59 labels.",
        "Silvot handed 22 labels to Fradek after lunch.",
        "Thanks for helping me tidy up.",
        "What's the signed difference between the final and starting label counts for Fradek?",
        "How many labels was Silvot up or down in the end? Count a drop as negative.",
    ), (-37, 37)),
    ("exchange-04", (
        "At the depot, Ovrem sent 18 barrels to Zinrik.",
        "Zinrik then dispatched 63 barrels to Ovrem.",
        "Taking both shipments into account, what was Ovrem's net change in barrels?",
        "What gain or loss should I enter for Zinrik in the barrel column? Use a minus sign for losses.",
    ), (45, -45)),
    ("exchange-05", (
        "Mivron received 84 pencils from Lagzel.",
        "Later Lagzel received 26 pencils from Mivron.",
        "I finally found my glasses.",
        "What's the net increase in Mivron's pencil supply, treating a decrease as negative?",
        "How many pencils did Lagzel gain overall? Use a negative answer if needed.",
    ), (58, -58)),
    ("exchange-06", (
        "Wexlin was given 15 marbles by Jorvek.",
        "Jorvek was given 48 marbles by Wexlin later on.",
        "What signed change should I record for Wexlin's marbles?",
        "How did Jorvek's marble count change overall? Write a decrease with a minus sign.",
    ), (-33, 33)),
    ("exchange-07", (
        "At the fundraiser, 68 posters were passed to Kuzren by Neldax.",
        "After the event, 29 posters were passed to Neldax by Kuzren.",
        "I liked the music there.",
        "What was Neldax's overall change in posters, with a negative sign for a loss?",
        "For Kuzren, what change in the poster count should go in my notes? Put a minus on a drop.",
    ), (-39, 39)),
    ("exchange-08", (
        "Pevran collected 23 medals from Auvrik.",
        "Auvrik collected 65 medals from Pevran on Friday.",
        "How many medals ahead or behind did Auvrik end up? A loss counts as negative.",
        "What was Pevran's net change in the number of medals?",
    ), (42, -42)),
    ("exchange-09", (
        "Druvex sent Halpen 72 mugs.",
        "Druvex later received 21 mugs from Halpen.",
        "It was sunny by then.",
        "Net of both deliveries, how much did Halpen's mug count change?",
        "How many mugs did Druvex gain, counting anything lost as negative?",
    ), (51, -51)),
    ("exchange-10", (
        "Luvrek got 14 flags from Vashim.",
        "Luvrek then handed Vashim 46 flags.",
        "How much did Luvrek's flag count go up or down? Give a loss as negative.",
        "What was the net change in flags for Vashim after both exchanges?",
    ), (-32, 32)),
    ("exchange-11", (
        "Yosvek transferred 93 chairs to Bramzi.",
        "Later, 36 chairs were delivered to Yosvek by Bramzi.",
        "That was a busy afternoon.",
        "What was the signed change in chairs for Yosvek?",
        "After all that, what was Bramzi's net gain or loss in chairs?",
    ), (-57, 57)),
    ("exchange-12", (
        "From Givlen, Norzax received 27 wallets.",
        "Norzax later gave 71 wallets to Givlen.",
        "How many wallets did Givlen gain overall, using negative numbers for losses?",
        "How should I record the net change in Norzax's wallet count?",
    ), (44, -44)),
    ("other-01", (
        "Velmur delivered 37 lanterns to Rispel.",
        "Rispel delivered 9 lanterns to Velmur later.",
        "The garden looked lovely afterward.",
        "By how many cushions did Rispel's stock rise or fall? Write losses as negative.",
    ), (None,)),
    ("other-02", (
        "Ondrax gave Bulvyn 16 clips.",
        "By lunchtime, Bulvyn had given 52 clips to Ondrax.",
        "How much did Ondrax's ribbon count change on balance, with losses negative?",
    ), (None,)),
    ("other-03", (
        "Fradek handed Silvot 59 labels.",
        "Silvot handed 22 labels to Fradek after lunch.",
        "Thanks for helping me tidy up.",
        "What's the signed difference between the final and starting candle counts for Fradek?",
    ), (None,)),
    ("other-04", (
        "At the depot, Ovrem sent 18 barrels to Zinrik.",
        "Zinrik then dispatched 63 barrels to Ovrem.",
        "What gain or loss should I enter for Zinrik in the crate column? Use a minus sign for losses.",
    ), (None,)),
    ("other-05", (
        "Mivron received 84 pencils from Lagzel.",
        "Later Lagzel received 26 pencils from Mivron.",
        "I finally found my glasses.",
        "How many dishes did Lagzel gain overall? Use a negative answer if needed.",
    ), (None,)),
    ("other-06", (
        "Wexlin was given 15 marbles by Jorvek.",
        "Jorvek was given 48 marbles by Wexlin later on.",
        "What signed change should I record for Wexlin's shoes?",
    ), (None,)),
    ("other-07", (
        "At the fundraiser, 68 posters were passed to Kuzren by Neldax.",
        "After the event, 29 posters were passed to Neldax by Kuzren.",
        "I liked the music there.",
        "What was Neldax's overall change in guitars, with a negative sign for a loss?",
    ), (None,)),
    ("other-08", (
        "Pevran collected 23 medals from Auvrik.",
        "Auvrik collected 65 medals from Pevran on Friday.",
        "What was Pevran's net change in the number of hats?",
    ), (None,)),
    ("other-09", (
        "Druvex sent Halpen 72 mugs.",
        "Druvex later received 21 mugs from Halpen.",
        "It was sunny by then.",
        "Net of both deliveries, how much did Halpen's pin count change?",
    ), (None,)),
    ("other-10", (
        "Luvrek got 14 flags from Vashim.",
        "Luvrek then handed Vashim 46 flags.",
        "What was the net change in trays for Vashim after both exchanges?",
    ), (None,)),
    ("other-11", (
        "Yosvek transferred 93 chairs to Bramzi.",
        "Later, 36 chairs were delivered to Yosvek by Bramzi.",
        "That was a busy afternoon.",
        "After all that, what was Bramzi's net gain or loss in brushes?",
    ), (None,)),
    ("other-12", (
        "From Givlen, Norzax received 27 wallets.",
        "Norzax later gave 71 wallets to Givlen.",
        "How many mirrors did Givlen gain overall, using negative numbers for losses?",
    ), (None,)),
    ("control-color", (
        "Rivtak gave Minzel 35 vases.",
        "Minzel gave Rivtak 11 vases.",
        "What color were the vases Minzel gave away?",
    ), (None,)),
    ("control-stock", (
        "Tosven paid Elnori 42 coins.",
        "Elnori paid Tosven 13 coins.",
        "How many coins does Elnori own now?",
    ), (None,)),
    ("control-direction", (
        "Hozril sent Duvane 77 badges.",
        "Another 19 badges changed hands between Hozril and Duvane, but I missed which way.",
        "What was Hozril's net change in badges?",
    ), (None,)),
    ("control-uncertain", (
        "Korvay delivered 54 pails to Mezirn.",
        "Mezirn may have returned 17 pails to Korvay. I'm still waiting for confirmation.",
        "What was Mezirn's actual change in pails?",
    ), (None,)),
)
