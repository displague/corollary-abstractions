//! "times 30", "now divide it by 6": the last result, carried on (ADR 0248).
//! It reads only what every other skill left alone, and shows the calculation.
use crate::{
    phrase::{Word, any, bare, sentences},
    predicates::Predicates,
    session::{Kind, Reply},
};

/// An exact amount.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct Ratio {
    pub(crate) n: i128,
    pub(crate) d: i128,
}

fn gcd(a: i128, b: i128) -> i128 {
    if b == 0 { a.abs().max(1) } else { gcd(b, a % b) }
}

const MOST: i128 = 1_000_000_000_000_000_000;

impl Ratio {
    pub(crate) fn new(n: i128, d: i128) -> Option<Self> {
        if d == 0 {
            return None;
        }
        let g = gcd(n, d) * d.signum();
        let r = Self { n: n / g, d: d / g };
        (r.n.abs() <= MOST && r.d <= MOST).then_some(r)
    }
    pub(crate) fn whole(n: i128) -> Self {
        Self { n, d: 1 }
    }
    pub(crate) fn add(self, o: Self) -> Option<Self> {
        Self::new(self.n.checked_mul(o.d)?.checked_add(o.n.checked_mul(self.d)?)?, self.d.checked_mul(o.d)?)
    }
    pub(crate) fn neg(self) -> Self {
        Self { n: -self.n, d: self.d }
    }
    pub(crate) fn mul(self, o: Self) -> Option<Self> {
        Self::new(self.n.checked_mul(o.n)?, self.d.checked_mul(o.d)?)
    }
    pub(crate) fn div(self, o: Self) -> Option<Self> {
        Self::new(self.n.checked_mul(o.d)?, self.d.checked_mul(o.n)?)
    }
    pub(crate) fn parse(text: &str) -> Option<Self> {
        let text = text.replace(',', "");
        if let Some((a, b)) = text.split_once('/') {
            return Self::new(a.parse().ok()?, b.parse().ok()?);
        }
        let (a, b) = text.split_once('.').unwrap_or((&text, ""));
        if a.is_empty() || b.len() > 9 || !(a.to_owned() + b).chars().all(|c| c.is_ascii_digit()) {
            return None;
        }
        Self::new(format!("{a}{b}").parse().ok()?, 10i128.pow(b.len() as u32))
    }
    /// "12", "2.5" or "7/3 (about 2.333)".
    pub(crate) fn text(self) -> String {
        let (mut d, mut twos, mut fives) = (self.d, 0u32, 0u32);
        while d % 2 == 0 {
            (d, twos) = (d / 2, twos + 1);
        }
        while d % 5 == 0 {
            (d, fives) = (d / 5, fives + 1);
        }
        let places = twos.max(fives);
        if self.d == 1 {
            self.n.to_string()
        } else if d == 1 && places <= 9 {
            let scaled = self.n.abs() * 10i128.pow(places) / self.d;
            let (whole, part) = (scaled / 10i128.pow(places), scaled % 10i128.pow(places));
            format!("{}{whole}.{part:0>1$}", if self.n < 0 { "-" } else { "" }, places as usize)
        } else {
            format!("{}/{} (about {:.3})", self.n, self.d, self.n as f64 / self.d as f64)
        }
    }
    pub(crate) fn parts(self) -> (i128, i128) {
        (self.n, self.d)
    }
    pub(crate) fn short(self) -> String {
        let t = self.text();
        t.split(" (").next().unwrap_or_default().to_owned()
    }
}

#[derive(Clone, Debug, Default)]
pub(crate) struct Carry {
    last: Option<Ratio>,
    /// The result was carried on in the last message.
    steps: Option<String>,
}

const OPEN: &[&str] = &[
    "and", "now", "then", "ok", "okay", "next", "please", "so", "also", "finally", "great", "cool", "thanks", "nice", "well",
    "alright", "actually", "hmm", "let", "us", "after", "can", "could", "you", "perfect", "lastly", "hey", "i", "want", "to",
    "need", "would", "like", "just", "if", "what", "is", "about", "how", "much", "got", "we", "should", "do", "it's", "but", "will",
];
const CLOSE: &[&str] = &["please", "now", "then", "again", "equal", "equals", "=", "make", "give", "me", "thanks", "be", "come", "to", "get", "too", "instead", "for", "do", "i", "what", "would", "is", "it", "that", "will", "if", "you"];
const THAT: &str = "that|it|this|result|answer|total|number|sum|product|one|everything|whatever";

