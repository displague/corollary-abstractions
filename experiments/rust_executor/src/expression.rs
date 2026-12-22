//! Bounded, stateless evaluation of explicit arithmetic and Boolean expressions.
//! Before measurement, expect exact agreement on synthetic typed expressions
//! and rejection of malformed, mixed or out-of-bounds inputs. Predict a median
//! below 0.5 ms per interactive round trip with an already running process.
#![forbid(unsafe_code)]

pub const BYTES: usize = 1024;
const TOKENS: usize = 256;
const LIMIT: i64 = 1_000_000_000_000_000;

#[derive(Debug, PartialEq)]
pub enum Value {
    Int(i64),
    Bool(bool),
}
use Value::{Bool, Int};

fn apply(op: &str, left: Value, right: Value) -> Option<Value> {
    match (left, op, right) {
        (Bool(a), "and", Bool(b)) => Some(Bool(a && b)),
        (Bool(a), "or", Bool(b)) => Some(Bool(a || b)),
        (Int(a), _, Int(b)) => {
            let n = match op {
                "+" => a + b,
                "-" => a - b,
                "*" => a.checked_mul(b)?,
                "/" if b != 0 && a % b == 0 => a / b,
                _ => return None,
            };
            (-LIMIT..=LIMIT).contains(&n).then_some(Int(n))
        }
        _ => None,
    }
}

// Each recursive call consumes a token first. The token budget bounds the stack.
fn expression(tokens: &mut &[&str], minimum: u8) -> Option<Value> {
    let (&first, rest) = tokens.split_first()?;
    *tokens = rest;
    let mut left = match first {
        "(" => {
            let nested = expression(tokens, 1)?;
            let [")", rest @ ..] = *tokens else {
                return None;
            };
            *tokens = rest;
            nested
        }
        "true" => Bool(true),
        "false" => Bool(false),
        "not" | "+" | "-" => match (first, expression(tokens, 5)?) {
            ("not", Bool(b)) => Bool(!b),
            ("+", Int(n)) => Int(n),
            ("-", Int(n)) => Int(-n),
            _ => return None,
        },
        s if s.len() <= 12 => Int(s.parse().ok()?),
        _ => return None,
    };
    while let Some((&op, rest)) = tokens.split_first() {
        let precedence = match op {
            "or" => 1,
            "and" => 2,
            "+" | "-" => 3,
            "*" | "/" => 4,
            _ => break,
        };
        if precedence < minimum {
            break;
        }
        *tokens = rest;
        // Both operands must parse and type-check, even for false AND / true OR.
        left = apply(op, left, expression(tokens, precedence + 1)?)?;
    }
    Some(left)
}

pub fn evaluate(line: &[u8]) -> Option<Value> {
    if line.len() > BYTES || !line.is_ascii() || line.contains(&b'\n') || line.contains(&b'\r') {
        return None;
    }
    let lower = str::from_utf8(line).ok()?.to_ascii_lowercase();
    let mut input = lower.as_str();
    let mut tokens = Vec::new();
    while !input.is_empty() {
        // Keeping alphanumeric runs whole rejects adjacent digits and words.
        let n = input.bytes().take_while(u8::is_ascii_alphanumeric).count();
        let (token, rest) = input.split_at(n.max(1));
        input = rest;
        if !matches!(token, " " | "\t") {
            if tokens.len() == TOKENS + 1 {
                return None;
            }
            tokens.push(token);
        }
    }
    if matches!(tokens.last(), Some(&("=" | "?" | "is"))) {
        tokens.pop();
    } else if !tokens
        .iter()
        .any(|t| matches!(*t, "+" | "-" | "*" | "/" | "not" | "and" | "or"))
    {
        return None;
    }
    if tokens.len() > TOKENS {
        return None;
    }
    let mut remaining = tokens.as_slice();
    let value = expression(&mut remaining, 1)?;
    remaining.is_empty().then_some(value)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn precedence_associativity_and_repeated_unary() {
        for (s, value) in [
            ("1 - 2 - 3 * 4", Int(-13)),
            ("24 / 2 / 3 * 2", Int(8)),
            ("-+-(-2 + 1)", Int(-1)),
            ("1--2++3", Int(6)),
            ("-12 / -3", Int(4)),
            ("Not False OR false and FALSE", Bool(true)),
            ("NOT (true or false) and not not true", Bool(false)),
            ("not not true", Bool(true)),
        ] {
            assert_eq!(evaluate(s.as_bytes()), Some(value), "{s}");
        }
    }

    #[test]
    fn prompt_required_for_bare_atoms() {
        assert_eq!(evaluate(b" \t(000000000003) Is "), Some(Int(3)));
        assert_eq!(evaluate(b"(true)is"), Some(Bool(true)));
        assert_eq!(evaluate(b"FALSE?"), Some(Bool(false)));
        assert_eq!(evaluate(b"17="), Some(Int(17)));
        for s in [
            "", "?", "true", "((2))", "1is", "trueis", "1+2?=", "3 is ?", "1=1",
        ] {
            assert_eq!(evaluate(s.as_bytes()), None, "{s}");
        }
    }

    #[test]
    fn reject_malformed_or_mixed_operands() {
        for s in [
            "true or 1",
            "false and 1/0",
            "not 0",
            "true+1",
            "-false",
            "1 and 2",
            "trueorfalse?",
            "1 true?",
            "3or 4",
            "2 3?",
            "2(3)?",
            "(2)(3)?",
            "2+()",
            "1**2",
            "1//2",
            "2+-",
            "1* /2",
            "(1+2",
            "1-2)",
            ".4+2",
            "1+２",
            "2\x0b+1",
        ] {
            assert_eq!(evaluate(s.as_bytes()), None, "{s}");
        }
    }

    #[test]
    fn reject_inexact_or_unbounded_intermediates() {
        assert_eq!(evaluate(b"-1000000000 * 1000000"), Some(Int(-LIMIT)));
        for s in [
            "1 / 0",
            "3 / 2 * 2",
            "-5 / 2",
            "1 / (2-2)",
            "0000000000001?",
            "999999999999 * 999999999999",
            "1000000000 * 1000000 + 1 - 1",
            "-1000000000 * 1000000 - 1",
        ] {
            assert_eq!(evaluate(s.as_bytes()), None, "{s}");
        }
    }

    #[test]
    fn token_budget_excludes_suffix() {
        assert_eq!(
            evaluate(format!("{}1?", "-".repeat(255)).as_bytes()),
            Some(Int(-1))
        );
        assert_eq!(evaluate(format!("{}1", "-".repeat(256)).as_bytes()), None);
    }
}
