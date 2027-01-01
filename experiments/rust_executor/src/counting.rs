//! "I have 4 apples, 3 bananas and 2 forks. How many pieces of fruit?"
//!
//! One list per chat. The reader marks each amount, what happened to it and
//! what it counts (ADR 0231). This file keeps the list, decides what belongs
//! to the kind asked about, and adds. Whatever it cannot settle, it asks.
use crate::{
    kind_judge::Belongs,
    predicates::Predicates,
    reader::{self, Deed, Event, Read, among},
};
use std::collections::BTreeSet;

/// How unsure, in thousandths, the weakest choice behind an answer may be.
const UNSURE: u32 = 200;

const ALL: &str = " things thing items item objects object stuff everything bits pieces piece ";
/// Words that do not help to name a thing.
const SKIP: &str = " of the my a an our any more other different total new own his her their these those ones one them it \
    left still remaining good working usable real actual spare extra whole little big small old in all altogether some your \
    its actually me i we do have now ";
const UNIT: &str = " piece item type kind sort bit ";
/// Words a question may hold without narrowing what it counts.
const PLAIN: &str = " am do did does i we you they he she have has had i've we've got get own owns see saw seen there there's are  \
    is was were be that this it here in total all altogether together now left still alive my our the of on at a  \
    an to and or count counted counting remain remaining currently right then so please just me us for up  \
    exactly overall today only combined how many number what's what come came go went tell can could would been  \
    i'm i'd her his their your okay ok well um uh er hey oh any about how's whats thats that's with these those  \
    them from out if sum amount tally figure again really like say said mention mentioned listed list let let's  \
    know wonder wondering might may will i'll have's owned having being by into did'nt actually around home  \
    house quick question check final revised new big grand one more also too not physically ish rn u r im ive  \
    gonna want remind sorry thanks mate love dear darling honey two three four between each kind sort type  \
    pieces piece items item things thing stuff bits hello counter mine hand standing sitting lying living live  \
    here's yet already lol pls plz tho bro over ready available waiting else anyone anybody someone everything  \
    every whole complete current present both exact precisely numbers quantity of's do's does's that'll it's its  \
    he's she's they're we're you're they've you've who which where when while since though although but because  \
    yes no yeah nope alright cheers thank much summary request balance closing report note confirm calculate  \
    work full possess possession genuinely ";
/// Verbs for what was done. A question may repeat the one it was told.
const DONE: [&str; 13] = [
    " buy buys bought buying ",
    " pack packs packed packing ",
    " keep keeps kept keeping ",
    " put puts putting ",
    " find finds found finding ",
    " need needs needed ",
    " make makes made making ",
    " give gives gave given giving ",
    " add adds added adding ",
    " bring brings brought bringing ",
    " contain contains contained ",
    " hold holds held holding ",
    " carry carries carried carrying ",
];
const NARROW: &str = " not without except leave excluding exclude ignoring ignore leaving besides aren't isn't weren't ";
/// A question about an earlier time or a difference is not about the list as it is.
const EARLIER: &str = " first originally initially start started beginning begin before earlier previously more fewer less extra additional ";
/// Words that multiply or compare. The list only adds and takes away.
const RATIO: &str = " each every per apiece times twice double triple half than as ";
/// An amount "an hour" is a rate.
const SPAN: &str = " second minute hour day night week month year shift ";
/// The person is not sure, or speaks of another time.
const HEDGE: &str = " reckon guess guessing maybe perhaps probably roughly approximately unsure yesterday or both doubled \
    if might may can could would should not altogether total nearly almost \
    yield yields produce produces spare ";
/// Before a number: no exact amount.
const ABOUT: &str = " about around over under above below least most than to roughly - ";
const MINE: &str = " i my mine we our me us i've we've ours ";
const YOUNG: &str = " babies baby young ";
const JOINS: &str = " , & and or n plus ";

