//! Everyday maths, worked out exactly: percentages, powers, averages, primes,
//! units and small equations (ADR 0251). The whole message has to be read.
use crate::{
    carry::Ratio,
    phrase::{Word, any, bare, sentences},
    predicates::Predicates,
};

const OPEN: &[&str] = &[
    "what", "is", "are", "how", "much", "calculate", "compute", "work", "out", "find", "evaluate", "solve", "tell", "me", "can", "could", "would", "will", "you", "please", "ok", "okay", "so", "hi", "hey", "hello", "and", "now", "quick", "question", "q", "just", "the", "value", "of",
    "i", "need", "want", "to", "know", "answer", "for", "um", "hmm", "then", "also", "wait", "help", "with", "figure", "give", "do", "does", "let", "us", "be", "simplify", "whatis", "thanks", "great", "nice", "cool", "got", "it", "alright", "well", "maths", "math", "check", "by", "my", "homework", "like", "real", "about", "exactly", "pls", "plz", "say", "right", "curious", "if", "was", "wondering", "remind", "come", "on", "again", "total",
];
const CLOSE: &[&str] = &[
    "please", "pls", "plz", "added", "up", "together", "thanks", "thank", "you", "equal", "equals", "=", "now", "then", "exactly", "again", "what", "is", "are", "in", "total", "come", "to", "for", "me", "make", "be", "as", "a", "decimal", "number", "roughly", "approximately", "btw", "lol", "anyway", "how", "much", "i", "forgot", "answer", "the", "do", "work", "out", "altogether", "give", "get", "we", "value", "of", "quick", "dollars", "bucks", "euros", "pounds", "exact", "again", "asap", "quickly", "s",
];

enum Found {
    Exact(Ratio),
    /// A root that never ends.
    Near(f64),
}

pub(crate) struct Answer {
    pub(crate) text: String,
    /// To carry on from.
    pub(crate) value: Option<Ratio>,
}

fn said(text: impl Into<String>, value: Option<Ratio>) -> Option<Answer> {
    Some(Answer { text: text.into(), value })
}

fn whole(r: Ratio) -> Option<i128> {
    (r.parts().1 == 1).then_some(r.parts().0)
}

fn show(r: Ratio) -> String {
    let (n, d) = r.parts();
    let t = r.text();
    // Long decimals are for machines.
    if d > 1 && !t.contains('/') && t.split_once('.').is_some_and(|(_, p)| p.len() > 5) {
        return format!("{t} (about {})", near(n as f64 / d as f64));
    }
    t
}

fn near(x: f64) -> String {
    let places = if x.abs() >= 1000.0 { 2 } else if x.abs() >= 1.0 { 3 } else { 5 };
    let t = format!("{x:.places$}");
    t.trim_end_matches('0').trim_end_matches('.').to_owned()
}

fn hundredth(r: Ratio) -> Option<Ratio> {
    r.div(Ratio::whole(100))
}

/// What a message about everyday maths is worth. `last` is what "that" means.
pub(crate) fn hear(raw: &str, last: Option<Ratio>, lex: &Predicates) -> Option<Answer> {
    small_hear(raw, last, lex).or_else(|| said(crate::big::hear(raw)?, None))
}

fn small_hear(raw: &str, last: Option<Ratio>, lex: &Predicates) -> Option<Answer> {
    if raw.chars().count() > 250 {
        return None;
    }
    // "5!" is a sum, and "I have 5!" is not read as one.
    let mut text = String::new();
    for (i, c) in raw.char_indices() {
        let digit = raw[..i].ends_with(|c: char| c.is_ascii_digit());
        text.push_str(if c == '!' && digit && !raw[i + 1..].starts_with(['!', '=']) { " factorial " } else { &raw[i..i + c.len_utf8()] });
    }
    let parts: Vec<Vec<Word>> = sentences(&text.replace('√', " sqrt ").replace('²', " squared ").replace('³', " cubed ").replace("°", " ").replace("**", "^"))
        .into_iter()
        .map(|(w, _)| w.into_iter().flat_map(apart).collect())
        .collect();
    let idle = |w: &[Word]| w.iter().all(|w| w.key == "," || OPEN.contains(&w.key.as_str()) || CLOSE.contains(&w.key.as_str()));
    let real: Vec<&Vec<Word>> = parts.iter().filter(|w| !idle(w)).collect();
    let m = Maths { last, lex };
    if let [one] = real[..]
        && let Some(a) = m.ask(one)
    {
        return Some(a);
    }
    // "I'm 180 cm tall, how tall is that in feet?"
    let flat: Vec<Word> = parts.iter().flat_map(|w| w.iter().cloned()).collect();
    if let Some(f) = any(&["* how|what ?tall|long|much|heavy|far|hot|cold|many|high|fast|old ?* is|are|that|it|he|she|they|i|am|was ?is ?it ?that ?he ?she ?they ?i ?am ?weigh in *", "* what is that|it|this in *", "* how many * is|are that|it|this|he|she|they|i|there ?tall|long"], &flat)
        && let Some((_, to)) = unit(f[f.len() - 1])
    {
        // One measured amount of the same sort, and no other number.
        let w = f[0];
        let mut from = None;
        for i in 0..w.len() {
            for j in i + 2..=w.len().min(i + 5) {
                if Ratio::parse(&w[i].key).is_some() && let Some(q) = m.quantity(&w[i..j]) {
                    from = Some((i, j));
                    let _ = q;
                }
            }
            if from.is_some() {
                break;
            }
        }
        let (i, j) = from?;
        if m.quantity(&w[i..j])?.1 != to.0 || w[..i].iter().chain(&w[j..]).any(|w| Ratio::parse(&w.key).is_some()) {
            return None;
        }
        let ask: Vec<Word> = w[i..j].iter().cloned().chain([word("in")]).chain(f[f.len() - 1].iter().cloned()).collect();
        return m.convert(&ask);
    }
    if let Some(a) = m.told(&flat) {
        return Some(a);
    }
    // "3x + 4 = 19. What is x?"
    let all: Vec<Word> = parts.iter().flat_map(|w| w.iter().cloned().chain([comma()])).collect();
    m.equation(&all)
}

pub(crate) fn which(raw: &str) -> bool {
    let raw = raw.to_lowercase();
    ["odd or even", "even or odd", "prime or composite", "odd or an even", "even or an odd"].iter().any(|w| raw.contains(w))
}

fn comma() -> Word {
    word(",")
}

fn word(key: &str) -> Word {
    Word { key: key.into(), shown: key.into() }
}

/// "5km", "3x" and "20pct" are two words. Money signs say nothing of the sum.
fn apart(w: Word) -> Vec<Word> {
    if matches!(w.key.as_str(), "$" | "£" | "€") {
        return vec![];
    }
    let at = w.key.find(|c: char| !c.is_ascii_digit() && !matches!(c, '.' | ','));
    match at {
        Some(at) if at > 0 && w.key[..at].chars().all(|c| c.is_ascii_digit() || matches!(c, '.' | ',')) && !matches!(&w.key[at..], "st" | "nd" | "rd" | "th") => {
            vec![word(&w.key[..at]), word(&w.key[at..])]
        }
        _ => match w.key.split_once('-') {
            // "twenty-five"
            Some((a, b)) if !a.is_empty() && !b.is_empty() && tens(a).is_some() && small(b).is_some() => vec![word(&(tens(a).unwrap_or(0) + small(b).unwrap_or(0)).to_string())],
            _ => vec![w],
        },
    }
}

fn tens(w: &str) -> Option<i128> {
    ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"].iter().position(|t| *t == w).map(|i| (i as i128 + 2) * 10)
}

fn small(w: &str) -> Option<i128> {
    ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"].iter().position(|t| *t == w).map(|i| i as i128)
}

fn part(w: &str) -> Option<i128> {
    let w = w.strip_suffix('s').unwrap_or(w);
    Some(match w {
        "half" | "halve" => 2,
        "third" => 3,
        "quarter" | "fourth" => 4,
        "fifth" => 5,
        "sixth" => 6,
        "seventh" => 7,
        "eighth" => 8,
        "ninth" => 9,
        "tenth" => 10,
        _ => return None,
    })
}

