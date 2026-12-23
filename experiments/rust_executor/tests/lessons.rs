//! A separate Rust client. No Python, worker or external training corpus.
use corollary_executor::v1::{
    adjudication::Stop,
    conditional::verifies,
    lessons::{Prepared, after_review},
    relation_inputs::{Gap, Span},
};

#[test]
fn real_text_to_both_cited_answers_without_state_authority() {
    let turns = [
        "3 crates yield 12 cups.",
        "Amber holds 6 crates and violet holds 9 crates.",
        "Alice has amber and Bob has violet.",
        "How many cups can Bob receive?",
    ];
    let session = Prepared::parse(&turns).unwrap();
    assert_eq!(session.scene().target.text(&turns), Some("Bob"));
    let before = session.answer(0);
    assert_eq!(before.stop, Stop::Budget);
    assert!(before.accepted.is_none());
    assert_eq!(before.surviving.len(), 2);
    assert_eq!(session.proposals().plans.len(), 2);
    let mut revised = session.answer(1);
    assert_eq!(revised.stop, Stop::Equivalent);
    assert_eq!(revised.excluded.len(), 1);
    assert_eq!(revised.surviving.len(), 1);
    let answer = revised.accepted.as_ref().unwrap();
    assert_eq!(session.ordered().accepted.as_ref(), Some(answer));
    assert_eq!(answer.who, 1);
    for (assignment, (person, amount, total)) in answer
        .both
        .iter()
        .zip([("Alice", "6", 24), ("Bob", "9", 36)])
    {
        assert_eq!(assignment.person.text(&turns), Some(person));
        assert_eq!(assignment.amount.text(&turns), Some(amount));
        assert_eq!(assignment.value, total);
        assert!(verifies(amount.parse().unwrap(), 12, 3, total));
    }
    for old in [None, Some(42)] {
        assert_eq!(after_review(old, &before), old);
        assert_eq!(after_review(old, &revised), old);
    }
    revised.accepted.as_mut().unwrap().who = usize::MAX;
    assert_eq!(after_review(Some(42), &revised), Some(42));
    assert_eq!(session.answer(0).surviving, before.surviving);
}

#[test]
fn missing_lesson_and_stale_addresses_are_not_permission_to_guess() {
    let mut turns = [
        "3 crates yield 12 cups.",
        "Amber holds 6 crates and violet holds 9 crates.",
        "Alice has amber and Bob has zim.",
        "How many cups can Bob receive?",
    ];
    let Err(Gap::Missing(at)) = Prepared::parse(&turns) else {
        panic!("expected a missing definition")
    };
    assert_eq!(at.text(&turns), Some("zim"));
    turns[2] = "Alice has amber and Bob has violet.";
    let mut scene = Prepared::parse(&turns).unwrap().scene().clone();
    scene.divisor = Span {
        turn: 0,
        start: 0,
        end: usize::MAX,
    };
    assert!(Prepared::new(&scene, &turns).is_none());
}
