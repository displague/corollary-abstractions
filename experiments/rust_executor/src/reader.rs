//! What a message says about amounts: which words are amounts, what happened
//! to them, what they count and what the message asks (ADR 0231).
//!
//! The encoder points at words. Every number is worked out here from the
//! words it points at, never by the encoder.
use crate::encoder::{Encoder, SHAPES};
use std::{
    collections::HashMap,
    ops::Range,
    path::{Path, PathBuf},
    sync::{Mutex, OnceLock},
};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Deed {
    /// It is there.
    Have,
    Gain,
    Lose,
    /// This is the corrected amount.
    Fix,
    /// There, with no exact amount.
    Vague,
    /// Only wanted or planned.
    Wish,
    /// Somebody else's.
    Other,
}

const DEEDS: [Deed; 7] = [Deed::Have, Deed::Gain, Deed::Lose, Deed::Fix, Deed::Vague, Deed::Wish, Deed::Other];

#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Event {
    pub(crate) deed: Deed,
    pub(crate) amount: Option<u64>,
    pub(crate) item: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Read {
    pub(crate) events: Vec<Event>,
    /// What the question counts. Empty when it names nothing.
    pub(crate) ask: Option<String>,
    /// How unsure the weakest choice was, in thousandths.
    pub(crate) unsure: u32,
}

const ONES: [&str; 21] = [
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
    "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
];
const TENS: [&str; 8] = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"];
const VAGUE: &str = " some few several many various loads lots plenty handful bunch heap numerous dozens tons ";
/// One thing, though people say "a pair of" it.
const PAIRED: &str = " pliers scissors jeans trousers pants shorts leggings tights tweezers tongs shears clippers glasses \
    sunglasses spectacles goggles binoculars headphones pyjamas pajamas ";

pub(crate) fn among(list: &str, word: &str) -> bool {
    list.split(' ').any(|w| w == word && !w.is_empty())
}

/// Words, numbers and marks, in lower case.
pub(crate) fn tokens(text: &str) -> Vec<String> {
    cut(text).iter().map(|w| w.to_lowercase()).collect()
}

/// The same words as they were written.
pub(crate) fn cut(text: &str) -> Vec<String> {
    let c: Vec<char> = text.replace('\u{2019}', "'").chars().collect();
    let letter = |i: usize| c.get(i).is_some_and(|c| c.is_alphanumeric() && !c.is_ascii_digit());
    let digit = |i: usize| c.get(i).is_some_and(char::is_ascii_digit);
    let (mut out, mut i) = (vec![], 0);
    while i < c.len() {
        let from = i;
        let run = |mut i: usize, kind: &dyn Fn(usize) -> bool, joins: &str| {
            while kind(i) || c.get(i).is_some_and(|&x| joins.contains(x)) && kind(i + 1) {
                i += 1;
            }
            i
        };
        if digit(i) {
            i = run(i, &digit, ".,:/");
        } else if letter(i) {
            i = run(i, &letter, "'");
        } else {
            i += 1;
            if c[from].is_whitespace() {
                continue;
            }
        }
        out.push(c[from..i].iter().collect::<String>());
    }
    out
}

pub(crate) fn small(w: &str) -> Option<u64> {
    ONES.iter().position(|n| *n == w).map(|n| n as u64)
}

pub(crate) fn ten(w: &str) -> Option<u64> {
    TENS.iter().position(|n| *n == w).map(|n| n as u64 * 10 + 20)
}

pub(crate) fn number(w: &str) -> Option<u64> {
    let w = w.strip_suffix("'s").unwrap_or(w);
    if w.starts_with(|c: char| c.is_ascii_digit()) {
        let groups: Vec<_> = w.split(',').collect();
        let even = groups[0].len() <= 3 && groups[1..].iter().all(|g| g.len() == 3);
        return (groups.len() == 1 || even).then(|| groups.concat().parse().ok())?;
    }
    small(w).or_else(|| ten(w))
}

