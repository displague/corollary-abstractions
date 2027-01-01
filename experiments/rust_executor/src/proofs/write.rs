//! A parsed claim as Lean code, and as text for people.
use super::{read::zero, *};
use std::fmt::Write as _;

const FIELD: &str = "{α : Type} [Field α] [LE α] [LT α] [Std.LawfulOrderLT α] [Std.IsLinearOrder α] [OrderedRing α] ";

fn lean_num(n: &Num, at: Option<(&[Ratio], &str)>) -> String {
    let go = |n: &Num| lean_num(n, at);
    match n {
        Num::Var(i) => at.map_or_else(|| format!("x{i}"), |(at, kind)| constant(at[*i], kind)),
        Num::Is(r) => constant(*r, at.map_or("", |a| a.1)),
        Num::Add(a, b) => format!("({} + {})", go(a), go(b)),
        Num::Sub(a, b) => format!("({} - {})", go(a), go(b)),
        Num::Mul(a, b) => format!("({} * {})", go(a), go(b)),
        Num::Div(a, b) => format!("({} / {})", go(a), go(b)),
        Num::Pow(a, n) => format!("({} ^ ({n} : Nat))", go(a)),
        Num::Neg(a) => format!("(-{})", go(a)),
    }
}

fn constant(r: Ratio, kind: &str) -> String {
    let typed = |n: i128| if kind.is_empty() { n.to_string() } else { format!("({n} : {kind})") };
    let top = if r.n < 0 { format!("(-{})", typed(-r.n)) } else { typed(r.n) };
    if r.d == 1 { top } else { format!("({top} / {})", typed(r.d)) }
}

fn sign(r: Rel) -> &'static str {
    match r {
        Rel::Eq => "=",
        Rel::Ne => "≠",
        Rel::Lt => "<",
        Rel::Le => "≤",
        Rel::Gt => ">",
        Rel::Ge => "≥",
    }
}

fn lean(c: &Claim, at: Option<(&[Ratio], &str)>) -> String {
    let (go, num) = (|c: &Claim| lean(c, at), |n: &Num| lean_num(n, at));
    match c {
        Claim::Letter(i) => at.map_or_else(|| format!("x{i}"), |(at, _)| if at[*i].n == 1 { "True" } else { "False" }.into()),
        Claim::Rel(r, a, b) => format!("({} {} {})", num(a), sign(*r), num(b)),
        Claim::Rest(a, by, rest) => format!("({} % {by} = {rest})", num(a)),
        Claim::Divides(a, b) => format!("({} ∣ {})", num(a), num(b)),
        Claim::Not(a) => format!("(¬ {})", go(a)),
        Claim::And(a, b) => format!("({} ∧ {})", go(a), go(b)),
        Claim::Or(a, b) => format!("({} ∨ {})", go(a), go(b)),
        Claim::If(a, b) => format!("({} → {})", go(a), go(b)),
        Claim::Iff(a, b) => format!("({} ↔ {})", go(a), go(b)),
    }
}

/// Conditions come first, as hypotheses.
fn whole(p: &Problem) -> Claim {
    p.given.iter().rev().fold(p.goal.clone(), |goal, c| Claim::If(Box::new(c.clone()), Box::new(goal)))
}

pub(super) fn statement(p: &Problem) -> String {
    let kind = match p.domain {
        Domain::Logic => "Prop",
        Domain::Integers | Domain::Naturals => "Int",
        Domain::Reals => "α",
    };
    let names: Vec<_> = (0..p.names.len()).map(|i| format!("x{i}")).collect();
    let mut out = String::new();
    if p.domain == Domain::Reals {
        out.push_str(FIELD);
    }
    if !names.is_empty() {
        let _ = write!(out, "({} : {kind}) ", names.join(" "));
    }
    let typed: Option<(&[Ratio], &str)> = p.names.is_empty().then_some((&[], if p.domain == Domain::Reals { "Rat" } else { "Int" }));
    if typed.is_some() {
        out.clear();
    }
    let goal = lean(&whole(p), typed);
    format!("theorem t {out}: {goal}")
}

/// The claim is false at these values.
pub(super) fn refutation(p: &Problem, at: &[Ratio]) -> String {
    let kind = if p.domain == Domain::Reals { "Rat" } else { "Int" };
    format!("theorem t : ¬ {} := by first | decide | grind | simp\n", lean(&whole(p), Some((at, kind))))
}

