//! Conditional unit conversion for already-bound, positive integer quantities.
//!
//! The caller supplies a compatible set of ratio assertions for one
//! interpretation. Symbols have no lexical meaning in this module. Spans
//! locate the claimed bindings; the caller checks their semantic validity.
//! Conversion never asserts a new fact or chooses between interpretations.

use crate::conditional;
use crate::relation_inputs::Span;
use std::collections::{BTreeMap, BTreeSet, VecDeque};

pub const MAX_RATIOS: usize = 64;
pub const MAX_HOPS: usize = 4;

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub struct UnitId(pub u32);

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct OwnerId(pub u32);

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub struct UnitRef {
    pub id: UnitId,
    pub evidence: Span,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct OwnerRef {
    pub id: OwnerId,
    pub evidence: Span,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub struct Quantity {
    pub amount: u64,
    pub amount_evidence: Span,
    pub unit: UnitRef,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Measurement {
    pub owner: OwnerRef,
    pub quantity: Quantity,
}

/// The two source-addressed quantities describe an equality of measures.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Ratio {
    pub left: Quantity,
    pub right: Quantity,
}

/// Traversal direction is explicit; the original evidence stays intact.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Step {
    pub ratio: Ratio,
    pub inverse: bool,
}

impl Step {
    fn sides(self) -> (Quantity, Quantity) {
        if self.inverse {
            (self.ratio.right, self.ratio.left)
        } else {
            (self.ratio.left, self.ratio.right)
        }
    }
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Conversion {
    pub measurement: Measurement,
    pub target: UnitRef,
    pub amount: u64,
    /// One shortest witness. Other agreeing paths confer no extra confidence.
    pub path: Vec<Step>,
    /// Distinct source assertions checked in the reachable component,
    /// including assertions off the selected path and other agreeing proofs.
    pub checked_ratios: Vec<Ratio>,
}

#[derive(Clone, Debug, Eq, PartialEq)]
pub enum Gap {
    InvalidMeasurement,
    InvalidTarget,
    InvalidRatio(usize),
    MissingRoute {
        from: UnitId,
        to: UnitId,
    },
    /// Two source-addressed derivations assign different factors to one unit.
    Inconsistent {
        unit: UnitId,
        first: Vec<Step>,
        second: Vec<Step>,
    },
    RatioBudget,
    HopBudget {
        unit: UnitId,
    },
    ArithmeticLimit,
    NonIntegral,
    Unrepresentable,
}

fn valid_span(span: Span) -> bool {
    span.start < span.end
}

fn valid_quantity(quantity: Quantity) -> bool {
    quantity.amount > 0
        && valid_span(quantity.amount_evidence)
        && valid_span(quantity.unit.evidence)
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
struct Factor {
    numerator: u128,
    denominator: u128,
}

fn gcd(mut a: u128, mut b: u128) -> u128 {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}

impl Factor {
    const IDENTITY: Self = Self {
        numerator: 1,
        denominator: 1,
    };

    fn reduced(numerator: u64, denominator: u64) -> Self {
        let numerator = u128::from(numerator);
        let denominator = u128::from(denominator);
        let common = gcd(numerator, denominator);
        Self {
            numerator: numerator / common,
            denominator: denominator / common,
        }
    }

    /// Multiply reduced positive fractions, cancelling before multiplying.
    fn times(self, other: Self) -> Option<Self> {
        let a = gcd(self.numerator, other.denominator);
        let b = gcd(other.numerator, self.denominator);
        Some(Self {
            numerator: (self.numerator / a).checked_mul(other.numerator / b)?,
            denominator: (self.denominator / b).checked_mul(other.denominator / a)?,
        })
    }

    fn apply(self, amount: u64) -> Result<u64, Gap> {
        // Because the factor is reduced, an integral result requires the
        // denominator to divide the original amount. If that holds,
        // a numerator outside u64 cannot produce a representable answer.
        if u128::from(amount) % self.denominator != 0 {
            return Err(Gap::NonIntegral);
        }
        let denominator = u64::try_from(self.denominator).map_err(|_| Gap::Unrepresentable)?;
        let numerator = u64::try_from(self.numerator).map_err(|_| Gap::Unrepresentable)?;
        conditional::exact(amount, numerator, denominator).ok_or(Gap::Unrepresentable)
    }
}

#[derive(Clone)]
struct Route {
    factor: Factor,
    steps: Vec<Step>,
}

/// Find an exact conversion, conditional on the supplied bindings and rates.
///
/// Every reachable assertion must agree with the factor assigned to its other
/// endpoint. Even identity and direct answers require that consistency check.
/// If a bound prevents inspecting the reachable component, abstain. A conflict
/// in a disconnected component cannot affect the requested conversion.
/// Repeated assertions with identical side evidence are inspected once, with
/// reversing the presented sides treated as the same assertion.
pub fn convert(
    measurement: Measurement,
    target: UnitRef,
    ratios: &[Ratio],
) -> Result<Conversion, Gap> {
    if !valid_quantity(measurement.quantity) || !valid_span(measurement.owner.evidence) {
        return Err(Gap::InvalidMeasurement);
    }
    if !valid_span(target.evidence) {
        return Err(Gap::InvalidTarget);
    }
    if ratios.len() > MAX_RATIOS {
        return Err(Gap::RatioBudget);
    }

    let mut assertions = BTreeSet::new();
    let mut graph = BTreeMap::<UnitId, Vec<(usize, Step)>>::new();
    for (index, &ratio) in ratios.iter().enumerate() {
        if !valid_quantity(ratio.left) || !valid_quantity(ratio.right) {
            return Err(Gap::InvalidRatio(index));
        }
        let key = (ratio.left.min(ratio.right), ratio.left.max(ratio.right));
        if !assertions.insert(key) {
            continue;
        }
        graph.entry(ratio.left.unit.id).or_default().push((
            index,
            Step {
                ratio,
                inverse: false,
            },
        ));
        graph.entry(ratio.right.unit.id).or_default().push((
            index,
            Step {
                ratio,
                inverse: true,
            },
        ));
    }

    let start = measurement.quantity.unit.id;
    let mut routes = BTreeMap::from([(
        start,
        Route {
            factor: Factor::IDENTITY,
            steps: Vec::new(),
        },
    )]);
    let mut queue = VecDeque::from([start]);
    let mut checked = BTreeSet::new();
    let mut checked_ratios = Vec::new();

    // Breadth first traversal fixes a shortest witness for each unit.
    // Checking each undirected edge once against these potentials suffices:
    // its reverse is the reciprocal, and every route uses consistent edges.
    while let Some(unit) = queue.pop_front() {
        let route = routes[&unit].clone();
        for &(index, step) in graph.get(&unit).into_iter().flatten() {
            if !checked.insert(index) {
                continue;
            }
            let (from, to) = step.sides();
            let next = to.unit.id;
            if !routes.contains_key(&next) && route.steps.len() == MAX_HOPS {
                return Err(Gap::HopBudget { unit: next });
            }
            let factor = route
                .factor
                .times(Factor::reduced(to.amount, from.amount))
                .ok_or(Gap::ArithmeticLimit)?;
            let mut steps = route.steps.clone();
            steps.push(step);
            if let Some(known) = routes.get(&next) {
                if known.factor != factor {
                    return Err(Gap::Inconsistent {
                        unit: next,
                        first: known.steps.clone(),
                        second: steps,
                    });
                }
            } else {
                routes.insert(next, Route { factor, steps });
                queue.push_back(next);
            }
            checked_ratios.push(step.ratio);
        }
    }

    let route = routes.remove(&target.id).ok_or(Gap::MissingRoute {
        from: start,
        to: target.id,
    })?;
    Ok(Conversion {
        measurement,
        target,
        amount: route.factor.apply(measurement.quantity.amount)?,
        path: route.steps,
        checked_ratios,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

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

    fn ratio(turn: usize, left: (u32, u64), right: (u32, u64)) -> Ratio {
        Ratio {
            left: quantity(left.0, left.1, turn, 0),
            right: quantity(right.0, right.1, turn, 2),
        }
    }

    fn measurement(owner: u32, id: u32, amount: u64) -> Measurement {
        Measurement {
            owner: OwnerRef {
                id: OwnerId(owner),
                evidence: span(100, 0),
            },
            quantity: quantity(id, amount, 100, 1),
        }
    }

    fn target(id: u32) -> UnitRef {
        unit(id, 101, 0)
    }

    #[test]
    fn identity_keeps_both_unit_references_and_owner() {
        let measured = measurement(9, 1, 7);
        let result = convert(measured, target(1), &[]).unwrap();
        assert_eq!(result.amount, 7);
        assert_eq!(result.measurement, measured);
        assert_eq!(result.target, target(1));
        assert!(result.path.is_empty());
        assert!(result.checked_ratios.is_empty());
    }

    #[test]
    fn direct_and_inverse_match_the_executable_relation() {
        let rate = ratio(1, (1, 3), (2, 5));
        for (id, to, amount, expected, inverse) in [(1, 2, 12, 20, false), (2, 1, 20, 12, true)] {
            let result = convert(measurement(9, id, amount), target(to), &[rate]).unwrap();
            assert_eq!(result.amount, expected);
            assert_eq!(
                result.path,
                vec![Step {
                    ratio: rate,
                    inverse
                }]
            );
            let (from, to) = result.path[0].sides();
            assert!(conditional::verifies(
                amount,
                to.amount,
                from.amount,
                result.amount
            ));
        }
    }

    #[test]
    fn intermediate_fractions_are_never_rounded() {
        let rates = [ratio(1, (1, 2), (2, 3)), ratio(2, (3, 2), (2, 3))];
        let result = convert(measurement(9, 1, 1), target(3), &rates).unwrap();
        assert_eq!(result.amount, 1);
        assert_eq!(result.path.len(), 2);
        assert!(!result.path[0].inverse);
        assert!(result.path[1].inverse);
        assert_eq!(
            convert(measurement(9, 1, 1), target(2), &rates),
            Err(Gap::NonIntegral)
        );
    }

    #[test]
    fn agreeing_cycle_preserves_distinct_evidence_without_duplicate_assertions() {
        let first = ratio(1, (1, 2), (2, 3));
        let second = ratio(2, (2, 3), (3, 5));
        let direct = ratio(3, (1, 2), (3, 5));
        let parallel = ratio(4, (1, 4), (3, 10));
        let reversed = Ratio {
            left: first.right,
            right: first.left,
        };
        let rates = [first, second, direct, parallel, first, reversed];
        let result = convert(measurement(9, 1, 8), target(3), &rates).unwrap();
        assert_eq!(result.amount, 20);
        assert_eq!(
            result.path,
            vec![Step {
                ratio: direct,
                inverse: false
            }]
        );
        assert_eq!(result.checked_ratios.len(), 4);
        for rate in [first, second, direct, parallel] {
            assert!(result.checked_ratios.contains(&rate));
        }
    }

    #[test]
    fn inconsistent_cycle_returns_both_witnesses_even_for_direct_request() {
        let first = ratio(1, (1, 2), (2, 3));
        let second = ratio(2, (2, 3), (3, 5));
        let conflict = ratio(3, (1, 2), (3, 7));
        let rates = [first, second, conflict];
        let Err(Gap::Inconsistent {
            unit,
            first: a,
            second: b,
        }) = convert(measurement(9, 1, 8), target(2), &rates)
        else {
            panic!("expected disagreement");
        };
        assert_eq!(unit, UnitId(3));
        assert_eq!(
            a,
            vec![Step {
                ratio: conflict,
                inverse: false
            }]
        );
        assert_eq!(
            b,
            vec![
                Step {
                    ratio: first,
                    inverse: false
                },
                Step {
                    ratio: second,
                    inverse: false
                },
            ]
        );
    }

    #[test]
    fn conflicting_parallel_and_self_edges_also_abstain() {
        let a = ratio(1, (1, 2), (2, 3));
        let b = ratio(2, (1, 2), (2, 4));
        let self_edge = ratio(3, (1, 1), (1, 2));
        for rates in [&[a, b][..], &[self_edge][..]] {
            assert!(matches!(
                convert(measurement(9, 1, 6), target(1), rates),
                Err(Gap::Inconsistent { .. })
            ));
        }
    }

    #[test]
    fn missing_route_is_distinct_from_disagreement() {
        let unrelated = ratio(1, (7, 1), (7, 2));
        assert_eq!(
            convert(measurement(9, 1, 6), target(2), &[unrelated]),
            Err(Gap::MissingRoute {
                from: UnitId(1),
                to: UnitId(2)
            })
        );
        assert_eq!(
            convert(measurement(9, 1, 6), target(1), &[unrelated])
                .unwrap()
                .amount,
            6
        );
    }

    #[test]
    fn a_bound_never_certifies_partial_consistency() {
        let repeated = ratio(1, (1, 1), (2, 1));
        assert_eq!(
            convert(measurement(9, 1, 6), target(2), &[repeated; MAX_RATIOS + 1]),
            Err(Gap::RatioBudget)
        );
        let chain: Vec<_> = (0..=MAX_HOPS as u32)
            .map(|id| ratio(id as usize, (id, 1), (id + 1, 1)))
            .collect();
        assert_eq!(
            convert(measurement(9, 0, 6), target(1), &chain),
            Err(Gap::HopBudget {
                unit: UnitId(MAX_HOPS as u32 + 1)
            })
        );
        let result = convert(
            measurement(9, 0, 6),
            target(MAX_HOPS as u32),
            &chain[..MAX_HOPS],
        )
        .unwrap();
        assert_eq!(result.path.len(), MAX_HOPS);
    }

    #[test]
    fn arithmetic_handles_large_factors_by_cancellation_or_abstention() {
        let max = u64::MAX;
        let rates = [
            ratio(1, (1, 1), (2, max)),
            ratio(2, (2, 1), (3, max)),
            ratio(3, (3, max), (4, 1)),
            ratio(4, (4, max), (5, 1)),
        ];
        assert_eq!(
            convert(measurement(9, 1, max), target(5), &rates)
                .unwrap()
                .amount,
            max
        );
        assert_eq!(
            convert(measurement(9, 1, max), target(2), &rates),
            Err(Gap::Unrepresentable)
        );
        let overflow = ratio(3, (3, 1), (4, max));
        assert_eq!(
            convert(
                measurement(9, 1, 1),
                target(4),
                &[rates[0], rates[1], overflow]
            ),
            Err(Gap::ArithmeticLimit)
        );
    }

    #[test]
    fn zero_amounts_and_empty_evidence_are_invalid() {
        assert_eq!(
            convert(measurement(9, 1, 0), target(2), &[]),
            Err(Gap::InvalidMeasurement)
        );
        let zero = ratio(1, (1, 0), (2, 1));
        assert_eq!(
            convert(measurement(9, 1, 6), target(2), &[zero]),
            Err(Gap::InvalidRatio(0))
        );
        let mut missing = ratio(1, (1, 2), (2, 1));
        missing.right.unit.evidence.end = missing.right.unit.evidence.start;
        assert_eq!(
            convert(measurement(9, 1, 6), target(2), &[missing]),
            Err(Gap::InvalidRatio(0))
        );
    }

    #[test]
    fn equal_answers_keep_distinct_owner_and_binding_witnesses() {
        let rate = ratio(1, (1, 2), (2, 3));
        let first = measurement(9, 1, 4);
        let second = measurement(10, 1, 4);
        let mut other_binding = first;
        other_binding.quantity.amount_evidence = span(102, 0);
        let results = [first, second, other_binding]
            .map(|quantity| convert(quantity, target(2), &[rate]).unwrap());
        assert!(results.iter().all(|result| result.amount == 6));
        assert_ne!(results[0], results[1]);
        assert_ne!(results[0], results[2]);
    }
}
