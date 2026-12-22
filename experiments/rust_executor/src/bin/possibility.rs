//! ADR 0092. One line requests either a single signed formula or a view.
//! The order of worlds is 00, 01, 10, 11. No prose or answer key is read.
use std::io::{self, BufRead, Write};

const WORLDS: [&str; 4] = ["00", "01", "10", "11"];

#[derive(Debug, PartialEq)]
enum Force {
    Assert,
    Doubt,
    Report,
}

struct Claim {
    force: Force,
    truth: [bool; 4],
}

fn object(name: &str) -> Option<usize> {
    match name {
        "red" => Some(0),
        "blue" => Some(1),
        _ => None,
    }
}

fn claim(input: &str) -> Option<Claim> {
    let parts: Vec<_> = input.split('.').collect();
    let [speaker, force, sign, op, args @ ..] = parts.as_slice() else {
        return None;
    };
    let force = match (*speaker, *force) {
        ("user", "assert") => Force::Assert,
        ("user", "doubt") => Force::Doubt,
        ("Jo", "report") => Force::Report,
        _ => return None,
    };
    let mut truth = [false; 4];
    for (slot, world) in truth.iter_mut().zip(WORLDS) {
        let full = |name: &str| Some(world.as_bytes()[object(name)?] == b'1');
        *slot = match (*sign, *op, args) {
            ("positive", "full", [a]) => full(a)?,
            ("negative", "full", [a]) => !full(a)?,
            ("positive", "or", [a, b]) if a != b => full(a)? | full(b)?,
            ("positive", "implies", [a, b]) if a != b => !full(a)? | full(b)?,
            _ => return None,
        };
    }
    Some(Claim { force, truth })
}

fn bits(truth: [bool; 4]) -> String {
    truth.map(|x| if x { '1' } else { '0' }).iter().collect()
}

fn answer(live: &[&str], index: usize) -> String {
    let first = |digit| live.iter().find(|w| w.as_bytes()[index] == digit);
    match (first(b'0'), first(b'1')) {
        (None, None) => "inconsistent".into(),
        (Some(no), Some(yes)) => format!("open,{no},{yes}"),
        (Some(_), None) => format!("false,{}", live.join(",")),
        (None, Some(_)) => format!("true,{}", live.join(",")),
    }
}

fn evaluate(line: &str) -> Option<String> {
    let mut fields = line.split_ascii_whitespace();
    let view = fields.next()?;
    let claims = fields.map(claim).collect::<Option<Vec<_>>>()?;
    if view == "mask" && claims.len() == 1 {
        return Some(bits(claims[0].truth));
    }
    if !matches!(view, "endorsed" | "assumed")
        || !(1..=3).contains(&claims.len())
        || claims.iter().filter(|c| c.force == Force::Report).count() > 1
    {
        return None;
    }
    let mut policy = Vec::new();
    let mut truth = [true; 4];
    for c in claims {
        match c.force {
            Force::Doubt => policy.push("doubt"),
            Force::Report if view == "endorsed" => policy.push("report"),
            _ => {
                policy.push("accept");
                for (ok, permitted) in truth.iter_mut().zip(c.truth) {
                    *ok &= permitted;
                }
            }
        }
    }
    let live: Vec<_> = WORLDS
        .into_iter()
        .zip(truth)
        .filter_map(|(w, ok)| ok.then_some(w))
        .collect();
    Some(
        [
            policy.join(","),
            bits(truth),
            answer(&live, 0),
            answer(&live, 1),
        ]
        .join(" "),
    )
}

fn main() -> io::Result<()> {
    let mut out = io::stdout().lock();
    for line in io::stdin().lock().lines() {
        let line = line?;
        let reply = if line.len() <= 256 {
            evaluate(&line)
        } else {
            None
        };
        writeln!(out, "{}", reply.as_deref().unwrap_or("refuse"))?;
        out.flush()?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn report_is_local_to_the_view() {
        let reading = "Jo.report.negative.full.blue";
        assert_eq!(
            evaluate(&format!("assumed {reading}")).unwrap(),
            "accept 1010 open,00,10 false,00,10"
        );
        assert_eq!(
            evaluate(&format!("endorsed {reading}")).unwrap(),
            "report 1111 open,00,10 open,00,01"
        );
    }

    #[test]
    fn reject_an_unsupported_source_even_in_a_deferred_claim() {
        for x in [
            "",
            "endorsed",
            "mask user.report.positive.full.red",
            "assumed Jo.report.positive.or.blue.green",
            "endorsed user.doubt.negative.implies.blue.red",
            "assumed Jo.report.positive.full.red Jo.report.positive.full.blue",
            "mask user.assert.positive.or.red.red",
            "endorsed user.assert.positive.full.red.blue",
        ] {
            assert!(evaluate(x).is_none(), "{x}");
        }
    }

    #[test]
    fn a_conditional_is_not_its_converse() {
        assert_eq!(
            evaluate("mask user.assert.positive.implies.blue.red").as_deref(),
            Some("1011")
        );
    }
}
