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
            '|' if c.iter().any(|c| "&~¬→∧↔".contains(*c)) || text.contains("->") || text.contains("=>") => (S("or"), 1),
            '|' if c.iter().filter(|c| **c == '|').count() == 1 => (S("divides"), 1),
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
            ':' => (S(":"), 1),
            ',' | ';' => (S(","), 1),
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
    /// the last "then" first, "equivalent" before "if", "are false" as
    /// "are both false".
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
        "is this|that|it true|correct|right|valid", "is this|that|it always true|correct", "true or false", "right|correct|true|yes|no|agree", "is that so", "is this|that a tautology", "tautology|valid", "prove it", "can you prove it|this|that", "is|does not it|that|this", "are|do not they",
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
    for (text, asked) in wordings(&twice(raw)) {
        let mut out: Vec<Problem> = vec![];
        for way in 0..16 {
            if let Some(p) = claim(&text, way, asked)
                && !out.contains(&p)
            {
                out.push(p);
            }
        }
        if !out.is_empty() {
            return out;
        }
    }
    vec![]
}

/// "Is 2x+1>=0 the same as x>=-1/2?" joins two statements. "Is 2x the same as x+x?" joins two numbers.
fn twice(raw: &str) -> String {
    let low = raw.to_lowercase();
    for join in [" is the same as ", " the same as ", " is equivalent to ", " equivalent to ", " exactly when ", " just when ", " means the same as "] {
        if low.len() == raw.len() && let Some(i) = low.find(join) {
            let (a, b) = (&raw[..i], &raw[i + join.len()..]);
            if [a, b].iter().all(|t| t.contains(['<', '>', '=', '≤', '≥'])) {
                let at = ["is it true that ", "check that ", "check ", "is "].iter().find(|s| low.starts_with(**s)).map_or(0, |s| s.len());
                return format!("({}) iff ({})", &a[at..], b.trim_end_matches(['?', '.', ' ']));
            }
        }
    }
    raw.to_owned()
}

/// The message, then without "Check it, please.", then without "I think so."
fn wordings(raw: &str) -> Vec<(String, bool)> {
    const ASKS: &[&str] = &[
        "check", "verify", "prove", "disprove", "confirm", "or", "please", "it", "that", "this", "for", "me", "can", "could", "you", "just", "want", "to", "be", "sure", "quick", "quickly", "true", "false", "is", "right", "correct", "the", "all", "cases",
        "truth", "values", "every", "case", "possible", "proof", "give", "show", "a", "i", "need", "help", "with", "thanks", "thank", "yes", "no", "explain", "why", "not", "if", "whether", "so", "and", "tell", "would", "like", "know", "question", "homework", "one", "hi", "hello", "hey", "double", "carefully", "holds", "always", "here", "is", "my", "claim", "statement", "logic", "algebra",
    ];
    let c: Vec<char> = raw.replace(['’', '‘'], "'").chars().collect();
    // 'if p then q' in single quotes is kept together.
    let (mut text, mut open) = (String::new(), false);
    for (i, &x) in c.iter().enumerate() {
        let before = i.checked_sub(1).map_or(' ', |i| c[i]);
        let after = c.get(i + 1).copied().unwrap_or(' ');
        text.push(match x {
            '\'' if !open && !before.is_alphanumeric() && (after.is_alphanumeric() || after == '(') => {
                open = true;
                '“'
            }
            '\'' if open && !after.is_alphanumeric() => {
                open = false;
                '”'
            }
            x => x,
        });
    }
    if open {
        text = raw.to_owned();
    }
    let mut parts: Vec<String> = vec![String::new()];
    let c: Vec<char> = text.chars().collect();
    for (i, &x) in c.iter().enumerate() {
        parts.last_mut().expect("one").push(x);
        if matches!(x, '.' | '?' | '!') && c.get(i + 1).is_none_or(|c| c.is_whitespace()) {
            parts.push(String::new());
        }
    }
    parts.retain(|p| p.chars().any(char::is_alphanumeric));
    let words = |p: &str| p.to_lowercase().split(|c: char| !c.is_alphanumeric() && c != '\'').filter(|w| !w.is_empty()).map(str::to_owned).collect::<Vec<_>>();
    let mut out = vec![(text.clone(), false)];
    let claims: Vec<&String> = parts.iter().filter(|p| !words(p).iter().all(|w| ASKS.contains(&w.as_str()))).collect();
    let join = |p: &[&String]| p.iter().map(|p| p.trim()).collect::<Vec<_>>().join(" ");
    if !claims.is_empty() && claims.len() < parts.len() {
        out.push((join(&claims), true));
    }
    // What someone thinks is dropped only beside a question.
    let plain: Vec<&String> = claims.iter().copied().filter(|p| !matches!(words(p).first().map_or("", String::as_str), "i" | "i'm" | "my" | "we" | "it" | "not")).collect();
    if plain.len() == 1 && plain.len() < claims.len() && plain[0].trim_end().ends_with('?') {
        out.push((join(&plain), true));
    }
    out
}