#[derive(Clone, Debug, PartialEq, Eq)]
struct Row {
    /// None when the person gave no exact amount.
    count: Option<u64>,
    name: String,
    /// Somebody else's.
    theirs: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
struct Last {
    deed: Deed,
    row: usize,
    amount: Option<u64>,
}

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Counting {
    rows: Vec<Row>,
    /// A change nobody could place.
    doubt: bool,
    last: Option<Last>,
    /// The thing named last, for "two went".
    item: String,
    /// The kind asked about last, for "and now?".
    asked: String,
    kind: String,
    heard: BTreeSet<String>,
    /// Words that opened the list, before its first amount: "in the garage".
    lead: BTreeSet<String>,
    /// Sentences that gave amounts.
    statements: usize,
    /// Something was taken away.
    lost: bool,
    /// "Two went. I had eight."
    early: Vec<(Deed, Option<u64>)>,
    /// "There are now 17": the changes before it are not all known.
    restated: bool,
    /// How unsure the reader was of its weakest choice so far.
    unsure: u32,
    evidence: Vec<(u64, String, bool)>,
}

#[derive(Debug, PartialEq)]
pub(crate) enum Said {
    Answer(String),
    Clarify(String),
    Noted(String),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Fit {
    Yes,
    No,
    Unsure,
}

/// The ways one word may be spelled in the dictionary.
pub(crate) fn spellings(w: &str) -> Vec<String> {
    const ODD: [(&str, &str); 11] = [
        ("mice", "mouse"),
        ("men", "man"),
        ("women", "woman"),
        ("children", "child"),
        ("kids", "kid"),
        ("geese", "goose"),
        ("feet", "foot"),
        ("teeth", "tooth"),
        ("people", "person"),
        ("dice", "die"),
        ("loaves", "loaf"),
    ];
    let mut out = vec![w.to_owned()];
    if let Some(x) = w.strip_suffix("ies") {
        out.push(format!("{x}y"));
    }
    if let Some(x) = w.strip_suffix("ves") {
        out.extend([format!("{x}f"), format!("{x}fe")]);
    }
    out.extend(w.strip_suffix("es").map(String::from));
    out.extend(w.strip_suffix('s').filter(|x| !x.ends_with('s')).map(String::from));
    out.extend(ODD.iter().find(|(many, _)| *many == w).map(|(_, one)| (*one).to_owned()));
    out
}

fn words(text: &str) -> Vec<String> {
    reader::tokens(text).into_iter().filter(|w| w.starts_with(char::is_alphanumeric)).collect()
}

fn same(a: &str, b: &str) -> bool {
    let b = spellings(b);
    spellings(a).iter().any(|x| b.contains(x))
}

fn subset(few: &[String], many: &[String]) -> bool {
    few.iter().all(|x| many.iter().any(|y| same(x, y)))
}

fn content(text: &str) -> Vec<String> {
    words(text).into_iter().filter(|w| !among(SKIP, w)).collect()
}

/// Head words and what they hold: "jars | jam".
fn split(text: &str) -> (Vec<String>, Vec<String>) {
    let w = words(text);
    let keep = |w: &[String]| w.iter().filter(|w| !among(SKIP, w)).cloned().collect::<Vec<_>>();
    match (1..w.len().saturating_sub(1)).find(|&i| w[i] == "of") {
        Some(j) => (keep(&w[..j]), keep(&w[j + 1..])),
        None => (keep(&w), vec![]),
    }
}

fn parts(kind: &str) -> Vec<String> {
    let tokens = reader::tokens(kind);
    tokens.split(|w| among(JOINS, w)).map(|p| p.join(" ")).collect()
}

struct Kinds<'a>(&'a Predicates);

impl Kinds<'_> {
    fn known(&self, kind: &[String]) -> bool {
        self.0.judge.knows(&spellings(&kind.join(" ")))
    }

    fn stated(&self, item: &[String], kind: &str) -> bool {
        let kind = spellings(kind);
        (0..item.len()).any(|i| self.0.judge.said(&spellings(&item[i..].join(" ")), &kind).is_some())
    }

    /// "electric guitar" first, then "guitar".
    fn of(&self, item: &[String], kind: &str) -> Fit {
        let kinds = spellings(kind);
        let mut out = Fit::Unsure;
        for i in 0..item.len() {
            let thing = spellings(&item[i..].join(" "));
            let linked = thing.iter().any(|t| kinds.iter().any(|k| self.0.roles.kind(t, k)));
            let fit = self.0.judge.belongs(&thing, &kinds, linked);
            if fit == Belongs::Yes {
                return Fit::Yes;
            }
            if self.0.judge.said(&thing, &kinds).is_some() {
                return if fit == Belongs::No { Fit::No } else { Fit::Unsure };
            }
            if fit == Belongs::No {
                out = Fit::No;
            }
        }
        out
    }

