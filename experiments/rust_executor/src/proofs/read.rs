//! From a sentence to a claim. Every word must be used. A word that is not
//! known ends the reading, so "for some n" is never taken for "for all n".
use super::*;
use std::cell::Cell;

#[derive(Clone, Debug, PartialEq, Eq)]
enum Tok {
    N(Ratio),
    W(String),
    S(&'static str),
}
use Tok::{N, S, W};

fn w(t: Option<&Tok>) -> &str {
    match t {
        Some(W(x)) => x,
        Some(S(x)) => x,
        _ => "",
    }
}

fn lex(raw: &str) -> Option<Vec<Tok>> {
    let text = raw.to_lowercase().replace(['’', '‘'], "'");
    let c: Vec<char> = text.chars().collect();
    let (mut out, mut i) = (vec![], 0);
    // Quoted parts are kept together.
    let paired = c.iter().filter(|c| **c == '"').count() % 2 == 0;
    let mut quoted = false;
    while i < c.len() {
        let next = c.get(i + 1).copied().unwrap_or(' ');
        let third = c.get(i + 2).copied().unwrap_or(' ');
        let (tok, used) = match c[i] {
            x if x.is_whitespace() => {
                i += 1;
                continue;
            }
            x if x.is_ascii_digit() => {
                let from = i;
                while i < c.len() && (c[i].is_ascii_digit() || c[i] == '.' && c.get(i + 1).is_some_and(char::is_ascii_digit)) {
                    i += 1;
                }
                let t: String = c[from..i].iter().collect();
                if t.len() > 12 {
                    return None;
                }
                // "1st", "2nd"
                (N(Ratio::parse(&t)?), 0)
            }
            x if x.is_ascii_alphabetic() => {
                let from = i;
                while i < c.len() && (c[i].is_ascii_alphabetic() || c[i] == '\'') {
                    i += 1;
                }
                let mut t: String = c[from..i].iter().collect();
                if t == "non" && c.get(i) == Some(&'-') {
                    i += 1;
                    while i < c.len() && c[i].is_ascii_alphabetic() {
                        t.push(c[i]);
                        i += 1;
                    }
                }
                let t = t.trim_matches('\'');
                if let Some(t) = t.strip_suffix("n't") {
                    out.push(W(match t {
                        "ca" => "can".into(),
                        t => t.into(),
                    }));
                    out.push(W("not".into()));
                    continue;
                }
                if t == "cannot" {
                    out.extend([W("can".into()), W("not".into())]);
                    continue;
                }
                if t.contains('\'') {
                    return None;
                }
                (W(t.into()), 0)
            }
            '<' if next == '-' && third == '>' || next == '=' && third == '>' => (S("iff"), 3),
            '<' if next == '=' => (S("<="), 2),
            '<' if next == '>' => (S("!="), 2),
            '<' => (S("<"), 1),
            '>' if next == '=' => (S(">="), 2),
            '>' => (S(">"), 1),
            '≤' | '⩽' => (S("<="), 1),
            '≥' | '⩾' => (S(">="), 1),
            '≠' => (S("!="), 1),
            '!' if next == '=' => (S("!="), 2),
            '=' if next == '>' => (S("implies"), 2),
            '=' if next == '=' && third != '>' => (S("="), 2),
            '=' => (S("="), 1),
            '-' | '−' | '–' if next == '>' => (S("implies"), 2),
            '→' | '⇒' | '⟹' | '⟶' => (S("implies"), 1),
            '↔' | '⇔' | '⟺' | '≡' => (S("iff"), 1),
            '∧' => (S("and"), 1),
            '&' => (S("and"), if next == '&' { 2 } else { 1 }),
            '∨' => (S("or"), 1),
            '|' if next == '|' => (S("or"), 2),
            '∣' => (S("divides"), 1),
            '¬' | '~' => (S("not"), 1),
            '!' if next.is_ascii_alphabetic() || next == '(' => (S("not"), 1),
            '+' => (S("+"), 1),
            '-' | '−' | '–' => (S("-"), 1),
            '*' if next == '*' => (S("^"), 2),
            '*' | '×' | '·' | '⋅' => (S("*"), 1),
            '/' | '÷' => (S("/"), 1),
            '^' => (S("^"), 1),
            '²' => {
                out.push(S("^"));
                (N(Ratio::whole(2)), 1)
            }
            '³' => {
                out.push(S("^"));
                (N(Ratio::whole(3)), 1)
            }
            '(' | '[' => (S("("), 1),
            ')' | ']' => (S(")"), 1),
            ',' | ':' | ';' => (S(","), 1),
            '.' | '?' | '!' => {
                i += 1;
                if c[i..].iter().any(|c| c.is_alphanumeric()) && !quoted {
                    out.push(S("."));
                }
                continue;
            }
            '"' if paired => {
                quoted = !quoted;
                (S(if quoted { "(" } else { ")" }), 1)
            }
            '“' => (S("("), 1),
            '”' => (S(")"), 1),
            '"' | '`' | '$' | '\'' => {
                i += 1;
                continue;
            }
            '∀' => (W("all".into()), 1),
            _ => return None,
        };
        out.push(tok);
        i += used;
        if used == 0 {
            continue;
        }
    }
    Some(out)
}

const NOUNS: &[&str] = &["number", "numbers", "integer", "integers", "real", "reals", "natural", "naturals", "value", "values", "rationals", "ints", "int"];
const ADJS: &[&str] = &["real", "whole", "natural", "rational", "integer", "positive", "negative", "nonnegative", "nonzero", "even", "odd"];
const ALL: &[&str] = &["all", "every", "any", "each", "arbitrary"];

#[derive(Clone, Debug, Default)]
struct State {
    names: Vec<String>,
    given: Vec<Claim>,
    /// Words that hold for every letter: "for positive numbers".
    general: Vec<String>,
    domain: Option<Domain>,
    /// Numbers that were described, not named.
    fresh: usize,
}

struct Reader {
    logic: bool,
    /// Which of the ways to group an unclear sentence: "and" before "or",
    /// the last "then" first, "equivalent" before "if".
    way: u8,
    left: Cell<usize>,
    /// Single letters in the message.
    letters: BTreeSet<char>,
}

/// Splits a polite request from what should be proved.
fn request(mut t: &[Tok]) -> (Vec<Vec<Tok>>, bool) {
    let mut asked = false;
    loop {
        let before = t.len();
        let words: Vec<&str> = t.iter().take(7).map(|x| w(Some(x))).collect();
        let starts = |p: &str| {
            let p: Vec<&str> = p.split(' ').collect();
            words.len() >= p.len() && p.iter().zip(&words).all(|(p, w)| p.split('|').any(|p| p == *w))
        };
        for p in [
            "please", "hey", "hi", "hello", "ok", "okay", "so", "now", ",", ".", "can you", "could you", "would you", "can we", "i think", "i believe",
            "i want to", "i want you to", "i would like to", "i would like you to", "help me", "help me to", "let us", "quick question", "quick", "corollary", "also", "and", "well", "um", "hmm", "question", "thanks",
        ] {
            if starts(p) {
                t = &t[p.split(' ').count()..];
                break;
            }
        }
        for p in [
            "prove|show|verify|check|demonstrate|confirm|disprove|determine|decide|establish|see me that|whether",
            "prove|show|verify|check|demonstrate|confirm|disprove|determine|decide|establish|see that|whether|this",
            "give me a proof that", "give a proof that", "tell me whether", "tell me if", "do you know if|whether", "can it be proved that",
            "prove|disprove or disprove|prove that|whether", "prove|disprove or disprove|prove",
            "prove|disprove|show|verify|demonstrate|check|confirm",
            "is it always|ever|actually|really|also|necessarily true|correct|right|valid that", "is it true|correct|right|valid|so that", "is it the case that", "is it always the case that", "is it true|correct|right|valid", "is it always true",
            "is this|the|that following|statement|claim true|correct|right|valid", "is this|that true|correct|right|valid", "is the following statement|claim true|correct|right|valid",
            "true or false", "true|false", "does it follow that", "it is true that", "is the statement|claim", "how do i|you|we prove|show that", "why is it true that",
            "claim", "statement", "theorem",
        ] {
            let len = p.split(' ').count();
            if starts(p) && t.len() > len && !(p == "true|false" && w(t.get(1)) != ",") {
                asked = true;
                t = &t[len..];
                break;
            }
        }
        if t.len() == before {
            break;
        }
    }
    // "..., right?"
    for p in [
        "is this|that|it true|correct|right|valid", "is this|that|it always true|correct", "true or false", "right|correct|true|yes|no|agree", "is that so", "is this|that a tautology", "prove it", "can you prove it|this|that",
        "please",
    ] {
        let p: Vec<&str> = p.split(' ').collect();
        if t.len() > p.len() + 1
            && matches!(w(t.get(t.len() - p.len() - 1)), "," | "." | "-")
            && p.iter().zip(&t[t.len() - p.len()..]).all(|(p, x)| p.split('|').any(|p| p == w(Some(x))))
        {
            asked = true;
            t = &t[..t.len() - p.len() - 1];
        }
    }
    while matches!(w(t.last()), "," | "." | "please") {
        t = &t[..t.len() - 1];
    }
    let mut out = vec![t.to_vec()];
    // "check if p implies q"
    if w(t.first()) == "if" && asked {
        out.push(t[1..].to_vec());
    }
    (out, asked)
}

pub(crate) fn wants_proof(raw: &str) -> bool {
    let Some(t) = lex(raw) else {
        let low = raw.trim_start().to_lowercase();
        return low.starts_with("prove ") || low.starts_with("please prove ") || low.starts_with("can you prove ");
    };
    let proves = t.iter().take(5).any(|x| matches!(w(Some(x)), "prove" | "disprove" | "proof"));
    proves && request(&t).1
}

/// Every way to read the claim. They must agree before anything is said.
pub(super) fn claims(raw: &str) -> Vec<Problem> {
    let mut out: Vec<Problem> = vec![];
    for way in 0..8 {
        if let Some(p) = claim(raw, way)
            && !out.contains(&p)
        {
            out.push(p);
        }
    }
    out
}

fn claim(raw: &str, grouping: u8) -> Option<Problem> {
    let mut t = lex(raw)?;
    // "If a divides b, prove that ..."
    while let Some(i) = (1..t.len()).find(|&i| matches!(w(t.get(i)), "prove" | "show" | "verify") && matches!(w(t.get(i - 1)), "," | "then")) {
        t.drain(i..i + 1 + usize::from(w(t.get(i + 1)) == "that"));
    }
    if t.len() > 70 || t.len() < 3 {
        return None;
    }
    let (ways, asked) = request(&t);
    let opens = matches!(w(t.first()), "if" | "is" | "are" | "does" | "do" | "for" | "let" | "suppose" | "given" | "must" | "assuming" | "assume") || t.iter().any(|x| matches!(w(Some(x)), "implies" | "iff"));
    if !asked && !(raw.trim_end().ends_with('?')) && !opens {
        return None;
    }
    let letters = t.iter().filter_map(|x| if let W(x) = x && x.len() == 1 { x.chars().next() } else { None }).collect::<BTreeSet<_>>();
    for logic in [true, false] {
        for way in &ways {
            let r = Reader { logic, way: grouping, left: Cell::new(60_000), letters: letters.clone() };
            let way = relations(&spread(way, &letters));
            let mut s = State::default();
            let Some(rest) = r.domains(way, &mut s) else { continue };
            if let Some(goal) = r.claim(&rest, &mut s)
                && let Some(p) = r.finish(goal, s)
            {
                return Some(p);
            }
        }
    }
    None
}

/// "2ab" and "xy = yx" are products. "cat" is a word.
fn spread(t: &[Tok], letters: &BTreeSet<char>) -> Vec<Tok> {
    const KNOWN: &[&str] = &["even", "than", "plus", "over", "real", "zero", "true", "then", "that", "when", "does", "both", "nine", "five", "four", "cube", "each", "some", "with", "from", "sums", "less", "more", "most", "holds", "must", "will", "we", "is", "or", "if", "of", "by", "to", "an", "and", "the", "not", "for", "be", "it", "all", "any", "two", "odd", "iff", "are", "do", "no", "as", "in", "at", "so", "can", "sum", "one", "six", "ten", "but", "nor", "let", "its", "on", "we", "has"];
    let sign = |x: Option<&Tok>| matches!(x, Some(N(_) | S("+" | "-" | "*" | "/" | "^" | "=" | "<" | ">" | "<=" | ">=" | "!=")));
    let mut out = vec![];
    for (i, x) in t.iter().enumerate() {
        match x {
            W(word) if (2..=4).contains(&word.len()) && !KNOWN.contains(&word.as_str()) => {
                let (left, right) = (i.checked_sub(1).and_then(|i| t.get(i)), t.get(i + 1));
                let edge = |x: Option<&Tok>| sign(x) || x.is_none() || matches!(x, Some(S("(" | ")" | "," | "and" | ".")));
                if word.chars().all(|c| letters.contains(&c)) || (sign(left) || sign(right)) && edge(left) && edge(right) {
                    out.extend(word.chars().map(|c| W(c.into())));
                } else {
                    out.push(x.clone());
                }
            }
            x => out.push(x.clone()),
        }
    }
    out
}

/// "is greater than or equal to" becomes ">=".
fn relations(t: &[Tok]) -> Vec<Tok> {
    const WORDS: &[(&str, &str)] = &[
        ("greater|more|bigger|larger than or equal to", ">="), ("less|smaller|fewer than or equal to", "<="), ("greater|more|bigger|larger or equal to", ">="), ("less|smaller or equal to", "<="),
        ("no less|smaller than", ">="), ("no more|greater|bigger|larger than", "<="), ("never less|smaller than", ">="), ("never more|greater|bigger|larger than", "<="),
        ("not equal to", "!="), ("not the same as", "!="), ("different from", "!="), ("greater|more|bigger|larger than", ">"), ("less|smaller than", "<"), ("at least", ">="), ("at most", "<="),
        ("equal to", "="), ("the same as", "="), ("the same thing as", "="), ("equals", "="), ("equal", "="), ("exceeds", ">"), ("identical to", "="),
    ];
    let mut out: Vec<Tok> = vec![];
    let mut i = 0;
    'next: while i < t.len() {
        for (p, sign) in WORDS {
            let p: Vec<&str> = p.split(' ').collect();
            if i + p.len() <= t.len() && p.iter().zip(&t[i..]).all(|(p, x)| p.split('|').any(|p| p == w(Some(x)))) {
                while matches!(w(out.last()), "strictly" | "always" | "also") && !(out.len() > 1 && w(out.get(out.len() - 2)) == "not") {
                    out.pop();
                }
                let mut sign = *sign;
                if w(out.last()) == "not" {
                    out.pop();
                    sign = match sign {
                        "=" => "!=",
                        "<" => ">=",
                        ">" => "<=",
                        "<=" => ">",
                        ">=" => "<",
                        s => s,
                    };
                }
                if matches!(w(out.last()), "is" | "are" | "be") && out.len() > 1 {
                    out.pop();
                }
                out.push(S(sign));
                i += p.len();
                continue 'next;
            }
        }
        out.push(t[i].clone());
        i += 1;
    }
    out
}

