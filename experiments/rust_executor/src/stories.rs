//! Works out what a story with several amounts asks for (ADR 0234).
//!
//! One read of the message says how likely each amount is needed and how each
//! pair combines. Those judgments allow many calculations. Every one is built
//! here and worked out exactly, and they compete by their answers: different
//! calculations with one answer support each other. A clear winner is given
//! with its working. Two close ones become a question that names both.
use crate::{
    encoder::{Judges, STORIES},
    reader::{self, small, ten, tokens},
};
use std::{
    collections::{HashMap, HashSet},
    fmt::Write,
    path::{Path, PathBuf},
    sync::{Arc, Mutex, OnceLock},
};

const MOST: usize = 7;
/// Calculations kept for each group of amounts.
const KEEP: usize = 12;
/// How sure an answer must be. Below that, two answers must be this sure
/// together, and the second a real rival, before asking about them.
const SURE: f64 = 0.9;
const EITHER: f64 = 0.85;
const RIVAL: f64 = 0.15;

fn gcd(a: i128, b: i128) -> i128 {
    if b == 0 { a.abs().max(1) } else { gcd(b, a % b) }
}

/// An exact number: a over b, with b above zero.
#[derive(Clone, Copy, Debug, PartialEq, Eq, Hash)]
pub(crate) struct Exact(i128, i128);

impl Exact {
    fn new(a: i128, b: i128) -> Option<Self> {
        let by = gcd(a, b) * if b < 0 { -1 } else { 1 };
        (b != 0 && a.abs() < 1 << 100 && b.abs() < 1 << 100).then(|| Self(a / by, b / by))
    }
    fn add(self, o: Self) -> Option<Self> {
        Self::new(self.0.checked_mul(o.1)?.checked_add(o.0.checked_mul(self.1)?)?, self.1.checked_mul(o.1)?)
    }
    fn sub(self, o: Self) -> Option<Self> {
        self.add(Self(-o.0, o.1))
    }
    fn mul(self, o: Self) -> Option<Self> {
        Self::new(self.0.checked_mul(o.0)?, self.1.checked_mul(o.1)?)
    }
    fn div(self, o: Self) -> Option<Self> {
        Self::new(self.0.checked_mul(o.1)?, self.1.checked_mul(o.0)?)
    }
    fn whole(n: i128) -> Self {
        Self(n, 1)
    }

    /// 7, 2.35, or 25/6 when the decimals never end.
    pub(crate) fn text(self) -> String {
        for places in 0..5u32 {
            let ten = 10i128.pow(places);
            if ten % self.1 == 0 {
                let n = self.0 * (ten / self.1);
                return if places == 0 { n.to_string() } else { format!("{}.{:0w$}", n / ten, (n % ten).abs(), w = places as usize) };
            }
        }
        format!("{}/{}", self.0, self.1)
    }
}

fn digits(w: &str) -> Option<Exact> {
    if w.len() > 15 || !w.starts_with(|c: char| c.is_ascii_digit()) {
        return None;
    }
    let int = |s: &str| (!s.is_empty() && s.bytes().all(|b| b.is_ascii_digit())).then(|| s.parse::<i128>().ok())?;
    if let Some((a, b)) = w.split_once('/') {
        return Exact::new(int(a)?, int(b)?);
    }
    let (whole, part) = w.split_once('.').map_or((w, None), |(a, b)| (a, Some(b)));
    let groups: Vec<_> = whole.split(',').collect();
    if groups.len() > 1 && (groups[0].len() > 3 || groups[1..].iter().any(|g| g.len() != 3)) {
        return None;
    }
    let whole = Exact::whole(int(&groups.concat())?);
    part.map_or(Some(whole), |p| whole.add(Exact::new(int(p)?, 10i128.pow(p.len() as u32))?))
}

fn times(w: &str) -> Option<Exact> {
    Some(match w {
        "twice" | "double" | "doubled" | "doubles" => Exact(2, 1),
        "triple" | "tripled" | "triples" | "thrice" => Exact(3, 1),
        "half" | "halves" => Exact(1, 2),
        "dozen" => Exact(12, 1),
        _ => return None,
    })
}

fn part(w: &str) -> Option<i128> {
    Some(match w.strip_suffix('s').unwrap_or(w) {
        "third" => 3,
        "quarter" | "fourth" => 4,
        "fifth" => 5,
        "sixth" => 6,
        "eighth" => 8,
        "tenth" => 10,
        _ => return None,
    })
}

