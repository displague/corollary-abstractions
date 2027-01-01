//! "What is density?" and "How are speed and density related?", from the
//! authored entries in `data/` (ADR 0251). It names the entry, and it never
//! guesses at a subject that it does not hold.
use crate::{
    meaning::Examples,
    phrase::{Word, any, bare, sentences},
};
use std::{collections::BTreeSet, sync::{LazyLock, OnceLock}};

pub(crate) struct Entry {
    subject: &'static str,
    pub(crate) id: &'static str,
    /// Without what is in brackets.
    pub(crate) title: String,
    meaning: &'static str,
    formula: &'static str,
    conditions: &'static str,
    symbols: Vec<(&'static str, &'static str)>,
    /// The words that name it.
    pub(crate) key: BTreeSet<String>,
    /// How its author says it is known: "derived", "empirical"...
    pub(crate) status: &'static str,
    /// What checked it, and by which name.
    pub(crate) checks: Vec<(&'static str, &'static str)>,
    /// The book or paper it was written from.
    pub(crate) source: &'static str,
    wider: Vec<&'static str>,
    narrower: Vec<&'static str>,
}

static ENTRIES: LazyLock<Vec<Entry>> = LazyLock::new(|| {
    include_str!(concat!(env!("OUT_DIR"), "/library.tsv"))
        .lines()
        .filter_map(|l| {
            let f: Vec<_> = l.split('\t').collect();
            let [subject, id, title, meaning, formula, conditions, symbols, status, by, names, source, wider, narrower] = f[..] else { return None };
            let symbols = symbols.split("||").filter_map(|s| s.split_once('|')).collect();
            let title = plain(title);
            let list = |s: &'static str| s.split('|').filter(|x| !x.is_empty());
            let checks = list(by).zip(list(names)).collect();
            Some(Entry { subject, id, key: key(&title), title, meaning, formula, conditions, symbols, status, checks, source, wider: list(wider).collect(), narrower: list(narrower).collect() })
        })
        .collect()
});

fn plain(title: &str) -> String {
    let mut deep = 0;
    let kept: String = title
        .chars()
        .filter(|&c| {
            deep += i32::from(c == '(');
            let keep = deep == 0;
            deep -= i32::from(c == ')');
            keep
        })
        .collect();
    kept.split_whitespace().collect::<Vec<_>>().join(" ")
}