#[derive(Clone, Copy, Debug, PartialEq)]
enum T {
    N(Ratio),
    Op(char),
    Open,
    Close,
    /// Square or cube root.
    Root(u32),
    X,
}

/// Up to x². The last is a root of a number that is no whole square.
type Poly = [Ratio; 3];

struct Maths<'a> {
    last: Option<Ratio>,
    lex: &'a Predicates,
}

impl Maths<'_> {
    fn ask(&self, w: &[Word]) -> Option<Answer> {
        if let Some(a) = self.equation(w) {
            return Some(a);
        }
        // Ask with the fewest words taken away first.
        let mut w = w;
        loop {
            if let Some(a) = self.one(w) {
                return Some(a);
            }
            let less = match w {
                [first, rest @ ..] if first.key == "," || OPEN.contains(&first.key.as_str()) => rest,
                _ => break,
            };
            w = less;
        }
        loop {
            w = match w {
                [rest @ .., last] if last.key == "," || CLOSE.contains(&last.key.as_str()) => rest,
                _ => return None,
            };
            if let Some(a) = self.one(w) {
                return Some(a);
            }
        }
    }

    fn one(&self, w: &[Word]) -> Option<Answer> {
        // "..., how much is it?" asks for what was just described.
        let tail = ["* ?, how much is|does|do|will|would it|that|this|i ?cost|pay|come ?to ?be ?now", "* ?, what is ?the ?final|new|sale|total|discounted price|cost|total|amount ?now", "* ?, what do|will|would|should i ?have ?to pay ?now", "* ?, what is it|that ?now", "* ?, what is the answer|result"];
        if let Some(f) = any(&tail, w)
            && let Some(a) = self.percent(f[0])
        {
            return Some(a);
        }
        self.fraction(w).or_else(|| self.percent(w)).or_else(|| self.convert(w)).or_else(|| self.number(w)).or_else(|| self.list(w)).or_else(|| self.plain(w))
    }

    fn n(&self, w: &[Word]) -> Option<Ratio> {
        let w = bare(w, &["the", "a", "an", "about", "number", "price", "bill", "by", "at", "original", "total", "cost"], &["dollars", "bucks", "euros", "pounds", "dollar", "bill", "total", ",", "people", "points", "marks", "questions", "students", "original"]);
        // "40 shirt", "20 questions"
        let w = match w {
            [n, thing @ ..] if thing.len() <= 2 && !thing.is_empty() && Ratio::parse(&n.key).is_some() && thing.iter().all(|w| self.thing(&w.key)) => &w[..1],
            _ => w,
        };
        let t = self.tokens(w, false)?;
        match self.value(&t)? {
            Found::Exact(r) => Some(r),
            _ => None,
        }
    }

    /// A word that says what is counted, and nothing about how.
    fn thing(&self, k: &str) -> bool {
        k.len() > 2
            && k.chars().all(char::is_alphabetic)
            && self.single(k).is_none()
            && part(k).is_none()
            && unit(&[word(k)]).is_none()
            && !matches!(k, "plus" | "minus" | "times" | "over" | "divided" | "multiplied" | "squared" | "cubed" | "percent" | "percentage" | "power" | "the" | "and" | "off" | "more" | "less" | "than" | "from" | "what" | "how" | "each" | "every" | "per" | "root" | "sqrt" | "factorial" | "double" | "triple" | "twice" | "number" | "raised" | "dozen")
    }

    fn percent(&self, w: &[Word]) -> Option<Answer> {
        let p = "%|percent|pct|percentage";
        let pat = |s: &[&str]| -> Option<Vec<Ratio>> {
            let s: Vec<String> = s.iter().map(|s| s.replace('P', p)).collect();
            s.iter().find_map(|s| any(&[s], w)?.into_iter().map(|f| self.n(f)).collect())
        };
        let one = Ratio::whole(1);
        // "15 is what percent of 60?"
        let share = |a: Ratio, b: Ratio| -> Option<Answer> {
            let r = a.div(b)?.mul(Ratio::whole(100))?;
            said(format!("{} is {}% of {}.", a.text(), show(r), b.text()), Some(r))
        };
        // "3/4 as a percent"
        if let Some(f) = pat(&["?convert|change|write|turn|express|put * as|to|in|into ?a P"]) {
            let r = f[0].mul(Ratio::whole(100))?;
            return said(format!("{} = {}%.", f[0].short(), show(r)), Some(r));
        }
        if let Some(f) = pat(&["what|which P of * is|are|was *", "what P of * does|do * make|represent"]) {
            return share(f[1], f[0]);
        }
        if let Some(f) = pat(&["* is|was|are what|which P of *", "* as ?a P of *", "* out of * as|is|in ?a|what P", "* out of * P", "what|which P is * out|of ?of *", "what P * is of *", "what is * out of * as|in ?a P", "* of * as|in ?a P", "* / * as|to|in|into ?a P", "P of * out of *", "* out of * is what P", "* out of * what P ?is ?that"]) {
            return share(f[0], f[1]);
        }
        if let Some(f) = pat(&["P change|increase|decrease|difference|growth|drop|rise from * to *", "P increase|change|decrease|drop from * to *", "from * to * is what P ?increase|change|decrease", "from * to * as ?a P ?change|increase|decrease", "* to * as ?a P ?change|increase|decrease", "what P did ?it ?i ?we go ?up|down from * to *"]) {
            let r = f[1].add(f[0].neg())?.div(f[0])?.mul(Ratio::whole(100))?;
            let (down, size) = (r.parts().0 < 0, if r.parts().0 < 0 { r.neg() } else { r });
            return said(format!("From {} to {} is {} of {}%.", f[0].text(), f[1].text(), if down { "a decrease" } else { "an increase" }, show(size)), Some(size));
        }
        // "12 is 20% of what?"
        if let Some(f) = pat(&["* is|was * P of what ?number|amount", "* P of what ?number|amount is *"]) {
            let (a, b) = if any(&[&format!("* {p} of what ?number|amount is *")], w).is_some() { (f[1], f[0]) } else { (f[0], f[1]) };
            let r = a.div(hundredth(b)?)?;
            return said(format!("{} is {}% of {}.", a.text(), b.text(), show(r)), Some(r));
        }
        let change = |base: Ratio, by: Ratio, up: bool| -> Option<Answer> {
            let by_ = hundredth(by)?;
            let r = base.mul(one.add(if up { by_ } else { by_.neg() })?)?;
            said(format!("{} {} {}% is {}.", base.text(), if up { "plus" } else { "minus" }, by.text(), show(r)), Some(r))
        };
        if let Some(f) = pat(&["* P off|discount ?off|on|from ?of *", "take|knock|subtract * P off|from *", "deduct * P from *"]) {
            return change(f[1], f[0], false);
        }
        if let Some(f) = pat(&["* with|after|at|minus|less|- ?a|an * P ?off|discount|reduction|sale ?off|applied", "* discounted|reduced|decreased|cut by * P", "reduce|decrease|cut|lower|discount * by * P", "* , * P off|discount", "* P less than *"]) {
            return if any(&[&format!("* {p} less than *")], w).is_some() { change(f[1], f[0], false) } else { change(f[0], f[1], false) };
        }
        if let Some(f) = pat(&["* plus|+|with|and ?a|an * P ?tip|tax|vat|markup|interest|increase|raise|added ?on|added", "* increased|raised|up by * P", "increase|raise * by * P", "* with * P added ?on"]) {
            return change(f[0], f[1], true);
        }
        if let Some(f) = pat(&["add * P ?tip|tax|vat to|on|onto *", "* P more than *", "* P increase on|of|to *"]) {
            return change(f[1], f[0], true);
        }
        if let Some(f) = pat(&["* P ?sales|income|service ?tip|tax|vat|commission|deposit|charge|interest|of on|for|of|from ?a|an *"]) {
            let r = hundredth(f[0])?.mul(f[1])?;
            return said(format!("{}% of {} is {}.", f[0].text(), f[1].text(), show(r)), Some(r));
        }
        None
    }

    /// "A laptop costs $800 and is discounted 15%. What's the new price?" There
    /// must be two numbers and no more, and a word for what to do with them.
    fn told(&self, w: &[Word]) -> Option<Answer> {
        let has = |k: &str| k.split('|').any(|k| w.iter().any(|w| w.key == k));
        let numbers: Vec<(usize, Ratio)> = w.iter().enumerate().filter_map(|(i, w)| Some((i, self.single(&w.key).filter(|_| !matches!(w.key.as_str(), "one" | "that" | "it" | "this"))?))).collect();
        let [(i, a), (j, b)] = numbers[..] else { return None };
        let sign = |i: usize| w.get(i + 1).is_some_and(|w| matches!(w.key.as_str(), "%" | "percent" | "pct"));
        let at = |words: &[&str]| (0..w.len()).rev().find(|&i| words.contains(&w[i].key.as_str()));
        // The question is what comes after the last of these.
        // "Total?" alone asks, too.
        let short = w.iter().rposition(|w| w.key != ",").filter(|&i| matches!(w[i].key.as_str(), "total" | "price" | "cost"));
        let ask = &w[at(&["what", "how"]).or(short)?..];
        let asks = |k: &str| k.split('|').any(|k| ask.iter().any(|w| w.key == k));
        if ask.iter().any(|w| self.single(&w.key).is_some_and(|_| Ratio::parse(&w.key).is_some())) {
            return None;
        }
        let hundred = Ratio::whole(100);
        if !sign(i) && !sign(j) && asks("percent|percentage|%") {
            let between = w[i + 1..j].iter().map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
            if has("increase|increased|decrease|decreased|change|changed|growth|grew|rise|rose|drop|dropped|fell|up|down|went|raised|reduced|gain|loss") {
                // From the first to the second, in that order.
                if !(between == "to" || between.starts_with("to ") || between.ends_with(" to") || between.contains(" to ") && has("from")) || has("out") {
                    return None;
                }
                let r = b.add(a.neg())?.div(a)?.mul(hundred)?;
                let down = r.parts().0 < 0;
                let size = if down { r.neg() } else { r };
                return said(format!("From {} to {} is {} of {}%.", a.text(), b.text(), if down { "a decrease" } else { "an increase" }, show(size)), Some(size));
            }
            if (between == "/" || between.ends_with("out of")) && !has("wrong|missed|left|lost|not|incorrect|failed") {
                let r = a.div(b)?.mul(hundred)?;
                return said(format!("{} out of {} is {}%.", a.text(), b.text(), show(r)), Some(r));
            }
            return None;
        }
        if sign(i) == sign(j) || has("each|per|every|if|unless|then|half|another|year|years|month|months|annual|annually|compound|already|after|before|not|tonight") && !has("off|discount|tip") {
            return None;
        }
        let (rate, base) = if sign(i) { (a, b) } else { (b, a) };
        let size = base.mul(hundredth(rate)?)?;
        let down = has("off|discount|discounted|reduced|sale|markdown");
        let up = has("tip|tax|vat|raise|markup|gratuity");
        if down == up || has("of") && !has("tip|tax|vat|off|discount") || has("was|originally|original|including|included|includes") && !(down && has("was")) {
            return None;
        }
        // "I save" and "the tip" ask for the part. "The price" asks for the rest.
        let part = asks("save|saved|saving|savings|tip|tax|vat|discount|gratuity|raise") && !asks("total|with|including|after|pay|altogether|new|final|plus|and|all|price|cost");
        let rest = asks("price|pay|cost|total|new|final|altogether|owe|spend|be|much|all") && !asks("save|saved|saving|savings|percent|percentage|%|more|extra|many");
        if part {
            return said(format!("{}% of {} is {}.", rate.text(), base.text(), show(size)), Some(size));
        }
        if !rest {
            return None;
        }
        let r = base.add(if down { size.neg() } else { size })?;
        said(format!("{} {} {}% is {}.", base.text(), if down { "minus" } else { "plus" }, rate.text(), show(r)), Some(r))
    }

    fn fraction(&self, w: &[Word]) -> Option<Answer> {
        if let Some(f) = any(&["?convert|change|write|turn|express|put * as|to|into|in ?a ?an ?simplest|simplified|reduced|proper ?common fraction ?form"], w) {
            let v = self.n(f[0])?;
            return said(format!("{} = {}/{}.", v.text().split(" (").next()?, v.parts().0, v.parts().1), Some(v));
        }
        if let Some(f) = any(&["?convert|change|write|turn|express|put * as|to|into|in ?a ?an decimal ?form|number"], w) {
            let v = self.n(f[0])?;
            let t = v.text();
            return said(match t.split_once(" (") {
                Some((a, b)) => format!("{a} is {}.", b.trim_end_matches(')')),
                None => format!("That's {t}."),
            }, Some(v));
        }
        if let Some(f) = any(&["* is|are what|which fraction|part|proportion of *", "what fraction|part|proportion of * is|are *", "simplify|reduce * ?to|in ?its|the ?simplest|lowest ?form|terms", "* in ?its ?the simplest|lowest|simplified|reduced form|terms", "* simplified|reduced"], w) {
            let (a, b) = match f[..] {
                [_] => (self.n(f[0])?, Ratio::whole(1)),
                _ if w[0].key == "what" => (self.n(f[1])?, self.n(f[0])?),
                _ => (self.n(f[0])?, self.n(f[1])?),
            };
            let v = a.div(b)?;
            let (n, d) = v.parts();
            return said(if d == 1 { format!("It comes to {n}.") } else { format!("It comes to {n}/{d}.") }, Some(v));
        }
        None
    }

    fn number(&self, w: &[Word]) -> Option<Answer> {
        let int = |f: &[Word]| whole(self.n(f)?);
        let natural = |f: &[Word]| int(f).filter(|n| (0..=1_000_000_000_000).contains(n));
        let least = |n: i128| (2..).take_while(|d| d * d <= n).find(|d| n % d == 0);
        if let Some(f) = any(&["* a|an ?a prime ?number", "* prime ?or ?composite ?not ?number", "* composite"], w) {
            let n = natural(f[0])?;
            let asked_prime = !w.iter().any(|w| w.key == "composite") || w.iter().any(|w| w.key == "prime");
            return if n < 2 {
                said(format!("No, {n} is neither prime nor composite."), None)
            } else if let Some(d) = least(n) {
                said(format!("{}, {n} is {}: {n} = {d} × {}.", if asked_prime { "No" } else { "Yes" }, if asked_prime { "not prime" } else { "composite" }, n / d), None)
            } else {
                said(format!("{}, {n} is prime.", if asked_prime { "Yes" } else { "No" }), None)
            };
        }
        if let Some(f) = any(&["* ?an odd or ?an even ?number", "* ?an even or ?an odd ?number", "* ?an even ?number ?or ?odd", "* ?an odd ?number ?or ?even"], w) {
            let (n, even) = (int(f[0])?, w.iter().position(|w| w.key == "even"));
            let odd = w.iter().position(|w| w.key == "odd");
            let is = if n % 2 == 0 { "even" } else { "odd" };
            let both = even.is_some() && odd.is_some();
            let yes = (n % 2 == 0) == even.is_some();
            return said(if both { format!("{n} is {is}.") } else { format!("{}, {n} is {is}.", if yes { "Yes" } else { "No" }) }, None);
        }
        let divides = |a: i128, b: i128| -> Option<Answer> {
            if b == 0 {
                return None;
            }
            said(if a % b == 0 { format!("Yes, {a} ÷ {b} = {}.", a / b) } else { format!("No, {a} ÷ {b} leaves {}.", a.rem_euclid(b)) }, None)
        };
        if let Some(f) = any(&["* ?evenly divisible|dividable by *", "* a multiple of *", "* divide ?evenly by *"], w) {
            return divides(int(f[0])?, int(f[1])?);
        }
        if let Some(f) = any(&["* a factor|divisor of *", "* go|goes|divide|divides ?evenly into * ?evenly ?exactly"], w)
            && !w.iter().any(|w| matches!(w.key.as_str(), "many" | "times"))
        {
            return divides(int(f[1])?, int(f[0])?);
        }
        if let Some(f) = any(&["many times ?does|will|can|do * go|fit|goes into|in *"], w) {
            let (a, b) = (int(f[0])?, int(f[1])?);
            if a <= 0 || b < 0 {
                return None;
            }
            return said(if b % a == 0 { format!("{} times: {b} ÷ {a} = {}.", b / a, b / a) } else { format!("{} times, with {} left over.", b / a, b % a) }, Some(Ratio::whole(b / a)));
        }
        if let Some(f) = any(&[
            "remainder when|if|of|for|from ?you ?i ?we ?divide ?dividing * ?is ?gets divided|/|÷ by *", "remainder when|if|of|for|from ?you ?i ?we ?divide ?dividing * by *", "remainder of|for|from * /|÷ *", "* mod|modulo|modulus *", "* divided by * remainder", "* divided by * ?, ?what ?is ?the remainder", "left ?over when|if ?you ?i ?we divide * by *", "leftover when|if ?you ?i ?we divide * by *",
            "left ?over when|if * is divided by *", "* % *", "remainder when ?you ?i ?we put|split|share * into groups of *",
        ], w) {
            let (a, b) = (int(f[0])?, int(f[1])?);
            if b <= 0 {
                return None;
            }
            let r = a.rem_euclid(b);
            return said(format!("The remainder is {r}: {a} = {b} × {} + {r}.", a.div_euclid(b)), Some(Ratio::whole(r)));
        }
        if let Some(f) = any(&["prime factors|factorization|factorisation|decomposition of|for *", "prime factorize|factorise *", "factor|factorize|factorise * ?into ?primes", "* as ?a product of ?its primes|prime ?factors", "break ?down * into primes|prime ?factors"], w) {
            let n = natural(f[0]).filter(|&n| n > 1)?;
            let (mut left, mut out) = (n, vec![]);
            while let Some(d) = least(left) {
                out.push(d.to_string());
                left /= d;
            }
            out.push(left.to_string());
            return said(if out.len() == 1 { format!("{n} is prime.") } else { format!("{n} = {}.", out.join(" × ")) }, None);
        }
        if let Some(f) = any(&["?all ?the factors|divisors of|for *", "numbers|number that|which divide|divides|go|goes ?evenly ?into *", "many factors|divisors ?does|do * have|has"], w) {
            let n = natural(f[0]).filter(|&n| (1..=1_000_000_000).contains(&n))?;
            let mut out: Vec<i128> = (1..).take_while(|d| d * d <= n).filter(|d| n % d == 0).flat_map(|d| [d, n / d]).collect();
            out.sort_unstable();
            out.dedup();
            let list = out.iter().map(i128::to_string).collect::<Vec<_>>().join(", ");
            return if w[0].key == "many" { said(format!("{n} has {} factors: {list}.", out.len()), Some(Ratio::whole(out.len() as i128))) } else { said(format!("The factors of {n} are {list}."), None) };
        }
        let gcd = |a: i128, b: i128| {
            let (mut a, mut b) = (a, b);
            while b != 0 {
                (a, b) = (b, a % b);
            }
            a
        };
        for (most, pats) in [
            (true, ["gcd|hcf|gcf ?of|for *", "greatest|highest|largest|biggest common factor|divisor|denominator ?of|for|between *"]),
            (false, ["lcm|lcd ?of|for *", "least|lowest|smallest common multiple|denominator ?of|for|between *"]),
        ] {
            if let Some(f) = any(&pats, w) {
                let (f, name) = (self.many(f[0])?, if most { "greatest common factor" } else { "least common multiple" });
                let v: Vec<i128> = f.iter().map(|r| whole(*r).filter(|&n| (1..=1_000_000_000).contains(&n))).collect::<Option<_>>()?;
                let r = v[1..].iter().try_fold(v[0], |a, &b| if most { Some(gcd(a, b)) } else { (a / gcd(a, b)).checked_mul(b) })?;
                return said(format!("The {name} of {} is {r}.", listed(&f)), Some(Ratio::whole(r)));
            }
        }
        if let Some(f) = any(&["* coprime", "* relatively prime"], w) {
            let v: Vec<i128> = self.many(f[0])?.into_iter().map(whole).collect::<Option<_>>()?;
            let [a, b] = v[..] else { return None };
            let g = gcd(a.abs(), b.abs());
            return said(if g == 1 { format!("Yes, {a} and {b} share no factor but 1.") } else { format!("No, {a} and {b} can both be divided by {g}.") }, None);
        }
        if let Some(f) = any(&["round ?off ?up ?down * to ?the ?nearest *", "* round|rounded ?off to ?the ?nearest *", "* to ?the nearest *", "* to * decimal|significant place|places|dp|figures", "* correct to *"], w) {
            return self.round(self.n(f[0])?, if w[w.len() - 1].key.starts_with("place") || w[w.len() - 1].key == "dp" { &w[w.len() - 3..] } else { f[1] }, w);
        }
        // "10 more than 3 squared" is a sum. "Is 10 more than 3?" is not.
        if let Some(f) = any(&["* more|greater than *", "* less|fewer than *"], w) {
            let (a, b) = (self.n(f[0])?, self.n(f[1])?);
            let more = !w.iter().any(|w| w.key == "less" || w.key == "fewer");
            let r = b.add(if more { a } else { a.neg() })?;
            return said(format!("{} {} {} = {}.", b.short(), if more { '+' } else { '-' }, a.short(), show(r)), Some(r));
        }
        if let Some(f) = any(&["is * ?a ?bit bigger|greater|larger|more|higher|smaller|less|lower than *"], w) {
            let (a, b) = (self.n(f[0])?, self.n(f[1])?);
            let more = w.iter().any(|w| matches!(w.key.as_str(), "bigger" | "greater" | "larger" | "more" | "higher"));
            let d = a.add(b.neg())?.parts().0;
            let yes = if more { d > 0 } else { d < 0 };
            let sign = if d == 0 { "=" } else if d > 0 { ">" } else { "<" };
            return said(format!("{}, {} {sign} {}.", if yes { "Yes" } else { "No" }, sides(a, b).0, sides(a, b).1), None);
        }
        if let Some(f) = any(&["which|what ?one|number|fraction ?is bigger|greater|larger|higher|more|smaller|less|lower ?, *", "bigger|greater|larger|higher|more|smaller|less|lower ?, *"], w) {
            let v = self.many(f[0]).filter(|v| v.len() == 2)?;
            let more = w.iter().any(|w| matches!(w.key.as_str(), "bigger" | "greater" | "larger" | "more" | "higher"));
            let d = v[0].add(v[1].neg())?.parts().0;
            let (a, b) = sides(v[0], v[1]);
            return said(match d {
                0 => format!("They are equal: {a} = {b}."),
                d if (d > 0) == more => format!("{} is {}: {a} {} {b}.", a, if more { "bigger" } else { "smaller" }, if d > 0 { ">" } else { "<" }),
                d => format!("{} is {}: {a} {} {b}.", b, if more { "bigger" } else { "smaller" }, if d > 0 { ">" } else { "<" }),
            }, None);
        }
        None
    }

    fn round(&self, x: Ratio, to: &[Word], all: &[Word]) -> Option<Answer> {
        let key: Vec<&str> = to.iter().map(|w| w.key.as_str()).filter(|k| !matches!(*k, "the" | "nearest" | "a" | "place" | "places" | "decimal" | "dp" | "number" | "integer" | "multiple" | "of")).collect();
        if all.iter().any(|w| w.key == "significant" || w.key == "up" || w.key == "down") {
            return None;
        }
        let digits = to.iter().any(|w| matches!(w.key.as_str(), "place" | "places" | "dp"));
        let unit = match key[..] {
            _ if digits => {
                let n = key.iter().find_map(|k| k.parse().ok().or_else(|| small(k)))?;
                Ratio::new(1, 10i128.checked_pow(u32::try_from(n).ok().filter(|n| *n <= 9)?)?)?
            }
            [] | ["whole"] | ["unit"] | ["one"] | ["dollar"] => Ratio::whole(1),
            ["ten"] | ["tens"] => Ratio::whole(10),
            ["hundred"] | ["hundreds"] => Ratio::whole(100),
            ["thousand"] | ["thousands"] => Ratio::whole(1000),
            ["tenth"] => Ratio::new(1, 10)?,
            ["hundredth"] | ["cent"] | ["penny"] => Ratio::new(1, 100)?,
            ["thousandth"] => Ratio::new(1, 1000)?,
            [n] => Ratio::parse(n).filter(|n| n.parts().0 > 0)?,
            _ => return None,
        };
        let q = x.div(unit)?.add(Ratio::new(1, 2)?)?;
        let r = Ratio::whole(q.parts().0.div_euclid(q.parts().1)).mul(unit)?;
        said(format!("{} rounds to {}.", x.short(), r.text()), Some(r))
    }

    /// "4, 8 and 12"
    fn many(&self, w: &[Word]) -> Option<Vec<Ratio>> {
        // "My test scores 80, 90 and 100"
        let from = w.iter().position(|w| Ratio::parse(&w.key).is_some()).unwrap_or(0);
        let w = if from <= 4 && w[..from].iter().all(|w| matches!(w.key.as_str(), "my" | "our" | "a" | "-" | ":" | "," | "are" | "of") || self.thing(&w.key)) { &w[from..] } else { w };
        let w = bare(w, &["these", "this", "the", "numbers", "set", "following", "between", "of", "list"], &["numbers", "together", "all"]);
        let mut out: Vec<Ratio> = vec![];
        for p in w.split(|w| matches!(w.key.as_str(), "," | "and" | "or" | "&" | "vs" | "versus")).filter(|p| !p.is_empty()) {
            match self.n(p) {
                Some(r) => out.push(r),
                // "10 20 and 30"
                None => out.extend(p.iter().map(|w| Ratio::parse(&w.key)).collect::<Option<Vec<_>>>()?),
            }
        }
        // "4 8 15 16"
        if out.len() == 1 {
            let all: Vec<Ratio> = w.iter().map(|w| Ratio::parse(&w.key)).collect::<Option<_>>()?;
            return (all.len() > 1).then_some(all);
        }
        Some(out)
    }

    fn list(&self, w: &[Word]) -> Option<Answer> {
        let f = any(&["average|mean|median|mode|range|sum|total|product ?value ?of|for|between *", "add|sum ?up *"], w)?;
        let v = self.many(f[0])?;
        let sum = v.iter().try_fold(Ratio::whole(0), |a, b| a.add(*b))?;
        let count = Ratio::whole(v.len() as i128);
        let mut sorted = v.clone();
        sorted.sort_by(|a, b| a.add(b.neg()).map_or(0, |d| d.parts().0).cmp(&0));
        let (name, r) = match w[0].key.as_str() {
            "average" | "mean" => (w[0].key.as_str(), sum.div(count)?),
            "sum" | "total" | "add" => ("sum", sum),
            "product" => ("product", v.iter().try_fold(Ratio::whole(1), |a, b| a.mul(*b))?),
            "median" => {
                let m = sorted.len() / 2;
                ("median", if sorted.len() % 2 == 1 { sorted[m] } else { sorted[m - 1].add(sorted[m])?.div(Ratio::whole(2))? })
            }
            "range" => ("range", sorted[sorted.len() - 1].add(sorted[0].neg())?),
            _ => {
                let times = |x: &Ratio| v.iter().filter(|y| *y == x).count();
                let most = v.iter().map(times).max()?;
                let mut modes: Vec<Ratio> = sorted.iter().copied().filter(|x| times(x) == most).collect();
                modes.dedup();
                if most == 1 {
                    return said("No number comes up more than once, so there is no mode.", None);
                }
                if modes.len() > 1 {
                    return said(format!("The modes are {}.", listed(&modes)), None);
                }
                ("mode", modes[0])
            }
        };
        said(format!("The {name} of {} is {}.", listed(&v), show(r)), Some(r))
    }

    fn convert(&self, w: &[Word]) -> Option<Answer> {
        let pats = [
            "convert|change|turn * to|into|in *", "* in|to|into *", "* converted to|into *", "* is how many *", "* equals|equal how many *", "* in terms of *", "* expressed|measured|given|written in|as *", "long|heavy|far|tall|big|high|hot|cold|fast|old is * in *", "is * in *",
        ];
        let turned = ["many * in|make|per|are|is|equals|equal|does|do ?are|is ?there ?in ?up *", "many * are ?there in *", "many * * is|equal|equals|make|makes", "many * is|are ?in *"];
        for (pats, back) in [(&pats[..], false), (&turned[..], true)] {
            for p in pats {
                // "I'm 180 cm tall, how tall is that in feet?"
                let Some(f) = any(&[p], w) else { continue };
                let (from, to) = if back { (f[1], f[0]) } else { (f[0], f[1]) };
                let to = bare(to, &["a", "the", "degrees"], &["is", "that", "please", "approximately", "roughly"]);
                let Some((name, to)) = unit(to) else { continue };
                // "6 feet 2 inches", "a mile", "that in kg"
                let Some((x, kind, text)) = self.quantity(from) else { continue };
                if kind != to.0 {
                    continue;
                }
                let r = x.add(to.2.neg())?.div(to.1)?;
                let (n, d) = r.parts();
                // Only a machine wants 78125/12573 miles.
                let shown = r.text();
                let long = shown.contains('/') || shown.split_once('.').is_some_and(|(_, p)| p.len() > 5);
                return said(if long { format!("{text} is about {} {name}.", near(n as f64 / d as f64)) } else { format!("{text} = {shown} {name}.") }, Some(r));
            }
        }
        None
    }

    fn quantity(&self, w: &[Word]) -> Option<(Ratio, char, String)> {
        let w = bare(w, &["about", "the", "of", "there", "i", "am"], &["is", "that", "make", "there", "are"]);
        let (mut total, mut kind, mut text, mut from) = (None::<Ratio>, ' ', String::new(), 0);
        let mut i = from;
        while i < w.len() {
            let Some(len) = [3, 2, 1].into_iter().find(|n| i > from && i + n <= w.len() && unit(&w[i..i + n]).is_some()) .or_else(|| (i == from && from == 0 && unit(&w[i..]).is_some()).then_some(w.len() - i)) else {
                i += 1;
                continue;
            };
            let (name, u) = unit(&w[i..i + len])?;
            let n = bare(&w[from..i], &["and", ","], &["degrees"]);
            let n = if n.is_empty() || matches!(n, [a] if matches!(a.key.as_str(), "a" | "an" | "one")) { Ratio::whole(1) } else { self.n(n)? };
            if total.is_some() && (kind != u.0 || u.2 != Ratio::whole(0)) {
                return None;
            }
            kind = u.0;
            total = Some(total.unwrap_or(Ratio::whole(0)).add(n.mul(u.1)?.add(u.2)?)?);
            if !text.is_empty() {
                text.push(' ');
            }
            text.push_str(&format!("{} {}", n.short(), if n == Ratio::whole(1) { singular(name) } else { name }));
            i += len;
            from = i;
        }
        // "6 foot 2"
        if let ([last], 'l', true) = (&w[from..], kind, text.ends_with(" feet") || text.ends_with(" foot"))
            && let Some(n) = Ratio::parse(&last.key).filter(|n| n.parts().0 < 12)
        {
            return Some((total?.add(n.mul(Ratio::new(254, 10000)?)?)?, kind, format!("{text} {} inches", n.short())));
        }
        (from == w.len()).then_some((total?, kind, text))
    }

    fn plain(&self, w: &[Word]) -> Option<Answer> {
        let pair = |p: &[&str], sign: char, turned: bool| -> Option<Option<Answer>> {
            let f = any(p, w)?;
            // "1000 divided by 8 minus 25" is more than one step.
            if f.iter().any(|f| f.iter().any(|w| matches!(w.key.as_str(), "plus" | "minus" | "+" | "-" | "−" | "times" | "x" | "*" | "×" | "divided" | "÷" | "over" | "multiplied" | "^"))) {
                return None;
            }
            let (Some(a), Some(b)) = (self.n(f[0]), self.n(f[1])) else { return None };
            let (a, b) = if turned { (b, a) } else { (a, b) };
            let r = match sign {
                '/' if b == Ratio::whole(0) => return Some(said("Nothing can be divided by 0.", None)),
                '/' => a.div(b),
                '*' => a.mul(b),
                '+' => a.add(b),
                // A difference is a distance.
                _ => a.add(b.neg()).map(|d| if d.parts().0 < 0 { d.neg() } else { d }),
            };
            let (a, b) = if sign == '-' && a.add(b.neg()).is_some_and(|d| d.parts().0 < 0) { (b, a) } else { (a, b) };
            let sign = match sign { '/' => '÷', '*' => '×', s => s };
            Some(r.and_then(|r| said(format!("{} {sign} {} = {}.", a.short(), b.short(), show(r)), Some(r))))
        };
        const GET: &str = "?do ?you ?we ?i ?get ?when|if ?you ?we ?i";
        for (p, sign) in [
            (&["GET divide|split|share * by|between|among|amongst|into ?groups ?of *", "* divided|split|shared|/|over ?equally ?evenly by|between|among|amongst|into *"][..], '/'),
            (&["GET multiply * by|and|with *", "product of * and *"], '*'),
            (&["GET add * to|and *"], '+'),
            (&["difference between * and *"], '-'),
        ] {
            let p: Vec<String> = p.iter().map(|p| p.replace("GET", GET)).collect();
            if let Some(a) = pair(&p.iter().map(String::as_str).collect::<Vec<_>>(), sign, false) {
                return a;
            }
        }
        if let Some(a) = pair(&["subtract * from *"], '-', true) {
            return a;
        }
        let t = self.tokens(w, false)?;
        if let [T::Root(2), T::Op('-'), T::N(_)] = t[..] {
            return said("No real number has a negative square.", None);
        }
        if let ([T::N(r)], true) = (&t[..], w.iter().any(|w| w.key == "factorial")) {
            return said(format!("That's {}.", r.text()), Some(*r));
        }
        // One number alone asks nothing.
        if t.len() < 2 || matches!(t[..], [T::Op('-'), T::N(_)]) {
            return None;
        }
        match self.value(&t)? {
            Found::Exact(r) => {
                let (n, d) = r.parts();
                // Fractions in, a fraction out.
                let also = if d > 1 && t.contains(&T::Op('/')) && !r.text().contains('/') { format!(", or {n}/{d}") } else { String::new() };
                said(format!("{} = {}{also}.", spelled(&t), show(r)), Some(r))
            }
            Found::Near(x) => said(format!("{} is about {}.", spelled(&t), near(x)), None),
        }
    }

    /// Numbers, signs and nothing else. `x` is a letter only in an equation.
    fn tokens(&self, w: &[Word], equation: bool) -> Option<Vec<T>> {
        // "3/4 divided by 1/2 ..." : which comes first is not plain.
        let typed = |k: &[&str]| w.iter().any(|w| k.contains(&w.key.as_str()));
        if typed(&["/"]) && typed(&["divided", "÷", "over"]) {
            return None;
        }
        let mut out: Vec<T> = vec![];
        let mut i = 0;
        let key = |i: usize| w.get(i).map_or("", |w| w.key.as_str());
        while i < w.len() {
            let k = key(i);
            let next = key(i + 1);
            let mut len = 1;
            let op = |c: char| T::Op(c);
            let t = match k {
                "+" | "plus" | "add" => op('+'),
                "-" | "−" | "minus" | "negative" | "subtract" | "less" => op('-'),
                "*" | "×" | "times" => op('*'),
                "x" if !equation => op('*'),
                "x" | "y" | "n" | "z" | "a" if equation && (k != "a" || !(part(next).is_some() || next == "number")) => T::X,
                "multiplied" if next == "by" => {
                    len = 2;
                    op('*')
                }
                "divided" if next == "by" => {
                    len = 2;
                    op('/')
                }
                "/" | "÷" | "over" => op('/'),
                "^" => op('^'),
                "to" | "raised" => {
                    // "to the power of 3", "to the 5th power"
                    let mut j = i;
                    while matches!(key(j), "raised" | "to" | "the" | "power" | "of") {
                        j += 1;
                    }
                    let n = key(j);
                    if !(i..j).any(|k| key(k) == "power") {
                        let n = n.trim_end_matches(|c: char| c.is_ascii_alphabetic());
                        let n = n.parse().ok().or_else(|| part(key(j)).filter(|n| *n > 3 || key(j + 1) == "power"))?;
                        out.extend([op('^'), T::N(Ratio::whole(n))]);
                        i = j + 1 + usize::from(key(j + 1) == "power");
                        continue;
                    }
                    len = j - i;
                    op('^')
                }
                "squared" => {
                    out.push(op('^'));
                    T::N(Ratio::whole(2))
                }
                "cubed" => {
                    out.push(op('^'));
                    T::N(Ratio::whole(3))
                }
                "sqrt" | "root" => {
                    len = 1 + usize::from(next == "of");
                    T::Root(2)
                }
                "square" | "cube" if next == "root" => {
                    len = 2 + usize::from(key(i + 2) == "of");
                    T::Root(if k.starts_with("square") { 2 } else { 3 })
                }
                "square" | "cube" if next == "of" || Ratio::parse(next).is_some() => {
                    // "the square of 12"
                    let j = i + 1 + usize::from(next == "of");
                    let n = self.single(key(j))?;
                    out.extend([T::N(n), op('^')]);
                    len = j + 1 - i;
                    T::N(Ratio::whole(if k == "square" { 2 } else { 3 }))
                }
                "double" | "twice" | "triple" => {
                    out.push(T::N(Ratio::whole(if k == "triple" { 3 } else { 2 })));
                    len = 1 + usize::from(next == "the" || next == "of");
                    op('*')
                }
                "%" | "percent" | "pct" => {
                    out.push(op('/'));
                    T::N(Ratio::whole(100))
                }
                "of" if matches!(out.last(), Some(T::N(r)) if r.parts().1 > 1) || matches!(out[..], [.., T::Op('/'), T::N(_)]) => op('o'),
                "(" | "[" => T::Open,
                ")" | "]" => T::Close,
                "factorial" | "!" => {
                    let (n, more) = match out.last() {
                        Some(T::N(n)) => (*n, 1),
                        _ => {
                            let j = i + 1 + usize::from(next == "of");
                            (self.single(key(j))?, j + 1 - i)
                        }
                    };
                    if more == 1 {
                        out.pop();
                    }
                    len = more;
                    let n = whole(n).filter(|n| (0..=20).contains(n))?;
                    T::N(Ratio::whole((1..=n).product()))
                }
                "the" | "a" | "an" | "number" | "," if k != "," => {
                    i += 1;
                    continue;
                }
                "that" | "it" | "this" if out.is_empty() || matches!(out.last(), Some(T::Op(_) | T::Open | T::Root(_))) => T::N(self.last?),
                _ => {
                    let mut n = match (part(k), out.last()) {
                        (Some(d), Some(T::N(n))) if n.parts().1 == 1 => {
                            // "two thirds"
                            let n = Ratio::new(n.parts().0, d)?;
                            out.pop();
                            n
                        }
                        (Some(d), None | Some(T::Op(_) | T::Open)) => Ratio::new(1, d)?,
                        _ => self.single(k)?,
                    };
                    while let Some(m) = scale(key(i + len)) {
                        n = n.mul(Ratio::whole(m))?;
                        len += 1;
                    }
                    // "3 1/2"
                    if let Some(T::N(before)) = out.last().copied()
                        && before.parts().1 == 1
                        && key(i + 1) == "/"
                    {
                        let d = self.single(key(i + 2))?;
                        out.pop();
                        n = before.add(n.div(d)?)?;
                        len = 3;
                    } else if matches!(out.last(), Some(T::N(_))) {
                        return None;
                    }
                    T::N(n)
                }
            };
            out.push(t);
            i += len;
        }
        Some(out)
    }

    fn single(&self, k: &str) -> Option<Ratio> {
        if matches!(k, "that" | "it" | "this") {
            return self.last;
        }
        scale(k).map(Ratio::whole).or_else(|| Ratio::parse(k).filter(|_| k.starts_with(|c: char| c.is_ascii_digit()))).or_else(|| small(k).or_else(|| tens(k)).map(Ratio::whole)).or_else(|| {
            let n = self.lex.numbers.lookup(k)?;
            Some(Ratio::whole(n.0.into()))
        })
    }

    fn value(&self, t: &[T]) -> Option<Found> {
        // A root that is not exact can only stand alone.
        if let [T::Root(k), rest @ ..] = t
            && let Some(Found::Exact(r)) = self.value(rest)
            && root(r, *k).is_none()
            && r.parts().0 > 0
            && (rest.len() == 1 || matches!((rest.first(), rest.last()), (Some(T::Open), Some(T::Close))) || matches!(rest, [T::N(_), T::Op('/'), T::N(_)]))
        {
            let x = r.parts().0 as f64 / r.parts().1 as f64;
            return Some(Found::Near(if *k == 2 { x.sqrt() } else { x.cbrt() }));
        }
        let mut at = 0;
        let p = sum(t, &mut at)?;
        (at == t.len() && p[1] == Ratio::whole(0) && p[2] == Ratio::whole(0)).then_some(Found::Exact(p[0]))
    }

    fn equation(&self, w: &[Word]) -> Option<Answer> {
        // "What number times 6 is 42?" "3 times a number plus 4 is 19"
        let mut w = w.to_vec();
        let unknown = (0..w.len()).find(|&i| matches!((w[i].key.as_str(), w.get(i + 1).map(|w| w.key.as_str())), ("what" | "which" | "a" | "some" | "the" | "same", Some("number"))));
        let named = unknown.is_some();
        if named {
            let mut out = vec![];
            let mut i = 0;
            while i < w.len() {
                if w.get(i + 1).is_some_and(|n| n.key == "number") && matches!(w[i].key.as_str(), "what" | "which" | "a" | "some" | "the") {
                    out.push(word("x"));
                    i += 2;
                } else {
                    out.push(w[i].clone());
                    i += 1;
                }
            }
            w = out;
        }
        let letters: Vec<&str> = w.iter().map(|w| w.key.as_str()).filter(|k| matches!(*k, "x" | "y" | "n" | "z") || *k == "a" && !named).collect();
        let letter = *letters.iter().find(|l| **l != "a")?;
        let letter = letter.to_owned();
        let asked = named || w.iter().any(|w| matches!(w.key.as_str(), "solve" | "find" | "what" | "value" | "if" | "when" | "get" | "for" | "is"));
        let bar: Vec<usize> = (0..w.len()).filter(|&i| w[i].key == "=").collect();
        if !asked && bar.is_empty() {
            return None;
        }
        // Cut the message into clauses, and keep the one with the equation.
        let mut clauses: Vec<Vec<Word>> = vec![vec![]];
        for (i, x) in w.iter().enumerate() {
            let k = x.key.as_str();
            let breaks = matches!(k, "," | ":" | "if" | "when" | "given" | "where" | "then" | "find" | "solve") || (k == "what" || k == "how" || k == "for") && i > 0 || k == "and" && w.get(i + 1).is_some_and(|w| matches!(w.key.as_str(), "find" | "what" | "solve"));
            if breaks {
                clauses.push(vec![]);
                if k != "what" {
                    continue;
                }
            }
            clauses.last_mut()?.push(x.clone());
        }
        let mut found = None;
        for c in &clauses {
            let c = bare(c, &["i", "need", "please", "can", "could", "you", "me", "help", "with", "hey", "hi", "ok", "so", "the", "equation", "that", "tell", "to", "think", "of", "am", "thinking", "suppose", "say", "let", "us", "quick", "one", "and", "want", "know"], &["please", "thanks", "pls", "?", "me", "us"]);
            // "what is x", "value of x", "x"
            if c.iter().all(|w| matches!(w.key.as_str(), "what" | "is" | "x" | "the" | "value" | "of" | "it" | "do" | "does" | "i" | "you" | "get" | "must" | "be" | "can" | "equal" | "me" | "tell" | "was" | "my" | "much" | "would" | "should" | "out" | "need" | "answer" | "could" | "a" | "number") || w.key == letter) {
                continue;
            }
            if found.is_some() {
                return None;
            }
            let signs: Vec<usize> = (0..c.len()).filter(|&i| c[i].key == "=").collect();
            let at = match signs[..] {
                [at] => (at, 1),
                [] => {
                    let i = (1..c.len()).find(|&i| matches!(c[i].key.as_str(), "is" | "equals" | "gives" | "makes" | "equal"))?;
                    (i, 1 + usize::from(c.get(i + 1).is_some_and(|w| w.key == "to" || w.key == "equal")))
                }
                _ => return None,
            };
            if at.0 == 0 || at.0 + at.1 >= c.len() {
                return None;
            }
            found = Some((self.tokens(&c[..at.0], true)?, self.tokens(&c[at.0 + at.1..], true)?));
        }
        let (left, right) = found?;
        let side = |t: &[T]| {
            let mut at = 0;
            sum(t, &mut at).filter(|_| at == t.len())
        };
        let (l, r) = (side(&left)?, side(&right)?);
        let [c, b, a] = [0, 1, 2].map(|i| l[i].add(r[i].neg()));
        let (a, b, c) = (a?, b?, c?);
        let zero = Ratio::whole(0);
        let name = if named { "the number".to_owned() } else { letter };
        if a == zero {
            if b == zero {
                return if left.contains(&T::X) || right.contains(&T::X) { said(if c == zero { "Every number works." } else { "No number works." }, None) } else { None };
            }
            let x = c.neg().div(b)?;
            return said(format!("{}{} = {}.", name[..1].to_uppercase().replace(|c: char| !named && c.is_alphabetic(), &name[..1]), &name[1..], show(x)), Some(x));
        }
        let d = b.mul(b)?.add(a.mul(c)?.mul(Ratio::whole(4))?.neg())?;
        if d.parts().0 < 0 {
            return said(format!("No real number works for {name}."), None);
        }
        let two = a.mul(Ratio::whole(2))?;
        let Some(s) = root(d, 2) else {
            let f = |r: Ratio| r.parts().0 as f64 / r.parts().1 as f64;
            let (p, q) = ((-f(b) - f(d).sqrt()) / f(two), (-f(b) + f(d).sqrt()) / f(two));
            return said(format!("{name} is about {} or {}.", near(p.min(q)), near(p.max(q))), None);
        };
        let (p, q) = (b.neg().add(s.neg())?.div(two)?, b.neg().add(s)?.div(two)?);
        if p == q { said(format!("{name} = {}.", show(p)), Some(p)) } else { said(format!("{name} = {} or {name} = {}.", show(p), show(q)), None) }
    }
}

