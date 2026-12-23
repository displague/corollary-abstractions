//! Public-library checks on raw dialogue using the local qualified lexical data.
use corollary_executor::v1::{
    grammar::EWT_TRAIN_PIN as PIN,
    language::Resources,
    session::{Kind, Predicates, Reply, Session},
};
use std::{fs, path::Path};

const RATE: &str = "3 crates yield 12 cups.";
const AMOUNTS: &str = "Amber holds 6 crates and violet holds 9 crates.";
const OWNERS: &str = "Alice has amber and Bob has violet.";
const REVERSED: &str = "Alice has violet and Bob has amber.";
const BOB: &str = "How many cups can Bob receive?";
const ALICE: &str = "How many cups can Alice receive?";

fn resources() -> (Resources, Predicates) {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    let text =
        fs::read_to_string(root.join("../../data_sources/archives/ewt/en_ewt-ud-train.conllu"))
            .unwrap();
    (
        Resources::from_pinned_conllu(PIN, &text).unwrap(),
        Predicates::load(&root.join("target/release/ordinary-lexicon.tsv")).unwrap(),
    )
}

fn introduce(session: &mut Session<'_>, rate: &str, amounts: &str, owners: &str) {
    for line in [rate, amounts, owners] {
        let reply = session.reply(line).unwrap();
        assert_eq!(reply.kind, Kind::Observe, "{line}: {reply:?}");
        assert!(reply.readings.is_empty());
    }
}