impl Carry {
    /// What the last reply came to, if it came to one number.
    pub(crate) fn said(&mut self, raw: &str, reply: &Reply, personal: bool) {
        self.steps = self.steps.take().filter(|_| reply.carried.is_some());
        if personal || reply.carried.is_some() {
            return;
        }
        let answered = reply.kind == Kind::Answer || reply.earlier.is_some();
        if answered {
            self.last = (reply.scaling.is_none()).then(|| stated(&reply.text)).flatten();
        } else if reply.kind != Kind::Defer || raw.chars().any(|c| c.is_ascii_digit()) {
            // New amounts: "times 2" may now mean those.
            self.last = None;
        }
    }

    pub(crate) fn last(&self) -> Option<Ratio> {
        self.last
    }

    /// Another skill worked this out.
    pub(crate) fn set(&mut self, value: Option<Ratio>, text: &str) {
        self.last = value;
        self.steps = Some(text.to_owned());
    }

    pub(crate) fn why(&self) -> Option<&str> {
        self.steps.as_deref()
    }

    /// "Split that between 4 people" is about the result, not four new people.
    pub(crate) fn meant(&self, raw: &str) -> bool {
        self.last.is_some()
            && sentences(raw).iter().flat_map(|(w, _)| w).any(|w| matches!(w.key.as_str(), "that" | "it" | "this" | "result" | "answer"))
    }

    pub(crate) fn hear(&mut self, raw: &str, lex: &Predicates) -> Option<(Kind, String)> {
        let said = sentences(raw);
        // "Nice. Now divide it by 6."
        let words: Vec<Word> = said.into_iter().flat_map(|(w, _)| w.into_iter().chain([Word { key: ",".into(), shown: ",".into() }])).flat_map(usual).collect();
        let (mut value, mut shown, mut first) = (self.last, String::new(), true);
        let (mut asked, mut start) = (false, true);
        let mut signs = vec![];
        let parts = steps(&words);
        for (i, &(part, joined)) in parts.iter().enumerate() {
            // "what's the final number?" and "in a hurry, ..."
            let idle = |w: &Word| !w.key.contains(|c: char| c.is_ascii_digit()) && !DO.contains(&w.key.as_str()) && !matches!(w.key.as_str(), "if" | "unless" | "when" | "not" | "never" | "half" | "that" | "it") && lex.numbers.lookup(&w.key).is_none();
            let ends = any(&[&format!("?the|my ?last|final|new {THAT}")], part).is_some();
            if parts.len() > 1 && (ends || i == 0 && part.iter().all(idle) && read(part, lex).is_none()) {
                continue;
            }
            // "100 plus 50" starts again.
            if i == 0 && let Some((a, sign, b)) = fresh(part, lex) {
                let step = Step { sign: Some(sign), by: Some(b), turned: false, root: false };
                let (to, how) = step.apply(a)?;
                signs.push(sign);
                (value, shown, first, asked, start) = (Some(to), how, false, true, false);
                continue;
            }
            let step = read(part, lex)?;
            if let Some(more) = step.sign {
                // "plus 2 times 3" has two answers.
                if !joined && matches!(signs.last(), Some('+' | '-')) && matches!(more, '*' | '/') {
                    return None;
                }
                signs.push(more);
            }
            asked = true;
            let Some(from) = value else { continue };
            let Some((to, how)) = step.apply(from) else {
                if step.root && from.n > 0 {
                    return Some((Kind::Answer, format!("√{} is about {:.4}. It has no end, so I'll carry on from {}.", from.short(), (from.n as f64 / from.d as f64).sqrt(), from.short())));
                }
                return Some((Kind::Clarify, format!("I have {}, and I can't work that out exactly.", from.short())));
            };
            if !first {
                shown.push_str(", then ");
            }
            first = false;
            shown.push_str(&how);
            value = Some(to);
        }
        if !asked {
            return None;
        }
        let Some(to) = value else {
            return Some((Kind::Clarify, "I don't have one result to carry on from. Which number should I start with?".into()));
        };
        self.steps = Some(if start { format!("I carried on from {}, the last result: {shown}.", self.last?.short()) } else { format!("I worked it out step by step: {shown}.") });
        self.last = Some(to);
        Some((Kind::Answer, format!("{shown}.")))
    }
}

