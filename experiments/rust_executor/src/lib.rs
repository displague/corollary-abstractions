//! Deterministic arithmetic, classified fact updates and bounded expressions.

mod adapters;
mod adjudication;
mod agenda;
mod arguments;
mod big;
mod letters;
mod shelf;
mod attribution;
mod cardinality;
mod cardinals;
mod competing;
mod conditional;
mod conversion;
#[cfg(test)]
mod conversion_check;
mod counting;
mod stories;
mod distributed;
mod encoder;
mod grammar;
mod grounding;
mod joint;
mod kind_judge;
mod language;
mod lesson_reasoning;
mod local_claims;
mod object_arc;
mod predicates;
mod rates;
mod reader;
mod relation_inputs;
mod reports;
mod request_head;
mod retrieval;
mod scaling;
mod scope_cues;
mod session;
mod session_wire;
mod models;
mod singular;
mod skills;
mod carry;
mod clock;
mod json;
mod meaning;
mod parquet;
mod store;
mod world;
mod setup;
mod talk;
mod told;
mod unzip;
mod words;
mod serve;
mod library;
mod maths;
mod personal;
mod phrase;
mod proofs;
mod source_scope;
mod standalone;
mod tally;
mod terms;
mod unit_edges;
mod unit_lexicon;
pub mod v1;

pub mod address;
pub mod choice;
pub mod expression;
pub mod inventory;
pub mod observation;
pub mod participant;
pub mod plans;
pub mod portion;
pub mod quantity;
pub mod ratio;
pub mod role;
pub mod role_features;
mod roles;
pub mod stance;
pub mod turn;

const MAX_LITERAL: i64 = 99_999_999;
const INVALID: i64 = i64::MIN;
const EMPTY: i64 = -1;

// The largest intermediate fits in i64. Signed subtraction stays above INVALID.
const _: () = assert!(MAX_LITERAL * MAX_LITERAL < i64::MAX);

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Error {
    UnknownOperation,
    UnknownTurn,
    InvalidLiteral,
    ZeroDivisor,
    NonIntegral,
}

fn validate(n: i64) -> Result<(), Error> {
    if (0..=MAX_LITERAL).contains(&n) {
        Ok(())
    } else {
        Err(Error::InvalidLiteral)
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Operation {
    Add,
    Subtract,
    Multiply,
    Divide,
}

impl TryFrom<i64> for Operation {
    type Error = Error;

    fn try_from(code: i64) -> Result<Self, Error> {
        match code {
            0 => Ok(Self::Add),
            1 => Ok(Self::Subtract),
            2 => Ok(Self::Multiply),
            3 => Ok(Self::Divide),
            _ => Err(Error::UnknownOperation),
        }
    }
}

impl Operation {
    pub fn calculate(self, a: i64, b: i64) -> Result<i64, Error> {
        validate(a)?;
        validate(b)?;
        match self {
            Self::Add => Ok(a + b),
            Self::Subtract => Ok(a - b),
            Self::Multiply => Ok(a * b),
            Self::Divide if b == 0 => Err(Error::ZeroDivisor),
            Self::Divide if a % b != 0 => Err(Error::NonIntegral),
            Self::Divide => Ok(a / b),
        }
    }
}

/// The caller is responsible for verifying a speaker and approving an assertion.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Turn {
    Assertion,
    Report,
    Hypothesis,
}

impl TryFrom<i64> for Turn {
    type Error = Error;

    fn try_from(tag: i64) -> Result<Self, Error> {
        match tag {
            0 => Ok(Self::Assertion),
            1 => Ok(Self::Report),
            2 => Ok(Self::Hypothesis),
            _ => Err(Error::UnknownTurn),
        }
    }
}

impl Turn {
    pub fn transition(self, old: Option<i64>, payload: i64) -> Result<Option<i64>, Error> {
        if let Some(previous) = old {
            validate(previous)?;
        }
        validate(payload)?;
        match self {
            Self::Assertion => Ok(Some(payload)),
            Self::Report | Self::Hypothesis => Ok(old),
        }
    }
}

// SAFETY: This crate uniquely owns these prefixed symbols. All arguments and
// results cross by value. Rust enums stay internal to the Rust interface.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_abi() -> i64 {
    1
}

// SAFETY: Unique prefixed symbol, as above.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_calculate(op: i64, a: i64, b: i64) -> i64 {
    Operation::try_from(op)
        .and_then(|operation| operation.calculate(a, b))
        .unwrap_or(INVALID)
}

// SAFETY: Unique prefixed symbol, as above.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_transition(tag: i64, old: i64, payload: i64) -> i64 {
    let previous = (old != EMPTY).then_some(old);
    Turn::try_from(tag)
        .and_then(|turn| turn.transition(previous, payload))
        .map(|next| next.unwrap_or(EMPTY))
        .unwrap_or(INVALID)
}

/// Only the first `size` bytes belong to the expression. No terminator is required.
#[repr(C)]
pub struct ExpressionText {
    pub size: u64,
    pub bytes: [u8; expression::BYTES],
}

/// Return the signed result, MIN for unsupported, MIN+1 for false or MIN+2 for true.
/// Expect the same decisions as the line interface for all single-line expressions.
// SAFETY: Unique prefixed symbol. The C-layout input contains no pointers.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_expression_v1(text: ExpressionText) -> i64 {
    if text.size > text.bytes.len() as u64 {
        return INVALID;
    }
    match expression::evaluate(&text.bytes[..text.size as usize]) {
        Some(expression::Value::Int(n)) => n,
        Some(expression::Value::Bool(false)) => INVALID + 1,
        Some(expression::Value::Bool(true)) => INVALID + 2,
        None => INVALID,
    }
}

#[cfg(test)]
mod tests {
    use super::{ExpressionText, corollary_expression_v1 as evaluate};

    fn text(line: &[u8]) -> ExpressionText {
        let mut bytes = [0xff; 1024];
        bytes[..line.len()].copy_from_slice(line);
        ExpressionText {
            size: line.len() as u64,
            bytes,
        }
    }

    #[test]
    fn expression_abi_preserves_signed_integers_and_typed_sentinels() {
        assert_eq!(size_of::<ExpressionText>(), 1032);
        assert_eq!(evaluate(text(b"0 - 1")), -1);
        assert_eq!(evaluate(text(b"1 - 1")), 0);
        assert_eq!(evaluate(text(b"1?")), 1);
        assert_eq!(evaluate(text(b"2/3")), i64::MIN);
        assert_eq!(evaluate(text(b"false?")), i64::MIN + 1);
        assert_eq!(evaluate(text(b"not false")), i64::MIN + 2);
        assert_eq!(
            evaluate(text(("not ".repeat(255) + "true").as_bytes())),
            i64::MIN + 1
        );
    }

    #[test]
    fn expression_abi_checks_length_and_rejects_framing_bytes() {
        for size in [0, 1025, u64::MAX] {
            assert_eq!(
                evaluate(ExpressionText {
                    size,
                    ..text(b"1+1")
                }),
                i64::MIN
            );
        }
        for row in [
            b"1+1\n" as &[u8],
            b"1+1\r",
            b"1\r+2",
            b"2\n+2",
            b"1+1\0",
            b"1+1\xff",
        ] {
            assert_eq!(evaluate(text(row)), i64::MIN);
        }
    }
}
