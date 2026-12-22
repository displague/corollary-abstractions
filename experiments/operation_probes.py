"""Fresh single-step probes for ordered quantity programs, for evaluation only.

Each row gives a pair ID, question, (operation, left slot, right slot), answer.
Slots count numeric mentions from zero. Addition (0) and multiplication (2)
use increasing slots. Subtraction (1) and division (3) preserve direction.
The pair ID, program and answer are never features.

Predictions before scoring: a deterministic count-only selector completes
zero program pairs. A fixed multiply-first-two rule hits at least one
individual row. Expect at least one word-aware seed to complete a pair,
and expect each seed to miss at least one of the signed reversals. Report
both program and answer agreement, including failures on irrelevant numbers.

Balancing the operations puts addition against multiplication in the
eight operation changes. The eight order changes split evenly between
subtraction and division. Some order changes preserve the numerical
answer, so matching the result alone cannot establish slot selection.
"""

PROBES = (
    ("tide",
     "The depth gauge read 27 cm at dawn and 44 cm at noon. What's the signed change "
     "in centimeters from dawn to noon? Use a negative value for a drop.",
     (1, 1, 0), 17),
    ("tide",
     "The depth gauge read 27 cm at dawn and 44 cm at noon. What's the signed change "
     "in centimeters from noon back to dawn? Use a negative value for a drop.",
     (1, 0, 1), -17),
    ("box_office",
     "We paid 7 dollars to book the hall and 19 dollars to rent a projector. "
     "How much did we spend altogether?",
     (0, 0, 1), 26),
    ("box_office",
     "We paid 7 dollars per seat to book 19 seats. How much did we spend altogether?",
     (2, 0, 1), 133),
    ("mural",
     "I have 154 cm of trim for my mural. How many strips of length 11 cm "
     "can I cut from it without wasting any?",
     (3, 0, 1), 14),
    ("mural",
     "I need strips of length 11 cm for my mural. How many can I cut "
     "from 154 cm of trim without wasting any?",
     (3, 1, 0), 14),
    ("seedlings",
     "My 18 pots all have 6 seedlings apiece. I want a label for every seedling. "
     "How many labels do I need?",
     (2, 0, 1), 108),
    ("seedlings",
     "I have 18 seedlings in 6 pots. I want a label for every seedling and "
     "a separate label for every pot. How many labels do I need?",
     (0, 0, 1), 24),
    ("balcony",
     "My ticket cost 13 dollars. The balcony has 9 rows, each with the same number "
     "of seats, and 252 seats in all. How many seats are in each row?",
     (3, 2, 1), 28),
    ("balcony",
     "My ticket cost 13 dollars. The balcony has 252 seats in all, "
     "spread evenly across 9 rows. How many seats are in each row?",
     (3, 1, 2), 28),
    ("exchange",
     "During 7 trades, Ren sent Kai 65 credits and Kai sent Ren 39 credits. "
     "What was Kai's net gain in credits? Show a loss as negative.",
     (1, 1, 2), 26),
    ("exchange",
     "During 7 trades, Ren sent Kai 65 credits and Kai sent Ren 39 credits. "
     "What was Ren's net gain in credits? Show a loss as negative.",
     (1, 2, 1), -26),
    ("cartography",
     "There are 17 spare folders on my desk. My 8 binders all hold 12 maps apiece. "
     "How many maps are in the binders?",
     (2, 1, 2), 96),
    ("cartography",
     "There are 17 spare folders on my desk. I have 8 maps in the green binder "
     "and 12 in the blue binder. How many maps are in those binders?",
     (0, 1, 2), 20),
    ("badges",
     "I issued 9 adult badges under permit 45 and another 14 junior badges "
     "under that permit. How many badges did I issue?",
     (0, 0, 2), 23),
    ("badges",
     "I ran 9 tours under permit 45 and issued 14 badges per tour. "
     "How many badges did I issue?",
     (2, 0, 2), 126),
    ("footage",
     "Our editor set aside 27 clips from a batch that included 13 still photos "
     "and 95 clips. The project has 6 soundtracks. How many clips weren't set aside?",
     (1, 2, 0), 68),
    ("footage",
     "Our editor started with 95 clips and 13 still photos, then set aside "
     "27 of the clips. The project has 6 soundtracks. How many clips weren't set aside?",
     (1, 0, 2), 68),
    ("costumes",
     "For the 5 dance groups I used 168 blue beads and 43 red beads. "
     "I split all the blue beads evenly across 14 costumes. How many blue beads went on each?",
     (3, 1, 3), 12),
    ("costumes",
     "For the 5 dance groups I decorated 14 costumes. I used 43 red beads and "
     "168 blue beads, splitting the blue beads evenly. How many blue beads went on each?",
     (3, 3, 1), 12),
    ("radio",
     "My radio show has 11 songs and 7 interviews. The opening credits run for "
     "22 seconds and the closing credits for 31 seconds. How many seconds of credits is that?",
     (0, 2, 3), 53),
    ("radio",
     "My radio show has 11 songs and 7 interviews. The sponsor wants "
     "22 announcements lasting 31 seconds apiece. How many seconds of announcements is that?",
     (2, 2, 3), 682),
    ("festival",
     "The festival has 26 stalls, 3 entrances and 55 performers. "
     "We're giving every stall 8 flags. How many flags are going to stalls?",
     (2, 0, 3), 208),
    ("festival",
     "The festival has 26 food stalls, 3 entrances and 55 performers. "
     "We're adding 8 craft stalls. How many food and craft stalls will there be in all?",
     (0, 0, 3), 34),
    ("camera",
     "On camera 9, a recording lasted 12 minutes. I used 3 filters and captured "
     "264 frames in all. The file takes up 85 MB. How many frames per minute on average?",
     (3, 3, 1), 22),
    ("camera",
     "On camera 9, a recording captured 264 frames in all. I used 3 filters and "
     "recorded for 12 minutes. The file takes up 85 MB. How many frames per minute on average?",
     (3, 1, 3), 22),
    ("rehearsal",
     "I booked room 18 for a rehearsal. It seats 73 and has 3 exits. There are 40 "
     "people coming, including 14 musicians. How many seats will be empty if everyone sits?",
     (1, 1, 3), 33),
    ("rehearsal",
     "I booked room 18 for a rehearsal with 40 people. It has 3 exits and seats 73. "
     "The group includes 14 musicians. How many seats will be empty if everyone sits?",
     (1, 3, 1), 33),
    ("refill",
     "The van carries 4 crates of juice, 13 cartons of milk and 27 bottles of water. "
     "Each juice crate holds 16 bottles. The drive takes 38 minutes. "
     "How many bottles of juice are on board?",
     (2, 0, 3), 64),
    ("refill",
     "The van carries 4 bottles of juice, 13 cartons of milk and 27 bottles of water. "
     "We load 16 more bottles of juice. The drive takes 38 minutes. "
     "How many bottles of juice are on board?",
     (0, 0, 3), 20),
    ("greenhouse",
     "There are 6 racks in the greenhouse. We harvested 23 peppers on Monday and "
     "37 tomatoes on Tuesday. We picked 18 more peppers on Friday. It was 29 degrees. "
     "How many peppers did we harvest over those days?",
     (0, 1, 3), 41),
    ("greenhouse",
     "There are 6 racks in the greenhouse. We harvested 23 baskets of peppers and "
     "37 tomatoes on Tuesday. Every basket held 18 peppers. It was 29 degrees. "
     "How many peppers did we harvest in those baskets?",
     (2, 1, 3), 414),
)