fn claim(raw: &str, grouping: u8, asked_apart: bool) -> Option<Problem> {
    let mut t = tail(lex(raw)?);
    // "If a divides b, prove that ..."
    while let Some(i) = (1..t.len()).find(|&i| matches!(w(t.get(i)), "prove" | "show" | "verify") && matches!(w(t.get(i - 1)), "," | "then")) {
        t.drain(i..i + 1 + usize::from(w(t.get(i + 1)) == "that"));
    }
    if t.len() > 70 || t.len() < 3 {
        return None;
    }
    if t.windows(4).any(|x| matches!(w(Some(&x[0])), "f" | "g" | "h") && x[1] == S("(") && x[3] == S(")") && !matches!(x[2], S(_))) {
        return None; // A function, not a product.
    }
    let t = actions(aside(&t));
    let (mut ways, asked) = request(&t);
    let asked = asked || asked_apart;
    let (mut exists, mut never) = (false, false);
    for way in &mut ways {
        if w(way.first()) == "no" && class(way, 1).is_some() || is(way, 0, "is|are no") && class(way, 2).is_some() {
            let at = usize::from(w(way.first()) != "no");
            way[at] = W("every".into());
            never = true;
        }
        if matches!(w(way.first()), "can" | "could") && way.len() > 3 {
            way.remove(0);
            exists = true;
        } else if is(way, 0, "is it possible that|for") {
            way.drain(..5);
            if let Some(i) = way.iter().position(|x| w(Some(x)) == "to") {
                way.remove(i);
            }
            exists = true;
        } else if way.len() > 5 && is(way, way.len() - 2, "ever true") && w(way.first()) == "is" {
            way.truncate(way.len() - 2);
            way.remove(0);
            exists = true;
        }
    }
    let opens = matches!(w(t.first()), "if" | "is" | "are" | "does" | "do" | "for" | "let" | "suppose" | "given" | "must" | "assuming" | "assume") || t.iter().any(|x| matches!(w(Some(x)), "implies" | "iff"));
    let opens = opens
        || exists
        || never
        || matches!(w(t.first()), "every" | "all" | "any")
        || ["the sum|product|square|cube|difference of", "twice any|every"].iter().any(|p| is(&t, 0, p))
        || (1..t.len()).any(|i| is(&t, i, "for all|every|any"));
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
                && let Some(mut p) = r.finish(goal, s)
            {
                if never {
                    if exists || p.goal.any(&|c| matches!(c, Claim::If(..) | Claim::Iff(..))) {
                        return None;
                    }
                    p.goal = not(p.goal);
                }
                if exists {
                    if p.goal.any(&|c| matches!(c, Claim::If(..) | Claim::Iff(..))) {
                        return None;
                    }
                    p.goal = not(p.goal);
                    p.exists = true;
                }
                return Some(p);
            }
        }
    }
    None
}

