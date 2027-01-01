//! "If mass doubles and volume triples, what happens to density?"
//!
//! The laws come from the formula corpus (`laws.tsv`, exported and checked by
//! `scripts/export_laws.py`). A change is used only if it is exact and belongs
//! to one quantity. The formula, not word order, decides which quantity is
//! the input and which is the result. Whatever is left over is a refusal.
use crate::{language::Resources, predicates::Predicates, relation_inputs::Span};
use std::collections::{BTreeMap, BTreeSet};
use std::sync::LazyLock;

type Lexical<'a> = (&'a Resources, &'a Predicates);

struct Law {
    output: &'static str,
    powers: BTreeMap<&'static str, i32>,
    formula: &'static str,
    id: &'static str,
    conditions: &'static str,
}

impl Law {
    /// Another law of the list, turned round.
    fn solved(&self) -> bool {
        SOLVED.iter().any(|s| s.2 == self.formula)
    }
}

struct Library {
    laws: Vec<Law>,
    /// Every name of a quantity, as words.
    names: BTreeMap<Vec<&'static str>, &'static str>,
}

static LIBRARY: LazyLock<Library> = LazyLock::new(|| {
    let mut laws = vec![];
    let mut names = BTreeMap::new();
    for line in include_str!("laws.tsv").lines() {
        let f: Vec<_> = line.split('\t').collect();
        match f[..] {
            ["law", output, inputs, formula, id, conditions] => {
                let powers: BTreeMap<_, _> = inputs
                    .split(',')
                    .map(|p| {
                        let (name, power) = p.split_once(':').expect("checked export");
                        (name, power.parse().expect("checked export"))
                    })
                    .collect();
                for name in powers.keys().copied().chain([output]) {
                    names.insert(name.split(' ').collect(), name);
                }
                laws.push(Law {
                    output,
                    powers,
                    formula,
                    id,
                    conditions,
                });
            }
            // "Longer" is a length only where nothing else is named.
            ["name", name, _] if hint(name).is_some() => {}
            ["name", name, means] => {
                names.insert(name.split(' ').collect(), means);
            }
            _ => unreachable!("checked export"),
        }
    }
    names.insert(vec!["velocity"], "speed");
    // The same law, solved for what it is also asked for. Not every factor: a
    // speed does not settle a mass.
    for (id, wanted, formula) in SOLVED {
        let law = laws.iter().find(|l| l.id == *id).expect("a law of the export");
        let sign = law.powers[wanted];
        let powers = law.powers.iter().filter(|(q, _)| *q != wanted).map(|(q, p)| (*q, -p * sign)).chain([(law.output, sign)]).collect();
        laws.push(Law { output: wanted, powers, formula, id, conditions: law.conditions });
    }
    Library { laws, names }
});

const SOLVED: &[(&str, &str, &str)] = &[
    ("physics.circuits.ohms_law", "current", "I = V/R"),
    ("physics.mechanics.newton_second_law", "acceleration", "a = F/m"),
    ("physics.kinematics.average_speed", "distance", "d = v*t"),
    ("physics.kinematics.average_speed", "time", "t = d/v"),
];

/// An exact positive ratio in lowest terms.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct Ratio(pub(crate) u64, pub(crate) u64);

impl Ratio {
    pub(crate) fn new(n: u64, d: u64) -> Option<Self> {
        let (mut a, mut b) = (n, d);
        while b > 0 {
            (a, b) = (b, a % b);
        }
        (n > 0 && d > 0).then(|| Self(n / a, d / a))
    }
    pub(crate) fn times(self, o: Self) -> Option<Self> {
        let (a, b) = (Self::new(self.0, o.1)?, Self::new(o.0, self.1)?);
        Self::new(a.0.checked_mul(b.0)?, a.1.checked_mul(b.1)?)
    }
    fn power(self, p: i32) -> Option<Self> {
        let base = if p < 0 { Self(self.1, self.0) } else { self };
        (0..p.unsigned_abs()).try_fold(Self(1, 1), |r, _| r.times(base))
    }
    /// "20% more" and "a quarter less".
    pub(crate) fn shifted(self, up: bool) -> Option<Self> {
        let n = if up {
            self.1.checked_add(self.0)?
        } else {
            self.1.checked_sub(self.0)?
        };
        Self::new(n, self.1)
    }
}

