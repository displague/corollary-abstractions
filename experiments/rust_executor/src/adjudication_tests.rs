use super::*;

fn proposal(
    value: i32,
    reader: Specialist,
    lineage: u32,
    confidence: Option<u16>,
) -> Hypothesis<i32, &'static str> {
    Hypothesis {
        interpretation: value,
        reader,
        lineage,
        citations: vec!["source"],
        confidence,
    }
}

fn binding(values: &[i32]) -> Binding<i32, &'static str> {
    Binding {
        alternatives: values
            .iter()
            .enumerate()
            .map(|(i, &value)| proposal(value, Specialist::Structure, i as u32, None))
            .collect(),
    }
}

fn branch(inputs: &[(usize, i32)]) -> Branch<i32> {
    Branch {
        inputs: inputs.to_vec(),
    }
}

fn revision(at: usize, values: &[i32]) -> Revision<i32, &'static str> {
    Revision {
        at,
        admissible: values.iter().copied().collect(),
        evidence: vec!["checked premise"],
    }
}

#[test]
fn correlated_readers_do_not_inflate_support() {
    let disputed = Binding {
        alternatives: vec![
            proposal(3, Specialist::Learned, 7, Some(9_999)),
            proposal(3, Specialist::Retrieval, 7, Some(9_999)),
            proposal(3, Specialist::Structure, 9, None),
            proposal(4, Specialist::Mathematics, 7, None),
        ],
    };
    let support = disputed.support();
    assert_eq!(support[&3], BTreeSet::from([7, 9]));
    assert_eq!(support[&4], BTreeSet::from([7]));
    assert_eq!(disputed.alternatives.len(), 4);
}

#[test]
fn exact_disagreement_is_not_settled_by_confidence_or_support_count() {
    let bindings = [Binding {
        alternatives: vec![
            proposal(3, Specialist::Learned, 1, Some(10_000)),
            proposal(3, Specialist::Analogy, 2, Some(10_000)),
            proposal(4, Specialist::Structure, 3, Some(1)),
        ],
    }];
    let branches = [branch(&[(0, 3)]), branch(&[(0, 4)])];
    let review = decide(
        &bindings,
        &branches,
        1,
        |b| Ok(b.inputs[0].1),
        |at, b| {
            assert_eq!(at, 0);
            assert_eq!(b.alternatives, bindings[0].alternatives);
            None
        },
    );
    assert_eq!(review.stop, Stop::NoEvidence);
    assert_eq!(review.accepted, None);
    assert_eq!(review.dispute, Some(0));
    assert_eq!(review.requests, 1);
    assert_eq!(review.evaluations, 2);
}

#[test]
fn equivalent_conditional_answers_need_no_reconsideration() {
    let bindings = [binding(&[-2, 2])];
    let branches = [branch(&[(0, -2)]), branch(&[(0, 2)])];
    let review = decide(
        &bindings,
        &branches,
        0,
        |b| Ok(b.inputs[0].1.pow(2)),
        |_, _| panic!("equivalent answers do not require evidence"),
    );
    assert_eq!(review.stop, Stop::Equivalent);
    assert_eq!(review.accepted, Some(4));
    assert_eq!(review.dispute, None);
    assert_eq!(review.requests, 0);
    assert_eq!(review.evaluations, 2);
}

#[test]
fn distinct_answers_stop_at_the_budget() {
    let bindings = [binding(&[1, 2])];
    let branches = [branch(&[(0, 1)]), branch(&[(0, 2)])];
    let review = decide(
        &bindings,
        &branches,
        0,
        |b| Ok(b.inputs[0].1),
        |_, _| panic!("zero budget"),
    );
    assert_eq!(review.stop, Stop::Budget);
    assert_eq!(review.accepted, None);
    assert_eq!(review.dispute, Some(0));
    assert_eq!(review.requests, 0);
    assert_eq!(review.evaluations, 2);
}

#[test]
fn repeated_state_stops_even_with_remaining_budget() {
    let bindings = [binding(&[1, 2])];
    let branches = [branch(&[(0, 1)]), branch(&[(0, 2)])];
    let review = decide(
        &bindings,
        &branches,
        4,
        |b| Ok(b.inputs[0].1),
        |at, _| Some(revision(at, &[1, 2])),
    );
    assert_eq!(review.stop, Stop::Repeated);
    assert_eq!(review.accepted, None);
    assert_eq!(review.dispute, Some(0));
    assert_eq!(review.requests, 1);
    assert_eq!(review.revisions.len(), 1);
}