/// Other names people use. The second is a title, without what is in brackets.
const NAMES: &[(&str, &str)] = &[
    ("bayes", "Bayes Rule"),
    ("e mc2", "Mass-Energy Equivalence"),
    ("e mc 2", "Mass-Energy Equivalence"),
    ("e mc", "Mass-Energy Equivalence"),
    ("mass energy", "Mass-Energy Equivalence"),
    ("einstein", "Mass-Energy Equivalence"),
    ("einstein energy", "Mass-Energy Equivalence"),
    ("gravity", "Newton's Law of Universal Gravitation"),
    ("gravitation", "Newton's Law of Universal Gravitation"),
    ("newton gravity", "Newton's Law of Universal Gravitation"),
    ("newton gravitation", "Newton's Law of Universal Gravitation"),
    ("gravitational force", "Newton's Law of Universal Gravitation"),
    ("force", "Newton's Second Law"),
    ("f ma", "Newton's Second Law"),
    ("2nd newton", "Newton's Second Law"),
    ("spring force", "Hooke's Law"),
    ("voltage", "Ohm's Law"),
    ("speed", "Average Speed"),
    ("velocity", "Average Speed"),
    ("average velocity", "Average Speed"),
    ("density", "Mass Density"),
    ("pv nrt", "Ideal Gas Law"),
    ("hypotenuse", "Pythagorean Theorem"),
    ("pythagoras", "Pythagorean Theorem"),
    ("pythagorean", "Pythagorean Theorem"),
    ("quadratic", "Quadratic Formula"),
    ("solve quadratic", "Quadratic Formula"),
    ("distance", "Euclidean Distance Formula"),
    ("distance two points", "Euclidean Distance Formula"),
    ("distance between two points", "Euclidean Distance Formula"),
    ("circle perimeter", "Circle Circumference Formula"),
    ("circumference", "Circle Circumference Formula"),
    ("volume box", "Rectangular Prism Volume Formula"),
    ("volume ball", "Sphere Volume Formula"),
    ("derivative", "Derivative as the Limit of Difference Quotients"),
    ("definition derivative", "Derivative as the Limit of Difference Quotients"),
    ("fundamental theorem calculus", "Fundamental Theorem of Calculus, Evaluation Part"),
    ("calculus fundamental", "Fundamental Theorem of Calculus, Evaluation Part"),
    ("leibniz", "Product Rule"),
    ("leibniz product", "Product Rule"),
    ("exponential growth", "Exponential Growth and Decay Law"),
    ("exponential decay", "Exponential Growth and Decay Law"),
    ("half life decay", "First-Order Half-Life"),
    ("half life", "First-Order Half-Life"),
    ("molarity", "Molar Concentration"),
    ("concentration", "Molar Concentration"),
    ("ph", "Definition of pH"),
    ("compound interest", "Discrete Compound Interest"),
    ("simple interest", "Simple Interest Accumulation"),
    ("present value", "Continuous-Time Present Value"),
    ("gdp", "GDP Expenditure Identity"),
    ("capm", "CAPM Expected Return"),
    ("capital asset pricing model", "CAPM Expected Return"),
    ("price elasticity", "Price Elasticity of Demand"),
    ("elasticity", "Price Elasticity of Demand"),
    ("quantity theory money", "Equation of Exchange"),
    ("fisher", "Fisher Equation"),
    ("z score", "Z-Standardization Transformation"),
    ("standard score", "Z-Standardization Transformation"),
    ("central limit", "Lindeberg-Levy Central Limit Theorem"),
    ("clt", "Lindeberg-Levy Central Limit Theorem"),
    ("linear regression", "Simple Linear Regression Stochastic Specification"),
    ("simple linear regression", "Simple Linear Regression Stochastic Specification"),
    ("total probability", "Law of Total Probability"),
    ("kl divergence", "Kullback-Leibler Divergence"),
    ("relative entropy", "Kullback-Leibler Divergence"),
    ("information entropy", "Shannon Entropy"),
    ("newton method", "Newton-Raphson Iteration Step"),
    ("newton raphson", "Newton-Raphson Iteration Step"),
    ("newton raphson method", "Newton-Raphson Iteration Step"),
    ("euler method", "Explicit Euler Method Step"),
    ("bisection", "Bisection Interval Halving"),
    ("bisection method", "Bisection Interval Halving"),
    ("trapezoid", "Trapezoid Area Formula"),
    ("trapezium area", "Trapezoid Area Formula"),
    ("gradient descent", "Gradient Descent Step"),
    ("softmax", "Boltzmann Policy"),
    ("softmax function", "Boltzmann Policy"),
    ("tangent", "Definition of Tangent"),
    ("tan", "Definition of Tangent"),
    ("handshake", "Handshake Lemma"),
    ("handshaking", "Handshake Lemma"),
    ("handshaking lemma", "Handshake Lemma"),
    ("cayley", "Cayley's Formula for Labelled Trees"),
    ("euler polyhedra", "Euler's Polyhedron Formula"),
    ("euler characteristic", "Euler Characteristic of a Closed Orientable Surface"),
    ("godel incompleteness", "Goedel's Second Incompleteness Theorem"),
    ("godel second incompleteness", "Goedel's Second Incompleteness Theorem"),
    ("incompleteness", "Goedel's Second Incompleteness Theorem"),
    ("contrapositive", "Contraposition"),
    ("proof contradiction", "Reductio ad Absurdum"),
    ("contradiction proof", "Reductio ad Absurdum"),
    ("excluded middle", "Complement Laws"),
    ("explosion", "Ex Falso Quodlibet"),
    ("rank nullity", "Rank-Nullity for the Boundary Homomorphism"),
    ("gcd euclidean", "Euclidean GCD, Iterative"),
    ("euclidean", "Euclidean GCD, Iterative"),
    ("euclidean algorithm", "Euclidean GCD, Iterative"),
    ("euclid algorithm", "Euclidean GCD, Iterative"),
    ("factorial", "Factorial, Iterative"),
    ("beer", "Beer-Lambert Law"),
    ("sine sum", "Sine of an Angle Sum"),
    ("binary exponentiation", "Binary Exponentiation, Iterative"),
    ("exponentiation squaring", "Binary Exponentiation, Iterative"),
    ("probability normalization", "Probability Normalization"),
];

/// Words that say what sort of thing it is, not which.
pub(crate) const SORT: &[&str] = &["formula", "equation", "law", "rule", "theorem", "the", "of", "a", "an", "for", "s", "definition", "identity", "principle", "concept", "statement", "in", "to", "on", "with", "from", "physics", "chemistry", "maths", "math", "mathematics", "statistics", "economics", "called", "exactly", "famous", "stuff", "thing", "using", "find", "calculate", "value", "idea", "term", "meaning", "is", "and"];

pub(crate) fn stem(w: &str) -> String {
    let w = w.trim_end_matches("'s").trim_end_matches('\'').replace('ö', "o");
    let w = match w.as_str() {
        "godel" | "goedel" | "godels" => "godel",
        "trapezium" => "trapezoid",
        "ball" => "sphere",
        "2nd" => "second",
        "pythagorean" | "pythagoras" | "pythagorus" | "pythagorous" => "pythagorean",
        w => w,
    };
    if w.len() > 3 && w.ends_with('s') && !w.ends_with("ss") && !w.ends_with("us") && !w.ends_with("is") && !w.ends_with("es") { w[..w.len() - 1].into() } else if w.len() > 4 && w.ends_with("es") && !matches!(w, "bayes") { w[..w.len() - 1].into() } else { w.into() }
}