    fn one(&self, item: &str, kind: &str) -> Fit {
        let (mut a, mut held) = split(kind);
        if !a.is_empty() && !held.is_empty() && spellings(a.last().unwrap()).iter().any(|u| among(UNIT, u)) {
            a = std::mem::take(&mut held);
        }
        if a.is_empty() || a.len() == 1 && among(ALL, &a[0]) && held.is_empty() {
            return Fit::Yes;
        }
        let (mut i, mut inside) = split(item);
        if i.is_empty() {
            i = std::mem::take(&mut inside);
        }
        let (Some(head), Some(end)) = (a.last(), i.last()) else {
            return Fit::Unsure;
        };
        if let Some(what) = held.last() {
            // "jars of jam"
            return match inside.last() {
                _ if !same(head, end) => Fit::No,
                None => Fit::Unsure,
                Some(_) if subset(&held, &inside) => Fit::Yes,
                Some(x) if same(what, x) && inside.len() >= held.len() => Fit::No,
                Some(_) => self.of(&inside, what),
            };
        }
        let full = a.join(" ");
        if subset(&a, &i) {
            // A chicken coop is not a chicken.
            let inner = i.len() > 1 && self.of(std::slice::from_ref(end), head) == Fit::Yes;
            return if same(head, end) || inner { Fit::Yes } else { Fit::Unsure };
        }
        if same(head, end) {
            return if i.len() < a.len() { Fit::Unsure } else { Fit::No };
        }
        if !inside.is_empty() {
            // 3 tins of beans are not 3 beans. Bottles of water are drinks.
            if subset(&a, &inside) || a.len() > 1 && !self.known(&a) {
                return Fit::Unsure;
            }
            let c = self.of(&inside, &full);
            return if self.of(std::slice::from_ref(end), &full) == Fit::Yes { Fit::Yes } else { c };
        }
        if a.len() > 1 && self.known(&a) {
            return self.of(&i, &full);
        }
        let mut fit = self.of(&i, head);
        // "saucepans" for pans.
        let ends = |k: &String| k.len() > 3 && spellings(end).iter().any(|x| x != k && x.ends_with(k.as_str()));
        if fit == Fit::Unsure && spellings(head).iter().any(ends) {
            fit = Fit::Yes;
        }
        if a.len() == 1 || fit == Fit::No { fit } else { Fit::Unsure }
    }

    fn fit(&self, item: &str, kind: &str) -> Fit {
        let fits: Vec<_> = parts(kind)
            .iter()
            .filter(|p| !content(p).is_empty() || among(ALL, p))
            .map(|p| self.one(item, p))
            .collect();
        if fits.is_empty() || fits.contains(&Fit::Yes) {
            Fit::Yes
        } else if fits.contains(&Fit::Unsure) {
            Fit::Unsure
        } else {
            Fit::No
        }
    }

    /// Nobody said this is not of the kind. The learned score did.
    fn guess(&self, item: &str, kind: &str) -> bool {
        let ((i, _), (a, _)) = (split(item), split(kind));
        !i.is_empty() && a.last().is_some_and(|head| !self.stated(&i, &a.join(" ")) && !self.stated(&i, head))
    }
}

/// The question names this very thing.
fn named(item: &str, kind: &str) -> bool {
    parts(kind).iter().any(|p| {
        subset(&content(p), &content(item))
            && matches!((split(p).0.last(), split(item).0.last()), (Some(a), Some(b)) if same(a, b))
    })
}

fn near(item: &str, kind: &str) -> bool {
    parts(kind).iter().any(|p| matches!((content(p).last(), content(item).last()), (Some(a), Some(b)) if same(a, b)))
}

fn sentences(text: &str) -> Vec<String> {
    let c: Vec<char> = text.chars().collect();
    let (mut out, mut now) = (vec![], String::new());
    for (i, &x) in c.iter().enumerate() {
        now.push(x);
        let end = matches!(x, '.' | '!' | '?' | ';' | '\n');
        let inner = x == '.' && c.get(i + 1).is_some_and(char::is_ascii_digit);
        if end && !inner && !c.get(i + 1).is_some_and(|x| matches!(x, '.' | '!' | '?' | ';' | '\n')) {
            out.push(std::mem::take(&mut now));
        }
    }
    out.push(now);
    out.retain(|s| !words(s).is_empty());
    out
}

