//! "I have 4 apples, 3 bananas and 2 forks. How many pieces of fruit?"
//!
//! One list per chat: amounts and the things they count. A question names a
//! kind, and the dictionary says which things belong. Things lost, gained or
//! corrected change the list. A thing without an exact amount, an unknown
//! word or a change without a place stops every answer it could affect.
use crate::kinds::Kinds;
use std::fmt::Write;

#[derive(Clone, Debug, PartialEq, Eq)]
struct Item {
    /// None when the person gave no exact amount.
    count: Option<u64>,
    words: Vec<String>,
    /// "loaves of BREAD".
    of: Vec<String>,
    place: usize,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Counting {
    items: Vec<Item>,
    /// The words of each message that gave part of the list.
    places: Vec<Vec<String>>,
    /// A change nobody could place.
    doubt: bool,
    /// Somebody else owns part of it.
    shared: bool,
    /// Something on it was lost, gained or corrected.
    changed: bool,
    asked: bool,
    lost: bool,
    evidence: Vec<(u64, String, bool)>,
}

pub(crate) enum Said {
    Answer(String),
    Clarify(String),
    Noted(String),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Change {
    None,
    Less,
    More,
}

const LESS: &str = " destroy destroyed break broke broken smash smashed drop dropped lose lost sell sold give gave given eat ate \
    eaten use used lend lent throw threw thrown die died donate donated return returned burn burnt burned kill killed \
    remove removed toss tossed bin binned trash trashed finish finished drank drink spilled recycled escaped fled left \
    went gone stole stolen tore ripped vanished missing ditched swapped traded shipped discarded scrapped retired \
    perished rotted wilted ";
const MORE: &str = " buy bought find found add added receive received bring brought adopt adopted gain gained \
    another extra more arrived delivered borrowed hatched born ordered planted joined came ";
const VAGUE: &str = " some few several many couple various loads lots plenty handful bunch heap any numerous countless \
    dozens hundreds tons ";
const DOUBTFUL: &str = " want wants wanted wish wishes wishing hope hoping need needs maybe might perhaps probably about \
    around almost nearly roughly approximately least most desperate saving would could should planning plan expecting \
    imagine suppose except unless each per apiece every pretend used-to don't didn't doesn't haven't hasn't isn't aren't \
    wasn't weren't won't never or not than times reckon think guess believe assume equal equally shopping recipe wishlist ingredients unless - ";
const UNSURE: &str = " picked took taken moved flew migrated made grew grown put got ";
const WRONG: &str = " wrong mistake miscounted incorrect sorry actually correction oops ";
const PERIOD: &str =
    " second minute hour day week month year seconds minutes hours days weeks months years ";
const BEFORE: &str = " to from by in on at into onto near under behind inside ";
/// Words that end the name of a thing.
const STOP: &str = " in on at that which who from this these those there here so far today yesterday now and or but is \
    are was were be been i i've i'd i'm we we've we're you he she they it it's my our your his her their its have has \
    had having got get with without for to into onto by near under over behind inside beside of plus also then too as \
    how what when where if given count what's sitting left still altogether total all do does did went go see saw seen \
    can will just only while because after before during between around ";
/// Words a question may hold without changing which things it asks about.
const PLAIN: &str = " am do did does i we you they he she have has had i've we've got get own owns see saw seen there are \
    is was were be that this it here in total all altogether together now left still alive my our the of on at a an to buy \
    bought count counted counting pack packed keep kept put find found remain remaining currently right then so please \
    just me us for up exactly overall today and need only combined physically morning feed any number how many what's what \
    is come came go going went tell can been being list mentioned listed sat sitting i'm i'd her his their your ";

/// After "a machine", these start what it does.
const AUX: &str = " is was has had can will made makes does did ";

fn among(list: &str, word: &str) -> bool {
    list.contains(&format!(" {word} "))
}

/// Words, numbers and marks, in lower case.
fn read(text: &str) -> Vec<String> {
    let chars: Vec<char> = text.to_lowercase().replace('’', "'").chars().collect();
    let mut out: Vec<String> = vec![];
    let mut open = false;
    for (i, &c) in chars.iter().enumerate() {
        let near = |k: usize| chars.get(k).is_some_and(|c| c.is_alphanumeric());
        let inner = matches!(c, '\'' | '-') && i > 0 && near(i - 1) && near(i + 1)
            || matches!(c, '.' | ',' | '/' | ':')
                && i > 0
                && chars[i - 1].is_ascii_digit()
                && chars.get(i + 1).is_some_and(char::is_ascii_digit);
        if c.is_alphanumeric() || inner {
            if open {
                out.last_mut().unwrap().push(c);
            } else {
                out.push(c.to_string());
            }
            open = true;
        } else {
            open = false;
            if !c.is_whitespace() {
                out.push(c.to_string());
            }
        }
    }
    out
}

fn word(w: &str) -> bool {
    w.starts_with(char::is_alphabetic)
}

fn whole(w: &str) -> Option<u64> {
    const NAMES: [&str; 20] = [
        "one",
        "two",
        "three",
        "four",
        "five",
        "six",
        "seven",
        "eight",
        "nine",
        "ten",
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
    const TENS: [&str; 8] = [
        "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety",
    ];
    if w.starts_with(|c: char| c.is_ascii_digit()) {
        return (w.len() < 9).then(|| w.replace(',', "").parse().ok())?;
    }
    let small = |w: &str| NAMES.iter().position(|n| *n == w).map(|i| i as u64 + 1);
    let ten = |w: &str| {
        TENS.iter()
            .position(|n| *n == w)
            .map(|i| (i as u64 + 2) * 10)
    };
    small(w).or_else(|| ten(w)).or_else(|| {
        let (a, b) = w.split_once('-')?;
        Some(ten(a)? + small(b).filter(|n| *n < 10)?)
    })
}

/// How many, how many words that took, and whether it was only "a".
/// The amount is None for "some" and for a number that is not whole.
fn amount(ws: &[String]) -> Option<(Option<u64>, usize, bool)> {
    let at = |i: usize| ws.get(i).map_or("", String::as_str);
    let of = |n: usize| if at(n) == "of" { n + 1 } else { n };
    match (at(0), at(1), at(2)) {
        ("half", "a", "dozen") => return Some((Some(6), 3, false)),
        ("a", "dozen", "more") => return Some((Some(12), 3, false)),
        ("a", "dozen", _) => return Some((Some(12), 2, false)),
        ("a", "pair", "of") => return Some((Some(2), 3, false)),
        ("a", "single", _) => return Some((Some(1), 2, false)),
        ("a", "few" | "couple" | "bunch" | "handful" | "number" | "lot", _) => {
            return Some((None, of(2), false));
        }
        ("a" | "an", w, _) if word(w) => return Some((Some(1), 1, true)),
        ("another", w, _) if word(w) && whole(w).is_none() => return Some((Some(1), 1, false)),
        _ => {}
    }
    if among(VAGUE, at(0)) {
        return Some((None, of(1), false));
    }
    if at(0).starts_with(|c: char| c.is_ascii_digit()) && whole(at(0)).is_none() {
        return Some((None, 1, false));
    }
    let n = whole(at(0))?;
    if at(1) == "dozen" {
        return Some((n.checked_mul(12), 2, false));
    }
    if at(1) == "more" || at(1) == "other" || at(1) == "extra" {
        return Some((Some(n), 2, false));
    }
    Some((Some(n), 1, false))
}

fn marks(w: &str) -> bool {
    matches!(w, "." | "!" | "?" | ";" | "\n")
}

/// The words that name one thing: up to a mark, an amount or a stop word.
fn name<'a>(ws: &'a [String], kinds: &Kinds) -> &'a [String] {
    let mut n = 0;
    while n < ws.len()
        && word(&ws[n])
        && (!among(STOP, &ws[n]) || n == 0 && ws[n] == "saw")
        && !among(LESS, &ws[n])
        && !among(MORE, &ws[n])
        && (n == 0 || amount(&ws[n..]).is_none())
    {
        n += 1;
    }
    // "one rosemary bush yesterday": give back words after the last noun.
    let mut end = n;
    while end > 1
        && (!kinds.known(&ws[end - 1])
            || ws[end - 1].ends_with("ing") && !kinds.known(&joined(&ws[end - 2..end])))
        && kinds.known(&ws[end - 2])
    {
        end -= 1;
    }
    &ws[..end]
}

fn joined(ws: &[String]) -> String {
    ws.join(" ")
}

/// The longest ending of the name that the dictionary has.
fn known(ws: &[String], kinds: &Kinds) -> Option<String> {
    (0..ws.len())
        .map(|i| joined(&ws[i..]))
        .find(|p| kinds.known(p))
}

fn same(a: &str, b: &str) -> bool {
    let b = Kinds::spellings(b);
    Kinds::spellings(a).iter().any(|x| b.contains(x))
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Fit {
    In,
    Out,
    /// The person has to say.
    Unsure,
}

fn everything(kind: &str) -> bool {
    matches!(kind, "things" | "items" | "objects")
}

fn fit(item: &Item, kind: &str, kinds: &Kinds) -> Fit {
    if everything(kind) {
        return Fit::In;
    }
    let named = |ws: &[String]| (0..ws.len()).any(|i| same(&joined(&ws[i..]), kind));
    if named(&item.words) {
        return Fit::In;
    }
    let Some(thing) = known(&item.words, kinds) else {
        return Fit::Unsure;
    };
    // "3 tins of beans" is not a number of beans.
    if !item.of.is_empty()
        && (named(&item.of) || known(&item.of, kinds).is_none_or(|c| kinds.within(&c, kind)))
    {
        return Fit::Unsure;
    }
    // Bottles of water are drinks to most people. The dictionary has no such link.
    if !item.of.is_empty()
        && kinds.within(kind, "liquid")
        && kinds.within(&joined(&item.of), "liquid")
    {
        return Fit::Unsure;
    }
    // A paper airplane, a toy car.
    const SHAM: &str = " paper toy model plastic stuffed rubber fake pretend inflatable cardboard ";
    if item.words.len() > 1 && among(SHAM, &item.words[0]) && kinds.within(&thing, kind) {
        return Fit::Unsure;
    }
    let plant = |w: &String| {
        ["plant", "bush", "bulb", "tree", "seedling"]
            .iter()
            .any(|p| same(w, p))
    };
    // "8 carrot plants" are vegetables, and plants.
    let grown = item.words.len() > 1
        && plant(item.words.last().unwrap())
        && kinds.within(&joined(&item.words[..item.words.len() - 1]), kind);
    if !kinds.within(&thing, kind) && !grown {
        // The dictionary's wine glass is no drinking vessel, but its glass is.
        let near = item.words.len() > 1 && kinds.within(item.words.last().unwrap(), kind);
        return if near { Fit::Unsure } else { Fit::Out };
    }
    if same(kind, "sandwich") && !same(&thing, "sandwich") {
        return Fit::Unsure;
    }
    // A tomato is both, and people disagree.
    if ["fruit", "vegetable"].iter().any(|k| same(kind, k))
        && ["tomato", "avocado", "olive", "rhubarb"]
            .iter()
            .any(|t| same(&thing, t))
    {
        return Fit::Unsure;
    }
    Fit::In
}

struct Question {
    kinds: Vec<String>,
    said: String,
    tail: Vec<String>,
}

/// The question's own words, cut out of the message.
fn question(ws: &[String], asked: bool) -> Option<(std::ops::Range<usize>, Question)> {
    let at = |i: usize| ws.get(i).map_or("", String::as_str);
    let start = |i: usize| i == 0 || !word(at(i - 1)) && whole(at(i - 1)).is_none();
    let mut found = None;
    for i in 0..ws.len() {
        let skip = match (at(i), at(i + 1)) {
            ("how", "many") => 2,
            ("count", "the" | "my" | "all" | "up") if start(i) => 2,
            ("number", "of") => 2,
            ("what's" | "is", "the") if ws.get(i + 3).is_some_and(|w| w == "count") => 2,
            ("and" | "any", w)
                if asked && start(i) && word(w) && ws.last().is_some_and(|w| w == "?") =>
            {
                1
            }
            ("what" | "how", "about") if asked => 2,
            _ => continue,
        };
        if found.is_some() && at(i - 1) != "and" {
            return None;
        }
        if found.is_none() || skip == 2 {
            found = Some((i, i + skip));
        }
    }
    let (from, mut i) = found?;
    let end = (i..ws.len())
        .find(|&k| {
            !word(&ws[k]) && whole(&ws[k]).is_none() || among(" if given considering when ", &ws[k])
        })
        .unwrap_or(ws.len());
    let begin = (0..from)
        .rev()
        .take_while(|&k| word(&ws[k]) && !among(" and ", &ws[k]))
        .last()
        .filter(|_| ws[from] == "number")
        .unwrap_or(from);
    let mut list = false;
    let after = &ws[end..];
    let whole_to = after.iter().position(|w| marks(w)).unwrap_or(after.len());
    if after[..whole_to]
        .iter()
        .any(|w| among(" excluding without except apart excepting leaving ", w))
    {
        return None;
    }
    if at(i) == "of" && among(" these those them ", at(i + 1))
        || at(i) == "of" && at(i + 1) == "the"
    {
        // "How many of these are vegetables?" names the kind last.
        i = (i..end).find(|&k| among(" are were is was ", &ws[k]))? + 1;
        list = true;
    }
    if among(" are were ", at(i)) {
        i += 1;
    }
    while among(" the my our all of different whole these those ", at(i)) {
        i += 1;
    }
    if among(" pieces bits items types ", at(i)) && at(i + 1) == "of" {
        i += 2;
    }
    let mut n = i;
    while n < end && word(&ws[n]) && !among(STOP, &ws[n]) {
        n += 1;
    }
    let mut said = joined(&ws[i..n]);
    let mut wanted = vec![said.clone()];
    if among(" and or plus ", at(n)) && n + 1 < end && !among(STOP, at(n + 1)) {
        let mut m = n + 1;
        while m < end && !among(STOP, &ws[m]) && !among(PLAIN, &ws[m]) {
            m += 1;
        }
        let other = joined(&ws[n + 1..m]);
        let _ = write!(said, " {} {other}", ws[n]);
        wanted.push(other);
        n = m;
    }
    // "..., counting caps?"
    if let Some(k) = after[..whole_to]
        .iter()
        .position(|w| among(" counting including ", w))
    {
        if k > 0 && after[k - 1] == "not" {
            return None;
        }
        let extra = &after[k + 1..whole_to];
        if !extra.is_empty() && extra.iter().all(|w| word(w)) {
            wanted.push(joined(extra));
        }
    }
    // "how many mugs broke" and "how many birds sing" ask something else.
    let bad = |k: &String| k.is_empty();
    if wanted.iter().any(bad)
        || among(" more fewer less other times total ", at(i))
        || wanted.iter().any(|k| among(PERIOD, k))
        || ws[n..end].iter().any(|w| among(" each every per ", w))
            && !ws[n..end].iter().any(|w| w == "morning")
        || list && n < end
    {
        return None;
    }
    Some((
        begin..end,
        Question {
            kinds: wanted,
            said,
            tail: ws[n..end]
                .iter()
                .filter(|w| *w != "each")
                .cloned()
                .collect(),
        },
    ))
}

impl Counting {
    fn add(&mut self, item: Item, change: Change, fix: bool, kinds: &Kinds) {
        self.changed |= fix || change != Change::None;
        let name = joined(&item.words);
        let mut hits: Vec<usize> = (0..self.items.len())
            .filter(|&i| same(&joined(&self.items[i].words), &name))
            .collect();
        if hits.is_empty() && !self.items.is_empty() && (fix || change != Change::None) {
            // "Lost two gloves" may name a thing more shortly than the list.
            hits = (0..self.items.len())
                .filter(|&i| {
                    let it = &self.items[i];
                    change != Change::More && fit(it, &name, kinds) != Fit::Out
                        || it
                            .words
                            .iter()
                            .any(|a| item.words.iter().any(|b| same(a, b)))
                })
                .collect();
            if hits.len() > 1 {
                self.doubt = true;
                return;
            }
        }
        match (hits.as_slice(), change) {
            ([], Change::Less) => self.doubt = true,
            ([], _) if fix => self.doubt = true,
            ([], _) => self.items.push(item),
            (&[i], _) => {
                let old = self.items[i].count;
                let new = match change {
                    Change::Less => old.zip(item.count).and_then(|(a, b)| a.checked_sub(b)),
                    Change::More => old.zip(item.count).and_then(|(a, b)| a.checked_add(b)),
                    Change::None if fix => item.count,
                    // The same thing twice may be two groups or one.
                    Change::None => None,
                };
                self.items[i].count = new;
            }
            _ => self.doubt = true,
        }
    }

    /// "2 bird families flew": a thing already named ends where it did.
    fn trim<'a>(&self, thing: &'a [String]) -> &'a [String] {
        let thing = match thing {
            [first, rest @ ..] if first == "new" && !rest.is_empty() => rest,
            _ => {
                return self
                    .items
                    .iter()
                    .find_map(|i| {
                        let n = i.words.len();
                        (n < thing.len()
                            && thing[..n].iter().zip(&i.words).all(|(a, b)| same(a, b)))
                        .then(|| &thing[..n])
                    })
                    .unwrap_or(thing);
            }
        };
        thing
    }