fn named(w: &str) -> Option<Exact> {
    Some(match w {
        "dozen" => Exact(12, 1),
        "couple" | "pair" => Exact(2, 1),
        "half" => Exact(1, 2),
        _ if !w.ends_with('s') => Exact(1, part(w)?),
        _ => return None,
    })
}

fn big(w: &str) -> Option<i128> {
    Some(match w {
        "hundred" => 100,
        "thousand" => 1000,
        "million" => 1_000_000,
        _ => return None,
    })
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct Amount {
    at: usize,
    value: Exact,
}

/// Every exact amount in the message, read as in training.
fn amounts(ws: &[String]) -> Option<Vec<Amount>> {
    let g = |k: usize| ws.get(k).map_or("", String::as_str);
    let word = |w: &str| ten(w).or_else(|| small(w));
    let (mut out, mut i) = (vec![], 0);
    while i < ws.len() {
        let (w, mut k) = (g(i), i + 1);
        let mut put = |value, to| {
            out.push(Amount { at: i, value });
            to
        };
        if w == "half" && matches!(g(k), "a" | "of" | "dozen") {
            let j = k + usize::from(matches!(g(k), "a" | "of"));
            if g(j) == "dozen" {
                i = put(Exact(6, 1), j + 1);
                continue;
            }
        }
        if matches!(w, "a" | "one" | "another")
            && let Some(v) = named(g(k))
        {
            i = put(v, i + 2);
            continue;
        }
        if let Some(v) = times(w) {
            i = put(v, i + 1);
            continue;
        }
        let mut n = digits(w);
        if n.is_none()
            && let Some(tens) = ten(w).filter(|_| w != "twenty" || small(w).is_some())
        {
            n = Some(Exact::whole(i128::from(tens)));
            let j = k + usize::from(g(k) == "-");
            if let Some(x) = small(g(j)).filter(|x| (1..10).contains(x)) {
                n = n?.add(Exact::whole(i128::from(x)));
                k = j + 1;
            }
        } else if n.is_none() {
            n = small(w).map(|x| Exact::whole(i128::from(x)));
            if n.is_none() && w == "a" && big(g(k)).is_some() {
                n = Some(Exact(1, 1));
            }
        }
        let Some(mut n) = n else {
            i += 1;
            continue;
        };
        while let Some(by) = big(g(k)) {
            n = n.mul(Exact::whole(by))?;
            k += 1;
            let j = k + usize::from(g(k) == "and");
            if word(g(j)).is_some() {
                let rest = &ws[j..ws.len().min(j + 3)];
                let (more, used) = first(rest)?;
                if more.1 == 1 && more.0 < 1000 {
                    n = n.add(more)?;
                    k = j + used;
                }
            }
        }
        if g(k) == "dozen" {
            n = n.mul(Exact(12, 1))?;
            k += 1;
        } else if let Some(by) = part(g(k)).filter(|_| g(k).ends_with('s') && small(w).is_some()) {
            n = n.div(Exact::whole(by))?;
            k += 1;
        }
        if matches!(g(k), "%" | "percent") {
            n = n.div(Exact(100, 1))?;
            k += 1;
        } else if g(k) == "and" && g(k + 1) == "a" && matches!(g(k + 2), "half" | "quarter") {
            n = n.add(named(g(k + 2))?)?;
            k += 3;
        }
        i = put(n, k);
    }
    Some(out)
}

/// The amount a run of at most three words starts with, and its length.
fn first(ws: &[String]) -> Option<(Exact, usize)> {
    let all = amounts(ws)?;
    let long = (1..=ws.len()).rev().find(|&n| amounts(&ws[..n]).is_some_and(|a| a.len() == 1 && a[0].value == all[0].value));
    // The shortest run with this value, so that a mark after it is not taken.
    let short = (1..=long?).find(|&n| amounts(&ws[..n]).is_some_and(|a| a.len() == 1 && a[0].value == all[0].value))?;
    Some((all[0].value, short))
}

#[derive(Clone, Debug, PartialEq, Eq)]
enum Plan {
    One(usize),
    Two(char, Arc<Plan>, Arc<Plan>),
}

impl Plan {
    fn work(&self, amounts: &[Amount]) -> Option<Exact> {
        match self {
            Self::One(i) => Some(amounts.get(*i)?.value),
            Self::Two(op, a, b) => {
                let (a, b) = (a.work(amounts)?, b.work(amounts)?);
                match op {
                    '+' => a.add(b),
                    '-' => a.sub(b),
                    '*' => a.mul(b),
                    _ => a.div(b),
                }
            }
        }
    }

    /// Nothing but additions.
    fn sums(&self) -> bool {
        match self {
            Self::One(_) => false,
            Self::Two(op, a, b) => *op == '+' && [a, b].iter().all(|p| matches!(***p, Self::One(_)) || p.sums()),
        }
    }

    fn uses(&self, at: usize) -> bool {
        match self {
            Self::One(i) => *i == at,
            Self::Two(_, a, b) => a.uses(at) || b.uses(at),
        }
    }

    fn show(&self, amounts: &[Amount]) -> String {
        match self {
            Self::One(i) => amounts[*i].value.text(),
            Self::Two(op, a, b) => {
                let rank = |op: char| if op == '+' || op == '-' { 0 } else { 1 };
                let side = |p: &Plan, right: bool| {
                    let text = p.show(amounts);
                    match p {
                        Self::Two(o, ..) if rank(*o) < rank(*op) || right && (*op == '-' && rank(*o) == 0 || *op == '/') => format!("({text})"),
                        Self::One(i) if *op != '+' && *op != '-' && text.contains('/') && amounts[*i].value.1 > 1 => format!("({text})"),
                        _ => text,
                    }
                };
                let sign = match op {
                    '*' => '×',
                    '/' => '÷',
                    '-' => '−',
                    o => *o,
                };
                format!("{} {sign} {}", side(a, false), side(b, true))
            }
        }
    }
}

type Found = HashMap<(Exact, char), (f64, Arc<Plan>)>;

/// Every distinct answer, the likeliest first, with its best calculation.
fn readings(need: &[f32], how: &[Vec<[f32; 6]>], amounts: &[Amount]) -> Vec<(f64, Exact, Arc<Plan>)> {
    let n = amounts.len();
    let ln = |p: f32| f64::from(p.clamp(1e-6, 1.0 - 1e-6)).ln();
    let mut best: Vec<Vec<((Exact, char), (f64, Arc<Plan>))>> = vec![vec![]; 1 << n];
    for s in 1usize..1 << n {
        if s.is_power_of_two() {
            let i = s.trailing_zeros() as usize;
            best[s] = vec![((amounts[i].value, ' '), (0.0, Arc::new(Plan::One(i))))];
            continue;
        }
        let mut here: Found = HashMap::new();
        let mut a = (s - 1) & s;
        while a > 0 {
            let b = s ^ a;
            let mut cross = [0f64; 6];
            for i in (0..n).filter(|i| a >> i & 1 == 1) {
                for j in (0..n).filter(|j| b >> j & 1 == 1) {
                    let row = &how[i.min(j)][i.max(j)];
                    let turn = if i < j { [0, 1, 2, 3, 4, 5] } else { [0, 2, 1, 3, 5, 4] };
                    for (c, k) in cross.iter_mut().zip(turn) {
                        *c += ln(row[k]);
                    }
                }
            }
            let mut put = |value: Option<Exact>, op: char, score: f64, x: &Arc<Plan>, y: &Arc<Plan>| {
                if let Some(v) = value.filter(|v| v.0 >= 0)
                    && here.get(&(v, op)).is_none_or(|(old, _)| *old < score)
                {
                    here.insert((v, op), (score, Arc::new(Plan::Two(op, x.clone(), y.clone()))));
                }
            };
            for ((x, p), (sx, tx)) in &best[a] {
                for ((y, q), (sy, ty)) in &best[b] {
                    let base = sx + sy;
                    // One shape for each calculation: a+b-c-d is (a+b)-(c+d).
                    let (sums, products) = (*p != '-' && *q != '-', *p != '/' && *q != '/');
                    // The group with the first amount goes first.
                    if a & s & s.wrapping_neg() != 0 {
                        if sums {
                            put(x.add(*y), '+', base + cross[0], tx, ty);
                        }
                        if products {
                            put(x.mul(*y), '*', base + cross[3], tx, ty);
                        }
                    }
                    if sums {
                        put(x.sub(*y), '-', base + cross[1], tx, ty);
                    }
                    if products {
                        put(x.div(*y), '/', base + cross[4], tx, ty);
                    }
                }
            }
            a = (a - 1) & s;
        }
        let mut rows: Vec<_> = here.into_iter().collect();
        rows.sort_by(|x, y| y.1.0.total_cmp(&x.1.0).then_with(|| (x.0.0.0, x.0.0.1, x.0.1).cmp(&(y.0.0.0, y.0.0.1, y.0.1))));
        rows.truncate(KEEP);
        best[s] = rows;
    }
    let mut out: HashMap<Exact, (f64, Arc<Plan>)> = HashMap::new();
    for (s, rows) in best.into_iter().enumerate().skip(1) {
        let left: f64 = (0..n).map(|i| ln(if s >> i & 1 == 1 { need[i] } else { 1.0 - need[i] })).sum();
        for ((v, _), (score, plan)) in rows {
            let score = score + left;
            if out.get(&v).is_none_or(|(old, _)| *old < score) {
                out.insert(v, (score, plan));
            }
        }
    }
    let mut rows: Vec<_> = out.into_iter().map(|(v, (s, p))| (s, v, p)).collect();
    rows.sort_by(|x, y| y.0.total_cmp(&x.0).then_with(|| (x.1.0, x.1.1).cmp(&(y.1.0, y.1.1))));
    let top = rows.first().map_or(0.0, |r| r.0);
    let all: f64 = rows.iter().map(|r| (r.0 - top).exp()).sum();
    rows.iter_mut().for_each(|r| r.0 = (r.0 - top).exp() / all);
    rows
}

/// One calculation the message may be asking for.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Reading {
    pub(crate) value: String,
    pub(crate) working: String,
    /// Out of a thousand.
    chance: u32,
    plan: Arc<Plan>,
}