/// "x7" is two words, and "halving" is "halve".
fn usual(mut w: Word) -> Vec<Word> {
    if let Some(n) = w.key.strip_prefix(['x', '×']).filter(|n| !n.is_empty() && n.chars().all(|c| c.is_ascii_digit())) {
        return ["x", n].map(|k| Word { key: k.into(), shown: k.into() }).into();
    }
    for (said, base) in [("halving", "halve"), ("doubling", "double"), ("tripling", "triple"), ("squaring", "square"), ("cubing", "cube"), ("adding", "add"), ("subtracting", "subtract"), ("multiplying", "multiply"), ("dividing", "divide"), ("taking", "take"), ("splitting", "split"), ("increasing", "increase"), ("decreasing", "decrease"), ("reducing", "reduce")] {
        if w.key == said {
            w.key = base.into();
        }
    }
    vec![w]
}

/// The one number an answer states.
fn stated(text: &str) -> Option<Ratio> {
    let first = text.split(". ").next()?.trim_end_matches('.');
    if first.contains("about ") || first.contains(" or ") {
        return None;
    }
    let words: Vec<&str> = first.split(' ').map(|w| w.trim_matches(|c: char| matches!(c, ',' | '"' | '(' | ')' | '$' | '%' | ':' | '“' | '”'))).collect();
    let numbers: Vec<(usize, Ratio)> = words
        .iter()
        .enumerate()
        .filter_map(|(i, w)| {
            let (w, minus) = w.strip_prefix('-').map_or((*w, false), |w| (w, true));
            Ratio::parse(w).map(|r| (i, if minus { r.neg() } else { r }))
        })
        .collect();
    // "3 1/2"
    if let [(i, a), (j, b)] = numbers[..]
        && j == i + 1
        && a.d == 1
        && b.d > 1
    {
        return a.add(b);
    }
    let after = |i: usize| i > 0 && matches!(words[i - 1].to_lowercase().as_str(), "that's" | "=" | "gives" | "to" | "takes" | "is");
    match numbers[..] {
        [(_, one)] => Some(one),
        _ => {
            let mut said = numbers.iter().filter(|(i, _)| after(*i));
            let one = said.next()?.1;
            said.next().is_none().then_some(one)
        }
    }
}

const DO: &[&str] = &["times", "plus", "minus", "+", "-", "*", "/", "×", "÷", "−", "multiply", "divide", "add", "subtract", "double", "halve", "triple", "take", "square", "cube", "multiplied", "divided"];

/// One operation at a time, and whether a word such as "then" came before it.
fn steps(words: &[Word]) -> Vec<(&[Word], bool)> {
    let (mut out, mut from, mut joined) = (vec![], 0, true);
    let mut done = |from: usize, to: usize, joined: bool| {
        let part = bare(&words[from..to], OPEN, &[]);
        if !part.is_empty() {
            out.push((part, joined));
        }
    };
    for (i, w) in words.iter().enumerate() {
        if matches!(w.key.as_str(), "then" | ",") || w.key == "and" && words.get(i + 1).is_some_and(|w| DO.contains(&w.key.as_str()) || w.key == "then") {
            done(from, i, joined);
            (from, joined) = (i + 1, true);
        } else if i > from && DO[..10].contains(&w.key.as_str()) && words[from..i].iter().any(|w| w.key.starts_with(|c: char| c.is_ascii_digit()))
            && bare(&words[from..i], OPEN, &[]).len() > 1
        {
            done(from, i, joined);
            (from, joined) = (i, false);
        }
    }
    done(from, words.len(), joined);
    out
}

/// "144 divided by 12"
fn fresh(words: &[Word], lex: &Predicates) -> Option<(Ratio, char, Ratio)> {
    let words = bare(words, &["calculate", "compute", "work", "out", "find", "evaluate", "solve", "the", "value", "of", "start", "with", "first", "me", "tell", "begin", "by", "do", "hi", "hello"], &["please", "equal", "equals", "=", "first", "make", "come", "to", "do", "is", "what", "me", "for"]);
    [
        ('*', &["* times|x|*|×|multiplied *", "* multiplied by *", "multiply * by|and|with *", "product of * and *"] as &[&str]),
        ('/', &["* divided by *", "* /|÷|over *", "divide * by *"]),
        ('+', &["* plus|+ *", "add * and|to *", "sum of * and *", "* and * added"]),
        ('-', &["* minus|-|− *"]),
    ]
    .iter()
    .find_map(|(sign, p)| {
        let f = any(p, words)?;
        Some((amount(f[0], lex)?, *sign, amount(f[1], lex)?))
    })
}

struct Step {
    sign: Option<char>,
    by: Option<Ratio>,
    /// "subtract it from 100": the result comes second.
    turned: bool,
    root: bool,
}

