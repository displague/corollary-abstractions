//! "What is density?" and "How are speed and density related?", from the
//! authored entries in `data/` (ADR 0251). It names the entry, and it never
//! guesses at a subject that it does not hold.
use crate::phrase::{Word, any, bare, sentences};
use std::{collections::BTreeSet, sync::LazyLock};

struct Entry {
    subject: &'static str,
    id: &'static str,
    /// Without what is in brackets.
    title: String,
    meaning: &'static str,
    formula: &'static str,
    conditions: &'static str,
    symbols: Vec<(&'static str, &'static str)>,
    /// The words that name it.
    key: BTreeSet<String>,
}

static ENTRIES: LazyLock<Vec<Entry>> = LazyLock::new(|| {
    include_str!(concat!(env!("OUT_DIR"), "/library.tsv"))
        .lines()
        .filter_map(|l| {
            let f: Vec<_> = l.split('\t').collect();
            let [subject, id, title, meaning, formula, conditions, symbols] = f[..] else { return None };
            let symbols = symbols.split("||").filter_map(|s| s.split_once('|')).collect();
            let title = plain(title);
            Some(Entry { subject, id, key: key(&title), title, meaning, formula, conditions, symbols })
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
const SORT: &[&str] = &["formula", "equation", "law", "rule", "theorem", "the", "of", "a", "an", "for", "s", "definition", "identity", "principle", "concept", "statement", "in", "to", "on", "with", "from", "physics", "chemistry", "maths", "math", "mathematics", "statistics", "economics", "called", "exactly", "famous", "stuff", "thing", "using", "find", "calculate", "value", "idea", "term", "meaning", "is", "and"];

fn stem(w: &str) -> String {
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

/// Subjects where a part of a name says too little: "what is the setup?"
const WHOLE: &[&str] = &["narrative", "morphology", "geospatial_topology", "temporal_logic", "programming", "machine_learning", "provability", "differential_topology", "algebraic_topology", "differential_geometry", "number_theory", "geometric_modeling"];

pub(crate) fn hear(raw: &str, amounts: bool) -> Option<(bool, String)> {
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
    let found = find(&text)?;
    Some(match found[..] {
        [one] => (true, one.say()),
        _ => {
            let names: Vec<_> = found.iter().map(|e| e.title.as_str()).collect();
            (false, format!("I have more than one entry on that: {}. Which one?", names.join("; ")))
        }
    })
}

fn find(topic: &str) -> Option<Vec<&'static Entry>> {
    let want = key(topic);
    if want.is_empty() {
        return None;
    }
    // Words that name a part of many things. Alone they name nothing here.
    const WEAK: &[&str] = &["total", "simple", "average", "power", "second", "first", "sum", "product", "state", "general", "rate", "one", "degree", "step", "complete", "limit", "number", "edge", "part", "double", "square", "equal", "natural", "expected", "return", "large", "form", "exchange", "chain", "demand", "money", "population", "price", "region", "sample", "surface", "unit", "weight", "point", "relative", "mutual", "channel", "normal", "free", "interest", "consumption", "production", "function", "integrated", "point", "update", "growth", "decay"];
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
    fn say(&self) -> String {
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
    fn other_names_stand_for_entries_that_exist() {
        for (name, title) in NAMES {
            assert!(ENTRIES.iter().any(|e| e.title == *title), "{name}: {title}");
        }
        assert!(ENTRIES.len() > 200);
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
            ("what is entropy", "more than one"),
        ] {
            let said = hear(ask, false).map(|x| x.1).unwrap_or_default();
            assert!(said.contains(want), "{ask}: {said}");
        }
        for ask in ["What is my average speed?", "What is love?", "What is the plan for tomorrow?", "What is photosynthesis?", "What's the total?", "What is the setup?", "How do I find my keys?", "What is the area of a rectangle 3 by 4?"] {
            assert_eq!(hear(ask, false), None, "{ask}");
        }
        assert_eq!(hear("What is the average speed?", true), None);
    }
}