impl Reading {
    fn single(&self) -> bool {
        self.working.is_empty()
    }
}

/// What a message was found to ask, the likeliest first.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Story {
    readings: Vec<Reading>,
    /// What was read, so that a later message can change one amount.
    words: Vec<String>,
    amounts: Vec<Amount>,
}

pub(crate) enum Said {
    Answer(String),
    Clarify(String),
}

impl Story {
    fn said(&self) -> Option<Said> {
        let [first, rest @ ..] = &self.readings[..] else {
            return None;
        };
        if rest.is_empty() {
            // One amount, exactly as it was given.
            let how = if first.single() { "You gave that amount.".into() } else { format!("I worked out {}.", first.working) };
            return Some(Said::Answer(format!("That's {}. {how}", first.value)));
        }
        Some(Said::Clarify(format!(
            "I can read that two ways: {} = {}, or {} = {}. Which one did you mean?",
            first.working, first.value, rest[0].working, rest[0].value
        )))
    }

    /// "The second one", or the answer itself, settles a question about two.
    pub(crate) fn choose(&self, raw: &str) -> Option<Self> {
        if self.readings.len() < 2 {
            return None;
        }
        let ws = tokens(raw);
        let has = |list: &str| ws.iter().any(|w| reader::among(list, w));
        let (one, two) = (has("first former"), has("second latter"));
        let at = if one != two && ws.len() < 9 {
            usize::from(two)
        } else {
            let said: Vec<_> = amounts(&ws)?.iter().map(|a| a.value.text()).collect();
            let hits: Vec<_> = (0..2).filter(|&i| said.last() == Some(&self.readings[i].value)).collect();
            *hits.first().filter(|_| hits.len() == 1 && ws.len() < 9)?
        };
        Some(Self { readings: vec![self.readings[at].clone()], ..self.clone() })
    }