fn depths(t: &[Tok]) -> Option<Vec<i32>> {
    let (mut d, mut out) = (0, vec![]);
    for x in t {
        if *x == S("(") {
            out.push(d);
            d += 1;
        } else if *x == S(")") {
            d -= 1;
            out.push(d);
            if d < 0 {
                return None;
            }
        } else {
            out.push(d);
        }
    }
    (d == 0).then_some(out)
}

fn is(t: &[Tok], at: usize, p: &str) -> bool {
    let p: Vec<&str> = p.split(' ').collect();
    at + p.len() <= t.len() && p.iter().zip(&t[at..]).all(|(p, x)| p.split('|').any(|p| p == w(Some(x))))
}

fn not(c: Claim) -> Claim {
    Claim::Not(Box::new(c))
}
fn both(a: Claim, b: Claim) -> Claim {
    Claim::And(Box::new(a), Box::new(b))
}
fn implies(a: Claim, b: Claim) -> Claim {
    Claim::If(Box::new(a), Box::new(b))
}
fn same(a: Claim, b: Claim) -> Claim {
    Claim::Iff(Box::new(a), Box::new(b))
}
fn zero(r: Rel, n: Num) -> Claim {
    Claim::Rel(r, n, Num::Is(Ratio::whole(0)))
}