/// One over a positive number is positive.
const INVERSE: &str = "open Lean.Grind in
theorem inverse {α : Type} [Field α] [LE α] [LT α] [Std.LawfulOrderLT α] [Std.IsLinearOrder α] [OrderedRing α] (x : α) (h : 0 < x) : ∃ y, x * y = 1 ∧ 0 < y := by
  refine ⟨x⁻¹, by grind, ?_⟩
  have := OrderedRing.mul_nonneg (Std.le_of_lt h) (OrderedRing.sq_nonneg (a := x⁻¹))
  have : x * x⁻¹ ^ 2 = x⁻¹ := by grind
  grind
";

/// The top and bottom of a fraction, with no divisions left in either.
fn fraction(n: &Num) -> (Num, Num) {
    let one = Num::Is(Ratio::whole(1));
    let times = |a: Num, b: Num| if a == one { b } else if b == one { a } else { Num::Mul(Box::new(a), Box::new(b)) };
    match n {
        Num::Add(a, b) | Num::Sub(a, b) => {
            let ((an, ad), (bn, bd)) = (fraction(a), fraction(b));
            let (top, other) = (Box::new(times(an, bd.clone())), Box::new(times(bn, ad.clone())));
            (if matches!(n, Num::Add(..)) { Num::Add(top, other) } else { Num::Sub(top, other) }, times(ad, bd))
        }
        Num::Mul(a, b) => {
            let ((an, ad), (bn, bd)) = (fraction(a), fraction(b));
            (times(an, bn), times(ad, bd))
        }
        Num::Div(a, b) => {
            let ((an, ad), (bn, bd)) = (fraction(a), fraction(b));
            (times(an, bd), times(ad, bn))
        }
        Num::Pow(a, k) => {
            let (top, bottom) = fraction(a);
            (Num::Pow(Box::new(top), *k), if bottom == one { one } else { Num::Pow(Box::new(bottom), *k) })
        }
        Num::Neg(a) => {
            let (top, bottom) = fraction(a);
            (Num::Neg(Box::new(top)), bottom)
        }
        Num::Var(_) | Num::Is(_) => (n.clone(), one),
    }
}

/// An order between fractions: multiply by the bottom, then divide again.
fn cleared(goal: &Claim, p: &Problem, given: &[Claim], pad: &str, out: &mut String) {
    let Claim::Rel(r, a, b) = goal else { return };
    let (big, small, strict) = match r {
        Rel::Ge => (a, b, false),
        Rel::Gt => (a, b, true),
        Rel::Le => (b, a, false),
        Rel::Lt => (b, a, true),
        _ => return,
    };
    let gap = Num::Sub(Box::new(big.clone()), Box::new(small.clone()));
    let (top, bottom) = fraction(&gap);
    let mut open = false;
    bottom.each(&mut |n| open |= matches!(n, Num::Var(_)));
    if !open {
        return;
    }
    let text = |n: &Num| lean_num(n, None);
    let (sign, name) = if strict { ("<", "mul_pos") } else { ("≤", "mul_nonneg") };
    let (d1, d2) = (format!("{pad}   "), format!("{pad}     "));
    let _ = writeln!(out, "{pad} | (\n{d1}have bottom : 0 < {} := by", text(&bottom));
    leaf(&zero(Rel::Gt, bottom.clone()), p, given, &d2, out);
    let _ = writeln!(out, "{d1}have top : 0 {sign} {} := by", text(&top));
    leaf(&zero(if strict { Rel::Gt } else { Rel::Ge }, top.clone()), p, given, &d2, out);
    let positive = if strict { "pos" } else { "(Std.le_of_lt pos)" };
    let _ = writeln!(
        out,
        "{d1}obtain ⟨y, one, pos⟩ := inverse _ bottom\n{d1}have all := OrderedRing.{name} top {positive}\n{d1}have same : {} * y = {} := by grind\n{d1}grind)",
        text(&top),
        text(&gap)
    );
}

pub(super) fn proof(p: &Problem) -> String {
    let mut out = String::from("set_option linter.all false\n");
    if p.domain == Domain::Reals && !denominators(&p.goal, &p.given).is_empty() {
        out.push_str(INVERSE);
    }
    out.push_str("open Lean.Grind in\n");
    let _ = writeln!(out, "{} := by", statement(p));
    if p.names.is_empty() {
        out.push_str("  first | decide | grind | simp");
        return out;
    }
    prove(&whole(p), p, &mut vec![], "  ", &mut out);
    out
}