fn key(name: &str) -> BTreeSet<String> {
    name.to_lowercase()
        .split(|c: char| !c.is_alphanumeric() && c != '\'')
        .filter(|w| !w.is_empty())
        .map(stem)
        .filter(|w| !SORT.contains(&w.as_str()))
        .collect()
}

/// Words that name a part of many things. Alone they name nothing here.
const WEAK: &[&str] = &["total", "simple", "average", "power", "second", "first", "sum", "product", "state", "general", "rate", "one", "degree", "step", "complete", "limit", "number", "edge", "part", "double", "square", "equal", "natural", "expected", "return", "large", "form", "exchange", "chain", "demand", "money", "population", "price", "region", "sample", "surface", "unit", "weight", "point", "relative", "mutual", "channel", "normal", "free", "interest", "consumption", "production", "function", "integrated", "point", "update", "growth", "decay"];

/// Subjects where a part of a name says too little: "what is the setup?"
const WHOLE: &[&str] = &["narrative", "morphology", "geospatial_topology", "temporal_logic", "programming", "machine_learning", "provability", "differential_topology", "algebraic_topology", "differential_geometry", "number_theory", "geometric_modeling"];

/// Words that only ask, and the names of subjects.
pub(crate) const ASKING: &[&str] = &[
    "what", "how", "why", "when", "which", "who", "is", "are", "was", "were", "be", "do", "does", "did", "can", "could", "would", "should", "will", "shall", "may", "i", "you", "we", "me", "us", "one", "he", "they", "people", "someone", "somebody", "there", "here", "it", "its", "this", "that", "so", "and", "or", "but", "if", "then", "by", "at", "as", "up", "out", "down", "into", "about", "over", "between",
    "please", "pls", "plz", "thanks", "thank", "thx", "ty", "hi", "hey", "hello", "ok", "okay", "um", "uh", "er", "hmm", "yo", "sorry", "wait", "quick", "quickly", "question", "again", "just", "now", "also", "actually", "really", "basically", "simply", "simple", "briefly", "exactly", "precisely", "maybe", "anyway", "btw", "lol", "haha", "like", "right", "well", "kindly", "ever", "even", "some", "any", "all", "more", "much", "bit", "little",
    "tell", "explain", "define", "defined", "describe", "describes", "give", "gimme", "show", "remind", "reminder", "teach", "state", "stated", "states", "say", "says", "said", "mean", "means", "meant", "meaning", "write", "written", "work", "works", "working", "find", "finding", "calculate", "calculated", "calculating", "calculation", "compute", "computed", "computing", "get", "got", "figure", "determine", "determined", "derive", "derived", "express", "expressed", "measure", "measured", "go", "goes", "look", "looks", "help", "know", "need", "want", "remember", "forgot", "forget", "forgotten", "understand", "recall", "wondering", "wonder", "curious", "confused", "learn", "learning", "studying", "study", "studied", "revising", "revise", "use", "used", "using", "apply", "applied", "stand", "stands", "call", "called", "named", "known", "hold", "holds", "involve", "involves",
    "physicists", "economists", "chemists", "mathematicians", "statisticians", "scientists", "teacher", "professor", "prof", "class", "lecture", "exam", "test", "tomorrow", "homework", "textbook", "book", "notes", "course", "school", "uni", "college", "lesson",
    "formulas", "formulae", "equations", "laws", "theorems", "rules", "expression", "symbol", "symbols", "notation", "version", "form", "words", "terms", "english", "layman", "laymans", "plain", "example", "detail", "details", "gist", "overview", "summary", "standard", "usual", "basic", "general", "proper", "correct", "actual", "full", "good", "old", "whole", "whats", "hows",
    "physic", "physics", "chemistry", "chem", "maths", "math", "stats", "statistics", "economics", "econ", "logic", "geometry", "trig", "trigonometry", "algebra", "calculus", "probability", "theory", "radioactivity", "radioactive", "propositional", "set", "sets", "graph", "graphs",
];