fn scale(k: &str) -> Option<i128> {
    Some(match k {
        "dozen" | "dozens" => 12,
        "hundred" => 100,
        "thousand" | "k" => 1000,
        "million" => 1_000_000,
        "billion" => 1_000_000_000,
        _ => return None,
    })
}

fn root(r: Ratio, k: u32) -> Option<Ratio> {
    let of = |n: i128| {
        let guess = if k == 2 { (n as f64).sqrt() } else { (n as f64).cbrt() }.round() as i128;
        (guess.checked_pow(k) == Some(n)).then_some(guess)
    };
    let (n, d) = r.parts();
    if n < 0 && k == 2 { None } else { Ratio::new(of(n)?, of(d)?) }
}

fn times(a: Poly, b: Poly) -> Option<Poly> {
    let z = Ratio::whole(0);
    if a[2].mul(b[1])? != z || a[1].mul(b[2])? != z || a[2].mul(b[2])? != z {
        return None;
    }
    Some([a[0].mul(b[0])?, a[0].mul(b[1])?.add(a[1].mul(b[0])?)?, a[0].mul(b[2])?.add(a[1].mul(b[1])?)?.add(a[2].mul(b[0])?)?])
}

fn constant(r: Ratio) -> Poly {
    [r, Ratio::whole(0), Ratio::whole(0)]
}