fn prove(goal: &Claim, p: &Problem, given: &mut Vec<Claim>, pad: &str, out: &mut String) {
    let deep = format!("{pad}  ");
    match goal {
        Claim::If(a, b) => {
            let before = given.len();
            let _ = writeln!(out, "{pad}intro h{before}");
            given.push((**a).clone());
            prove(b, p, given, pad, out);
            given.truncate(before);
        }
        Claim::And(a, b) => {
            let _ = writeln!(out, "{pad}refine ⟨?_, ?_⟩");
            for side in [a, b] {
                let _ = writeln!(out, "{pad}·");
                prove(side, p, given, &deep, out);
            }
        }
        Claim::Iff(a, b) => {
            let _ = writeln!(out, "{pad}constructor");
            for (a, b) in [(a, b), (b, a)] {
                let _ = writeln!(out, "{pad}·");
                prove(&Claim::If(a.clone(), b.clone()), p, given, &deep, out);
            }
        }
        _ => leaf(goal, p, given, pad, out),
    }
}

/// Facts that often help, for Lean to check and use.
fn leaf(goal: &Claim, p: &Problem, given: &[Claim], pad: &str, out: &mut String) {
    let deep = format!("{pad}   ");
    if p.domain == Domain::Logic {
        let _ = writeln!(out, "{pad}first | grind | simp_all");
        return;
    }
    let _ = writeln!(out, "{pad}first\n{pad} | grind");
    let integers = p.domain != Domain::Reals;
    if integers {
        let _ = writeln!(out, "{pad} | omega");
    }
    let divides = goal.any(&|c| matches!(c, Claim::Divides(..)));
    if integers && divides {
        witnesses(goal, p, given, pad, out);
    }
    if !integers {
        cleared(goal, p, given, pad, out);
    }
    let orders = |c: &Claim| c.any(&|c| matches!(c, Claim::Rel(r, ..) if *r != Rel::Eq && *r != Rel::Ne));
    if orders(goal) || given.iter().any(orders) {
        for level in 0..3 {
            let facts = facts(goal, p, given, level);
            let _ = writeln!(out, "{pad} | (");
            for f in &facts {
                let _ = writeln!(out, "{deep}{f}");
            }
            let _ = writeln!(out, "{deep}grind)");
        }
    }
    let by: BTreeSet<i128> = std::iter::once(goal).chain(given).flat_map(rests).collect();
    let least = by.iter().try_fold(1i128, |a, b| {
        let (mut x, mut y) = (a, *b);
        while y != 0 {
            (x, y) = (y, x % y);
        }
        Some(a / x * b).filter(|n| *n <= 60)
    });
    if let Some(by) = least.filter(|&b| integers && b > 1)
        && by.pow(p.names.len() as u32) <= 256
    {
        let _ = writeln!(out, "{pad} | (");
        for i in 0..p.names.len() {
            let cases: Vec<_> = (0..by).map(|r| format!("x{i} % {by} = {r}")).collect();
            let _ = writeln!(out, "{deep}have c{i} : {} := by omega", cases.join(" ∨ "));
        }
        let split: Vec<_> = (0..p.names.len()).map(|i| format!("rcases c{i} with {}", vec![format!("c{i}"); by as usize].join(" | "))).collect();
        let _ = writeln!(
            out,
            "{deep}{} <;> first | omega | (simp_all [Int.pow_succ, Int.mul_emod, Int.add_emod, Int.sub_emod, Int.neg_emod]; done) | (simp [Int.pow_succ, Int.mul_emod, Int.add_emod, Int.sub_emod, *]; done) | grind)",
            split.join(" <;> ")
        );
    }
}

fn rests(c: &Claim) -> Vec<i128> {
    match c {
        Claim::Rest(_, by, _) => vec![*by],
        Claim::Not(a) => rests(a),
        Claim::And(a, b) | Claim::Or(a, b) | Claim::If(a, b) | Claim::Iff(a, b) => [rests(a), rests(b)].concat(),
        _ => vec![],
    }
}