/// "..., in classical logic" and "..., no matter what p is" add nothing.
fn tail(mut t: Vec<Tok>) -> Vec<Tok> {
    for p in [
        "in classical|propositional|boolean logic", "no matter what", "whatever", "regardless of", "for every|all|any|each possible", "for every|all|any|each truth", "for every|all|any|each true", "for every|all|any|each choice|value|values|case|assignment|combination", "in all|every case|cases|situation|situations",
        "by truth table", "using a truth table", "under all truth",
    ] {
        let Some(at) = (1..t.len()).find(|&i| is(&t, i, p)) else { continue };
        let known = |x: &Tok| matches!(x, W(w) if w.len() == 1 || ["in", "classical", "propositional", "boolean", "logic", "no", "matter", "what", "whatever", "regardless", "of", "for", "every", "all", "any", "each", "possible", "truth", "true", "false", "choice", "choices", "value", "values", "case", "cases", "assignment", "assignments", "combination", "combinations", "is", "are", "the", "and", "or", "by", "table", "using", "under", "situation", "situations", "to"].contains(&w.as_str())) || matches!(x, S("/" | "and" | "or" | ","));
        if t[at..].iter().all(known) {
            t.truncate(at);
        }
    }
    let mut out: Vec<Tok> = vec![];
    let mut i = 0;
    while i < t.len() {
        // "From p and q, can we conclude r?"
        let len = ["can|could|may|do we|i|you|one conclude|infer|deduce|say|derive that", "can|could|may|do we|i|you|one conclude|infer|deduce|say|derive", "does that|this|it mean|imply that", "does that|this|it mean|imply"].iter().find(|p| i > 0 && is(&t, i, p)).map(|p| p.split(' ').count());
        if let Some(len) = len {
            // "p implies q. p is true. Does that mean q is true?"
            if matches!(w(out.last()), "." | "!") {
                let said: Vec<Vec<Tok>> = out.split(|x| matches!(w(Some(x)), "." | "!")).filter(|s| !s.is_empty()).map(<[Tok]>::to_vec).collect();
                out = vec![W("if".into())];
                for (i, s) in said.into_iter().enumerate() {
                    if i > 0 {
                        out.push(W("and".into()));
                    }
                    let skip = usize::from(matches!(w(s.first()), "suppose" | "assume" | "say" | "given" | "and"));
                    out.push(S("("));
                    out.extend_from_slice(&s[skip..]);
                    out.push(S(")"));
                }
            }
            out.extend([S(","), W("then".into())]);
            i += len;
        } else if matches!(w(t.get(i)), "together" | "jointly") && matches!(w(t.get(i + 1)), "imply" | "implies") {
            i += 1;
        } else {
            out.push(if i == 0 && w(t.first()) == "from" { W("if".into()) } else { t[i].clone() });
            i += 1;
        }
    }
    out
}

/// "Quick question:" says nothing about the claim.
fn aside(t: &[Tok]) -> &[Tok] {
    const IDLE: &[&str] = &[
        "hey", "hi", "can", "could", "you", "please", "check", "something", "this", "for", "me", "quick", "question", "one", "prove", "the", "law", "theorem", "claim", "statement", "following", "is", "it", "true", "false", "or", "here", "a",
        "another", "next", "my", "homework", "says", "verify", "show", "identity", "contrapositive", "distributive", "commutative", "associative", "statements", "i", "wonder", "wondering", "was", "help", "with", "consider", "now", "ok", "and", "need", "proof", "of", "logic", "math", "algebra",
        "multiplication", "addition", "that", "property",
    ];
    match t.iter().position(|x| *x == S(":")) {
        Some(i) if t[..i].iter().all(|x| IDLE.contains(&w(Some(x)))) && t.len() > i + 2 => &t[i + 1..],
        _ => t,
    }
}

