//! Resolve competing links before choosing an owner. Even identical numbers
//! remain different claims when they depend on different observations.
use crate::{
    Span,
    adjudication::{self as judge, Binding, Branch, Hypothesis, Limits, Revision, Specialist},
    conditional::{self, Decision},
    conversion::{self, Measurement, OwnerId, OwnerRef, Ratio},
    mixed_inputs::Reading,
};

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Claim {
    pub person: Span,
    pub source: Span,
    pub amount: u64,
    pub uses_rate: bool,
}
pub type Answer = [Claim; 2];
pub type Review = judge::Review<usize, Span, Answer>;

/// Check the exact inverse and apply the conditional constructor to a fact
/// slot. Even an always-valid credential checker must not authorize this.
pub fn calculate<R: Copy + Into<Option<Ratio>>>(
    frame: &Reading<R>,
    reverse: usize,
) -> Option<Answer> {
    let rate: Option<Ratio> = frame.rate.into();
    let compute = |i: usize| {
        let person = frame.owners[i];
        let owner = OwnerRef {
            id: OwnerId(i as u32),
            evidence: person,
        };
        let quantity = *frame.amounts.get(i ^ reverse)?;
        let result = conversion::convert(
            Measurement { owner, quantity },
            frame.output,
            rate.as_slice(),
        )
        .ok()?;
        let back = conversion::convert(
            Measurement {
                owner,
                quantity: conversion::Quantity {
                    unit: frame.output,
                    amount: result.amount,
                    ..quantity
                },
            },
            quantity.unit,
            rate.as_slice(),
        )
        .ok()?;
        if back.amount != quantity.amount || back.measurement.owner != owner {
            return None;
        }
        Some(Claim {
            person,
            source: quantity.amount_evidence,
            amount: result.amount,
            uses_rate: !result.path.is_empty(),
        })
    };
    let answer = [compute(0)?, compute(1)?];
    let update: Decision<_, ()> = Decision::ConditionalAnswer(None, Some(answer));
    assert_eq!(conditional::next_fact(None, update, |_, _| true), None);
    Some(answer)
}

pub fn review(frame: &Reading, requests: usize) -> Option<Review> {
    review_by(frame, requests, crate::mixed_inputs::Link::preferred)
}

pub fn review_by<R: Copy + Into<Option<Ratio>>>(
    frame: &Reading<R>,
    requests: usize,
    evidence: impl Fn(&crate::mixed_inputs::Link) -> Option<usize>,
) -> Option<Review> {
    if frame.links.is_empty() || frame.blocked.is_some() {
        return None;
    }
    let pool = frame
        .links
        .iter()
        .map(|link| Binding {
            alternatives: (0..=1)
                .map(|interpretation| Hypothesis {
                    interpretation,
                    reader: Specialist::Structure,
                    lineage: 1,
                    citations: link.spans(),
                    confidence: None,
                })
                .collect(),
        })
        .collect::<Vec<_>>();
    let branches = (0..(1 << pool.len()))
        .map(|bits: usize| Branch {
            inputs: (0..pool.len()).map(|i| (i, (bits >> i) & 1)).collect(),
        })
        .collect::<Vec<_>>();
    Some(judge::bounded_with_evidence(
        &pool,
        &branches,
        Limits {
            proposals: 4,
            nodes: 7,
            requests,
        },
        |branch| {
            let binding = branch.inputs.iter().fold(0, |s, (_, bit)| s ^ bit);
            calculate(frame, binding).ok_or(0)
        },
        |at, _| {
            let link = &frame.links[at];
            Some(Revision {
                at,
                admissible: [evidence(link)?].into(),
                evidence: link.spans(),
            })
        },
        |binding, r| {
            binding
                .alternatives
                .iter()
                .all(|p| p.citations == r.evidence)
        },
    ))
}