fn answer(session: &Session<'_>, reply: &Reply, name: &str, label: &str, value: u64) {
    assert_eq!(reply.kind, Kind::Answer, "{reply:?}");
    assert_eq!(reply.readings.len(), 1);
    let reading = &reply.readings[0];
    let selected = &reading.answer.both[reading.answer.who];
    let turns = session
        .history()
        .iter()
        .map(String::as_str)
        .collect::<Vec<_>>();
    assert_eq!(selected.person.text(&turns), Some(name));
    assert!(
        selected
            .reference
            .text(&turns)
            .unwrap()
            .eq_ignore_ascii_case(label)
    );
    assert_eq!(selected.value, value);
    assert!(reply.json().contains(r#""writes":0"#));
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn conditional_assignments_reversal_and_replay() {
    let (resources, predicates) = resources();
    let mut session = Session::new(&resources, &predicates);
    introduce(&mut session, RATE, AMOUNTS, OWNERS);
    let bob = session.reply(BOB).unwrap();
    answer(&session, &bob, "Bob", "violet", 36);
    let r = &bob.readings[0];
    assert_eq!(r.plans, 2);
    assert!(r.requests > 0);
    assert!(r.exclusions > 0);
    let turns = session
        .history()
        .iter()
        .map(String::as_str)
        .collect::<Vec<_>>();
    assert_eq!(r.scene.divisor.text(&turns), Some("3"));
    assert_eq!(r.scene.output.text(&turns), Some("12"));
    assert_eq!(r.scene.divisor.turn, 0);
    for (name, label, quantity, value) in [("Alice", "Amber", "6", 24), ("Bob", "violet", "9", 36)]
    {
        let a = r
            .answer
            .both
            .iter()
            .find(|a| a.person.text(&turns) == Some(name))
            .unwrap();
        assert_eq!(a.mark.text(&turns), Some(label));
        assert_eq!(a.amount.text(&turns), Some(quantity));
        assert_eq!(a.amount.turn, 1);
        assert_eq!(a.person.turn, 2);
        assert_eq!(a.value, value);
    }
    let alice = session.reply(ALICE).unwrap();
    answer(&session, &alice, "Alice", "amber", 24);
    let mut replay = Session::new(&resources, &predicates);
    for line in [RATE, AMOUNTS, OWNERS] {
        replay.reply(line).unwrap();
    }
    assert_eq!(replay.reply(BOB).unwrap(), bob);
    assert_eq!(replay.reply(ALICE).unwrap(), alice);

    let mut swapped = Session::new(&resources, &predicates);
    introduce(&mut swapped, RATE, AMOUNTS, REVERSED);
    let bob = swapped.reply(BOB).unwrap();
    answer(&swapped, &bob, "Bob", "amber", 24);
    let alice = swapped.reply(ALICE).unwrap();
    answer(&swapped, &alice, "Alice", "violet", 36);
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn equal_consequences_still_require_a_discriminating_choice() {
    let (resources, predicates) = resources();
    let mut session = Session::new(&resources, &predicates);
    introduce(
        &mut session,
        RATE,
        "Amber holds 6 crates and violet holds 6 crates.",
        OWNERS,
    );
    session.reply(REVERSED).unwrap();
    let before = session.reply(BOB).unwrap();
    assert_eq!(before.kind, Kind::Clarify, "{before:?}");
    assert_eq!(before.readings.len(), 2);
    let turns = session
        .history()
        .iter()
        .map(String::as_str)
        .collect::<Vec<_>>();
    let mut labels = before
        .readings
        .iter()
        .map(|r| {
            let a = &r.answer.both[r.answer.who];
            assert_eq!(a.value, 24);
            assert_eq!(a.person.text(&turns), Some("Bob"));
            a.reference.text(&turns).unwrap().to_ascii_lowercase()
        })
        .collect::<Vec<_>>();
    labels.sort();
    assert_eq!(labels, ["amber", "violet"]);
    let wrong = session.reply("green").unwrap();
    assert_ne!(wrong.kind, Kind::Answer);
    assert_eq!(wrong.readings, before.readings);
    let interruption = session.reply("The sky is blue.").unwrap();
    assert_ne!(interruption.kind, Kind::Answer);
    let chosen = session.reply("amber").unwrap();
    answer(&session, &chosen, "Bob", "amber", 24);
    let citation = chosen
        .selected_by
        .expect("choice must cite the distinguishing evidence");
    assert_eq!(citation.turn, 7);
    assert_eq!(
        citation.text(
            &session
                .history()
                .iter()
                .map(String::as_str)
                .collect::<Vec<_>>()
        ),
        Some("amber")
    );
    let alice = session.reply(ALICE).unwrap();
    answer(&session, &alice, "Alice", "violet", 24);
    assert_eq!(alice.selected_by, Some(citation));
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn conditional_assignment_is_consumed_and_reset_discards_history() {
    let (resources, predicates) = resources();
    let mut session = Session::new(&resources, &predicates);
    introduce(&mut session, RATE, AMOUNTS, OWNERS);
    let hypothetical = session
        .reply("If Alice has violet and Bob has amber.")
        .unwrap();
    assert_eq!(hypothetical.kind, Kind::Observe);
    let temporary = session.reply(BOB).unwrap();
    answer(&session, &temporary, "Bob", "amber", 24);
    assert!(temporary.temporary);
    assert!(temporary.cue_line.is_some());
    let actual = session.reply(BOB).unwrap();
    answer(&session, &actual, "Bob", "violet", 36);
    assert!(!actual.temporary);
    let reset = session.reply("reset").unwrap();
    assert_eq!(reset.kind, Kind::Reset);
    assert!(session.history().is_empty());
    assert_eq!(session.reply(BOB).unwrap().kind, Kind::Defer);
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn withhold_when_relevant_reports_or_predicates_are_unresolved() {
    let (resources, predicates) = resources();
    let mut stale = Session::new(&resources, &predicates);
    introduce(&mut stale, RATE, AMOUNTS, OWNERS);
    let initial = stale.reply(BOB).unwrap();
    answer(&stale, &initial, "Bob", "violet", 36);
    stale.reply("Bob has amber.").unwrap();
    assert_ne!(stale.reply(BOB).unwrap().kind, Kind::Answer);

    let mut rejection = Session::new(&resources, &predicates);
    for line in [RATE, AMOUNTS, "Alice rejects amber and Bob rejects violet."] {
        rejection.reply(line).unwrap();
    }
    assert_ne!(rejection.reply(BOB).unwrap().kind, Kind::Answer);
    let mut destruction = Session::new(&resources, &predicates);
    introduce(&mut destruction, RATE, AMOUNTS, OWNERS);
    assert_ne!(
        destruction
            .reply("How many cups can Bob destroy?")
            .unwrap()
            .kind,
        Kind::Answer
    );
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn invalid_inputs_and_turn_bound_do_not_truncate_or_change_history() {
    let (resources, predicates) = resources();
    let mut session = Session::new(&resources, &predicates);
    introduce(&mut session, RATE, AMOUNTS, OWNERS);
    let old = session.history().to_vec();
    for invalid in ["", "\t", "one\ntwo", &"x".repeat(601)] {
        assert!(session.reply(invalid).is_err());
        assert_eq!(session.history(), old);
    }
    for _ in 3..12 {
        session.reply("The sky is blue.").unwrap();
    }
    let full = session.history().to_vec();
    assert!(session.reply(BOB).is_err());
    assert_eq!(session.history(), full);
    assert_eq!(session.reply("reset").unwrap().kind, Kind::Reset);
    assert!(session.history().is_empty());
}