    /// Read every amount in one sentence outside the question.
    fn sentence(&mut self, ws: &[String], fresh: bool, fix: bool, kinds: &Kinds) {
        let place = self.places.len() - 1;
        let hedged = ws.iter().any(|w| among(DOUBTFUL, w))
            && !(fix && ws.iter().filter(|w| among(DOUBTFUL, w)).all(|w| w == "not"));
        let person = |w: &String| {
            let w = w.strip_suffix("'s").unwrap_or(w);
            !among(STOP, w) && word(w) && kinds.within(w, "relative")
                || among(
                    " neighbour neighbor friend flatmate roommate housemate colleague teacher boss ",
                    w,
                )
        };
        let event = |w: &String| among(LESS, w) || among(MORE, w);
        let theirs = (0..ws.len()).any(|i| {
            person(&ws[i])
                && (ws[i].ends_with("'s")
                    || i > 0 && among(" my our his her their the ", &ws[i - 1]))
        });
        if theirs && !ws.iter().any(event) {
            self.shared = true;
        }
        let have = |i: usize| i > 0 && among(" i've we've i we ", &ws[i - 1]) && ws[i] == "got";
        if !fresh && !ws.iter().any(|w| among(LESS, w) || among(MORE, w)) {
            self.doubt |= (0..ws.len()).any(|i| among(UNSURE, &ws[i]) && !have(i));
        }
        // "I destroyed 7 scarves" does not say what there is now.
        let first = (0..ws.len())
            .find(|&i| amount(&ws[i..]).is_some())
            .unwrap_or(0);
        if fresh && self.items.is_empty() && ws[..first].iter().any(|w| among(LESS, w)) {
            self.doubt = true;
        }
        let mut verb = Change::None;
        let mut placed = false;
        let mut bare = 0;
        let mut i = 0;
        while i < ws.len() {
            let w = &ws[i];
            let near = |k: usize| ws.get(k).map_or("", String::as_str);
            if fix && w == "not" && whole(near(i + 1)).is_some() {
                i += 2;
                continue;
            }
            if !fresh || !self.items.is_empty() {
                if i > 0 && ws[i - 1] == "to" {
                    // "days to finish" has not happened.
                } else if among(LESS, w) {
                    self.lost = true;
                    let mine = w == "gave" && among(" me us ", near(i + 1));
                    verb = if mine { Change::More } else { Change::Less };
                } else if among(MORE, w) || w == "got" && self.lost {
                    verb = Change::More;
                } else if among(UNSURE, w) && !have(i) && !(fresh && w == "got") {
                    self.doubt = true;
                }
            }
            if w == "all" && verb == Change::Less {
                let skip = i + 1 + usize::from(among(" the my our of ", near(i + 1)));
                let thing = name(&ws[skip.min(ws.len())..], kinds);
                if !thing.is_empty() {
                    let hits: Vec<_> = (0..self.items.len())
                        .filter(|&k| fit(&self.items[k], &joined(thing), kinds) != Fit::Out)
                        .collect();
                    match hits.as_slice() {
                        &[k] => self.items[k].count = Some(0),
                        _ => self.doubt = true,
                    }
                    placed = true;
                    i = skip + thing.len();
                    bare = i;
                    continue;
                }
            }
            let Some((count, used, weak)) = amount(&ws[i..]) else {
                // "laptop, two notebooks": a thing with no amount.
                if (w == "," || i + 1 == ws.len()) && fresh {
                    let end = if w == "," { i } else { i + 1 };
                    let thing = &ws[bare..end];
                    if (1..=3).contains(&thing.len())
                        && thing.iter().all(|w| word(w) && !among(STOP, w))
                        && known(thing, kinds).is_some()
                    {
                        self.items.push(Item {
                            count: None,
                            words: thing.to_vec(),
                            of: vec![],
                            place,
                        });
                    }
                }
                if !word(w) || w == "and" {
                    bare = i + 1;
                }
                i += 1;
                continue;
            };
            let part = near(i + used) == "of";
            let used = used
                + usize::from(part)
                + usize::from(part && among(" my our those these ", near(i + used + 1)));
            let thing = name(&ws[(i + used).min(ws.len())..], kinds);
            let thing = self.trim(thing);
            let mut next = i + used + thing.len();
            let back = if i > 0 { ws[i - 1].as_str() } else { "" };
            if thing.is_empty() {
                // "Year 5" and "quick one" count nothing. "Lost 5" does.
                let label = among(
                    " year room grade number page class chapter unit quick just as only ",
                    back,
                );
                self.doubt |= !label && !(fresh && self.items.is_empty());
                i += used;
                continue;
            }
            // "A delivery brought", "in a stir fry", "a bit": not on the list.
            let acts = among(LESS, near(next)) || among(MORE, near(next)) || among(AUX, near(next));
            let party = among(BEFORE, back) || !fresh && back == "with";
            if weak
                && (known(thing, kinds).is_none()
                    || acts
                    || party
                    || among(" bit lot while total ", &thing[0]))
            {
                i += used;
                continue;
            }
            // "3 houseplants: a fern, a cactus": the list says it again.
            if near(next) == ":" && (next..ws.len()).any(|k| amount(&ws[k..]).is_some()) {
                i = next;
                bare = next + 1;
                continue;
            }
            let mut words = thing.to_vec();
            if same(words.last().unwrap(), "one") {
                // "30 animal stickers, 12 space ones".
                let head = self.items.last().and_then(|i| i.words.last()).cloned();
                match head {
                    Some(w) if words.len() > 1 && words[0] != "new" => {
                        *words.last_mut().unwrap() = w
                    }
                    _ => self.doubt = true,
                }
            }
            let mut of = vec![];
            if near(next) == "of" {
                let skip = next + 1 + usize::from(among(" the my our ", near(next + 1)));
                of = name(&ws[skip.min(ws.len())..], kinds).to_vec();
                next = skip + of.len();
            }
            let pair = same(&thing[0], "pair") && !of.is_empty();
            let two = used == 3
                && near(i + 1) == "pair"
                && ["footwear", "clothing", "scissors", "glove"]
                    .iter()
                    .any(|k| known(thing, kinds).is_some_and(|t| kinds.within(&t, k)));
            let mut item = Item {
                count,
                words,
                of,
                place,
            };
            if hedged || two {
                item.count = None;
            }
            // Pliers and jeans come as one thing. Socks do not.
            const SINGLE: [&str; 6] = [
                "trousers",
                "pliers",
                "scissors",
                "spectacles",
                "tongs",
                "shears",
            ];
            let single = |ws: &[String]| {
                known(ws, kinds).is_some_and(|t| SINGLE.iter().any(|k| kinds.within(&t, k)))
            };
            if used == 3 && near(i + 1) == "pair" && single(&item.words) {
                item.count = Some(1);
            }
            if pair {
                item.words = std::mem::take(&mut item.of);
                if !single(&item.words) {
                    item.count = None;
                }
            }
            self.lost |= placed_after(&ws[next.min(ws.len())..]);
            let change = if verb == Change::None
                && placed_after(&ws[next.min(ws.len())..])
                && !self.items.is_empty()
                && !fresh
            {
                Change::Less
            } else {
                verb
            };
            self.add(item, change, fix, kinds);
            placed = true;
            i = next;
            bare = next;
        }
        if !placed && !fresh && ws.iter().any(event) {
            // "They smashed" after the amount repeats it. Alone it is a change.
            let back = ws.iter().any(|w| among(" they it them that ", w));
            self.doubt |= !back || ws.len() > 4;
        }
    }