impl Step {
    fn apply(&self, a: Ratio) -> Option<(Ratio, String)> {
        if self.root {
            let root = |n: i128| {
                let r = (n as f64).sqrt().round() as i128;
                (n >= 0 && r * r == n).then_some(r)
            };
            let r = Ratio::new(root(a.n)?, root(a.d)?)?;
            return Some((r, format!("√{} = {}", a.short(), r.text())));
        }
        let b = self.by.unwrap_or(a);
        let (x, y) = if self.turned { (b, a) } else { (a, b) };
        let (to, sign) = match self.sign? {
            '+' => (x.add(y)?, '+'),
            '-' => (x.add(y.neg())?, '-'),
            '*' => (x.mul(y)?, '×'),
            '/' => (x.div(y)?, '÷'),
            _ => {
                let cube = a.mul(a)?.mul(a)?;
                return Some((cube, format!("{}³ = {}", a.short(), cube.text())));
            }
        };
        let show = |r: Ratio| if r.d > 1 && r.short().contains('/') || r.n < 0 { format!("({})", r.short()) } else { r.short() };
        Some((to, format!("{} {sign} {} = {}", show(x), show(y), to.text())))
    }
}

fn amount(words: &[Word], lex: &Predicates) -> Option<Ratio> {
    let words = bare(words, &["another", "by", "exactly", "$"], &["more", "%", "percent", "dollars"]);
    match words {
        [w] if w.key == "itself" => None,
        [w] => Ratio::parse(&w.key).or_else(|| lex.numbers.lookup(&w.key).map(|n| Ratio::whole(n.0.into()))).or(match w.key.as_str() {
            "half" => Ratio::new(1, 2),
            "dozen" => Some(Ratio::whole(12)),
            "hundred" => Some(Ratio::whole(100)),
            "thousand" => Some(Ratio::whole(1000)),
            _ => None,
        }),
        [m, w] if m.key == "-" || m.key == "negative" || m.key == "minus" => amount(std::slice::from_ref(w), lex).map(Ratio::neg),
        [a, w] if matches!(a.key.as_str(), "a" | "one") && matches!(w.key.as_str(), "hundred" | "thousand" | "dozen") || a.key == "a" => amount(std::slice::from_ref(w), lex),
        [a, s, b] if s.key == "/" => amount(std::slice::from_ref(a), lex)?.div(amount(std::slice::from_ref(b), lex)?),
        _ => None,
    }
}