/// The exact amount that starts at word i, and how many words it takes.
fn value(ws: &[String], i: usize) -> (Option<u64>, usize) {
    let g = |k: usize| ws.get(i + k).map_or("", String::as_str);
    let of = |k: usize| k + usize::from(g(k) == "of");
    let pair = |k: usize| if among(PAIRED, g(k)) { 1 } else { 2 };
    match (g(0), g(1), g(2)) {
        ("half", "a", "dozen") => return (Some(6), 3),
        ("a" | "one" | "another", "dozen", _) => return (Some(12), 2),
        ("a", "hundred", _) => return (Some(100), 2),
        ("a", "pair", "of") => return (Some(pair(3)), 3),
        ("another", next, _) if number(next).is_some() => {
            let (n, k) = value(ws, i + 1);
            return (n, k + 1);
        }
        ("a", "single" | "lone", _) => return (Some(1), 2),
        ("a" | "another", "couple", _) => return (Some(2), of(2)),
        ("couple", ..) => return (Some(2), of(1)),
        ("a" | "another", "half", "dozen") => return (Some(6), 3),
        ("half", "dozen", _) => return (Some(6), 2),
        ("another", "pair", _) => return (Some(pair(of(2))), of(2)),
        ("a", "few" | "bunch" | "handful" | "number" | "lot" | "load" | "bit", _) => return (None, 2),
        ("a" | "an" | "another" | "my" | "the" | "single" | "his" | "her" | "this" | "that" | "our" | "its" | "their", ..) => {
            return (Some(1), 1);
        }
        ("no" | "none" | "nothing", ..) => return (Some(0), 1),
        ("both", ..) => return (Some(2), 1),
        ("dozen", ..) => return (Some(12), 1),
        _ => {}
    }
    let Some(mut n) = number(g(0)) else {
        return (None, 1);
    };
    let mut k = 1;
    if ten(g(0)).is_some() {
        let j = if small(g(1)).is_some() {
            1
        } else if g(1) == "-" && small(g(2)).is_some() {
            2
        } else {
            0
        };
        if let Some(x) = small(g(j)).filter(|x| j > 0 && (1..10).contains(x)) {
            n += x;
            k = j + 1;
        }
    }
    if g(k) == "hundred" {
        n = n.saturating_mul(100);
        k += 1;
        let j = k + usize::from(g(k) == "and");
        if number(g(j)).is_some_and(|x| x < 100) && !g(j).starts_with(|c: char| c.is_ascii_digit()) {
            let (more, used) = value(ws, i + j);
            n = n.saturating_add(more.unwrap_or(0));
            k = j + used;
        }
    }
    if g(k) == "dozen" {
        n = n.saturating_mul(12);
        k += 1;
    }
    (Some(n), k)
}

/// May this word start an amount? "The" and "a" alone do not make a list.
/// A plain number. "One" is left out: "the blue one".
pub(crate) fn plain(w: &str) -> bool {
    w != "one" && number(w).is_some() || matches!(w, "dozen" | "couple" | "pair")
}

pub(crate) fn counts(w: &str) -> bool {
    number(w).is_some() || matches!(w, "a" | "an" | "another" | "dozen" | "couple" | "pair") || among(VAGUE, w)
}

pub(crate) fn shape(w: &str, first: bool) -> [f32; SHAPES] {
    let c = w.chars().next().unwrap_or(' ');
    [
        c.is_ascii_digit(),
        number(w).is_some(),
        matches!(w, "a" | "an" | "another"),
        among(VAGUE, w),
        !c.is_alphanumeric(),
        w == "?",
        matches!(w, "." | "!" | ";"),
        w == ",",
        w.ends_with('s'),
        first,
    ]
    .map(|x| f32::from(u8::from(x)))
}

fn top(row: &[f32]) -> (usize, f32) {
    row.iter().copied().enumerate().fold((0, f32::MIN), |a, b| if b.1 > a.1 { b } else { a })
}

/// The best stretch of words without a mark or the amount itself inside.
fn span(starts: &[f32], ends: &[f32], ws: &[String], own: Range<usize>) -> (f32, Range<usize>) {
    let n = ws.len();
    let mut best = (starts[n], n..n);
    for a in 0..n {
        for b in a..n.min(a + 7) {
            if starts[a] <= best.0 || own.contains(&b) || matches!(ws[b].as_str(), "." | "!" | "?" | ";" | ":" | "," | "(" | ")") {
                break;
            }
            let p = starts[a] * ends[b];
            if p > best.0 {
                best = (p, a..b + 1);
            }
        }
    }
    best
}