    pub(crate) fn step(
        prior: Option<Self>,
        raw: &str,
        kinds: &Kinds,
    ) -> (Option<Self>, Option<Said>) {
        let text = ["every one of", "every single one of"]
            .iter()
            .fold(raw.to_lowercase(), |t, p| t.replace(p, "all"))
            .replace("given that", "there")
            .replace("of the ", "of ");
        let ws = read(&text);
        let rate = ws
            .windows(2)
            .any(|w| among(" a an per each every ", &w[0]) && among(PERIOD, &w[1]))
            || ws.iter().any(|w| among(" per each every apiece ", w))
                && !ws.iter().any(|w| w == "morning");
        if rate {
            return (None, None);
        }
        let old = prior.is_some();
        let mut s = prior.unwrap_or_default();
        let found = question(&ws, s.asked);
        let asks = raw.contains('?') || found.is_some();
        let cut = found.as_ref().map_or(0..0, |(r, _)| r.clone());
        let before = s.clone();
        let mut rest: Vec<String> = ws.clone();
        for w in &mut rest[cut.clone()] {
            *w = ".".into();
        }
        let fix = old && !s.items.is_empty() && rest.iter().any(|w| among(WRONG, w));
        let fresh = s.items.is_empty();
        // "If I had more": a supposed change.
        s.doubt |= rest
            .windows(2)
            .any(|w| w[0] == "if" && !among(" there there's theres ", &w[1]));
        let named = |w: &String| {
            !among(STOP, w)
                && s.items.iter().any(|i| {
                    i.words.iter().chain(&i.of).any(|x| same(x, w))
                        || kinds.known(w) && word(w) && fit(i, w, kinds) == Fit::In
                })
        };
        let gain = rest.iter().any(|w| among(MORE, w));
        let holds = (0..rest.len()).any(|i| {
            amount(&rest[i..]).is_some_and(|(_, used, weak)| {
                // Later, "a look" is no amount, but "ate a lemon" is.
                !weak || fresh || gain || rest.get(i + used).is_some_and(named)
            })
        });
        // "Bo ate the limes, and I bought 2 pears."
        let bare = old
            && !fresh
            && rest
                .windows(2)
                .any(|w| among(" the my our those these ", &w[0]) && named(&w[1]))
            && !rest.iter().any(|w| w == "all");
        // A later message about these things that holds no amount was not read.
        let event = |w: &String| {
            let stem = w.strip_suffix("ing").unwrap_or(w);
            among(LESS, stem) || among(MORE, stem) || among(LESS, &format!("{stem}e"))
        };
        let unread = old
            && !fresh
            && match &found {
                None => {
                    !holds
                        && ws.iter().any(|w| named(w) || among(WRONG, w) || event(w))
                        && !ws.iter().any(|w| w == "all")
                }
                Some((r, q)) => {
                    q.tail
                        .iter()
                        .any(|w| event(w) && !among(" left bought buy buying ", w))
                        || !holds && ws[..r.start].iter().any(|w| named(w))
                }
            };
        s.doubt |= unread || bare;
        if holds {
            s.places.push(ws.clone());
        } else if s.places.is_empty() {
            return (None, None);
        }
        if fresh
            && rest
                .iter()
                .any(|w| among(" wait scratch sorry oops actually ", w))
        {
            s.doubt = true;
        }
        for part in rest.split(|w| marks(w)).filter(|p| !p.is_empty()) {
            s.sentence(part, fresh, fix, kinds);
        }
        if fresh && s.items.len() < 2 {
            return (None, None);
        }
        s.asked = false;
        let Some((_, q)) = found else {
            if asks {
                return (Some(s), None);
            }
            let said =
                (s != before && !s.doubt && s.items.iter().all(|i| i.count.is_some())).then(|| {
                    Said::Noted(format!(
                        "I have {}.",
                        list(
                            &s.items
                                .iter()
                                .filter_map(|i| Some((i.count?, joined(&i.words))))
                                .collect::<Vec<_>>()
                        )
                    ))
                });
            return (Some(s), said);
        };
        let said = s.answer(&q, kinds);
        s.asked = said.is_some();
        (Some(s), said)
    }