/// The entry that a question names, whatever it is asked with: "ohms law
/// formula pls". Nothing else may be left over.
fn named(words: &[Word]) -> Option<Vec<&'static Entry>> {
    if words.len() > 20 {
        return None;
    }
    let key = |w: &[&Word]| key(&w.iter().map(|w| w.key.as_str()).collect::<Vec<_>>().join(" "));
    let asks = words.iter().any(|w| ASKING.contains(&w.key.as_str()) && !matches!(w.key.as_str(), "i" | "is" | "it" | "and" | "the") || SORT.contains(&w.key.as_str()) && w.key.len() > 3);
    let typed = |k: &str| words.iter().any(|w| w.key.starts_with(k));
    let rule = ["rule", "law", "theorem", "formula", "equation"].iter().any(|k| typed(k));
    // First with the words that could belong to a name: "total probability".
    let all: Vec<&Word> = words.iter().filter(|w| w.key != ",").collect();
    let less: Vec<&Word> = all.iter().copied().filter(|w| !ASKING.contains(&w.key.as_str())).collect();
    for some in [&all, &less] {
        let want = key(some);
        // "May the force be with you" and "I lost my concentration".
        const EVERYDAY: &[&str] = &["force", "speed", "velocity", "gravity", "concentration", "distance", "density", "explosion", "elasticity", "tangent", "tan", "fisher", "beer", "distance", "contradiction", "explosion", "circumference", "absorption", "surprisal", "derivative", "factorial", "softmax", "handshake", "handshaking", "bisection", "quadratic", "voltage"];
        let worked = ["calculat", "comput", "defin", "deriv"].iter().any(|k| typed(k));
        if want.len() == 1 && !rule && !worked && want.iter().all(|w| EVERYDAY.contains(&w.as_str())) {
            continue;
        }
        if want.is_empty() || want.iter().all(|w| WEAK.contains(&w.as_str())) && !rule {
            continue;
        }
        if let Some((_, title)) = NAMES.iter().find(|(n, _)| self::key(n) == want) {
            return asks.then(|| ENTRIES.iter().filter(|e| e.title == *title).collect());
        }
        // A name may itself hold such a word: "the law of cosines" does not,
        // "average speed" does.
        let found: Vec<_> = ENTRIES
            .iter()
            .filter(|e| !WHOLE.contains(&e.subject) || rule || want.len() > 1)
            .filter(|e| e.key == want || e.key.iter().filter(|w| !ASKING.contains(&w.as_str())).eq(want.iter()) && e.key.iter().all(|k| words.iter().any(|w| stem(&w.key) == *k)))
            .collect();
        if !found.is_empty() {
            return (asks || want.len() > 1).then(|| one_each(found));
        }
    }
    None
}

pub(crate) fn hear(raw: &str, amounts: bool) -> Option<(bool, String)> {
    // "Who is Einstein?" asks for a person, and "what is the same as Ohm's
    // law?" for others like it.
    if sentences(raw).iter().any(|(w, _)| w.first().is_some_and(|w| w.key.starts_with("who")) || alike(w, "").is_some()) {
        return None;
    }
    asked(raw, amounts).or_else(|| {
        let said = sentences(&raw.replace(['-', '–'], " "));
        // Somebody's own things, and sums, are not subjects.
        let own = |w: &Word| matches!(w.key.as_str(), "my" | "your" | "his" | "her" | "their" | "our") || w.key.chars().any(|c| c.is_ascii_digit()) && w.key != "2";
        if raw.chars().count() > 250 || said.iter().flat_map(|(w, _)| w).any(own) {
            return None;
        }
        let words: Vec<Word> = said.into_iter().flat_map(|(w, _)| w).collect();
        // "How do voltage, current and resistance relate?"
        if words.iter().any(|w| w.key.starts_with("relat") || w.key.starts_with("connect") || w.key == "link" || w.key == "linked") {
            let quantities: Vec<&str> = words.iter().map(|w| w.key.as_str()).filter(|k| !matches!(*k, "," | "relate" | "related" | "relates" | "relation" | "relationship" | "relationships" | "connected" | "connection" | "link" | "linked" | "together" | "other" | "each") && !ASKING.contains(k) && !SORT.contains(k)).collect();
            let id = crate::scaling::law_of(&quantities)?;
            return ENTRIES.iter().find(|e| e.id == id).map(|e| (true, e.say()));
        }
        let found = named(&words)?;
        let formal = words.iter().any(|w| matches!(stem(&w.key).as_str(), "law" | "theorem" | "formula" | "equation" | "rule" | "identity" | "define" | "defined" | "explain"));
        (!amounts || formal).then(|| choice(&found))
    })
}

/// What a form lets you carry from one subject to the next.
const COROLLARIES: &[(&str, &str)] = &[
    ("?0 = *(?1, ?2)", "So in each of them, doubling one factor doubles the result, and dividing the result by one factor gives the other."),
    ("?0 = *(?1, inv(?2))", "So in each of them, doubling what is on top doubles the result, and doubling what is below halves it."),
    ("?0 = *(?1, ^(?2, 2))", "So in each of them, doubling the squared part makes the result four times as large."),
    ("?0 = *(?1, EXP⟨*(?2, ?3)⟩)", "So in each of them, equal steps multiply the amount by the same factor, and there is one doubling time."),
    ("?0 = *(?1, EXP⟨neg(*(?2, ?3))⟩)", "So in each of them, equal steps shrink the amount by the same factor, and there is a half-life."),
    ("?0 = +(?1, *(?2, ?3))", "So each of them is a straight line: a starting value, and a steady change for each step."),
    ("?0 = *(+(?1, neg(?2)), inv(?3))", "So each of them says how far something is from the middle, counted in usual distances."),
    ("+(^(?0, 2), ^(?1, 2)) = ^(?2, 2)", "So each of them finds a length from two steps at right angles."),
];

