"""Independent reference exchanges. Each pair changes only the person asked about."""

# Pair label, question, (subtract, incoming mention, outgoing mention), signed change.
SUPPORT = (
    (
        "marbles",
        "Veyra handed Orven 8 marbles. Orven returned 3 marbles to Veyra. "
        "What was the net change in Veyra's marble count?",
        (1, 1, 0), -5,
    ),
    (
        "marbles",
        "Veyra handed Orven 8 marbles. Orven returned 3 marbles to Veyra. "
        "What was the net change in Orven's marble count?",
        (1, 0, 1), 5,
    ),
    (
        "seeds",
        "Kelvi received 4 seed packets from Nauro and passed 11 seed packets to Nauro. "
        "How many packets did Nauro gain overall, counting a loss as negative?",
        (1, 1, 0), 7,
    ),
    (
        "seeds",
        "Kelvi received 4 seed packets from Nauro and passed 11 seed packets to Nauro. "
        "How many packets did Kelvi gain overall, counting a loss as negative?",
        (1, 0, 1), -7,
    ),
    (
        "freight",
        "At the dock, Brelan shipped 6 crates to Ivori. In return, Ivori sent Brelan 15 crates. "
        "What's the net change in the number of crates Brelan has?",
        (1, 1, 0), 9,
    ),
    (
        "freight",
        "At the dock, Brelan shipped 6 crates to Ivori. In return, Ivori sent Brelan 15 crates. "
        "What's the net change in the number of crates Ivori has?",
        (1, 0, 1), -9,
    ),
    (
        "tokens",
        "Pevin collected 16 tokens from Yalmi. Later Yalmi took 19 tokens from Pevin. "
        "Using a minus sign for a loss, by how many tokens did Pevin's balance change?",
        (1, 0, 1), -3,
    ),
    (
        "tokens",
        "Pevin collected 16 tokens from Yalmi. Later Yalmi took 19 tokens from Pevin. "
        "Using a minus sign for a loss, by how many tokens did Yalmi's balance change?",
        (1, 1, 0), 3,
    ),
    (
        "refund",
        "Kavro paid Lunek 21 dollars for repairs and got a refund of 5 dollars from Lunek. "
        "What was the net change in Kavro's cash balance?",
        (1, 1, 0), -16,
    ),
    (
        "refund",
        "Kavro paid Lunek 21 dollars for repairs and got a refund of 5 dollars from Lunek. "
        "What was the net change in Lunek's cash balance?",
        (1, 0, 1), 16,
    ),
    (
        "fabric",
        "Zelvik accepted 17 rolls of fabric from Tirlo. Tirlo picked up 6 rolls from Zelvik. "
        "After the exchange, what was the net change in Zelvik's stock of fabric rolls?",
        (1, 0, 1), 11,
    ),
    (
        "fabric",
        "Zelvik accepted 17 rolls of fabric from Tirlo. Tirlo picked up 6 rolls from Zelvik. "
        "After the exchange, what was the net change in Tirlo's stock of fabric rolls?",
        (1, 1, 0), -11,
    ),
)