#[test]
fn a_checked_premise_can_select_either_supported_answer() {
    let bindings = [binding(&[3, 4])];
    let branches = [branch(&[(0, 3)]), branch(&[(0, 4)])];
    for selected in [3, 4] {
        let review = decide(
            &bindings,
            &branches,
            1,
            |b| Ok(b.inputs[0].1 * 2),
            |at, _| Some(revision(at, &[selected])),
        );
        assert_eq!(review.stop, Stop::Equivalent);
        assert_eq!(review.accepted, Some(selected * 2));
        assert_eq!(review.dispute, None);
        assert_eq!(review.requests, 1);
        assert_eq!(review.revisions, vec![revision(0, &[selected])]);
    }
}

#[test]
fn a_failed_branch_requires_evidence_even_when_another_branch_returns_an_answer() {
    let bindings = [binding(&[1, 2])];
    let branches = [branch(&[(0, 1)]), branch(&[(0, 2)])];
    let execute = |b: &Branch<i32>| {
        if b.inputs[0].1 == 1 { Err(0) } else { Ok(2) }
    };
    let withheld = decide(&bindings, &branches, 1, execute, |_, _| None);
    assert_eq!(withheld.stop, Stop::NoEvidence);
    assert_eq!(withheld.accepted, None);

    let supported = decide(&bindings, &branches, 1, execute, |at, _| {
        Some(revision(at, &[2]))
    });
    assert_eq!(supported.stop, Stop::Equivalent);
    assert_eq!(supported.accepted, Some(2));
}

#[test]
fn revising_the_earliest_dispute_replays_only_its_surviving_consumers() {
    let bindings = [binding(&[1, 2]), binding(&[5]), binding(&[6])];
    let branches = [
        branch(&[(1, 5), (0, 1)]),
        branch(&[(1, 5), (0, 2)]),
        branch(&[(2, 6)]),
    ];
    let mut invocations = BTreeMap::new();
    let review = decide(
        &bindings,
        &branches,
        2,
        |b| {
            *invocations.entry(b.inputs.clone()).or_insert(0) += 1;
            let answer = if b.inputs == branches[1].inputs {
                99
            } else {
                43
            };
            if b.inputs == branches[0].inputs && invocations[&b.inputs] == 1 {
                Err(1)
            } else {
                Ok(answer)
            }
        },
        |at, b| {
            assert_eq!(
                at, 0,
                "resolve the earlier divergent binding before the later failure"
            );
            assert_eq!(b.alternatives, bindings[0].alternatives);
            Some(revision(at, &[1]))
        },
    );
    assert_eq!(review.stop, Stop::Equivalent);
    assert_eq!(review.accepted, Some(43));
    assert_eq!(review.evaluations, 4);
    assert_eq!(invocations[&branches[0].inputs], 2);
    assert_eq!(invocations[&branches[1].inputs], 1);
    assert_eq!(invocations[&branches[2].inputs], 1);
}

#[test]
fn a_missing_premise_targets_the_reported_binding_without_alternatives() {
    let bindings = [binding(&[1]), binding(&[2])];
    let branches = [branch(&[(1, 2), (0, 1)])];
    let review = decide(
        &bindings,
        &branches,
        1,
        |_| Err::<i32, _>(1),
        |at, b| {
            assert_eq!(at, 1);
            assert_eq!(b.alternatives, bindings[1].alternatives);
            None
        },
    );
    assert_eq!(review.stop, Stop::NoEvidence);
    assert_eq!(review.accepted, None);
    assert_eq!(review.dispute, Some(1));
}

#[test]
fn contradictory_revisions_cannot_silently_reinstate_excluded_branches() {
    let bindings = [binding(&[1, 2])];
    let branches = [branch(&[(0, 1)]), branch(&[(0, 2)])];
    let mut requests = 0;
    let review = decide(
        &bindings,
        &branches,
        3,
        |_| Err::<i32, _>(0),
        |at, _| {
            requests += 1;
            Some(revision(at, &[requests]))
        },
    );
    assert_eq!(review.stop, Stop::Invalid);
    assert_eq!(review.accepted, None);
    assert_eq!(review.dispute, Some(0));
    assert_eq!(review.requests, 2);
    assert_eq!(review.revisions, vec![revision(0, &[1]), revision(0, &[2])]);
}

