//! "Prove that the sum of two even numbers is even" (ADR 0249).
//!
//! Rust reads a claim into the small language below, looks for a
//! counterexample, and otherwise writes the statement and a proof for Lean.
//! Nothing a person types ever reaches Lean: every character is written here.
mod lean;
mod read;
mod write;

use crate::{carry::Ratio, session::Kind, standalone::asks_why};
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) enum Num {
    Var(usize),
    Is(Ratio),
    Add(Box<Num>, Box<Num>),
    Sub(Box<Num>, Box<Num>),
    Mul(Box<Num>, Box<Num>),
    Div(Box<Num>, Box<Num>),
    Pow(Box<Num>, u32),
    Neg(Box<Num>),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Rel {
    Eq,
    Ne,
    Lt,
    Le,
    Gt,
    Ge,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) enum Claim {
    /// A statement named by a letter.
    Letter(usize),
    Rel(Rel, Num, Num),
    /// The remainder after dividing by the first number is the second.
    Rest(Num, i128, i128),
    Divides(Num, Num),
    Not(Box<Claim>),
    And(Box<Claim>, Box<Claim>),
    Or(Box<Claim>, Box<Claim>),
    If(Box<Claim>, Box<Claim>),
    Iff(Box<Claim>, Box<Claim>),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Domain {
    /// Letters stand for statements.
    Logic,
    Integers,
    /// Zero and up.
    Naturals,
    /// Any ordered field. The real numbers are one.
    Reals,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub(crate) struct Problem {
    /// Names as typed, or chosen for "two even numbers".
    pub(crate) names: Vec<String>,
    pub(crate) domain: Domain,
    pub(crate) given: Vec<Claim>,
    pub(crate) goal: Claim,
    /// "Can it be ...?" The goal then says that it never is.
    pub(crate) exists: bool,
}

impl Num {
    fn eval(&self, at: &[Ratio]) -> Option<Ratio> {
        Some(match self {
            Num::Var(i) => at[*i],
            Num::Is(r) => *r,
            Num::Add(a, b) => a.eval(at)?.add(b.eval(at)?)?,
            Num::Sub(a, b) => a.eval(at)?.add(b.eval(at)?.neg())?,
            Num::Mul(a, b) => a.eval(at)?.mul(b.eval(at)?)?,
            Num::Div(a, b) => a.eval(at)?.div(b.eval(at)?)?,
            Num::Pow(a, n) => {
                let a = a.eval(at)?;
                (0..*n).try_fold(Ratio::whole(1), |x, _| x.mul(a))?
            }
            Num::Neg(a) => a.eval(at)?.neg(),
        })
    }

    fn each(&self, f: &mut impl FnMut(&Num)) {
        f(self);
        match self {
            Num::Add(a, b) | Num::Sub(a, b) | Num::Mul(a, b) | Num::Div(a, b) => {
                a.each(f);
                b.each(f);
            }
            Num::Pow(a, _) | Num::Neg(a) => a.each(f),
            Num::Var(_) | Num::Is(_) => {}
        }
    }
}

impl Claim {
    fn eval(&self, at: &[Ratio]) -> Option<bool> {
        let whole = |r: Ratio| (r.d == 1).then_some(r.n);
        Some(match self {
            Claim::Letter(i) => at[*i].n == 1,
            Claim::Rel(rel, a, b) => {
                let d = a.eval(at)?.add(b.eval(at)?.neg())?.n;
                match rel {
                    Rel::Eq => d == 0,
                    Rel::Ne => d != 0,
                    Rel::Lt => d < 0,
                    Rel::Le => d <= 0,
                    Rel::Gt => d > 0,
                    Rel::Ge => d >= 0,
                }
            }
            Claim::Rest(a, by, rest) => whole(a.eval(at)?)?.rem_euclid(*by) == *rest,
            Claim::Divides(a, b) => {
                let (a, b) = (whole(a.eval(at)?)?, whole(b.eval(at)?)?);
                if a == 0 { b == 0 } else { b % a == 0 }
            }
            Claim::Not(a) => !a.eval(at)?,
            Claim::And(a, b) => a.eval(at)? & b.eval(at)?,
            Claim::Or(a, b) => a.eval(at)? | b.eval(at)?,
            Claim::If(a, b) => !a.eval(at)? || b.eval(at)?,
            Claim::Iff(a, b) => a.eval(at)? == b.eval(at)?,
        })
    }

    fn numbers(&self, f: &mut impl FnMut(&Num)) {
        match self {
            Claim::Letter(_) => {}
            Claim::Rel(_, a, b) | Claim::Divides(a, b) => {
                a.each(f);
                b.each(f);
            }
            Claim::Rest(a, ..) => a.each(f),
            Claim::Not(a) => a.numbers(f),
            Claim::And(a, b) | Claim::Or(a, b) | Claim::If(a, b) | Claim::Iff(a, b) => {
                a.numbers(f);
                b.numbers(f);
            }
        }
    }

    fn any(&self, f: &impl Fn(&Claim) -> bool) -> bool {
        f(self)
            || match self {
                Claim::Not(a) => a.any(f),
                Claim::And(a, b) | Claim::Or(a, b) | Claim::If(a, b) | Claim::Iff(a, b) => a.any(f) || b.any(f),
                _ => false,
            }
    }
}

impl Problem {
    /// The values tried, the plainest first.
    fn values(&self) -> Vec<Ratio> {
        let many = self.names.len();
        let signed = |most: i128| (0..=most).flat_map(|n| if n == 0 { vec![0] } else { vec![n, -n] });
        match self.domain {
            Domain::Logic => vec![Ratio::whole(1), Ratio::whole(0)],
            Domain::Integers => signed([60, 60, 12, 6, 3][many.min(4)]).map(Ratio::whole).collect(),
            Domain::Naturals => (0..=[120, 120, 25, 12, 6][many.min(4)]).map(Ratio::whole).collect(),
            Domain::Reals => {
                let (most, parts): (i128, &[i128]) = match many {
                    0 | 1 => (40, &[1, 2, 3, 4, 10]),
                    2 => (6, &[1, 2, 3]),
                    3 => (4, &[1, 2]),
                    _ => (2, &[1, 2]),
                };
                let mut seen = BTreeSet::new();
                parts
                    .iter()
                    .flat_map(|&d| signed(most).filter_map(move |n| Ratio::new(n, d)))
                    .filter(|r| seen.insert((r.n, r.d)))
                    .collect()
            }
        }
    }

    /// Where every condition holds and the claim does not. Also says whether
    /// the conditions ever held.
    fn against(&self) -> (Option<Vec<Ratio>>, bool) {
        let (values, many) = (self.values(), self.names.len());
        if many > 6 {
            return (None, true);
        }
        let (mut at, mut met) = (vec![0; many], false);
        loop {
            let here: Vec<Ratio> = at.iter().map(|&i| values[i]).collect();
            if self.given.iter().all(|c| c.eval(&here) == Some(true)) {
                let holds = self.goal.eval(&here);
                met |= holds.is_some();
                if holds == Some(false) {
                    return (Some(here), true);
                }
            }
            let Some(next) = (0..many).rev().find(|&i| at[i] + 1 < values.len()) else {
                return (None, met);
            };
            at[next] += 1;
            at[next + 1..].fill(0);
        }
    }

    fn over(&self) -> String {
        let kind = match self.domain {
            Domain::Logic => "statements",
            Domain::Integers => "integers",
            Domain::Naturals => "whole numbers from 0",
            Domain::Reals => "real numbers",
        };
        match &self.names[..] {
            [] => String::new(),
            [one] => format!("for all {kind} {one}, "),
            [rest @ .., last] => format!("for all {kind} {} and {last}, ", rest.join(", ")),
        }
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
enum Verdict {
    /// Lean accepted a proof.
    Proved,
    /// False here, and Lean agrees.
    Fails(Vec<Ratio>),
    Unknown,
    /// No counterexample, and no Lean to ask.
    Unchecked,
    /// Lean ran out of time.
    Late,
    /// Rust found a counterexample that Lean would not confirm.
    Disputed,
    /// Two readings with different answers.
    Unclear,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Proof {
    reading: String,
    verdict: Verdict,
    text: String,
    statement: String,
    exists: bool,
}

impl Proof {
    fn of(problem: &Problem) -> Self {
        let statement = write::statement(problem);
        let (against, met) = problem.against();
        let verdict = match against {
            Some(at) => match lean::accepts(&write::refutation(problem, &at)) {
                // Lean and Rust disagree, so neither is believed.
                Ok(false) => Verdict::Disputed,
                // Exact arithmetic settles it without Lean.
                _ => Verdict::Fails(at),
            },
            None => match lean::accepts(&write::proof(problem)) {
                Ok(true) => Verdict::Proved,
                Ok(false) => Verdict::Unknown,
                Err(lean::Silent::Absent) => Verdict::Unchecked,
                Err(lean::Silent::Late) => Verdict::Late,
            },
        };
        if problem.exists {
            return Self::possible(problem, verdict, statement);
        }
        let reading = problem.over() + &write::shown(problem);
        let read = format!("I read it as: {reading}.");
        let text = match &verdict {
            Verdict::Proved if problem.names.is_empty() => format!("Yes. {read} Lean checked it."),
            Verdict::Proved if !met => format!("Yes, but only because I found nothing that meets its conditions. {read} Lean checked the proof."),
            Verdict::Proved => format!("Yes, that's proved. {read} Lean checked the proof."),
            Verdict::Fails(at) => format!("No. {read} {}", problem.failing(at)),
            Verdict::Unknown => format!("I don't know. {read} I found no counterexample, and Lean couldn't finish a proof."),
            Verdict::Unchecked => format!("I can't say for sure. {read} I found no counterexample, but Lean isn't installed here to check a proof."),
            Verdict::Late => format!("I don't know yet. {read} I found no counterexample, but Lean ran out of time. Ask me again."),
            Verdict::Unclear => read,
            Verdict::Disputed => format!("I don't know. {read} I found values that seem to break it, but Lean didn't confirm them."),
        };
        Self { reading, verdict, text, statement, exists: false }
    }

    fn possible(problem: &Problem, verdict: Verdict, statement: String) -> Self {
        let mut shown = problem.clone();
        if let Claim::Not(goal) = &problem.goal {
            shown.goal = (**goal).clone();
        }
        let given: Vec<_> = shown.given.drain(..).collect();
        let goal = given.into_iter().rev().fold(shown.goal.clone(), |g, c| Claim::And(Box::new(c), Box::new(g)));
        shown.goal = goal;
        let over = problem.over().replacen("for all ", "are there ", 1);
        let reading = format!("{}with {}", over.trim_end_matches(", ").to_owned() + " ", write::shown(&shown));
        let text = match &verdict {
            Verdict::Proved => format!("No, never. I read it as: {reading}? Lean checked the proof that there are none."),
            Verdict::Fails(at) => format!("Yes. I read it as: {reading}? For example, {}.", problem.at(at)),
            _ => format!("I don't know. I read it as: {reading}? I found no example, and no proof that there is none."),
        };
        Self { reading, verdict, text, statement, exists: true }
    }

    fn kind(&self) -> Kind {
        match self.verdict {
            Verdict::Proved | Verdict::Fails(_) => Kind::Answer,
            _ => Kind::Clarify,
        }
    }

    fn why(&self) -> String {
        match &self.verdict {
            Verdict::Proved => format!("Lean is a program that checks proofs step by step. I wrote this statement for it, and it accepted a proof: {}", self.statement),
            Verdict::Fails(_) => format!("One example is enough to show that a claim about everything is false. {}", self.text),
            _ => "I tried small values and found none that break it. That isn't a proof.".into(),
        }
    }

    pub fn evidence_json(&self) -> String {
        let quoted = |t: &str| crate::session::Reply::new(Kind::Answer, t.to_owned()).quoted_text();
        let verdict = match self.verdict {
            Verdict::Proved => "proved",
            Verdict::Fails(_) => "fails",
            Verdict::Unknown => "unknown",
            Verdict::Unchecked => "unchecked",
            Verdict::Late => "late",
            Verdict::Unclear => "unclear",
            Verdict::Disputed => "disputed",
        };
        format!(
            r#"{{"verdict":"{verdict}","answer":{},"reading":{},"statement":{},"lean":{}}}"#,
            match self.verdict {
                Verdict::Proved => if self.exists { "false" } else { "true" },
                Verdict::Fails(_) => if self.exists { "true" } else { "false" },
                _ => "null",
            },
            quoted(&self.reading),
            quoted(&self.statement),
            lean::version().map_or("null".into(), |v| format!("\"{v}\"")),
        )
    }
}

impl Problem {
    fn at(&self, at: &[Ratio]) -> String {
        let text = |r: Ratio| r.text().split(" (").next().unwrap_or_default().to_owned();
        let parts: Vec<_> = self
            .names
            .iter()
            .zip(at)
            .map(|(n, r)| if self.domain == Domain::Logic { format!("{n} {}", if r.n == 1 { "true" } else { "false" }) } else { format!("{n} = {}", text(*r)) })
            .collect();
        match &parts[..] {
            [] => String::new(),
            [one] => one.clone(),
            [rest @ .., last] => format!("{} and {last}", rest.join(", ")),
        }
    }

    fn failing(&self, at: &[Ratio]) -> String {
        let text = |r: Ratio| r.text().split(" (").next().unwrap_or_default().to_owned();
        let with = if self.names.is_empty() { String::new() } else { format!("With {}, ", self.at(at)) };
        let mut goal = &self.goal;
        while let Claim::If(_, b) = goal {
            goal = b;
        }
        let what = match goal {
            Claim::Rel(_, a, b) if let (Some(a), Some(b)) = (a.eval(at), b.eval(at)) => {
                format!("the left side is {} and the right side is {}", text(a), text(b))
            }
            Claim::Rest(a, ..) if let Some(a) = a.eval(at) => format!("that number is {}", text(a)),
            _ => "it is false".into(),
        };
        let mut out = format!("{with}{what}.");
        if with.is_empty() {
            out = out[..1].to_uppercase() + &out[1..];
        }
        out
    }
}

#[derive(Clone, Debug, Default)]
pub(crate) struct Proofs {
    last: Option<Proof>,
}

impl Proofs {
    pub(crate) fn hear(&mut self, raw: &str, command: &str) -> Option<(Proof, Kind, String)> {
        let before = self.last.take();
        if asks_why(command) {
            let (proof, why) = before.map(|p| (p.clone(), p.why()))?;
            self.last = Some(proof.clone());
            return Some((proof, Kind::Answer, why));
        }
        let ways = read::claims(raw);
        let problem = ways.first()?;
        let holds = |p: &Problem| p.against().0.is_none();
        if let Some(other) = ways[1..].iter().find(|p| holds(p) != holds(problem)) {
            let text = format!(
                "That can be read in two ways, and they have different answers: \"{}\" or \"{}\". Which one do you mean? Brackets make it clear.",
                write::shown(problem),
                write::shown(other)
            );
            return Some((Proof { reading: write::shown(problem), verdict: Verdict::Unclear, text: text.clone(), statement: String::new(), exists: false }, Kind::Clarify, text));
        }
        let proof = Proof::of(problem);
        self.last = Some(proof.clone());
        let (kind, text) = (proof.kind(), proof.text.clone());
        Some((proof, kind, text))
    }
}

pub(crate) use read::wants_proof;
pub(crate) const UNREAD: &str = "I can't read that claim yet, so I won't guess. I can check statements joined by and, or, not and if, such as \
\"if p implies q and q implies r, then p implies r\", and claims about sums, products, powers, order, even, odd and divisible \
numbers, such as \"(a+b)^2 = a^2 + 2ab + b^2\".";

/// Every denominator that could be zero.
pub(crate) fn denominators(goal: &Claim, given: &[Claim]) -> Vec<Num> {
    let mut out: BTreeMap<String, Num> = BTreeMap::new();
    for c in given.iter().chain([goal]) {
        c.numbers(&mut |n| {
            if let Num::Div(_, d) = n {
                let mut open = false;
                d.each(&mut |x| open |= matches!(x, Num::Var(_)));
                if open {
                    out.insert(format!("{d:?}"), (**d).clone());
                }
            }
        });
    }
    out.into_values().collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fails(text: &str) -> Option<bool> {
        Some(read::claims(text).first()?.against().0.is_some())
    }

    #[test]
    fn false_claims_have_a_counterexample_and_true_ones_none() {
        for (text, want) in [
            ("Is it true that (a+b)^2 = a^2 + b^2?", true),
            ("Prove that (a+b)^2 = a^2 + 2ab + b^2", false),
            ("Prove that the sum of two even numbers is even", false),
            ("Is the sum of two odd numbers odd?", true),
            ("If p implies q and q implies r, does p imply r?", false),
            ("If p implies q, does q imply p?", true),
            ("Show that n^2 >= n for every integer n", false),
            ("Show that x^2 >= x for every real number x", true),
            ("is not (p and q) equivalent to not p or not q?", false),
            ("Prove that the product of two consecutive integers is even", false),
            ("Is every multiple of 4 even?", false),
            ("Is every even number a multiple of 4?", true),
        ] {
            assert_eq!(fails(text), Some(want), "{text}: {:?}", read::claims(text));
        }
    }

    #[test]
    fn words_it_does_not_know_are_never_skipped() {
        for text in [
            "Prove that the square root of 2 is irrational",
            "Is Bob taller than Amy?",
            "Prove that there are infinitely many primes",
            "Is it true that a cat is even?",
            "Prove that n^2 is even for some n",
            "How many limes do I have?",
            "Prove that (a+b = c",
            "is 5 apples more than 3 apples?",
        ] {
            assert!(read::claims(text).is_empty(), "{text}");
        }
    }

    #[test]
    fn nothing_typed_reaches_lean() {
        let p = read::claims("prove that q or not q").remove(0);
        let code = write::proof(&p);
        assert!(code.contains("x0") && !code.contains(" q"), "{code}");
        assert!(read::claims("prove that 1 = 1 := by #eval 2").is_empty());
    }
}