    fn answer(&mut self, q: &Question, kinds: &Kinds) -> Option<Said> {
        if self.doubt {
            return None;
        }
        let own = q.tail.iter().any(|w| among(" i my mine own i've ", w));
        if self.shared && own {
            return None;
        }
        if !self.lost && q.tail.iter().any(|w| among(" left remain remaining ", w)) {
            return None;
        }
        // "Did I pack" and "did I buy" are different questions.
        let said = |w: &str| self.places.iter().flatten().any(|x| x == w);
        let deed = |w: &String| match w.as_str() {
            "buy" => !said("bought") && !said("buy") || !q.tail.iter().any(|w| w == "did"),
            "bought" | "pack" | "packed" | "find" | "found" | "put" => {
                !said(w) && !said(&format!("{w}ed")) && !(w == "find" && said("found"))
            }
            _ => false,
        };
        if q.tail.iter().any(deed) {
            return None;
        }
        // Two places: no telling which thing was where.
        let spot = |p: &[String]| -> Option<String> {
            (among(" in on at inside under ", &p[0]) && among(" the my our a ", &p[1]))
                .then(|| p[2].clone())
        };
        let mut spots: Vec<_> = self
            .places
            .iter()
            .flat_map(|p| p.windows(3).filter_map(spot))
            .collect();
        spots.sort();
        spots.dedup();
        if spots.len() > 1 && q.tail.windows(3).any(|p| spot(p).is_some()) {
            return None;
        }
        // Only a place the list named may narrow the question.
        let mut limited = false;
        let one = self.places.len() == 1;
        for (i, w) in q.tail.iter().enumerate() {
            if among(PLAIN, w) {
                continue;
            }
            let placed = q.tail[..i]
                .iter()
                .rev()
                .find(|w| !among(" the my our a ", w))
                .is_some_and(|w| among(" in on at from inside ", w));
            // "How many pets do we have living here?" beside its own list.
            if one && w.ends_with("ing") && !among(LESS, w) {
                continue;
            }
            if !placed || !self.places.iter().any(|p| p.iter().any(|x| same(x, w))) {
                return None;
            }
            limited = true;
        }
        let held: Vec<usize> = self.items.iter().map(|i| i.place).collect();
        if limited && held.iter().any(|p| *p != held[0]) {
            return None;
        }
        let mut parts = vec![];
        let unknown = |k: &String| {
            !everything(k)
                && !kinds.known(k)
                && !self.items.iter().any(|i| same(&joined(&i.words), k))
        };
        if q.kinds.iter().any(unknown) {
            return None;
        }
        for item in &self.items {
            let fits: Vec<_> = q.kinds.iter().map(|k| fit(item, k, kinds)).collect();
            let mut name = joined(&item.words);
            if item.count == Some(1) {
                // "1 hammers" after another was lost.
                let one = Kinds::spellings(&name)
                    .into_iter()
                    .skip(1)
                    .find(|w| kinds.known(w));
                name = one.unwrap_or(name);
            }
            if fits.contains(&Fit::In) {
                let Some(n) = item.count else {
                    return Some(Said::Clarify(format!(
                        "How many {name} exactly? I don't have an exact number."
                    )));
                };
                parts.push((n, name, true));
            } else if fits.contains(&Fit::Unsure) {
                return Some(Said::Clarify(format!(
                    "Should I count {name} as {}?",
                    q.said
                )));
            } else {
                parts.push((item.count.unwrap_or(0), name, false));
            }
        }
        let each = |k: &String| self.items.iter().any(|i| fit(i, k, kinds) == Fit::In);
        if !q.kinds.iter().all(|k| each(k)) {
            return None;
        }
        let plain = |i: &Item| {
            q.kinds
                .iter()
                .any(|k| (0..i.words.len()).any(|n| same(&joined(&i.words[n..]), k)))
        };
        let (named, other): (Vec<_>, Vec<_>) = self
            .items
            .iter()
            .filter(|i| q.kinds.iter().any(|k| fit(i, k, kinds) == Fit::In))
            .partition(|i| plain(i));
        // One or two things by name belong to the reader that also checks
        // who, where and when each amount was said.
        if other.is_empty() && self.items.len() < 3 && !self.changed {
            return None;
        }
        // "2 birds and 4 hens": the person tells them apart.
        let exact = |i: &&Item| q.kinds.iter().any(|k| same(&joined(&i.words), k));
        if let Some(one) = other.first().filter(|_| named.iter().any(exact)) {
            return Some(Said::Clarify(format!(
                "Should I count {} as {}?",
                joined(&one.words),
                q.said
            )));
        }
        // "In total" expects several, and only one was recognised.
        let sum = q
            .tail
            .iter()
            .any(|w| among(" total all altogether together ", w));
        if sum && parts.len() > 1 && parts.iter().filter(|p| p.2).count() == 1 {
            let out: Vec<_> = parts.iter().filter(|p| !p.2).map(|p| p.1.clone()).collect();
            return Some(Said::Clarify(format!(
                "Should I count {} as {}?",
                and(&out),
                q.said
            )));
        }
        let total = parts
            .iter()
            .filter(|p| p.2)
            .try_fold(0u64, |a, p| a.checked_add(p.0))?;
        let pick = |yes: bool| {
            parts
                .iter()
                .filter(|p| p.2 == yes)
                .map(|p| (p.0, p.1.clone()))
                .collect::<Vec<_>>()
        };
        let mut text = match pick(true).as_slice() {
            [(n, name)] => format!("From your list, that's {n} {name}."),
            many => format!("From your list, that's {total} {}: {}.", q.said, list(many)),
        };
        let out: Vec<_> = pick(false).into_iter().map(|(_, n)| n).collect();
        if !out.is_empty() {
            let _ = write!(text, " I left out {}.", and(&out));
        }
        self.evidence = parts;
        Some(Said::Answer(text))
    }

    pub(crate) fn evidence_json(&self) -> String {
        let quoted = |s: &str| format!("\"{}\"", s.replace(['"', '\\'], ""));
        let rows: Vec<_> = self
            .evidence
            .iter()
            .map(|(n, w, yes)| format!(r#"{{"amount":{n},"thing":{},"counted":{yes}}}"#, quoted(w)))
            .collect();
        format!("[{}]", rows.join(","))
    }
}

/// "one rosemary died": the change comes after the thing.
fn placed_after(ws: &[String]) -> bool {
    ws.iter()
        .take_while(|w| *w != "," && *w != "and")
        .any(|w| among(LESS, w))
}

fn and(names: &[String]) -> String {
    match names {
        [] => String::new(),
        [one] => one.clone(),
        [most @ .., last] => format!("{} and {last}", most.join(", ")),
    }
}

fn list(parts: &[(u64, String)]) -> String {
    and(&parts
        .iter()
        .map(|(n, w)| format!("{n} {w}"))
        .collect::<Vec<_>>())
}