fn described(word: &str, n: &Num) -> Option<Claim> {
    Some(match word {
        "positive" => zero(Rel::Gt, n.clone()),
        "negative" => zero(Rel::Lt, n.clone()),
        "nonnegative" => zero(Rel::Ge, n.clone()),
        "nonzero" => zero(Rel::Ne, n.clone()),
        "zero" => zero(Rel::Eq, n.clone()),
        "even" => Claim::Rest(n.clone(), 2, 0),
        "odd" => Claim::Rest(n.clone(), 2, 1),
        _ => return None,
    })
}

impl State {
    fn letter(&mut self, c: &str) -> usize {
        self.names.iter().position(|n| n == c).unwrap_or_else(|| {
            self.names.push(c.into());
            self.names.len() - 1
        })
    }

    fn set(&mut self, word: &str) -> Option<()> {
        let domain = match word {
            "integer" | "integers" | "int" | "ints" => Domain::Integers,
            "whole" | "natural" | "naturals" => Domain::Naturals,
            "real" | "reals" | "rational" | "rationals" => Domain::Reals,
            _ => return Some(()),
        };
        // "positive whole numbers" and "natural numbers" agree with integers.
        match self.domain {
            None => self.domain = Some(domain),
            Some(d) if d == domain => {}
            Some(Domain::Integers) if domain == Domain::Naturals => self.domain = Some(domain),
            Some(Domain::Naturals) if domain == Domain::Integers => {}
            _ => return None,
        }
        Some(())
    }
}

/// "positive even integers": the words, and where they end.
fn class(t: &[Tok], mut i: usize) -> Option<(Vec<String>, usize)> {
    let from = i;
    let mut words = vec![];
    while ADJS.contains(&w(t.get(i))) || w(t.get(i)) == "and" && i > from && ADJS.contains(&w(t.get(i + 1))) && ADJS.contains(&w(t.get(i - 1))) {
        if w(t.get(i)) != "and" {
            words.push(w(t.get(i)).to_owned());
        }
        i += 1;
    }
    if NOUNS.contains(&w(t.get(i))) {
        words.push(w(t.get(i)).to_owned());
        i += 1;
    }
    (i > from).then_some((words, i))
}

/// "a, b and c"
fn letters(t: &[Tok], mut i: usize) -> Option<(Vec<String>, usize)> {
    let one = |i: usize| matches!(t.get(i), Some(W(x)) if x.len() == 1);
    if !one(i) {
        return None;
    }
    let mut out = vec![w(t.get(i)).to_owned()];
    i += 1;
    loop {
        let mut j = i;
        while matches!(w(t.get(j)), "," | "and") {
            j += 1;
        }
        // "for all a and b, a + b = b + a" must not take the third letter.
        let goes_on = one(j) && !matches!(t.get(j + 1), Some(S("+" | "-" | "*" | "/" | "^" | "=" | "<" | ">" | "<=" | ">=" | "!=" | "(")))
            && !matches!(w(t.get(j + 1)), "is" | "divides" | "times" | "plus" | "minus" | "squared" | "cubed" | "implies")
            && !(one(j + 1));
        if j == i || !goes_on || out.contains(&w(t.get(j)).to_owned()) {
            return Some((out, i));
        }
        out.push(w(t.get(j)).to_owned());
        i = j + 1;
    }
}