fn sum(t: &[T], at: &mut usize) -> Option<Poly> {
    let mut a = product(t, at)?;
    while let Some(T::Op(c @ ('+' | '-'))) = t.get(*at) {
        *at += 1;
        let b = product(t, at)?;
        for i in 0..3 {
            a[i] = a[i].add(if *c == '+' { b[i] } else { b[i].neg() })?;
        }
    }
    Some(a)
}

fn product(t: &[T], at: &mut usize) -> Option<Poly> {
    let mut a = power(t, at)?;
    loop {
        match t.get(*at) {
            Some(T::Op('*' | 'o')) => {
                *at += 1;
                a = times(a, power(t, at)?)?;
            }
            Some(T::Op('/')) => {
                *at += 1;
                let b = power(t, at)?;
                if b[1] != Ratio::whole(0) || b[2] != Ratio::whole(0) {
                    return None;
                }
                a = times(a, constant(Ratio::whole(1).div(b[0])?))?;
            }
            // "3x", "2(x + 1)"
            Some(T::X | T::Open) => a = times(a, power(t, at)?)?,
            _ => return Some(a),
        }
    }
}

fn power(t: &[T], at: &mut usize) -> Option<Poly> {
    if t.get(*at) == Some(&T::Op('-')) {
        *at += 1;
        let p = power(t, at)?;
        return Some(p.map(Ratio::neg));
    }
    let base = atom(t, at)?;
    if t.get(*at) != Some(&T::Op('^')) {
        return Some(base);
    }
    *at += 1;
    let minus = t.get(*at) == Some(&T::Op('-'));
    *at += usize::from(minus);
    let n = whole(atom(t, at)?[0]).filter(|n| (0..=200).contains(n))?;
    let mut out = constant(Ratio::whole(1));
    for _ in 0..n {
        out = times(out, base)?;
    }
    if minus {
        return (out[1] == Ratio::whole(0) && out[2] == Ratio::whole(0)).then(|| Ratio::whole(1).div(out[0]).map(constant))?;
    }
    Some(out)
}