fn read(words: &[Word], lex: &Predicates) -> Option<Step> {
    let that = |p: &str| -> Vec<String> {
        let full = format!("?the|my ?last|final|whole|new|same {THAT}");
        if p.contains("?THAT") { vec![p.replace("?THAT", ""), p.replace("?THAT", &full)] } else { vec![p.replace("THAT", &full)] }
    };
    let any = |p: &[&str], w: &[Word]| -> Option<Vec<Vec<Word>>> {
        let p: Vec<String> = p.iter().flat_map(|p| that(p)).collect();
        any(&p.iter().map(String::as_str).collect::<Vec<_>>(), w).map(|f| f.into_iter().map(<[Word]>::to_vec).collect())
    };
    let step = |sign, by| Some(Step { sign: Some(sign), by, turned: false, root: false });
    // "a quarter of that, please": one closing word at a time.
    for end in (1..=words.len()).rev() {
        if end < words.len() && words[end].key != "," && !CLOSE.contains(&words[end].key.as_str()) {
            break;
        }
        let words = &words[..end];
        let all = |p: &[&str]| any(p, words).is_some();
        // No amount.
        if all(&["double ?THAT", "THAT doubled", "twice THAT", "doubled", "two times THAT"]) {
            return step('*', Some(Ratio::whole(2)));
        }
        if all(&["triple ?THAT", "THAT tripled", "tripled"]) {
            return step('*', Some(Ratio::whole(3)));
        }
        if all(&["quadruple ?THAT", "THAT quadrupled"]) {
            return step('*', Some(Ratio::whole(4)));
        }
        if all(&["halve ?THAT", "?take|get|find|give ?me half ?of ?THAT", "cut|split|divide|chop ?THAT in|into half", "cut|split|divide ?THAT in|into two", "THAT halved|cut|split ?in ?half", "halved", "in half"]) {
            return step('/', Some(Ratio::whole(2)));
        }
        if all(&["square ?THAT", "THAT squared", "squared", "THAT times itself", "times itself", "multiply ?THAT by itself"]) {
            return step('*', None);
        }
        if all(&["cube ?THAT", "THAT cubed", "cubed"]) {
            return step('^', None);
        }
        if all(&["?take|find|get|the ?the square root ?of ?THAT", "square root THAT"]) {
            return Some(Step { sign: None, by: None, turned: false, root: true });
        }
        for (p, d) in [("third", 3), ("quarter", 4), ("fourth", 4), ("fifth", 5), ("tenth", 10), ("sixth", 6), ("eighth", 8)] {
            if all(&[&format!("?take|get|find a|one {p} of THAT"), &format!("?take|get|find a|one {p}")]) {
                return step('/', Some(Ratio::whole(d)));
            }
        }
        // A share of it.
        if let Some(f) = any(&["?take|find|get * %|percent of THAT"], words) {
            return step('*', Some(amount(&f[0], lex)?.div(Ratio::whole(100))?));
        }
        for (p, more) in [("increase|raise|grow ?THAT by * %|percent", true), ("decrease|reduce|lower|cut ?THAT by * %|percent", false), ("add * %|percent", true), ("take * %|percent off ?THAT", false)] {
            if let Some(f) = any(&[p], words) {
                let share = amount(&f[0], lex)?.div(Ratio::whole(100))?;
                return step('*', Some(Ratio::whole(1).add(if more { share } else { share.neg() })?));
            }
        }
        if words.iter().any(|w| matches!(w.key.as_str(), "%" | "percent")) {
            return None;
        }
        // "100 minus that"
        for (sign, p) in [('-', &["* minus|- THAT", "subtract|take ?away THAT from *", "take THAT away from *"] as &[&str]), ('/', &["* divided by THAT", "* / THAT", "divide * by THAT"])] {
            if let Some(f) = any(p, words)
                && let Some(by) = amount(&f[0], lex)
            {
                return Some(Step { sign: Some(sign), by: Some(by), turned: true, root: false });
            }
        }
        for (sign, p) in [
            ('*', &["?THAT times|x|*|× *", "multiply|multiplied|times ?THAT by|times *", "THAT multiplied by *", "multiply * ?by ?with THAT", "* times THAT", "times THAT by *", "multiply ?THAT *"] as &[&str]),
            ('/', &["?THAT /|÷|over *", "divide|divided ?THAT by *", "THAT divided by *", "split|share ?THAT ?up ?evenly|equally by|into|between|among|across * ?equal|even ?ways|parts|people|groups|friends|pieces|kids", "split|share ?THAT * ways", "divide|divided ?THAT into|among|between * ?equal ?parts|groups|ways|people"]),
            ('+', &["?THAT plus|+ *", "add * ?more ?on ?to ?THAT", "add * on top", "add * ?more", "increase|raise|bump THAT ?up by *", "THAT and * more", "* more", "with * added", "THAT with * added", "increase by *", "throw|toss|put in * ?more", "add THAT to|and *"]),
            ('-', &["?THAT minus|less|-|− *", "subtract|deduct|remove|drop * ?from ?THAT", "take ?away|off * ?away|off ?from ?THAT", "knock|drop|shave * off ?of ?THAT", "knock off *", "decrease|reduce|lower|drop THAT ?down by *", "decrease|reduce by *", "* less ?than ?THAT", "* fewer", "take * away|off ?from ?of ?THAT", "minus|remove|lose *"]),
        ] {
            if let Some(f) = any(p, words)
                && let Some(by) = amount(&f[0], lex)
            {
                return step(sign, Some(by));
            }
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn amounts_are_exact_and_read_back() {
        for (n, d, text) in [(12, 1, "12"), (5, 2, "2.5"), (-5, 4, "-1.25"), (7, 3, "7/3 (about 2.333)"), (1, 100, "0.01")] {
            assert_eq!(Ratio::new(n, d).unwrap().text(), text);
        }
        assert_eq!(Ratio::parse("1,200.5"), Ratio::new(2401, 2));
        assert_eq!(Ratio::parse("x"), None);
    }

    #[test]
    fn an_answer_states_one_number() {
        assert_eq!(stated("From your report, that's 9 lemons."), Some(Ratio::whole(9)));
        assert_eq!(stated("48"), Some(Ratio::whole(48)));
        assert_eq!(stated("Bob has 4 and Amy has 5."), None);
        assert_eq!(stated("That's 3 1/2 hours."), Ratio::new(7, 2));
        assert_eq!(stated("True"), None);
    }
}