    /// "Actually it was 6 eggs", "15, not 12", or "what about 30 cookies?"
    /// changes one amount and works the accepted calculation out again. The
    /// amount to change must be the only one that fits.
    pub(crate) fn corrected(&self, raw: &str) -> Option<Self> {
        let [one] = &self.readings[..] else {
            return None;
        };
        let ws = tokens(raw);
        let has = |list: &str| ws.iter().any(|w| reader::among(list, w));
        let pair = |a: &str, b: &str| ws.windows(2).any(|w| w[0] == a && w[1] == b);
        let cue = has("actually sorry meant instead correction not") || pair("make", "that") || pair("make", "it")
            || ["what", "how"].iter().any(|w| pair(w, "about")) || pair("what", "if");
        if one.single() || !cue || ws.len() > 14 || has("more another extra each every per") {
            return None;
        }
        let said = amounts(&ws)?;
        let only = |fits: &dyn Fn(usize) -> bool| {
            let mut all = (0..self.amounts.len()).filter(|&i| fits(i));
            all.next().filter(|_| all.next().is_none())
        };
        let (at, value) = match &said[..] {
            [new] => {
                let thing = |w: &str| w.strip_suffix('s').unwrap_or(w).to_owned();
                let unit = thing(ws[new.at + 1..].iter().find(|w| w.chars().all(char::is_alphabetic) && amounts(std::slice::from_ref(w)).is_some_and(|a| a.is_empty()))?);
                let next = |i: usize| self.amounts.get(i + 1).map_or(self.words.len(), |a| a.at);
                let near = |i: usize| self.words[self.amounts[i].at + 1..next(i)].iter().take(3).any(|w| thing(w) == unit);
                (only(&near)?, new.value)
            }
            [a, b] => {
                // The old amount is after "not" or "instead of".
                let old_first = ws[..a.at].iter().any(|w| w == "not") || ws[..a.at].windows(2).any(|w| w[0] == "instead" && w[1] == "of");
                let (new, old) = if old_first { (b, a) } else { (a, b) };
                if !has("not instead") {
                    return None;
                }
                (only(&|i| self.amounts[i].value == old.value)?, new.value)
            }
            _ => return None,
        };
        if !one.plan.uses(at) || self.amounts[at].value == value {
            return None;
        }
        let mut amounts = self.amounts.clone();
        amounts[at].value = value;
        let result = one.plan.work(&amounts).filter(|v| v.0 >= 0)?;
        let new = Reading { value: result.text(), working: one.plan.show(&amounts), ..one.clone() };
        Some(Self { readings: vec![new], words: self.words.clone(), amounts })
    }