/// "If you add two odd numbers, is the result even?" and "squaring an odd
/// number gives an odd number" are about a sum and a square.
fn actions(t: &[Tok]) -> Vec<Tok> {
    let words = |p: &str| p.split(' ').map(|x| W(x.into())).collect::<Vec<_>>();
    let noun = |x: &str| match x {
        "add" | "adding" => Some("the sum of"),
        "subtract" | "subtracting" => Some("minus"),
        "multiply" | "multiplying" => Some("the product of"),
        "square" | "squaring" => Some("the square of"),
        "cube" | "cubing" => Some("the cube of"),
        "double" | "doubling" => Some("twice"),
        _ => None,
    };
    let joined = |t: &[Tok], name: &str| -> Vec<Tok> { t.iter().map(|x| if matches!(w(Some(x)), "by" | "to" | "with") && name != "twice" { W("and".into()) } else { x.clone() }).filter(|x| w(Some(x)) != "together").collect() };
    let mut t: Vec<Tok> = t.iter().map(|x| if *x == S(":") { S(",") } else { x.clone() }).collect();
    for i in 0..t.len() {
        if matches!(w(t.get(i)), "if" | "when" | "whenever")
            && matches!(w(t.get(i + 1)), "you" | "i" | "we" | "someone")
            && let Some(name) = noun(w(t.get(i + 2)))
            && let Some(end) = (i + 3..t.len()).find(|&j| matches!(w(t.get(j)), "," | "then" | "is" | "do" | "does" | "will" | "you"))
        {
            let part = &t[i + 3..end];
            let np = if name == "minus" {
                // "Subtract a from b" is b - a.
                let Some(from) = part.iter().position(|x| w(Some(x)) == "from") else { return t };
                [vec![S("(")], part[from + 1..].to_vec(), vec![S("-")], part[..from].to_vec(), vec![S(")")]].concat()
            } else {
                [vec![S("(")], words(name), joined(part, name), vec![S(")")]].concat()
            };
            let mut rest = t[end..].to_vec();
            while matches!(w(rest.first()), "," | "then") {
                rest.remove(0);
            }
            let mut out = t[..i].to_vec();
            let mut used = false;
            let mut j = 0;
            while j < rest.len() {
                let len = ["the result|answer|sum|product|square|cube|total", "it", "do|will you|i|we always get", "you|i|we will always get", "you|i|we always get", "do|will you|i|we get", "you|i|we will get", "you|i|we get"]
                    .iter()
                    .find(|p| !used && is(&rest, j, p))
                    .map(|p| (p.split(' ').count(), p.ends_with("get")));
                if let Some((len, get)) = len {
                    out.extend(np.clone());
                    if get {
                        out.push(W("is".into()));
                    }
                    used = true;
                    j += len;
                } else {
                    out.push(rest[j].clone());
                    j += 1;
                }
            }
            if used {
                return gives(out);
            }
        }
    }
    if let Some(i) = (0..t.len()).find(|&i| w(t.get(i)).ends_with("ing") && noun(w(t.get(i))).is_some_and(|n| n != "minus"))
        && let Some(end) = (i + 1..t.len()).find(|&j| matches!(w(t.get(j)), "always" | "is" | "gives" | "give" | "makes" | "make" | "produces" | "produce" | "results" | "result" | "yields" | "yield"))
    {
        let name = noun(w(t.get(i))).unwrap_or_default();
        let np = [vec![S("(")], words(name), joined(&t[i + 1..end], name), vec![S(")")]].concat();
        t.splice(i..end, np);
    }
    gives(t)
}