fn atom(t: &[T], at: &mut usize) -> Option<Poly> {
    let here = *t.get(*at)?;
    *at += 1;
    match here {
        T::N(n) => Some(constant(n)),
        T::X => Some([Ratio::whole(0), Ratio::whole(1), Ratio::whole(0)]),
        T::Open => {
            let p = sum(t, at)?;
            (t.get(*at) == Some(&T::Close)).then(|| *at += 1)?;
            Some(p)
        }
        T::Root(k) => {
            let p = atom(t, at)?;
            (p[1] == Ratio::whole(0) && p[2] == Ratio::whole(0)).then(|| root(p[0], k).map(constant))?
        }
        _ => None,
    }
}

fn spelled(t: &[T]) -> String {
    let mut out = String::new();
    for (i, x) in t.iter().enumerate() {
        match x {
            T::N(n) => {
                let s = n.short();
                out.push_str(&if s.contains('/') && t.len() > 1 { format!("({s})") } else { s });
            }
            T::Op('-') if i == 0 || matches!(t[i - 1], T::Op(_) | T::Open) => out.push('-'),
            T::Op('^') => out.push('^'),
            T::Op(c) => out.push_str(match c {
                '*' | 'o' => " × ",
                '/' => " ÷ ",
                '+' => " + ",
                _ => " - ",
            }),
            T::Open => out.push('('),
            T::Close => out.push(')'),
            T::Root(2) => out.push('√'),
            T::Root(_) => out.push('∛'),
            T::X => out.push('x'),
        }
    }
    out
}