fn how(ws: &[String]) -> Option<usize> {
    ws.windows(2).position(|w| w[0] == "how" && matches!(w[1].as_str(), "many" | "much"))
}

/// The sentence that asks.
fn question<'a>(all: &'a [String], kind: &str) -> &'a str {
    let k = words(kind);
    let holds = |s: &&String| {
        let w = words(s);
        k.iter().all(|x| w.contains(x))
    };
    let hit = |s: &&String| s.contains('?') || how(&words(s)).is_some();
    let counts = |s: &&String| !k.is_empty() && words(s).iter().any(|w| among(" count total number tally add ", w));
    all.iter()
        .rev()
        .find(|s| hit(s) && holds(s))
        .or_else(|| all.iter().rev().find(hit))
        .or_else(|| all.iter().rev().find(|s| holds(s) && counts(s)))
        .or(all.last())
        .map_or("", String::as_str)
}

/// The words that ask, without the list before or after them.
fn asking(sentence: &str) -> Vec<String> {
    let mut ws = reader::tokens(sentence);
    if !ws.iter().any(|w| reader::plain(w)) {
        ws.retain(|w| w.starts_with(char::is_alphanumeric));
        return ws;
    }
    let from = how(&ws);
    ws.drain(..from.unwrap_or(0));
    let stop: &str = if from.is_some() { " , : if given when " } else { " : " };
    let end = ws.iter().position(|w| among(stop, w)).unwrap_or(ws.len());
    ws.truncate(end);
    ws.retain(|w| w.starts_with(char::is_alphanumeric));
    ws
}

impl Counting {
    fn own(&self) -> Vec<usize> {
        (0..self.rows.len()).filter(|&i| !self.rows[i].theirs).collect()
    }

    /// Which row a change is about. None when several could be meant.
    fn find(&self, item: &str, kinds: &Kinds) -> Option<Option<usize>> {
        let (own, i) = (self.own(), content(item));
        let Some(head) = i.last() else {
            return (own.len() == 1).then(|| Some(own[0]));
        };
        let tests: [&dyn Fn(&str) -> bool; 4] = [
            &|n| subset(&i, &content(n)) && content(n).last().is_some_and(|x| same(x, head)),
            &|n| subset(&content(n), &i),
            &|n| subset(&i, &content(n)),
            &|n| kinds.fit(n, item) == Fit::Yes,
        ];
        for test in tests {
            let hits: Vec<_> = own.iter().filter(|&&r| !content(&self.rows[r].name).is_empty() && test(&self.rows[r].name)).collect();
            match hits.as_slice() {
                [] => {}
                [one] => return Some(Some(**one)),
                _ => return None,
            }
        }
        Some(None)
    }

    /// "Two pink ones" are skeins, if skeins came before.
    fn whole(&self, item: &str) -> String {
        let (w, (p, _)) = (words(item), split(&self.item));
        match (w.last(), p.last()) {
            (Some(x), Some(head)) if x == "one" || x == "ones" => [&w[..w.len() - 1], std::slice::from_ref(head)].concat().join(" "),
            (Some(x), Some(head)) if among(YOUNG, x) && !w.contains(head) => [w.as_slice(), &p].concat().join(" "),
            _ => item.to_owned(),
        }
    }

    /// The one row with this very name.
    fn again(&self, name: &str) -> Option<usize> {
        let (n, mut same) = (content(name), self.own());
        same.retain(|&r| {
            let old = content(&self.rows[r].name);
            subset(&n, &old) && subset(&old, &n)
        });
        (same.len() == 1).then(|| same[0])
    }

    fn put(&mut self, count: Option<u64>, name: String) {
        self.rows.push(Row { count, name, theirs: false });
        self.last = Some(Last { deed: Deed::Have, row: self.rows.len() - 1, amount: None });
    }