    pub(crate) fn explanation(&self) -> Option<String> {
        let [one] = &self.readings[..] else {
            return None;
        };
        Some(if one.single() {
            format!("I took {} from what you told me.", one.value)
        } else {
            format!("I read the amounts as {}, which is {}.", one.working, one.value)
        })
    }

    pub(crate) fn settled(&self) -> Option<String> {
        self.said().and_then(|s| if let Said::Answer(x) = s { Some(x) } else { None })
    }

    pub(crate) fn evidence_json(&self) -> String {
        let mut out = String::from("[");
        for (i, r) in self.readings.iter().enumerate() {
            let _ = write!(
                out,
                r#"{}{{"working":"{}","value":"{}","chance":{}}}"#,
                if i > 0 { "," } else { "" },
                r.working,
                r.value,
                r.chance
            );
        }
        out + "]"
    }
}

/// The trained judges, loaded when a story first needs them, and what they
/// last read. The interfaces replay a chat, so old messages come again.
pub(crate) struct Stories {
    path: PathBuf,
    judges: OnceLock<Option<Judges>>,
    recent: Mutex<HashMap<String, Vec<Reading>>>,
}

impl Stories {
    pub(crate) fn beside(dictionary: &Path) -> Self {
        Self { path: dictionary.with_file_name(STORIES), judges: OnceLock::new(), recent: Mutex::default() }
    }

    /// All readings of a text that has at least two amounts.
    fn read(&self, text: &str) -> Vec<Reading> {
        let ws = tokens(text);
        let Some(found) = amounts(&ws).filter(|a| (2..=MOST).contains(&a.len()) && ws.len() <= 150 && !skips_days(&ws) && !takes_back(&ws)) else {
            return vec![];
        };
        let Some(judges) = self.judges.get_or_init(|| Judges::load(&self.path)) else {
            return vec![];
        };
        if let Some(known) = self.recent.lock().unwrap().get(text) {
            return known.clone();
        }
        let shapes: Vec<_> = ws
            .iter()
            .enumerate()
            .map(|(i, w)| {
                let mut shape = reader::shape(w, true);
                shape[9] = f32::from(u8::from(found.iter().any(|a| a.at == i)));
                shape
            })
            .collect();
        let at: Vec<_> = found.iter().map(|a| a.at).collect();
        let out: Vec<_> = judges.read(&ws, &shapes, &at).map_or_else(Vec::new, |(can, need, how)| {
            let mut rows = readings(&need, &how, &found);
            if rows.first().is_some_and(|(_, _, plan)| oversums(text, &ws, &found, plan)) {
                return vec![];
            }
            rows.truncate(4);
            rows.iter()
                .map(|(p, v, plan)| Reading {
                    value: v.text(),
                    // Empty when the question asks for one amount as given.
                    working: if matches!(**plan, Plan::Two(..)) { plan.show(&found) } else { String::new() },
                    chance: (1000.0 * p * f64::from(can)).round() as u32,
                    plan: plan.clone(),
                })
                .collect()
        });
        let mut recent = self.recent.lock().unwrap();
        if recent.len() >= 256 {
            recent.clear();
        }
        recent.insert(text.to_owned(), out.clone());
        out
    }

