//! Control over six historical assemblies. Only unlabelled digests and
//! typed reader outputs enter this worker. No write authority.
#[path = "../adjudication.rs"]
mod adjudication;
use adjudication::{Binding, Branch, Hypothesis, Specialist, Stop};
use std::io::{self, BufRead};
use std::time::Instant;

#[derive(Clone, Debug, PartialEq, Eq, PartialOrd, Ord)]
enum Value {
    Boolean(bool),
    Number(i128, u128),
}

fn read(raw: &str) -> Option<Option<Value>> {
    match raw {
        "-" => Some(None),
        "btrue" => Some(Some(Value::Boolean(true))),
        "bfalse" => Some(Some(Value::Boolean(false))),
        _ => {
            // Producers emit canonical Python Fraction strings.
            let s = raw.strip_prefix('n')?;
            let (a, b) = s.split_once('/').unwrap_or((s, "1"));
            let n = a.parse::<i128>().ok()?;
            let d = b.parse::<u128>().ok()?;
            let mut x = n.unsigned_abs();
            let mut y = d;
            while y != 0 {
                (x, y) = (y, x % y);
            }
            (d > 0
                && x == 1
                && a == n.to_string()
                && b == d.to_string()
                && (d != 1 || !s.contains('/')))
            .then_some(Some(Value::Number(n, d)))
        }
    }
}

fn digest(s: &str) -> bool {
    s.len() == 64
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

#[derive(Debug, PartialEq, Eq)]
struct Citation<'a> {
    input: &'a str,
    reply: &'a str,
    voice: usize,
}

fn adjudicate(line: &str) -> Option<String> {
    let mut fields = line.split('\t');
    let input = fields.next().filter(|s| digest(s))?;
    let mut candidates = vec![];
    for voice in 0..6 {
        let (reply, prediction) = fields.next()?.split_once(':')?;
        if !digest(reply) {
            return None;
        }
        if let Some(interpretation) = read(prediction)? {
            candidates.push(Hypothesis {
                interpretation,
                citations: vec![Citation {
                    input,
                    reply,
                    voice,
                }],
                reader: Specialist::Learned,
                // These are related hybrid systems with shared readers.
                lineage: 1,
                confidence: None,
            });
        }
    }
    if fields.next().is_some() {
        return None;
    }
    let n = candidates.len();
    if n == 0 {
        return Some("0\t0\t0\t-\t-\t-\tEmpty".to_owned());
    }
    let binding = Binding {
        alternatives: candidates,
    };
    let alternatives = binding.support();
    let families = alternatives
        .values()
        .flatten()
        .collect::<std::collections::BTreeSet<_>>()
        .len();
    let plans: Vec<_> = alternatives
        .keys()
        .map(|v| Branch {
            inputs: vec![(0, (**v).clone())],
        })
        .collect();
    let votes = |budget| {
        adjudication::decide(
            std::slice::from_ref(&binding),
            &plans,
            budget,
            |p| Ok(p.inputs[0].1.clone()),
            |_, _| None,
        )
    };
    let immediate = votes(0);
    let checked = votes(1);
    if checked.accepted != immediate.accepted
        || !matches!(checked.stop, Stop::Equivalent | Stop::NoEvidence)
    {
        return None;
    }
    let index = |v: &Option<Value>| {
        v.as_ref()
            .and_then(|value| {
                binding
                    .alternatives
                    .iter()
                    .find(|h| &h.interpretation == value)
            })
            .map_or("-".into(), |h| h.citations[0].voice.to_string())
    };
    let chosen = index(&checked.accepted);
    let all = if n == 6 { &chosen } else { "-" };
    Some(format!(
        "{n}\t{}\t{families}\t{}\t{chosen}\t{all}\t{:?}",
        alternatives.len(),
        index(&immediate.accepted),
        checked.stop
    ))
}

fn main() -> io::Result<()> {
    for line in io::stdin().lock().lines() {
        let row = line?;
        let start = Instant::now();
        let answer = adjudicate(&row).ok_or(io::ErrorKind::InvalidData)?;
        println!("{answer}\t{}", start.elapsed().as_nanos());
    }
    Ok(())
}

#[cfg(test)]
mod history_tests {
    use super::*;
    fn sample(values: [&str; 6]) -> String {
        let mut out = "a".repeat(64);
        for (lane, v) in values.into_iter().enumerate() {
            out.push_str(&format!("\t{lane:064x}:{v}"));
        }
        out
    }

    #[test]
    fn duplicated_readings_do_not_win_a_vote() {
        assert_eq!(
            adjudicate(&sample(["n1", "n1", "n1", "n1", "n1", "btrue"])).unwrap(),
            "6\t2\t1\t-\t-\t-\tNoEvidence"
        );
        assert_eq!(
            adjudicate(&sample(["n1"; 6])).unwrap(),
            "6\t1\t1\t0\t0\t0\tEquivalent"
        );
    }

    #[test]
    fn missing_outputs_are_recorded() {
        assert_eq!(
            adjudicate(&sample(["-", "-", "n-2/3", "-", "-", "-"])).unwrap(),
            "1\t1\t1\t2\t2\t-\tEquivalent"
        );
        assert_eq!(
            adjudicate(&sample(["-"; 6])).unwrap(),
            "0\t0\t0\t-\t-\t-\tEmpty"
        );
    }

    #[test]
    fn malformed_sources_grades_and_noncanonical_values_are_refused() {
        let line = sample(["n1"; 6]);
        assert!(adjudicate(&line[1..]).is_none());
        assert!(adjudicate(&(line + "\tcorrect")).is_none());
        for malformed in [
            "n-0", "n0/4", "n1/0", "n2/2", "n2/1", "c", "true", "n01", "n",
        ] {
            assert!(adjudicate(&sample([malformed; 6])).is_none());
        }
    }
}