fn assert_invalid_input(bindings: &[Binding<i32, &'static str>], branches: &[Branch<i32>]) {
    let review = decide(
        bindings,
        branches,
        1,
        |_| -> Result<i32, _> {
            panic!("invalid proposal or branch must be detected before execution")
        },
        |_, _| panic!("invalid input must be detected before seeking evidence"),
    );
    assert_eq!(review.stop, Stop::Invalid);
    assert_eq!(review.accepted, None);
    assert_eq!(review.evaluations, 0);
    assert_eq!(review.requests, 0);
}

#[test]
fn invalid_proposals_are_rejected_before_execution() {
    let branches = [branch(&[(0, 1)])];
    assert_invalid_input(&[], &branches);
    assert_invalid_input(&[binding(&[])], &branches);

    let mut missing_citation = binding(&[1]);
    missing_citation.alternatives[0].citations.clear();
    assert_invalid_input(&[missing_citation], &branches);

    let mut bad_confidence = binding(&[1]);
    bad_confidence.alternatives[0].confidence = Some(10_001);
    assert_invalid_input(&[bad_confidence], &branches);
}

#[test]
fn invalid_branches_are_rejected_before_execution() {
    let bindings = [binding(&[1, 2])];
    assert_invalid_input(&bindings, &[branch(&[(0, 1)])]);
    assert_invalid_input(&bindings, &[]);
    assert_invalid_input(&bindings, &[branch(&[])]);
    assert_invalid_input(&bindings, &[branch(&[(0, 1), (0, 2)])]);
    assert_invalid_input(&bindings, &[branch(&[(1, 1)])]);
    assert_invalid_input(&bindings, &[branch(&[(0, 3)])]);
}

#[test]
fn invalid_revision_cannot_target_a_different_binding_or_invent_an_alternative() {
    let bindings = [binding(&[1, 2])];
    let branches = [branch(&[(0, 1)]), branch(&[(0, 2)])];
    let mut uncited = revision(0, &[1]);
    uncited.evidence.clear();
    for invalid in [revision(1, &[3]), revision(0, &[3]), uncited] {
        let review = decide(
            &bindings,
            &branches,
            2,
            |b| Ok(b.inputs[0].1),
            |_, _| Some(invalid.clone()),
        );
        assert_eq!(review.stop, Stop::Invalid);
        assert_eq!(review.accepted, None);
        assert_eq!(review.requests, 1);
        assert!(review.revisions.is_empty());
    }
}

#[test]
fn an_execution_failure_must_point_to_a_declared_dependency() {
    let bindings = [binding(&[1])];
    let branches = [branch(&[(0, 1)])];
    let review = decide(
        &bindings,
        &branches,
        1,
        |_| Err::<i32, _>(1),
        |_, _| panic!("an undeclared dependency must be rejected"),
    );
    assert_eq!(review.stop, Stop::Invalid);
    assert_eq!(review.accepted, None);
    assert_eq!(review.requests, 0);
}

#[test]
fn evidence_can_supply_a_missing_premise_once_without_removing_a_branch() {
    let available = std::cell::Cell::new(false);
    let result = decide(
        &[binding(&[3])],
        &[branch(&[(0, 3)])],
        3,
        |_| if available.get() { Ok(42) } else { Err(0) },
        |at, _| {
            available.set(true);
            Some(revision(at, &[3]))
        },
    );
    assert_eq!((result.evaluations, result.accepted), (2, Some(42)));
}

#[test]
fn contradictory_evidence_cannot_be_hidden_by_an_unrelated_valid_branch() {
    let result = decide(
        &[binding(&[1]), binding(&[3])],
        &[branch(&[(0, 1)]), branch(&[(1, 3)])],
        2,
        |b| if b.inputs[0].0 == 0 { Err(0) } else { Ok(6) },
        |at, _| Some(revision(at, &[])),
    );
    assert_eq!(result.stop, Stop::Invalid);
    assert!(result.accepted.is_none());
}

#[test]
fn unexpanded_sibling_remains_pending_and_cannot_certify_the_first() {
    let bindings = [binding(&[1, 2])];
    let branches = [branch(&[(0, 1)]), branch(&[(0, 2)])];
    for (proposals, nodes, expected) in [(1, 2, vec![0, 1]), (2, 1, vec![1])] {
        let r = bounded(
            &bindings,
            &branches,
            Limits {
                proposals,
                nodes,
                requests: 7,
            },
            |b| Ok(b.inputs[0].1),
            |_, _| panic!("truncated"),
        );
        assert_eq!(r.stop, Stop::Budget);
        assert_eq!(r.pending, expected);
        assert!(r.excluded.is_empty());
        assert!(r.accepted.is_none());
    }
    let r = bounded(
        &bindings,
        &branches,
        Limits {
            proposals: 2,
            nodes: 3,
            requests: 1,
        },
        |b| Ok(b.inputs[0].1),
        |i, _| Some(revision(i, &[2])),
    );
    assert_eq!(r.stop, Stop::Equivalent);
    assert_eq!(r.surviving, vec![1]);
    assert_eq!(r.excluded, vec![(0, 1)]);
    assert!(r.pending.is_empty());
}
