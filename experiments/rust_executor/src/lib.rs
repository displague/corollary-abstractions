//! Deterministic execution of one arithmetic operation or one classified fact update.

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

// SAFETY: This crate is the unique owner of the three prefixed symbols in its library.
// Only scalar i64 values cross the ABI. Rust enums stay internal to the Rust interface.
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