impl std::fmt::Display for Ratio {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        if self.1 == 1 {
            write!(f, "{}", self.0)
        } else {
            write!(f, "{}/{}", self.0, self.1)
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Scaling {
    source: Span,
    law: usize,
    changes: BTreeMap<&'static str, Ratio>,
    /// What was said to stay as it is.
    fixed: BTreeSet<&'static str>,
    factor: Ratio,
}

/// What a message says of the quantities, before a law is chosen.
struct Said {
    changes: BTreeMap<&'static str, Ratio>,
    fixed: BTreeSet<&'static str>,
    idle: BTreeSet<&'static str>,
    vague: Vec<BTreeSet<&'static str>>,
    /// "What if it was tripled?" names nothing.
    unnamed: Option<Ratio>,
}

/// What a follow-up about another formula comes to.
pub(crate) enum Carried {
    Works(Scaling, String),
    Not(String),
}

/// What a stretch of words contributes.
#[derive(Clone, Copy, Debug, PartialEq)]
enum Item {
    Quantity(&'static str),
    /// Used only where no quantity is named: "25% wider".
    Hint(&'static str),
    /// An exact factor: "double", "twice", "3 times", "two thirds of".
    Factor(Ratio),
    /// "20%" or "a quarter", waiting for a direction.
    Part(Ratio),
    Up,
    Down,
    /// "Take up" and "write down" say nothing by themselves.
    Upward,
    Downward,
    /// "The same time": the next quantity, if any.
    Same,
    /// "Held steady": the previous quantity, if any.
    Fixed,
    /// "Without changing the mass": the next quantity.
    Hold,
    Both,
    /// "The charges": two inputs of one law.
    Pair,
    /// The clause asks something: "what", "does", "will".
    Ask,
    And,
    Break,
}

pub(crate) fn number(word: &str) -> Option<Ratio> {
    const SMALL: [&str; 10] = [
        "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    ];
    if let Some(i) = SMALL.iter().position(|w| *w == word) {
        return Ratio::new(i as u64 + 1, 1);
    }
    if word.len() > 9 {
        return None;
    }
    if let Some((n, d)) = word.split_once('/') {
        return Ratio::new(n.parse().ok()?, d.parse().ok()?);
    }
    let (whole, part) = word.split_once('.').unwrap_or((word, ""));
    if !word.starts_with(|c: char| c.is_ascii_digit()) {
        return None;
    }
    Ratio::new(
        format!("{whole}{part}").parse().ok()?,
        10u64.pow(part.len() as u32),
    )
}

pub(crate) fn denominator(word: &str) -> Option<u64> {
    Some(match word.strip_suffix('s').unwrap_or(word) {
        "half" => 2,
        "third" => 3,
        "quarter" | "fourth" => 4,
        "fifth" => 5,
        "sixth" => 6,
        "eighth" => 8,
        "tenth" => 10,
        _ => return None,
    })
}

fn factor_word(word: &str) -> Option<Ratio> {
    let whole = |n| Ratio::new(n, 1);
    if let Some(n) = word.strip_suffix("fold").and_then(number) {
        return Some(n);
    }
    match word {
        "double" | "doubles" | "doubled" | "doubling" | "twice" => whole(2),
        "triple" | "triples" | "tripled" | "tripling" | "thrice" => whole(3),
        "quadruple" | "quadruples" | "quadrupled" | "quadrupling" => whole(4),
        "halve" | "halves" | "halved" | "halving" => Ratio::new(1, 2),
        "quartered" | "quartering" => Ratio::new(1, 4),
        _ => None,
    }
}

/// Words that name a direction, by stem. "Longer" also hints at a length.
fn direction(word: &str) -> Option<Item> {
    const UP: &[&str] = &[
        "more", "increas", "rais", "rise", "rising", "rose", "grow", "grew", "gain", "higher",
        "larger", "bigger", "greater", "stronger", "extra", "add", "expand", "boost", "longer",
        "wider", "taller", "farther", "further", "faster", "heavier", "denser", "lengthen",
        "widen",
    ];
    const DOWN: &[&str] = &[
        "less", "decreas", "reduc", "drop", "shrink", "shrank", "shrunk", "fell", "fall", "lower",
        "smaller", "weaker", "fewer", "cut", "los", "lost", "shorter", "shorten", "narrower",
        "slower", "slow", "lighter", "shav", "trim",
    ];
    match word {
        "up" => return Some(Item::Upward),
        "down" => return Some(Item::Downward),
        _ => {}
    }
    let any = |list: &[&str]| list.iter().any(|s| word.starts_with(s));
    match (any(UP), any(DOWN)) {
        (true, false) => Some(Item::Up),
        (false, true) => Some(Item::Down),
        _ => None,
    }
}

fn pair(word: &str) -> Option<[&'static str; 2]> {
    match word {
        "masses" => Some(["first mass", "second mass"]),
        "charges" => Some(["first charge", "second charge"]),
        _ => None,
    }
}

fn hint(word: &str) -> Option<&'static str> {
    Some(match word {
        "wide" | "wider" | "narrower" => "width",
        "long" | "longer" | "shorter" => "length",
        "tall" | "taller" => "height",
        "far" | "farther" | "further" => "distance",
        "faster" | "slower" | "slows" | "slowed" => "speed",
        "heavy" | "heavier" | "lighter" => "mass",
        _ => return None,
    })
}

/// A retraction, an alternative, a doubt or a vague size. The changes that
/// apply are then not simply the ones that were stated.
fn unsettled(word: &str) -> bool {
    matches!(
        word,
        "or" | "either"
            | "neither"
            | "whether"
            | "unless"
            | "except"
            | "instead"
            | "rather"
            | "ignore"
            | "ignoring"
            | "disregard"
            | "scratch"
            | "forget"
            | "forgot"
            | "skip"
            | "undo"
            | "cancel"
            | "sorry"
            | "actually"
            | "oops"
            | "wait"
            | "correction"
            | "meant"
            | "only"
            | "former"
            | "latter"
            | "other"
            | "not"
            | "never"
            | "cannot"
            | "can't"
            | "don't"
            | "didn't"
            | "doesn't"
            | "isn't"
            | "won't"
            | "wasn't"
            | "couldn't"
            | "haven't"
            | "maybe"
            | "perhaps"
            | "might"
            | "may"
            | "probably"
            | "roughly"
            | "about"
            | "around"
            | "nearly"
            | "almost"
            | "approximately"
            | "few"
            | "bit"
            | "little"
            | "somewhat"
            | "slightly"
            | "several"
            | "unknown"
            | "unsure"
            | "says"
            | "said"
            | "suggested"
            | "decided"
            | "settled"
            | "disagree"
            | "depending"
            | "different"
            | "again"
            | "square"
            | "squared"
            | "root"
            | "each"
            | "per"
    )
}

fn shape(word: &str) -> Option<&'static str> {
    Some(match word.trim_end_matches("'s") {
        "circle" | "circular" => "circle",
        "sphere" | "spherical" => "sphere",
        "triangle" | "triangular" => "triangle",
        "rectangle" | "rectangular" => "rectangle",
        "cube" => "cube",
        _ => return None,
    })
}

pub(crate) fn words(text: &str) -> Vec<String> {
    let mut out: Vec<String> = vec![];
    let mut joined = false;
    let chars: Vec<char> = text.to_lowercase().replace('’', "'").chars().collect();
    for (i, &c) in chars.iter().enumerate() {
        let digit = |k: Option<usize>| {
            k.and_then(|k| chars.get(k))
                .is_some_and(char::is_ascii_digit)
        };
        let inner = matches!(c, '.' | '/') && digit(i.checked_sub(1)) && digit(Some(i + 1));
        let quote = c == '\''
            && i > 0
            && chars[i - 1].is_alphabetic()
            && chars.get(i + 1).is_some_and(|c| c.is_alphabetic());
        if c.is_alphanumeric() || inner || quote {
            // Keep "20" apart from "kg".
            let same = joined
                && out.last().and_then(|w| w.chars().last()).is_some_and(|p| {
                    p.is_ascii_digit() == c.is_ascii_digit() || inner || matches!(p, '.' | '/')
                });
            if same {
                out.last_mut().unwrap().push(c);
            } else {
                out.push(c.into());
            }
            joined = true;
        } else {
            joined = false;
            if !c.is_whitespace() && c != '-' {
                out.push(c.into());
            }
        }
    }
    out
}

fn items(ws: &[String], lexical: Option<Lexical>) -> Option<Vec<Item>> {
    let at = |i: usize| ws.get(i).map_or("", String::as_str);
    // "Current events" names no current and "base salary" no base. "Mass
    // stays" and "voltage change" are still about the quantity.
    let described = |i: usize| {
        let next = at(i + 1);
        !matches!(next, "factor" | "ratio")
            && number(next).or(factor_word(next)).is_none()
            && denominator(next).is_none()
            && direction(next).is_none()
            && lexical.is_some_and(|(r, _)| r.only_noun(next))
    };
    // "Sales volume" and "the mass of evidence" measure nothing physical.
    let figurative = |start: usize, end: usize| {
        let Some((r, lexicon)) = lexical else {
            return false;
        };
        let before = start.checked_sub(1).map(at).filter(|w| r.only_noun(w));
        let owner = (at(end) == "of").then(|| {
            let article = matches!(
                at(end + 1),
                "the" | "a" | "an" | "my" | "our" | "your" | "his" | "her" | "their" | "this"
            );
            at(end + 1 + usize::from(article))
        });
        before.into_iter().chain(owner).any(|w| {
            let w = w.trim_end_matches("'s");
            shape(w).is_none()
                && [Some(w), w.strip_suffix('s')]
                    .into_iter()
                    .flatten()
                    .any(|w| lexicon.immaterial(w))
        })
    };
    let shapes: BTreeSet<_> = ws.iter().filter_map(|w| shape(w)).collect();
    let longest = LIBRARY.names.keys().map(Vec::len).max()?;
    let mut out = vec![];
    let mut i = 0;
    'next: while i < ws.len() {
        // An amount comes first, since "half" and "times" are also words.
        let article = matches!(at(i), "a" | "one");
        let (amount, used, fraction) =
            if at(i) == "one" && at(i + 1) == "and" && at(i + 2) == "a" && at(i + 3) == "half" {
                (Ratio::new(3, 2), 4, false)
            } else if article && denominator(at(i + 1)).is_some() {
                (Ratio::new(1, denominator(at(i + 1))?), 2, true)
            } else if let (Some(n), Some(d)) = (number(at(i)), denominator(at(i + 1))) {
                (Ratio::new(n.0, n.1.checked_mul(d)?), 2, true)
            } else if at(i) == "half" {
                (Ratio::new(1, 2), 1, true)
            } else {
                (number(at(i)), 1, at(i).contains('/'))
            };
        if let Some(n) = amount {
            let after = at(i + used);
            let before = i.checked_sub(1).map_or("", at);
            // "Down to 40%" and "two thirds of" give what is left.
            let left = before == "to" || before == "just" && i > 1 && at(i - 2) == "to";
            if after == "times" {
                // "Three times more" is read both ways.
                if matches!(direction(at(i + used + 1)), Some(Item::Up | Item::Down)) {
                    return None;
                }
                out.push(Item::Factor(n));
                i += used + 1;
                continue;
            }
            if after == "%" || after == "percent" {
                let n = Ratio::new(n.0, n.1.checked_mul(100)?)?;
                let left = left || before != "by" && at(i + used + 1) == "of";
                out.push(if left { Item::Factor(n) } else { Item::Part(n) });
                i += used + 1;
                continue;
            }
            if fraction {
                let whole = left
                    || before != "by"
                        && matches!(after, "of" | "as" | "the" | "its" | "my" | "our");
                out.push(if whole {
                    Item::Factor(n)
                } else {
                    Item::Part(n)
                });
                i += used;
                continue;
            }
            // Any other number is a size we were not asked to scale. "Two
            // charges" is how the law itself is described.
            if !matches!(at(i), "one" | "two") {
                return None;
            }
        }
        // "No extra salt" leaves the salt alone. Any other "no" is a doubt.
        if at(i) == "no" && at(i + 1) != "change" {
            direction(at(i + 1))?;
            out.push(Item::Same);
            i += 2;
            continue;
        }
        // "Each other", "stronger or weaker" and "stays put".
        if at(i) == "each" && at(i + 1) == "other" {
            i += 2;
            continue;
        }
        if at(i) == "or"
            && i > 0
            && let (Some(a), Some(b)) = (direction(at(i - 1)), direction(at(i + 1)))
            && a != b
        {
            i += 1;
            continue;
        }
        if at(i).starts_with("stay") && at(i + 1) == "put" {
            out.push(Item::Fixed);
            i += 2;
            continue;
        }
        if at(i) == "no" && at(i + 1) == "change" || at(i) == "without" && at(i + 1) == "changing" {
            out.push(Item::Hold);
            i += 2;
            continue;
        }
        if let Some([a, b]) = pair(at(i)) {
            out.extend([Item::Pair, Item::Quantity(a), Item::Quantity(b)]);
            i += 1;
            continue;
        }
        if at(i) == "both" && (pair(at(i + 1)).is_some() || pair(at(i + 2)).is_some()) {
            i += 1;
            continue;
        }
        for n in (1..=longest.min(ws.len() - i)).rev() {
            let phrase: Vec<&str> = ws[i..i + n]
                .iter()
                .map(|w| w.trim_end_matches("'s"))
                .collect();
            // "The area" of the only shape in sight.
            let of_shape = (n <= 2).then(|| {
                let bare = phrase.join(" ");
                let bare = bare.strip_suffix('s').unwrap_or(&bare).to_owned();
                let full: Vec<_> = LIBRARY
                    .laws
                    .iter()
                    .map(|l| l.output)
                    .filter(|o| {
                        o.split_once(' ')
                            .is_some_and(|(s, rest)| shapes.contains(s) && rest == bare)
                    })
                    .collect();
                (full.len() == 1).then(|| full[0])
            });
            if let Some(name) = of_shape
                .flatten()
                .or_else(|| LIBRARY.names.get(&phrase[..]).copied())
                .filter(|_| !described(i + n - 1) && !figurative(i, i + n))
            {
                // "A third farther apart" also says which way.
                out.extend(direction(at(i)).filter(|_| n > 1));
                out.push(Item::Quantity(name));
                i += n;
                continue 'next;
            }
        }
        let word = at(i);
        if unsettled(word) {
            return None;
        }
        if let Some(r) = factor_word(word) {
            out.push(Item::Factor(r));
        } else if matches!(word, "same" | "identical") {
            out.push(Item::Same);
        } else if matches!(
            word,
            "fixed" | "constant" | "steady" | "unchanged" | "alone"
        ) {
            out.push(Item::Fixed);
        } else if matches!(word, "keep" | "keeping" | "kept" | "hold" | "holding") {
            out.push(Item::Hold);
        } else if matches!(
            word,
            "what"
                | "what's"
                | "how"
                | "how's"
                | "which"
                | "where"
                | "does"
                | "do"
                | "did"
                | "will"
                | "would"
                | "can"
                | "could"
                | "should"
                | "is"
                | "are"
                | "has"
        ) {
            out.push(Item::Ask);
        } else if word == "both" {
            out.push(Item::Both);
        } else if matches!(word, "and" | "while" | "but" | "plus") {
            out.push(Item::And);
        } else if matches!(word, "if" | "when" | "as" | "with" | "for")
            || word.chars().all(|c| !c.is_alphanumeric())
        {
            // "Twice as wide" stays together.
            if word != "as" || !matches!(out.last(), Some(Item::Factor(_))) {
                out.push(Item::Break);
            }
        } else {
            out.extend(direction(word));
            out.extend(hint(word).map(Item::Hint));
        }
        i += 1;
    }
    Some(out)
}

/// Clauses with at most one change each. "Both A and B" stays whole.
fn clauses(items: &[Item]) -> Vec<Vec<Item>> {
    let mut out = vec![vec![]];
    let mut whole = false;
    for item in items {
        match item {
            Item::Both => {
                whole = true;
                out.last_mut().unwrap().push(*item);
            }
            Item::And if whole => whole = false,
            Item::And | Item::Break => {
                out.push(vec![]);
                whole = false;
            }
            _ => out.last_mut().unwrap().push(*item),
        }
    }
    out.retain(|c| !c.is_empty());
    out.into_iter().flat_map(pairs).collect()
}

/// "Twice the distance in 50% more time" pairs each amount with the quantity
/// after it. "Distance doubles, time triples" pairs it with the one before.
fn pairs(clause: Vec<Item>) -> Vec<Vec<Item>> {
    let amount = |i: &Item| matches!(i, Item::Factor(_) | Item::Part(_));
    let quantity = |i: &Item| matches!(i, Item::Quantity(_));
    let count = clause.iter().filter(|i| amount(i)).count();
    let opens = clause.iter().position(|i| amount(i) || quantity(i));
    let Some(opens) = opens.filter(|_| count > 1 && !clause.contains(&Item::Both)) else {
        return vec![clause];
    };
    let first = amount(&clause[opens]);
    let mut out: Vec<Vec<Item>> = vec![vec![]];
    for item in clause {
        let part = out.last().unwrap();
        let starts = if first {
            amount(&item)
        } else {
            quantity(&item)
        };
        if starts && part.iter().any(amount) && part.iter().any(quantity) {
            out.push(vec![]);
        }
        out.last_mut().unwrap().push(item);
    }
    out
}

impl Scaling {
    pub(crate) fn resolve(turn: usize, raw: &str, lexical: Option<Lexical>) -> Option<Self> {
        // Many leave the mark out: "if mass doubles what happens to density".
        let ws = words(raw);
        if !raw.contains('?') && !ws.iter().any(|w| matches!(w.as_str(), "what" | "what's" | "whats" | "how" | "how's")) {
            return None;
        }
        let Said { changes, fixed, mut idle, vague, .. } = Self::said(&ws, lexical, false)?;
        if changes.is_empty() {
            return None;
        }
        idle.retain(|q| !changes.contains_key(q) && !fixed.contains(q));
        // Every quantity must be changed, fixed, or the one result.
        let result = idle.pop_first()?;
        if !idle.is_empty() {
            return None;
        }
        let law = LIBRARY.laws.iter().position(|l| {
            l.output == result
                && changes
                    .keys()
                    .chain(&fixed)
                    .all(|q| l.powers.contains_key(q))
        })?;
        // "A larger volume" is a change of unknown size.
        if vague.iter().any(|names| !names.contains(result)) {
            return None;
        }
        let source = Span {
            turn,
            start: 0,
            end: raw.chars().count(),
        };
        Self::work(source, law, changes, fixed)
    }

    fn work(source: Span, law: usize, changes: BTreeMap<&'static str, Ratio>, fixed: BTreeSet<&'static str>) -> Option<Self> {
        let factor = changes.iter().try_fold(Ratio(1, 1), |all, (q, r)| {
            all.times(r.power(*LIBRARY.laws[law].powers.get(q)?)?)
        })?;
        Some(Self { source, law, changes, fixed, factor })
    }

    /// Where the law is kept in the library.
    pub(crate) fn law_id(&self) -> &'static str {
        LIBRARY.laws[self.law].id
    }

    /// "Actually, make the volume a third." One part is said anew, and the rest
    /// stays. "Instead", of something that did not change, starts again.
    pub(crate) fn edited(&self, turn: usize, raw: &str, lexical: Option<Lexical>) -> Option<Self> {
        let all = words(raw);
        const TURN: &[&str] = &["actually", "instead", "sorry", "wait", "rather", "oops", "hmm", "ok", "okay", "just", "only", "correction", "make", "say", "suppose", "change", "if", "now", "about", "let's", "try", "meant", "no"];
        let all = match &all[..] { [a, b, rest @ ..] if a == "scratch" && b == "that" => rest.to_vec(), _ => all };
        let cue = all.iter().any(|w| TURN.contains(&w.as_str()) || w == "?") || all.len() <= 7;
        if !cue {
            return None;
        }
        let instead = all.iter().any(|w| matches!(w.as_str(), "instead" | "rather"));
        let plain: Vec<String> = all
            .into_iter()
            .enumerate()
            .filter(|(i, w)| !(matches!(w.as_str(), "actually" | "instead" | "sorry" | "wait" | "rather" | "oops" | "only" | "correction" | "about" | "meant" | "i") || *i == 0 && w == "no"))
            .map(|(_, w)| w)
            .collect();
        let Said { mut changes, mut fixed, idle, vague, unnamed } = Self::said(&plain, lexical, true)?;
        let law = &LIBRARY.laws[self.law];
        if let Some(r) = unnamed {
            // "It" can only be the one thing that changed.
            let (q, true) = (*self.changes.keys().next()?, self.changes.len() == 1 && changes.is_empty()) else { return None };
            changes.insert(q, r);
        }
        // "25% longer" is a length, or how long it took.
        if !law.powers.contains_key("length") && law.powers.contains_key("time") && let Some(r) = changes.remove("length") {
            changes.insert("time", r);
        }
        let known = |q: &&str| law.powers.contains_key(*q);
        if changes.is_empty() && fixed.is_empty() || !changes.keys().all(|q| known(q)) || !fixed.iter().all(|q| known(q)) {
            return None;
        }
        if idle.iter().chain(vague.iter().flatten()).any(|q| *q != law.output && !changes.contains_key(q) && !fixed.contains(q)) {
            return None;
        }
        let new = changes.keys().all(|q| !self.changes.contains_key(q) && !self.fixed.contains(q));
        if !(instead && new) {
            for (q, r) in &self.changes {
                if !fixed.contains(q) {
                    changes.entry(q).or_insert(*r);
                }
            }
        }
        fixed.extend(self.fixed.iter().filter(|q| !changes.contains_key(*q)));
        if changes.is_empty() {
            return None;
        }
        let source = Span { turn, start: 0, end: raw.chars().count() };
        Self::work(source, self.law, changes, fixed)
    }

    /// "Would that also work for momentum?" The same changes, in the formula
    /// that gives something else.
    pub(crate) fn carried(&self, turn: usize, raw: &str, lexical: Option<Lexical>) -> Option<Carried> {
        let said = crate::phrase::sentences(raw);
        let [(w, _)] = &said[..] else { return None };
        const ASKS: &[&str] = &[
            "?and ?so ?ok ?but would|does|do|will|is|can|did|could ?that|this|it ?the ?same ?thing|change|changes ?also ?still work|hold|apply|go|true|happen|carry ?over ?the ?same ?way for|to|with *",
            "?and ?so ?ok ?is ?it ?that ?the same ?thing ?change ?true ?goes for|with *",
        ];
        const LOOSE: &[&str] = &[
            "?and ?so ?ok ?then what|how about ?for *",
            "?and ?so ?ok ?then what does|would|will that|this|it do|mean to|for *",
            "?and ?so ?ok ?then what happens|happened to *",
            "?and ?so ?ok ?then what would|will ?then happen to *",
            "?and ?so ?ok ?then how does|would|will that|this|it affect|change *",
            "and ?for *",
        ];
        let (topic, sure) = crate::phrase::any(ASKS, w).map(|f| (f[0], true)).or_else(|| crate::phrase::any(LOOSE, w).map(|f| (f[0], false)))?;
        let topic = crate::phrase::bare(topic, &["the", "a", "an", "its", "my", "something", "like"], &["too", "also", "as", "well", "then", "though", "instead", "formula", "equation"]);
        if topic.is_empty() || topic.len() > 6 {
            return None;
        }
        let name = topic.iter().map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
        let list = |v: &[&str]| match v {
            [] => String::new(),
            [one] => (*one).to_owned(),
            [most @ .., last] => format!("{} or {last}", most.join(", ")),
        };
        let all: Vec<&str> = self.changes.keys().copied().collect();
        let mut found = items(&words(&name), lexical)?;
        // "The electric force between two charges" is about the force.
        if found.contains(&Item::Pair) {
            let parts: Vec<&str> = ["masses", "charges"].into_iter().filter_map(pair).flatten().collect();
            found.retain(|i| !matches!(i, Item::Pair) && !matches!(i, Item::Quantity(q) if parts.contains(q)));
        }
        let quantities: Vec<&str> = found.iter().filter_map(|i| if let Item::Quantity(q) = i { Some(*q) } else { None }).collect();
        if found.iter().any(|i| !matches!(i, Item::Quantity(_) | Item::Break)) {
            return None;
        }
        // "Centripetal force" is not "force".
        let strange = |w: &String| !matches!(w.as_str(), "the" | "a" | "an" | "of" | "between" | "two") && shape(w).is_none() && pair(w).is_none() && !LIBRARY.names.keys().flatten().any(|k| *k == w.trim_end_matches("'s"));
        let quantities = if words(&name).iter().any(strange) { vec![] } else { quantities };
        // "Would that work for Ohm's law?"
        let law = crate::library::only(&name).and_then(|e| LIBRARY.laws.iter().find(|l| l.id == e.id)).map(|l| l.output).filter(|_| sure);
        let [other] = (if let Some(q) = law.filter(|_| quantities.is_empty()) { vec![q] } else { quantities })[..] else {
            return sure.then(|| Carried::Not(format!("I can't say: I have no formula for {name} that I can scale.")));
        };
        if self.changes.contains_key(other) || other == LIBRARY.laws[self.law].output {
            return None;
        }
        let shared = |l: &Law| all.iter().filter(|q| l.powers.contains_key(*q)).count();
        let laws = LIBRARY.laws.iter().enumerate().filter(|(_, l)| l.output == other);
        let Some((at, law)) = laws.max_by_key(|(_, l)| shared(l)) else {
            return Some(Carried::Not(format!("That doesn't carry over: I have no formula that gives {other} from {}.", list(&all))));
        };
        let (here, gone): (Vec<&str>, Vec<&str>) = all.iter().partition(|q| law.powers.contains_key(*q));
        if here.is_empty() {
            return Some(Carried::Not(format!("No, that doesn't carry over. The formula for {other} is {}, and there is no {} in it. [{}]", law.formula, list(&all), law.id)));
        }
        let changes = self.changes.iter().filter(|(q, _)| here.contains(q)).map(|(q, r)| (*q, *r)).collect();
        let fixed = self.fixed.iter().copied().filter(|q| law.powers.contains_key(q)).collect();
        let next = Self::work(Span { turn, start: 0, end: raw.chars().count() }, at, changes, fixed)?;
        let first = if gone.is_empty() { format!("There it goes by {}.", law.formula) } else { format!("Only in part: {} has no {} in it.", law.formula, list(&gone)) };
        let text = format!("{first} {}", next.text());
        Some(Carried::Works(next, text))
    }

    fn said(words: &[String], lexical: Option<Lexical>, again: bool) -> Option<Said> {
        let mut changes: BTreeMap<&str, Ratio> = BTreeMap::new();
        let mut fixed = BTreeSet::new();
        let mut idle = BTreeSet::new();
        let mut vague = vec![];
        let mut unnamed = None;
        let percent = words.iter().any(|w| w == "%" || w == "percent");
        for clause in clauses(&items(words, lexical)?) {
            let mut free: Vec<Option<&str>> = clause
                .iter()
                .map(|i| match i {
                    Item::Quantity(q) => Some(*q),
                    _ => None,
                })
                .collect();
            for (i, item) in clause.iter().enumerate() {
                let next = (i..free.len()).find(|&k| free[k].is_some());
                let prior = (0..i).rev().find(|&k| free[k].is_some());
                let held = match item {
                    Item::Same => next.or(prior),
                    Item::Fixed => prior.or(next),
                    Item::Hold => next,
                    _ => continue,
                };
                if let Some(q) = held.and_then(|k| free[k].take()) {
                    fixed.insert(q);
                }
            }
            let mut names: BTreeSet<&str> = free.into_iter().flatten().collect();
            // "The distance between two charges" and "the force between two
            // charges" only name the parties.
            let mut joint = clause.contains(&Item::Both);
            if clause.contains(&Item::Pair) {
                let amount = |i: &Item| matches!(i, Item::Factor(_) | Item::Part(_));
                if names.contains("distance") || !clause.iter().any(amount) {
                    for q in ["masses", "charges"].into_iter().filter_map(pair).flatten() {
                        names.remove(q);
                    }
                } else {
                    joint = true;
                }
            }
            let moves: BTreeSet<bool> = clause
                .iter()
                .filter_map(|i| match i {
                    Item::Up | Item::Upward => Some(true),
                    Item::Down | Item::Downward => Some(false),
                    _ => None,
                })
                .collect();
            let mut amounts = clause
                .iter()
                .filter(|i| matches!(i, Item::Factor(_) | Item::Part(_)));
            let Some(amount) = amounts.next() else {
                let bare = |i: &Item| matches!(i, Item::Upward | Item::Downward);
                let sized = clause.iter().any(|i| matches!(i, Item::Up | Item::Down));
                if sized || !names.is_empty() && clause.iter().any(bare) {
                    vague.push(names.clone());
                }
                // The result is what the question asks for, not something
                // reported on the way: "my typing speed improves".
                if !names.is_empty() && !clause.contains(&Item::Ask) && !again {
                    return None;
                }
                idle.extend(names);
                continue;
            };
            if amounts.next().is_some() {
                return None;
            }
            let factor = match amount {
                Item::Factor(r) => *r,
                Item::Part(r) if moves.len() == 1 => r.shifted(moves.contains(&true))?,
                // "Make the volume a third."
                Item::Part(r) if again && moves.is_empty() && !percent => *r,
                _ => return None,
            };
            if names.is_empty() {
                names = clause
                    .iter()
                    .filter_map(|i| match i {
                        Item::Hint(q) => Some(*q),
                        _ => None,
                    })
                    .collect();
            }
            // "How does doubling the mass change the density?"
            if let [a, b] = names.iter().copied().collect::<Vec<_>>()[..]
                && !joint
            {
                let gives = |out: &str, input: &str| {
                    LIBRARY
                        .laws
                        .iter()
                        .filter(|l| !l.solved())
                        .any(|l| l.output == out && l.powers.contains_key(input))
                };
                let result = match (gives(a, b), gives(b, a)) {
                    (true, false) => a,
                    (false, true) => b,
                    _ => return None,
                };
                names.remove(result);
                idle.insert(result);
            }
            if again && names.is_empty() && unnamed.is_none() {
                unnamed = Some(factor);
                continue;
            }
            if names.is_empty() || names.len() > 1 && !joint {
                return None;
            }
            for q in names {
                if changes.insert(q, factor).is_some() {
                    return None;
                }
            }
        }
        (!changes.keys().any(|q| fixed.contains(q))).then_some(Said { changes, fixed, idle, vague, unnamed })
    }

    pub(crate) fn text(&self) -> String {
        let law = &LIBRARY.laws[self.law];
        let changed: Vec<_> = self
            .changes
            .iter()
            .map(|(q, r)| format!("{q} × {r}"))
            .collect();
        let fixed: Vec<_> = law
            .powers
            .keys()
            .filter(|q| !self.changes.contains_key(*q))
            .copied()
            .collect();
        let fixed = if fixed.is_empty() {
            String::new()
        } else {
            format!(" and {} fixed", fixed.join(", "))
        };
        let effect = match self.factor {
            Ratio(1, 1) => "stays the same".into(),
            Ratio(2, 1) => "doubles".into(),
            Ratio(3, 1) => "triples".into(),
            Ratio(4, 1) => "quadruples".into(),
            Ratio(1, 2) => "halves".into(),
            r if r.0 < r.1 => format!("falls to {r} of its original value"),
            r => format!("becomes {r} times its original value"),
        };
        format!(
            "With {}{fixed}, {} {effect}.",
            changed.join(", "),
            law.output
        )
    }

    pub(crate) fn explanation(&self) -> String {
        let law = &LIBRARY.laws[self.law];
        let terms: Vec<_> = self
            .changes
            .iter()
            .map(|(q, r)| match law.powers[q] {
                1 => format!("{r}"),
                p => format!("({r})^{p}"),
            })
            .collect();
        format!(
            "{} [{}]. {} = {} for the output. This assumes: {}.",
            law.formula,
            law.id,
            terms.join(" × "),
            self.factor,
            law.conditions
        )
    }

    pub fn evidence_json(&self) -> String {
        let law = &LIBRARY.laws[self.law];
        let changes: Vec<_> = self
            .changes
            .iter()
            .map(|(q, r)| format!(r#""{q}":"{r}""#))
            .collect();
        format!(
            r#"{{"law":"{}","output":"{}","changes":{{{}}},"factor":"{}","source":[{},{},{}]}}"#,
            law.id,
            law.output,
            changes.join(","),
            self.factor,
            self.source.turn,
            self.source.start,
            self.source.end
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn read(q: &str) -> Option<String> {
        Scaling::resolve(0, q, None).map(|s| s.factor.to_string())
    }

    #[test]
    fn exact_changes_follow_the_formula() {
        for (q, factor) in [
            (
                "If mass doubles and volume triples, what happens to density?",
                "2/3",
            ),
            (
                "What happens to density if volume triples and mass doubles?",
                "2/3",
            ),
            ("How does doubling the mass affect the density?", "2"),
            (
                "The radius of a circle grows by half. How much bigger is its area?",
                "9/4",
            ),
            (
                "If the distance between two charges halves, what happens to the electric force?",
                "4",
            ),
            (
                "A cart has 25% more mass and 20% less speed. What happens to its kinetic energy?",
                "4/5",
            ),
            (
                "If I double both the mass and the volume, what happens to the density?",
                "1",
            ),
            (
                "With the current held steady, the resistance drops to 40%. What is the new voltage?",
                "2/5",
            ),
        ] {
            assert_eq!(read(q).as_deref(), Some(factor), "{q}");
        }
    }

    #[test]
    fn anything_unsettled_or_left_over_is_refused() {
        for q in [
            "If mass doubles, what happens to the weather?",
            "How much faster am I if my typing speed improves and the distance is halved?",
            "If mass or volume doubles, what happens to density?",
            "If mass doubles and volume grows, what happens to density?",
            "If mass doubles, ignore that, what happens to density?",
            "If mass doubles and mass triples, what happens to density?",
            "If the mass is fixed and the mass doubles, what happens to density?",
            "If mass triples and the number of samples doubles, what happens to density?",
            "Mass doubles. Density is nice.",
            "If the speed is three times more, what happens to kinetic energy?",
            "If I have 5 kg of mass and double it, what happens to density?",
        ] {
            assert_eq!(read(q), None, "{q}");
        }
    }
}

/// What the laws say of two quantities: "how are speed and density related?"
pub(crate) fn relating(a: &str, b: &str) -> Vec<String> {
    let name = |q: &str| LIBRARY.names.get(&q.split(' ').collect::<Vec<_>>()).copied();
    let (Some(a), Some(b)) = (name(a), name(b)) else { return vec![] };
    if a == b {
        return vec![];
    }
    let mut out = vec![];
    for law in LIBRARY.laws.iter().filter(|l| !l.solved()) {
        let has = |q: &str| law.output == q || law.powers.contains_key(q);
        if !has(a) || !has(b) {
            continue;
        }
        // The output on the left where there is one.
        let (to, from) = if law.output == b { (b, a) } else { (a, b) };
        let (Some(p), q) = (law.powers.get(from), law.powers.get(to)) else { continue };
        let inverse = match q {
            None => *p < 0,
            // Two inputs: with the output fixed, like signs go opposite ways.
            Some(q) => (*p < 0) == (*q < 0),
        };
        let size = match (q, p.abs()) {
            (None, 2) => format!(" the square of {from}"),
            (None, 3) => format!(" the cube of {from}"),
            _ => format!(" {from}"),
        };
        let fixed = if q.is_some() { format!("with the {} fixed", law.output) } else { "with the rest fixed".into() };
        let how = if q.is_none() || p.abs() == q.map_or(1, |q| q.abs()) {
            format!("{to} is {} proportional to{size}, {fixed}", if inverse { "inversely" } else { "directly" })
        } else {
            format!("{to} {} as {from} grows, {fixed}", if inverse { "falls" } else { "grows" })
        };
        out.push(format!("{}{}. The formula is {}, and it assumes: {}. [{}]", how[..1].to_uppercase(), &how[1..], law.formula, law.conditions.to_lowercase(), law.id));
    }
    out
}

/// The one law that holds all of these quantities.
pub(crate) fn law_of(quantities: &[&str]) -> Option<&'static str> {
    let names: Vec<&str> = quantities.iter().map(|q| LIBRARY.names.get(&vec![*q]).copied()).collect::<Option<_>>()?;
    let mut laws = LIBRARY.laws.iter().filter(|l| !l.solved() && names.len() > 1 && names.iter().all(|n| l.output == *n || l.powers.contains_key(n)));
    let one = laws.next()?;
    laws.next().is_none().then_some(one.id)
}