/// Entries of the same form in other subjects (the matcher's own findings).
/// `last` is the last reply, for "the same as this".
pub(crate) fn alike(words: &[Word], last: &str) -> Option<String> {
    let f = any(
        &[
            "what|which|are ?there ?any ?other ?else equations|equation|laws|law|formulas|formula|theorems|rules ?in ?other ?fields ?subjects ?disciplines is|are|look|looks|have|has|share|shares|work|works ?the ?a same|similar|alike|like|equivalent|analogous ?form ?shape ?structure ?pattern ?as ?to ?like *",
            "what|which ?other ?else ?equations ?laws ?formulas ?things has|have|shares|share ?the ?a same|similar form|shape|structure|pattern|math|maths ?as|like|to *",
            "what ?else ?in ?other ?fields is|looks|works ?the ?a same|similar|analogous|equivalent|like ?form ?shape ?structure ?as|to|like *",
            "where else does|do * show|turn|appear|come ?up ?in ?other ?fields ?subjects ?disciplines",
            "what|which equations|laws|formulas ?else are ?there like *",
            "?show|find|give|tell|list ?me ?some ?the ?other twins|analogues|analogies|counterparts|parallels ?in ?other ?fields of|to|for|with *",
            "compare * to|with|across ?the other subjects|fields|disciplines|equations|laws",
        ],
        words,
    )?;
    let topic = bare(&f[0], &["the", "a", "an"], &["in", "other", "fields", "subjects", "disciplines", "one", "equation", "formula", "?"]);
    let this = topic.is_empty() || topic.len() <= 2 && topic.iter().all(|w| matches!(w.key.as_str(), "this" | "that" | "it" | "these" | "one" | "last" | "law"));
    let found = if this {
        ENTRIES.iter().filter(|e| last.contains(&format!("{}:", e.title)) || last.contains(&format!("{} (", e.title))).take(1).collect()
    } else {
        let text = topic.iter().map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
        find(&text, false).unwrap_or_default()
    };
    let Some(one) = found.first() else {
        return this.then(|| "Which equation do you mean? Name one, such as Ohm's law, and I'll look for the same form in other subjects.".to_owned());
    };
    let groups: Vec<(&str, &str, Vec<&str>)> = include_str!(concat!(env!("OUT_DIR"), "/twins.tsv")).lines().filter_map(|l| {
        let mut c = l.split('\t');
        Some((c.next()?, c.next()?, c.next()?.split('|').collect()))
    }).filter(|g: &(_, _, Vec<&str>)| g.2.contains(&one.id)).collect();
    let show = |e: &Entry| format!("{} ({}), {}", e.title, e.subject.replace('_', " "), e.formula);
    let mut told: Vec<&str> = vec![one.id];
    let mut parts = vec![];
    for (level, _, ids) in &groups {
        let more: Vec<&Entry> = ENTRIES.iter().filter(|e| ids.contains(&e.id) && !told.contains(&e.id)).collect();
        if more.is_empty() {
            continue;
        }
        told.extend(more.iter().map(|e| e.id));
        let how = match *level {
            "same" => "has exactly the same form as",
            "sign" => "differs only by a sign from",
            _ => "has the same outline, with other roles for the letters, as",
        };
        let list = more.iter().take(5).map(|e| show(e)).collect::<Vec<_>>().join("; ");
        parts.push(format!("{} {how} {list}.", if parts.is_empty() { show(one) + "," } else { "It".into() }));
    }
    if parts.is_empty() {
        return Some(format!("I know none. {} has a form that nothing else in my library shares.", show(one)));
    }
    let more = groups.iter().find_map(|g| COROLLARIES.iter().find(|c| c.0 == g.1)).map_or_else(String::new, |c| format!(" {}", c.1));
    Some(format!("{}{more}", parts.join(" ")))
}

/// The entry nearest in meaning, how near, and its title (ADR 0252).
pub(crate) fn nearest(point: &[f32]) -> Option<(f32, String, String)> {
    static PLACES: OnceLock<Option<Examples<usize>>> = OnceLock::new();
    let places = PLACES.get_or_init(|| {
        let asked = include_str!("asks.tsv").lines().filter(|l| !l.starts_with('#')).filter_map(|l| l.split_once('|'));
        let asked = asked.map(|(t, how)| (how.to_owned(), ENTRIES.iter().position(|e| e.title == t).unwrap_or(usize::MAX)));
        let all: Vec<(String, usize)> = ENTRIES.iter().enumerate().filter(|(_, e)| !WHOLE.contains(&e.subject)).flat_map(|(i, e)| [(e.title.clone(), i), (e.meaning.to_owned(), i)]).chain(asked).collect();
        Examples::new(&all)
    });
    let &(near, i) = places.as_ref()?.rank(point).first()?;
    let _ = ENTRIES.get(i)?;
    Some((near, ENTRIES[i].say(), ENTRIES[i].title.clone()))
}