    /// The answer to a question, read alone and then with what was said just
    /// before it. A message without an amount may still change what the others
    /// mean, and only amounts are judged here, so it is never joined over.
    pub(crate) fn step(&self, turns: &[&str]) -> Option<(Story, Said)> {
        let (last, before) = turns.split_last()?;
        if !asks(last) {
            return None;
        }
        let from = before.iter().rposition(|t| asks(t)).map_or(0, |i| i + 1).max(before.len().saturating_sub(3));
        let counted = |t: &&str| amounts(&tokens(t)).is_some_and(|a| !a.is_empty());
        let joined = (from < before.len() && before[from..].iter().all(counted)).then(|| turns[from..].join(" "));
        [Some((*last).to_owned()), joined].into_iter().flatten().find_map(|text| {
            let rows = self.read(&text);
            let (top, next) = (rows.first()?, rows.get(1));
            let part = |r: &Reading| f64::from(r.chance) / 1000.0;
            let words = tokens(&text);
            let amounts = amounts(&words)?;
            let story = if part(top) >= SURE {
                Story { readings: vec![top.clone()], words, amounts }
            } else {
                let next = next.filter(|n| !n.single() && !top.single() && part(top) + part(n) >= EITHER && part(n) >= RIVAL)?;
                Story { readings: vec![top.clone(), next.clone()], words, amounts }
            };
            let said = story.said()?;
            Some((story, said))
        })
    }
}

/// "Every third day off" and "weekdays, 20 a day" hold a number that no
/// amount here stands for, so every calculation would leave it out.
fn skips_days(ws: &[String]) -> bool {
    let nth = |w: &str| reader::among("other second third fourth fifth sixth seventh eighth ninth tenth", w);
    let has = |list: &str| ws.iter().any(|w| reader::among(list, w));
    ws.windows(2).any(|w| w[0] == "every" && nth(&w[1]))
        || ws.windows(3).any(|w| w[0] == "every" && matches!(w[2].as_str(), "st" | "nd" | "rd" | "th"))
        || has("weekend weekends weekday weekdays") && (has("daily") || ws.windows(2).any(|w| matches!(w[0].as_str(), "a" | "per" | "each" | "every") && w[1] == "day"))
}

/// "It's 4, not 6": one of the amounts was withdrawn.
fn takes_back(ws: &[String]) -> bool {
    ws.iter().enumerate().any(|(i, w)| w == "correction" || w == "not" && amounts(&ws[i + 1..ws.len().min(i + 2)]).is_some_and(|a| !a.is_empty()))
}

/// Words that open a sentence or are no one's name.
const PLAIN: &str = "how what when where who which the a an i my our we he she they it if in on at after before then now so and but \
    each every monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september \
    october november december actually later also total french italian yes no one two three four five six seven eight nine ten there \
    this that today yesterday tomorrow between from for his her their count can could would please is are does did do has have out of \
    just only";

fn names(text: &str) -> HashSet<String> {
    text.split(|c: char| !c.is_alphabetic() && c != '\'' && c != '\u{2019}')
        .map(|w| w.trim_end_matches("'s").trim_end_matches("\u{2019}s").trim_matches(['\'', '\u{2019}']))
        .filter(|w| w.len() > 1 && w.starts_with(char::is_uppercase) && w[1..].chars().all(char::is_lowercase))
        .map(str::to_lowercase)
        .filter(|w| !reader::among(PLAIN, w))
        .collect()
}

/// The last sentence that asks, and everything else.
fn question(text: &str) -> (&str, String) {
    let ends: Vec<_> = text.char_indices().filter(|&(i, c)| matches!(c, '.' | '!' | '?') && text[i + 1..].chars().next().is_none_or(char::is_whitespace)).map(|(i, _)| i + 1).collect();
    let (mut from, mut all) = (0, vec![]);
    for to in ends {
        all.push(&text[from..to]);
        from = to;
    }
    if !text[from..].trim().is_empty() {
        all.push(&text[from..]);
    }
    let at = all.iter().rposition(|s| s.contains('?')).unwrap_or(all.len().saturating_sub(1));
    let ask = all.get(at).copied().unwrap_or("");
    (ask, all.iter().enumerate().filter(|(i, _)| *i != at).map(|(_, s)| *s).collect::<Vec<_>>().join(" "))
}