/// "a divides b" gives a number k with b = a * k. Try the usual ones.
fn witnesses(goal: &Claim, p: &Problem, given: &[Claim], pad: &str, out: &mut String) {
    let Claim::Divides(..) = goal else { return };
    fn flat<'a>(c: &'a Claim, name: String, out: &mut Vec<(String, &'a Claim)>) {
        match c {
            Claim::And(a, b) => {
                flat(a, format!("{name}.1"), out);
                flat(b, format!("{name}.2"), out);
            }
            c => out.push((name, c)),
        }
    }
    let mut all = vec![];
    for (i, c) in given.iter().enumerate() {
        flat(c, format!("h{i}"), &mut all);
    }
    let mut opened = String::new();
    let mut k = vec![];
    for (i, (name, _)) in all.iter().filter(|(_, c)| matches!(c, Claim::Divides(..))).enumerate() {
        let _ = write!(opened, "obtain ⟨k{i}, e{i}⟩ := {name}; ");
        k.push(format!("k{i}"));
    }
    let mut tries = k.clone();
    for a in &k {
        for b in k.iter().filter(|b| *b != a) {
            tries.extend([format!("{a} + {b}"), format!("{a} - {b}"), format!("{a} * {b}")]);
        }
        for v in 0..p.names.len() {
            tries.push(format!("{a} * x{v}"));
        }
        tries.extend([format!("-{a}"), format!("{a} * {a}"), format!("2 * {a}")]);
    }
    for v in 0..p.names.len() {
        tries.push(format!("x{v}"));
        tries.push(format!("-x{v}"));
    }
    let mut constants = BTreeSet::new();
    goal.numbers(&mut |n| {
        if let Num::Is(r) = n && r.d == 1 {
            constants.insert(r.n);
        }
    });
    let more: Vec<_> = k.iter().flat_map(|k| constants.iter().map(move |c| format!("({c}) * {k}"))).collect();
    tries.splice(k.len()..k.len(), more);
    tries.extend(["0".into(), "1".into()]);
    for t in tries.iter().take(40) {
        let _ = writeln!(out, "{pad} | ({opened}exact ⟨{t}, by grind⟩)");
    }
}

fn facts(goal: &Claim, p: &Problem, given: &[Claim], level: usize) -> Vec<String> {
    let (mut out, many) = (vec![], p.names.len());
    let square = |x: String| format!("have := OrderedRing.sq_nonneg (a := {x})");
    for i in 0..many {
        out.push(square(format!("x{i}")));
        for j in i + 1..many {
            out.push(square(format!("x{i} - x{j}")));
            if level > 0 {
                out.push(square(format!("x{i} + x{j}")));
            }
        }
        if level > 0 {
            out.push(square(format!("x{i} - 1")));
            out.push(square(format!("x{i} + 1")));
        }
        if level > 0 && p.domain != Domain::Reals {
            out.push(format!(
                "have : 0 ≤ x{i} * (x{i} - 1) := by\n      rcases (by omega : x{i} ≤ 0 ∨ 1 ≤ x{i}) with c | c\n      · exact Int.mul_nonneg_of_nonpos_of_nonpos c (by omega)\n      · exact Int.mul_nonneg (by omega) (by omega)"
            ));
        }
        if level > 1 {
            out.push(square(format!("x{i} ^ 2")));
            out.push(square(format!("x{i} ^ 2 - 1")));
            for j in i + 1..many {
                out.push(square(format!("x{i} ^ 2 - x{j} ^ 2")));
                out.push(square(format!("x{i} * x{j}")));
            }
        }
    }
    // The square that completes a quadratic in one letter.
    if let Claim::Rel(r, a, b) = goal
        && *r != Rel::Eq
        && many == 1
    {
        let f = |x: i128| a.eval(&[Ratio::whole(x)])?.add(b.eval(&[Ratio::whole(x)])?.neg());
        if let (Some(u), Some(c), Some(v)) = (f(-1), f(0), f(1)) {
            let half = Ratio::new(1, 2).expect("half");
            let lead = u.add(v).and_then(|s| s.mul(half)).and_then(|s| s.add(c.neg()));
            let slope = v.add(u.neg()).and_then(|s| s.mul(half));
            if let (Some(l), Some(s)) = (lead, slope)
                && l.n != 0
            {
                let two = Ratio::whole(2);
                if p.domain == Domain::Reals {
                    if let Some(at) = s.div(l).and_then(|x| x.mul(half)) {
                        out.push(square(format!("x0 + {}", constant(at, ""))));
                    }
                } else if let Some(l) = l.mul(two)
                    && l.d == 1
                    && s.d == 1
                {
                    out.push(square(format!("{} * x0 + {}", constant(l, ""), constant(s, ""))));
                }
            }
        }
    }
    // Products of things known to be positive, and the denial of the goal.
    let mut known: Vec<(bool, String)> = vec![];
    fn gather(c: &Claim, known: &mut Vec<(bool, String)>) {
        match c {
            Claim::And(a, b) => {
                gather(a, known);
                gather(b, known);
            }
            Claim::Rel(r, a, b) => {
                let (a, b) = (lean_num(a, None), lean_num(b, None));
                match r {
                    Rel::Lt => known.push((true, format!("{b} - {a}"))),
                    Rel::Gt => known.push((true, format!("{a} - {b}"))),
                    Rel::Le => known.push((false, format!("{b} - {a}"))),
                    Rel::Ge => known.push((false, format!("{a} - {b}"))),
                    _ => {}
                }
            }
            _ => {}
        }
    }
    for c in given {
        gather(c, &mut known);
    }
    // "0 < x < y" also makes x + y positive.
    if level > 0 && known.len() >= 2 {
        for i in 0..many {
            for j in i + 1..many {
                out.push(format!("have p{i}{j} : 0 ≤ x{i} + x{j} ∨ x{i} + x{j} < 0 := by grind"));
            }
        }
        let sums: Vec<_> = known.iter().enumerate().flat_map(|(i, a)| known[i + 1..].iter().map(move |b| (a.0 || b.0, format!("({}) + ({})", a.1, b.1)))).take(4).collect();
        known.extend(sums);
    }
    known.truncate([4, 7, 7][level]);
    for (i, a) in known.iter().enumerate() {
        for b in &known[i..] {
            let (name, sign) = if a.0 && b.0 { ("mul_pos", "<") } else { ("mul_nonneg", "≤") };
            out.push(format!("have := OrderedRing.{name} (by grind : 0 {sign} {}) (by grind : 0 {sign} {})", a.1, b.1));
        }
    }
    out
}

