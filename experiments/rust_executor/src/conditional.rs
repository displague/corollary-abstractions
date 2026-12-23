//! Executable counterparts to the lesson proof contracts.
//!
//! Arithmetic applies to already bound semantic roles in positive natural
//! numbers representable by `u64`. The caller supplies role bindings and
//! assertion authority. The semantic transition concerns one fact slot.
//! Provenance, concurrent updates and multi-fact transactions belong to the
//! calling policy.

/// Compute the unique positive answer for an exact rate with supplied roles.
/// The product of two `u64` values always fits in `u128`.
pub fn exact(amount: u64, output: u64, divisor: u64) -> Option<u64> {
    if amount == 0 || output == 0 || divisor == 0 {
        return None;
    }
    let product = u128::from(amount) * u128::from(output);
    let divisor = u128::from(divisor);
    if product % divisor != 0 {
        return None;
    }
    u64::try_from(product / divisor).ok()
}

/// Check the Lean `Ratio` relation on the supported positive domain.
pub fn verifies(amount: u64, output: u64, divisor: u64, answer: u64) -> bool {
    amount > 0
        && output > 0
        && divisor > 0
        && answer > 0
        && u128::from(answer) * u128::from(divisor) == u128::from(amount) * u128::from(output)
}

/// Authorization evidence claims to cover an exact payload. Constructing this
/// record conveys no authority. The caller must verify the credential against
/// the payload using a trusted authorization policy.
#[derive(Debug, Eq, PartialEq)]
pub struct BoundEvidence<Fact, Credential> {
    pub payload: Fact,
    pub credential: Credential,
}

/// The five `Decision` constructors in `Lib.antt`. The assertion constructor
/// carries a claimed witness that must be checked at the transition boundary.
#[derive(Debug, Eq, PartialEq)]
pub enum Decision<Fact, Credential> {
    Tentative(Fact),
    Dispute(Fact, Fact),
    Clarification(Fact),
    ConditionalAnswer(Fact, Fact),
    AuthorizedAssertion {
        payload: Fact,
        evidence: BoundEvidence<Fact, Credential>,
    },
}

/// Map a decision to the next value of one fact slot. A mismatched payload or
/// rejected credential preserves the old value. The trusted caller supplies
/// the authorization predicate for the exact fact and current context. All
/// four proposal constructors preserve the old value without consulting it.
pub fn next_fact<Fact: Eq, Credential>(
    old: Fact,
    decision: Decision<Fact, Credential>,
    validates: impl FnOnce(&Fact, &Credential) -> bool,
) -> Fact {
    match decision {
        Decision::AuthorizedAssertion { payload, evidence }
            if payload == evidence.payload && validates(&payload, &evidence.credential) =>
        {
            payload
        }
        _ => old,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn small_domain_agrees_with_enumerated_positive_relation() {
        // Any positive solution with these operands is at most 144. Search
        // the whole answer domain using repeated addition to evaluate Ratio.
        for amount in 0..=12 {
            for output in 0..=12 {
                for divisor in 0..=12 {
                    let mut expected = None;
                    for answer in 0..=144 {
                        let left = (0..divisor).map(|_| answer).sum::<u64>();
                        let right = (0..output).map(|_| amount).sum::<u64>();
                        let relation =
                            amount > 0 && output > 0 && divisor > 0 && answer > 0 && left == right;
                        assert_eq!(verifies(amount, output, divisor, answer), relation);
                        if relation {
                            assert_eq!(expected, None, "the positive answer must be unique");
                            expected = Some(answer);
                        }
                    }
                    assert_eq!(exact(amount, output, divisor), expected);
                    if let Some(answer) = expected {
                        assert_eq!(exact(answer, divisor, output), Some(amount));
                    }
                }
            }
        }
    }

    #[test]
    fn transfer_requires_correctly_bound_roles() {
        assert_eq!(exact(6, 4, 3), Some(8));
        assert!(verifies(6, 4, 3, 8));
        assert!(!verifies(3, 4, 3, 8));
        assert!(!verifies(3, 4, 6, 8));
        assert!(!verifies(6, 4, 3, 7));
        assert!(!verifies(6, 4, 3, 9));
        assert_eq!(exact(6, 4, 5), None);
        assert!(!verifies(6, 4, 5, 4));
    }

    #[test]
    fn full_width_products_and_unrepresentable_results() {
        let max = u64::MAX;
        assert_eq!(exact(max, max, max), Some(max));
        assert!(verifies(max, max, max, max));
        assert_eq!(exact(max, 2, 2), Some(max));
        assert!(verifies(max, 2, 2, max));
        assert_eq!(exact(max, max, 1), None);
        assert_eq!(exact(max, max, max - 1), None);
        assert!(!verifies(max, max, max, max - 1));
        assert_eq!(exact(max, 1, 0), None);
        assert_eq!(exact(0, max, max), None);
        assert_eq!(exact(max, 0, max), None);
        assert!(!verifies(max, 0, max, 0));
        assert!(!verifies(0, max, 0, max));
        assert!(!verifies(max, max, 0, max));

        // Wrapping either side of Ratio to u64 can make these false
        // equations appear true. Both products must be widened first.
        let half_plus_one = (1_u64 << 63) + 1;
        assert_eq!(exact(half_plus_one, 2, 1), None);
        assert!(!verifies(half_plus_one, 2, 1, 2));
        assert!(!verifies(2, 1, half_plus_one, 2));
    }

    #[test]
    fn proposal_transition_matches_all_four_no_write_contracts() {
        for old in 0..=4 {
            for proposal in 0..=4 {
                for other in 0..=4 {
                    let decisions: [Decision<_, ()>; 4] = [
                        Decision::Tentative(proposal),
                        Decision::Dispute(proposal, other),
                        Decision::Clarification(proposal),
                        Decision::ConditionalAnswer(other, proposal),
                    ];
                    for decision in decisions {
                        assert_eq!(
                            next_fact(old, decision, |_, _| panic!(
                                "proposal reached authorization"
                            )),
                            old
                        );
                    }
                }
            }
        }
    }

    #[test]
    fn assertion_transition_requires_matching_payload_and_trusted_evidence() {
        // The toy authority in this test recognizes one credential per fact.
        // It is deliberately external to Decision and BoundEvidence.
        for old in 0..=4 {
            for payload in 0..=4 {
                for evidence_payload in 0..=4 {
                    for credential in [None, Some(10), Some(11), Some(12), Some(13), Some(14)] {
                        let expected =
                            if payload == evidence_payload && credential == Some(10 + payload) {
                                payload
                            } else {
                                old
                            };
                        let decision = Decision::AuthorizedAssertion {
                            payload,
                            evidence: BoundEvidence {
                                payload: evidence_payload,
                                credential,
                            },
                        };
                        assert_eq!(
                            next_fact(old, decision, |fact, token| *token == Some(10 + fact)),
                            expected
                        );
                    }
                }
            }
        }
    }

    #[test]
    fn mismatched_evidence_is_rejected_before_authority_is_consulted() {
        let decision = Decision::AuthorizedAssertion {
            payload: String::from("new fact"),
            evidence: BoundEvidence {
                payload: String::from("different fact"),
                credential: (),
            },
        };
        assert_eq!(
            next_fact(String::from("old fact"), decision, |_, _| panic!(
                "different payload"
            )),
            "old fact"
        );
    }
}