/// Mostly a plain sum the words do not support. Each case was measured on authors
/// the networks never saw, and stopped no confident right answer (ADR 0234).
fn oversums(text: &str, ws: &[String], amounts: &[Amount], plan: &Plan) -> bool {
    let (ask, story) = question(text);
    let (ask_ws, story_ws) = (tokens(ask), tokens(&story));
    // "How much will my brother have?" when no brother was mentioned.
    let stranger = |w: &[String]| {
        reader::among("did does do has have will can is are", &w[0]) && reader::among("my your his her their", &w[1])
            && !story.to_lowercase().contains(w[2].strip_suffix('s').unwrap_or(&w[2]))
    };
    if !story_ws.is_empty() && ask_ws.windows(3).any(stranger) {
        return true;
    }
    if !plan.sums() {
        return false;
    }
    // "7 crayons, 2 erasers and a ruler": one more thing, with no amount.
    let end = |k: usize| ws.get(k).is_none_or(|w| matches!(w.as_str(), "," | "." | "?" | "!" | "and"));
    let single = |i: usize| {
        i > 0 && matches!(ws[i].as_str(), "a" | "an") && matches!(ws[i - 1].as_str(), "," | "and")
            && !amounts.iter().any(|a| a.at == i) && !ws.get(i + 1).is_some_and(|w| reader::among("couple pair few lot bit", w)) && (end(i + 2) || end(i + 3))
    };
    if (0..ws.len()).any(single) {
        return true;
    }
    let has = |ws: &[String], list: &str| ws.iter().any(|w| reader::among(list, w));
    if has(&ask_ws, "total altogether all both together combined overall everyone they between") {
        return false;
    }
    let passed = has(&story_ws, "more less fewer times twice half another extra add adds added give gives gave traded joined him her them")
        || story_ws.windows(2).any(|w| matches!(w[0].as_str(), "pick" | "picks" | "picked") && w[1] == "up");
    if !passed {
        // "Pervel won 8 boxes and Kalno won 19. How many does Kalno have?"
        let asked = names(ask);
        if asked.len() == 1 && names(&story).difference(&asked).next().is_some() {
            return true;
        }
        // "I bought 9 lemons and 4 limes. How many limes did my sister get?"
        if ask_ws.windows(2).any(|w| w[0] == "how" && w[1] == "many")
            && ask_ws.windows(3).any(|w| reader::among("did does do has have", &w[0]) && reader::among("my your his her the", &w[1]) && w[2].chars().all(char::is_alphabetic))
        {
            return true;
        }
    }
    // "The red box has 9 pens, the blue box has 4. How many boxes?"
    let stem = |w: &str| w.strip_suffix("es").or_else(|| w.strip_suffix('s')).unwrap_or(w).to_owned();
    let Some(k) = ws.windows(2).rposition(|w| w[0] == "how" && w[1] == "many").map(|k| k + 2) else {
        return false;
    };
    let k = k + usize::from(ws.get(k).is_some_and(|w| reader::among("more fewer other different", w)));
    let Some(thing) = ws.get(k).filter(|w| w.chars().all(char::is_alphabetic)).map(|w| stem(w)) else {
        return false;
    };
    let same = |i: usize| i != k && stem(&ws[i]) == thing;
    (0..ws.len()).any(same) && !amounts.iter().any(|a| (a.at + 1..ws.len().min(a.at + 5)).any(same))
}

/// A question, or an order to work something out.
fn asks(text: &str) -> bool {
    let ws = tokens(text);
    ws.iter().any(|w| w == "?")
        || ws.windows(2).any(|w| w[0] == "how" && matches!(w[1].as_str(), "many" | "much" | "far" | "long" | "old" | "tall"))
        || ws.iter().any(|w| matches!(w.as_str(), "find" | "calculate" | "determine"))
}

#[cfg(test)]
mod tests {
    use super::*;

    fn values(text: &str) -> Vec<String> {
        amounts(&tokens(text)).unwrap().iter().map(|a| a.value.text()).collect()
    }

    #[test]
    fn amounts_match_training() {
        assert_eq!(
            values(
                "half a dozen eggs, two thirds of 1,200, twenty-three, two hundred and five, a third, 15%, 2 and a half, \
                 one half, 3 dozen, $4.50, a hundred, one thousand two hundred"
            ),
            ["6", "2/3", "1200", "23", "205", "1/3", "0.15", "2.5", "0.5", "36", "4.5", "100", "1200"]
        );
    }