/// A word as the library spells it: a short form, or one letter out.
pub(crate) fn spelled(word: &str) -> Option<&'static str> {
    let word = word.trim_end_matches("'s");
    static WORDS: LazyLock<BTreeSet<String>> = LazyLock::new(|| ENTRIES.iter().flat_map(|e| e.title.to_lowercase().split(|c: char| !c.is_alphabetic()).map(str::to_owned).collect::<Vec<_>>()).chain(["equation", "formula", "theorem", "inequality", "principle", "energy", "constant", "probability"].map(str::to_owned)).filter(|w| w.len() > 4).collect());
    match word {
        "eqn" | "eq" | "equn" => return Some("equation"),
        "thm" => return Some("theorem"),
        "ineq" => return Some("inequality"),
        "prob" => return Some("probability"),
        "temp" => return Some("temperature"),
        _ => {}
    }
    if word.len() < 5 || WORDS.contains(word) || WORDS.contains(word.trim_end_matches('s')) {
        return None;
    }
    WORDS.iter().find(|w| one_off(word, w)).map(String::as_str)
}

/// One letter added, lost, changed, or two changed round.
fn one_off(a: &str, b: &str) -> bool {
    let (a, b): (Vec<char>, Vec<char>) = (a.chars().collect(), b.chars().collect());
    if a.len().abs_diff(b.len()) > 1 {
        return false;
    }
    let from = a.iter().zip(&b).take_while(|(x, y)| x == y).count();
    let (a, b) = (&a[from..], &b[from..]);
    match a.len().cmp(&b.len()) {
        std::cmp::Ordering::Less => *a == b[1..],
        std::cmp::Ordering::Greater => a[1..] == *b,
        std::cmp::Ordering::Equal => a.is_empty() || a[1..] == b[1..] || a.len() > 1 && a[0] == b[1] && a[1] == b[0] && a[2..] == b[2..],
    }
}

pub(crate) const OFFER: &str = "I have more than one entry on that: ";

pub(crate) fn by_id(id: &str) -> Option<&'static Entry> {
    ENTRIES.iter().find(|e| e.id == id)
}

pub(crate) fn by_title(title: &str) -> Option<&'static Entry> {
    ENTRIES.iter().find(|e| e.title == title)
}

/// The entry shown in a reply: it ends with its address.
pub(crate) fn shown(text: &str) -> Option<&'static Entry> {
    text.split('[').skip(1).filter_map(|s| s.split(']').next()).find_map(by_id)
}

/// The one entry of this name.
pub(crate) fn only(name: &str) -> Option<&'static Entry> {
    match find(name, name.split(' ').any(|w| matches!(w, "law" | "laws" | "rule" | "theorem")))?[..] {
        [one] => Some(one),
        _ => None,
    }
}

pub(crate) fn choice(found: &[&Entry]) -> (bool, String) {
    match found {
        [one] => (true, one.say()),
        _ => {
            let names: Vec<_> = found.iter().map(|e| e.title.as_str()).collect();
            (false, format!("{OFFER}{}. Which one?", names.join("; ")))
        }
    }
}