fn sides(a: Ratio, b: Ratio) -> (String, String) {
    let f = |r: Ratio| r.parts().0 as f64 / r.parts().1 as f64;
    let both = |r: Ratio| if r.parts().1 > 1 { format!("{}/{} ({})", r.parts().0, r.parts().1, near(f(r))) } else { r.text() };
    (both(a), both(b))
}

fn listed(v: &[Ratio]) -> String {
    let t: Vec<String> = v.iter().map(|r| r.short()).collect();
    match &t[..] {
        [rest @ .., last] if !rest.is_empty() => format!("{} and {last}", rest.join(", ")),
        _ => t.concat(),
    }
}

/// What it measures, how much of the base unit it is, and where its zero lies.
type Unit = (char, Ratio, Ratio);

fn unit(w: &[Word]) -> Option<(&'static str, Unit)> {
    let key = w.iter().map(|w| w.key.as_str()).collect::<Vec<_>>().join(" ");
    let (name, kind, n, d) = UNITS.iter().find(|(names, ..)| names.split('|').any(|n| n == key)).map(|(names, kind, n, d)| (names.split('|').next().unwrap_or(""), *kind, *n, *d))?;
    let zero = match name {
        "°C" => Ratio::new(27315, 100)?,
        "°F" => Ratio::new(45967 * 5, 900)?,
        _ => Ratio::whole(0),
    };
    Some((name, (kind, Ratio::new(n, d)?, zero)))
}