/// For people, with as few brackets as will do.
pub(super) fn shown(p: &Problem) -> String {
    let goal = claim_text(&p.goal, 0, &p.names);
    if p.given.is_empty() {
        return goal;
    }
    let given: Vec<_> = p.given.iter().map(|c| claim_text(c, 1, &p.names)).collect();
    format!("if {} then {goal}", given.join(" and "))
}

fn claim_text(c: &Claim, outer: u8, names: &[String]) -> String {
    let go = |c: &Claim, o| claim_text(c, o, names);
    let num = |n: &Num| num_text(n, 0, names);
    let (own, text) = match c {
        Claim::Letter(i) => (9, names[*i].clone()),
        Claim::Rel(r, a, b) => (5, format!("{} {} {}", num(a), sign(*r), num(b))),
        Claim::Rest(a, 2, 0) => (5, format!("{} is even", num(a))),
        Claim::Rest(a, 2, 1) => (5, format!("{} is odd", num(a))),
        Claim::Rest(a, by, 0) => (5, format!("{} is divisible by {by}", num(a))),
        Claim::Rest(a, by, rest) => (5, format!("{} leaves {rest} when divided by {by}", num(a))),
        Claim::Divides(a, b) => (5, format!("{} divides {}", num(a), num(b))),
        Claim::Not(a) => (4, format!("not {}", go(a, 6))),
        Claim::And(a, b) => (3, format!("{} and {}", go(a, 3), go(b, 4))),
        Claim::Or(a, b) => (2, format!("{} or {}", go(a, 3), go(b, 3))),
        Claim::If(a, b) => (1, format!("{} → {}", go(a, 2), go(b, 2))),
        Claim::Iff(a, b) => (1, format!("{} ↔ {}", go(a, 2), go(b, 2))),
    };
    if own < outer { format!("({text})") } else { text }
}

fn num_text(n: &Num, outer: u8, names: &[String]) -> String {
    let go = |n: &Num, o| num_text(n, o, names);
    let (own, text) = match n {
        Num::Var(i) => (9, names[*i].clone()),
        Num::Is(r) => (if r.n < 0 || r.d != 1 { 2 } else { 9 }, r.text().split(" (").next().unwrap_or_default().to_owned()),
        Num::Add(a, b) => (1, format!("{} + {}", go(a, 1), go(b, 1))),
        Num::Sub(a, b) => (1, format!("{} - {}", go(a, 1), go(b, 2))),
        Num::Mul(a, b) => {
            let (x, y) = (go(a, 2), go(b, 3));
            let close = !y.starts_with(|c: char| c.is_ascii_digit() || c == '-') && matches!(**a, Num::Is(_) | Num::Var(_) | Num::Mul(..) | Num::Add(..) | Num::Sub(..));
            (2, if close { format!("{x}{y}") } else { format!("{x} * {y}") })
        }
        Num::Div(a, b) => (2, format!("{}/{}", go(a, 3), go(b, 3))),
        Num::Pow(a, n) => (4, format!("{}^{n}", go(a, 5))),
        Num::Neg(a) => (1, format!("-{}", go(a, 3))),
    };
    if own < outer { format!("({text})") } else { text }
}
