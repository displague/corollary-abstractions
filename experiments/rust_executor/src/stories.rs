//! Works out what a story with several amounts asks for (ADR 0234).
//!
//! One read of the message says how likely each amount is needed and how each
//! pair combines. Those judgments allow many calculations. Every one is built
//! here and worked out exactly, and they compete by their answers: different
//! calculations with one answer support each other. A clear winner is given
//! with its working. Two close ones become a question that names both.
//!
//! A second reader built on another core may stand beside the first (ADR 0245).
//! Then an answer needs both, and what they disagree on is asked about.
use crate::{
    encoder::Judges,
    models::Model,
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
/// How sure each of two readers must be of the answer they share.
const BOTH: f64 = 0.85;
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

    /// Nothing but multiplications.
    fn product(&self) -> bool {
        match self {
            Self::One(_) => false,
            Self::Two(op, a, b) => *op == '*' && [a, b].iter().all(|p| matches!(***p, Self::One(_)) || p.product()),
        }
    }

    fn multiplies(&self) -> bool {
        matches!(self, Self::Two(op, a, b) if *op == '*' || a.multiplies() || b.multiplies())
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

    fn part(&self) -> f64 {
        f64::from(self.chance) / 1000.0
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
        let cue = has("actually sorry meant instead correction not now realistically recounted rechecked misremembered turns turned only wait oops \
                       wrong really make let's lets no hmm says misread")
            || ["what", "how"].iter().any(|w| pair(w, "about")) || pair("what", "if");
        let adds = has("another extra every also too plus else undo") || has("more") && !pair("more", "like");
        if one.single() || !cue || adds || ws.len() > 22 {
            return None;
        }
        let said = amounts(&ws)?;
        let (at, value) = match &said[..] {
            [new] => {
                let new_near = near(&ws, &said, 0);
                let mut fit: Vec<_> = (0..self.amounts.len()).map(|i| (alike(&new_near, &ws, &near(&self.words, &self.amounts, i)), i)).collect();
                fit.sort_by(|a, b| b.cmp(a));
                if fit[0].0 == 0 || fit.get(1).is_some_and(|f| f.0 == fit[0].0) {
                    return None;
                }
                (fit[0].1, new.value)
            }
            [a, b] => {
                // The old amount is after "not" or "instead of".
                let old_first = ws[..a.at].iter().any(|w| w == "not") || ws[..a.at].windows(2).any(|w| w[0] == "instead" && w[1] == "of");
                let (new, old) = if old_first { (b, a) } else { (a, b) };
                if !has("not instead") {
                    return None;
                }
                let mut fits = (0..self.amounts.len()).filter(|&i| self.amounts[i].value == old.value);
                (fits.next().filter(|_| fits.next().is_none())?, new.value)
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

    /// How sure the judges are of the likeliest reading, out of a thousand.
    pub(crate) fn sure(&self) -> u32 {
        self.readings.first().map_or(0, |r| r.chance)
    }

    /// The amounts that reading needs.
    pub(crate) fn uses(&self) -> Vec<String> {
        let Some(first) = self.readings.first() else {
            return vec![];
        };
        let needed = self.amounts.iter().enumerate().filter(|(i, _)| first.plan.uses(*i));
        needed.map(|(_, a)| a.value.text()).collect()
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

/// What one text may mean, and how sure its first reading must be.
#[derive(Clone, Default)]
struct Read {
    rows: Vec<Reading>,
    sure: f64,
}

/// The trained judges, loaded when a story first needs them, and what they
/// last read. The interfaces replay a chat, so old messages come again.
pub(crate) struct Stories {
    path: PathBuf,
    judges: OnceLock<Option<Judges>>,
    second: OnceLock<Option<Judges>>,
    recent: Mutex<HashMap<String, Read>>,
}

impl Stories {
    pub(crate) fn beside(dictionary: &Path) -> Self {
        Self { path: dictionary.with_file_name(Model::of("stories").file), judges: OnceLock::new(), second: OnceLock::new(), recent: Mutex::default() }
    }

    /// All readings of a text that has at least two amounts.
    fn read(&self, text: &str) -> Read {
        let ws = tokens(text);
        let Some(found) = amounts(&ws).filter(|a| (2..=MOST).contains(&a.len()) && ws.len() <= 150 && !skips_days(&ws) && !takes_back(&ws)) else {
            return Read::default();
        };
        let Some(judges) = self.judges.get_or_init(|| Judges::load("stories", &self.path)) else {
            return Read::default();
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
        let see = |judges: &Judges| -> Vec<Reading> {
            let Some((can, need, how)) = judges.read(&ws, &shapes, &at) else {
                return vec![];
            };
            let mut rows = readings(&need, &how, &found);
            if rows.first().is_some_and(|(_, _, plan)| strays(&ws, &found, plan) || oversums(text, &ws, &found, plan)) {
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
        };
        let rows = see(judges);
        // Below this the second reader could not bring an answer or a question.
        let hope = rows.iter().map(Reading::part).sum::<f64>() >= 2.0 * EITHER - 1.0;
        let second = || self.second.get_or_init(|| Judges::load("second", &self.path.with_file_name(Model::of("second").file)));
        let out = match hope.then(second) {
            Some(Some(second)) => together(&rows, &see(second)),
            _ => Read { rows, sure: SURE },
        };
        let mut recent = self.recent.lock().unwrap();
        if recent.len() >= 256 {
            recent.clear();
        }
        recent.insert(text.to_owned(), out.clone());
        out
    }

    /// The answer when one message tells the whole story, if it is sure and
    /// is not the number already given. Readers of lists and reports were
    /// built for facts told over several messages. On two authors the
    /// networks never saw, this was right 11 times and they were 3.
    pub(crate) fn instead(&self, text: &str, given: &str) -> Option<(Story, Said)> {
        let given = given.split("that's ").nth(1).and_then(|t| amounts(&tokens(t))).and_then(|a| Some(a.first()?.value.text()));
        self.step(&[text]).filter(|(story, said)| matches!(said, Said::Answer(_)) && Some(&story.readings[0].value) != given.as_ref())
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
            let Read { rows, sure } = self.read(&text);
            let (top, next) = (rows.first()?, rows.get(1));
            let words = tokens(&text);
            let amounts = amounts(&words)?;
            // Two people who trade baskets end up with each other's, not with both.
            if amounts.len() == 2 && top.working.contains('+') && words.iter().any(|w| reader::among("trade trades traded swap swaps swapped exchange exchanges exchanged", w)) {
                return None;
            }
            let story = if top.part() >= sure {
                Story { readings: vec![top.clone()], words, amounts }
            } else {
                let next = next.filter(|n| wants_amount(last) && !n.single() && !top.single() && top.part() + n.part() >= EITHER && n.part() >= RIVAL)?;
                Story { readings: vec![top.clone(), next.clone()], words, amounts }
            };
            let said = story.said()?;
            Some((story, said))
        })
    }
}

/// Two readers' views of one text. An answer they share is as sure as the less
/// sure of them. Otherwise each answer has the mean of its two chances, and no
/// chance is enough to give it alone.
fn together(a: &[Reading], b: &[Reading]) -> Read {
    if let (Some(x), Some(y)) = (a.first(), b.first())
        && x.value == y.value
        && x.part().min(y.part()) >= BOTH
    {
        return Read { rows: vec![Reading { chance: x.chance.min(y.chance), ..x.clone() }], sure: BOTH };
    }
    let mut rows: Vec<Reading> = a.to_vec();
    for r in b {
        match rows.iter_mut().find(|x| x.value == r.value) {
            Some(x) => x.chance += r.chance,
            None => rows.push(r.clone()),
        }
    }
    rows.iter_mut().for_each(|r| r.chance /= 2);
    rows.sort_by_key(|r| std::cmp::Reverse(r.chance));
    Read { rows, sure: f64::INFINITY }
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

/// The words that say what an amount is of. `unit` is the first after it, and
/// `rate` is true for "17 an hour".
struct Near {
    unit: Option<String>,
    rate: bool,
    words: HashSet<String>,
}

fn stem(w: &str) -> String {
    let short = ["ing", "ed", "es", "s", "e"].iter().find_map(|end| w.strip_suffix(end).filter(|x| x.len() > 1));
    short.unwrap_or(w).to_owned()
}

fn told(w: &str) -> bool {
    w.starts_with(char::is_alphabetic)
        && !reader::among("a an the and of it was is are be i i'm we he she they you my our his her their to in on at for with that this there \
                           had have has got get so but then than just only now actually sorry if what how about not meant make made instead \
                           half quarter dozen hundred thousand really one two each apiece", w)
        && small(w).is_none() && ten(w).is_none()
}

fn near(ws: &[String], amounts: &[Amount], i: usize) -> Near {
    let stop = |w: &String| matches!(w.as_str(), "." | "," | "?" | "!" | ";" | ":" | "but" | "then");
    let (at, next) = (amounts[i].at, amounts.get(i + 1).map_or(ws.len(), |a| a.at));
    // "And" ends what an amount is of, but not "two and a half".
    let ends = |k: usize| stop(&ws[k]) || ws[k] == "and" && ws.get(k + 1).is_none_or(|w| w != "a");
    let after: Vec<_> = (at + 1..next).take_while(|&k| !ends(k)).collect();
    let first = after.iter().position(|&k| told(&ws[k]));
    let mut words: HashSet<_> = after.iter().map(|&k| &ws[k]).filter(|w| told(w)).take(3).map(|w| stem(w)).collect();
    let from = if i > 0 { amounts[i - 1].at + 1 } else { 0 };
    words.extend((from..at).rev().take_while(|&k| !ends(k)).take(4).map(|k| &ws[k]).filter(|w| told(w)).map(|w| stem(w)));
    Near {
        unit: first.filter(|&n| n < 4).map(|n| stem(&ws[after[n]])),
        rate: first.is_some_and(|n| n > 0 && matches!(ws[after[n - 1]].as_str(), "a" | "an")) || after.first().is_some_and(|&k| ws[k] == "per")
            || after.iter().take(2).any(|&k| reader::among("each apiece", &ws[k])),
        words,
    }
}

/// How well a new amount fits an old one. The rest of the message counts
/// too: "the trip got cheaper, it's 2600".
fn alike(new: &Near, ws: &[String], old: &Near) -> usize {
    let unit = new.unit.is_some() && new.unit == old.unit;
    // "$9 a bag" is a price, not a number of bags.
    if unit && new.rate != old.rate {
        return 0;
    }
    let rest = ws.iter().filter(|w| told(w)).map(|w| stem(w)).collect::<HashSet<_>>();
    4 * usize::from(unit) + 3 * usize::from(new.rate && old.rate) + rest.intersection(&old.words).count()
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

/// Is the question about something the story does not say? The networks saw
/// few such questions, so these are plain rules. On two authors the networks
/// never saw, all of them together stopped at most 5 of 615 confident right
/// answers (ADR 0234).
fn strays(ws: &[String], amounts: &[Amount], plan: &Plan) -> bool {
    let many: Vec<_> = (0..ws.len().saturating_sub(1)).filter(|&i| ws[i] == "how" && ws[i + 1] == "many").collect();
    let count = |i: usize| amounts.iter().any(|a| a.at == i);
    let is = |list: &str, w: &String| reader::among(list, w);
    if many.len() > 1 {
        return true;
    }
    let stop = |w: &String| matches!(w.as_str(), "." | "!" | "?");
    let full = |k: usize| stop(&ws[k]) && k + 1 < ws.len();
    let start = many.first().copied().unwrap_or_else(|| (0..ws.len()).rev().find(|&k| full(k)).map_or(0, |k| k + 1));
    // "Can you remember that?", or a report with a question mark after it.
    if many.is_empty() {
        let open = &ws[start..];
        let asks = open.iter().any(|w| {
            is("how what total altogether count many much left sum remain remaining find now change cost all per each more", w) || w.starts_with("how") || w.starts_with("what")
        });
        let talk = open.len() > 1 && is("can could will would do are", &open[0]) && is("you we i", &open[1]);
        if !asks && (talk || start == 0) {
            return true;
        }
    }
    let (ask, story) = (&ws[start..], &ws[..start]);
    if story.is_empty() {
        return false;
    }
    let known: HashSet<_> = story.iter().map(|w| stem(w)).collect();
    let pair = |ws: &[String], a: &str, b: &str| ws.windows(2).any(|w| is(a, &w[0]) && is(b, &w[1]));
    // "How many did you pack?" when only I packed.
    if pair(ask, "did do have can will", "you") && !story.iter().any(|w| w.starts_with("you")) {
        return true;
    }
    // "How many did I buy?" when nobody bought, or it was not us.
    if let Some(w) = ask.windows(3).find(|w| w[0] == "did" && matches!(w[1].as_str(), "i" | "we")) {
        let own = story.iter().any(|w| is("i we my our i'm we're i've we've", w));
        let act = story.windows(2).any(|w| is("i we", &w[0]) && ["ed", "ght", "ut", "ck"].iter().any(|e| w[1].ends_with(e)));
        let new = !known.contains(&stem(&w[2])) && !is("have get need make buy spend use start begin end do", &w[2]);
        if !own || act && new && (plan.sums() || plan.product()) {
            return true;
        }
    }
    // "I did not put 2 clips in each", "9 trays without 6 tarts".
    let denied = (0..story.len()).any(|i| {
        let reach = match story[i].as_str() {
            "without" | "never" => 3,
            "not" if i > 0 && is("did do does have has had", &story[i - 1]) => story.len(),
            "didn't" | "don't" | "doesn't" | "haven't" | "hasn't" | "hadn't" => story.len(),
            _ => 0,
        };
        (i + 1..story.len()).take(reach).take_while(|&k| !matches!(story[k].as_str(), "." | "," | "?" | "!" | ";" | "but")).any(count)
    });
    if denied {
        return true;
    }
    if !plan.multiplies() {
        return false;
    }
    // From here on the answer multiplies.
    if story.iter().any(|w| is("altogether shared", w)) || pair(story, "in", "all total") || pair(story, "between", "them") {
        return true;
    }
    let cue = |w: &String| is("each every per a an of times twice double triple half apiece at for with by x average averages averaging all $ £ € % /", w);
    if !ws.iter().any(cue) {
        return true;
    }
    let Some(&at) = many.first() else {
        return false;
    };
    let named: Vec<_> = ws[at + 2..].iter().take_while(|w| {
        w.starts_with(char::is_alphabetic) && !is("did does do are were is was in of will have had has left can could should would on at to from for he she they we i you it be if there \
             altogether total per each now still my the a an more fewer than", w)
    }).take(4).collect();
    let after = at + 2 + named.len();
    // "How many apples per box?" has its answer in the story already.
    if ws.get(after).is_some_and(|w| is("per each", w)) || ws.get(after).is_some_and(|w| is("in on", w)) && ws.get(after + 1).is_some_and(|w| w == "each") {
        return plan.product();
    }
    let named: Vec<_> = named.into_iter().filter(|w| !is("other different whole full extra new", w)).collect();
    let Some(thing) = named.last().map(|w| stem(w)) else {
        return false;
    };
    // "7 brass pins in each of 12 boxes. How many steel pins?"
    if named.len() == 2 && known.contains(&thing) && !known.contains(&stem(named[0])) {
        return true;
    }
    if !plan.product() {
        return false;
    }
    // "How many labels?" when there were only tarts and trays.
    if named.len() == 1 && !known.contains(&thing) && !is("things items people times", named[0]) {
        return true;
    }
    // "Three vans each carry four boxes. How many vans?"
    let [first, second] = amounts else {
        return false;
    };
    let word = |k: usize| ws.get(k).map(|w| stem(w));
    word(first.at + 1) == Some(thing.clone())
        && ws.get(first.at + 2).is_some_and(|w| is("each every", w))
        && word(second.at + 1) != Some(thing)
}

const PLACES: &str = "in on at from inside under";

/// "5 pins and 8 clips. How many pins?" is not both together.
fn one_kind(ask: &[String], story: &[String]) -> bool {
    let Some(at) = ask.windows(2).position(|w| w[0] == "how" && w[1] == "many") else {
        return false;
    };
    let Some(thing) = ask[at + 2..].iter().take_while(|w| told(w) && !reader::among("do does did will can could should are were there", w)).last().map(|w| stem(w)) else {
        return false;
    };
    let Some([a, b]) = amounts(story).and_then(|a| <[Amount; 2]>::try_from(a).ok()) else {
        return false;
    };
    let after = |from: usize, to: usize| story[from + 1..to].iter().take(3).map(|w| stem(w)).collect::<Vec<_>>();
    let (first, second) = (after(a.at, b.at), after(b.at, story.len()));
    let of = |near: &[String]| near.iter().take(2).any(|w| *w == thing);
    let other = |near: &[String], next: usize| !near.contains(&thing) && near.first().is_some_and(|_| told(&story[next]) && !reader::among(PLACES, &story[next]))
        && !near.iter().any(|w| w == "on");
    of(&first) && other(&second, b.at + 1) || of(&second) && other(&first, a.at + 1)
}

/// "6 in the drawer and 8 in the cupboard. How many in the cupboard?"
fn one_place(ask: &[String], story: &[String]) -> bool {
    let spots: Vec<_> = ask.windows(3).filter(|w| reader::among(PLACES, &w[0]) && reader::among("the my our his her", &w[1])).map(|w| stem(&w[2])).collect();
    let ([spot], Some([a, b])) = (&spots[..], amounts(story).and_then(|a| <[Amount; 2]>::try_from(a).ok())) else {
        return false;
    };
    let at: Vec<_> = (0..story.len()).filter(|&i| stem(&story[i]) == *spot).collect();
    let placed = |from: usize, to: usize| story[from..to].iter().any(|w| reader::among(PLACES, w));
    matches!(at[..], [k] if k > b.at && placed(a.at, b.at) || k > a.at && k < b.at && placed(b.at, story.len()))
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
    if !passed && (one_kind(&ask_ws, &story_ws) || one_place(&ask_ws, &story_ws)) {
        return true;
    }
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

/// "Why?" after a story asks for no amount, so it is not offered two.
fn wants_amount(text: &str) -> bool {
    let ws = tokens(text);
    amounts(&ws).is_some_and(|a| !a.is_empty())
        || ws.iter().any(|w| reader::among("how what what's which many much total altogether together left sum remain remaining cost find calculate determine", w))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_a_request_for_an_amount_is_offered_two() {
        for text in ["Why?", "Really?", "Can you explain?"] {
            assert!(!wants_amount(text), "{text}");
        }
        for text in ["How many are left?", "What's the total?", "And altogether?", "Did Pia sell 4 of 9 pies?"] {
            assert!(wants_amount(text), "{text}");
        }
    }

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
    fn two_readers_answer_together_or_ask() {
        let one = |value: &str, chance| Reading { value: value.into(), working: "w".into(), chance, plan: Arc::new(Plan::One(0)) };
        let seen = |a: &[Reading], b: &[Reading]| {
            let read = together(a, b);
            (read.rows[0].part() >= read.sure, read.rows.iter().map(|r| (r.value.clone(), r.chance)).collect::<Vec<_>>())
        };
        assert_eq!(seen(&[one("30", 990)], &[one("30", 860)]), (true, vec![("30".into(), 860)]));
        assert!(!seen(&[one("30", 990)], &[one("30", 840)]).0);
        let (answers, rows) = seen(&[one("30", 960), one("12", 20)], &[one("12", 900), one("30", 60)]);
        assert_eq!((answers, rows), (false, vec![("30".into(), 510), ("12".into(), 460)]));
        assert!(!seen(&[one("30", 1000)], &[]).0);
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
        assert_eq!(now("hmm, turns out I dropped seven"), Some("41".into()));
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
        assert!(over("There are 6 lemons in the drawer and 8 in the cupboard. How many lemons are in the cupboard?"));
        assert!(over("The box contains 5 pins and 8 clips. How many pins are in the box?"));
        assert!(!over("There are 14 straight pieces and 22 curved ones. How many pieces?"));
        assert!(!over("There are 6 lemons in the drawer and 8 in the cupboard. How many lemons are there?"));
        assert!(!over("Pia had 8 boxes. Ravi gave her 19 boxes. How many boxes does Pia have?"));
        assert!(!over("Pia won 8 boxes and Ravi won 19. How many boxes did they win?"));
        assert!(!over("I sold 5 pies and 3 cakes. How much did I sell in total?"));
        assert!(!over("There are 9 pens in the red box and 4 pens in the blue one. How many pens are there?"));
        assert!(takes_back(&tokens("It's 4 chisels, not 6.")) && !takes_back(&tokens("I did not buy 6.")));
    }

    #[test]
    fn the_question_must_be_about_the_story() {
        let stray = |text: &str| {
            let ws = tokens(text);
            let found = amounts(&ws).unwrap();
            strays(&ws, &found, &Plan::Two('*', Arc::new(Plan::One(0)), Arc::new(Plan::One(1))))
        };
        for text in [
            "I placed 7 brass pins in each of 12 boxes. How many steel pins?",
            "I packed 9 trays with 6 tarts on each tray. How many tarts did you pack?",
            "I packed 9 trays with 6 tarts on each tray. How many labels did I pack?",
            "I packed 9 trays with 6 tarts on each tray. How many tarts did I eat?",
            "I packed 9 trays with 6 tarts on each tray. Can you remember that?",
            "I packed 9 trays without 6 tarts on each tray. How many tarts did I pack?",
            "I did not put 2 clips in each of my 5 boxes. How many clips are in my boxes?",
            "Trade three crates for twelve cups?",
            "Three vans each carry four boxes. How many vans are there?",
            "Three vans carry four boxes altogether. How many boxes?",
            "Each of 3 boxes has 4 apples. How many apples per box?",
            "The box contains 5 lemons. The bag holds 8 lemons. How many lemons are in the box?",
            "I packed 9 trays with 6 tarts on each tray. How many tarts? How many trays?",
        ] {
            assert!(stray(text), "{text}");
        }
        for text in [
            "I packed 9 trays with 6 tarts on each tray. How many tarts did I pack?",
            "Each of 3 boxes has 4 apples. How many apples were there?",
            "Three vans each carry four boxes. How many boxes do they carry?",
            "My flight is 3 legs averaging 470 km. What's the total distance?",
            "I earn $17 an hour and worked 22 hours. How much did I make?",
            "I bought 4 packs of 6 rolls. How many rolls do I have now?",
        ] {
            assert!(!stray(text), "{text}");
        }
    }
}