fn asked(raw: &str, amounts: bool) -> Option<(bool, String)> {
    if raw.chars().count() > 250 {
        return None;
    }
    let said = sentences(&raw.replace(['-', '–'], " "));
    let idle = |w: &[Word]| bare(w, &["hi", "hey", "hello", "ok", "okay", "thanks", "thank", "you", "please", "cool", "great", "nice", "quick", "question", "there", "so", "one", "more", "i", "am", "studying", "got", "it"], &[]).is_empty();
    let mut real = said.iter().filter(|(w, _)| !idle(w)).map(|(w, _)| w.as_slice());
    let (one, None) = (real.next()?, real.next()) else { return None };
    let one = bare(
        one,
        &["hi", "hey", "hello", "ok", "okay", "so", "and", "please", "can", "could", "would", "you", "me", "just", "um", "hmm", "quick", "question", "also", "now", "again", "then", "sorry", "wait", "do", "know", "i", "need", "want", "to", "forgot", "remember", "quickly", "briefly", "help", "with", "thanks", "cool", "great", "nice", "yo", "forget", "always", "cannot", "the", "say", "there", "actually"],
        &["please", "again", "thanks", "thank", "you", "pls", "plz", "anyway", "exactly", "me", "to", "for", "btw", "then", "mean", "means", "work", "works", "state", "say", "states", "says", "look", "like", "go", "?", "in", "simple", "terms", "words", "briefly", "quickly", "about", "is", "called", "help", "i", "forgot"],
    );
    if let Some(f) = any(&["how are|is|do|does * and|to|with * related|connected|linked|relate|connect|depend", "how do|does|is|are * relate|relates|related|connected|linked|depend to|on *", "relationship|relation|connection|link between|of * and *", "what is ?the relationship|relation|connection|link between * and *", "how * relates to *"], one) {
        return related(f[0], f[1]);
    }
    const THING: &str = "?the ?basic ?general ?right formula|equation|definition|meaning|statement|expression|rule|law|idea|concept|theorem";
    let asks: Vec<String> = [
        "what ?exactly is|are|was ?meant ?by THING ?for|of|behind ?finding ?calculating ?computing *",
        "what THING ?do|should|can|would ?i|you|we ?use|need ?for|to|gives ?find|get|calculate|compute|work ?out ?finding ?calculating *",
        "THING ?for|of|behind ?finding ?calculating ?computing *",
        "tell|give|remind|teach|show|write|explain|state|define|describe ?me|us ?down|of|about|what|how ?to THING ?for|of|is *",
        "how ?do|does|can|would|should ?i|you|we|one|people ?to calculate|find|compute|get|work|figure|determine|express|measure|define|write ?out ?up ?down *",
        "which|what formula|equation|law|theorem gives|describes|relates|says|covers *",
    ]
    .iter()
    .map(|p| p.replace("THING", THING))
    .collect();
    let plain = ["what ?else ?do|can you know|tell|say ?me about *", "what ?exactly is|are|was|does *", "define|explain|describe|state|recall *", "tell|teach|remind ?me ?about|of *", "how does|do *", "give|show ?me *", "who|what about *", "explain ?to ?me ?what|how *", "what * is|says|states"];
    let (topic, formal) = match any(&asks.iter().map(String::as_str).collect::<Vec<_>>(), one) {
        Some(f) => (f[0], true),
        None => (any(&plain, one)?[0], false),
    };
    // "My average speed" and "the rectangle 3 by 4" are about somebody's own.
    if topic.iter().any(|w| matches!(w.key.as_str(), "my" | "your" | "his" | "her" | "their" | "our" | "this" | "that" | "it" | "these" | "those") || w.key.chars().all(|c| c.is_ascii_digit()) && w.key != "2") {
        return None;
    }
    // "What is the average speed?" after a trip was told asks about the trip.
    if amounts && !formal && !topic.iter().any(|w| matches!(w.key.as_str(), "law" | "theorem" | "formula" | "equation" | "rule" | "identity")) {
        return None;
    }
    let text = topic.iter().map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
    let ruled = one.iter().any(|w| matches!(w.key.as_str(), "law" | "laws" | "rule" | "rules" | "theorem"));
    let found = find(&text, ruled)?;
    Some(choice(&found))
}

fn find(topic: &str, ruled: bool) -> Option<Vec<&'static Entry>> {
    let want = key(topic);
    if want.is_empty() {
        return None;
    }
    let weak = want.iter().all(|w| WEAK.contains(&w.as_str()));
    // "The product rule" is one. "The product" is somebody's own.
    if weak && !topic.split(' ').any(|w| matches!(w, "rule" | "law" | "theorem" | "formula" | "equation")) {
        return None;
    }
    let titled = |t: &str| ENTRIES.iter().filter(|e| e.title == t).collect::<Vec<_>>();
    if let Some((_, title)) = NAMES.iter().find(|(n, _)| key(n) == want) {
        return Some(titled(title)).filter(|v| !v.is_empty());
    }
    let exact: Vec<_> = ENTRIES.iter().filter(|e| e.key == want).collect();
    if !exact.is_empty() {
        return Some(one_each(exact));
    }
    // "The law of cosines" is not "Cosine is Even".
    if ruled {
        return None;
    }
    // "Entropy" is part of some names. One word more than that is too little.
    let part: Vec<_> = ENTRIES
        .iter()
        .filter(|e| !weak && !WHOLE.contains(&e.subject) && want.is_subset(&e.key) && (e.key.len() <= want.len() + 1 || want.len() > 1 && e.key.len() <= want.len() + 2))
        .collect();
    (!part.is_empty() && part.len() <= 6).then(|| one_each(part))
}