fn singular(name: &str) -> &str {
    match name {
        "feet" => "foot",
        "inches" => "inch",
        "stone" | "°C" | "°F" | "K" => name,
        n if n.len() > 3 => n.strip_suffix('s').unwrap_or(n),
        n => n,
    }
}

/// Exact by definition. Gallons, pints, cups and fluid ounces are American.
const UNITS: &[(&str, char, i128, i128)] = &[
    ("km|kilometer|kilometers|kilometre|kilometres|kms|k", 'l', 1000, 1),
    ("m|meter|meters|metre|metres", 'l', 1, 1),
    ("cm|centimeter|centimeters|centimetre|centimetres|cms", 'l', 1, 100),
    ("mm|millimeter|millimeters|millimetre|millimetres", 'l', 1, 1000),
    ("miles|mile|mi", 'l', 1_609_344, 1000),
    ("yards|yard|yd|yds", 'l', 9144, 10000),
    ("feet|foot|ft", 'l', 3048, 10000),
    ("inches|inch|in|ins", 'l', 254, 10000),
    ("kg|kilogram|kilograms|kilo|kilos|kgs", 'w', 1000, 1),
    ("g|gram|grams|gramme|grammes", 'w', 1, 1),
    ("mg|milligram|milligrams", 'w', 1, 1000),
    ("tonnes|tonne|metric ton|metric tons", 'w', 1_000_000, 1),
    ("pounds|pound|lb|lbs", 'w', 45_359_237, 100_000),
    ("ounces|ounce|oz", 'w', 45_359_237, 1_600_000),
    ("stone|stones", 'w', 45_359_237 * 14, 100_000),
    ("liters|liter|litre|litres|l", 'v', 1000, 1),
    ("ml|milliliter|milliliters|millilitre|millilitres", 'v', 1, 1),
    ("US gallons|gallon|gallons|us gallon|us gallons|gal", 'v', 3_785_411_784, 1_000_000),
    ("US quarts|quart|quarts", 'v', 946_352_946, 1_000_000),
    ("US pints|pint|pints", 'v', 473_176_473, 1_000_000),
    ("US cups|cup|cups", 'v', 2_365_882_365, 10_000_000),
    ("US fluid ounces|fluid ounce|fluid ounces|fl oz", 'v', 295_735_295_625, 10_000_000_000),
    ("tablespoons|tablespoon|tbsp", 'v', 1_478_676_478_125, 100_000_000_000),
    ("teaspoons|teaspoon|tsp", 'v', 492_892_159_375, 100_000_000_000),
    ("months|month", 'y', 1, 1),
    ("years|year|yrs|yr", 'y', 12, 1),
    ("decades|decade", 'y', 120, 1),
    ("seconds|second|secs|sec|s", 't', 1, 1),
    ("minutes|minute|mins|min", 't', 60, 1),
    ("hours|hour|hrs|hr|h", 't', 3600, 1),
    ("days|day", 't', 86400, 1),
    ("weeks|week|wks", 't', 604_800, 1),
    ("fortnights|fortnight", 't', 1_209_600, 1),
    ("°C|c|celsius|centigrade|degrees c|degrees celsius|degree celsius", 'd', 1, 1),
    ("°F|f|fahrenheit|farenheit|fahrenhiet|degrees f|degrees fahrenheit|degree fahrenheit", 'd', 5, 9),
    ("K|kelvin|kelvins", 'd', 1, 1),
    ("km/h|kph|kmh|kmph|km / h|kilometers per hour|kilometres per hour", 's', 1000, 3600),
    ("mph|miles per hour", 's', 1_609_344, 3_600_000),
    ("m/s|m / s|meters per second|metres per second", 's', 1, 1),
    ("GB|gigabyte|gigabytes|gb", 'b', 1_000_000_000, 1),
    ("MB|megabyte|megabytes|mb", 'b', 1_000_000, 1),
    ("KB|kilobyte|kilobytes|kb", 'b', 1000, 1),
    ("TB|terabyte|terabytes|tb", 'b', 1_000_000_000_000, 1),
];