fn gives(t: Vec<Tok>) -> Vec<Tok> {
    let mut out: Vec<Tok> = vec![];
    for x in t {
        match w(Some(&x)) {
            "gives" | "give" | "makes" | "make" | "produces" | "produce" | "yields" | "yield" => {
                let last = (w(out.last()) == "always").then(|| out.pop()).flatten();
                out.push(W("is".into()));
                out.extend(last);
            }
            "in" if matches!(w(out.last()), "results" | "result") => {
                out.pop();
                out.push(W("is".into()));
            }
            "both" if w(out.last()) == "by" => {}
            _ => out.push(x),
        }
    }
    out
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
                let edge = |x: Option<&Tok>| sign(x) || matches!(w(x), "is" | "does" | "then" | "that" | "if" | "and" | "or" | "of" | "by" | "must" | "divides" | "divide" | "are") || x.is_none() || matches!(x, Some(S("(" | ")" | "," | "and" | ".")));
                if word.chars().all(|c| letters.contains(&c)) || (sign(left) || sign(right) || !word.contains(['a', 'e', 'i', 'o', 'u', 'y'])) && word.len() < 4 && edge(left) && edge(right) {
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
pub(super) fn zero(r: Rel, n: Num) -> Claim {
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
                .then_some(Problem { names: s.names, domain: Domain::Logic, given: vec![], goal, exists: false });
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
        Some(Problem { names: s.names, domain, given, goal, exists: false })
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
        let (whole, first) = (a, a.first());
        self.attempt(s, |s| {
            let fresh = s.fresh;
            let a = self.claim(a, s)?;
            if s.fresh != fresh {
                // "If a number is ..., is it ...?" is about that number.
                let named = matches!(w(first), "a" | "an" | "any") && class(whole, 1).is_some_and(|(_, end)| matches!(w(whole.get(end)), "is" | "divides"));
                let back = b.iter().any(|x| w(Some(x)) == "it") || ["the number", "that number", "the integer", "that integer"].iter().any(|p| (0..b.len()).any(|i| is(b, i, p)));
                (named && back && s.fresh == 1 && s.names.len() == 1).then_some(())?;
                let b = self.claim(b, s)?;
                return (s.fresh == 1 && s.names.len() == 1).then_some((a, b));
            }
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
        // Sentences are the loosest: the last one follows from the others.
        if let Some(&i) = top(&["."]).last() {
            let asks = matches!(w(t.get(i + 1)), "does" | "do" | "is" | "are" | "must" | "then" | "so" | "therefore" | "hence" | "thus");
            let supposes = matches!(first, "suppose" | "assume" | "given" | "let" | "assuming");
            let goal = &t[i + 1 + usize::from(matches!(w(t.get(i + 1)), "so" | "therefore" | "hence" | "thus"))..];
            let mut all: Option<Claim> = None;
            for part in t[..i].split(|x| *x == S(".")) {
                let c = self.claim(part, s)?;
                all = Some(all.map_or(c.clone(), |a| both(a, c)));
            }
            return if asks || supposes { Some(implies(all?, self.claim(goal, s)?)) } else { None };
        }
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

        // "p and q is false" is about both together, unless each has its own.
        if self.logic && matches!(w(t.last()), "true" | "false") && t.len() > 3 {
            let truth = w(t.last()) == "true";
            let mut end = t.len() - 1;
            let mut each = false;
            while matches!(w(t.get(end - 1)), "is" | "are" | "both" | "also" | "be") && end > 1 {
                end -= 1;
                each |= w(t.get(end)) == "both";
            }
            let plural = w(t.get(end)) == "are";
            let head = &t[..end];
            if head.iter().all(|x| matches!(x, W(x) if x.len() == 1) || matches!(w(Some(x)), "and" | "or" | "not" | "(" | ")" | "both" | "either")) && head.len() > 1 {
                if truth {
                    return self.claim(head, s);
                }
                if each || plural && self.way & 8 != 0 {
                    for i in (1..head.len()).filter(|&i| d[i] == 0 && matches!(w(t.get(i)), "and" | "or")) {
                        if let Some((a, b)) = self.two(&head[..i], &head[i + 1..], s) {
                            let (a, b) = (not(a), not(b));
                            return Some(if w(t.get(i)) == "and" { both(a, b) } else { Claim::Or(Box::new(a), Box::new(b)) });
                        }
                    }
                }
                return self.denied(head, s);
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
        let breaks = |i: usize| w(t.get(i - 1)) == "," || matches!(w(t.get(i - 1)), "true" | "false" | "holds" | "hold") || w(t.get(i)) == ".";
        for i in top(&["and", "but", "."]) {
            if (breaks(i) || self.way & 1 != 0) && let Some((a, b)) = self.two(&t[..i], &t[i + 1..], s) {
                return Some(both(a, b));
            }
        }
        for i in top(&["xor"]) {
            if let Some((a, b)) = self.two(&t[..i], &t[i + 1..], s) {
                return Some(not(same(a, b)));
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
        for p in ["if and only if", "iff", "exactly when", "just when", "is|are logically equivalent to", "is|are equivalent to", "logically equivalent to", "equivalent to", "means that", "mean that", "means", "mean", "means the same as", "means =", "mean =", "mean the same as", "mean the same thing as", "means the same thing as", "is logically =", "logically =", "="] {
            // p = q may be about statements. a = b is about numbers.
            if p.starts_with("mean") && !p.ends_with("as") && !p.ends_with('=') && !self.logic {
                continue;
            }
            if p.ends_with('=') && !(self.logic && self.letters.iter().all(|c| ('p'..='t').contains(c))) {
                continue;
            }
            let len = p.split(' ').count();
            for i in (1..t.len()).filter(|&i| d[i] == 0 && is(t, i, p)) {
                if let Some((a, b)) = self.two(&t[..i], &t[i + len..], s) {
                    return Some(same(a, b));
                }
            }
        }
        for p in ["have the same truth value", "have the same truth values", "are|is logically equivalent", "are|is equivalent", "are|is =", "logically equivalent", "equivalent", "="] {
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
                let mut rest = [&t[..from], &t[i + 1..]].concat();
                if let Some((a, b)) = self.attempt(s, |s| {
                    let a = self.atom(&t[..i], s)?;
                    let fresh = s.fresh;
                    if fresh == 1 && s.names.len() == 1 && class(t, 1).is_some_and(|(_, end)| end == verb) {
                        rest.splice(..verb, [W("it".into())]);
                    } else if fresh > 0 {
                        return None;
                    }
                    let b = self.atom(&rest, s)?;
                    (s.fresh == fresh).then_some((a, b))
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
        for p in ["always have the same parity", "have the same parity"] {
            let len = p.split(' ').count();
            if t.len() > len && is(t, t.len() - len, p)
                && let [a, b] = &self.subjects(&t[..t.len() - len], s)?[..]
            {
                return Some(Claim::Rest(Num::Sub(Box::new(a.clone()), Box::new(b.clone())), 2, 0));
            }
        }
        // "n^2 mod 4 is 1"
        for i in (1..t.len()).filter(|&i| d[i] == 0 && w(t.get(i)) == "mod") {
            if let [N(k), eq, N(r)] = &t[i + 1..]
                && matches!(w(Some(eq)), "=" | "is")
                && k.d == 1
                && r.d == 1
                && (1..=1000).contains(&k.n)
            {
                return if (0..k.n).contains(&r.n) { Some(Claim::Rest(self.number(&t[..i], s)?, k.n, r.n)) } else { None };
            }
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
        let verb = (1..t.len()).rev().find(|&i| d[i] == 0 && matches!(w(t.get(i)), "is" | "are" | "be"));
        // "is a even or b even"
        if verb.is_none() && matches!(w(t.last()), "even" | "odd" | "positive" | "negative" | "zero") && t.len() > 1 {
            let n = self.number(&t[..t.len() - 1], s)?;
            return described(w(t.last()), &n);
        }
        let verb = verb?;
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
        // "either n or n + 1 is even"
        if let Some(i) = (1..verb).find(|&i| d[i] == 0 && w(t.get(i)) == "or") {
            if denied {
                return None;
            }
            let fresh = s.fresh;
            let (a, b) = (self.atom(&[&t[..i], &t[verb..]].concat(), s)?, self.atom(&t[i + 1..], s)?);
            return (s.fresh == fresh).then(|| Claim::Or(Box::new(a), Box::new(b)));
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
        for p in ["strictly between", "between"] {
            let len = p.split(' ').count();
            if is(t, 0, p) {
                for i in (len + 1..t.len()).filter(|&i| w(t.get(i)) == "and") {
                    if let Some((a, b)) = self.attempt(s, |s| Some((self.number(&t[len..i], s)?, self.number(&t[i + 1..], s)?))) {
                        return Some(both(Claim::Rel(Rel::Lt, a, n.clone()), Claim::Rel(Rel::Lt, n.clone(), b)));
                    }
                }
                return None;
            }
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
        // "it", "the number", "the original number"
        let back = match (word, w(t.get(*i + 1)), w(t.get(*i + 2))) {
            ("it", ..) => 1,
            ("its", "square" | "cube", _) => {
                if s.names.len() != 1 {
                    return None;
                }
                let power = if w(t.get(*i + 1)) == "square" { 2 } else { 3 };
                *i += 2;
                return Some(Num::Pow(Box::new(Num::Var(0)), power));
            }
            ("itself", ..) => 1,
            ("number" | "integer", ..) if w(t.get(i.wrapping_sub(1))) == "the" => 1,
            ("original" | "same" | "first", "number" | "integer", _) | ("that", "number" | "integer", _) => 2,
            _ => 0,
        };
        if back > 0 {
            if s.names.len() != 1 || s.fresh > 1 {
                return None;
            }
            *i += back;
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
        // "I" is a person.
        if word.len() == 1 && word.starts_with(|c: char| c.is_ascii_lowercase()) && word != "i" {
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
        let mut every = false;
        while let word = w(t.get(i))
            && (ALL.contains(&word) || matches!(word, "a" | "an" | "the" | "two" | "three" | "four" | "distinct" | "different"))
        {
            match word {
                "two" => many = 2,
                "three" => many = 3,
                "four" => many = 4,
                "distinct" | "different" => return None,
                "every" | "all" | "each" => every = true,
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
            // "an integer n" can be spoken of again.
            s.fresh += usize::from(named.is_none() || every);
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
