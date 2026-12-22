"""Two sets of twelve independent AI-authored paraphrases. See ADR 0081."""
SCIENCE = [
    ("physics.circuits.ohms_law", "I know the amps going through a resistor and how many ohms it has. What should my voltmeter read across it?"),
    ("physics.mechanics.hookes_law", "If I stretch a spring a little farther, how much harder does it pull back?"),
    ("physics.gravitation.newton_universal_gravitation", "If the Moon were twice as far from Earth, how strong would the gravitational pull between them be?"),
    ("physics.electromagnetism.coulombs_law", "How does the electric repulsion between two stationary electrons change if I move them closer together?"),
    ("physics.frames.galilean_velocity_addition", "I'm walking toward the front of a train cruising steadily down a straight track. How fast am I going as seen from the platform?"),
    ("physics.thermodynamics.ideal_gas_law", "If I warm up a sealed rigid tank of thin gas, what happens to the pressure inside?"),
    ("physics.mechanics.kinetic_energy", "How many joules does a moving bicycle have just from rolling along, given its weight in kilos and how fast it's going?"),
    ("chemistry.spectroscopy.beer_lambert_law", "My spectrometer shines a laser through a dilute dye. How does using a wider sample cell affect the absorbance reading?"),
    ("chemistry.acid_base.henderson_hasselbalch", "I've mixed vinegar and sodium acetate to make a buffer. How do I estimate its pH from the proportions and the pKa?"),
    ("chemistry.solutions.molarity_definition", "I dissolved a known number of moles of salt in water. Do I use the starting litres of water or the final liquid level to get moles per litre?"),
    ("chemistry.kinetics.arrhenius_equation", "How can I use the activation energy to predict how much faster a chemical step goes when I heat it up?"),
    ("chemistry.kinetics.half_life_first_order", "If a chemical breaks down by the same percentage every minute, does starting with twice as much change how long it takes for half to disappear?")
]

MATH = [
    ("geometry.perimeter_formulas.rectangle_perimeter_formula", "I know how long and how wide my rectangular garden is. How much fencing would go all the way around it?"),
    ("geometry.surface_area_formulas.sphere_surface_area", "If I measure from the center of a perfectly round ball to its skin, how much material would it take to cover the whole thing?"),
    ("geometry.circle_formulas.circle_area_from", "I measured around the rim of my round table with a tape. How can I get the size of the tabletop in square feet from just that reading?"),
    ("algebra.polynomial_equations.quadratic_formula", "How do I find both roots of a second-degree polynomial directly from its three coefficients?"),
    ("numbertheory.parity.odd_sum_even", "Each of two groups has one kid left over when they pair up. If they mingle, can everyone find a partner?"),
    ("numbertheory.primality.only_even_prime", "Could a prime bigger than two ever split into two equal whole parts?"),
    ("numbertheory.irrationality.sqrt_prime_irrational", "Could an exact fraction multiplied by itself ever give me a prime number?"),
    ("calculus.differentiation.chain_rule", "When I feed one function's output straight into another, how do I work out the slope of the whole thing?"),
    ("settheory.cardinality.inclusion_exclusion_two_sets", "I know the size of each club and how many people belong to both. How many distinct members do the two clubs have altogether?"),
    ("graphtheory.enumeration.complete_graph_edge_count", "If everyone in the tournament plays everyone else exactly once, how many matches do we need to schedule?"),
    ("probstat.transform.z_standardization", "How do I express my exam score in standard deviations above or below the class average?"),
    ("trigonometry.symmetry.cosine_even", "If I measure an angle clockwise instead of counterclockwise, does its cosine change?")
]

VERBS = ("warned", "invited", "followed", "rescued", "called", "scolded",
         "rewarded", "arrested", "interviewed", "paid", "helped", "photographed")