impl Reader {
    /// Take out "for all integers n", "where x is a real number" and the like.
    fn domains(&self, mut t: Vec<Tok>, s: &mut State) -> Option<Vec<Tok>> {
        const OPEN: &[&str] = &["for", "where", "when", "if", "with", "let", "suppose", "assume", "assuming", "given", "over", "in", "on", "whenever", "using", "among"];
        let mut i = 0;
        'next: while i < t.len() {
            let from = i;
            let mut j = i;
            let opened = OPEN.contains(&w(t.get(j)));
            if opened {
                j += 1;
            }
            let inside = i > 0 && t[i - 1] == S("(");
            if !opened && !inside && i != 0 {
                i += 1;
                continue;
            }
            while matches!(w(t.get(j)), "that" | "the" | "both") {
                j += 1;
            }
            let all = ALL.contains(&w(t.get(j)));
            let start = j;
            while ALL.contains(&w(t.get(j))) || matches!(w(t.get(j)), "two" | "three" | "possible" | "a" | "an") && class(&t, j + 1).is_some() {
                j += 1;
            }
            let quantified = opened && w(t.get(from)) != "if" || all || inside;
            let mut done = None;
            // "for all real numbers x and y", "over the integers"
            if quantified && let Some((words, end)) = class(&t, j) {
                let (named, end) = letters(&t, end).map_or((None, end), |(n, e)| (Some(n), e));
                // "every even number is ..." is about the number, not a condition.
                let closes = matches!(w(t.get(end)), "" | "," | "." | ")" | "then" | "we") || end == t.len() || (opened || named.is_some()) && !matches!(w(t.get(end)), "is" | "are" | "divisible" | "squared" | "times" | "plus");
                if closes && (named.is_some() || opened || inside) {
                    self.settle(s, &words, named.as_deref())?;
                    done = Some(end);
                }
            }
            // "for all n", "for any x, y"
            if done.is_none() && all && let Some((named, end)) = letters(&t, j) {
                let next = w(t.get(end));
                if matches!(next, "" | "," | "." | ")") || opened && !matches!(t.get(end), Some(S("<" | ">" | "<=" | ">=" | "!=" | "=" | "+" | "-" | "*" | "^"))) {
                    for n in named {
                        s.letter(&n);
                    }
                    done = Some(end);
                }
            }
            // "if n is an integer", "where a and b are odd integers"
            if done.is_none() && opened && !self.logic && let Some((named, end)) = letters(&t, start) && matches!(w(t.get(end)), "is" | "are" | "be") {
                let mut k = end + 1;
                while matches!(w(t.get(k)), "a" | "an" | "any" | "all" | "both" | "two" | "also") {
                    k += 1;
                }
                if let Some((words, end)) = class(&t, k)
                    && words.last().is_some_and(|x| NOUNS.contains(&x.as_str()))
                    && matches!(w(t.get(end)), "" | "," | "." | ")" | "then")
                {
                    self.settle(s, &words, Some(&named))?;
                    done = Some(end);
                }
            }
            // "for x > 0", "for all n >= 1"
            if done.is_none() && opened && !self.logic && !matches!(w(t.get(from)), "if" | "in" | "on" | "over") {
                let end = (start..t.len()).find(|&k| matches!(w(Some(&t[k])), "," | "." | ")" | "then")).unwrap_or(t.len());
                let at = if all { j } else { start };
                if at < end && t[at..end].iter().any(|x| matches!(x, S("<" | ">" | "<=" | ">=" | "!=" | "=")))
                    && let Some(c) = self.claim(&t[at..end], s)
                {
                    s.given.push(c);
                    done = Some(end);
                }
            }
            if let Some(mut end) = done {
                if matches!(w(t.get(end)), "," | "." | "then") {
                    end += 1;
                }
                let mut from = from;
                while from > 0 && matches!(w(t.get(from - 1)), ",") {
                    from -= 1;
                }
                if from > 0 && end < t.len() && t[from - 1] == S("(") && t[end] == S(")") {
                    from -= 1;
                    end += 1;
                }
                // "for all n, and ..."
                let gap = from > 0 && end < t.len();
                t.drain(from..end);
                if gap {
                    t.insert(from, S(","));
                }
                i = 0;
                while matches!(w(t.first()), "," | "." | "that") {
                    t.remove(0);
                }
                // "prove" after "let n be even."
                let (ways, _) = request(&t);
                t = ways.into_iter().next()?;
                continue 'next;
            }
            i += 1;
        }
        Some(t)
    }

    fn settle(&self, s: &mut State, words: &[String], named: Option<&[String]>) -> Option<()> {
        for word in words {
            s.set(word)?;
            match named {
                Some(named) => {
                    for n in named {
                        let v = Num::Var(s.letter(n));
                        s.given.extend(described(word, &v));
                    }
                }
                None => s.general.push(word.clone()),
            }
        }
        named.is_none_or(|n| n.iter().all(|n| !n.is_empty())).then_some(())
    }

    fn finish(&self, goal: Claim, mut s: State) -> Option<Problem> {
        if self.logic {
            // "for all integers" does not go with letters that stand for statements.
            return (s.domain.is_none() && s.given.is_empty() && s.general.is_empty() && (1..=6).contains(&s.names.len()))
                .then_some(Problem { names: s.names, domain: Domain::Logic, given: vec![], goal });
        }
        for word in std::mem::take(&mut s.general) {
            for i in 0..s.names.len() {
                s.given.extend(described(&word, &Num::Var(i)));
            }
        }
        let whole = |c: &Claim| c.any(&|c| matches!(c, Claim::Rest(..) | Claim::Divides(..)));
        let parity = whole(&goal) || s.given.iter().any(whole);
        let open = denominators(&goal, &s.given);
        let mut divides = false;
        s.given.iter().chain([&goal]).for_each(|c| c.numbers(&mut |n| divides |= matches!(n, Num::Div(..)) || matches!(n, Num::Is(r) if r.d != 1)));
        let counts = !s.names.is_empty() && s.names.iter().all(|n| matches!(n.as_str(), "n" | "m" | "k" | "j" | "l"));
        let domain = match s.domain {
            Some(Domain::Reals) if parity => return None,
            Some(d) => d,
            None if parity || counts && !divides => Domain::Integers,
            None => Domain::Reals,
        };
        if divides && domain != Domain::Reals || s.names.len() > 6 {
            return None;
        }
        s.given.extend(open.into_iter().map(|d| zero(Rel::Ne, d)));
        let mut given: Vec<Claim> = vec![];
        for c in s.given {
            if !given.contains(&c) {
                given.push(c);
            }
        }
        Some(Problem { names: s.names, domain, given, goal })
    }

    /// One reading, with what it changed undone if it fails.
    fn attempt<T>(&self, s: &mut State, f: impl FnOnce(&mut State) -> Option<T>) -> Option<T> {
        let before = s.clone();
        let out = f(s);
        if out.is_none() {
            *s = before;
        }
        out
    }

    fn two(&self, a: &[Tok], b: &[Tok], s: &mut State) -> Option<(Claim, Claim)> {
        self.attempt(s, |s| Some((self.claim(a, s)?, self.claim(b, s)?)))
    }

    /// The first part may not describe a number: "if a multiple of 4 is even".
    fn one_way(&self, a: &[Tok], b: &[Tok], s: &mut State) -> Option<(Claim, Claim)> {
        self.attempt(s, |s| {
            let fresh = s.fresh;
            let a = self.claim(a, s)?;
            (s.fresh == fresh).then_some(())?;
            Some((a, self.claim(b, s)?))
        })
    }

    fn denied(&self, t: &[Tok], s: &mut State) -> Option<Claim> {
        self.attempt(s, |s| {
            let fresh = s.fresh;
            let c = self.claim(t, s)?;
            (s.fresh == fresh).then(|| not(c))
        })
    }

    fn claim(&self, t: &[Tok], s: &mut State) -> Option<Claim> {
        self.left.set(self.left.get().checked_sub(1)?);
        let mut t = t;
        while matches!(w(t.first()), "," | "." | "that" | "then") {
            t = &t[1..];
        }
        while matches!(w(t.last()), "," | ".") {
            t = &t[..t.len() - 1];
        }
        let d = depths(t)?;
        if t.is_empty() {
            return None;
        }
        if t[0] == S("(") && t.last() == Some(&S(")")) && d[1..t.len() - 1].iter().all(|&x| x > 0) {
            return self.claim(&t[1..t.len() - 1], s);
        }
        let top = |words: &[&str]| -> Vec<usize> { (1..t.len()).filter(|&i| d[i] == 0 && words.contains(&w(t.get(i)))).collect() };
        let first = w(t.first());
        if self.way & 4 != 0 && let Some(c) = self.equivalent(t, &d, s) {
            return Some(c);
        }

        if matches!(first, "if" | "when" | "whenever" | "assuming" | "given" | "suppose" | "assume" | "since" | "let") {
            let t = &t[usize::from(w(t.get(1)) == "that")..];
            let d = depths(t)?;
            let at = |words: &[&str]| (1..t.len()).filter(|&i| d[i] == 0 && words.contains(&w(t.get(i)))).collect::<Vec<_>>();
            let mut thens = at(&["then"]);
            if self.way & 2 != 0 {
                thens.reverse();
            }
            for i in thens.into_iter().chain(at(&[",", "."]).into_iter().rev()) {
                if let Some((a, b)) = self.one_way(&t[1..i], &t[i + 1..], s) {
                    return Some(implies(a, b));
                }
            }
            for i in at(&["does", "do", "must", "is"]) {
                if let Some((a, b)) = self.one_way(&t[1..i], &t[i..], s) {
                    return Some(implies(a, b));
                }
            }
            // One condition among others: "suppose p. suppose q."
            return if matches!(first, "if" | "when" | "whenever" | "since" | "let") { None } else { self.claim(&t[1..], s) };
        }
        for p in ["it is not true that", "it is false that", "it is not the case that", "not both"] {
            if is(t, 0, p) {
                return self.denied(&t[p.split(' ').count()..], s);
            }
        }
        if matches!(first, "both" | "either") {
            return self.claim(&t[1..], s);
        }
        if first == "neither" {
            for i in top(&["nor"]) {
                if let Some((a, b)) = self.two(&t[1..i], &t[i + 1..], s) {
                    return Some(both(not(a), not(b)));
                }
            }
            return None;
        }
        // A question: "does p imply q", "is n^2 even".
        // "Can" asks for one example, which is another question.
        if matches!(first, "does" | "do" | "must" | "will" | "would") {
            let end = t.len() - usize::from(matches!(w(t.last()), "follow" | "follows" | "hold"));
            return self.claim(&t[1..end], s);
        }
        if matches!(first, "is" | "are") {
            if let Some(c) = self.attempt(s, |s| self.claim(&t[1..], s)) {
                return Some(c);
            }
            for i in 2..t.len() {
                let moved: Vec<Tok> = t[1..i].iter().chain([&t[0]]).chain(&t[i..]).cloned().collect();
                if d[i] == 0 && let Some(c) = self.attempt(s, |s| self.claim(&moved, s)) {
                    return Some(c);
                }
            }
            return None;
        }
        // About the whole of what comes before.
        for (p, truth) in [
            ("is|are always true", true), ("is|are always valid", true), ("always holds|hold", true), ("is a tautology", true), ("is necessarily true", true), ("is true for all values", true),
            ("is|are always false", false), ("is|are never true", false), ("is a contradiction", false), ("is impossible", false), ("can not both be true", false), ("can not be true", false),
            ("can never be true", false), ("can never both be true", false), ("can not both hold", false), ("can not both be true at the same time", false), ("can not be true at the same time", false), ("can not happen", false),
        ] {
            let len = p.split(' ').count();
            if t.len() > len && is(t, t.len() - len, p) {
                let t = &t[..t.len() - len];
                return if truth { self.claim(t, s) } else { self.denied(t, s) };
            }
        }

        // Joined statements, the loosest first.
        let split = |p: &str| -> Vec<(usize, usize)> {
            let len = p.split(' ').count();
            (1..t.len()).filter(|&i| d[i] == 0 && is(t, i, p)).map(|i| (i, i + len)).collect()
        };
        if let Some(c) = self.equivalent(t, &d, s) {
            return Some(c);
        }
        // "p implies q and q implies r" is two claims.
        let arrow = |t: &[Tok]| depths(t).is_some_and(|d| t.iter().zip(d).any(|(x, d)| d == 0 && matches!(w(Some(x)), "implies" | "imply" | "if")));
        for i in top(&["and", ",", "but"]) {
            if arrow(&t[..i]) && arrow(&t[i + 1..]) && let Some((a, b)) = self.two(&t[..i], &t[i + 1..], s) {
                return Some(both(a, b));
            }
        }
        for i in top(&["or"]) {
            if arrow(&t[..i]) && arrow(&t[i + 1..]) && let Some((a, b)) = self.two(&t[..i], &t[i + 1..], s) {
                return Some(Claim::Or(Box::new(a), Box::new(b)));
            }
        }
        for p in ["implies that", "implies", "means that", "mean that", "means", "mean", "imply that", "imply", "entails", "only if", "therefore", "hence"] {
            for (i, j) in split(p) {
                if let Some((a, b)) = self.one_way(&t[..i], &t[j..], s) {
                    return Some(implies(a, b));
                }
            }
        }
        for p in ["follows from", "follow from", "if", "whenever", "when", "provided that", "provided", "as long as", "given", "given that", "assuming", "assuming that"] {
            for (i, j) in split(p) {
                if let Some((b, a)) = self.one_way(&t[j..], &t[..i], s).map(|(a, b)| (b, a)) {
                    return Some(implies(a, b));
                }
            }
        }
        // "p or q, and not p" and "p or q is true and p is false"
        let breaks = |i: usize| w(t.get(i - 1)) == "," || matches!(w(t.get(i - 1)), "true" | "false") || w(t.get(i)) == ".";
        for i in top(&["and", "but", "."]) {
            if (breaks(i) || self.way & 1 != 0) && let Some((a, b)) = self.two(&t[..i], &t[i + 1..], s) {
                return Some(both(a, b));
            }
        }
        for i in top(&["or"]) {
            if let Some((a, b)) = self.attempt(s, |s| {
                let fresh = s.fresh;
                let pair = self.two(&t[..i], &t[i + 1..], s)?;
                (s.fresh == fresh).then_some(pair)
            }) {
                return Some(Claim::Or(Box::new(a), Box::new(b)));
            }
        }
        for i in top(&["and", "but", ","]) {
            let j = i + 1 + usize::from(w(t.get(i)) == "," && w(t.get(i + 1)) == "and");
            if let Some((a, b)) = self.two(&t[..i], t.get(j..)?, s) {
                return Some(both(a, b));
            }
        }
        if first == "not" {
            return self.denied(&t[1..], s);
        }
        if let Some(c) = self.attempt(s, |s| self.atom(t, s)) {
            return Some(c);
        }
        None
    }

    fn equivalent(&self, t: &[Tok], d: &[i32], s: &mut State) -> Option<Claim> {
        for p in ["if and only if", "iff", "exactly when", "just when", "is|are logically equivalent to", "is|are equivalent to", "logically equivalent to", "equivalent to", "means the same as", "means the same thing as", "is logically =", "logically =", "="] {
            if p.ends_with('=') && !self.logic {
                continue;
            }
            let len = p.split(' ').count();
            for i in (1..t.len()).filter(|&i| d[i] == 0 && is(t, i, p)) {
                if let Some((a, b)) = self.two(&t[..i], &t[i + len..], s) {
                    return Some(same(a, b));
                }
            }
        }
        for p in ["are|is logically equivalent", "are|is equivalent", "are|is =", "logically equivalent", "equivalent", "="] {
            let len = p.split(' ').count();
            if t.len() > len && is(t, t.len() - len, p) {
                for i in (1..t.len() - len).filter(|&i| d[i] == 0 && w(t.get(i)) == "and") {
                    if let Some((a, b)) = self.two(&t[..i], &t[i + 1..t.len() - len], s) {
                        return Some(same(a, b));
                    }
                }
            }
        }
        None
    }

    /// "divides b or c", "is divisible by 2 or 3": the start is said once.
    fn shared(&self, t: &[Tok], d: &[i32], verb: usize, s: &mut State) -> Option<Claim> {
        if t[verb..].iter().any(|x| matches!(w(Some(x)), "not" | "never")) {
            return None;
        }
        for i in (verb + 2..t.len()).filter(|&i| d[i] == 0 && matches!(w(t.get(i)), "or" | "and")) {
            for from in verb + 1..i {
                let rest = [&t[..from], &t[i + 1..]].concat();
                if let Some((a, b)) = self.attempt(s, |s| {
                    let a = self.atom(&t[..i], s)?;
                    let fresh = s.fresh;
                    let b = self.atom(&rest, s)?;
                    (s.fresh == fresh && fresh == 0).then_some((a, b))
                }) {
                    return Some(if w(t.get(i)) == "or" { Claim::Or(Box::new(a), Box::new(b)) } else { both(a, b) });
                }
            }
        }
        None
    }

    fn atom(&self, t: &[Tok], s: &mut State) -> Option<Claim> {
        if self.logic {
            let (name, rest) = t.split_first()?;
            let W(name) = name else { return None };
            if name.len() != 1 {
                return None;
            }
            let c = Claim::Letter(s.letter(name));
            return match rest.iter().map(|x| w(Some(x))).collect::<Vec<_>>()[..] {
                [] | ["is" | "be" | "holds" | "hold", "true"] | ["holds" | "hold" | "true"] | ["is", "also", "true"] => Some(c),
                ["is" | "be", "false"] | ["is", "not", "true"] | ["is", "also", "false"] | ["does", "not", "hold"] | ["false"] => Some(not(c)),
                _ => None,
            };
        }
        let d = depths(t)?;
        let signs: Vec<usize> = (1..t.len()).filter(|&i| d[i] == 0 && matches!(t[i], S("=" | "<" | ">" | "<=" | ">=" | "!="))).collect();
        if !signs.is_empty() {
            let mut edges = vec![];
            let mut from = 0;
            for &i in signs.iter().chain([&t.len()]) {
                let mut part = &t[from..i];
                while matches!(w(part.last()), "is" | "are" | "always" | "be" | "also") {
                    part = &part[..part.len() - 1];
                }
                while matches!(w(part.first()), "always" | "both") {
                    part = &part[1..];
                }
                edges.push(self.number(part, s)?);
                from = i + 1;
            }
            let mut out: Option<Claim> = None;
            for (k, &i) in signs.iter().enumerate() {
                let rel = match t[i] {
                    S("=") => Rel::Eq,
                    S("<") => Rel::Lt,
                    S(">") => Rel::Gt,
                    S("<=") => Rel::Le,
                    S(">=") => Rel::Ge,
                    _ => Rel::Ne,
                };
                let c = Claim::Rel(rel, edges[k].clone(), edges[k + 1].clone());
                out = Some(out.map_or(c.clone(), |o| both(o, c)));
            }
            return out;
        }
        for i in (1..t.len()).filter(|&i| d[i] == 0 && matches!(w(t.get(i)), "divides" | "divide")) {
            return self
                .attempt(s, |s| {
                    let (a, b) = (self.number(&t[..i], s)?, self.number(&t[i + 1..], s)?);
                    Some(divides(a, b))
                })
                .or_else(|| self.shared(t, &d, i, s));
        }
        // "leaves remainder 1 when divided by 8"
        for p in ["leaves a remainder of", "leaves remainder", "leaves a remainder", "has a remainder of", "has remainder", "leave a remainder of", "leave remainder", "gives remainder", "gives a remainder of"] {
            let len = p.split(' ').count();
            for i in (1..t.len()).filter(|&i| d[i] == 0 && is(t, i, p)) {
                let rest = &t[i + len..];
                if let [N(r), W(when), W(div), W(by), N(k)] = rest
                    && matches!(when.as_str(), "when" | "after" | "if")
                    && div == "divided"
                    && by == "by"
                    && k.d == 1
                    && r.d == 1
                    && (1..=1000).contains(&k.n)
                    && (0..k.n).contains(&r.n)
                {
                    return Some(Claim::Rest(self.number(&t[..i], s)?, k.n, r.n));
                }
            }
        }
        let verb = (1..t.len()).rev().find(|&i| d[i] == 0 && matches!(w(t.get(i)), "is" | "are" | "be"))?;
        if t[verb..].iter().any(|x| matches!(w(Some(x)), "or" | "and"))
            && let Some(c) = self.shared(t, &d, verb, s)
        {
            return Some(c);
        }
        let mut rest = &t[verb + 1..];
        let mut denied = false;
        loop {
            match w(rest.first()) {
                // "Not always even" is a claim about some number.
                "not" if matches!(w(rest.get(1)), "always" | "necessarily" | "both" | "all") => return None,
                "not" | "never" => denied = !denied,
                "always" | "also" | "both" | "all" | "itself" | "necessarily" | "still" | "again" | "definitely" => {}
                _ => break,
            }
            rest = &rest[1..];
        }
        if denied && rest.iter().any(|x| matches!(w(Some(x)), "and" | "or")) {
            return None;
        }
        let subjects = self.subjects(&t[..verb], s)?;
        let mut out: Option<Claim> = None;
        for n in &subjects {
            let mut c = self.predicate(n, rest, s)?;
            if denied {
                c = not(c);
            }
            out = Some(out.map_or(c.clone(), |o| both(o, c)));
        }
        out
    }

    /// "a and b", or one number that has "and" inside it.
    fn subjects(&self, t: &[Tok], s: &mut State) -> Option<Vec<Num>> {
        if let Some(n) = self.attempt(s, |s| self.number(t, s)) {
            return Some(vec![n]);
        }
        let t = if w(t.first()) == "both" { &t[1..] } else { t };
        let d = depths(t)?;
        for i in (1..t.len()).filter(|&i| d[i] == 0 && matches!(w(t.get(i)), "and" | ",")) {
            let j = i + 1 + usize::from(w(t.get(i)) == "," && w(t.get(i + 1)) == "and");
            if let Some(out) = self.attempt(s, |s| {
                let mut out = vec![self.number(&t[..i], s)?];
                out.extend(self.subjects(t.get(j..)?, s)?);
                Some(out)
            }) {
                return Some(out);
            }
        }
        None
    }

    fn predicate(&self, n: &Num, t: &[Tok], s: &mut State) -> Option<Claim> {
        let words: Vec<&str> = t.iter().map(|x| w(Some(x))).collect();
        if let [N(r)] | [S("-"), N(r)] = t {
            let r = if t.len() == 2 { r.neg() } else { *r };
            return Some(Claim::Rel(Rel::Eq, n.clone(), Num::Is(r)));
        }
        match words[..] {
            [one] => return described(one, n),
            ["a" | "an", adj, noun] if NOUNS.contains(&noun) => {
                if noun.starts_with("int") {
                    s.set(noun)?;
                }
                return described(adj, n);
            }
            [adj, noun] if NOUNS.contains(&noun) => return described(adj, n),
            _ => {}
        }
        for (p, turned) in [("divisible by", false), ("evenly divisible by", false), ("a multiple of", false), ("multiples of", false), ("an integer multiple of", false), ("a factor of", true), ("a divisor of", true), ("factors of", true), ("divisors of", true)] {
            if is(t, 0, p) {
                let k = self.number(&t[p.split(' ').count()..], s)?;
                return Some(if turned { divides(n.clone(), k) } else { divides(k, n.clone()) });
            }
        }
        None
    }

    fn number(&self, t: &[Tok], s: &mut State) -> Option<Num> {
        self.left.set(self.left.get().checked_sub(1)?);
        self.attempt(s, |s| {
            let mut i = 0;
            let n = self.sum(t, &mut i, s)?;
            (i == t.len()).then_some(n)
        })
    }

    fn sum(&self, t: &[Tok], i: &mut usize, s: &mut State) -> Option<Num> {
        let mut n = self.product(t, i, s)?;
        loop {
            let less = match w(t.get(*i)) {
                "+" | "plus" => false,
                "-" | "minus" => true,
                _ => return Some(n),
            };
            *i += 1;
            let b = Box::new(self.product(t, i, s)?);
            n = if less { Num::Sub(Box::new(n), b) } else { Num::Add(Box::new(n), b) };
        }
    }

    fn product(&self, t: &[Tok], i: &mut usize, s: &mut State) -> Option<Num> {
        let mut n = self.signed(t, i, s)?;
        loop {
            let next = w(t.get(*i));
            let by = match next {
                "*" | "times" => false,
                "/" | "over" => true,
                "multiplied" | "divided" if w(t.get(*i + 1)) == "by" => {
                    *i += 1;
                    next == "divided"
                }
                // 2ab, 2(a+b), (a+b)(a-b)
                "(" => {
                    *i -= 1;
                    false
                }
                x if x.len() == 1 && x.starts_with(|c: char| c.is_ascii_lowercase()) && *i > 0 && !(x == "a" && class(t, *i + 1).is_some()) => {
                    *i -= 1;
                    false
                }
                _ => return Some(n),
            };
            *i += 1;
            let b = Box::new(self.signed(t, i, s)?);
            n = if by { Num::Div(Box::new(n), b) } else { Num::Mul(Box::new(n), b) };
        }
    }

    fn signed(&self, t: &[Tok], i: &mut usize, s: &mut State) -> Option<Num> {
        if matches!(w(t.get(*i)), "-" | "minus") {
            *i += 1;
            let n = self.signed(t, i, s)?;
            return Some(if let Num::Is(r) = n { Num::Is(r.neg()) } else { Num::Neg(Box::new(n)) });
        }
        let mut n = self.part(t, i, s)?;
        loop {
            let power = match w(t.get(*i)) {
                "squared" => 2,
                "cubed" => 3,
                "^" => {
                    *i += 1;
                    let open = t.get(*i) == Some(&S("("));
                    *i += usize::from(open);
                    let Some(N(r)) = t.get(*i) else { return None };
                    *i += usize::from(open);
                    if open && t.get(*i) != Some(&S(")")) || r.d != 1 || !(0..=8).contains(&r.n) {
                        return None;
                    }
                    r.n as u32
                }
                _ => return Some(n),
            };
            *i += 1;
            n = Num::Pow(Box::new(n), power);
        }
    }

    fn part(&self, t: &[Tok], i: &mut usize, s: &mut State) -> Option<Num> {
        match t.get(*i)? {
            N(r) => {
                *i += 1;
                return Some(Num::Is(*r));
            }
            S("(") => {
                *i += 1;
                let n = self.sum(t, i, s)?;
                (t.get(*i) == Some(&S(")"))).then(|| *i += 1)?;
                return Some(n);
            }
            _ => {}
        }
        if w(t.get(*i)) == "the" {
            *i += 1;
        }
        let word = w(t.get(*i));
        if word == "it" && s.names.len() == 1 && s.fresh == 0 {
            *i += 1;
            return Some(Num::Var(0));
        }
        for (k, name) in ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"].iter().enumerate() {
            if word == *name && class(t, *i + 1).is_none() && w(t.get(*i + 1)) != "consecutive" && w(t.get(*i + 1)) != "multiples" {
                *i += 1;
                return Some(Num::Is(Ratio::whole(k as i128)));
            }
        }
        if matches!(word, "sum" | "product" | "difference") && matches!(w(t.get(*i + 1)), "of" | "between") {
            *i += 2;
            let all = self.list(t, i, s)?;
            if all.len() < 2 || word == "difference" && all.len() != 2 {
                return None;
            }
            return all.into_iter().reduce(|a, b| {
                let (a, b) = (Box::new(a), Box::new(b));
                match word {
                    "sum" => Num::Add(a, b),
                    "product" => Num::Mul(a, b),
                    _ => Num::Sub(a, b),
                }
            });
        }
        for (name, power) in [("square", 2), ("cube", 3)] {
            if word == name && w(t.get(*i + 1)) == "of" {
                *i += 2;
                return Some(Num::Pow(Box::new(self.signed(t, i, s)?), power));
            }
        }
        if matches!(word, "twice" | "double") {
            *i += 1;
            return Some(Num::Mul(Box::new(Num::Is(Ratio::whole(2))), Box::new(self.signed(t, i, s)?)));
        }
        // "an even number", "any multiple of 4", "even numbers"
        if let Some((mut all, end)) = self.attempt(s, |s| self.numbers(t, *i, s))
            && all.len() == 1
        {
            *i = end;
            return all.pop();
        }
        if word.len() == 1 && word.starts_with(|c: char| c.is_ascii_lowercase()) {
            let n = Num::Var(s.letter(word));
            *i += 1;
            return Some(n);
        }
        None
    }

    /// "two odd numbers", "a and b", "an even number and an odd number"
    fn list(&self, t: &[Tok], i: &mut usize, s: &mut State) -> Option<Vec<Num>> {
        if let Some((all, end)) = self.attempt(s, |s| self.numbers(t, *i, s).filter(|(all, _)| all.len() > 1)) {
            *i = end;
            return Some(all);
        }
        let mut out = vec![self.product(t, i, s)?];
        while matches!(w(t.get(*i)), "and" | ",") {
            let mut j = *i + 1 + usize::from(w(t.get(*i)) == "," && w(t.get(*i + 1)) == "and");
            let Some(n) = self.attempt(s, |s| self.product(t, &mut j, s)) else { break };
            out.push(n);
            *i = j;
        }
        Some(out)
    }

    /// Numbers that are described: how many, and of what kind.
    fn numbers(&self, t: &[Tok], mut i: usize, s: &mut State) -> Option<(Vec<Num>, usize)> {
        let mut many = 1;
        let mut marked = false;
        while let word = w(t.get(i))
            && (ALL.contains(&word) || matches!(word, "a" | "an" | "the" | "two" | "three" | "four" | "distinct" | "different"))
        {
            match word {
                "two" => many = 2,
                "three" => many = 3,
                "four" => many = 4,
                "distinct" | "different" => return None,
                _ => {}
            }
            marked = true;
            i += 1;
        }
        let mut words = vec![];
        let mut row = false;
        if w(t.get(i)) == "consecutive" {
            row = true;
            i += 1;
        }
        let mut by = None;
        if let Some((found, end)) = class(t, i) {
            words = found;
            i = end;
        } else if !(matches!(w(t.get(i)), "multiple" | "multiples") && w(t.get(i + 1)) == "of") {
            return None;
        }
        if w(t.get(i)) == "consecutive" {
            return None;
        }
        if matches!(w(t.get(i)), "multiple" | "multiples") || w(t.get(i)) == "divisible" && w(t.get(i + 1)) == "by" {
            let Some(N(k)) = t.get(i + 2) else { return None };
            (k.d == 1 && k.n > 0).then(|| by = Some(k.n))?;
            i += 3;
        }
        // "real" alone is not a number, and "positive" says too little.
        let noun = words.last().is_some_and(|x| NOUNS.contains(&x.as_str()));
        if !noun && by.is_none() && !(marked && many > 1) {
            return None;
        }
        // "every even number n"
        let named = (many == 1 && !row).then(|| t.get(i)).flatten().and_then(|x| if let W(x) = x && x.len() == 1 { Some(x.clone()) } else { None });
        if named.is_some() {
            i += 1;
        }
        for word in &words {
            s.set(word)?;
        }
        if row && s.domain.is_none() {
            s.domain = Some(Domain::Integers);
        }
        let mut out = vec![];
        let step = if words.iter().any(|x| x == "even" || x == "odd") { 2 } else { 1 };
        for k in 0..many {
            if row && k > 0 {
                let Some(Num::Var(first)) = out.first().cloned() else { return None };
                out.push(Num::Add(Box::new(Num::Var(first)), Box::new(Num::Is(Ratio::whole(i128::from(step * k))))));
                continue;
            }
            let name = named.clone().or_else(|| {
                let pool: &[&str] = if by.is_some() || step == 2 || s.domain.is_some_and(|d| d != Domain::Reals) { &["m", "n", "k", "j", "l", "r"] } else { &["x", "y", "z", "u", "v", "w"] };
                pool.iter().find(|p| !s.names.iter().any(|n| n == *p) && !self.letters.contains(&p.chars().next().unwrap_or('_'))).map(|p| (*p).to_owned())
            })?;
            let v = Num::Var(s.letter(&name));
            s.fresh += 1;
            for word in &words {
                s.given.extend(described(word, &v));
            }
            if let Some(k) = by {
                s.given.push(Claim::Rest(v.clone(), k, 0));
            }
            out.push(v);
        }
        if row && many == 1 {
            return None;
        }
        Some((out, i))
    }
}

fn divides(a: Num, b: Num) -> Claim {
    match a {
        Num::Is(k) if k.d == 1 && (1..=1000).contains(&k.n) => Claim::Rest(b, k.n, 0),
        a => Claim::Divides(a, b),
    }
}
