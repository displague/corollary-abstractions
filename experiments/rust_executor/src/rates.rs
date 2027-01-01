//! "I water 12 plants an hour. How many in 5 hours? Go back to the old rate."
//!
//! One plan per chat: an amount per period, and optionally a duration, a
//! target and days off. Every number in a message must find a place in the
//! plan. A number left over, another person, a doubt or a change without a
//! place makes the plan unusable until a complete rate is given again.
use crate::scaling::{Ratio, denominator, number, words};
use std::fmt::Write;

/// Periods convert within a clock, a calendar of days, or one of months.
/// Days never turn into hours of activity.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Period {
    group: u8,
    size: u64,
    name: &'static str,
}

const PERIODS: [Period; 7] = [
    Period {
        group: 0,
        size: 1,
        name: "second",
    },
    Period {
        group: 0,
        size: 60,
        name: "minute",
    },
    Period {
        group: 0,
        size: 3600,
        name: "hour",
    },
    Period {
        group: 1,
        size: 1,
        name: "day",
    },
    Period {
        group: 1,
        size: 7,
        name: "week",
    },
    Period {
        group: 2,
        size: 1,
        name: "month",
    },
    Period {
        group: 2,
        size: 12,
        name: "year",
    },
];

fn period(word: &str) -> Option<Period> {
    let i = match word.strip_suffix('s').unwrap_or(word) {
        "second" | "sec" => 0,
        "minute" | "min" => 1,
        "hour" | "hr" | "h" => 2,
        "day" | "daily" | "night" | "evening" | "morning" | "afternoon" => 3,
        "week" | "wk" | "weekly" | "monday" | "tuesday" | "wednesday" | "thursday" | "friday"
        | "saturday" | "sunday" => 4,
        "month" | "monthly" => 5,
        "year" | "yr" | "yearly" => 6,
        "hourly" => 2,
        _ => return None,
    };
    Some(PERIODS[i])
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Span(Ratio, Period);

#[derive(Clone, Debug, PartialEq, Eq)]
struct Rate {
    value: Ratio,
    /// The noun the person counted, in the singular. None for "8 a day".
    unit: Option<String>,
    /// The words around it, for a unit named only once.
    said: Vec<String>,
    per: Period,
}

#[derive(Clone, Debug, PartialEq, Eq, Default)]
enum Rest {
    #[default]
    None,
    Every(u64),
    Days(Vec<u64>),
    Weekends,
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct Plan {
    rate: Rate,
    span: Option<Span>,
    goal: Option<Ratio>,
    rest: Rest,
    loose: bool,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Ask {
    Total,
    Time(Option<Period>),
    /// "On which day will I be done?"
    Day,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Rates {
    history: Vec<Plan>,
    ask: Option<Ask>,
    /// The turn that made the plan unusable.
    doubt: bool,
    why: Option<String>,
}

pub(crate) enum Said {
    Answer(String),
    Clarify(String),
    Noted(String),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Part {
    Rate,
    Span,
    Goal,
    Rest,
}

fn mixed(r: Ratio) -> String {
    match (r.0 / r.1, r.0 % r.1) {
        (n, 0) => n.to_string(),
        (0, k) => format!("{k}/{}", r.1),
        (n, k) => format!("{n} {k}/{}", r.1),
    }
}

fn singular(word: &str) -> String {
    let w = word;
    for (end, new) in [
        ("ies", "y"),
        ("ches", "ch"),
        ("shes", "sh"),
        ("xes", "x"),
        ("sses", "ss"),
    ] {
        if let Some(stem) = w.strip_suffix(end)
            && stem.len() > 1
        {
            return format!("{stem}{new}");
        }
    }
    match w {
        "$" | "buck" | "bucks" | "dollars" => "dollar".into(),
        "£" | "pounds" => "pound".into(),
        "€" | "euros" => "euro".into(),
        "kilometers" | "kilometres" | "kilometer" | "kilometre" | "kms" => "km".into(),
        "litre" | "litres" | "liters" | "l" => "liter".into(),
        "ml" | "milliliters" | "millilitres" => "ml".into(),
        "metres" | "metre" | "meters" => "meter".into(),
        "loaves" => "loaf".into(),
        "grams" | "g" => "gram".into(),
        _ if w.ends_with("ss") => w.into(),
        _ => w
            .strip_suffix('s')
            .filter(|s| s.len() > 1)
            .unwrap_or(w)
            .into(),
    }
}

fn counted(r: Ratio, unit: &str) -> String {
    if unit.is_empty() {
        return mixed(r);
    }
    let plural = match unit {
        _ if r == Ratio(1, 1) => unit.into(),
        "km" | "ml" | "cm" | "mm" | "kg" => unit.into(),
        "loaf" => "loaves".into(),
        _ if unit.ends_with(['x', 's']) || unit.ends_with("ch") || unit.ends_with("sh") => {
            format!("{unit}es")
        }
        _ if unit.ends_with('y')
            && !unit.ends_with(['a', 'e', 'o'].map(|v| v).as_slice())
            && !unit[..unit.len() - 1].ends_with(['a', 'e', 'o', 'u']) =>
        {
            format!("{}ies", &unit[..unit.len() - 1])
        }
        _ => format!("{unit}s"),
    };
    format!("{} {plural}", mixed(r))
}

fn cardinal(word: &str) -> Option<Ratio> {
    if let Some(n) = number(word) {
        return Some(n);
    }
    const TEENS: [&str; 10] = [
        "eleven",
        "twelve",
        "thirteen",
        "fourteen",
        "fifteen",
        "sixteen",
        "seventeen",
        "eighteen",
        "nineteen",
        "twenty",
    ];
    const TENS: [&str; 7] = [
        "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety",
    ];
    let at = |list: &[&str]| list.iter().position(|w| *w == word).map(|i| i as u64);
    let n = at(&TEENS)
        .map(|i| i + 11)
        .or(at(&TENS).map(|i| 10 * i + 30))?;
    Ratio::new(n, 1)
}

fn ordinal(word: &str) -> Option<u64> {
    const ORDINALS: [&str; 12] = [
        "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth",
        "tenth", "eleventh", "twelfth",
    ];
    if word == "other" {
        return Some(2);
    }
    ORDINALS
        .iter()
        .position(|w| *w == word)
        .map(|i| i as u64 + 1)
}

/// A message as words, with the ones already given a place marked off.
struct Text {
    words: Vec<String>,
    used: Vec<bool>,
}

fn stop(w: &str) -> bool {
    w.chars()
        .all(|c| !c.is_alphanumeric() && !matches!(c, '$' | '£' | '€' | '%' | '/'))
}

impl Text {
    fn new(raw: &str) -> Self {
        let mut flat = String::new();
        let chars: Vec<char> = raw.chars().collect();
        for (i, &c) in chars.iter().enumerate() {
            let digit = |k: Option<usize>| {
                k.and_then(|k| chars.get(k))
                    .is_some_and(char::is_ascii_digit)
            };
            // "1,000" is one number.
            if !(c == ',' && digit(i.checked_sub(1)) && (1..=3).all(|k| digit(Some(i + k)))) {
                flat.push(c);
            }
        }
        // "Our 3D printer" counts nothing.
        let words = words(&flat.replace("3D", "").replace("2D", ""));
        Self {
            used: vec![false; words.len()],
            words,
        }
    }
    fn at(&self, i: usize) -> &str {
        self.words.get(i).map_or("", String::as_str)
    }
    fn has(&self, list: &[&str]) -> bool {
        self.words.iter().any(|w| list.contains(&w.as_str()))
    }
    fn phrase(&self, text: &str) -> Option<usize> {
        let want: Vec<&str> = text.split(' ').collect();
        self.words
            .windows(want.len())
            .position(|w| w.iter().zip(&want).all(|(a, b)| a == b))
    }
    fn mark(&mut self, from: usize, to: usize) {
        self.used[from..to.min(self.words.len())].fill(true);
    }
    /// The clause around a word: from the last stop to the next.
    fn clause(&self, i: usize) -> (usize, usize) {
        let start = (0..i)
            .rev()
            .find(|&k| stop(self.at(k)))
            .map_or(0, |k| k + 1);
        let end = (i..self.words.len())
            .find(|&k| stop(self.at(k)))
            .unwrap_or(self.words.len());
        (start, end)
    }
    /// An amount starting here and the words it takes.
    fn amount(&self, i: usize) -> Option<(Ratio, usize)> {
        let half =
            |k: usize| self.at(k) == "and" && (self.at(k + 1) == "a" && self.at(k + 2) == "half");
        if matches!(self.at(i), "$" | "£" | "€") {
            return self.amount(i + 1).map(|(n, k)| (n, k + 1));
        }
        // "Half an hour", "a quarter of an hour".
        let article = usize::from(matches!(self.at(i), "a" | "one"));
        if let Some(d) =
            denominator(self.at(i + article)).filter(|_| self.at(i + article) != "seconds")
        {
            let mut k = i + article + 1;
            k += usize::from(self.at(k) == "of");
            if matches!(self.at(k), "a" | "an") && period(self.at(k + 1)).is_some() {
                return Some((Ratio::new(1, d)?, k + 1 - i));
            }
            return None;
        }
        let mut n = cardinal(self.at(i))?;
        let mut used = 1;
        // "Twenty five".
        if n.1 == 1
            && n.0 >= 20
            && n.0 % 10 == 0
            && self.at(i).chars().all(char::is_alphabetic)
            && let Some(m) = number(self.at(i + 1)).filter(|m| m.1 == 1 && m.0 < 10)
        {
            n = Ratio::new(n.0 + m.0, 1)?;
            used = 2;
        }
        match self.at(i + used) {
            "dozen" => {
                n = n.times(Ratio(12, 1))?;
                used += 1;
            }
            "hundred" => {
                n = n.times(Ratio(100, 1))?;
                used += 1;
            }
            "thousand" => {
                n = n.times(Ratio(1000, 1))?;
                used += 1;
            }
            _ => {}
        }
        if half(i + used) {
            n = Ratio::new(n.0.checked_mul(2)?.checked_add(n.1)?, n.1.checked_mul(2)?)?;
            used += 3;
        }
        Some((n, used))
    }
}

fn sum(a: Ratio, b: Ratio) -> Option<Ratio> {
    Ratio::new(
        a.0.checked_mul(b.1)?.checked_add(b.0.checked_mul(a.1)?)?,
        a.1.checked_mul(b.1)?,
    )
}

fn convert(s: Span, to: Period) -> Option<Ratio> {
    (s.1.group == to.group).then(|| s.0.times(Ratio::new(s.1.size, to.size)?))?
}

impl Rest {
    fn off(&self, day: u64) -> bool {
        match self {
            Rest::None => false,
            Rest::Every(n) => day.is_multiple_of(*n),
            Rest::Days(d) => d.contains(&day),
            Rest::Weekends => day % 7 == 6 || day.is_multiple_of(7),
        }
    }
}

impl Plan {
    fn unit(&self) -> &str {
        self.rate.unit.as_deref().unwrap_or("")
    }
    fn total(&self) -> Option<Ratio> {
        let span = self.span?;
        if self.rest == Rest::None {
            return self.rate.value.times(convert(span, self.rate.per)?);
        }
        let days = convert(span, PERIODS[3]).filter(|d| d.1 == 1 && d.0 <= 100_000)?;
        (self.rate.per == PERIODS[3]).then_some(())?;
        let active = (1..=days.0).filter(|&d| !self.rest.off(d)).count() as u64;
        self.rate.value.times(Ratio::new(active, 1)?)
    }
    /// Periods until the target, in the unit asked for.
    fn needed(&self, unit: Option<Period>) -> Option<Span> {
        let goal = self.goal?;
        let inverse = Ratio(self.rate.value.1, self.rate.value.0);
        let mut n = goal.times(inverse)?;
        if self.rest != Rest::None {
            (self.rate.per == PERIODS[3]).then_some(())?;
            let active = n.0.div_ceil(n.1);
            let mut left = active;
            let day = (1..100_000u64).find(|&d| {
                left -= u64::from(!self.rest.off(d));
                left == 0
            })?;
            n = Ratio(day, 1);
        }
        let span = Span(n, self.rate.per);
        match unit {
            None => Some(span),
            Some(u) => Some(Span(convert(span, u)?, u)),
        }
    }
    fn describe(&self) -> String {
        let mut out = format!(
            "{} per {}",
            counted(self.rate.value, self.unit()).trim(),
            self.rate.per.name
        );
        if let Some(s) = self.span {
            write!(out, " for {}", counted(s.0, s.1.name)).unwrap();
        }
        match &self.rest {
            Rest::None => {}
            Rest::Every(n) => write!(out, ", with every {n} days one day off").unwrap(),
            Rest::Days(d) => write!(out, ", with {} days off", d.len()).unwrap(),
            Rest::Weekends => out.push_str(", with weekends off"),
        }
        out
    }
}

const PEOPLE: &[&str] = &[
    "he",
    "she",
    "they",
    "his",
    "her",
    "their",
    "him",
    "them",
    "sister",
    "brother",
    "friend",
    "cousin",
    "mother",
    "father",
    "mom",
    "mum",
    "dad",
    "wife",
    "husband",
    "partner",
    "son",
    "daughter",
    "neighbor",
    "neighbour",
    "colleague",
    "coworker",
    "roommate",
    "aunt",
    "uncle",
    "nephew",
    "niece",
    "grandma",
    "grandpa",
    "someone",
    "everyone",
];
const DOUBT: &[&str] = &[
    "or",
    "maybe",
    "perhaps",
    "might",
    "probably",
    "unsure",
    "sure",
    "unless",
    "guess",
    "think",
    "either",
    "few",
    "several",
    "couple",
    "some",
    "somewhat",
    "slightly",
    "bit",
    "little",
    "between",
    "lunch",
    "varies",
    "depends",
    "depending",
    "sometimes",
    "first",
    "last",
    "both",
    "together",
    "combined",
    "each",
    "every",
    "per",
];
/// Words that change an amount. Left without a place, they spoil the plan.
const CHANGE: &[&str] = &[
    "slower",
    "faster",
    "slow",
    "more",
    "less",
    "fewer",
    "extra",
    "double",
    "doubled",
    "halve",
    "halved",
    "half",
    "triple",
    "tripled",
    "twice",
    "thrice",
    "quadruple",
    "longer",
    "shorter",
    "increase",
    "decrease",
    "reduce",
    "cut",
    "add",
    "another",
    "break",
    "breaks",
    "rest",
    "skip",
    "off",
    "except",
    "later",
    "early",
    "late",
    "earlier",
    "remaining",
    "left",
    "%",
    "percent",
    "third",
    "quarter",
    "lost",
    "gave",
    "ate",
    "broke",
    "already",
];
const TIMEWORDS: &[&str] = &[
    "summer",
    "winter",
    "spring",
    "autumn",
    "christmas",
    "easter",
    "tomorrow",
    "tonight",
    "today",
    "yesterday",
    "until",
    "till",
    "january",
    "february",
    "april",
    "june",
    "july",
    "august",
    "september",
    "october",
    "november",
    "december",
    "deadline",
];

/// What one message says about the plan.
#[derive(Default, Debug)]
struct News {
    rates: Vec<Rate>,
    /// "35 a week": a rate whose unit is the plan's.
    spans: Vec<(Span, bool)>,
    goals: Vec<(Ratio, Option<String>)>,
    factors: Vec<(Ratio, Option<Part>)>,
    rest: Option<Rest>,
    undo: Option<Option<Part>>,
    keep: Vec<Part>,
}

fn part(t: &Text, from: usize, to: usize, unit: Option<&str>) -> Option<Part> {
    let words = &t.words[from.min(to)..to];
    let mut found = vec![];
    for (k, w) in words.iter().enumerate() {
        let next = words.get(k + 1).map_or("", String::as_str);
        let prior = k.checked_sub(1).map_or("", |k| words[k].as_str());
        let p = match w.as_str() {
            "rate" | "pace" | "speed" | "fast" | "quickly" | "daily" | "weekly" | "hourly"
            | "monthly" | "amount" => Part::Rate,
            "duration" | "length" | "long" | "time" => Part::Span,
            "target" | "goal" => Part::Goal,
            _ if period(w).is_some() && matches!(prior, "each" | "every" | "per" | "a" | "an") => {
                Part::Rate
            }
            _ if period(w).is_some() && next != "off" => Part::Span,
            _ if unit.is_some_and(|u| singular(w) == u) => Part::Rate,
            _ => continue,
        };
        found.push(p);
    }
    // "The weekly amount" and "the number of days" each name one part.
    if found.contains(&Part::Rate) {
        return Some(Part::Rate);
    }
    found.first().copied()
}

impl News {
    fn read(t: &mut Text, plan: Option<&Plan>) -> Option<Self> {
        let mut out = Self::default();
        let unit = plan.and_then(|p| p.rate.unit.clone());
        out.days_off(t, plan)?;
        // Taking a change back.
        let cues = [
            "scratch that",
            "scratch the",
            "undo",
            "take back",
            "take that back",
            "back to",
            "go back",
            "revert",
            "return to",
            "never mind",
            "nevermind",
            "cancel that",
            "forget that",
        ];
        let back = cues.iter().filter_map(|c| t.phrase(c)).min().or_else(|| {
            // "Put the weekly amount back."
            let i = t.phrase("back")?;
            t.words[..i]
                .iter()
                .any(|w| matches!(w.as_str(), "put" | "set" | "bring" | "change" | "switch"))
                .then_some(i)
        });
        let mut undone = None;
        if let Some(i) = back {
            let (start, end) = t.clause(i);
            let split = |k: &usize| matches!(t.at(*k), "but" | "and" | "while");
            let start = (start..i).rev().find(split).map_or(start, |k| k + 1);
            let end = (i..end).find(split).unwrap_or(end);
            let explicit = (start..end).any(|k| t.amount(k).is_some());
            let last = t.words[start..end]
                .iter()
                .any(|w| matches!(w.as_str(), "that" | "last" | "had"));
            let place = part(t, start, end, unit.as_deref());
            if !explicit {
                // Bare "back to the garden" takes nothing back.
                if place.is_none()
                    && !last
                    && !matches!(
                        t.at(i),
                        "undo" | "scratch" | "never" | "nevermind" | "cancel" | "revert"
                    )
                {
                    return None;
                }
                out.undo = Some(place);
                undone = Some((start, end));
            }
        }
        // Keeping one part while another changes.
        for i in 0..t.words.len() {
            if matches!(t.at(i), "keep" | "keeping" | "same" | "leave") {
                let (_, end) = t.clause(i);
                let end = (i + 1..end)
                    .find(|&k| matches!(t.at(k), "but" | "and" | "return" | "go"))
                    .unwrap_or(end);
                let factor = |w: &str| {
                    matches!(
                        w,
                        "half" | "twice" | "double" | "triple" | "third" | "quarter"
                    )
                };
                let explicit = (i..end).any(|k| t.amount(k).is_some() || factor(t.at(k)));
                if !explicit {
                    out.keep.extend(part(t, i, end, unit.as_deref()));
                }
            }
        }
        if let Some((a, b)) = undone {
            t.mark(a, b);
        }
        out.numbers(t, plan)?;
        out.scales(t, plan)?;
        // "How long per week?" and other leftovers.
        let open = |list: &[&str]| {
            t.words
                .iter()
                .zip(&t.used)
                .any(|(w, u)| !u && list.contains(&w.as_str()))
        };
        let news = !(out.rates.is_empty()
            && out.spans.is_empty()
            && out.goals.is_empty()
            && out.factors.is_empty())
            || out.rest.is_some()
            || out.undo.is_some();
        if open(DOUBT) || (plan.is_some() || news) && open(CHANGE) {
            return None;
        }
        Some(out)
    }

    fn days_off(&mut self, t: &mut Text, plan: Option<&Plan>) -> Option<()> {
        const CUE: &[&str] = &[
            "off", "rest", "resting", "skip", "skipping", "except", "break", "nothing",
        ];
        const DROP: &[&str] = &[
            "no", "scrap", "drop", "without", "forget", "scratch", "cancel", "remove", "ditch",
            "lose", "stop", "scrapped", "dropped",
        ];
        let n = t.words.len();
        for i in 0..n {
            if !matches!(t.at(i), "every" | "each") {
                continue;
            }
            // "Every 7th day" is split into "7" and "th".
            let (value, k) = match ordinal(t.at(i + 1)) {
                Some(v) => (v, i + 2),
                None => match number(t.at(i + 1)).filter(|v| v.1 == 1) {
                    Some(v) if matches!(t.at(i + 2), "th" | "st" | "nd" | "rd") => (v.0, i + 3),
                    _ => continue,
                },
            };
            if t.at(k) != "day" {
                continue;
            }
            let (a, b) = t.clause(i);
            let mut cues: Vec<usize> = (a..b).filter(|&j| CUE.contains(&t.at(j))).collect();
            // "Except every fifth day, when I put nothing."
            if cues.is_empty() || value < 2 || self.rest.is_some() {
                return None;
            }
            cues.extend((b..n).take(6).filter(|&j| t.at(j) == "nothing"));
            self.rest = Some(Rest::Every(value));
            t.mark(i, k + 1);
            for j in cues {
                t.mark(j, j + 1);
            }
            for j in a..b {
                if matches!(t.at(j), "day" | "days" | "one" | "a") && j > k {
                    t.mark(j, j + 1)
                }
            }
        }
        if let Some(i) = t
            .phrase("monday to friday")
            .or(t.phrase("monday through friday"))
        {
            t.mark(i, i + 3);
            self.rest = Some(Rest::Weekends);
            for j in 0..n {
                if matches!(t.at(j), "weekend" | "weekends" | "nothing" | "off" | "only") {
                    t.mark(j, j + 1)
                }
            }
        }
        // "I won't work days 6, 7, 13 and 14."
        if let Some(i) = (0..n).find(|&i| t.at(i) == "days" && number(t.at(i + 1)).is_some()) {
            let (a, _) = t.clause(i);
            let no = (a..i).any(|j| {
                matches!(
                    t.at(j),
                    "won't" | "not" | "skip" | "off" | "except" | "skipping" | "without"
                )
            });
            let mut days = vec![];
            let mut k = i + 1;
            while let Some(d) = number(t.at(k)) {
                (d.1 == 1).then_some(())?;
                days.push(d.0);
                k += 1;
                while matches!(t.at(k), "," | "and")
                    && (number(t.at(k + 1)).is_some() || t.at(k + 1) == "and")
                {
                    k += 1;
                }
            }
            if no && self.rest.is_none() {
                self.rest = Some(Rest::Days(days));
                t.mark(a, k);
            }
        }
        let resting = plan.is_some_and(|p| p.rest != Rest::None);
        let through = t.phrase("straight through").map(|i| (i, i + 2));
        let dropped = (0..n)
            .find(|&i| {
                DROP.contains(&t.at(i))
                    && (i + 1..(i + 5).min(n)).any(|j| {
                        matches!(t.at(j), "break" | "breaks" | "skipping" | "resting")
                            || matches!(t.at(j), "rest" | "off")
                                && (t.at(j) == "off" || t.at(j + 1).starts_with("day"))
                    })
            })
            .map(|i| {
                let j = (i + 1..n)
                    .find(|&j| {
                        matches!(
                            t.at(j),
                            "break" | "breaks" | "rest" | "off" | "skipping" | "resting"
                        )
                    })
                    .unwrap_or(i);
                (i, j + 1)
            });
        if resting && self.rest.is_none() && (through.is_some() || dropped.is_some()) {
            self.rest = Some(Rest::None);
            for (a, b) in through.into_iter().chain(dropped) {
                t.mark(a, b);
            }
        }
        Some(())
    }

    fn numbers(&mut self, t: &mut Text, plan: Option<&Plan>) -> Option<()> {
        let n = t.words.len();
        let mut i = 0;
        while i < n {
            // "In a week" and "in half an hour" are durations.
            let lead = matches!(
                t.at(i.wrapping_sub(1)),
                "in" | "for" | "over" | "after" | "of" | "during" | "within"
            );
            if !t.used[i]
                && lead
                && matches!(t.at(i), "a" | "an")
                && let Some(p) = period(t.at(i + 1))
            {
                // "An hour and a half".
                let half = t.at(i + 2) == "and" && t.at(i + 3) == "a" && t.at(i + 4) == "half";
                let (n, used) = if half {
                    (Ratio(3, 2), 5)
                } else {
                    (Ratio(1, 1), 2)
                };
                self.spans.push((Span(n, p), false));
                t.mark(i, i + used);
                i += used;
                continue;
            }
            let Some((value, used)) = t.amount(i).filter(|_| !t.used[i]) else {
                i += 1;
                continue;
            };
            let money = matches!(t.at(i), "$" | "£" | "€").then(|| singular(t.at(i)));
            let mut k = i + used;
            // "One" is often a pronoun.
            let shy = t.at(i) == "one" && period(t.at(k)).is_none();
            if shy {
                i += 1;
                continue;
            }
            let (from, end) = t.clause(i);
            let more = matches!(t.at(k), "more" | "extra" | "additional") && money.is_none();
            if more {
                // "Add 4 more nights."
                if let Some(j) = (from..i).find(|&j| matches!(t.at(j), "add" | "adding" | "tack")) {
                    t.mark(j, j + 1);
                }
                t.mark(k, k + 1);
                k += 1;
            }
            if matches!(t.at(k), "full" | "whole" | "straight" | "solid")
                && period(t.at(k + 1)).is_some()
            {
                k += 1;
            }
            // The period after the amount: "12 seedlings an hour".
            let per = (k..end.min(k + 9))
                .take_while(|&j| t.amount(j).is_none() || matches!(t.at(j), "a" | "an"))
                .find_map(|j| {
                    let w = t.at(j);
                    if matches!(w, "daily" | "weekly" | "hourly" | "monthly" | "yearly") {
                        return period(w).map(|p| (j, j + 1, p, Ratio(1, 1)));
                    }
                    if !matches!(w, "a" | "an" | "per" | "every" | "each" | "/") {
                        return None;
                    }
                    let (count, skip) = t
                        .amount(j + 1)
                        .filter(|_| w != "a" && w != "an")
                        .unwrap_or((Ratio(1, 1), 0));
                    // "Every single day", "each weekday" are not read.
                    period(t.at(j + 1 + skip)).map(|p| (j, j + 2 + skip, p, count))
                });
            if let Some((j, after, p, count)) = per.filter(|_| !more) {
                let said: Vec<String> = t.words[k..j].to_vec();
                let unit = money.or_else(|| head(&said));
                let value = value.times(Ratio(count.1, count.0))?;
                let near = t.words.iter().map(|w| singular(w)).collect();
                self.rates.push(Rate {
                    value,
                    unit,
                    said: near,
                    per: p,
                });
                t.mark(i, after);
                i = after;
                continue;
            }
            // "Each day I drink 8 glasses."
            let front = (from..i).rev().find_map(|j| {
                let marked = matches!(t.at(j), "each" | "every" | "per");
                (marked && !t.used[j]).then(|| period(t.at(j + 1)).map(|p| (j, p)))?
            });
            if let Some(p) = period(t.at(k))
                && money.is_none()
            {
                // Days counted by name are weeks apart: "26 Fridays".
                self.spans.push((Span(value, p), more));
                t.mark(i, k + 1);
                i = k + 1;
                continue;
            }
            let said: Vec<String> = t.words[k..end].to_vec();
            let unit = money.or_else(|| head(&said));
            let now = plan.map(|p| (p.rate.value, p.rate.unit.clone()));
            // "Keep the 10 glasses" repeats the rate it wants kept.
            if (from..i).any(|j| matches!(t.at(j), "keep" | "keeping"))
                && now == Some((value, unit.clone()))
            {
                self.keep.push(Part::Rate);
                t.mark(i, k);
                i = k;
                continue;
            }
            // "And after 15?" is the same kind of duration again.
            if unit.is_none()
                && t.has(&["?"])
                && matches!(t.at(i.wrapping_sub(1)), "after" | "over" | "for" | "in")
                && let Some(span) = plan.and_then(|p| p.span)
            {
                self.spans.push((Span(value, span.1), false));
                t.mark(i, k);
                i = k;
                continue;
            }
            // "Bump it to 10 glasses" changes the rate. A target is
            // something needed, held or reached.
            const TO: &[&str] = &[
                "make", "bump", "change", "raise", "lower", "drop", "increase", "up",
            ];
            const NEED: &[&str] = &[
                "need", "needs", "needed", "hold", "holds", "want", "wants", "have", "got",
                "reach", "hit", "until", "till", "collect", "finish", "do", "takes", "get", "fill",
                "time", "to", "that's", "long",
            ];
            let near = |list: &[&str]| (from..i).any(|j| list.contains(&t.at(j)));
            // "What if I save $50 instead?" is a new pace. The $600 stays.
            let pace = t.has(&["instead"]) && !near(NEED) && plan.is_some_and(|p| p.goal.is_some() && p.rate.value != value) && now.as_ref().is_some_and(|n| n.1.is_some());
            if (near(TO) || pace) && !near(&["target", "goal"]) {
                let (_, unit_now) = now?;
                (unit.is_some() && unit == unit_now).then_some(())?;
                let old = plan?;
                self.rates.push(Rate {
                    value,
                    ..old.rate.clone()
                });
                t.mark(i, k);
                i = k;
                continue;
            }
            if unit.is_none() && !near(NEED) {
                return None;
            }
            if let Some((j, p)) = front {
                let near = t.words.iter().map(|w| singular(w)).collect();
                self.rates.push(Rate {
                    value,
                    unit,
                    said: near,
                    per: p,
                });
                t.mark(j, j + 2);
                t.mark(i, k);
                i = k;
                continue;
            }
            if more {
                return None;
            }
            self.goals.push((value, unit));
            t.mark(i, k);
            i = k;
        }
        Some(())
    }

    /// "Double the speed", "half as long", "a third of that rate".
    fn scales(&mut self, t: &mut Text, plan: Option<&Plan>) -> Option<()> {
        for i in 0..t.words.len() {
            if t.used[i] {
                continue;
            }
            let w = t.at(i).to_owned();
            let whole = match w.as_str() {
                "double" | "doubled" | "doubling" | "twice" => Some(Ratio(2, 1)),
                "triple" | "tripled" | "tripling" | "thrice" => Some(Ratio(3, 1)),
                "halve" | "halved" | "halving" => Some(Ratio(1, 2)),
                "quadruple" => Some(Ratio(4, 1)),
                _ => None,
            };
            let mut used = 1;
            let factor = if let Some(f) = whole {
                f
            } else if let Some(d) = denominator(&w).filter(|_| w != "second") {
                let before = t.at(i.wrapping_sub(1));
                let by = before == "by"
                    || matches!(before, "a" | "one") && t.at(i.wrapping_sub(2)) == "by";
                let (start, _) = t.clause(i);
                let has =
                    |list: &[&str]| t.words[start..i].iter().any(|w| list.contains(&w.as_str()));
                let f = Ratio(1, d);
                if d == 2 && before == "in" && has(&["cut", "cuts", "chop", "slash", "split"]) {
                    f
                } else if by {
                    let up = has(&[
                        "sped",
                        "faster",
                        "increase",
                        "increased",
                        "raise",
                        "raised",
                        "up",
                    ]);
                    let down = has(&[
                        "slowed", "slower", "reduce", "reduced", "cut", "dropped", "drop", "down",
                    ]);
                    if up == down {
                        return None;
                    }
                    f.shifted(up)?
                } else if matches!(t.at(i + 1), "of" | "as" | "the" | "that" | "my") {
                    f
                } else {
                    return None;
                }
            } else {
                continue;
            };
            plan?;
            used += 0;
            let (start, end) = t.clause(i);
            let end = (i + 1..end)
                .find(|&k| matches!(t.at(k), "and" | "but"))
                .unwrap_or(end);
            let from = if t.at(i.wrapping_sub(1)) == "in" {
                start
            } else {
                i + used
            };
            let mut place = part(t, from, end, plan.and_then(|p| p.rate.unit.as_deref()));
            if place.is_none() {
                let near = |list: &[&str]| {
                    t.words[start..end]
                        .iter()
                        .any(|w| list.contains(&w.as_str()))
                };
                if near(&[
                    "sped", "slowed", "faster", "slower", "doing", "does", "flow", "output",
                ]) || t.phrase("what i").is_some()
                {
                    place = Some(Part::Rate);
                }
            }
            self.factors.push((factor, Some(place?)));
            t.mark(start, end);
        }
        Some(())
    }
}

/// The noun an amount counts: the last word before a preposition or verb.
fn head(said: &[String]) -> Option<String> {
    const AFTER: &[&str] = &[
        "of",
        "in",
        "into",
        "on",
        "at",
        "to",
        "for",
        "with",
        "from",
        "and",
        "but",
        "a",
        "an",
        "the",
        "is",
        "are",
        "was",
        "i",
        "we",
        "my",
        "our",
        "that",
        "which",
        "this",
        "these",
        "now",
        "then",
        "until",
        "every",
        "each",
        "per",
        "so",
        "if",
        "by",
        "done",
        "when",
        "it",
        "it's",
        "instead",
        "straight",
        "are",
        "total",
        "altogether",
        "go",
        "back",
        "over",
        "while",
        "before",
        "today",
        "down",
        "up",
        "away",
        "out",
        "am",
    ];
    let end = said
        .iter()
        .position(|w| AFTER.contains(&w.as_str()) || stop(w) || number(w).is_some())
        .unwrap_or(said.len());
    // Three words at most: "300 square meters", "25 origami cranes".
    let noun = said[..end.min(3)].iter().rfind(|w| {
        w.chars().all(char::is_alphabetic) && w.len() > 1 || matches!(w.as_str(), "l" | "g")
    })?;
    (end <= 4).then(|| singular(noun))
}

/// What the message asks for, if anything.
fn asked(t: &Text, plan: Option<&Plan>, last: Option<Ask>) -> Option<Option<Ask>> {
    let unit = plan.and_then(|p| p.rate.unit.clone());
    let timed = |w: &str| period(w).filter(|_| unit.as_deref() != Some(&singular(w)));
    if t.phrase("which day").or(t.phrase("what day")).is_some() {
        return Some(Some(Ask::Day));
    }
    if let Some(i) = t.phrase("how many").or(t.phrase("how much")) {
        let mut k = i + 2;
        while matches!(t.at(k), "more" | "full" | "whole" | "of") {
            if t.at(k) == "more" {
                return None;
            }
            k += 1;
        }
        if t.has(&[
            "cost",
            "pay",
            "paid",
            "price",
            "spend",
            "owe",
            "earn",
            "left",
            "remain",
            "remaining",
            "still",
        ]) {
            return None;
        }
        // What was there at the start is unknown.
        if t.phrase("be in").or(t.phrase("is in")).is_some() {
            return None;
        }
        if t.at(k) == "time" {
            return Some(Some(Ask::Time(None)));
        }
        if let Some(p) = timed(t.at(k)) {
            return Some(Some(Ask::Time(Some(p))));
        }
        const VERB: &[&str] = &[
            "is",
            "are",
            "do",
            "does",
            "did",
            "will",
            "would",
            "can",
            "could",
            "have",
            "has",
            "in",
            "on",
            "after",
            "over",
            "for",
            "by",
            "at",
            "get",
            "should",
            "now",
            "then",
            "total",
            "altogether",
            "that",
            "if",
            "",
            "?",
            "gets",
            "i",
            "from",
            "during",
            "with",
        ];
        // The first few words name what is counted.
        let noun: Vec<String> = t.words[k..]
            .iter()
            .take(3)
            .take_while(|w| !VERB.contains(&w.as_str()) && !stop(w))
            .map(|w| singular(w))
            .collect();
        if !noun.is_empty()
            && let Some(p) = plan
        {
            let known = |w: &String| match &p.rate.unit {
                Some(u) => u == w || p.rate.said.contains(w) && t.phrase("how much").is_some(),
                None => p.rate.said.contains(w),
            };
            if !noun.iter().any(known) {
                // "How much water" is measured in whatever it was measured in.
                let mass = t.phrase("how much").is_some()
                    && matches!(
                        p.unit(),
                        "liter"
                            | "gallon"
                            | "ml"
                            | "gram"
                            | "kg"
                            | "cm"
                            | "mm"
                            | "meter"
                            | "pound"
                            | "ounce"
                            | "cup"
                    );
                if !mass {
                    return None;
                }
            }
        }
        return Some(Some(Ask::Total));
    }
    if t.phrase("how long").is_some()
        || t.phrase("how soon").is_some()
        || t.phrase("time for").is_some()
    {
        return Some(Some(Ask::Time(None)));
    }
    if t.phrase("how far").is_some() {
        return plan
            .is_none_or(|p| matches!(p.unit(), "km" | "mile" | "meter" | "" | "lap"))
            .then_some(Some(Ask::Total));
    }
    let q = t.has(&["?"]);
    let named = |w: &str| t.words.iter().any(|x| x == w);
    if named("total")
        || named("altogether")
        || t.phrase("the count").is_some()
        || t.phrase("word count").is_some()
    {
        return Some(Some(Ask::Total));
    }
    if !q {
        return Some(None);
    }
    // "Minutes needed?" and "Hours?"
    let question = t.words.iter().rposition(|w| w == "?")?;
    let start = t.clause(question.saturating_sub(1)).0;
    let words = &t.words[start..question];
    if let Some(p) = words.iter().find_map(|w| timed(w))
        && (words.len() <= 2
            || period(&words[0]).is_some() && words[1] == "to"
            || words
                .iter()
                .any(|w| matches!(w.as_str(), "needed" | "required")))
        && (words[..].get(1).is_some_and(|w| w == "to")
            || !(start..question).any(|k| t.amount(k).is_some()))
    {
        return Some(Some(Ask::Time(Some(p))));
    }
    if words
        .iter()
        .any(|w| matches!(w.as_str(), "why" | "who" | "where" | "when"))
    {
        return None;
    }
    Some(last)
}

impl Rates {
    pub(crate) fn step(prior: Option<Self>, raw: &str) -> (Option<Self>, Option<Said>) {
        // "I am seventy one years old and I garden every day" is an age.
        if prior.is_none() && ["years old", "year old", "yrs old"].iter().any(|k| raw.to_lowercase().contains(k)) && !raw.contains('?') {
            return (None, None);
        }
        let mut t = Text::new(raw);
        let plan = prior.as_ref().and_then(|p| p.history.last()).cloned();
        let spoiled = |prior: Option<Self>| {
            (
                prior.map(|p| Self {
                    doubt: true,
                    why: None,
                    ..p
                }),
                None,
            )
        };
        // A name in the middle of a sentence is another person.
        let mut fresh = true;
        let mut named = false;
        for w in raw.split_whitespace() {
            let bare = w.trim_matches(|c: char| !c.is_alphanumeric());
            let known = bare == "I"
                || bare.starts_with("I'")
                || bare.starts_with("I’")
                || period(&bare.to_lowercase()).is_some();
            let upper = bare.chars().next().is_some_and(char::is_uppercase)
                && bare.chars().skip(1).any(char::is_lowercase);
            named |= upper && !fresh && !known;
            fresh = w.ends_with(['.', '?', '!', ':']);
        }
        if raw.contains(['"', '“', '”']) || t.has(PEOPLE) || named {
            return spoiled(prior);
        }
        let numeric = (0..t.words.len()).any(|i| t.amount(i).is_some());
        let Some(news) = News::read(&mut t, plan.as_ref()) else {
            return spoiled(prior);
        };
        if !numeric && plan.is_none() {
            return (None, None);
        }
        let negated = t.words.iter().zip(&t.used).any(|(w, u)| {
            !u && (matches!(w.as_str(), "not" | "never" | "cannot" | "ignore")
                || w.ends_with("n't"))
        });
        let Some(next) = (!negated)
            .then(|| Self::merge(prior.as_ref(), &t, &news))
            .flatten()
        else {
            return spoiled(prior);
        };
        let (mut history, changed) = next;
        let plan = history.last().cloned().unwrap();
        let last = prior.as_ref().and_then(|p| p.ask);
        let doubt = prior.as_ref().is_some_and(|p| p.doubt) && news.rates.is_empty();
        // A new duration asks for the total, whatever was asked before.
        let last = if news.spans.is_empty() || !news.goals.is_empty() {
            last
        } else {
            last.map(|_| Ask::Total)
        };
        let Some(ask) = asked(&t, Some(&plan), last.or(Some(Ask::Total))) else {
            // The question is not about this plan. The plan stands.
            history.truncate(history.len());
            return (
                Some(Self {
                    history,
                    ask: last,
                    doubt,
                    why: None,
                }),
                None,
            );
        };
        // "What if I stop an hour early?" changed nothing that was read, so
        // the old answer would be a guess. "Hours?" is only short.
        if t.has(&["?"])
            && !changed
            && t.words.len() > 4
            && asked(&t, Some(&plan), None) == Some(None)
        {
            return spoiled(Some(Self {
                history,
                ask: last,
                doubt,
                why: None,
            }));
        }
        let mut me = Self {
            history,
            ask: ask.or(last),
            doubt,
            why: None,
        };
        if doubt {
            return (Some(me), None);
        }
        // A target only matters to "how long". Asked for a total, an amount
        // of the same thing could be the new rate.
        if !news.goals.is_empty()
            && plan.goal != prior.as_ref().and_then(|p| p.history.last()?.goal)
            && ask == Some(Ask::Total)
        {
            me.doubt = true;
            return (Some(me), None);
        }
        // A change after a question asks it again.
        let again = (changed && prior.is_some())
            .then_some(last)
            .flatten()
            .filter(|_| match last {
                Some(Ask::Total) => plan.total().is_some(),
                _ => plan.goal.is_some(),
            });
        let Some(ask) = ask.or(again) else {
            let said = changed.then(|| Said::Noted(format!("I have {}.", plan.describe())));
            return (Some(me), said);
        };
        // A time with no place in the plan: "What will I have by summer?"
        if t.words
            .iter()
            .zip(&t.used)
            .any(|(w, u)| !u && TIMEWORDS.contains(&w.as_str()))
            && news.spans.is_empty()
            && news.goals.is_empty()
        {
            return (
                Some(me),
                Some(Said::Clarify(format!(
                    "How many {}s should I count?",
                    plan.rate.per.name
                ))),
            );
        }
        // "And in euros?"
        if let Some(i) = t.words.iter().rposition(|w| w == "in")
            && i + 2
                >= t.words
                    .iter()
                    .rposition(|w| w == "?")
                    .unwrap_or(t.words.len())
        {
            let w = singular(t.at(i + 1));
            if w.chars().any(char::is_alphabetic)
                && !t.used[i + 1]
                && period(&w).is_none()
                && w != plan.unit()
                && !matches!(w.as_str(), "total" | "all" | "")
            {
                return (
                    Some(me),
                    Some(Said::Clarify(format!(
                        "I only have that in {}s.",
                        plan.unit()
                    ))),
                );
            }
        }
        let about = if plan.loose { "about " } else { "" };
        let said = match ask {
            Ask::Total => match (plan.span, plan.total()) {
                (None, _) => {
                    Said::Clarify(format!("How long should I use {} for?", plan.describe()))
                }
                (Some(_), None) => Said::Clarify(format!(
                    "I have {}. How many {}s should I count?",
                    plan.describe(),
                    plan.rate.per.name
                )),
                (Some(s), Some(n)) => {
                    me.why = Some(format!("I used {}.", plan.describe()));
                    let rest = if plan.rest == Rest::None {
                        ""
                    } else {
                        ", leaving out the days off"
                    };
                    Said::Answer(format!(
                        "At {} per {}, that's {about}{} in {}{rest}.",
                        counted(plan.rate.value, plan.unit()).trim(),
                        plan.rate.per.name,
                        counted(n, plan.unit()).trim(),
                        counted(s.0, s.1.name),
                    ))
                }
            },
            Ask::Time(_) | Ask::Day => {
                let to = match ask {
                    Ask::Time(p) => p,
                    _ => Some(PERIODS[3]),
                };
                match (plan.goal, plan.needed(to)) {
                    (None, _) => Said::Clarify("How much do you want to get to?".into()),
                    (Some(_), None) => Said::Clarify(format!(
                        "I can only count {}s at that rate.",
                        plan.rate.per.name
                    )),
                    (Some(g), Some(s)) => {
                        me.why = Some(format!(
                            "I divided {} by {} per {}.",
                            counted(g, plan.unit()).trim(),
                            counted(plan.rate.value, plan.unit()).trim(),
                            plan.rate.per.name
                        ));
                        let when = match ask {
                            Ask::Day if s.0.1 == 1 => format!("day {}", s.0.0),
                            Ask::Day => format!("day {}", s.0.0.div_ceil(s.0.1)),
                            _ => counted(s.0, s.1.name),
                        };
                        Said::Answer(format!(
                            "At {} per {}, {} takes {about}{when}.",
                            counted(plan.rate.value, plan.unit()).trim(),
                            plan.rate.per.name,
                            counted(g, plan.unit()).trim(),
                        ))
                    }
                }
            }
        };
        (Some(me), Some(said))
    }

    fn merge(prior: Option<&Self>, t: &Text, news: &News) -> Option<(Vec<Plan>, bool)> {
        let mut history = prior.map_or_else(Vec::new, |p| p.history.clone());
        let old = history.last().cloned();
        let loose = t.has(&[
            "about",
            "around",
            "roughly",
            "approximately",
            "nearly",
            "almost",
        ]) && t.phrase("what about").or(t.phrase("how about")).is_none();
        let fits = |a: &Option<String>, r: &Rate| match (a, &r.unit) {
            (None, _) => true,
            (Some(a), Some(b)) => a == b,
            (Some(a), None) => r.said.contains(a),
        };
        if news.rates.len() > 1 {
            return None;
        }
        let mut plan = match (old.clone(), news.rates.first()) {
            (None, None) => return None,
            (None, Some(r)) => Plan {
                rate: r.clone(),
                span: None,
                goal: None,
                rest: Rest::None,
                loose,
            },
            (Some(p), None) => p,
            (Some(p), Some(r)) => {
                if prior.is_some_and(|p| p.doubt) {
                    // What went unread could have changed any other part.
                    history.clear();
                    Plan {
                        rate: Rate {
                            unit: r.unit.clone().or(p.rate.unit),
                            ..r.clone()
                        },
                        span: None,
                        goal: None,
                        rest: Rest::None,
                        loose,
                    }
                } else if fits(&r.unit, &p.rate) {
                    let mut p = p;
                    p.rate = Rate {
                        unit: p.rate.unit.clone().or(r.unit.clone()),
                        said: [p.rate.said.clone(), r.said.clone()].concat(),
                        ..r.clone()
                    };
                    p.loose = loose;
                    p
                } else {
                    // Something else is being counted. Start again.
                    history.clear();
                    Plan {
                        rate: r.clone(),
                        span: None,
                        goal: None,
                        rest: Rest::None,
                        loose,
                    }
                }
            }
        };
        let fresh = history.is_empty();
        let mut filled = false;
        if let Some(place) = news.undo {
            // A stated value says what to go back to.
            let field = |p: &Plan, part: Part| match part {
                Part::Rate => format!("{:?}{:?}", p.rate.value, p.rate.per),
                Part::Span => format!("{:?}", p.span),
                Part::Goal => format!("{:?}", p.goal),
                Part::Rest => format!("{:?}", p.rest),
            };
            let now = old.as_ref()?;
            match place {
                None => {
                    (history.len() > 1).then_some(())?;
                    history.pop();
                    plan = history.last()?.clone();
                }
                Some(part) => {
                    let was = history
                        .iter()
                        .rev()
                        .find(|p| {
                            field(p, part) != field(now, part)
                                && !(part == Part::Span && p.span.is_none())
                        })?
                        .clone();
                    match part {
                        Part::Rate => plan.rate = was.rate,
                        Part::Span => plan.span = was.span,
                        Part::Goal => plan.goal = was.goal,
                        Part::Rest => plan.rest = was.rest,
                    }
                }
            }
        }
        match news.spans[..] {
            [] => {}
            [(s, false)] => {
                filled |= plan.span.is_none();
                plan.span = Some(s);
            }
            [(s, true)] => {
                let now = plan.span?;
                plan.span = Some(Span(sum(now.0, convert(s, now.1)?)?, now.1));
            }
            _ => return None,
        }
        match &news.goals[..] {
            [] => {}
            [(n, unit)] => {
                fits(unit, &plan.rate).then_some(())?;
                filled |= plan.goal.is_none();
                plan.goal = Some(*n);
            }
            _ => return None,
        }
        for (f, place) in &news.factors {
            match (*place)? {
                Part::Rate => plan.rate.value = plan.rate.value.times(*f)?,
                Part::Span => {
                    let s = plan.span?;
                    plan.span = Some(Span(s.0.times(*f)?, s.1));
                }
                _ => return None,
            }
        }
        if let Some(rest) = &news.rest {
            plan.rest = rest.clone();
        }
        // A part to keep cannot also have changed.
        for part in &news.keep {
            let same = match (part, &old) {
                (_, None) => true,
                (Part::Rate, Some(o)) => {
                    o.rate.value == plan.rate.value && o.rate.per == plan.rate.per
                }
                (Part::Span, Some(o)) => o.span == plan.span || o.span.is_none(),
                (Part::Goal, Some(o)) => o.goal == plan.goal,
                (Part::Rest, Some(o)) => o.rest == plan.rest,
            };
            same.then_some(())?;
        }
        // A plan started afresh is new, even when it says the same as before.
        let changed = history.is_empty() || old.as_ref() != Some(&plan);
        if changed {
            // Completing a plan is not a change to take back.
            let only_filled =
                filled && news.rates.is_empty() && news.factors.is_empty() && news.rest.is_none();
            if (fresh || only_filled) && news.undo.is_none() {
                history.pop();
            }
            if history.last() != Some(&plan) {
                history.push(plan);
            }
        }
        Some((history, changed))
    }

    /// The amounts of the plan as it stands.
    pub(crate) fn uses(&self) -> Vec<String> {
        let show = |r: Ratio| if r.1 == 1 { r.0.to_string() } else { format!("{}/{}", r.0, r.1) };
        let plan = self.history.last();
        plan.map(|p| [Some(p.rate.value), p.span.map(|s| s.0), p.goal].into_iter().flatten().map(show).collect())
            .unwrap_or_default()
    }

    pub(crate) fn explanation(&self) -> Option<&str> {
        self.why.as_deref()
    }

    pub fn evidence_json(&self) -> String {
        let p = self.history.last().expect("a plan");
        let r = |r: Ratio| format!("[{},{}]", r.0, r.1);
        format!(
            r#"{{"rate":{},"per":"{}","span":{},"goal":{},"snapshots":{},"doubt":{}}}"#,
            r(p.rate.value),
            p.rate.per.name,
            p.span
                .map_or("null".into(), |s| format!(r#"[{},"{}"]"#, r(s.0), s.1.name)),
            p.goal.map_or("null".into(), r),
            self.history.len(),
            self.doubt,
        )
    }
}