/// Logic and sets share names. Programs come twice.
fn one_each(v: Vec<&'static Entry>) -> Vec<&'static Entry> {
    let mut out: Vec<&Entry> = vec![];
    for e in v {
        if !out.iter().any(|o| o.title == e.title) {
            out.push(e);
        }
    }
    out
}

impl Entry {
    pub(crate) fn wider(&self) -> Vec<&'static Entry> {
        self.wider.iter().filter_map(|i| by_id(i)).collect()
    }

    pub(crate) fn narrower(&self) -> Vec<&'static Entry> {
        self.narrower.iter().filter_map(|i| by_id(i)).collect()
    }

    pub(crate) fn conditions(&self) -> &str {
        self.conditions.trim_end_matches('.')
    }

    pub(crate) fn brief(&self) -> String {
        if self.formula.is_empty() { self.title.clone() } else { format!("{}, {}", self.title, self.formula) }
    }

    pub(crate) fn say(&self) -> String {
        let mut out = format!("{}: {}.", self.title, self.meaning.trim_end_matches('.'));
        if !self.formula.is_empty() {
            out.push_str(&format!(" As a formula: {}", self.formula));
            let parts: Vec<String> = self
                .symbols
                .iter()
                .filter(|(s, d)| !d.is_empty() && self.formula.contains(s) && s.chars().any(char::is_alphabetic))
                .map(|(s, d)| {
                    let d = d.trim_end_matches('.');
                    let d = match d.chars().nth(1) {
                        Some(c) if c.is_lowercase() => d[..d.chars().next().map_or(0, char::len_utf8)].to_lowercase() + &d[d.chars().next().map_or(0, char::len_utf8)..],
                        _ => d.to_owned(),
                    };
                    format!("{s} is {d}")
                })
                .take(6)
                .collect();
            if !parts.is_empty() {
                out.push_str(&format!(", where {}", parts.join("; ")));
            }
            out.push('.');
        }
        if !self.conditions.is_empty() {
            out.push_str(&format!(" It assumes: {}.", self.conditions.trim_end_matches('.')));
        }
        out.push_str(&format!(" [{}]", self.id));
        out
    }
}

fn related(a: &[Word], b: &[Word]) -> Option<(bool, String)> {
    let name = |w: &[Word]| bare(w, &["the", "an", "a"], &[]).iter().map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
    let (a, b) = (name(a), name(b));
    let laws = crate::scaling::relating(&a, &b);
    (!laws.is_empty()).then(|| (true, laws.join(" ")))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_slip_of_the_keys_is_read() {
        for (said, meant) in [("kinetc", "kinetic"), ("eqation", "equation"), ("theroem", "theorem"), ("eqn", "equation")] {
            assert_eq!(super::spelled(said), Some(meant));
        }
        assert_eq!(super::spelled("energy"), None);
    }

    #[test]
    fn other_names_stand_for_entries_that_exist() {
        for (name, title) in NAMES {
            assert!(ENTRIES.iter().any(|e| e.title == *title), "{name}: {title}");
        }
        assert!(ENTRIES.len() > 200);
        for (title, how) in include_str!("asks.tsv").lines().filter(|l| !l.starts_with('#')).filter_map(|l| l.split_once('|')) {
            assert!(title == "-" || ENTRIES.iter().any(|e| e.title == title), "{how}: {title}");
        }
    }

    #[test]
    fn it_answers_about_what_it_holds() {
        for (ask, want) in [
            ("What is density?", "Mass Density"),
            ("what's the formula for the area of a circle", "Circle Area Formula"),
            ("how do i calculate kinetic energy?", "Kinetic Energy"),
            ("Explain Bayes' theorem", "Bayes Rule"),
            ("State the Pythagorean theorem.", "Pythagorean Theorem"),
            ("whats newtons second law", "Newton's Second Law"),
            ("can you remind me of ohm's law please", "Ohm's Law"),
            ("How do you work out the volume of a sphere?", "Sphere Volume Formula"),
            ("what does the chain rule say?", "Chain Rule"),
            ("How are mass and density related?", "density"),
            ("how do voltage current and resistance relate", "Ohm's Law"),
            ("what is entropy in information theory", "Shannon Entropy"),
            ("ohms law formula pls", "Ohm's Law"),
            ("ideal gas law?", "Ideal Gas Law"),
            ("newtons second law, the formula", "Newton's Second Law"),
            ("in logic what is modus ponens", "Modus Ponens"),
            ("What do De Morgan's laws state?", "De Morgan's Laws"),
            ("area of a circle formula?", "Circle Area Formula"),
            ("how is pH defined", "pH"),
            ("pythagoras again, how does it go", "Pythagorean Theorem"),
            ("how do economists calculate price elasticity of demand", "Price Elasticity of Demand"),
            ("what is entropy", "more than one"),
        ] {
            let said = hear(ask, false).map(|x| x.1).unwrap_or_default();
            assert!(said.contains(want), "{ask}: {said}");
        }
        for ask in ["What is my average speed?", "What is love?", "What is the plan for tomorrow?", "What is photosynthesis?", "What's the total?", "What is the setup?", "I love ohms law", "May the force be with you", "the law is an ass", "what is the rule here?", "how do I get more power", "is there any interest", "that was a good product", "I need to work on speed at school", "How dense are you?", "What is the average?", "How do I find my keys?", "What is the area of a rectangle 3 by 4?"] {
            assert_eq!(hear(ask, false), None, "{ask}");
        }
        assert_eq!(hear("What is the average speed?", true), None);
    }
}