    #[test]
    fn answers_compete_and_working_is_shown() {
        let found: Vec<_> = [5, 8, 10].iter().zip(0..).map(|(&n, at)| Amount { at, value: Exact::whole(n) }).collect();
        let sure = |k: usize| {
            let mut row = [0.01; 6];
            row[k] = 0.95;
            row
        };
        let none = [0.0; 6];
        let how = vec![vec![none, sure(3), sure(1)], vec![none, none, sure(1)], vec![none; 3]];
        let rows = readings(&[0.99, 0.99, 0.98], &how, &found);
        assert_eq!((rows[0].1.text(), rows[0].2.show(&found)), ("30".into(), "5 × 8 − 10".into()));
        assert!(rows[0].0 > 0.8);
        let rows = readings(&[0.99, 0.99, 0.02], &how, &found);
        assert_eq!(rows[0].1.text(), "40");
    }

    #[test]
    fn a_choice_settles_two_readings() {
        let one = |value: &str| Reading { value: value.into(), working: "w".into(), chance: 450, plan: Arc::new(Plan::One(0)) };
        let story = Story { readings: vec![one("30"), one("12")], ..Story::default() };
        assert_eq!(story.choose("the second one").unwrap().readings[0].value, "12");
        assert_eq!(story.choose("I meant 30").unwrap().readings[0].value, "30");
        assert!(story.choose("I bought 7 more").is_none());
    }

    #[test]
    fn a_correction_changes_one_amount() {
        let words = tokens("A tray holds 12 rolls. I baked 4 trays and dropped 5 rolls. How many are left?");
        let found = amounts(&words).unwrap();
        let two = |op, a, b| Arc::new(Plan::Two(op, a, b));
        let one = |i| Arc::new(Plan::One(i));
        let plan = two('-', two('*', one(0), one(1)), one(2));
        let first = Reading { value: "43".into(), working: plan.show(&found), chance: 950, plan };
        let story = Story { readings: vec![first], words, amounts: found };
        let now = |raw: &str| story.corrected(raw).map(|s| s.readings[0].value.clone());
        assert_eq!(now("Actually it was 6 trays."), Some("67".into()));
        assert_eq!(now("sorry, 3 not 5"), Some("45".into()));
        assert_eq!(now("what if I baked two trays?"), Some("19".into()));
        // "Rolls" fits two amounts, and the rest are not corrections.
        assert_eq!(now("Actually it was 6 rolls."), None);
        assert_eq!(now("I baked 6 trays."), None);
        assert_eq!(now("Actually I baked 6 more trays."), None);
        assert_eq!(now("Actually, I have 6 cats."), None);
    }

    #[test]
    fn days_off_are_left_to_the_rate_reader() {
        let skips = |t: &str| skips_days(&tokens(t));
        assert!(skips("24 muffins a day, none every third day. How many in 30 days?"));
        assert!(skips("I run 5 km every 2nd day. How far in 10 days?"));
        assert!(skips("20 pages a day on weekdays. How many in 3 weeks?"));
        assert!(!skips("I walk 3 km every day. How far in 6 days?"));
        assert!(!skips("On the weekend I sold 5 pies and 3 cakes. How many in all?"));
    }

    #[test]
    fn a_sum_needs_support() {
        let over = |text: &str| {
            let ws = tokens(text);
            let found = amounts(&ws).unwrap();
            let plan = (1..found.len()).fold(Plan::One(0), |p, i| Plan::Two('+', Arc::new(p), Arc::new(Plan::One(i))));
            oversums(text, &ws, &found, &plan)
        };
        assert!(over("Pia won 8 boxes and Ravi won 19 boxes. How many boxes does Ravi have?"));
        assert!(over("I bought 9 lemons and 4 limes. How many limes did my sister get?"));
        assert!(over("The red box has 9 pens, the blue box has 4 pens. How many boxes do I have?"));
        assert!(over("We took in seven puppies, four kittens, and a rabbit. How many animals?"));
        assert!(!over("Pia had 8 boxes. Ravi gave her 19 boxes. How many boxes does Pia have?"));
        assert!(!over("Pia won 8 boxes and Ravi won 19. How many boxes did they win?"));
        assert!(!over("I sold 5 pies and 3 cakes. How much did I sell in total?"));
        assert!(!over("There are 9 pens in the red box and 4 pens in the blue one. How many pens are there?"));
        assert!(takes_back(&tokens("It's 4 chisels, not 6.")) && !takes_back(&tokens("I did not buy 6.")));
    }
}