    fn event(&mut self, e: &Event, now: bool, kinds: &Kinds) {
        let (n, item) = (e.amount, self.whole(&e.item));
        let known = !content(&item).is_empty();
        let name = if item.is_empty() { self.item.clone() } else { item.clone() };
        match e.deed {
            Deed::Wish => {
                self.item = name;
                return;
            }
            Deed::Other => {
                self.item.clone_from(&name);
                self.rows.push(Row { count: n, name, theirs: true });
                return;
            }
            // "There are now 17 roses" after 15 roses.
            Deed::Have if now && known && self.again(&name).is_some() => {
                let row = self.again(&name).unwrap();
                self.rows[row].count = n;
                self.item = name;
                self.restated = true;
                return;
            }
            Deed::Have | Deed::Vague => {
                self.item.clone_from(&name);
                self.put(n, name);
                let row = self.rows.last_mut().unwrap();
                for (deed, m) in self.early.drain(..) {
                    row.count = match (row.count, m, deed) {
                        (Some(a), Some(b), Deed::Gain) => a.checked_add(b),
                        (Some(a), Some(b), Deed::Lose) => a.checked_sub(b),
                        _ => None,
                    };
                }
                return;
            }
            Deed::Gain | Deed::Lose | Deed::Fix => {}
        }
        let hit = self.find(&item, kinds);
        if known {
            self.item.clone_from(&item);
        }
        if e.deed == Deed::Fix
            && let Some(last) = &mut self.last
            && (!known || hit == Some(Some(last.row)))
        {
            let row = &mut self.rows[last.row];
            row.count = match (last.deed, row.count, last.amount, n) {
                (Deed::Have, ..) => n,
                (Deed::Lose, Some(c), Some(m), Some(n)) => c.checked_add(m).and_then(|c| c.checked_sub(n)),
                (_, Some(c), Some(m), Some(n)) => c.checked_sub(m).and_then(|c| c.checked_add(n)),
                _ => None,
            };
            last.amount = n;
            return;
        }
        let fresh = match e.deed {
            Deed::Gain => !item.is_empty() && (hit == Some(None) || hit.is_none() && known),
            Deed::Fix => !item.is_empty() && hit == Some(None),
            _ => false,
        };
        if fresh {
            self.put(n, item);
            return;
        }
        let Some(Some(at)) = hit else {
            if self.own().is_empty() {
                self.early.push((e.deed, n));
            } else {
                self.doubt = true;
            }
            return;
        };
        let row = &mut self.rows[at];
        row.count = match (e.deed, row.count, n) {
            (Deed::Fix, _, n) => n,
            (Deed::Gain, Some(a), Some(b)) => a.checked_add(b),
            (_, Some(a), Some(b)) => a.checked_sub(b),
            _ => None,
        };
        let deed = if e.deed == Deed::Fix { Deed::Have } else { e.deed };
        self.last = Some(Last { deed, row: at, amount: n });
    }

    /// "The sopranos and altos": the reader may stop at one of them.
    fn wider(&self, kind: &str, text: &str) -> String {
        let (w, a) = (words(text), words(kind));
        if a.is_empty() || w.len() < a.len() {
            return kind.to_owned();
        }
        let Some(mut i) = (0..=w.len() - a.len()).rev().find(|&i| w[i..i + a.len()] == a) else {
            return kind.to_owned();
        };
        let mut j = i + a.len();
        let listed = |x: &String| {
            !among(SKIP, x) && self.own().iter().any(|&r| subset(std::slice::from_ref(x), &content(&self.rows[r].name)))
        };
        let joins = |x: &String| among(" and plus or ", x);
        if i > 1 && joins(&w[i - 1]) && listed(&w[i - 2]) {
            i -= 2;
            while i > 0 && listed(&w[i - 1]) {
                i -= 1;
            }
        }
        if j + 1 < w.len() && joins(&w[j]) {
            let from = (j + 1..w.len()).find(|&k| !among(" the my a ", &w[k])).unwrap_or(w.len());
            let to = (from..w.len()).find(|&k| !listed(&w[k])).unwrap_or(w.len());
            if to > from {
                j = to;
            }
        }
        w[i..j].join(" ")
    }

