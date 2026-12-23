use crate::conversion::{
    Gap, Measurement, OwnerId, OwnerRef, Quantity, Ratio, Step, UnitId, UnitRef, convert,
};
use crate::relation_inputs::Span;

fn span(turn: usize, start: usize) -> Span {
    Span {
        turn,
        start,
        end: start + 1,
    }
}

fn unit(id: u32, turn: usize, start: usize) -> UnitRef {
    UnitRef {
        id: UnitId(id),
        evidence: span(turn, start),
    }
}

fn quantity(id: u32, amount: u64, turn: usize, start: usize) -> Quantity {
    Quantity {
        amount,
        amount_evidence: span(turn, start),
        unit: unit(id, turn, start + 1),
    }
}

fn ratio(turn: usize, left: (u32, u64), right: (u32, u64), reverse: bool) -> Ratio {
    let left = quantity(left.0, left.1, turn, 0);
    let right = quantity(right.0, right.1, turn, 2);
    if reverse {
        Ratio {
            left: right,
            right: left,
        }
    } else {
        Ratio { left, right }
    }
}

fn measurement(owner: u32, from: u32, amount: u64) -> Measurement {
    Measurement {
        owner: OwnerRef {
            id: OwnerId(owner),
            evidence: span(3, 0),
        },
        quantity: quantity(from, amount, 3, 1),
    }
}

// Independent finite relation: enumerate a natural answer satisfying exact
// cross multiplication. The bound is complete on this test domain, because
// amount <= 8 and each hop multiplies by a factor <= 4.
fn enumerated_answer(amount: u64, a: u64, b: u64, c: u64, d: u64) -> Option<u64> {
    let mut answers = (1..=128).filter(|&answer| answer * a * c == amount * b * d);
    let answer = answers.next();
    assert_eq!(answers.next(), None);
    answer
}

#[test]
fn differential_two_hops_against_enumerated_cross_products() {
    let mut total = 0;
    let mut successful = 0;
    let mut failed = 0;
    let mut fractional_success = 0;
    let mut fractional_failure = 0;
    for a in 1..=4 {
        for b in 1..=4 {
            for c in 1..=4 {
                for d in 1..=4 {
                    for reverse_first in [false, true] {
                        for reverse_second in [false, true] {
                            let first = ratio(1, (1, a), (2, b), reverse_first);
                            let second = ratio(2, (2, c), (3, d), reverse_second);
                            for backward in [false, true] {
                                let (from, to, divisor1, rate1, divisor2, rate2, path) = if backward
                                {
                                    (
                                        3,
                                        1,
                                        d,
                                        c,
                                        b,
                                        a,
                                        [
                                            Step {
                                                ratio: second,
                                                inverse: !reverse_second,
                                            },
                                            Step {
                                                ratio: first,
                                                inverse: !reverse_first,
                                            },
                                        ],
                                    )
                                } else {
                                    (
                                        1,
                                        3,
                                        a,
                                        b,
                                        c,
                                        d,
                                        [
                                            Step {
                                                ratio: first,
                                                inverse: reverse_first,
                                            },
                                            Step {
                                                ratio: second,
                                                inverse: reverse_second,
                                            },
                                        ],
                                    )
                                };
                                let target = unit(to, 4, 0);
                                for amount in 1..=8 {
                                    let answer =
                                        enumerated_answer(amount, divisor1, rate1, divisor2, rate2);
                                    let fractional = amount * rate1 % divisor1 != 0;
                                    let measurements =
                                        [9, 10].map(|owner| measurement(owner, from, amount));
                                    let results = measurements.map(|measurement| {
                                        convert(measurement, target, &[first, second])
                                    });
                                    total += results.len();
                                    match answer {
                                        Some(expected) => {
                                            let [left, right] = results.map(Result::unwrap);
                                            assert_eq!(left.amount, expected);
                                            assert_eq!(right.amount, expected);
                                            assert_eq!(left.measurement, measurements[0]);
                                            assert_eq!(right.measurement, measurements[1]);
                                            assert_eq!(left.target, target);
                                            assert_eq!(right.target, target);
                                            assert_eq!(left.path, path);
                                            assert_eq!(right.path, path);
                                            assert_eq!(left.checked_ratios.len(), 2);
                                            assert!(left.checked_ratios.contains(&first));
                                            assert!(left.checked_ratios.contains(&second));
                                            assert_ne!(left, right);
                                            successful += 2;
                                            if fractional {
                                                fractional_success += 2;
                                            }
                                        }
                                        None => {
                                            assert_eq!(
                                                results,
                                                [Err(Gap::NonIntegral), Err(Gap::NonIntegral)]
                                            );
                                            failed += 2;
                                            if fractional {
                                                fractional_failure += 2;
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    assert_eq!(total, 32_768);
    assert_eq!(total, successful + failed);
    assert!(fractional_success > 0 && fractional_failure > 0);
    println!(
        "{total} conversions, {successful} exact, {failed} nonintegral,          {fractional_success} exact through fractional intermediate,          {fractional_failure} nonintegral through fractional intermediate"
    );
}
