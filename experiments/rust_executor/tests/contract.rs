use corollary_executor::{
    Error, Operation, Turn, corollary_abi, corollary_calculate as calc,
    corollary_transition as step,
};

const MAX: i64 = 99_999_999;
const ERROR: i64 = i64::MIN;

#[test]
fn version_and_signed_arithmetic() {
    assert_eq!(corollary_abi(), 1);
    assert_eq!(calc(0, MAX, MAX), 199_999_998);
    assert_eq!(calc(1, 0, MAX), -99_999_999);
    assert_eq!(calc(1, 5, 6), -1);
    assert_eq!(calc(1, 6, 5), 1);
    assert_eq!(calc(2, MAX, MAX), 9_999_999_800_000_001);
    assert_eq!(calc(2, MAX, 0), 0);
    assert_eq!(calc(3, MAX, MAX), 1);
}

#[test]
fn division_is_exact_and_directional() {
    assert_eq!(Operation::Divide.calculate(0, 0), Err(Error::ZeroDivisor));
    assert_eq!(Operation::Divide.calculate(2, 4), Err(Error::NonIntegral));
    for a in 0..=64 {
        for b in 0..=64 {
            // Independent small-domain check by searching for a multiplication witness.
            let witness = (0..=64).find(|q| b > 0 && q * b == a);
            assert_eq!(calc(3, a, b), witness.unwrap_or(ERROR));
        }
    }
}

#[test]
fn facts_are_only_written_on_approved_assertion() {
    let mut wrong_keep = 0;
    let mut wrong_overwrite = 0;
    for old in [-1, 0, 1, 5, MAX] {
        for payload in [0, 1, 8, MAX] {
            assert_eq!(step(0, old, payload), payload);
            assert_eq!(step(1, old, payload), old);
            assert_eq!(step(2, old, payload), old);
            if old != payload {
                wrong_keep += 1;
                wrong_overwrite += 2;
            }
        }
    }
    assert_eq!((wrong_keep, wrong_overwrite), (17, 34));
    assert_eq!(Turn::Report.transition(None, 12), Ok(None));
    assert_eq!(Turn::Assertion.transition(None, 0), Ok(Some(0)));
    assert_eq!(Turn::Hypothesis.transition(Some(5), 8), Ok(Some(5)));
}

#[test]
fn invalid_codes_fail_without_truncating_to_a_smaller_tag() {
    assert_eq!(Operation::try_from(4), Err(Error::UnknownOperation));
    assert_eq!(Turn::try_from(3), Err(Error::UnknownTurn));
    assert_eq!(step(3, 5, 8), ERROR);
    for invalid in [ERROR, -1, 4, 256, 1 << 32, i64::MAX] {
        assert_eq!(calc(invalid, 6, 3), ERROR);
        assert_eq!(step(invalid, 5, 8), ERROR);
    }
}

#[test]
fn validate_even_fields_discarded_by_the_operation() {
    assert_eq!(
        Turn::Assertion.transition(Some(-1), 5),
        Err(Error::InvalidLiteral)
    );
    for invalid in [ERROR, -2, -1, MAX + 1, i64::MAX] {
        for op in 0..=3 {
            assert_eq!(calc(op, invalid, 1), ERROR);
            assert_eq!(calc(op, 0, invalid), ERROR);
        }
        for tag in 0..=2 {
            assert_eq!(step(tag, -1, invalid), ERROR);
            if invalid != -1 {
                assert_eq!(step(tag, invalid, 1), ERROR);
            }
        }
    }
}