    fn answer(&mut self, kind: &str, text: &str, kinds: &Kinds) -> Option<Said> {
        let (own, all) = (self.own(), sentences(text));
        let ws = asking(question(&all, kind));
        let has = |list: &str| ws.iter().any(|w| among(list, w));
        if own.len() < self.rows.len() && (!has(MINE) || has(" both between together ")) {
            return None;
        }
        let mut kind = self.wider(kind, text);
        // A word in the question that nothing explains may narrow it.
        let low = &ws;
        let named_words = words(&kind);
        // A word that is not about the whole list picks out a part of it: a
        // person, a place, a day. Only words that opened the one sentence
        // that gave the list are about all of it.
        let alike = |a: &usize, b: &usize| {
            let (a, b) = (content(&self.rows[*a].name), content(&self.rows[*b].name));
            subset(&a, &b) && subset(&b, &a)
        };
        let twice = (1..own.len()).any(|i| own[..i].iter().any(|a| alike(a, &own[i])));
        let whole = self.statements == 1 && !twice;
        // "How many does Bo have?" asks about Bo alone, whoever told the list.
        let person = |i: usize| i > 0 && among(" does did do has ", &low[i - 1]);
        // "Did I pack 5?" after "I bought 5". "On the box" after "in the box".
        let told = |w: &String| DONE.iter().any(|v| among(v, w) && self.heard.iter().any(|x| among(v, x)));
        let moved = (1..low.len()).any(|i| {
            among(" on under behind beside above below near by ", &low[i - 1])
                && !self.lead.contains(&low[i - 1])
                && low[i..].iter().take(3).any(|w| self.lead.contains(w) && !among(PLAIN, w))
        });
        let someone = (1..low.len()).any(|i| among(" does did do can ", &low[i - 1]) && among(" he she it they you ", &low[i]));
        // "What else?" counts nothing.
        if content(&kind).is_empty() && !has(" many count counting total number tally sum altogether ") {
            self.doubt = true;
            return None;
        }
        // "Did we buy?" after "I bought".
        let ours = has(" did ") && has(" we ") && !["we", "our", "us"].iter().any(|w| self.heard.contains(*w));
        // "Do I buy?" after "I bought".
        let tense = has(" do does ")
            && low.iter().any(|w| DONE.iter().any(|v| among(v, w)) && !self.heard.contains(w) && !among(" need keep ", w));
        if moved || someone || ours || tense || twice && self.statements > 1 {
            return None;
        }
        let leftover: Vec<&String> = low
            .iter()
            .enumerate()
            .filter(|(i, w)| {
                !named_words.contains(w)
                    && !w.starts_with(|c: char| c.is_ascii_digit())
                    && !told(w)
                    && !spellings(w).iter().any(|x| among(PLAIN, x) || whole && !person(*i) && self.lead.contains(x))
            })
            .map(|(_, w)| w)
            .collect();
        if !leftover.is_empty() {
            // "How many did Bo steal?" tells of something the list does not have.
            if leftover.iter().any(|w| !spellings(w).iter().any(|x| self.heard.contains(x))) {
                self.doubt = true;
            }
            return None;
        }
        if has(NARROW) || has(EARLIER) || self.restated && has(" did was were ") || has(" much different ") || has(" left remaining ") && !self.lost {
            return None;
        }
        if content(&kind).is_empty() && !self.kind.is_empty() && !named_words.iter().any(|w| among(ALL, w)) {
            kind.clone_from(&self.kind);
        }
        self.kind.clone_from(&kind);
        if self.doubt || own.is_empty() {
            return None;
        }
        if let Some(x) = kind.strip_suffix(" ones").or(kind.strip_suffix(" one"))
            && !self.asked.is_empty()
            && !content(&kind).is_empty()
        {
            kind = format!("{x} {}", self.asked);
        }
        let mut fits: Vec<(usize, Fit)> = vec![];
        if let Some(head) = content(&kind).last() {
            self.asked.clone_from(head);
            let names = own.iter().any(|&r| named(&self.rows[r].name, &kind));
            let exact = own.iter().any(|&r| content(&self.rows[r].name) == content(&kind));
            for &r in &own {
                let name = &self.rows[r].name;
                let mut fit = match content(name).is_empty() {
                    true if own.len() == 1 => Fit::Yes,
                    true => Fit::Unsure,
                    false => kinds.fit(name, &kind),
                };
                // "2 birds and 4 storks": the person tells them apart.
                if exact && fit == Fit::Yes && !near(name, &kind) {
                    fit = Fit::Unsure;
                    fits.push((r, fit));
                    continue;
                }
                // The question names something on the list. Only a stated link adds more.
                if names && fit == Fit::Unsure && !near(name, &kind) && !content(name).is_empty() {
                    fit = Fit::No;
                }
                fits.push((r, fit));
            }
        } else {
            fits = own.iter().map(|&r| (r, Fit::Yes)).collect();
        }
        // "Cats and dogs" when no cat was named.
        let asked = parts(&kind);
        let met = |p: &String| content(p).is_empty() || fits.iter().any(|f| kinds.one(&self.rows[f.0].name, p) == Fit::Yes);
        if asked.len() > 1 && !asked.iter().all(met) {
            return None;
        }
        let pick = |want: Fit| fits.iter().filter(|f| f.1 == want).map(|f| &self.rows[f.0]).collect::<Vec<_>>();
        let (yes, no, unsure) = (pick(Fit::Yes), pick(Fit::No), pick(Fit::Unsure));
        // 9 red lemons and 4 lemons may be some of the same ones. So may 9 women and 4 teachers.
        let person = |w: &String| spellings(w).iter().any(|x| among(" man woman boy girl adult child kid person ", x));
        let people = content(&kind).last().is_some_and(|k| spellings(k).iter().any(|x| x == "person"));
        let shared = |a: &Row, b: &Row| {
            let (a, b) = (content(&a.name), content(&b.name));
            subset(&a, &b) != subset(&b, &a) && !a.is_empty() && !b.is_empty()
                || people && a.last().is_some_and(person) != b.last().is_some_and(person)
        };
        if (1..yes.len()).any(|i| yes[..i].iter().any(|a| shared(a, yes[i]))) {
            return None;
        }
        let sum = |rows: &[&Row]| rows.iter().try_fold(0u64, |a, r| a.checked_add(r.count?));
        if yes.is_empty() {
            let n = sum(&unsure).filter(|_| !unsure.is_empty())?;
            let names = and(&unsure.iter().map(|r| r.name.clone()).collect::<Vec<_>>());
            return Some(Said::Clarify(format!("Should I count the {names} as {kind}? That would make {n}.")));
        }
        // "Altogether" beside something only the learned score left out.
        if has(" altogether together total all combined ")
            && parts(&kind).len() == 1
            && no.iter().any(|r| kinds.guess(&r.name, &kind))
        {
            return None;
        }
        if let Some(r) = yes.iter().find(|r| r.count.is_none()) {
            return Some(Said::Clarify(format!("How many {} exactly? I don't have an exact number.", r.name)));
        }
        let total = sum(&yes)?;
        let what = if content(&kind).is_empty() { "in all".to_owned() } else { kind.clone() };
        if !unsure.is_empty() {
            let names = and(&unsure.iter().map(|r| r.name.clone()).collect::<Vec<_>>());
            let both = sum(&unsure).and_then(|n| n.checked_add(total));
            let numbers = both.map_or_else(String::new, |n| format!(" It's {total} without and {n} with."));
            return Some(Said::Clarify(format!("Should I count the {names} as {what}?{numbers}")));
        }
        let listed = |rows: &[&Row]| {
            and(&rows
                .iter()
                .filter(|r| r.count != Some(0))
                .map(|r| r.count.map_or_else(|| r.name.clone(), |n| format!("{n} {}", r.name)))
                .collect::<Vec<_>>())
        };
        // "What is a haiku?" counts nothing.
        if total == 1 && yes.len() == 1 && self.rows.len() == 1 && !has(" many much total count number ") {
            return None;
        }
        let mut said = format!("From your list, that's {total} {what}");
        if yes.len() > 1 && total > 0 {
            said += &format!(": {}", listed(&yes));
        }
        said.push('.');
        let left = listed(&no);
        if !left.is_empty() {
            said += &format!(" I left out {left}.");
        }
        self.evidence = [(&yes, true), (&no, false)]
            .iter()
            .flat_map(|(rows, counted)| rows.iter().map(|r| (r.count.unwrap_or(0), r.name.clone(), *counted)))
            .collect();
        Some(Said::Answer(said))
    }