/// The encoder, loaded when a message first needs it, and what it last read.
/// The interfaces replay a chat from its start, so old messages come again.
pub(crate) struct Reader {
    path: PathBuf,
    encoder: OnceLock<Option<Encoder>>,
    recent: Mutex<HashMap<(String, bool), Option<Read>>>,
}

impl Reader {
    pub(crate) fn beside(dictionary: &Path) -> Self {
        Self {
            path: dictionary.with_file_name(crate::models::Model::of("counting").file),
            encoder: OnceLock::new(),
            recent: Mutex::default(),
        }
    }

    /// None without the encoder's file, or when the message is too long.
    pub(crate) fn read(&self, text: &str, first: bool) -> Option<Read> {
        let encoder = self.encoder.get_or_init(|| Encoder::load(&self.path)).as_ref()?;
        let key = (text.to_owned(), first);
        if let Some(read) = self.recent.lock().unwrap().get(&key) {
            return read.clone();
        }
        let read = read(encoder, text, first);
        let mut recent = self.recent.lock().unwrap();
        if recent.len() >= 256 {
            recent.clear();
        }
        recent.insert(key, read.clone());
        read
    }
}

fn read(encoder: &Encoder, text: &str, first: bool) -> Option<Read> {
    let ws = tokens(text);
    let shapes: Vec<_> = ws.iter().map(|w| shape(w, first)).collect();
    let m = encoder.read(&ws, &shapes)?;
    let (mut events, mut sure, mut skip) = (vec![], m.asks.max(1.0 - m.asks), 0);
    for i in 0..ws.len() {
        if i < skip {
            continue;
        }
        let (role, p) = top(&m.roles[i]);
        sure = sure.min(p);
        if role == 0 {
            continue;
        }
        let deed = DEEDS[role - 1];
        let (amount, used) = value(&ws, i);
        skip = i + used;
        let (p, at) = span(&m.starts[i], &m.ends[i], &ws, i..skip);
        sure = sure.min(p);
        // "The salads" gives no amount. "The mug" is one.
        let many = ws[at.clone()].last().is_some_and(|w| w.ends_with('s') && !w.ends_with("ss") && !among(PAIRED, w));
        let amount = amount.filter(|_| !(many && used == 1 && among(" the my his her this that our its their ", &ws[i])));
        let vague = amount.is_none() && matches!(deed, Deed::Have | Deed::Gain);
        let deed = if vague { Deed::Vague } else { deed };
        let amount = amount.filter(|_| deed != Deed::Vague);
        events.push(Event { deed, amount, item: ws[at].join(" ") });
    }
    let ask = (m.asks > 0.5).then(|| {
        let (p, at) = span(&m.question, &m.question_end, &ws, 0..0);
        sure = sure.min(p);
        ws[at].join(" ")
    });
    let unsure = ((1.0 - sure) * 1000.0).round() as u32;
    Some(Read { events, ask, unsure })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn at(text: &str) -> (Option<u64>, usize) {
        value(&tokens(text), 0)
    }

    #[test]
    fn amounts_are_exact() {
        assert_eq!(at("twenty - three hens"), (Some(23), 3));
        assert_eq!(at("two hundred and five"), (Some(205), 4));
        assert_eq!(at("1,200 tiles"), (Some(1200), 1));
        assert_eq!(at("two dozen"), (Some(24), 2));
        assert_eq!(at("half a dozen"), (Some(6), 3));
        assert_eq!(at("a pair of socks"), (Some(2), 3));
        assert_eq!(at("a pair of pliers"), (Some(1), 3));
        assert_eq!(at("a few"), (None, 2));
        assert_eq!(at("3.5 metres"), (None, 1));
        assert_eq!(at("99999999999999999999"), (None, 1));
    }

    #[test]
    fn words_and_marks_are_split_as_in_training() {
        assert_eq!(tokens("I\u{2019}ve 1,200 t-shirts (at 8:30)."), ["i've", "1,200", "t", "-", "shirts", "(", "at", "8:30", ")", "."]);
    }
}
