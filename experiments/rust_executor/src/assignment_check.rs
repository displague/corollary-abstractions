//! Finite counterparts of the Lean and AnTT assignment lemmas.
use crate::Span;
use crate::conversion::{Quantity, Ratio, UnitId, UnitRef};
use crate::mixed_inputs::Reading;
use crate::mixed_reasoning::{Claim, calculate};

fn at(turn: usize, start: usize) -> Span {
    Span {
        turn,
        start,
        end: start + 1,
    }
}

fn quantity(turn: usize, start: usize, amount: u64, unit_id: u32) -> Quantity {
    Quantity {
        amount,
        amount_evidence: at(turn, start),
        unit: UnitRef {
            id: UnitId(unit_id),
            evidence: at(turn, start + 1),
        },
    }
}

fn fixture(r: u64, a: u64, b: u64, mode: usize) -> Reading<Option<Ratio>> {
    Reading {
        target: at(5, 1),
        who: 0,
        owners: [at(4, 0), at(4, 4)],
        amounts: [
            quantity(1, 1, a, 1 - (mode as u32 & 1)),
            quantity(2, 1, b, 1 - ((mode as u32 >> 1) & 1)),
        ],
        rate: Some(Ratio {
            left: quantity(0, 0, 1, 0),
            right: quantity(0, 2, r, 1),
        }),
        output: UnitRef {
            id: UnitId(1),
            evidence: at(5, 0),
        },
        singular_line: 1,
        morphology: vec![],
        marks: None,
        links: vec![],
        shared: vec![],
        blocked: None,
    }
}

fn payload(claim: Claim) -> (Span, u64, bool) {
    (claim.source, claim.amount, claim.uses_rate)
}

#[test]
fn edits_follow_measurements_through_either_assignment() {
    let mut assignments = 0;
    let mut equal_values = 0;
    let mut edits = 0;
    let mut rate_edits = 0;
    for r in [1, 2, 3, 9] {
        for a in 1..=6 {
            for b in 1..=6 {
                for mode in 0..4 {
                    let frame = fixture(r, a, b, mode);
                    let no_rate = Reading {
                        rate: None::<Ratio>,
                        ..frame.clone()
                    };
                    for reverse in [0, 1] {
                        let no_claim = calculate(&no_rate, reverse);
                        if mode == 0 {
                            assert_eq!(no_claim, calculate(&frame, reverse))
                        } else {
                            assert!(no_claim.is_none())
                        }
                    }
                    let original = [calculate(&frame, 0).unwrap(), calculate(&frame, 1).unwrap()];
                    for reverse in 0..2 {
                        let claims = original[reverse];
                        let opposite = original[1 - reverse];
                        assert_ne!(claims, opposite);
                        if claims[0].amount == claims[1].amount {
                            equal_values += 1;
                        }
                        for owner in 0..2 {
                            let index = owner ^ reverse;
                            let source = frame.amounts[index];
                            let uses_rate = mode & (1 << index) != 0;
                            let factor = if uses_rate { r } else { 1 };
                            let expected = Claim {
                                person: frame.owners[owner],
                                source: source.amount_evidence,
                                amount: source.amount * factor,
                                uses_rate,
                            };
                            assert_eq!(claims[owner], expected);
                            assert_eq!(payload(claims[owner]), payload(opposite[1 - owner]));
                            assert_eq!(claims[owner].amount / factor, source.amount);
                        }
                        assert_eq!(
                            claims[0].amount + claims[1].amount,
                            opposite[0].amount + opposite[1].amount
                        );
                        assignments += 1;
                        let mut updated_rate = frame.clone();
                        updated_rate.rate.as_mut().unwrap().right.amount += 1;
                        let changed = calculate(&updated_rate, reverse).unwrap();
                        for owner in 0..2 {
                            let delta = if claims[owner].uses_rate {
                                frame.amounts[owner ^ reverse].amount
                            } else {
                                0
                            };
                            assert_eq!(
                                changed[owner],
                                Claim {
                                    amount: claims[owner].amount + delta,
                                    ..claims[owner]
                                }
                            );
                        }
                        rate_edits += 1;
                        for source in 0..2 {
                            let mut updated = frame.clone();
                            updated.amounts[source].amount += 1;
                            let modified = calculate(&updated, reverse).unwrap();
                            let owner = source ^ reverse;
                            let factor = if claims[owner].uses_rate { r } else { 1 };
                            assert_eq!(modified[1 - owner], claims[1 - owner]);
                            assert_eq!(
                                modified[owner],
                                Claim {
                                    amount: claims[owner].amount + factor,
                                    ..claims[owner]
                                }
                            );
                            edits += 1;
                        }
                    }
                }
            }
        }
    }
    assert_eq!(
        (assignments, equal_values, edits, rate_edits),
        (1152, 140, 2304, 1152)
    );
    println!(
        "assignments={assignments}, equal_values={equal_values}, single_source_edits={edits}, rate_edits={rate_edits}"
    );
}