pub fn direct(frame: &Reading) -> Option<Answer> {
    if frame.blocked.is_some() || frame.links.is_empty() {
        return None;
    }
    let reverse = frame
        .links
        .iter()
        .try_fold(0, |acc, x| Some(acc ^ x.preferred()?))?;
    calculate(frame, reverse)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        adjudication::Stop,
        conversion::{Quantity, Ratio, UnitId, UnitRef},
        mixed_inputs::{Link, Missing},
    };

    fn at(turn: usize, start: usize) -> Span {
        Span {
            turn,
            start,
            end: start + 1,
        }
    }
    fn pair(turn: usize, index: usize) -> [Span; 2] {
        [at(turn, index), at(turn, index + 4)]
    }
    fn qty(turn: usize, start: usize, amount: u64, unit: u32) -> Quantity {
        Quantity {
            amount,
            amount_evidence: at(turn, start),
            unit: UnitRef {
                id: UnitId(unit),
                evidence: at(turn, start + 1),
            },
        }
    }
    fn example() -> Reading {
        Reading {
            owners: pair(4, 0),
            target: at(5, 1),
            who: 0,
            amounts: [qty(1, 1, 3, 0), qty(2, 1, 27, 1)],
            rate: Ratio {
                left: qty(0, 0, 1, 0),
                right: qty(0, 2, 9, 1),
            },
            output: UnitRef {
                id: UnitId(1),
                evidence: at(5, 0),
            },
            singular_line: 1,
            morphology: vec![2, 3],
            marks: Some([at(1, 0), at(2, 0)]),
            links: vec![
                Link {
                    left: pair(3, 0),
                    right: [at(3, 6), at(3, 2)],
                },
                Link {
                    left: pair(4, 0),
                    right: pair(4, 2),
                },
            ],
            shared: vec![],
            blocked: None,
        }
    }

    #[test]
    fn equal_outputs_still_require_the_right_dependants() {
        let mut f = example();
        let raw = review(&f, 0).unwrap();
        assert_eq!(
            (raw.stop, raw.evaluations, raw.dispute),
            (Stop::Budget, 4, Some(0))
        );
        let partial = review(&f, 1).unwrap();
        assert!(partial.accepted.is_none());
        assert_eq!(partial.dispute, Some(1));
        let full = review(&f, 2).unwrap();
        assert_eq!(full.evaluations, 7);
        assert_eq!(full.excluded.len(), 3);
        assert_eq!(full.accepted, direct(&f));
        let claims = full.accepted.unwrap();
        assert_eq!(claims.map(|c| c.amount), [27, 27]);
        assert_eq!(claims.map(|c| c.source.turn), [2, 1]);
        f.amounts[0].amount += 1;
        let next = review(&f, 2).unwrap().accepted.unwrap();
        assert_eq!(next[0], claims[0]);
        assert_eq!(next[1].amount, 36);
        f.rate.right.amount += 1;
        let edited = review(&f, 2).unwrap().accepted.unwrap();
        assert_eq!(edited[0], claims[0]);
        assert_eq!(edited[1].amount, 40);
    }

    #[test]
    fn incomplete_or_grouped_assignments_cannot_leak_through() {
        let mut f = example();
        f.blocked = Some(Missing::Scope(at(0, 4), 11));
        assert!(direct(&f).is_none() && review(&f, 2).is_none());
        f.blocked = None;
        f.links[1].right = pair(4, 6);
        let unresolved = review(&f, 2).unwrap();
        assert_eq!(unresolved.stop, Stop::NoEvidence);
        assert_eq!(unresolved.surviving.len(), 2);
        assert_eq!(unresolved.accepted, None);
        assert_eq!(direct(&f), None);
    }
    #[test]
    fn a_missing_route_never_eliminates_a_competing_owner() {
        let mut f = example();
        f.output.id = UnitId(7);
        let failed = review(&f, 2).unwrap();
        assert!(failed.accepted.is_none());
        assert!(failed.failed_checks.len() >= 4);
        assert_eq!(direct(&f), None);
    }
}