    fn hear(&mut self, text: &str) {
        for w in words(text) {
            self.heard.extend(spellings(&w));
        }
    }

    fn take(&mut self, read: &Read, text: &str, kinds: &Kinds) -> Option<Said> {
        self.unsure = self.unsure.max(read.unsure);
        let now = words(text).iter().any(|w| w == "now") && (!self.rows.is_empty() || read.events.len() > 1);
        // A later message nobody understood may have changed the list.
        let first = self.rows.is_empty() && self.early.is_empty();
        if !first && read.events.is_empty() && read.ask.is_none() {
            self.doubt = true;
        }
        self.lost |= read.events.iter().any(|e| e.deed == Deed::Lose);
        for e in &read.events {
            self.event(e, now, kinds);
        }
        // "Each has 5" or "5 more than Bo": not a plain amount.
        let tokens = reader::tokens(text);
        let compared = |i: usize| match tokens[i].as_str() {
            "half" => !among(" a dozen ", tokens.get(i + 1).map_or("", String::as_str)),
            "as" => i > 1 && tokens[..i - 1].iter().rev().take(4).any(|w| w == "as"),
            "a" | "an" => tokens.get(i + 1).is_some_and(|w| among(SPAN, w)),
            w => among(RATIO, w),
        };
        let all = sentences(text);
        let asks = question(&all, read.ask.as_deref().unwrap_or("")).to_owned();
        if !read.events.is_empty() {
            let told: Vec<_> = all.iter().filter(|s| read.ask.is_none() || **s != asks).collect();
            let hedged = told.iter().any(|s| words(s).iter().any(|w| among(HEDGE, w)));
            let rough = (1..tokens.len()).any(|i| {
                reader::counts(&tokens[i]) && among(ABOUT, &tokens[i - 1]) || tokens[i] == "dozen" && tokens[i - 1] == "couple"
            });
            // A shopping list is not what the person has.
            let rough = rough || tokens.windows(2).any(|w| w[1] == "list" && among(" shopping wish ", &w[0]));
            // "Wasn't it 12?"
            let wondered = read.ask.is_none() && text.contains('?');
            // "There are 9 bikes. Bo owns three."
            let owned = self.lost && tokens.iter().any(|w| among(" owns belong belongs ", w));
            if (0..tokens.len()).any(compared) || hedged || rough || wondered || owned {
                self.doubt = true;
            }
            for s in &all {
                let ws = reader::tokens(s);
                if let Some(at) = ws.iter().position(|w| reader::counts(w)) {
                    if self.statements == 0 {
                        self.lead = ws[..at].iter().flat_map(|w| spellings(w)).collect();
                    }
                    self.statements += 1;
                }
            }
        }
        for s in all.iter().filter(|s| **s != asks) {
            self.hear(s);
        }
        let said = match &read.ask {
            Some(kind) => self.answer(kind, text, kinds),
            None if read.events.is_empty() || self.doubt || self.rows.iter().any(|r| r.count.is_none() || r.theirs) => None,
            None => {
                let rows: Vec<_> = self.rows.iter().filter_map(|r| Some(format!("{} {}", r.count?, r.name))).collect();
                (rows.len() > 1).then(|| Said::Noted(format!("I have {}.", and(&rows))))
            }
        };
        self.hear(text);
        said.filter(|_| self.unsure <= UNSURE)
    }

    pub(crate) fn step(prior: Option<Self>, raw: &str, lexicon: &Predicates) -> (Option<Self>, Option<Said>) {
        // Nothing to count: no list yet and no amount in the message.
        let counts = |w: &String| reader::counts(w);
        if prior.is_none() && !reader::tokens(raw).iter().any(counts) {
            return (None, None);
        }
        let Some(read) = lexicon.reader.read(raw, prior.is_none()) else {
            return (None, None);
        };
        if prior.is_none() && read.events.is_empty() {
            return (None, None);
        }
        let mut list = prior.unwrap_or_default();
        let said = list.take(&read, raw, &Kinds(lexicon));
        (Some(list), said)
    }

    /// How sure the reader was of its weakest choice, out of a thousand.
    pub(crate) fn sure(&self) -> u32 {
        1000 - self.unsure.min(1000)
    }

    /// The amounts behind the last total.
    pub(crate) fn uses(&self) -> Vec<String> {
        self.evidence.iter().filter(|e| e.2).map(|e| e.0.to_string()).collect()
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

fn and(names: &[String]) -> String {
    match names {
        [] => String::new(),
        [one] => one.clone(),
        [most @ .., last] => format!("{} and {last}", most.join(", ")),
    }
}
