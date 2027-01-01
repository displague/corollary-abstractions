//! Public-library checks on raw dialogue using the local qualified lexical data.
use corollary_executor::v1::{
    grammar::EWT_TRAIN_PIN as PIN,
    language::Resources,
    session::{Kind, MAX_CHARS, MAX_TURNS, Predicates, Reply, Session},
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
        Predicates::load(&root.join("target/release/ordinary-senses-v9.tsv")).unwrap(),
    )
}

/// For tests of one older reader and what it refuses. Another reader may still
/// answer the same words in the real session: `story_traps.json` in the
/// session gate keeps those sentences with their true answers (ADR 0234).
fn older_readers() -> (Resources, Predicates) {
    let (resources, predicates) = resources();
    (resources, predicates.without_stories())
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
    for invalid in ["", "\t", "one\ntwo", &"x".repeat(MAX_CHARS + 1)] {
        assert!(session.reply(invalid).is_err());
        assert_eq!(session.history(), old);
    }
    for _ in 3..MAX_TURNS {
        session.reply("The sky is blue.").unwrap();
    }
    let full = session.history().to_vec();
    assert!(session.reply(BOB).is_err());
    assert_eq!(session.history(), full);
    assert_eq!(session.reply("reset").unwrap().kind, Kind::Reset);
    assert!(session.history().is_empty());
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn nominal_links_ellipsis_and_parent_witness_keep_original_sources() {
    let (resources, predicates) = resources();
    let mut session = Session::new(&resources, &predicates);
    introduce(
        &mut session,
        "At the school fair, 4 stamps buy 3 badges.",
        "A blue envelope holds 8 stamps and a gold envelope holds 12 stamps.",
        "Mila has the blue envelope and Omar has the gold one.",
    );
    let original = session.reply("How many badges can Mila get?").unwrap();
    answer(&session, &original, "Mila", "blue", 6);
    let other = session.reply("And Omar?").unwrap();
    answer(&session, &other, "Omar", "gold", 9);
    let r = &other.readings[0];
    assert_eq!(r.scene.target.turn, 4);
    assert_eq!(r.scene.answer_unit.turn, 3);
    assert_eq!(r.predicates, original.readings[0].predicates);
    assert_eq!(r.predicates[0].span.turn, 0);
    assert_eq!(r.predicates[0].parent, Some(2215637));
    assert_eq!(r.predicates.last().unwrap().span.turn, 3);
    assert_ne!(
        session.reply("Did Mila refuse?").unwrap().kind,
        Kind::Answer
    );
    assert_ne!(session.reply("And Mila?").unwrap().kind, Kind::Answer);
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn only_reuse_an_unmodified_warranted_question() {
    let (resources, predicates) = resources();
    for (amounts, expected) in [
        (AMOUNTS, 36),
        ("Amber holds 6 crates and violet holds 6 crates.", 24),
    ] {
        let mut s = Session::new(&resources, &predicates);
        introduce(&mut s, RATE, amounts, OWNERS);
        s.reply(REVERSED).unwrap();
        assert_eq!(s.reply(BOB).unwrap().readings.len(), 2);
        let choice = s.reply("amber").unwrap();
        answer(&s, &choice, "Bob", "amber", 24);
        let other = s.reply("And Alice?").unwrap();
        answer(&s, &other, "Alice", "violet", expected);
        assert_eq!(other.selected_by, choice.selected_by);
    }
    for omitted in 0..3 {
        let mut s = Session::new(&resources, &predicates);
        for (i, line) in [RATE, AMOUNTS, OWNERS].iter().enumerate() {
            if i != omitted {
                s.reply(line).unwrap();
            }
        }
        for q in [BOB, "And Alice?"] {
            assert_ne!(s.reply(q).unwrap().kind, Kind::Answer);
        }
    }
    for interruption in [
        "Bob has amber.",
        "The sky is blue.",
        "reset",
        "Who took it?",
    ] {
        let mut s = Session::new(&resources, &predicates);
        introduce(&mut s, RATE, AMOUNTS, OWNERS);
        assert_eq!(s.reply(BOB).unwrap().kind, Kind::Answer);
        s.reply(interruption).unwrap();
        assert_ne!(s.reply("And Alice?").unwrap().kind, Kind::Answer);
    }
    let mut s = Session::new(&resources, &predicates);
    introduce(&mut s, RATE, AMOUNTS, OWNERS);
    s.reply("If Alice has violet and Bob has amber.").unwrap();
    assert!(s.reply(BOB).unwrap().temporary);
    assert_ne!(s.reply("And Alice?").unwrap().kind, Kind::Answer);
    let actual = s.reply(ALICE).unwrap();
    answer(&s, &actual, "Alice", "amber", 24);
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn implicit_exchanges_and_withdrawals_must_not_leave_stale_numbers() {
    let (resources, predicates) = resources();
    for line in [
        "Now suppose they've actually traded trays with each other.",
        "They swapped.",
        "The report was withdrawn.",
        "The witness recanted.",
    ] {
        let mut s = Session::new(&resources, &predicates);
        introduce(
            &mut s,
            "For the plant exchange, 3 cuttings get you 2 seedlings.",
            "The maple tray has 15 cuttings; the birch tray has 9 cuttings.",
            "Elena took maple, Theo took birch.",
        );
        let q = "How many seedlings can Elena get now?";
        let before = s.reply(q).unwrap();
        answer(&s, &before, "Elena", "maple", 10);
        s.reply(line).unwrap();
        assert_ne!(s.reply(q).unwrap().kind, Kind::Answer, "{line}");
    }
    let mut s = Session::new(&resources, &predicates);
    introduce(
        &mut s,
        "The market exchanges 3 crates for 12 cups.",
        AMOUNTS,
        OWNERS,
    );
    s.reply("The sky is blue.").unwrap();
    let unaffected = s.reply(BOB).unwrap();
    answer(&s, &unaffected, "Bob", "violet", 36);
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn distinguish_quantity_references_from_new_premises() {
    let (resources, predicates) = resources();
    let mut s = Session::new(&resources, &predicates);
    introduce(&mut s, RATE, AMOUNTS, OWNERS);
    let first = s
        .reply("How many cups can Alice make from her crates?")
        .unwrap();
    answer(&s, &first, "Alice", "amber", 24);
    let reference = first.readings[0].input_reference.unwrap();
    let ewt = fs::read_to_string(
        Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("../..")
            .join(PIN.source),
    )
    .unwrap();
    for (line, key, relation) in [
        (reference.lines[0], "from", "case"),
        (reference.lines[1], "her", "nmod:poss"),
    ] {
        let row = ewt
            .lines()
            .nth(line - 1)
            .unwrap()
            .split('\t')
            .collect::<Vec<_>>();
        assert_eq!(row[1].to_lowercase(), key);
        assert_eq!(row[7], relation);
    }
    let second = s.reply("And Bob?").unwrap();
    answer(&s, &second, "Bob", "violet", 36);
    assert_eq!(second.readings[0].input_reference, Some(reference));
    assert!(second.text.contains("Bob uses all 9 crates"));
    assert!(second.json().contains("ewt_lines"));
    for q in [
        "How many cups can Bob make from his pumpkins?",
        "How many cups can Bob make without his crates?",
        "How many cups can Bob make from my crates?",
        "How many cups can Bob make from Alice's crates?",
        "How many cups can Bob make from half his crates?",
        "How many cups can Bob not make from his crates?",
        "How many cups can Bob make if he loses some?",
        "How many cups can Bob destroy from his crates?",
        "How many cups can Bob make from his crates and stock?",
    ] {
        let mut s = Session::new(&resources, &predicates);
        introduce(&mut s, RATE, AMOUNTS, OWNERS);
        assert_ne!(s.reply(q).unwrap().kind, Kind::Answer, "{q}");
    }
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn possessive_evidence_is_load_bearing_but_a_sham_edit_is_not() {
    use corollary_executor::v1::grammar::{CorpusPin, fingerprint};
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    let original = fs::read_to_string(root.join("../..").join(PIN.source)).unwrap();
    let lexicon = Predicates::load(&root.join("target/release/ordinary-senses-v9.tsv")).unwrap();
    // Only this test constructs alternative corpora. No edits to the archive.
    // Keep forms, tags, heads and sentence boundaries, mask one relation.
    for (relation, retained) in [("nmod:poss", false), ("case", false), ("punct", true)] {
        let masked = original.replace(&format!("\t{relation}\t"), "\tdep\t");
        assert_ne!(masked, original);
        let test_pin = CorpusPin {
            source: "counterfactual",
            bytes: masked.len(),
            fnv1a64: fingerprint(masked.as_bytes()),
        };
        let resources = Resources::from_pinned_conllu(test_pin, &masked).unwrap();
        let mut s = Session::new(&resources, &lexicon);
        introduce(
            &mut s,
            "Processing 3 bundles yields 12 sheets.",
            "A stack contains 6 bundles and a pile contains 9 bundles.",
            "Lina has a stack and Oscar has a pile.",
        );
        let opened = s
            .reply("How many sheets could Lina make from her bundles?")
            .unwrap();
        let changed = s.reply("And Oscar?").unwrap();
        if retained {
            answer(&s, &opened, "Lina", "stack", 24);
            answer(&s, &changed, "Oscar", "pile", 36);
        } else {
            assert_ne!(opened.kind, Kind::Answer);
            assert_ne!(changed.kind, Kind::Answer);
        }
        let direct = s.reply("How many sheets could Lina make?").unwrap();
        answer(&s, &direct, "Lina", "stack", 24);
    }
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn prompt_disposition_and_http_contract_share_the_same_session_step() {
    use corollary_executor::v1::adapters::{Client, Prompt};
    let (resources, predicates) = resources();
    let mut client = Client::new(&resources, &predicates);
    let mut direct = Session::new(&resources, &predicates);
    for (text, prompt, status) in [
        ("Blue ideas sleep.", Prompt::Native, "waiting"),
        ("Xyzzy plugh.", Prompt::Native, "refused"),
        ("Hello.", Prompt::Native, "waiting"),
        (RATE, Prompt::Native, "waiting"),
        ("What else?", Prompt::Native, "refused"),
        (AMOUNTS, Prompt::Native, "waiting"),
        (OWNERS, Prompt::Native, "waiting"),
        (REVERSED, Prompt::Native, "waiting"),
        (BOB, Prompt::Native, "waiting"),
        ("amber", Prompt::Native, "conditional"),
        ("And Alice?", Prompt::Native, "conditional"),
        ("reset", Prompt::ResetBoth, "canceled"),
        (ALICE, Prompt::Legacy, "refused"),
    ] {
        assert!(client.turn("").is_err());
        let delivery = client.turn(text).unwrap();
        assert_eq!(delivery.reply(), &direct.reply(text).unwrap());
        assert_eq!(delivery.prompt(), prompt);
        assert_eq!(delivery.http_status(), status);
        let extension = delivery.http_extension();
        assert!(extension.contains(r#""profile":"corollary/ordinary""#));
        assert!(!extension.contains("legacy"));
        assert!(extension.contains(r#""writes":0"#));
        if text == BOB {
            assert_eq!(delivery.reply().readings.len(), 2);
        }
        if text == "And Alice?" {
            answer(&direct, delivery.reply(), "Alice", "violet", 36);
        }
    }
    for _ in 1..MAX_TURNS {
        assert_eq!(client.turn(ALICE).unwrap().prompt(), Prompt::Legacy);
    }
    assert!(client.turn(RATE).is_err());
    assert_eq!(client.turn("reset").unwrap().prompt(), Prompt::ResetBoth);
    assert_eq!(client.turn(ALICE).unwrap().prompt(), Prompt::Legacy);
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn ownership_selection_only_revises_one_person() {
    let (resources, predicates) = resources();
    for (first, second) in [("amber", "violet"), ("violet", "amber")] {
        for split in [false, true] {
            for same in [false, true] {
                for (label, value) in [("amber", 24), ("violet", 36)] {
                    let mut s = Session::new(&resources, &predicates);
                    let quantities = if same {
                        "Amber holds 6 crates and violet holds 6 crates."
                    } else {
                        AMOUNTS
                    };
                    introduce(&mut s, RATE, quantities, OWNERS);
                    let one = format!("One account says Alice has {first}");
                    let two = format!("Another report states Alice has {second}.");
                    if split {
                        s.reply(&one).unwrap();
                        s.reply(&two).unwrap();
                    } else {
                        s.reply(&format!("{one}, and {two}")).unwrap();
                    }
                    let ask = s.reply(ALICE).unwrap();
                    assert_eq!(ask.kind, Kind::Clarify, "{ask:?}");
                    assert_eq!(ask.readings.len(), 2);
                    let branches = ask
                        .readings
                        .iter()
                        .map(|r| r.claim.as_ref().unwrap())
                        .collect::<Vec<_>>();
                    assert_ne!(
                        branches[0].speaker_relation.span,
                        branches[1].speaker_relation.span
                    );
                    assert_eq!(branches[0].object.turn == branches[1].object.turn, !split);
                    assert!(ask.selected_by.is_none());
                    assert!(ask.json().contains(r#""claim":{"source":"#));
                    let chosen = s.reply(label).unwrap();
                    answer(&s, &chosen, "Alice", label, if same { 24 } else { value });
                    assert_eq!(
                        chosen.readings[0].claim.as_ref(),
                        Some(branches[usize::from(label == second)])
                    );
                    assert_eq!(chosen.readings[0].answer.both[1].reference.turn, 2);
                    let other = s.reply("And Bob?").unwrap();
                    answer(&s, &other, "Bob", "violet", if same { 24 } else { 36 });
                    assert!(other.selected_by.is_none());
                    let again = s.reply("And Alice?").unwrap();
                    answer(&s, &again, "Alice", label, if same { 24 } else { value });
                    assert_eq!(again.selected_by, chosen.selected_by);
                    s.reply("Alice now has both amber and violet.").unwrap();
                    assert_ne!(s.reply(ALICE).unwrap().kind, Kind::Answer);
                }
            }
        }
    }
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn distinguish_present_source_evidence_from_unrelated_or_tentative_mentions() {
    let (resources, predicates) = resources();
    let dialogue = [
        "Processing 3 bundles yields 12 sheets.",
        "A stack contains 6 bundles and a pile contains 9 bundles.",
        "Lina has a stack and Oscar has a pile.",
        "How many sheets could Lina make from her bundles?",
        "And Oscar?",
        "Two equally credible reports disagree with each other about the container Lina has, one saying it is a stack and the other saying it is a pile.",
        "How many sheets can Lina make from the reported container?",
        "It turns out the report saying she has a pile is the accurate one.",
        "How many sheets can Lina make now?",
    ];
    let start = |lines: &[&str]| {
        let mut s = Session::new(&resources, &predicates);
        for line in lines {
            s.reply(line).unwrap();
        }
        s
    };
    let mut s = start(&dialogue[..6]);
    let ask = s.reply(dialogue[6]).unwrap();
    assert_eq!(ask.kind, Kind::Clarify);
    assert_eq!(ask.readings.len(), 2);
    assert_eq!(
        ask.readings
            .iter()
            .map(|r| r.answer.both[r.answer.who].value)
            .collect::<Vec<_>>(),
        [24, 36]
    );
    let noted = s.reply(dialogue[7]).unwrap();
    assert_eq!(noted.kind, Kind::Observe);
    let citation = noted.selected_by.unwrap();
    assert_eq!(citation.text(&dialogue), Some("pile"));
    let result = s.reply(dialogue[8]).unwrap();
    answer(&s, &result, "Lina", "pile", 36);
    assert_eq!(result.selected_by, Some(citation));
    assert!(result.json().contains("00021803-a"));
    let other = s.reply("And Oscar?").unwrap();
    answer(&s, &other, "Oscar", "pile", 36);
    assert!(other.selected_by.is_none());
    for bad in [
        "It has a pile.",
        "He has a pile.",
        "Lina has any pile.",
        "Lina has every pile.",
        "If Lina has a pile.",
        "Lina might have a pile.",
        "Lina had a pile.",
        "Oscar has a pile.",
        "Lina has a pile and a stack.",
        "The report saying she does not have a pile is accurate.",
        "The report saying he has a pile is the accurate one.",
        "The report saying she has a pile is inaccurate.",
        "I wonder if she has a pile.",
    ] {
        let mut s = start(&dialogue[..7]);
        let refused = s.reply(bad).unwrap();
        assert_eq!(refused.selected_by, None, "{bad}");
        assert_ne!(refused.kind, Kind::Answer);
        assert_ne!(s.reply(dialogue[8]).unwrap().kind, Kind::Answer, "{bad}");
    }
    for bad in [
        dialogue[5].replace("it is", "he is"),
        dialogue[5].replace("a stack", "a pile"),
        dialogue[5].replace("a pile", "every pile"),
        "Lina has a pile and a stack.".to_owned(),
    ] {
        let mut s = start(&dialogue[..5]);
        s.reply(&bad).unwrap();
        assert!(s.reply(dialogue[6]).unwrap().readings.is_empty());
    }
    for changed in [
        dialogue[6].replace("from", "without"),
        dialogue[6].replace("container", "pumpkins"),
        dialogue[6].replace("Lina", "Oscar"),
    ] {
        let mut s = start(&dialogue[..6]);
        assert!(s.reply(&changed).unwrap().readings.is_empty());
    }
    let mut both = dialogue;
    both[4] = "How many sheets could Oscar make from her bundles?";
    let mut s = start(&both[..7]);
    assert_eq!(s.reply(dialogue[7]).unwrap().selected_by, None);
    let mut s = start(&dialogue[..7]);
    s.reply("reset").unwrap();
    assert_eq!(s.reply("pile").unwrap().kind, Kind::Defer);
    assert_eq!(s.reply(dialogue[8]).unwrap().kind, Kind::Defer);
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn named_sources_are_alternatives_not_authority() {
    let (resources, predicates) = resources();
    let report = "June reports that Vik has the envelope, while Noel reports that Vik has the binder. I have not confirmed either report.";
    let vik = "How many seedlings can Vik buy?";
    let start = |line: &str| {
        let mut s = Session::new(&resources, &predicates);
        introduce(
            &mut s,
            "At the seed bank, 2 vouchers buy 5 seedlings.",
            "The envelope holds 8 vouchers and the binder holds 12 vouchers.",
            "Sonia has the envelope, and Vik has the binder.",
        );
        let first = s.reply(vik).unwrap();
        answer(&s, &first, "Vik", "binder", 30);
        s.reply(line).unwrap();
        s
    };
    for order in [false, true] {
        for swapped in [false, true] {
            for june in [true, false] {
                let speakers = if order {
                    ["Noel", "June"]
                } else {
                    ["June", "Noel"]
                };
                let labels = if swapped == order {
                    ["envelope", "binder"]
                } else {
                    ["binder", "envelope"]
                };
                let row = format!(
                    "{} reports that Vik has the {}, while {} reports that Vik has the {}. I have not confirmed either report.",
                    speakers[0], labels[0], speakers[1], labels[1]
                );
                let mut s = start(&row);
                let ask = s.reply(vik).unwrap();
                assert_eq!(ask.kind, Kind::Clarify, "{ask:?}");
                assert_eq!(ask.readings.len(), 2);
                assert!(ask.json().contains(r#""speaker":["#));
                let source = if june { "June" } else { "Noel" };
                let label = if june != swapped {
                    "envelope"
                } else {
                    "binder"
                };
                let n = if label == "binder" { 30 } else { 20 };
                let chosen = s.reply(source).unwrap();
                answer(&s, &chosen, "Vik", label, n);
                let follow = s.reply(vik).unwrap();
                answer(&s, &follow, "Vik", label, n);
                let turns = s.history().iter().map(String::as_str).collect::<Vec<_>>();
                assert_eq!(follow.selected_by.unwrap().text(&turns), Some(source));
                assert_eq!(
                    follow.readings[0]
                        .claim
                        .as_ref()
                        .unwrap()
                        .speaker
                        .unwrap()
                        .text(&turns),
                    Some(source)
                );
                let other = s.reply("How many seedlings can Sonia buy?").unwrap();
                answer(&s, &other, "Sonia", "envelope", 20);
                assert!(other.selected_by.is_none());
                s.reply(&format!("{source} was mistaken.")).unwrap();
                assert_ne!(s.reply(vik).unwrap().kind, Kind::Answer);
            }
        }
    }
    for bad in [
        "Morgan",
        "June is not right.",
        "\"June\"",
        "‘June’",
        "June or Noel.",
        "Noel is mistaken.",
    ] {
        let mut s = start(report);
        let ask = s.reply(vik).unwrap();
        assert_eq!(ask.readings.len(), 2);
        assert!(s.reply(bad).unwrap().selected_by.is_none());
        assert_ne!(s.reply(vik).unwrap().kind, Kind::Answer);
    }
    for bad in [
        report.replace("Noel", "June"),
        report.replace("Noel", "Sonia"),
        report.replacen("Vik", "Sonia", 1),
        report.replacen("has", "does not have", 1),
        format!("If {report}"),
        format!("{report} Sonia has a binder."),
        report.replace("while", "if"),
        report.replace("while", "unless"),
        report.replace("while", "or"),
        report.replacen("reports", "reports?", 1),
        report
            .replacen("that Vik", "\"that Vik", 1)
            .replace("binder.", "binder.\""),
        report
            .replacen("that Vik", "“that Vik", 1)
            .replace("binder.", "binder.”"),
    ] {
        let mut s = start(&bad);
        let reply = s.reply(vik).unwrap();
        assert!(reply.readings.is_empty(), "{bad}: {reply:?}");
        assert_ne!(reply.kind, Kind::Answer);
    }
    let mut s = start("June claims Vik has the envelope. Noel says Vik has the binder.");
    assert_eq!(s.reply(vik).unwrap().readings.len(), 2);
    let noted = s.reply("June is right.").unwrap();
    assert_eq!(noted.kind, Kind::Observe);
    assert!(noted.selected_by.is_some());
    let result = s.reply(vik).unwrap();
    answer(&s, &result, "Vik", "envelope", 20);
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn written_quantities_keep_exact_values_and_source_offsets() {
    let (resources, predicates) = resources();
    for (rate, amounts, divisor, output, quantities) in [
        (
            "Three crates yield twelve cups.",
            "Amber holds six crates and violet holds twenty-one crates.",
            "Three",
            "twelve",
            ["six", "twenty-one"],
        ),
        (
            "3 crates yield twelve cups.",
            "Amber holds six crates and violet holds 21 crates.",
            "3",
            "twelve",
            ["six", "21"],
        ),
        (
            "Three crates yield 12 cups.",
            "Amber holds 6 crates and violet holds twenty-one crates.",
            "Three",
            "12",
            ["6", "twenty-one"],
        ),
        (
            RATE,
            "Amber holds 6 crates and violet holds 21 crates.",
            "3",
            "12",
            ["6", "21"],
        ),
    ] {
        let mut s = Session::new(&resources, &predicates);
        introduce(&mut s, rate, amounts, OWNERS);
        let bob = s.reply(BOB).unwrap();
        answer(&s, &bob, "Bob", "violet", 84);
        let alice = s.reply("And Alice?").unwrap();
        answer(&s, &alice, "Alice", "amber", 24);
        for reply in [&bob, &alice] {
            let r = &reply.readings[0];
            assert_eq!(r.plans, 2);
            assert!(r.requests > 0 && r.exclusions > 0);
            let turns = s.history().iter().map(String::as_str).collect::<Vec<_>>();
            let json = reply.json();
            let mut written = false;
            for (span, turn, word, value, sense) in [
                (r.scene.divisor, 0, divisor, 3, "02194219-s"),
                (r.scene.output, 0, output, 12, "02195104-s"),
                (r.answer.both[0].amount, 1, quantities[0], 6, "02194472-s"),
                (r.answer.both[1].amount, 1, quantities[1], 21, "02196070-s"),
            ] {
                let start = turns[turn].find(word).unwrap();
                let scalar = turns[turn][..start].chars().count();
                let end = scalar + word.chars().count();
                assert_eq!((span.turn, span.start, span.end), (turn, scalar, end));
                assert_eq!(span.text(&turns), Some(word));
                let evidence = format!(r#"[[{turn},{scalar},{end}],{value},"{sense}"]"#);
                let spelled = !word.chars().all(|c| c.is_ascii_digit());
                assert_eq!(json.contains(&evidence), spelled, "{json}");
                written |= spelled;
            }
            assert_eq!(json.contains(r#""numerals":"#), written);
            for (assignment, amount) in r.answer.both.iter().zip([6, 21]) {
                assert_eq!(assignment.value * 3, amount * 12);
            }
        }
    }

    let mut s = Session::new(&resources, &predicates);
    introduce(
        &mut s,
        "Three crates yield twelve cups.",
        "Amber holds twenty-one crates and violet holds twenty-one crates.",
        OWNERS,
    );
    s.reply(REVERSED).unwrap();
    let first = s.reply(BOB).unwrap();
    assert_eq!(first.kind, Kind::Clarify);
    assert_eq!(first.readings.len(), 2);
    let turns = s.history().iter().map(String::as_str).collect::<Vec<_>>();
    for r in &first.readings {
        let [a, b] = &r.answer.both;
        assert_ne!(a.amount, b.amount);
        assert_eq!(a.amount.text(&turns), Some("twenty-one"));
        assert_eq!(b.amount.text(&turns), Some("twenty-one"));
        assert_eq!(a.value, 84);
        assert_eq!(b.value, 84);
    }
    let choice = s.reply("amber").unwrap();
    answer(&s, &choice, "Bob", "amber", 84);
    let follow = s.reply("And Alice?").unwrap();
    answer(&s, &follow, "Alice", "violet", 84);
    assert_eq!(follow.selected_by, choice.selected_by);
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn spelling_preserves_report_disagreement_and_independent_owner() {
    let (resources, predicates) = resources();
    for rate in [
        "Trade 5 tickets for 15 points.",
        "Trade five tickets for fifteen points.",
    ] {
        for (amounts, explicit, envelope) in [
            (
                "A wallet contains 10 tickets and an envelope contains 25 tickets.",
                true,
                75,
            ),
            (
                "A wallet contains ten tickets and an envelope contains twenty-five tickets.",
                true,
                75,
            ),
            (
                "A wallet contains ten tickets and an envelope contains twenty-six tickets.",
                true,
                78,
            ),
            (
                "A wallet contains ten tickets and an envelope contains twenty-five.",
                false,
                75,
            ),
            (
                "A wallet contains 10 tickets and an envelope contains 25.",
                false,
                75,
            ),
        ] {
            for reports in [
                [
                    "Lina says Arlo has the wallet.",
                    "Noor says Arlo has the envelope.",
                ],
                [
                    "Noor says Arlo has the envelope.",
                    "Lina says Arlo has the wallet.",
                ],
            ] {
                for (source, label, value) in
                    [("Lina.", "wallet", 30), ("Noor.", "envelope", envelope)]
                {
                    let lines = [
                        rate,
                        amounts,
                        "Arlo has the wallet and Celia has the envelope.",
                        "How many points can Arlo collect?",
                        reports[0],
                        reports[1],
                        "How many points can Arlo collect?",
                        source,
                        "How many points does Arlo get?",
                        "How many points does Celia get?",
                    ];
                    let mut s = Session::new(&resources, &predicates);
                    let mut replay = Session::new(&resources, &predicates);
                    let mut replies = Vec::new();
                    for line in lines {
                        let reply = s.reply(line).unwrap();
                        assert_eq!(reply, replay.reply(line).unwrap());
                        assert!(reply.json().contains(r#""writes":0"#));
                        replies.push(reply);
                    }
                    assert_eq!(s.history(), replay.history());
                    if explicit {
                        answer(&s, &replies[3], "Arlo", "wallet", 30);
                        assert_eq!(replies[6].kind, Kind::Clarify);
                        assert_eq!(replies[6].readings.len(), 2);
                        assert!(replies[6].selected_by.is_none());
                        answer(&s, &replies[7], "Arlo", label, value);
                        answer(&s, &replies[8], "Arlo", label, value);
                        let citation = replies[8].selected_by.unwrap();
                        assert_eq!(citation.turn, 7);
                        assert_eq!(citation.text(&lines), Some(source.trim_end_matches('.')));
                        assert_eq!(replies[7].selected_by, Some(citation));
                        assert_eq!(
                            replies[8].readings[0]
                                .claim
                                .as_ref()
                                .unwrap()
                                .speaker
                                .unwrap()
                                .text(&lines),
                            Some(source.trim_end_matches('.'))
                        );
                        answer(&s, &replies[9], "Celia", "envelope", envelope);
                        assert!(replies[9].selected_by.is_none());
                    } else {
                        for i in [3, 6, 7, 8, 9] {
                            assert_ne!(replies[i].kind, Kind::Answer, "{lines:?}");
                        }
                    }
                }
            }
        }
    }
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn incomplete_or_modified_written_quantities_are_not_reinterpreted() {
    let (resources, predicates) = resources();
    let rate = "Three crates yield twelve cups.";
    let amounts = "Amber holds six crates and violet holds twenty-one crates.";
    for bad in [
        "Amber holds six hundred crates and violet holds twenty-one crates.",
        "Amber holds six crates and violet holds twenty one crates.",
        "Amber holds six crates and violet holds twenty-eleven crates.",
        "Amber holds six crates and violet holds twenty-1 crates.",
        "Amber holds -six crates and violet holds twenty-one crates.",
        "Amber holds +six crates and violet holds twenty-one crates.",
        "Amber holds minus six crates and violet holds twenty-one crates.",
        "Amber holds six and a half crates and violet holds twenty-one crates.",
        "Amber holds six point five crates and violet holds twenty-one crates.",
        "Amber holds six crates and violet holds twenty-one crates and green holds nine crates.",
        "Amber holds about six crates and violet holds twenty-one crates.",
        "Amber might hold six crates and violet holds twenty-one crates.",
        "Amber does not hold six crates and violet holds twenty-one crates.",
    ] {
        let mut s = Session::new(&resources, &predicates);
        for line in [rate, bad, OWNERS] {
            s.reply(line).unwrap();
        }
        for q in [BOB, "And Alice?"] {
            let result = s.reply(q).unwrap();
            assert_ne!(result.kind, Kind::Answer, "{bad}: {q}");
            assert!(result.json().contains(r#""writes":0"#));
        }
    }
    for bad in [
        "Three crates yield twelve and a half cups.",
        "-Three crates yield twelve cups.",
        "Three crates may yield twelve cups.",
        "Three crates do not yield twelve cups.",
    ] {
        let mut s = Session::new(&resources, &predicates);
        for line in [bad, amounts, OWNERS] {
            s.reply(line).unwrap();
        }
        assert_ne!(s.reply(BOB).unwrap().kind, Kind::Answer, "{bad}");
    }
    for bad in [
        "How many cups can Bob receive from two crates?",
        "How many cups can Bob receive from twenty-one crates?",
        "How many cups can Bob destroy?",
        "How many cups can Bob not receive?",
    ] {
        let mut s = Session::new(&resources, &predicates);
        introduce(&mut s, rate, amounts, OWNERS);
        let initial = s.reply(BOB).unwrap();
        answer(&s, &initial, "Bob", "violet", 84);
        let refused = s.reply(bad).unwrap();
        assert_ne!(refused.kind, Kind::Answer, "{bad}");
        assert!(refused.json().contains(r#""writes":0"#));
        assert_ne!(s.reply("And Alice?").unwrap().kind, Kind::Answer, "{bad}");
    }
}

#[test]
#[ignore = "requires pinned local EWT corpus and qualified ordinary predicate lexicon"]
fn spelling_cannot_hide_scope_or_turn_location_into_price() {
    let (resources, predicates) = resources();
    let rate = "Three crates yield twelve cups.";
    let amounts = "Amber holds six crates and violet holds twenty-one crates.";
    for (r, m, o) in [
        (
            rate,
            r#"Amber holds six crates and "violet holds twenty-one crates"."#,
            OWNERS,
        ),
        (
            rate,
            "Amber holds six crates? Violet holds twenty-one crates.",
            OWNERS,
        ),
        (
            rate,
            "Amber holds six crates / violet holds twenty-one crates.",
            OWNERS,
        ),
        (
            rate,
            "Amber holds six crates or violet holds twenty-one crates.",
            OWNERS,
        ),
        (rate, amounts, "Alice has amber or Bob has violet."),
        (RATE, AMOUNTS, "Alice has amber or Bob has violet."),
        (rate, amounts, "Alice has amber if Bob has violet."),
        ("Trade three crates beside twelve cups.", amounts, OWNERS),
        ("Trade three crates with twelve cups.", amounts, OWNERS),
        ("Trade three crates for twelve cups?", amounts, OWNERS),
    ] {
        let mut s = Session::new(&resources, &predicates);
        for line in [r, m, o] {
            s.reply(line).unwrap();
        }
        for q in [ALICE, BOB] {
            assert_ne!(s.reply(q).unwrap().kind, Kind::Answer, "{r} {m} {o}");
        }
    }
    let mut s = Session::new(&resources, &predicates);
    introduce(
        &mut s,
        rate,
        "Amber holds six crates. Violet holds twenty-one crates.",
        OWNERS,
    );
    let reply = s.reply(BOB).unwrap();
    answer(&s, &reply, "Bob", "Violet", 84);
}

#[test]
#[ignore = "requires pinned EWT training and the installed OEWN projection"]
fn preserve_owner_and_interrogative_head_across_turns() {
    let (resources, predicates) = resources();
    let mut session = Session::new(&resources, &predicates);
    let rate = "Four coupons are worth twelve tokens.";
    let amounts = "The red pouch holds eight coupons and the blue pouch holds twenty-four coupons.";
    let owners = "Mara owns the blue pouch and Eli owns the red pouch.";
    introduce(&mut session, rate, amounts, owners);
    let q = "How many tokens are Mara’s coupons worth?";
    let first = session.reply(q).unwrap();
    answer(&session, &first, "Mara", "blue", 72);
    assert!(first.text.contains("the blue pouch"));
    let evidence = first.readings[0].attachment.as_ref().unwrap();
    let turns = [rate, amounts, owners, q];
    assert_eq!(evidence.subject.text(&turns), Some("Mara"));
    assert_eq!(evidence.requested.text(&turns), Some("tokens"));
    assert_eq!(evidence.input.text(&turns), Some("coupons"));
    assert!(
        evidence
            .grammar
            .iter()
            .any(|(s, n)| *n > 0 && s.text(&turns) == Some("’s"))
    );
    assert!(
        evidence
            .lexical
            .iter()
            .any(|(s, code)| *code == "02511965-s" && s.text(&turns) == Some("worth"))
    );
    let [a, b] = evidence.scores.unwrap();
    assert!(a.iter().all(|v| *v > 0) && b.iter().all(|v| *v <= 0));
    let second = session.reply("And Eli?").unwrap();
    answer(&session, &second, "Eli", "red", 24);
    assert_eq!(
        second.readings[0].attachment.as_ref().unwrap().subject,
        evidence.subject
    );
    let third = session.reply(q).unwrap();
    answer(&session, &third, "Mara", "blue", 72);
    for (change, expected) in [
        ("The pouch is empty.", Kind::Clarify),
        ("The pouch was replaced.", Kind::Clarify),
        ("The pouch is missing.", Kind::Clarify),
        ("The blue pouch is empty.", Kind::Clarify),
        ("The tank is empty.", Kind::Answer),
    ] {
        let mut updated = Session::new(&resources, &predicates);
        introduce(&mut updated, rate, amounts, owners);
        let r = updated.reply(q).unwrap();
        answer(&updated, &r, "Mara", "blue", 72);
        updated.reply(change).unwrap();
        let repeated = updated.reply(q).unwrap();
        assert_eq!(repeated.kind, expected, "{change}");
        if expected == Kind::Clarify {
            assert!(repeated.readings.is_empty());
        }
    }
    let mut blocked = Session::new(&resources, &predicates);
    introduce(&mut blocked, rate, amounts, owners);
    for msg in [
        "How many coupons are Mara's tokens worth?",
        "How many tokens are Mara's remaining coupons worth?",
        "How many tokens are Mara's coupons not worth?",
        "How many tokens are Eli s coupons worth?",
        "How many tokens are Mara's and Eli's coupons worth?",
        "How many tokens are Mara's stamps worth?",
        "How many tokens are Mara's coupons 'worth'?",
    ] {
        assert_ne!(blocked.reply(msg).unwrap().kind, Kind::Answer, "{msg}");
    }
}

#[test]
#[ignore = "requires pinned EWT training and the installed OEWN projection"]
fn capacity_is_neither_obligation_nor_an_event() {
    let (resources, predicates) = resources();
    let rate = "1 fish buys 3 points.";
    let amounts = "Amber holds 4 fish and violet holds 10 fish.";
    let start = |owners: &str| {
        let mut s = Session::new(&resources, &predicates);
        introduce(&mut s, rate, amounts, owners);
        s
    };
    let q = "How many points can Alice buy for the fish?";
    let mut s = start(OWNERS);
    let first = s.reply(q).unwrap();
    answer(&s, &first, "Alice", "amber", 12);
    let second = s.reply("And Bob?").unwrap();
    answer(&s, &second, "Bob", "violet", 30);
    for modified in [
        "must", "will", "should", "might", "would", "cannot", "does not",
    ] {
        let mut s = start(OWNERS);
        assert_ne!(
            s.reply(&q.replace("can", modified)).unwrap().kind,
            Kind::Answer,
            "{modified}"
        );
        assert_ne!(s.reply("And Bob?").unwrap().kind, Kind::Answer);
    }
    for verb in [
        "borrow", "destroy", "sell", "owe", "claim", "lose", "accept",
    ] {
        let mut s = start(OWNERS);
        assert_ne!(
            s.reply(&q.replace("buy", verb)).unwrap().kind,
            Kind::Answer,
            "{verb}"
        );
    }
    for change in ["or vice versa", "or neither", "until Monday", "in the past"] {
        let mut s = start(&format!("{} {change}.", OWNERS.trim_end_matches('.')));
        assert_ne!(s.reply(q).unwrap().kind, Kind::Answer, "{change}");
    }
    for change in ["Everyone except Bob?", "Without Bob?", "Not Bob?", "'Bob'?"] {
        let mut s = start(OWNERS);
        assert_eq!(s.reply(q).unwrap().kind, Kind::Answer);
        assert_ne!(s.reply(change).unwrap().kind, Kind::Answer, "{change}");
    }
    let mut s = start(OWNERS);
    let old = s.reply("How many points can Alice buy?").unwrap();
    answer(&s, &old, "Alice", "amber", 12);
    assert!(old.readings[0].attachment.is_none());
    let mut s = start(OWNERS);
    assert_eq!(s.reply(q).unwrap().kind, Kind::Answer);
    s.reply("Bob no longer owns violet.").unwrap();
    assert_ne!(s.reply("And Bob?").unwrap().kind, Kind::Answer);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn a_rate_is_not_a_request_for_a_product() {
    let (r, p) = resources();
    let mut chat = Session::new(&r, &p);
    let opening = chat
        .reply("For every 4 enamel badges handed in, the club awards 9 points.")
        .unwrap();
    assert_eq!(opening.kind, Kind::Clarify);
    assert!(opening.terms.unwrap().units.is_none());
    assert_eq!(chat.reply("Why?").unwrap().kind, Kind::Defer);
    let offer = chat.reply("9 points for every 4 enamel badges.").unwrap();
    let terms = offer.terms.unwrap();
    let turns = chat
        .history()
        .iter()
        .map(String::as_str)
        .collect::<Vec<_>>();
    assert_eq!(
        terms.units.unwrap().map(|s| s.text(&turns).unwrap()),
        ["enamel badges", "points"]
    );
    assert!(terms.input.edge.unwrap().iter().all(|&score| score < 5000));
    assert_eq!(terms.input.support.lines.len(), 4);
    assert_eq!(terms.input.support.head, Some(6895611));
    assert_eq!(terms.input.support.modifier, Some(3289654));
    assert_eq!(chat.reply("12 badges.").unwrap().kind, Kind::Clarify);
    for (raw, n) in [("12 enamel badges.", 27), ("sixteen enamel badges?", 36)] {
        let answer = chat.reply(raw).unwrap();
        assert_eq!(answer.kind, Kind::Answer);
        assert!(answer.json().contains(r#""writes":0"#));
        let application = answer.terms.unwrap().application.unwrap();
        assert_eq!(application.value, n);
        assert_eq!(application.revisions, 2);
        assert_eq!(application.unit.turn, chat.history().len() - 1);
    }
    chat.reply("reset").unwrap();
    assert_ne!(chat.reply("12 enamel badges.").unwrap().kind, Kind::Answer);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn mismatches_are_recoverable_but_conflicting_terms_block_application() {
    let (r, p) = resources();
    let mut chat = Session::new(&r, &p);
    chat.reply("Hello").unwrap();
    let rate = "4 dollars for every 2 books.";
    chat.reply(rate).unwrap();
    assert_eq!(chat.reply("8 apples").unwrap().kind, Kind::Clarify);
    for (raw, value) in [("3 books", 6), ("10 books", 20)] {
        let answer = chat.reply(raw).unwrap();
        assert_eq!(answer.terms.unwrap().application.unwrap().value, value);
    }
    let other = chat.reply("8 dollars for every 2 books.").unwrap();
    assert_eq!(other.kind, Kind::Clarify);
    assert_eq!(other.terms.unwrap().competing.unwrap()[0].turn, 1);
    assert_ne!(chat.reply("6 books").unwrap().kind, Kind::Answer);
    chat.reply(rate).unwrap();
    assert_eq!(
        chat.reply("6 books")
            .unwrap()
            .terms
            .unwrap()
            .application
            .unwrap()
            .value,
        12
    );
    chat.reply("That rate no longer applies.").unwrap();
    assert_ne!(chat.reply("6 books").unwrap().kind, Kind::Answer);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn lexical_collisions_never_supply_a_rate() {
    let (r, p) = resources();
    for (raw, amount) in [
        ("2 players vote for every 3 proposals", "6 proposals"),
        ("3 men work for every 2 dollars", "8 dollars"),
        ("3 people leave for every 2 teams", "8 teams"),
        ("9 points for every 4 tickets left.", "8 tickets left."),
        (
            "9 points for every 4 stamps yesterday.",
            "8 stamps yesterday.",
        ),
        ("9 points for every 4 no tickets.", "8 no tickets."),
        ("Not 9 points for every 4 tickets.", "8 tickets."),
        ("9 points for all 4 tickets.", "8 tickets."),
        ("9 points for every 4 tickets?", "8 tickets."),
        ("9 points for every 4 tickets.", "8 tickets instead."),
        ("9 points for every 4 tickets.", "-8 tickets."),
        ("9 points for every 4 tickets.", "5 tickets."),
        ("9 points for every 4 tickets.", "8 points."),
    ] {
        let mut chat = Session::new(&r, &p);
        for turn in [raw, amount] {
            let reply = chat.reply(turn).unwrap();
            assert_ne!(reply.kind, Kind::Answer, "{raw} / {turn}");
            assert!(reply.json().contains(r#""writes":0"#));
        }
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn an_interrogative_cannot_fall_through_to_a_legacy_product() {
    use corollary_executor::v1::adapters::{Client, Prompt};
    let (r, p) = resources();
    for text in [
        "For every 4 enamel badges handed in, does the club award 9 points?",
        "For every 4 enamel badges handed in, the club awards 9 points?",
    ] {
        let mut client = Client::new(&r, &p);
        let question = client.turn(text).unwrap();
        assert_eq!(question.prompt(), Prompt::Native);
        assert_eq!(question.reply().kind, Kind::Clarify);
        assert!(question.reply().terms.as_ref().unwrap().units.is_none());
        let follow = client.turn("12 enamel badges.").unwrap();
        assert_eq!(follow.prompt(), Prompt::Native);
        assert_ne!(follow.reply().kind, Kind::Answer);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn distributive_clauses_keep_unit_boundaries_across_turns() {
    let (r, p) = resources();
    for (offer, mismatch, amount, value) in [
        (
            "Each storage bay holds 17 drums.",
            "4 parking bays",
            "4 storage bays",
            68,
        ),
        (
            "Each hiking group needs 6 route maps.",
            "9 groups",
            "9 hiking groups",
            54,
        ),
        (
            "There are 24 bottles for every hamper.",
            "3 bottles",
            "3 hampers",
            72,
        ),
        ("Each box holds 4 coins.", "3 bags", "3 boxes", 12),
    ] {
        let mut chat = Session::new(&r, &p);
        let first = chat.reply(offer).unwrap();
        assert!(first.distribution.is_some(), "{offer}");
        assert_eq!(first.kind, Kind::Defer);
        let wrong = chat.reply(mismatch).unwrap();
        assert_eq!(wrong.kind, Kind::Defer, "{mismatch} {wrong:?}");
        for turn in [2, 3] {
            let answer = chat.reply(amount).unwrap();
            assert_eq!(answer.kind, Kind::Answer, "{offer}, {amount}");
            assert!(answer.json().contains(r#""writes":0"#));
            let distribution = answer.distribution.unwrap();
            let evidence = distribution.application.unwrap();
            assert_eq!(evidence.value, value);
            assert_eq!(evidence.unit.turn, turn);
            assert_eq!(distribution.units[0].turn, 0);
            assert!(distribution.plural_lines.len() >= 2);
        }
        chat.reply("reset").unwrap();
        assert_ne!(chat.reply(amount).unwrap().kind, Kind::Answer);
    }
}
#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn singular_cues_do_not_entitle_every_product() {
    let (r, p) = resources();
    for offer in [
        "Each box holds 4 fewer coins.",
        "Each box holds 4 missing coins.",
        "Each box holds 4 coins except mine.",
        "Each box holds 4 boxes.",
        "All boxes hold 4 coins.",
        "Each box holds 4 thousand coins.",
        "Each box holds 4 coins?",
        "Each box doesn't hold 4 coins.",
        "There are 4 coins for all boxes.",
        "Each box holds -4 coins.",
        "Each box holds 4.5 coins.",
        "Each box holds 4 coins today.",
    ] {
        let mut chat = Session::new(&r, &p);
        assert!(chat.reply(offer).unwrap().distribution.is_none(), "{offer}");
        assert_ne!(chat.reply("3 boxes").unwrap().kind, Kind::Answer);
    }
    for edit in [
        "I might have 4 boxes.",
        "That was a mistake.",
        "Every box contains 6 coins.",
        "9 points for every 4 boxes.",
    ] {
        let mut chat = Session::new(&r, &p);
        chat.reply("Each box holds 4 coins.").unwrap();
        assert_ne!(chat.reply(edit).unwrap().kind, Kind::Answer);
        assert_ne!(chat.reply("3 boxes").unwrap().kind, Kind::Answer);
    }
}
#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn comparable_reports_require_a_shared_subject_and_relation() {
    let (r, p) = resources();
    for line in [
        "One note says the first bus has 10 passengers; another says the second bus has 12 passengers.",
        "One note says the class has 10 students; another says the class needs 12 students.",
        "One note says the class has 10 students; another says the class does not have 12 students.",
    ] {
        let mut chat = Session::new(&r, &p);
        let reply = chat.reply(line).unwrap();
        assert_eq!(reply.kind, Kind::Observe, "{line}");
        assert!(reply.competing_reports.unwrap().alternatives().is_empty());
    }
    let mut chat = Session::new(&r, &p);
    let reply = chat
        .reply("One note says each box holds 4 tickets; another says each box holds 6 tickets.")
        .unwrap();
    assert_eq!(reply.kind, Kind::Clarify, "{reply:?}");
    assert_eq!(reply.competing_reports.unwrap().alternatives(), &[[0, 1]]);
    assert_ne!(chat.reply("3 boxes").unwrap().kind, Kind::Answer);
    chat.reply("Each box holds 6 tickets.").unwrap();
    assert_ne!(chat.reply("1 boxes").unwrap().kind, Kind::Answer);
    for (q, n) in [("1 box", 6), ("3 boxes", 18)] {
        let next = chat.reply(q).unwrap();
        assert_eq!(next.distribution.unwrap().application.unwrap().value, n);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn separate_questions_from_early_offers_and_reuse_only_the_right_unit() {
    use corollary_executor::v1::adapters::{Client, Prompt};
    let (r, p) = resources();
    let mut client = Client::new(&r, &p);
    for raw in [
        "Each large lantern needs 3 batteries.",
        "Can you give an exact battery count for 4 small lanterns without knowing their battery requirements?",
        "Small lanterns take 2 batteries apiece. How many batteries for the 4 small lanterns?",
    ] {
        assert_eq!(client.turn(raw).unwrap().prompt(), Prompt::Legacy);
    }
    client.turn("reset").unwrap();
    let reports = client
        .turn("Marta says each snack crate holds 8 apples, but Devon says it holds 10.")
        .unwrap();
    assert_eq!(reports.prompt(), Prompt::Native);
    assert!(reports.reply().competing_reports.is_some());
    assert_ne!(reports.reply().kind, Kind::Answer);
    client.turn("reset").unwrap();
    let raw = "Each candle mold requires 4 wicks. How many wicks do I need?";
    let initial = client.turn(raw).unwrap();
    assert_eq!(initial.reply().kind, Kind::Clarify);
    let slots = initial
        .reply()
        .distribution
        .as_ref()
        .unwrap()
        .request
        .unwrap();
    assert_eq!(slots[2].text(&[raw]), Some("wicks"));
    for (line, value) in [
        ("6 candle molds.", 24),
        ("How many wicks for 9 candle molds?", 36),
    ] {
        let reply = client.turn(line).unwrap();
        assert_eq!(reply.prompt(), Prompt::Native);
        let s = reply.reply().distribution.as_ref().unwrap();
        assert_eq!(s.application.as_ref().unwrap().value, value);
        assert_eq!(s.follow.is_some(), line.ends_with('?'));
    }
    for wrong in [
        "How many matches for 9 candle molds?",
        "How many wicks for 9 molds?",
        "How many wicks for 9 candy molds?",
        "How many wicks for -9 candle molds?",
        "How many more wicks for 9 candle molds?",
        "How many wicks for 9 candle molds today?",
    ] {
        let mut chat = Session::new(&r, &p);
        chat.reply(raw).unwrap();
        assert_ne!(chat.reply(wrong).unwrap().kind, Kind::Answer, "{wrong}");
    }
    for query in [
        "How many wicks does she need?",
        "How many wicks do I sell?",
        "How many candles do I need?",
        "How many wicks have I needed?",
        "How many wicks am I need?",
        "How many wicks does I need?",
        "How few wicks do I need?",
        "How many wicks do I need today?",
    ] {
        let mut chat = Session::new(&r, &p);
        let line = format!("Each candle mold requires 4 wicks. {query}");
        assert!(chat.reply(&line).unwrap().distribution.is_none(), "{query}");
        assert_ne!(chat.reply("6 candle molds.").unwrap().kind, Kind::Answer);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn unrelated_implicit_rates_do_not_make_a_dispute() {
    use corollary_executor::v1::adapters::{Client, Prompt};
    let (r, p) = resources();
    let mut client = Client::new(&r, &p);
    for line in [
        "Each storage bay holds 17 drums.",
        "4 drums.",
        "Each hiking group needs 6 route maps.",
    ] {
        assert_eq!(client.turn(line).unwrap().prompt(), Prompt::Legacy);
    }
    let result = client.turn("9 hiking groups").unwrap();
    assert_eq!(
        result
            .reply()
            .distribution
            .as_ref()
            .unwrap()
            .application
            .as_ref()
            .unwrap()
            .value,
        54
    );
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn amounts_stay_with_the_activity_and_their_hypothetical_owner() {
    use corollary_executor::v1::session::Policy;
    let (r, p) = resources();
    for policy in [Policy::Joint, Policy::Structural] {
        let root = Path::new(env!("CARGO_MANIFEST_DIR"));
        let p = Predicates::load(&root.join("target/release/ordinary-senses-v9.tsv"))
            .unwrap()
            .with_policy(policy);
        let mut chat = Session::new(&r, &p);
        let start = "I'm baking 64 cookies. It calls for 3 eggs for every dozen cookies. How many eggs do I need?";
        let first = chat.reply(start).unwrap();
        let check = |t: &Reply, n, temporary| {
            assert_eq!(t.kind, Kind::Answer, "{t:?}");
            assert_eq!(t.temporary, temporary);
            let e = t.estimate.as_ref().unwrap();
            assert_eq!(e.requirements.application.as_ref().unwrap().value, n);
            assert_eq!(e.alternatives.len(), 2);
            assert_eq!(e.revisions, 1);
            assert_eq!(e.alternatives[0].logits.is_some(), policy == Policy::Joint);
        };
        check(&first, 16, false);
        let evidence = first.estimate.unwrap();
        assert_eq!(evidence.batch.unit.text(&[start]), Some("cookies"));
        assert_eq!(evidence.requested.unwrap().text(&[start]), Some("eggs"));
        let (span, n, sense) = first.numerals[0];
        assert_eq!(
            (span.text(&[start]), n, sense),
            (Some("dozen"), 12, 2195104)
        );
        let query = "How many eggs will be needed for your cookies?";
        assert_ne!(chat.reply(query).unwrap().kind, Kind::Answer);
        assert_eq!(
            chat.reply("Assume you want 12 cookies.").unwrap().kind,
            Kind::Observe
        );
        check(&chat.reply(query).unwrap(), 3, true);
        check(&chat.reply("How many eggs do I need?").unwrap(), 16, false);
        chat.reply("Assume you want 24 cookies.").unwrap();
        check(&chat.reply(query).unwrap(), 6, true);
        check(
            &chat
                .reply("How many eggs will be needed for my cookies?")
                .unwrap(),
            16,
            false,
        );
        chat.reply("I was wrong about the amount.").unwrap();
        assert_ne!(chat.reply(query).unwrap().kind, Kind::Answer);
    }
    let mut chat = Session::new(&r, &p);
    chat.reply("I am making 48 cookies.").unwrap();
    let observed = chat.reply("I need 4 eggs for every 12 cookies.").unwrap();
    assert_eq!(observed.kind, Kind::Observe);
    let answer = chat.reply("How many eggs do I need?").unwrap();
    assert_eq!(
        answer
            .estimate
            .unwrap()
            .requirements
            .application
            .unwrap()
            .value,
        16
    );
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn no_activity_or_object_is_supplied_by_the_question() {
    let (r, p) = resources();
    let full = "I'm baking 64 cookies. It calls for 3 eggs for every dozen cookies. How many eggs do I need?";
    for edit in [
        full.replace("I'm", "I'm not"),
        full.replace("I'm", "I'm possibly"),
        full.replace("I'm", "I was"),
        full.replace("I'm", "She is"),
        full.replace("I'm", "He claims I'm"),
        full.replace("64", "-64"),
        full.replace("64", "6.4"),
        full.replace("64", "65"),
        full.replace("64", "0"),
        full.replace("dozen", "several"),
        full.replace("calls for", "does not require"),
        full.replace("dozen cookies", "dozen cakes"),
        full.replace("many eggs", "many cakes"),
        full.replace("many eggs", "many cookies"),
        full.replace("do I", "do you"),
        full.replace("do I", "did I"),
        full.replace("do I need", "do I already have"),
        full.replace("do I need", "do I need tomorrow"),
        full.replace("need?", "need for her cookies?"),
    ] {
        let mut chat = Session::new(&r, &p);
        let reply = chat.reply(&edit).unwrap();
        assert_ne!(reply.kind, Kind::Answer, "{edit}");
    }
    for edit in [
        "Assume I want 12 cookies.",
        "Assume you want 12 cakes.",
        "Assume you want 12 more cookies.",
        "Assume you want 72 cookies.",
        "Assume you do not want 12 cookies.",
        "You want 12 cookies.",
        "Assume you want -12 cookies.",
        "Assume you want 12 cookies?",
    ] {
        let mut chat = Session::new(&r, &p);
        chat.reply(full).unwrap();
        chat.reply(edit).unwrap();
        assert_ne!(
            chat.reply("How many eggs will be needed for your cookies?")
                .unwrap()
                .kind,
            Kind::Answer,
            "{edit}"
        );
    }
    let mut chat = Session::new(&r, &p);
    let shipment = chat
        .reply("A shipment contains 6 cases, each with 12 bottles.")
        .unwrap();
    assert_eq!(shipment.kind, Kind::Observe);
    assert!(shipment.unbound.is_some());
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn distinguish_interruption_from_reopening_a_portion() {
    let (r, p) = resources();
    let first = "I'm baking 64 cookies. It calls for 3 eggs for every dozen cookies. How many eggs do I need?";
    let portion = "Assume you want 12 cookies.";
    let request = "How many eggs will be needed for your cookies?";
    for verb in ["ask", "demand"] {
        let mut chat = Session::new(&r, &p);
        assert_ne!(
            chat.reply(&first.replace("need", verb)).unwrap().kind,
            Kind::Answer
        );
    }
    for change in [
        "What if you want twice as many cookies?",
        "What if you want no cookies?",
    ] {
        let mut chat = Session::new(&r, &p);
        chat.reply(first).unwrap();
        chat.reply("Do you like cookies, generally?").unwrap();
        chat.reply(portion).unwrap();
        assert_eq!(chat.reply(request).unwrap().kind, Kind::Answer);
        assert_ne!(chat.reply(change).unwrap().kind, Kind::Answer);
        assert_ne!(chat.reply(request).unwrap().kind, Kind::Answer);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn request_counts_and_activity_objects_keep_independent_addresses() {
    let (r, p) = resources();
    let turns = [
        "I'm baking cookies.",
        "It calls for 3 eggs for every dozen cookies.",
        "How many eggs do I need for 64 cookies?",
        "How many eggs will I need for my twelve cookies?",
        "How many eggs do I need?",
    ];
    let mut session = Session::new(&r, &p);
    for (i, u) in turns.iter().enumerate() {
        let reply = session.reply(u).unwrap();
        if i < 2 {
            assert_ne!(reply.kind, Kind::Answer);
            continue;
        }
        assert!(reply.temporary);
        assert!(reply.text.contains("requested quantity"));
        let e = reply.estimate.unwrap();
        assert_eq!(e.batch.arc.object.turn, 0);
        assert_eq!(e.batch.arc.object.text(&turns), Some("cookies"));
        assert_eq!(e.requirements.input.amount.turn, 1);
        assert_eq!(e.batch.amount.turn, 2);
        assert_ne!(e.batch.unit, e.batch.arc.object);
        let app = e.requirements.application.unwrap();
        assert_eq!(app.amount.turn, if i == 3 { 3 } else { 2 });
        assert_eq!(
            app.amount.text(&turns),
            Some(if i == 3 { "twelve" } else { "64" })
        );
        assert_eq!(app.unit.text(&turns), Some("cookies"));
        assert_eq!(app.value, if i == 3 { 3 } else { 16 });
        if i == 3 {
            assert!(
                reply
                    .numerals
                    .iter()
                    .any(|(s, n, _)| *s == app.amount && *n == 12)
            );
        }
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn an_unfilled_input_is_not_a_license_to_multiply() {
    let (r, p) = resources();
    let start =
        "I am making bags. It requires 3 buttons for every 6 bags. How many buttons do I need?";
    for (response, supported) in [
        ("48 bags.", true),
        ("48 cakes.", false),
        ("48 buttons.", false),
        ("48.", false),
        ("48 bags?", false),
        ("48 more bags.", false),
        ("48 bags and 12 boxes.", false),
    ] {
        let mut chat = Session::new(&r, &p);
        let question = chat.reply(start).unwrap();
        assert_eq!(question.kind, Kind::Clarify);
        assert!(question.text.contains("bags"));
        assert!(question.terms.unwrap().application.is_none());
        let answer = chat.reply(response).unwrap();
        assert_eq!(answer.kind == Kind::Answer, supported, "{response}");
        if supported {
            assert!(!answer.temporary);
            let e = answer.estimate.unwrap();
            assert_eq!(e.requested.unwrap().turn, 0);
            assert_eq!(e.batch.amount.turn, 1);
            assert_eq!(e.requirements.application.unwrap().value, 24);
        }
        assert_eq!(
            chat.reply("How many buttons do I need?").unwrap().kind == Kind::Answer,
            supported
        );
    }
    let mut chat = Session::new(&r, &p);
    chat.reply(start).unwrap();
    chat.reply("I was wrong about the amount.").unwrap();
    assert_ne!(chat.reply("48 bags.").unwrap().kind, Kind::Answer);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn the_requested_process_and_both_units_constrain_the_quantity() {
    let (r, p) = older_readers();
    let whole = "I make felt birds. I use 15 buttons for every 5 birds. How many buttons do I need to make 40 birds?";
    let mut chat = Session::new(&r, &p);
    let ok = chat.reply(whole).unwrap().estimate.unwrap();
    assert_eq!(ok.batch.arc.object.text(&[whole]), Some("felt birds"));
    assert_eq!(ok.batch.unit.text(&[whole]), Some("birds"));
    assert_eq!(ok.requirements.application.unwrap().value, 120);
    for change in [
        whole.replace("to make", "to sell"),
        whole.replace("to make", "to bake"),
        whole.replace("to make", "for"),
        whole.replace("do I", "do you"),
        whole.replace("40 birds", "40 eggs"),
        whole.replace("40 birds", "40 other birds"),
        whole.replace("40 birds", "40 birds and 10 ducks"),
        whole.replace("I use", "They use"),
        whole.replace("I use", "I might use"),
        whole.replace("I make", "I don't make"),
        whole.replace("many buttons", "many birds"),
    ] {
        let mut chat = Session::new(&r, &p);
        assert_ne!(chat.reply(&change).unwrap().kind, Kind::Answer, "{change}");
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn the_purpose_can_complete_a_shortened_head_on_the_following_turn() {
    let (r, p) = resources();
    let first = "I make felt birds.";
    let terms = "I use 15 buttons for every 5 birds.";
    let question = "How many buttons do I need to make 40 birds?";
    for input in [
        vec![first, terms, question],
        vec![
            "I make felt birds. I use 15 buttons for every 5 birds.",
            question,
        ],
    ] {
        let mut chat = Session::new(&r, &p);
        for u in &input[..input.len() - 1] {
            assert_ne!(chat.reply(u).unwrap().kind, Kind::Answer);
        }
        for u in [question, "How many buttons do I need?"] {
            let reply = chat.reply(u).unwrap();
            assert!(reply.temporary);
            let e = reply.estimate.unwrap();
            let purpose = e.purpose.unwrap();
            assert_eq!(purpose.span.turn, input.len() - 1);
            assert_eq!(purpose.span.text(&input), Some("make"));
            assert_eq!(purpose.synset, e.batch.arc.predicate.synset);
            let (at, id) = e.modifier.unwrap();
            assert_eq!(at.text(&input), Some("felt"));
            assert_eq!(id, 3331740);
            assert_eq!(e.requirements.application.unwrap().value, 120);
        }
    }
    for bad in ["to sell", "to bake", "for"] {
        let mut chat = Session::new(&r, &p);
        chat.reply(first).unwrap();
        chat.reply(terms).unwrap();
        assert_ne!(
            chat.reply(&question.replace("to make", bad)).unwrap().kind,
            Kind::Answer
        );
        assert_ne!(chat.reply(question).unwrap().kind, Kind::Answer);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn placed_items_retain_sources_and_recheck_only_the_changed_rate() {
    let (r, p) = resources();
    let mut client = Session::new(&r, &p);
    let input = [
        "the bakery packed 9 trays with 6 tarts on every tray how many tarts did it pack",
        "sorry it packed 7 tarts on each tray instead how many tarts was that",
        "How many tarts altogether?",
    ];
    for (i, message) in input.iter().enumerate() {
        let reply = client.reply(message).unwrap();
        assert_eq!(reply.kind, Kind::Answer, "{message}");
        let d = reply.placement.unwrap();
        assert_eq!(d.groups.0.text(&input), Some("9"));
        assert_eq!(d.actor.unwrap().text(&input), Some("bakery"));
        assert_eq!(d.requested.unwrap().text(&input), Some("tarts"));
        assert_eq!(d.predicate.synset, 1485079);
        assert_eq!(d.items.amount.turn, i.min(1));
        assert!(d.scores.unwrap().iter().filter(|&&v| v > 0).count() >= 2);
        if i > 0 {
            let (cue, old, v) = d.replacement.unwrap();
            assert_eq!(cue.text(&input), Some("instead"));
            assert_eq!(old.text(&input), Some("6"));
            assert_eq!(v.span.turn, 0);
        }
        let app = d.application.unwrap();
        assert_eq!(app.value, if i == 0 { 54 } else { 63 });
        assert!(app.checked > 1 && app.revisions > 0);
    }
    client.reply("reset").unwrap();
    assert_ne!(client.reply(input[1]).unwrap().kind, Kind::Answer);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn distributed_quantity_needs_the_right_actor_action_and_units() {
    let (r, p) = older_readers();
    let first = "I packed 9 trays with 6 glippets on each tray. How many glippets did I pack?";
    for wrong in [
        "If I packed 9 trays with 6 glippets on each tray. How many glippets did I pack?",
        "I packed 9 trays with 6 glippets on each shelf. How many glippets did I pack?",
        "I packed 9 trays with 6 glippets on each tray. How many glippets did you pack?",
        "I packed 9 trays with 6 glippets on each tray. How many glippets did I load?",
        "I packed 9 trays with 6 glippets on each tray. How many labels did I pack?",
        "I packed 9 trays with 6 glippets on each 3 trays. How many glippets did I pack?",
        "I packed 9 trays without 6 glippets on each tray. How many glippets did I pack?",
        "I packed 9 trays with 6 glippets on each tray and 2 extras. How many glippets?",
        "I packed 9 trays with 6 glippets on each tray. How many glippets did I pack per tray?",
        "I packed 9 trays with 6 glippets on each tray. How many glippets did I pack? How many trays?",
        "I posed 9 questions with 6 answers each. How many answers did I pose?",
        "I put 6 eggs in each of 9 baskets. How many eggs did I lay?",
        "I put 9 boxes with 6 holes each. How many holes did I put?",
        "I pack 9 trays with 6 tarts on every tray. How many tarts did I pack?",
    ] {
        assert_ne!(
            Session::new(&r, &p).reply(wrong).unwrap().kind,
            Kind::Answer,
            "{wrong}"
        );
    }
    for change in [
        "We packed 7 glippets on each tray instead. How many glippets?",
        "I packed 7 glippets on each shelf instead. How many glippets?",
        "I packed 7 labels on each tray instead. How many labels?",
        "I loaded 7 glippets on each tray instead. How many glippets?",
        "I packed 7 glippets on each tray. How many glippets?",
        "Alternatively I packed 7 glippets on each tray. How many glippets?",
        "I did not pack 7 glippets on each tray instead. How many glippets?",
    ] {
        let mut client = Session::new(&r, &p);
        assert_eq!(client.reply(first).unwrap().kind, Kind::Answer);
        assert_ne!(client.reply(change).unwrap().kind, Kind::Answer, "{change}");
        assert_ne!(
            client.reply("How many glippets?").unwrap().kind,
            Kind::Answer
        );
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn grammatical_scope_is_independent_of_quantity_order_and_spelling() {
    let (r, p) = resources();
    for (line, value) in [
        ("I placed 7 pins in each of 12 boxes. How many pins?", 84),
        ("I packed 12 boxes with 7 pins each. How many pins?", 84),
        (
            "We placed 3 pins in each of the 8 boxes. How many pins did we place?",
            24,
        ),
        (
            "I packed six trays with nine cakes on each tray. How many cakes did I pack?",
            54,
        ),
        (
            "I loaded 7 carts with 5 sacks apiece. How many sacks altogether?",
            35,
        ),
    ] {
        let reply = Session::new(&r, &p).reply(line).unwrap();
        assert_eq!(reply.kind, Kind::Answer, "{line}");
        assert_eq!(reply.placement.unwrap().application.unwrap().value, value);
    }
    let mut c = Session::new(&r, &p);
    assert_eq!(
        c.reply("I put four apples into each of six baskets.")
            .unwrap()
            .kind,
        Kind::Observe
    );
    assert_eq!(
        c.reply("How many apples did I put?")
            .unwrap()
            .placement
            .unwrap()
            .application
            .unwrap()
            .value,
        24
    );
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn equal_products_do_not_resolve_which_batch_changes() {
    let (r, p) = resources();
    for n in [6, 9] {
        let mut c = Session::new(&r, &p);
        assert_eq!(
            c.reply("I packed 9 trays with 6 tarts on each tray.")
                .unwrap()
                .kind,
            Kind::Observe
        );
        c.reply("Can you remember that?").unwrap();
        let ask = c
            .reply("I packed 6 trays with 9 tarts on each tray. How many tarts altogether?")
            .unwrap();
        assert_eq!(ask.kind, Kind::Clarify);
        let branches = ask.batches.unwrap();
        assert_eq!([branches[0].groups.1, branches[1].groups.1], [9, 6]);
        let result = c.reply(&format!("{n} trays")).unwrap();
        assert_eq!(result.selected_by.unwrap().turn, 3);
        let d = result.placement.unwrap();
        assert_eq!(d.groups.1, n);
        assert_eq!(d.application.unwrap().value, 54);
        let next = c
            .reply("I packed 5 tarts on every tray instead. How many tarts?")
            .unwrap();
        assert_eq!(next.placement.unwrap().application.unwrap().value, 5 * n);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn a_number_per_container_does_not_identify_the_object_of_a_verb() {
    use corollary_executor::v1::session::EventAttachment;
    let (r, p) = resources();
    let question = "I packed 9 boxes with 6 holes each. How many holes did I pack?";
    for choice in ["boxes", "trays", "6 holes", "not holes", "holes?"] {
        let mut c = Session::new(&r, &p);
        let q = c.reply(question).unwrap();
        assert_eq!(q.kind, Kind::Clarify);
        let d = q.placement.unwrap();
        assert_eq!(d.attachment, EventAttachment::Characteristic);
        assert!(d.application.is_none());
        assert_ne!(c.reply(choice).unwrap().kind, Kind::Answer);
        assert_ne!(
            c.reply("How many holes did I pack?").unwrap().kind,
            Kind::Answer
        );
    }
    let mut c = Session::new(&r, &p);
    let q = c
        .reply("I packed 8 boxes with 3 glippets each. How many glippets did I pack?")
        .unwrap();
    assert_eq!(q.kind, Kind::Clarify);
    let a = c.reply("Glippets.").unwrap();
    assert_eq!(a.kind, Kind::Answer);
    let d = a.placement.unwrap();
    assert_eq!(
        d.attachment,
        EventAttachment::Confirmed(a.selected_by.unwrap())
    );
    assert_eq!(d.application.unwrap().value, 24);
    let next = c
        .reply("I packed 5 glippets in every box instead. How many glippets?")
        .unwrap();
    let n = next.placement.unwrap();
    assert_eq!(n.attachment, EventAttachment::Direct);
    assert_eq!(n.application.unwrap().value, 40);
    let mut c = Session::new(&r, &p);
    let count = c
        .reply("I packed 9 boxes with 6 holes each. How many holes?")
        .unwrap();
    assert_eq!(count.kind, Kind::Answer);
    assert_eq!(count.placement.unwrap().application.unwrap().value, 54);
    assert_eq!(
        c.reply("How many holes did I pack?").unwrap().kind,
        Kind::Clarify
    );
    let mut c = Session::new(&r, &p);
    let located = c
        .reply("I packed 9 trays with 6 tarts on each tray. How many tarts did I pack?")
        .unwrap();
    assert!(located.text.starts_with("If the 6 tarts on each tray"));
    assert!(matches!(
        located.placement.unwrap().attachment,
        EventAttachment::Located(_)
    ));
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn object_choices_keep_counts_and_dependencies_without_granting_action_authority() {
    use corollary_executor::v1::session::EventAttachment;
    let (r, p) = resources();
    let mut c = Session::new(&r, &p);
    let q = "I packed 9 boxes with 6 holes each. How many holes did I pack?";
    assert_eq!(c.reply(q).unwrap().kind, Kind::Clarify);
    let chosen = c.reply("boxes").unwrap().selected_by.unwrap();
    let count = c.reply("How many holes?").unwrap().placement.unwrap();
    assert_eq!(count.attachment, EventAttachment::Group(chosen));
    assert_eq!(count.application.unwrap().value, 54);
    let unsupported = c.reply("How many holes did I pack?").unwrap();
    assert_eq!(unsupported.kind, Kind::Observe);
    assert!(unsupported.placement.unwrap().application.is_none());
    assert_eq!(
        c.reply("I packed 9 trays with 6 tarts on each tray. How many tarts did I pack?")
            .unwrap()
            .kind,
        Kind::Answer
    );

    let mut c = Session::new(&r, &p);
    let q = "I packed 8 boxes with 3 glippets each. How many glippets did I pack?";
    assert_eq!(c.reply(q).unwrap().kind, Kind::Clarify);
    c.reply("trays").unwrap();
    assert_ne!(c.reply("glippets").unwrap().kind, Kind::Answer);
    assert_eq!(c.reply(q).unwrap().kind, Kind::Clarify);
    assert_eq!(
        c.reply("glippets")
            .unwrap()
            .placement
            .unwrap()
            .groups
            .0
            .turn,
        3
    );

    let mut c = Session::new(&r, &p);
    c.reply(q).unwrap();
    let batch = c
        .reply("I packed 5 boxes with 4 glippets each. How many glippets did I pack?")
        .unwrap();
    assert!(batch.batches.is_some());
    assert_eq!(c.reply("glippets").unwrap().batches, batch.batches);
    let select = c.reply("8 boxes").unwrap();
    assert_eq!(select.kind, Kind::Clarify);
    let item = c.reply("glippets").unwrap();
    let next = c.reply("How many glippets did I pack?").unwrap();
    for answer in [&item, &next] {
        let d = answer.placement.as_ref().unwrap();
        assert_eq!(d.batch_choice.unwrap().turn, 3);
        assert_eq!(
            d.attachment,
            EventAttachment::Confirmed(item.selected_by.unwrap())
        );
        assert_eq!(d.application.as_ref().unwrap().value, 24);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn both_nominal_boundaries_and_their_underlying_evidence_survive() {
    let (r, p) = older_readers();
    let mut c = Session::new(&r, &p);
    let raw = [
        "I placed 7 brass pins in each of 12 cardboard boxes. How many brass pins did I place?",
        "I placed 5 brass pins in each cardboard box instead. How many brass pins?",
        "How many brass pins are there?",
    ];
    for (i, msg) in raw.iter().enumerate() {
        let d = c.reply(msg).unwrap().placement.unwrap();
        let app = d.application.unwrap();
        assert_eq!(d.units[1].text(&raw), Some("brass pins"));
        assert_eq!(d.groups.2.text(&raw), Some("cardboard boxes"));
        assert_eq!(d.group.pair, Some(d.units[0]));
        assert_eq!(d.items.pair, Some(d.units[1]));
        assert_eq!(d.requested.unwrap().turn, i);
        assert_eq!(d.groups.0.turn, 0);
        assert_eq!(d.items.amount.turn, i.min(1));
        assert!(d.items.edge.is_some() && d.group.edge.is_some());
        assert_eq!(app.value, if i == 0 { 84 } else { 60 });
        assert_eq!(app.revisions, 2);
    }
    for wrong in [
        "I placed 7 brass pins in each of 12 boxes. How many steel pins?",
        "I placed 7 brass pins in each of 12 boxes. How many brass?",
        "I placed 7 pins in each of 12 boxes. How many brass pins?",
        "I placed 7 pins in each of 12 missing boxes. How many pins?",
        "I placed 7 pins in each of 12 cardboard. Boxes. How many pins?",
        "I placed 7 pins in each of 12 cardboard boxes. How many pins did you place?",
    ] {
        assert_ne!(
            Session::new(&r, &p).reply(wrong).unwrap().kind,
            Kind::Answer,
            "{wrong}"
        );
    }
    for edit in [
        "I placed 5 brass pins in each wooden box instead. How many brass pins?",
        "I placed 5 steel pins in each cardboard box instead. How many steel pins?",
    ] {
        let mut c = Session::new(&r, &p);
        c.reply(raw[0]).unwrap();
        assert_ne!(c.reply(edit).unwrap().kind, Kind::Answer);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn counted_subjects_have_no_actor_and_cannot_justify_action_or_tense_changes() {
    use corollary_executor::v1::adapters::{Client, Prompt};
    let (r, p) = older_readers();
    let first = "There are 9 cups on each of the 3 trays. How many cups is that?";
    let mut c = Session::new(&r, &p);
    let d = c.reply(first).unwrap().placement.unwrap();
    assert!(d.actor.is_none());
    assert_eq!(d.application.unwrap().value, 27);
    let d = c
        .reply("Correction, there are 8 cups on each tray. How many cups?")
        .unwrap()
        .placement
        .unwrap();
    assert!(d.actor.is_none());
    assert_eq!(d.replacement.unwrap().1.turn, 0);
    assert_eq!(d.application.unwrap().value, 24);
    assert_ne!(
        c.reply("How many cups did I put?").unwrap().kind,
        Kind::Answer
    );
    for wrong in [
        "There are 5 cups on each of 6 trays. How many cups did you put?",
        "There are 5 cups on each of 6 trays. How many cups were there?",
        "There were 5 cups on each of 6 trays. How many cups are there?",
        "There might be 5 cups on each of 6 trays. How many cups?",
        "If there are 5 cups on each of 6 trays, how many cups did I pack?",
        "There are 5 cups on each of 6 trays. How many cups are there per tray?",
    ] {
        let mut client = Client::new(&r, &p);
        let result = client.turn(wrong).unwrap();
        assert_ne!(result.reply().kind, Kind::Answer, "{wrong}");
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn equal_group_counts_require_a_different_discriminator() {
    let (r, p) = resources();
    for (selection, want) in [("6 lemon tarts", 42), ("8 lemon tarts", 56)] {
        let mut c = Session::new(&r, &p);
        c.reply("I packed 7 trays with 6 lemon tarts on each tray.")
            .unwrap();
        let q = c
            .reply("I packed 7 trays with 8 lemon tarts on each tray. How many lemon tarts?")
            .unwrap();
        assert_eq!(q.kind, Kind::Clarify);
        assert!(q.text.contains("6 lemon tarts or 8 lemon tarts"));
        let options = q.batches.unwrap();
        assert!(options.iter().all(|d| d.application.is_none()));
        assert_eq!(c.reply("9 lemon tarts").unwrap().batches.unwrap(), options);
        assert_eq!(c.reply("7 trays").unwrap().batches.unwrap(), options);
        let a = c.reply(selection).unwrap().placement.unwrap();
        assert_eq!(a.batch_choice.unwrap().turn, 4);
        assert_eq!(a.application.unwrap().value, want);
        assert_eq!(
            c.reply("How many lemon tarts?")
                .unwrap()
                .placement
                .unwrap()
                .application
                .unwrap()
                .value,
            want
        );
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn full_item_identity_supports_returning_to_a_different_event_and_rate() {
    let (r, p) = resources();
    let mut c = Session::new(&r, &p);
    c.reply("I put 3 red pins in each of 4 bags.").unwrap();
    c.reply("I put 5 blue pins in each of 6 boxes.").unwrap();
    for (q, n, turn) in [
        ("How many red pins?", 12, 0),
        ("How many blue pins?", 30, 1),
        ("How many red pins?", 12, 0),
    ] {
        let result = c.reply(q).unwrap().placement.unwrap();
        assert_eq!(result.application.unwrap().value, n);
        assert_eq!(result.groups.0.turn, turn);
    }
    c.reply("I removed the pins.").unwrap();
    assert_ne!(c.reply("How many blue pins?").unwrap().kind, Kind::Answer);
    c.reply("reset").unwrap();
    c.reply("I put 3 pins in each of 4 bags.").unwrap();
    c.reply("I put 5 blue pins in each of 6 boxes.").unwrap();
    assert_ne!(c.reply("How many pins?").unwrap().kind, Kind::Answer);
    c.reply("reset").unwrap();
    c.reply("4 red pins for every 2 blue pins.").unwrap();
    assert_ne!(c.reply("8 green pins.").unwrap().kind, Kind::Answer);
    let result = c.reply("8 blue pins.").unwrap();
    assert_eq!(result.terms.unwrap().application.unwrap().value, 16);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn preserve_locative_scope_and_ground_a_spoken_batch_choice() {
    let (r, p) = older_readers();
    let first = "I placed 7 enamel badges in each of 4 bags.";
    let mut c = Session::new(&r, &p);
    let d = c.reply(first).unwrap().placement.unwrap();
    assert_eq!(d.location.unwrap().text(&[first]), Some("in"));
    let conflict = c
        .reply("I placed 5 enamel badges on each of 4 bags. How many enamel badges?")
        .unwrap();
    assert!(conflict.batches.is_none());
    assert_ne!(conflict.kind, Kind::Answer);
    assert_ne!(c.reply("7 enamel badges").unwrap().kind, Kind::Answer);
    let mut c = Session::new(&r, &p);
    c.reply(first).unwrap();
    let q = c
        .reply("I placed 5 enamel badges in each of 4 bags. How many enamel badges?")
        .unwrap();
    assert!(q.batches.is_some());
    let d = c.reply("five enamel badges").unwrap().placement.unwrap();
    let number = d.batch_choice.unwrap();
    assert_eq!(number.turn, 2);
    assert!(d.numbers.iter().any(|&(s, n, _)| s == number && n == 5));
    assert_eq!(d.application.unwrap().value, 20);
    assert_eq!(
        c.reply("How many enamel badges?")
            .unwrap()
            .placement
            .unwrap()
            .application
            .unwrap()
            .value,
        20
    );
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn subject_and_object_orders_give_the_same_application() {
    use corollary_executor::v1::session::Distribution;
    let (r, p) = resources();
    for (turn, word) in [
        (
            "Each of the three display cabinets holds eight ceramic bowls. How many ceramic bowls are there?",
            "ceramic bowls",
        ),
        (
            "Three boxes each hold eight books. How many books?",
            "books",
        ),
        ("3 boxes contain 8 books apiece. How many books?", "books"),
        (
            "There are eight books in each of three boxes. How many books?",
            "books",
        ),
    ] {
        let direct = Distribution::from_turn(turn, &r, &p).unwrap();
        let live = Session::new(&r, &p).reply(turn).unwrap().placement.unwrap();
        assert_eq!(live, direct);
        assert_eq!(direct.application.as_ref().unwrap().value, 24);
        assert_eq!(direct.units[1].text(&[turn]), Some(word));
        assert!(direct.actor.is_none());
        if let Some(a) = direct.arguments {
            assert_eq!(a.subject, direct.groups.2);
            assert_eq!(a.requests, 1);
            assert!(
                a.alternatives
                    .iter()
                    .any(|x| x.object == a.object_head && x.logits.is_some())
            );
        }
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn count_constraints_cannot_authorize_a_different_question_or_an_actual_event() {
    use corollary_executor::v1::adapters::Client;
    let (r, p) = older_readers();
    for t in [
        "Three vans carry four boxes altogether. How many boxes?",
        "Three vans each carry four boxes, except one. How many boxes?",
        "Three children each need four cookies. How many cookies do they have?",
        "Each of 3 boxes can hold 4 apples. How many apples are there?",
        "Each of 3 boxes has 4 apples. How many apples were there?",
        "I heard that each of 3 boxes has 4 books. How many books?",
        "Three students each read four shared books. How many different books did they read?",
        "Three vans each carry four boxes. How many boxes did I carry?",
        "Three vans each carry four boxes. How many vans are there?",
        "Three vans each carry four boxes. How many boxes do the trucks carry?",
        "Each of 3 boxes has 4 apples. How many apples per box?",
        "Each of 3 boxes hold 4 apples. How many apples?",
        "Each of 3 boxes has 4 apples and 6 berries. How many apples?",
        "Each of 3 boxes has 4 apples. How many apples do the boxes need?",
    ] {
        let mut client = Client::new(&r, &p);
        let result = client.turn(t).unwrap();
        assert_ne!(result.reply().kind, Kind::Answer, "{t}");
    }
    for t in [
        "I heard that each of 3 boxes has 4 books. How many books?",
        "Each of 3 boxes has 4 apples. How many apples per box?",
        "Three vans each carry four boxes. How many boxes did I carry?",
    ] {
        let mut client = Client::new(&r, &p);
        assert_ne!(client.turn(t).unwrap().reply().kind, Kind::Answer, "{t}");
    }
    for t in [
        "2 teams each have 3 players. How many players are there?",
        "2 buses each hold 40 passengers. How many passengers are there?",
    ] {
        let answer = Session::new(&r, &p).reply(t).unwrap();
        assert!(answer.text.contains("actual counts") && answer.text.contains("counted twice"));
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn distinguish_the_location_host_and_the_bound_noun() {
    let (r, p) = older_readers();
    for (first, correct, wrong) in [
        (
            "3 boxes in the kitchen each contain 4 apples.",
            "Instead 3 boxes in the kitchen each contain 5 apples. How many apples?",
            "Instead 3 boxes each contain 5 apples in the kitchen. How many apples?",
        ),
        (
            "3 boxes each contain 4 apples in the kitchen.",
            "Instead 3 boxes each contain 5 apples in the kitchen. How many apples?",
            "Instead 3 boxes in the kitchen each contain 5 apples. How many apples?",
        ),
    ] {
        for edit in [wrong, correct] {
            let mut c = Session::new(&r, &p);
            let facts = c.reply(first).unwrap().placement.unwrap();
            let links = facts.arguments.unwrap();
            assert_eq!(links.requests, 0);
            assert!(
                links
                    .alternatives
                    .iter()
                    .any(|a| a.object.text(&[first]) == Some("kitchen"))
            );
            assert_eq!(links.object_head.text(&[first]), Some("apples"));
            let reply = c.reply(edit).unwrap();
            if edit == correct {
                let d = reply.placement.unwrap();
                assert_eq!(d.replacement.unwrap().1, facts.items.amount);
                assert_eq!(d.application.unwrap().value, 15);
            } else {
                assert_ne!(reply.kind, Kind::Answer);
                assert_ne!(c.reply("How many apples?").unwrap().kind, Kind::Answer);
            }
        }
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn a_generic_observation_does_not_preempt_a_competing_count() {
    let (r, p) = resources();
    for (n, per) in [(3, 4), (4, 3)] {
        let mut c = Session::new(&r, &p);
        let first = c.reply("Each of 3 boxes has 4 books.").unwrap();
        assert!(first.placement.unwrap().arguments.is_some());
        let q = c
            .reply("Each of 4 boxes has 3 books. How many books?")
            .unwrap();
        assert_eq!(q.kind, Kind::Clarify);
        assert!(q.batches.unwrap().iter().all(|d| d.application.is_none()));
        let d = c.reply(&format!("{n} boxes")).unwrap().placement.unwrap();
        assert_eq!(d.per_group, per);
        assert_eq!(d.application.unwrap().value, 12);
        let edit = c
            .reply(&format!(
                "Each of {n} boxes has 7 books instead. How many books?"
            ))
            .unwrap()
            .placement
            .unwrap();
        assert_eq!(edit.batch_choice.unwrap().turn, 2);
        assert_eq!(edit.application.unwrap().value, 7 * n);
        assert_eq!(
            c.reply("How many books?")
                .unwrap()
                .placement
                .unwrap()
                .application
                .unwrap()
                .value,
            7 * n
        );
        assert_ne!(
            c.reply("How many books do I have?").unwrap().kind,
            Kind::Answer
        );
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn compatible_consumables_leave_the_attachment_conditional() {
    use corollary_executor::v1::session::EventAttachment;
    let (r, p) = resources();
    let start =
        "I packed four lunch bags with three sandwiches apiece. How many sandwiches did I pack?";
    let mut session = Session::new(&r, &p);
    let first = session.reply(start).unwrap();
    assert_eq!(first.kind, Kind::Answer);
    assert!(
        first
            .text
            .starts_with("If the sandwiches were the contents, that comes to 12 sandwiches.")
    );
    assert!(first.selected_by.is_none());
    assert!(first.json().contains(r#""writes":0"#));
    let d = first.placement.unwrap();
    let EventAttachment::PossibleContents(proof) = d.attachment else {
        panic!("missing competing roles")
    };
    assert_eq!(proof.case.text(&[start]).as_deref(), Some("with"));
    assert_ne!(proof.characteristic, proof.theme);
    assert_eq!(proof.container_path.last(), Some(&3099154));
    assert!(proof.item_senses.contains(&7711710));
    assert!(!proof.modifier_senses.is_empty());
    for lines in [proof.item_plural, proof.group_plural] {
        assert!(lines.len() >= 2)
    }
    for turn in ["How many sandwiches?", "How many sandwiches did I pack?"] {
        let next = session.reply(turn).unwrap();
        assert_eq!(next.kind, Kind::Answer);
        assert!(next.text.starts_with("If "));
        assert!(next.selected_by.is_none());
    }
    let changed = session
        .reply("I packed 7 sandwiches in every lunch bag instead. How many sandwiches?")
        .unwrap();
    let d = changed.placement.unwrap();
    assert_eq!(d.attachment, EventAttachment::Direct);
    assert_eq!(d.application.unwrap().value, 28);
    assert!(d.replacement.is_some());
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn only_a_pending_question_can_turn_a_name_into_an_object_choice() {
    let (r, p) = resources();
    for word in ["sandwiches", "boxes"] {
        let mut c = Session::new(&r, &p);
        let offered = c
            .reply("I packed 4 boxes with 3 sandwiches each. How many sandwiches?")
            .unwrap();
        assert_eq!(offered.kind, Kind::Answer);
        assert!(offered.text.starts_with("If "));
        assert!(!offered.text.contains("reply “"));
        let next = c.reply(word).unwrap();
        assert_ne!(next.kind, Kind::Answer);
        assert!(next.selected_by.is_none());
        let later = c.reply("How many sandwiches did I pack?").unwrap();
        assert_ne!(later.kind, Kind::Answer);
    }
    let mut c = Session::new(&r, &p);
    assert_eq!(
        c.reply("I packed 4 boxes with 3 cookies each. How many cookies did I pack?")
            .unwrap()
            .kind,
        Kind::Clarify
    );
    let chosen = c.reply("cookies").unwrap();
    assert!(chosen.selected_by.is_some());
    assert_eq!(chosen.placement.unwrap().application.unwrap().value, 12);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn cooccurrence_does_not_license_a_second_object() {
    let (r, p) = older_readers();
    for raw in [
        "I packed 4 boxes with 3 handles each. How many handles did I pack?",
        "I packed 4 boxes with 3 holes each. How many holes did I pack?",
        "I packed 4 cars with 3 sandwiches each. How many sandwiches did I pack?",
        "I packed 4 empty bags with 3 sandwiches each. How many sandwiches did I pack?",
        "I packed 4 toy boxes with 3 sandwiches each. How many sandwiches did I pack?",
        "I packed 4 boxes with 3 plastic sandwiches each. How many plastic sandwiches did I pack?",
        "I packed 4 boxes with 3 sandwiches each. How many sandwiches did you pack?",
        "I packed 4 boxes with 3 sandwiches each. How many sandwiches did I eat?",
        "I filled 9 bags with 5 sandwiches each. How many sandwiches did I fill?",
        "I heard that I packed 4 boxes with 3 sandwiches each. How many sandwiches did I pack?",
        "If I packed 4 boxes with 3 sandwiches each, how many sandwiches did I pack?",
    ] {
        let reply = Session::new(&r, &p).reply(raw).unwrap();
        assert_ne!(reply.kind, Kind::Answer, "{raw}");
        assert!(reply.placement.is_none_or(|d| d.application.is_none()));
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn content_evidence_cannot_select_a_batch_even_at_equal_totals() {
    let (r, p) = resources();
    for (selection, expected) in [("3 boxes", 15), ("4 boxes", 20)] {
        let mut c = Session::new(&r, &p);
        assert_eq!(
            c.reply("I packed 3 boxes with 4 sandwiches each. How many sandwiches did I pack?")
                .unwrap()
                .kind,
            Kind::Answer
        );
        let q = c
            .reply("I packed 4 boxes with 3 sandwiches each. How many sandwiches did I pack?")
            .unwrap();
        assert_eq!(q.kind, Kind::Clarify);
        let selected = c.reply(selection).unwrap();
        assert!(selected.text.starts_with("If "));
        assert_eq!(selected.placement.unwrap().application.unwrap().value, 12);
        let changed = c
            .reply("I packed 5 sandwiches in every box instead. How many sandwiches?")
            .unwrap();
        assert_eq!(
            changed.placement.unwrap().application.unwrap().value,
            expected
        );
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn optional_selection_after_a_conditional_answer_preserves_its_sources() {
    use corollary_executor::v1::session::{EventAttachment, ObjectChoice};
    let (r, p) = resources();
    let start = "I packed 4 boxes with 3 sandwiches each. How many sandwiches did I pack?";
    for name in ["boxes", "sandwiches"] {
        let mut c = Session::new(&r, &p);
        let offered = c.reply(start).unwrap();
        assert!(offered.text.contains("reply “boxes” or “sandwiches”"));
        let EventAttachment::PossibleContents(original) = offered.placement.unwrap().attachment
        else {
            panic!()
        };
        assert!(original.selection.is_none());
        let answer = c.reply(name).unwrap();
        let by = answer.selected_by.unwrap();
        let EventAttachment::PossibleContents(mut selected) = answer.placement.unwrap().attachment
        else {
            panic!()
        };
        let expected = if name == "boxes" {
            ObjectChoice::Container(by)
        } else {
            ObjectChoice::Item(by)
        };
        assert_eq!(selected.selection.take(), Some(expected));
        assert_eq!(original, selected);
        let action = c.reply("How many sandwiches did I pack?").unwrap();
        if name == "boxes" {
            assert_eq!(answer.kind, Kind::Observe);
            assert_eq!(action.kind, Kind::Observe);
        } else {
            assert_eq!(answer.kind, Kind::Answer);
            assert_eq!(action.kind, Kind::Answer);
            assert!(!action.text.contains("reply “"));
        }
        assert_eq!(
            c.reply("How many sandwiches?")
                .unwrap()
                .placement
                .unwrap()
                .application
                .unwrap()
                .value,
            12
        );
    }
    for other in [
        "How many sandwiches?",
        "never mind",
        "not the boxes",
        "sandwiches?",
    ] {
        let mut c = Session::new(&r, &p);
        c.reply(start).unwrap();
        assert!(c.reply(other).unwrap().selected_by.is_none());
        let bare = c.reply("sandwiches").unwrap();
        assert!(bare.selected_by.is_none());
        assert_ne!(bare.kind, Kind::Answer);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn a_possessor_is_neither_the_actor_nor_an_authorized_fact() {
    use corollary_executor::v1::session::{EventAttachment, PartialPlan};
    let (r, p) = older_readers();
    let first = "I put two clips into each of my five boxes.";
    let q = "How many clips are in my boxes?";
    let turns = [first, first, q];
    let mut session = Session::new(&r, &p);
    for t in &turns[..2] {
        let observed = session.reply(t).unwrap();
        assert_eq!(observed.kind, Kind::Observe);
        let plan = observed.partial.unwrap();
        assert_eq!(plan.amounts.len(), 2);
        assert_eq!(plan.possessors.len(), 1);
        assert_eq!(plan.locations.len(), 1);
    }
    let answer = session.reply(q).unwrap();
    assert!(answer.text.starts_with("If "));
    let d = answer.placement.unwrap();
    assert_eq!(d.application.unwrap().value, 10);
    let EventAttachment::Spatial(site) = d.attachment else {
        panic!()
    };
    let owner = site.owner.unwrap();
    let reference = site.reference.unwrap();
    assert_eq!(owner.text(&turns), Some("my"));
    assert_eq!(owner.turn, 1);
    assert_eq!(reference.owner.unwrap().turn, 2);
    assert_eq!(reference.name.text(&turns), Some("boxes"));
    assert_eq!(d.actor.unwrap().text(&turns), Some("I"));
    let partial = answer.partial.unwrap();
    let check = partial.review.unwrap();
    assert_eq!(check.requests, 1);
    assert_eq!(check.order.len(), partial.questions[0].heads.len());
    assert_eq!(check.excluded.len() + 1, check.order.len());
    // Reconsideration must replay exactly the surviving branch.
    assert_eq!(check.order.len() + 1, check.checked);
    assert_eq!(check.unit.text(&turns), Some("clips"));
    let question = "How many clips are on my boxes?";
    assert_ne!(session.reply(question).unwrap().kind, Kind::Answer);
    let mut s = Session::new(&r, &p);
    s.reply("Four coins were placed in each of my 3 tins.")
        .unwrap();
    let count = s.reply("How many coins are in my tins?").unwrap();
    let d = count.placement.unwrap();
    assert_eq!(d.actor, None);
    assert_eq!(d.application.unwrap().value, 12);
    assert_ne!(
        s.reply("How many coins did I place in the tins?")
            .unwrap()
            .kind,
        Kind::Answer
    );
    let mut s = Session::new(&r, &p);
    s.reply("I put 2 clips into each of your 5 boxes.").unwrap();
    assert_ne!(s.reply(q).unwrap().kind, Kind::Answer);
    assert_eq!(
        s.reply("How many clips are in your boxes?")
            .unwrap()
            .placement
            .unwrap()
            .application
            .unwrap()
            .value,
        10
    );
    for raw in [
        "I did not put 2 clips in each of my 5 boxes. How many clips are in my boxes?",
        "I might put 2 clips in each of my 5 boxes. How many clips are in my boxes?",
        "I put 2 clips in each of my 5 boxes. How many clips are in my blue boxes?",
        "I put 2 clips in each of my 5 boxes. How many clips are in your boxes?",
        "I put 2 clips in each of 5 boxes. How many clips are in my boxes?",
        "I put 2 bags of clips in each of my 5 boxes. How many clips are in my boxes?",
        "I put 2 clips in each of my 5 boxes. How many clips are in my. boxes?",
    ] {
        let reply = Session::new(&r, &p).reply(raw).unwrap();
        assert_ne!(reply.kind, Kind::Answer, "{raw}");
        let open = PartialPlan::analyze(raw, &r, &p).unwrap();
        assert_eq!(open.amounts.len(), 2);
        assert!(
            open.questions[0]
                .heads
                .iter()
                .any(|w| w.word.text(&[raw]) == Some("clips"))
        );
    }
    let raw = "Zoë did not put 2 clips in each of my 5 boxes. How many clips are in my boxes?";
    let a = PartialPlan::analyze(raw, &r, &p).unwrap();
    assert!(a.caution.iter().any(|(s, _)| s.text(&[raw]) == Some("not")));
    assert_eq!(a.amounts[0].first.text(&[raw]), Some("clips"));
    assert_eq!(a.possessors[0].0.text(&[raw]), Some("my"));
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn resolve_equal_totals_by_owner_and_revisit_only_the_selected_group() {
    let (r, p) = resources();
    for (selection, expected, other) in [
        ("my boxes", 20, "your boxes"),
        ("your boxes", 15, "my boxes"),
    ] {
        let mut s = Session::new(&r, &p);
        for msg in [
            "I put 3 clips in each of my 4 boxes.",
            "I put 4 clips in each of your 3 boxes.",
            "I put 4 clips in each of your 3 boxes.",
            "I put 3 clips in each of my 4 boxes.",
        ] {
            assert_eq!(s.reply(msg).unwrap().kind, Kind::Observe);
        }
        let ask = s.reply("How many clips are in the boxes?").unwrap();
        assert_eq!(ask.kind, Kind::Clarify);
        let pair = ask.batches.unwrap();
        assert_ne!(pair[0].groups.0.turn, pair[1].groups.0.turn);
        assert!(pair.iter().all(|d| d.application.is_none()));
        assert_eq!(s.reply("boxes").unwrap().kind, Kind::Clarify);
        let chosen = s.reply(selection).unwrap();
        assert_eq!(chosen.selected_by.unwrap().turn, 6);
        assert_eq!(chosen.placement.unwrap().application.unwrap().value, 12);
        let edit = s
            .reply("I put 5 clips in each box instead. How many clips?")
            .unwrap();
        assert_eq!(edit.placement.unwrap().application.unwrap().value, expected);
        for (who, n) in [(other, 12), (selection, expected)] {
            let answer = s.reply(&format!("How many clips are in {who}?")).unwrap();
            assert_eq!(answer.placement.unwrap().application.unwrap().value, n);
        }
    }
}

#[test]
#[ignore = "requires the pinned EWT and OEWN resources"]
fn located_counts_preserve_the_two_live_readings_and_next_turn() {
    let (r, lex) = resources();
    for (i, where_) in ["in the drawer", "in the cupboard"].iter().enumerate() {
        let mut s = Session::new(&r, &lex);
        let a = s
            .reply("There are 4 washers in the drawer and 11 in the cupboard.")
            .unwrap();
        assert_eq!(a.kind, Kind::Observe, "{a:?}");
        let o = a.observations.unwrap();
        assert_eq!(o.counts.len(), 2);
        assert_eq!(o.counts[0].unit, o.counts[1].unit);
        assert_eq!(o.counts[1].inherited, Some(o.counts[0].amount));
        let b = s.reply("How many washers are there?").unwrap();
        assert_eq!(b.kind, Kind::Clarify, "{b:?}");
        assert_eq!(b.observations.unwrap().surviving, [0, 1]);
        let c = s.reply(where_).unwrap();
        assert_eq!(c.kind, Kind::Answer);
        let review = c.observations.unwrap();
        assert_eq!(review.selected, Some(i));
        assert_eq!(review.excluded, [1 - i]);
        assert_eq!((review.revisions, review.checked), (1, 3));
        assert!(c.text.contains(&[4, 11][i].to_string()));
        let d = s.reply("How many washers are there altogether?").unwrap();
        assert_eq!(d.kind, Kind::Answer, "{d:?}");
        assert_eq!(d.observations.unwrap().sum.unwrap().1, 15);
        assert!(d.text.contains("separate"));
        let e = s.reply("How many washers are in the drawer?").unwrap();
        assert_eq!(e.observations.unwrap().selected, Some(0));
        s.reply("reset").unwrap();
        assert_ne!(
            s.reply("How many washers are in the drawer?").unwrap().kind,
            Kind::Answer
        );
    }
}

#[test]
#[ignore = "requires the pinned EWT and OEWN resources"]
fn observed_counts_keep_scope_and_citations() {
    let (r, lex) = resources();
    let mut s = Session::new(&r, &lex);
    let words = "I put 4 lemons in the bowl by the door and 9 in the fridge.";
    s.reply(words).unwrap();
    let hit = s.reply("How many lemons are in the bowl?").unwrap();
    let o = hit.observations.unwrap();
    assert_eq!(
        o.counts[o.selected.unwrap()]
            .restriction
            .unwrap()
            .text(&[words]),
        Some("by the door")
    );
    let other = s.reply("And how many did I put in the fridge?").unwrap();
    assert_eq!(other.observations.unwrap().selected, Some(1));
    assert_ne!(
        s.reply("How many lemons are on the fridge?").unwrap().kind,
        Kind::Answer
    );
    for (first, second) in [(6, 6), (2, 11)] {
        let mut s = Session::new(&r, &lex);
        s.reply(&format!("There are {first} lemons in the bowl."))
            .unwrap();
        s.reply(&format!("There are {second} lemons in the fridge."))
            .unwrap();
        for (i, q) in [
            (1, "How many lemons are in the fridge?"),
            (0, "How many lemons are in the bowl?"),
        ] {
            let hit = s.reply(q).unwrap();
            let o = hit.observations.unwrap();
            assert_eq!(o.selected, Some(i));
            assert_eq!(o.counts[i].amount.turn, i);
            assert_eq!(o.counts[i].value, [first, second][i]);
        }
    }
}

#[test]
#[ignore = "requires the pinned EWT and OEWN resources"]
fn counts_are_never_implicit_edits_transfers_or_rates() {
    let (r, lex) = older_readers();
    const QUESTION: &str = "How many lemons are in the bowl?";
    for line in [
        "There are not 4 lemons in the bowl.",
        "There are 4 lemons in the bowl or 9 in the fridge.",
        "There are 4 lemons per bag in the bowl.",
        "If there are 4 lemons in the bowl.",
        "I removed 4 lemons from the bowl.",
        "There are 4 lemons in the red bowl.",
        "There are -4 lemons in the bowl.",
        "There are 4.5 lemons in the bowl.",
        "There are 4 lemons in the bowl?",
        "There are 4 lemons in each bowl.",
        "There are 4 lemons in the bowl and 7 in the fridge if needed.",
    ] {
        let mut s = Session::new(&r, &lex);
        let a = s.reply(line).unwrap();
        assert!(
            a.observations.is_none() || line.contains("red bowl"),
            "{a:?}"
        );
        assert_ne!(s.reply(QUESTION).unwrap().kind, Kind::Answer, "{line}");
    }
    for next in [
        "I took some out of the bowl.",
        "I gave them away.",
        "If I added 7 lemons to the bowl.",
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply("There are 4 lemons in the bowl.").unwrap();
        s.reply(next).unwrap();
        assert_ne!(s.reply(QUESTION).unwrap().kind, Kind::Answer);
    }
    let mut s = Session::new(&r, &lex);
    s.reply("There are 4 lemons in the bowl.").unwrap();
    s.reply("There are 6 lemons in the bowl.").unwrap();
    let b = s.reply(QUESTION).unwrap();
    assert_eq!(b.kind, Kind::Clarify, "{b:?}");
    assert_eq!(b.observations.unwrap().surviving, [0, 1]);
    assert_ne!(
        s.reply("How many lemons are there altogether?")
            .unwrap()
            .kind,
        Kind::Answer
    );
}

#[test]
#[ignore = "requires the pinned EWT and OEWN resources"]
fn count_disputes_require_qualified_local_evidence() {
    let (r, lex) = resources();
    let mut s = Session::new(&r, &lex);
    let first = "There are 6 books on the shelf in the hall.";
    s.reply(first).unwrap();
    s.reply("There are 4 books on the shelf in the office.")
        .unwrap();
    let conflict = s.reply("How many books are on the shelf?").unwrap();
    assert_eq!(conflict.kind, Kind::Clarify, "{conflict:?}");
    assert!(conflict.text.contains("office") && conflict.text.contains("hall"));
    let chosen = s.reply("on the shelf in the hall").unwrap();
    assert_eq!(chosen.observations.unwrap().selected, Some(0));
    assert!(
        s.reply("How many books are on the shelf in the office?")
            .unwrap()
            .text
            .contains("4 books")
    );
    for answer in ["9", "4", "17"] {
        let mut s = Session::new(&r, &lex);
        s.reply("There are 9 books on the shelf.").unwrap();
        s.reply("There are 4 books on the shelf.").unwrap();
        let q = "How many books are on the shelf?";
        assert_eq!(s.reply(q).unwrap().kind, Kind::Clarify);
        let choice = s.reply(answer).unwrap();
        if answer == "17" {
            assert_ne!(choice.kind, Kind::Answer);
            continue;
        }
        for result in [choice, s.reply(q).unwrap()] {
            assert_eq!(result.kind, Kind::Answer);
            assert_eq!(result.selected_by.unwrap().turn, 3);
            assert!(result.text.contains(&format!("{answer} books")));
        }
    }
    let mut s = Session::new(&r, &lex);
    s.reply(first).unwrap();
    s.reply(first).unwrap();
    let hit = s.reply("How many books are on the shelf?").unwrap();
    assert_eq!(hit.kind, Kind::Answer);
    assert_eq!(hit.observations.unwrap().surviving, [0, 1]);
}

#[test]
#[ignore = "requires the pinned EWT and OEWN resources"]
fn scoped_counts_compare_neural_and_structural_on_reversed_places() {
    use corollary_executor::v1::session::Policy;
    let (r, mut lex) = resources();
    for policy in [Policy::Structural, Policy::Joint] {
        lex = lex.with_policy(policy);
        let mut hits = [0; 3];
        for (a, b) in [("drawer", "cupboard"), ("cupboard", "drawer")] {
            for (site, expected) in [(a, 6), (b, 8)] {
                let mut s = Session::new(&r, &lex);
                let raw = format!(
                    "There are 6 glippets in the {a} and 8 in the {b}. How many glippets are in the {site}?"
                );
                let reply = s.reply(&raw).unwrap();
                assert_eq!(reply.kind, Kind::Answer, "{raw} {reply:?}");
                let obs = reply.observations.unwrap();
                for (i, j) in [0, 1, obs.selected.unwrap()].into_iter().enumerate() {
                    hits[i] += usize::from(obs.counts[j].value == expected);
                }
                assert_eq!(
                    reply.partial.unwrap().questions[0].heads[0]
                        .scores
                        .is_some(),
                    policy == Policy::Joint
                );
            }
        }
        assert_eq!(hits, [2, 2, 4]);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn exact_turns_explain_the_original_operation_without_asserting_a_premise() {
    let (r, lex) = resources();
    let mut chat = Session::new(&r, &lex);
    let op = chat.reply(" (8-11)*4 ").unwrap();
    assert_eq!(op.text, "-12");
    assert!(op.json().contains(r#""source":[0,0,10]"#));
    for q in ["Why?", "Show me the math"] {
        let follow = chat.reply(q).unwrap();
        assert!(follow.text.contains("“(8-11)*4”"));
        assert_eq!(follow.expression, op.expression);
    }
    let logic = chat.reply("NOT true AND false").unwrap();
    assert_eq!(logic.text, "False");
    assert!(logic.json().contains(r#""value":false"#));
    assert_eq!(chat.reply("reset").unwrap().kind, Kind::Reset);
    for raw in ["Why?", "I think 4-3", "true or 2", "8/3", "0/0", "6"] {
        assert!(chat.reply(raw).unwrap().expression.is_none());
    }
    chat.reply("reset").unwrap();
    introduce(&mut chat, RATE, AMOUNTS, OWNERS);
    assert_eq!(chat.reply("9+6").unwrap().text, "15");
    let result = chat.reply(BOB).unwrap();
    answer(&chat, &result, "Bob", "violet", 36);
    assert!(chat.reply("Why?").unwrap().expression.is_none());
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn exact_calculations_suspend_unconfirmed_choices() {
    let (r, lex) = resources();
    let mut chat = Session::new(&r, &lex);
    introduce(&mut chat, RATE, AMOUNTS, OWNERS);
    chat.reply(REVERSED).unwrap();
    let dispute = chat.reply(BOB).unwrap();
    assert_eq!(dispute.kind, Kind::Clarify);
    assert_eq!(dispute.readings.len(), 2);
    assert_eq!(chat.reply("2+2").unwrap().text, "4");
    assert!(chat.reply("Why?").unwrap().expression.is_some());
    let stale = chat.reply("amber").unwrap();
    assert_eq!(stale.kind, Kind::Clarify);
    assert_eq!(stale.readings, dispute.readings);
    assert!(stale.selected_by.is_none());
    let confirmed = chat.reply("amber").unwrap();
    answer(&chat, &confirmed, "Bob", "amber", 24);
    assert_eq!(confirmed.selected_by.unwrap().turn, 8);

    let mut chat = Session::new(&r, &lex);
    chat.reply("I packed 7 trays with 6 lemon tarts on each tray.")
        .unwrap();
    let offered = chat
        .reply("I packed 7 trays with 8 lemon tarts on each tray. How many lemon tarts?")
        .unwrap();
    assert_eq!(offered.kind, Kind::Clarify);
    assert!(offered.batches.is_some());
    assert_eq!(chat.reply("2+2").unwrap().text, "4");
    let stale = chat.reply("6 lemon tarts").unwrap();
    assert_ne!(stale.kind, Kind::Answer);
    assert!(stale.selected_by.is_none());
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn exact_calculation_expires_one_turn_scope_and_keeps_reported_values() {
    let (r, lex) = resources();
    let mut chat = Session::new(&r, &lex);
    introduce(&mut chat, RATE, AMOUNTS, OWNERS);
    let hypothetical = chat
        .reply("If Alice has violet and Bob has amber.")
        .unwrap();
    assert_eq!(hypothetical.kind, Kind::Observe);
    assert_eq!(chat.reply("2+2?").unwrap().text, "4");
    let actual = chat.reply(BOB).unwrap();
    answer(&chat, &actual, "Bob", "violet", 36);
    assert!(!actual.temporary);

    let mut chat = Session::new(&r, &lex);
    chat.reply("I'm baking cookies.").unwrap();
    chat.reply("It calls for 3 eggs for every dozen cookies.")
        .unwrap();
    assert_eq!(chat.reply("2+2").unwrap().text, "4");
    let stale = chat
        .reply("How many eggs do I need for 64 cookies?")
        .unwrap();
    assert_ne!(stale.kind, Kind::Answer);

    let mut chat = Session::new(&r, &lex);
    chat.reply("There are 6 books on the shelf in the hall.")
        .unwrap();
    assert_eq!(chat.reply("2+2").unwrap().text, "4");
    let count = chat
        .reply("How many books are on the shelf in the hall?")
        .unwrap();
    assert_eq!(count.kind, Kind::Answer);
    let counts = count.observations.unwrap();
    assert_eq!(counts.counts[counts.selected.unwrap()].value, 6);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn checked_bindings_revisit_the_place_and_keep_the_original_evidence() {
    use corollary_executor::v1::session::Policy;
    let (r, lex) = resources();
    let statement = "The box contains 5 lemons. The bag holds 8 lemons.";
    let mut s = Session::new(&r, &lex);
    let seen = s.reply(statement).unwrap().observations.unwrap();
    assert_eq!(seen.links.len(), 2);
    for (c, link) in seen.counts.iter().zip(&seen.links) {
        let roles = link.proposals.accepted.unwrap();
        assert_eq!(roles.item, Some(c.unit));
        assert_eq!(roles.number, Some(c.amount));
        assert_eq!(roles.predicate, Some(c.predicate));
        assert_eq!(link.container_path.last(), Some(&3099154));
    }
    let choice = s.reply("How many lemons are there?").unwrap();
    assert_eq!(choice.kind, Kind::Clarify);
    assert_eq!(choice.observations.unwrap().surviving.len(), 2);
    let first = s.reply("in the box").unwrap();
    assert!(first.text.contains("5 lemons in the box"), "{first:?}");
    assert_ne!(first.observations.unwrap().revisions, 0);
    assert_eq!(s.reply("8-3").unwrap().text, "5");
    let other = s.reply("How many lemons does the bag contain?").unwrap();
    assert!(other.text.contains("8 lemons in the bag"), "{other:?}");
    assert!(other.json().contains(r#""bindings""#));
    assert_eq!(other.observations.unwrap().selected, Some(1));
    let bare = lex.with_policy(Policy::Structural);
    let mut control = Session::new(&r, &bare);
    control.reply(statement).unwrap();
    assert_ne!(
        control
            .reply("How many lemons are in the box?")
            .unwrap()
            .kind,
        Kind::Answer
    );
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn a_site_and_a_number_do_not_establish_present_contents() {
    let (r, lex) = resources();
    for (premise, query) in [
        (
            "The box contains 5 lemons.",
            "How many lemons are on the box?",
        ),
        (
            "The box contains 5 lemons.",
            "How many red lemons are in the box?",
        ),
        (
            "The box contains 5 lemons.",
            "How many lemons are in the red box?",
        ),
        (
            "The box might contain 5 lemons.",
            "How many lemons are in the box?",
        ),
        (
            "The box does not contain 5 lemons.",
            "How many lemons are in the box?",
        ),
        (
            "The box contains 5 lemons per tray.",
            "How many lemons are in the box?",
        ),
        (
            "The box can hold 5 lemons.",
            "How many lemons are in the box?",
        ),
        (
            "I put 5 lemons in the box.",
            "How many lemons does the box contain?",
        ),
        (
            "5 lemons are on the box.",
            "How many lemons does the box contain?",
        ),
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply(premise).unwrap();
        let reply = s.reply(query).unwrap();
        assert_ne!(reply.kind, Kind::Answer, "{premise} {query} {reply:?}");
    }
    let mut s = Session::new(&r, &lex);
    s.reply("6 books are on the top shelf.").unwrap();
    assert!(
        s.reply("How many books on the top shelf?")
            .unwrap()
            .text
            .contains("6 books")
    );
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn two_items_preserve_original_edges_and_disambiguate_without_writing() {
    use corollary_executor::v1::session::Policy;
    let (r, lex) = resources();
    let structural = Predicates::load(
        &std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
            .join("target/release/ordinary-senses-v9.tsv"),
    )
    .unwrap()
    .with_policy(Policy::Structural);
    for lex in [&lex, &structural] {
        for (report, choice, index, answer, other) in [
            (
                "The cedar box holds four pins and two clips.",
                "clips",
                1,
                "2 clips",
                "4 pins",
            ),
            (
                "The cedar box holds two clips and four pins.",
                "pins",
                1,
                "4 pins",
                "2 clips",
            ),
            (
                "The cedar box holds four pins and four clips.",
                "pins",
                0,
                "4 pins",
                "4 clips",
            ),
        ] {
            let mut s = Session::new(&r, lex);
            let initial = s.reply(report).unwrap();
            let proof = initial.observations.unwrap();
            let pair = &proof.pairs[0];
            assert_eq!(
                pair.amounts,
                [proof.counts[0].amount, proof.counts[1].amount]
            );
            assert_eq!(pair.join.text(&[report]), Some("and"));
            assert_eq!(pair.container_path.last(), Some(&3099154));
            assert_eq!(pair.proposals.is_empty(), std::ptr::eq(lex, &structural));
            for (c, (span, g)) in proof.counts.iter().zip(&pair.proposals) {
                assert_eq!(c.amount, *span);
                let frame = g.accepted.unwrap();
                assert_eq!(frame.item, Some(c.unit));
                assert_eq!(frame.predicate, Some(c.predicate));
                assert_eq!(frame.site.unwrap().text(&[report]), Some("cedar box"));
                assert_eq!(g.tokens.len(), 9);
            }
            let ask = s.reply("How many are in the cedar box?").unwrap();
            assert_eq!(ask.kind, Kind::Clarify);
            assert!(ask.text.contains("pins") && ask.text.contains("clips"));
            assert_eq!(ask.observations.unwrap().surviving, [0, 1]);
            let hit = s.reply(choice).unwrap();
            assert!(hit.text.contains(answer) && hit.text.contains("turn 1"));
            assert!(hit.json().contains(r#""writes":0"#));
            assert_eq!(
                hit.selected_by.unwrap().text(&[report, "", choice]),
                Some(choice)
            );
            let o = hit.observations.unwrap();
            assert!(o.revisions > 0);
            assert_eq!(o.selected, Some(index));
            assert_eq!(o.excluded, [1 - index]);
            assert_eq!(o.counts, proof.counts);
            let q = format!(
                "How many {} are in the cedar box?",
                other.split_once(' ').unwrap().1
            );
            assert!(s.reply(&q).unwrap().text.contains(other));
        }
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn paired_arguments_require_scope_and_safe_followups() {
    let (r, lex) = older_readers();
    for report in [
        "The box contains 5 pins or 8 clips.",
        "The box might contain 5 pins and 8 clips.",
        "The box does not contain 5 pins and 8 clips.",
        "The box contains 5 pins and 8 clips per pack.",
        "The box contains 5 pins and 8 pins.",
        "The box contains 5 pins and 8 blue pins.",
        "The box contains 5 pins and 8 clips?",
        "5 pins and 8 clips in the box.",
        "The box contains 5 pins and -8 clips.",
        "The box contains 5 pins and 8 clips if full.",
    ] {
        let mut s = Session::new(&r, &lex);
        let opening = s.reply(report).unwrap();
        assert!(opening.observations.is_none(), "{report}");
        assert_ne!(
            s.reply("How many pins are in the box?").unwrap().kind,
            Kind::Answer
        );
    }
    for q in [
        "How many pins are on the box?",
        "How many red pins are in the box?",
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply("The box contains 5 pins and 8 clips.").unwrap();
        assert_ne!(s.reply(q).unwrap().kind, Kind::Answer);
    }
    let mut s = Session::new(&r, &lex);
    s.reply("The box contains 5 pins and 8 clips.").unwrap();
    let both = s
        .reply("How many pins and clips are in the box altogether?")
        .unwrap();
    assert!(both.text.contains("that's 13 pins and clips"), "{}", both.text);
    let mut s = Session::new(&r, &lex);
    let report = s
        .reply("The box might contain 5 pins and 8 clips.")
        .unwrap();
    assert_eq!(report.partial.unwrap().anchors.len(), 2);
    let mut s = Session::new(&r, &lex);
    s.reply("The box contains 5 pins and 8 clips.").unwrap();
    s.reply("The bag contains 6 pins and 9 clips.").unwrap();
    let choice = s.reply("How many pins are there?").unwrap();
    assert_eq!(choice.observations.unwrap().surviving, [0, 2]);
    assert!(s.reply("in the bag").unwrap().text.contains("6 pins"));
    assert!(
        s.reply("How many clips are in the box?")
            .unwrap()
            .text
            .contains("8 clips")
    );
    let mut s = Session::new(&r, &lex);
    s.reply("4 books and 5 cups are on the table.").unwrap();
    assert!(
        s.reply("How many cups are on the table?")
            .unwrap()
            .text
            .contains("5 cups")
    );
    assert_eq!(s.reply("6+5").unwrap().text, "11");
    assert!(
        s.reply("How many books are on the table?")
            .unwrap()
            .text
            .contains("4 books")
    );
    s.reply("I moved some of them.").unwrap();
    assert_ne!(
        s.reply("How many books are on the table?").unwrap().kind,
        Kind::Answer
    );
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn check_each_disputed_dependency_before_reusing_the_count() {
    use corollary_executor::v1::session::PairCheck;
    let (r, lex) = older_readers();
    let opening = "In the garage, there are eleven rolled maps and eight books.";
    let ask = "How many rolled maps are in the garage?";
    let mut s = Session::new(&r, &lex);
    let report = s.reply(opening).unwrap().observations.unwrap();
    let proof = report.pairs[0].recheck.as_ref().unwrap();
    let source = [opening];
    assert_eq!(
        proof
            .requests
            .iter()
            .map(|x| x.text(&source).unwrap())
            .collect::<Vec<_>>(),
        ["eleven", "rolled"]
    );
    assert_eq!(proof.checked, 4);
    assert!(
        proof
            .evidence
            .iter()
            .all(|(at, line)| at.text(&source).is_some() && *line > 0)
    );
    assert!(s.reply(ask).unwrap().text.contains("11 rolled maps"));
    assert!(s.reply("And the books?").unwrap().text.contains("8 books"));
    let mut s = Session::new(&r, &lex);
    let locker = "The locker contains two rolled maps and seven cloth patches.";
    s.reply(locker).unwrap();
    assert!(
        s.reply("How many cloth patches?")
            .unwrap()
            .text
            .contains("7 cloth patches")
    );
    let q = "How many rolled maps does it contain?";
    let answer = s.reply(q).unwrap();
    assert!(answer.text.contains("2 rolled maps"));
    let link = answer.partial.unwrap().antecedent.unwrap();
    let turns = [locker, "", q];
    assert_eq!(link.mention.text(&turns), Some("it"));
    assert_eq!(link.subject.text(&turns), Some("The locker"));
    for q in [
        "How many rolled maps does he contain?",
        "How many maps does it contain?",
        "How many rolled maps does it need?",
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply(locker).unwrap();
        assert_ne!(s.reply(q).unwrap().kind, Kind::Answer, "{q}");
    }
    for unsafe_text in [
        "In the box, there are four more pens and eight clips.",
        "In the garage, there might be eleven rolled maps and eight books.",
        "In the garage, there are eleven rolled maps or eight books.",
        "In the garage, there are eleven rolled maps and eight books per shelf.",
        "In the garage, there are eleven rolled maps and eight books?",
        "In the garage, there are not eleven rolled maps and eight books.",
    ] {
        let mut s = Session::new(&r, &lex);
        assert!(
            s.reply(unsafe_text).unwrap().observations.is_none(),
            "{unsafe_text}"
        );
        assert_ne!(s.reply(ask).unwrap().kind, Kind::Answer);
    }
    let frozen = lex.with_pair_check(PairCheck::NoReview);
    let mut s = Session::new(&r, &frozen);
    assert!(s.reply(opening).unwrap().observations.is_none());
    assert_ne!(s.reply(ask).unwrap().kind, Kind::Answer);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn a_site_clarification_changes_only_the_disputed_attachment() {
    let (r, lex) = resources();
    let report = "There are 4 apples and 7 pears in the basket.";
    let ask = "How many apples are in the basket?";
    let mut s = Session::new(&r, &lex);
    s.reply(report).unwrap();
    let answer = s.reply("How many apples?").unwrap();
    assert!(answer.text.contains("4 apples") && !answer.text.contains("basket"));
    assert!(
        s.reply("And the pears?")
            .unwrap()
            .text
            .contains("7 pears in the basket")
    );
    assert!(!s.reply("And the apples?").unwrap().text.contains("basket"));
    assert_eq!(s.reply(ask).unwrap().kind, Kind::Clarify);
    let query = s.reply("In the basket?").unwrap();
    assert_eq!(query.kind, Kind::Clarify);
    assert!(query.observations.unwrap().pairs[0].confirmed.is_none());
    for (place, shared) in [("In the basket.", true), ("On the table.", false)] {
        let mut s = Session::new(&r, &lex);
        let opened = s.reply(report).unwrap();
        assert!(opened.json().contains(r#""site_scopes":["both","second"]"#));
        let old = opened.observations.unwrap();
        let question = s.reply(ask).unwrap();
        assert_eq!(question.kind, Kind::Clarify);
        assert!(question.text.contains("Where are the apples?"));
        let clarified = s.reply(place).unwrap();
        assert!(clarified.json().contains(r#""writes":0"#));
        let state = clarified.observations.as_ref().unwrap();
        assert_eq!(state.counts[1], old.counts[1]);
        assert_eq!(state.pairs[0].second_only, !shared);
        assert_eq!(state.pairs[0].confirmed.unwrap().turn, 2);
        assert_eq!(clarified.selected_by, state.pairs[0].confirmed);
        assert!(state.revisions > 0);
        if shared {
            assert_eq!(clarified.kind, Kind::Answer);
            assert!(
                clarified
                    .text
                    .contains("4 apples in the basket. I used turns 1 and 3")
            );
            assert!(clarified.json().contains(r#""site_scopes":["both"]"#));
        } else {
            assert_eq!(clarified.kind, Kind::Observe);
            assert!(clarified.json().contains(r#""site_scopes":["second"]"#));
            assert!(!clarified.text.contains('4'));
            assert!(
                s.reply("How many apples are on the table?")
                    .unwrap()
                    .text
                    .contains("4 apples on the table. I used turns 1 and 3")
            );
        }
        let other = s.reply("How many pears are in the basket?").unwrap();
        assert!(other.text.contains("7 pears in the basket. I used turn 1."));
        if !shared {
            assert_ne!(s.reply(ask).unwrap().kind, Kind::Answer);
        }
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn unions_require_overlap_and_keep_the_report_after_a_failed_read() {
    use corollary_executor::v1::session::PairCheck;
    let (r, lex) = resources();
    const OPEN: &str = "The box contains 5 red pins and 7 brass pins.";
    const ASK: &str = "How many pins are in the box?";
    for (n, want) in [("0", 12), ("zero", 12), ("two", 10), ("5", 7)] {
        let mut s = Session::new(&r, &lex);
        let before = s.reply(OPEN).unwrap().observations.unwrap();
        let ask = s.reply(ASK).unwrap();
        assert_eq!(ask.kind, Kind::Clarify);
        let q = ask.observations.unwrap().group_query.unwrap();
        assert_eq!((q.bounds.lower, q.bounds.upper), (7, 12));
        assert!(q.overlap.is_none());
        let total = s.reply(n).unwrap();
        assert!(
            total
                .text
                .contains(&format!("{want} pins. I used turns 1 and 3")),
            "{n}: {}",
            total.text
        );
        assert!(total.json().contains(r#""writes":0"#));
        let o = total.observations.unwrap();
        assert_eq!(o.counts, before.counts);
        assert!(o.preference.is_none());
        let subset = s.reply("How many pins are red?").unwrap();
        assert!(subset.text.contains("5 red pins"));
        assert_eq!(subset.observations.unwrap().excluded, [1]);
        let again = s.reply(ASK).unwrap();
        assert_eq!(again.text, total.text);
    }
    let mut s = Session::new(&r, &lex);
    s.reply(OPEN).unwrap();
    s.reply(ASK).unwrap();
    let impossible = s.reply("8").unwrap();
    assert_eq!(impossible.kind, Kind::Clarify);
    assert!(
        impossible.observations.unwrap().pairs[0]
            .intersection
            .is_none()
    );
    assert!(
        s.reply("3")
            .unwrap()
            .text
            .contains("9 pins. I used turns 1 and 4")
    );
    let missing = s.reply("How many pins are purple?").unwrap();
    assert_eq!(missing.kind, Kind::Defer);
    assert!(missing.observations.unwrap().selected.is_none());
    assert!(
        s.reply("How many are red?")
            .unwrap()
            .text
            .contains("5 red pins")
    );
    let uncertain = s.reply("How many of them are brass?").unwrap();
    assert_eq!(uncertain.kind, Kind::Clarify);
    assert!(
        uncertain
            .observations
            .unwrap()
            .group_query
            .unwrap()
            .competing_subset
            .is_some()
    );
    assert!(
        s.reply("How many brass pins?")
            .unwrap()
            .text
            .contains("7 brass pins")
    );
    let control = lex.with_pair_check(PairCheck::ExactUnit);
    let mut s = Session::new(&r, &control);
    s.reply(OPEN).unwrap();
    assert_eq!(s.reply(ASK).unwrap().kind, Kind::Defer);
    assert_ne!(s.reply("How many are red?").unwrap().kind, Kind::Answer);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn object_filters_do_not_require_a_set_total_or_shared_location() {
    let (r, lex) = resources();
    let mut s = Session::new(&r, &lex);
    let report = "There are eleven red folders and two blue folders on the top shelf.";
    s.reply(report).unwrap();
    let broad = s
        .reply("How many folders are on that shelf in all?")
        .unwrap();
    assert_eq!(broad.kind, Kind::Clarify);
    assert!(broad.text.contains("Where are the red folders?"));
    let o = broad.observations.unwrap();
    assert_eq!(o.surviving, [0, 1]);
    assert!(o.selected.is_none() && o.pairs[0].confirmed.is_none());
    let q = s.reply("How many are blue?").unwrap();
    assert!(q.text.contains("2 blue folders"));
    assert!(q.observations.unwrap().pairs[0].confirmed.is_none());
    let mut s = Session::new(&r, &lex);
    s.reply(report).unwrap();
    s.reply("How many folders are on the top shelf?").unwrap();
    assert_eq!(s.reply("On the top shelf.").unwrap().kind, Kind::Clarify);
    assert!(
        s.reply("0")
            .unwrap()
            .text
            .contains("13 folders. I used turns 1, 3 and 4")
    );
    let mut s = Session::new(&r, &lex);
    s.reply("In the hallway cupboard, there are 7 green towels and 4 grey towels.")
        .unwrap();
    let broad = s.reply("How many towels are in the cupboard?").unwrap();
    assert!(broad.text.contains("hallway cupboard") && broad.kind == Kind::Clarify);
    let hit = s.reply("And how many are grey?").unwrap();
    assert!(hit.text.contains("4 grey towels") && hit.text.contains("hallway cupboard"));
    let mut s = Session::new(&r, &lex);
    let seats = s
        .reply("Dana says there are 10 seats open. Eli says there are 6 seats open.")
        .unwrap();
    assert_eq!(seats.kind, Kind::Observe);
    assert!(seats.competing_reports.is_some());
    assert!(
        !s.reply("How many open seats did Eli report?")
            .unwrap()
            .text
            .contains("rate")
    );
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn category_reads_check_action_identity_and_stop_after_an_unverified_change() {
    let (r, lex) = older_readers();
    let purchase = "I bought 5 paper cups and 9 metal cups.";
    for question in [
        "How many cups did we buy?",
        "How many cups did I pack?",
        "How many cups do I buy?",
    ] {
        let mut s = Session::new(&r, &lex);
        let opening = s.reply(purchase).unwrap();
        let pair = opening.observations.unwrap().pairs.remove(0);
        assert_eq!(pair.event.unwrap().subject.text(&[purchase]), Some("I"));
        assert_eq!(s.reply(question).unwrap().kind, Kind::Defer);
        assert!(
            s.reply("How many paper cups did I buy?")
                .unwrap()
                .text
                .contains("5 paper cups")
        );
    }
    for interruption in [
        "I gave the cups away.",
        "I moved some of them.",
        "If I gave away 2 cups, how many are left?",
        "I sold four. How many are left?",
        "reset",
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply(purchase).unwrap();
        assert_eq!(
            s.reply("How many cups did I buy?").unwrap().kind,
            Kind::Clarify
        );
        assert!(
            s.reply("How many of them are metal?")
                .unwrap()
                .text
                .contains("9 metal cups")
        );
        s.reply(interruption).unwrap();
        assert_ne!(
            s.reply("How many are paper?").unwrap().kind,
            Kind::Answer,
            "{interruption}"
        );
    }
    for bad in [
        "I did not buy 5 paper cups and 9 metal cups.",
        "I might buy 5 paper cups and 9 metal cups.",
        "I bought 5 paper cups or 9 metal cups.",
        "I bought 5 paper cups and 9 metal cups?",
        "I bought 5 paper cups and 9 metal cups each.",
    ] {
        let mut s = Session::new(&r, &lex);
        assert!(s.reply(bad).unwrap().observations.is_none(), "{bad}");
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn local_claims_recheck_only_the_disputed_site_when_needed() {
    use corollary_executor::v1::session::PairCheck;
    let (r, lex) = resources();
    let opening = "I tucked seven wool scarves into the top drawer and four silk scarves into the bottom drawer.";
    let mut s = Session::new(&r, &lex);
    let evidence = s.reply(opening).unwrap().observations.unwrap();
    let local = evidence.pairs[0].local.as_ref().unwrap();
    assert_eq!(local.disputed, [true; 2]);
    assert_eq!(local.noun_forms, [4150962, 4151306]);
    assert!(local.senses.contains(&1392430));
    let first = s.reply("How many of the scarves are wool?").unwrap();
    assert!(first.text.contains("7 wool scarves"));
    assert!(
        first.observations.unwrap().pairs[0]
            .local
            .as_ref()
            .unwrap()
            .role_checks
            .is_empty()
    );
    let next = s.reply("What about the silk ones?").unwrap();
    assert!(next.text.contains("4 silk scarves"));
    let placed = s
        .reply("How many scarves did I tuck into the top drawer?")
        .unwrap();
    assert!(
        placed.text.contains("7 wool scarves into the top drawer"),
        "{}",
        placed.text
    );
    let confirmed = placed.observations.unwrap();
    assert_eq!(
        confirmed.pairs[0].local.as_ref().unwrap().role_checks.len(),
        2
    );
    let later = s.reply("And into the bottom drawer?").unwrap();
    assert!(later.text.contains("4 silk scarves into the bottom drawer"));
    let alternate = lex.with_pair_check(PairCheck::NoReview);
    let mut control = Session::new(&r, &alternate);
    control.reply(opening).unwrap();
    assert_eq!(
        control
            .reply("How many of the scarves are wool?")
            .unwrap()
            .kind,
        Kind::Answer
    );
    assert_ne!(
        control
            .reply("How many scarves did I tuck into the top drawer?")
            .unwrap()
            .kind,
        Kind::Answer
    );
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn location_switch_changes_the_action_answer_only() {
    let (r, lex) = resources();
    for (a, b, n) in [("hallway", "office", 8), ("office", "hallway", 3)] {
        let mut s = Session::new(&r, &lex);
        let opening =
            format!("We hung 3 landscape prints in the {a} and 8 portrait prints in the {b}.");
        s.reply(&opening).unwrap();
        let property = s.reply("How many prints are landscape?").unwrap();
        assert!(property.text.contains("3 landscape prints"));
        let place = s
            .reply("How many prints did we hang in the office?")
            .unwrap();
        assert!(place.text.contains(&format!("that's {n} ")));
        assert!(place.text.contains("in the office"));
        assert!(place.json().contains(r#""writes":0"#));
        let other = s.reply("And in the hallway?").unwrap();
        assert!(other.text.contains(&format!("that's {} ", 11 - n)));
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn an_event_location_does_not_establish_current_inventory() {
    let (r, lex) = resources();
    let mut s = Session::new(&r, &lex);
    s.reply("I destroyed 7 wool scarves in the kitchen and 4 silk scarves in the office.")
        .unwrap();
    for q in [
        "How many scarves are there in the kitchen?",
        "How many wool scarves are in the kitchen?",
        "How many scarves did we destroy in the kitchen?",
        "How many scarves did I pack in the office?",
    ] {
        assert_eq!(s.reply(q).unwrap().kind, Kind::Defer, "{q}");
    }
    let action = s
        .reply("How many scarves did I destroy in the kitchen?")
        .unwrap();
    assert!(
        action.text.contains("7 wool scarves in the kitchen"),
        "{}",
        action.text
    );
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn a_group_choice_does_not_confirm_an_uncertain_site() {
    let (r, lex) = resources();
    for opening in [
        "I packed 7 wool scarves in the office and 4 silk scarves at the office.",
        "I packed 7 wool scarves at the office and 4 silk scarves in the office.",
        "I packed 7 wool scarves and 4 silk scarves at the office.",
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply(opening).unwrap();
        let ask = "How many scarves did I pack at the office?";
        assert_eq!(s.reply(ask).unwrap().kind, Kind::Clarify, "{opening}");
        let chosen = s.reply("Silk scarves.").unwrap();
        assert!(chosen.text.contains("4 silk scarves") && !chosen.text.contains("office"));
        assert_eq!(chosen.selected_by.unwrap().turn, 2);
        assert_eq!(s.reply(ask).unwrap().kind, Kind::Clarify);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn whole_frame_control_and_actual_interruption() {
    use corollary_executor::v1::session::PairCheck;
    let (r, lex) = resources();
    let opening = "I packed 7 wool scarves and 4 silk scarves in the office.";
    let q = "How many scarves are wool?";
    let mut s = Session::new(&r, &lex);
    s.reply(opening).unwrap();
    assert!(s.reply(q).unwrap().text.contains("7 wool scarves"));
    s.reply("I took them all home.").unwrap();
    assert_ne!(s.reply(q).unwrap().kind, Kind::Answer);
    let control = lex.with_pair_check(PairCheck::WholeFrame);
    let mut all = Session::new(&r, &control);
    all.reply(opening).unwrap();
    assert_ne!(all.reply(q).unwrap().kind, Kind::Answer);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn no_local_count_from_unasserted_or_qualified_actions() {
    let (r, lex) = older_readers();
    for opening in [
        "Suppose I tucked seven wool scarves and four silk scarves in the drawer.",
        "I did not pack 7 wool scarves and 4 silk scarves.",
        "I might pack 7 wool scarves and 4 silk scarves.",
        "I packed 7 wool scarves or 4 silk scarves.",
        "I packed 7 wool scarves and 4 silk scarves?",
        "I packed 7 wool scarves and 4 silk scarves each.",
        "They thought I packed 7 wool scarves and 4 silk scarves.",
    ] {
        let mut s = Session::new(&r, &lex);
        let before = s.reply(opening).unwrap();
        assert!(before.observations.is_none(), "{opening}");
        let q = s.reply("How many scarves are wool?").unwrap();
        assert_ne!(q.kind, Kind::Answer, "{opening}");
        assert!(q.json().contains(r#""writes":0"#));
    }
}

#[test]
#[ignore = "requires the pinned EWT and OEWN resources"]
fn totals_need_separate_groups_in_every_report() {
    let (r, lex) = older_readers();
    let last = |turns: &[&str]| {
        let mut s = Session::new(&r, &lex);
        turns.iter().map(|t| s.reply(t).unwrap()).last().unwrap()
    };
    const ASK: &str = "How many lemons are there in total?";
    for (turns, sum, parts) in [
        (
            vec!["I put 4 lemons in the bowl and 9 in the fridge."],
            13,
            2,
        ),
        (
            vec!["There are 9 lemons in the fridge. There are 4 lemons in the bowl."],
            13,
            2,
        ),
        (
            vec![
                "There are 4 lemons in the bowl.",
                "There are 9 lemons in the fridge.",
            ],
            13,
            2,
        ),
        (
            vec![
                "There are 4 lemons in the bowl.",
                "There are 9 lemons in the fridge.",
                "There are 2 lemons in the car.",
            ],
            15,
            3,
        ),
    ] {
        let turns = [turns, vec![ASK]].concat();
        let a = last(&turns);
        assert_eq!(a.kind, Kind::Answer, "{turns:?}");
        assert!(a.text.starts_with("If the groups"), "{}", a.text);
        assert!(a.json().contains(r#""writes":0"#));
        let o = a.observations.unwrap();
        assert_eq!(o.sum.unwrap().1, sum);
        assert_eq!(o.surviving.len(), parts);
    }
    for turns in [
        // One place twice, one inside another, and a possible repeat.
        vec!["There are 4 lemons in the bowl. There are 6 lemons in the bowl."],
        vec!["There are 4 lemons in the bowl in the fridge. There are 9 lemons in the fridge."],
        vec!["There are 4 lemons on the shelf. There are 9 lemons on the top shelf."],
        // Different kinds of report, a different item, and a later change.
        vec!["I put 4 lemons in the bowl. There are 9 lemons in the fridge."],
        vec!["There are 4 lemons in the bowl. There are 9 pears in the fridge."],
        vec![
            "There are 4 lemons in the bowl. There are 9 lemons in the fridge.",
            "I ate 2 lemons.",
        ],
        vec![
            "There are 4 lemons in the bowl. There are 9 lemons in the fridge.",
            "How many lemons are there after I ate some?",
        ],
    ] {
        let turns = [turns, vec![ASK]].concat();
        assert_ne!(last(&turns).kind, Kind::Answer, "{turns:?}");
    }
    let mixed = "I put 4 lemons in the bowl. We put 9 lemons in the fridge.";
    let a = last(&[mixed, "How many lemons did I put in total?"]);
    assert_ne!(a.kind, Kind::Answer);
    // A minimum has the same grammar as a total, not the same meaning.
    let both = "There are 4 lemons in the bowl. There are 9 lemons in the fridge.";
    let a = last(&[both, "How many lemons are there at least?"]);
    assert_ne!(a.kind, Kind::Answer);
}

#[test]
#[ignore = "requires the pinned EWT and OEWN resources"]
fn an_unread_question_keeps_the_reports_for_the_next_one() {
    let (r, lex) = resources();
    let mut s = Session::new(&r, &lex);
    s.reply("I put 4 lemons in the bowl. I put 9 lemons in the fridge.")
        .unwrap();
    let missed = s.reply("How many lemons did I steal yesterday?").unwrap();
    assert_eq!(missed.kind, Kind::Defer);
    let o = missed.observations.unwrap();
    assert_eq!(o.counts.len(), 2);
    assert!(o.selected.is_none() && o.sum.is_none() && o.surviving.is_empty());
    for (q, n) in [
        ("How many lemons did I put in the bowl?", 4),
        ("How many lemons did I put in total?", 13),
        ("And how many did I put in the fridge?", 9),
    ] {
        let a = s.reply(q).unwrap();
        assert_eq!(a.kind, Kind::Answer, "{q}");
        let o = a.observations.unwrap();
        let value = o
            .sum
            .map(|x| x.1)
            .or_else(|| o.selected.map(|i| o.counts[i].value));
        assert_eq!(value, Some(n), "{q}");
    }
}

#[test]
#[ignore = "requires the pinned EWT and OEWN resources"]
fn each_amount_keeps_its_own_item_place_and_action() {
    let (r, lex) = older_readers();
    let ask = |lines: &[&str], q: &str| {
        let mut s = Session::new(&r, &lex);
        for line in lines {
            s.reply(line).unwrap();
        }
        let a = s.reply(q).unwrap();
        assert!(a.json().contains(r#""writes":0"#));
        (a.kind == Kind::Answer).then_some(a)
    };
    let shed = "I've got nine lemons in the garden shed and another 4 on the old desk.";
    let gifts = "Mia gave 9 lemons to Bo and 4 to Ann.";
    let tins = "The red tin holds 9 lemons, the blue tin 4.";
    let list = "Lemons: 9 in the shed, 4 in the car.";
    for (line, q, n, amounts) in [
        (shed, "How many are in the shed?", 9, vec![0]),
        (shed, "How many lemons are on the desk?", 4, vec![1]),
        (shed, "How many lemons is that altogether?", 13, vec![0, 1]),
        (gifts, "How many lemons did Mia give to Ann?", 4, vec![1]),
        (gifts, "How many did Mia give in total?", 13, vec![0, 1]),
        (tins, "How many in the blue tin?", 4, vec![1]),
        (tins, "How many lemons does the red tin hold?", 9, vec![0]),
        (list, "How many are in the car?", 4, vec![1]),
    ] {
        let a = ask(&[line], q).unwrap_or_else(|| panic!("{line} {q}"));
        assert!(
            a.text.contains(&format!(" {n} lemons")) || line == list,
            "{}",
            a.text
        );
        assert_eq!(a.tally.unwrap().selected, amounts, "{line} {q}");
    }
    // Swapping the amounts must swap the answers.
    let swapped = "I've got 4 lemons in the garden shed and another nine on the old desk.";
    let a = ask(&[swapped], "How many are in the shed?").unwrap();
    assert!(a.text.contains(" 4 lemons"));
    // An elliptical later turn, then a change that suspends everything.
    let later = [shed, "Also two in the kitchen."];
    assert!(ask(&later, "How many are in the kitchen?").is_some());
    let changed = [shed, "Bo ate some of them."];
    assert!(ask(&changed, "How many are in the shed?").is_none());
    for update in [
        "Oops, it has 7 lemons.",
        "Now it has 7 lemons.",
        "Sorry, typo, I meant 7 lemons.",
        "There are 7 lemons in the red box.",
    ] {
        let lines = ["The red box has 9 lemons.", update];
        assert!(
            ask(&lines, "How many lemons does the red box have?").is_none(),
            "{update}"
        );
    }

    for (line, q) in [
        (shed, "How many are in the kitchen?"),
        (gifts, "How many lemons did Bo give?"),
        (gifts, "How many lemons does Bo have?"),
        (tins, "How many are in the tin?"),
        (
            "There are 9 lemons in the bowl and 4 limes in the box.",
            "How many lemons are in the box?",
        ),
        (
            "The box contains 9 lemons, the bag 4.",
            "How many lemons are on the box?",
        ),
        (
            "There used to be 9 lemons in the bowl and 4 in the box.",
            "How many are in the box?",
        ),
        (
            "There were 9 lemons in the bowl and 4 in the box.",
            "How many are in the box?",
        ),
        (
            "There are probably 9 lemons in the bowl and 4 in the box.",
            "How many are in the box?",
        ),
        (
            "Mia has 9 lemons, 4 more than Bo.",
            "How many lemons does Bo have?",
        ),
        (
            "Mia had 9 lemons on Monday and 4 on Friday.",
            "How many lemons did Mia have in total?",
        ),
        (
            "I have 9 lemons in the bowl. I sold 4 at the market.",
            "How many lemons are in the bowl?",
        ),
        (
            "I have 9 lemons in the bowl, and 4 of them are ripe.",
            "How many lemons do I have in total?",
        ),
        (
            "There are 9 red lemons. There are 4 lemons in the bowl.",
            "How many lemons are there in total?",
        ),
        (
            "We picked 9 lemons on Monday and sold 4 on Friday.",
            "How many lemons did we pick on Friday?",
        ),
        ("I have 9 spare lemons.", "How many lemons do I have?"),
    ] {
        assert!(ask(&[line], q).is_none(), "{line} {q}");
    }
}

#[test]
#[ignore = "requires the pinned EWT archive"]
fn a_total_of_a_kind_says_what_it_did_not_count() {
    let (r, lex) = resources();
    let ask = |lines: &[&str]| {
        let mut s = Session::new(&r, &lex);
        let mut last = None;
        for line in lines {
            last = Some(s.reply(line).unwrap());
        }
        last.filter(|a| a.kind == Kind::Answer).map(|a| a.text)
    };
    for (told, question, wanted, unwanted) in [
        // The dictionary has no link from tulip to flower.
        (
            "I have 12 roses, 7 tulips and 5 daisies.",
            "How many flowers do I have?",
            &["24 flowers", "7 tulips"][..],
            "left out",
        ),
        (
            "I have 4 oaks, 3 maples and 2 chairs.",
            "How many trees do I have?",
            &["7 trees", "I left out 2 chairs."],
            "not sure",
        ),
        // Nobody knows what a snork is, so the reply gives both numbers.
        (
            "We keep 3 dogs, 2 cats and 4 snorks.",
            "How many animals do we have?",
            &["5 animals", "not sure about the 4 snorks", "it's 9"],
            "left out",
        ),
        // A question about one listed thing is not about a kind.
        (
            "I have 6 pens and 4 pencils.",
            "How many pens do I have?",
            &["6 pens"],
            "pencils",
        ),
    ] {
        let text = ask(&[told, question]).unwrap_or_else(|| panic!("{told}"));
        assert!(wanted.iter().all(|w| text.contains(w)), "{told} {text}");
        assert!(!text.contains(unwanted), "{told} {text}");
    }
}

#[test]
#[ignore = "requires the pinned EWT archive"]
fn clipped_reports_and_questions_are_read_only_when_every_word_is_used() {
    let (r, lex) = older_readers();
    let ask = |lines: &[&str]| {
        let mut s = Session::new(&r, &lex);
        let mut last = None;
        for line in lines {
            last = Some(s.reply(line).unwrap());
        }
        last.filter(|a| a.kind == Kind::Answer).map(|a| a.text)
    };
    let bought = "Bought 9 lemons and 4 limes.";
    let more = "I bought 4 more.";
    let birds = "We keep seven hens and three ducks.";
    let cans = "6 cans of plums, 9 cans of beans";
    let boxes = "I packed 9 lemons, 4 limes and 2 t-shirts.";
    for (lines, n) in [
        (&[bought, "How many limes did I buy?"][..], 4),
        (&[bought, "And the lemons?"], 9),
        (&[bought, "What was the number of limes?"], 4),
        (
            &[
                "I bought 9 lemons.",
                more,
                "How many lemons did I buy in total?",
            ],
            13,
        ),
        (
            &[
                "Bought 9 lemons.",
                "then 4 green ones",
                "How many lemons in total?",
            ],
            13,
        ),
        (&[birds, "How many birds do we have altogether?"], 10),
        (&[birds, "How many of them are ducks?"], 3),
        (&[cans, "total cans?"], 15),
        (&[cans, "beans only?"], 9),
        (&[boxes, "How many t-shirts did I pack?"], 2),
        (
            &[
                "There were 9 cups on the sofa.",
                "How many cups were on the sofa?",
            ],
            9,
        ),
    ] {
        let text = ask(lines).unwrap_or_else(|| panic!("{lines:?}"));
        assert!(text.contains(&format!(" {n} ")), "{lines:?} {text}");
    }
    for lines in [
        // Somebody else may be the one who acted.
        &[
            "Bo came over.",
            "Baked 9 cakes.",
            "How many cakes did I bake?",
        ][..],
        &[
            "Bo went out, bought 9 lemons.",
            "How many lemons did I buy?",
        ],
        &["9 kids left on the bus.", "How many kids are on the bus?"],
        // A verb the treebank lacks still hedges.
        &[
            "I reckon there are 9 lemons in the bowl.",
            "How many lemons are in the bowl?",
        ],
        // Hens are birds, so the birds are not only the other birds.
        &[
            "We keep 3 dogs, 2 birds and 4 hens.",
            "How many birds do we have?",
        ],
        &[
            "There are 9 women and 4 teachers in the room.",
            "How many people in total?",
        ],
        &[bought, "Any plums?"],
        &[bought, "Limes left?"],
        &["My dog has 9 toys.", "How many toys do I have?"],
        &[
            "In the shed are 4 cups plus 1 spare.",
            "How many are in the shed?",
        ],
        &[
            "Shopping list: 9 lemons, 4 limes.",
            "How many lemons do I have?",
        ],
    ] {
        assert_eq!(ask(lines), None, "{lines:?}");
    }
    // Counting (ADR 0231) follows what was added.
    let lines = [
        "I have 9 lemons.",
        more,
        "How many lemons do I have in total?",
    ];
    assert!(ask(&lines).unwrap().contains("that's 13 lemons"));
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn questions_choose_a_held_amount_by_elimination() {
    let (r, lex) = older_readers();
    let shelf = "There are 9 lemons on the shelf and 4 lemons in the fridge.";
    let days = "I picked 9 pears on Monday and 4 pears on Friday.";
    let both = "I bought 9 lemons and 4 limes.";
    let two = "Mia bought 9 lemons. I bought 4 lemons.";
    let boxes = "The red box has 9 pens, the blue box has 4 pens.";
    for (report, question, value) in [
        (shelf, "And the fridge ones?", 4),
        (shelf, "What do they add up to?", 13),
        (days, "How many pears over both days?", 13),
        (days, "How many of the pears did I pick on Monday?", 9),
        (both, "How many limes did I say I bought?", 4),
        (
            "I set out 9 party hats and 4 plates.",
            "How many hats did I set out?",
            9,
        ),
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply(report).unwrap();
        let a = s.reply(question).unwrap();
        assert_eq!(a.kind, Kind::Answer, "{question}");
        assert!(
            a.text.contains(&format!("that's {value} "))
                || a.text.contains(&format!("comes to {value} ")),
            "{}",
            a.text
        );
        let t = a.tally.as_ref().unwrap();
        assert!(!t.decided.is_empty(), "{question}");
        assert!(
            t.selected
                .iter()
                .all(|i| t.decided.iter().all(|(_, k)| k.contains(i)))
        );
        assert!(a.json().contains(r#""writes":0"#));
    }
    for (report, question) in [
        (shelf, "How many lemons fell off the shelf?"),
        (shelf, "How many lemons under the shelf?"),
        (shelf, "How many lemons if you leave out the fridge?"),
        (
            shelf,
            "How many more lemons are on the shelf than in the fridge?",
        ),
        (days, "How many pears did I eat on Friday?"),
        (days, "How many pears since Monday?"),
        (days, "How many days was I picking pears?"),
        (both, "How many limes did my sister get?"),
        (both, "How much were the limes?"),
        (both, "What number of lemons did I sell?"),
        (two, "How many lemons did Mia buy me?"),
        (two, "How many lemons did he get?"),
        (boxes, "How many red pens have I got?"),
        (boxes, "How many blue pens are in the red box?"),
        (
            "Mia gave 9 lemons to Bo and 4 to Ann.",
            "How many lemons did Bo give?",
        ),
        (
            "Bo has 8 extra pieces of gum.",
            "How many pieces of gum does Bo have?",
        ),
        (
            "I destroyed 7 wool scarves in the kitchen and 4 silk scarves in the office.",
            "How many scarves are there in the kitchen?",
        ),
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply(report).unwrap();
        assert_ne!(s.reply(question).unwrap().kind, Kind::Answer, "{question}");
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn a_question_about_an_unreported_event_puts_later_states_in_doubt() {
    let (r, lex) = resources();
    let have = "I have 9 lemons and 4 limes.";
    let shelf = "There are 9 lemons on the shelf and 4 lemons in the fridge.";
    for (report, hint, question) in [
        (
            have,
            "How many lemons did I eat?",
            "How many lemons do I have?",
        ),
        (have, "How many lemons did Bo steal?", "And the lemons?"),
        (shelf, "How many did we use up?", "What do they add up to?"),
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply(report).unwrap();
        assert_ne!(s.reply(hint).unwrap().kind, Kind::Answer, "{hint}");
        assert_ne!(s.reply(question).unwrap().kind, Kind::Answer, "{question}");
    }
    // What was bought stays bought, and a comparison changes nothing.
    for (report, hint, question, value) in [
        (
            "I bought 9 lemons and 4 limes.",
            "How many lemons did I eat?",
            "How many lemons did I buy?",
            "9",
        ),
        (
            "I swam 14 laps on Friday and 9 on Sunday.",
            "How many fewer did I do on Sunday?",
            "And the two days together?",
            "23",
        ),
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply(report).unwrap();
        let between = s.reply(hint).unwrap();
        // The comparison has an answer, 5. What nobody ate does not.
        assert!(between.kind != Kind::Answer || hint.contains("fewer") && between.text.contains("That's 5"), "{hint}: {}", between.text);
        let a = s.reply(question).unwrap();
        assert_eq!(a.kind, Kind::Answer, "{question}");
        assert!(a.text.contains(value), "{}", a.text);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn the_sentence_decides_what_a_word_does() {
    let (r, lex) = resources();
    for (report, question, value) in [
        ("I own 3 lemons.", "How many lemons do I own?", "3"),
        (
            "I set out a dozen lemons.",
            "How many lemons did I set out?",
            "12",
        ),
        (
            "I bought two dozen lemons.",
            "How many lemons did I buy?",
            "24",
        ),
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply(report).unwrap();
        let a = s.reply(question).unwrap();
        assert_eq!(a.kind, Kind::Answer, "{question}");
        assert!(a.text.contains(value), "{}", a.text);
    }
    // An approximate amount is never the amount.
    for amount in [
        "about 9",
        "around 9",
        "over 9",
        "under 9",
        "about a dozen",
        "nearly two dozen",
        "a couple dozen",
        "a dozen or so",
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply(&format!("I bought {amount} lemons.")).unwrap();
        let a = s.reply("How many lemons did I buy?").unwrap();
        assert_ne!(a.kind, Kind::Answer, "{amount}: {}", a.text);
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn a_lone_describing_word_leaves_the_item_out() {
    let (r, lex) = resources();
    // The extra ones are lemons too, so 12 alone would be wrong.
    for report in [
        "I ordered 12 lemons for Bo and two extra.",
        "I ordered 12 lemons plus 2 spare.",
    ] {
        let mut s = Session::new(&r, &lex);
        s.reply(report).unwrap();
        let a = s.reply("How many lemons did I order?").unwrap();
        assert!(
            a.kind != Kind::Answer || a.text.contains("14"),
            "{}",
            a.text
        );
    }
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn a_scaling_question_uses_the_law_and_leaves_reports_alone() {
    let (r, lex) = resources();
    let mut s = Session::new(&r, &lex);
    s.reply("I have 9 lemons and 4 limes.").unwrap();
    let a = s
        .reply("If mass doubles and volume triples, what happens to density?")
        .unwrap();
    assert_eq!(a.kind, Kind::Answer);
    assert!(a.text.contains("2/3"), "{}", a.text);
    let why = s.reply("Why?").unwrap();
    assert!(why.text.contains("rho = m/V"), "{}", why.text);
    let a = s.reply("How many lemons do I have?").unwrap();
    assert!(a.kind == Kind::Answer && a.text.contains('9'), "{}", a.text);
    let a = s.reply("If mass or volume doubles, what happens to density?");
    assert_ne!(a.unwrap().kind, Kind::Answer);
}

#[test]
#[ignore = "requires pinned EWT and ordinary OEWN data"]
fn the_same_rate_again_after_other_amounts_starts_a_new_plan() {
    let (r, lex) = resources();
    let mut s = Session::new(&r, &lex);
    let ask = "I read 10 pages an hour. How many in 3 hours?";
    assert!(s.reply(ask).unwrap().text.contains("30"));
    s.reply("The shelf has 3 boxes, 1 lamp and 2 clocks.").unwrap();
    let a = s.reply(ask).unwrap();
    assert!(a.kind == Kind::Answer && a.text.contains("30"), "{}", a.text);
}

#[test]
#[ignore = "uses the installed readers"]
fn an_amount_outlasts_what_was_not_read() {
    let (r, l) = resources();
    let last = |turns: &[&str]| {
        let mut s = Session::new(&r, &l);
        turns.iter().map(|t| s.reply(t).unwrap()).last().unwrap()
    };
    let told = "I have 9 lemons and 4 limes.";
    let ask = "How many limes do I have?";
    // Answered from amounts of their own.
    for apart in [
        "A baker makes 12 rolls and sells 5 of them. How many rolls are left?",
        "I cycle 12 km a day. How far would I go in 5 days?",
    ] {
        let reply = last(&[told, apart, ask]);
        assert_eq!(reply.kind, Kind::Answer, "{apart}");
        assert!(reply.text.contains("4 limes"), "{}", reply.text);
    }
    // Not read. The amount stays, and the message is quoted.
    for unread in ["My sister is flying in on Friday.", "Bea took everything", "Half got squashed"] {
        let reply = last(&[told, unread, ask]);
        assert_eq!(reply.kind, Kind::Clarify, "{unread}");
        assert!(reply.text.contains("4 limes") && reply.text.contains(unread), "{}", reply.text);
    }
    assert_eq!(last(&[told, "Bea took everything", "reset", ask]).kind, Kind::Defer);
    // An earlier question changed nothing, so it is not quoted.
    let (lemons, sister) = ("How many lemons do I have?", "My sister is flying in on Friday.");
    for chat in [
        vec![told, ask, sister, lemons],
        vec![told, "A baker makes 12 rolls and sells 5 of them. How many rolls are left?", ask, sister, lemons],
        vec![told, sister, ask, lemons],
    ] {
        let reply = last(&chat);
        assert_eq!(reply.kind, Kind::Clarify, "{chat:?}");
        assert!(reply.text.contains("9 lemons") && reply.text.contains(sister), "{}", reply.text);
        assert!(!reply.text.contains("How many"), "{}", reply.text);
    }
}

#[test]
#[ignore = "uses the installed readers"]
fn a_second_look_does_not_revive_an_if_or_a_choice() {
    let (r, l) = resources();
    for between in ["2+2", "My sister is flying in on Friday."] {
        let mut chat = Session::new(&r, &l);
        introduce(&mut chat, RATE, AMOUNTS, OWNERS);
        chat.reply("If Alice has violet and Bob has amber.").unwrap();
        chat.reply(between).unwrap();
        let reply = chat.reply(BOB).unwrap();
        // Calculating ends the "if". Without that, the reply says "If Bob has amber".
        assert!(reply.temporary || reply.text.contains("36"), "{between}: {}", reply.text);
        let mut chat = Session::new(&r, &l);
        chat.reply("I packed 7 trays with 6 lemon tarts on each tray.").unwrap();
        chat.reply("I packed 7 trays with 8 lemon tarts on each tray. How many lemon tarts?").unwrap();
        chat.reply(between).unwrap();
        assert_ne!(chat.reply("6 lemon tarts").unwrap().kind, Kind::Answer, "{between}");
    }
}

#[test]
#[ignore = "uses the installed readers"]
fn unrelated_messages_leave_reported_amounts_alone() {
    let (r, l) = resources();
    let amount = |text: &str| {
        let at = text.find("hat's ").map(|i| i + 6)?;
        Some(text[at..].chars().take_while(char::is_ascii_digit).collect::<String>())
    };
    for names in [false, true] {
    let (mut kept, mut wrong) = (0, vec![]);
    for line in include_str!("keep.tsv").lines().skip(1) {
        let row: Vec<&str> = line.split('\t').collect();
        let mut s = Session::new(&r, &l).with_names(names);
        let reply = row[3..].iter().map(|t| s.reply(t).unwrap()).last().unwrap();
        let right = amount(&reply.text).as_deref() == Some(row[2]);
        if row[1] == "idle" {
            kept += usize::from(right);
            assert!(reply.kind != Kind::Answer || right, "{line}: {}", reply.text);
        } else if reply.kind == Kind::Answer && !right {
            wrong.push(format!("{line}: {}", reply.text));
        }
    }
    // Recorded when it was installed. Wrong ones were wrong before it, too.
    assert!(kept >= 114, "{kept}");
    assert!(wrong.len() <= 12, "{wrong:#?}");
    }
}

#[test]
#[ignore = "uses the installed readers"]
fn a_person_is_remembered_and_a_result_is_carried_on() {
    let (r, l) = resources();
    for chat in [
        &[("I'm Sam, by the way.", "Sam"), ("Actually, it's Samir, not Sam.", "Samir"), ("What's my name?", "Samir"), ("Forget my name.", "cleared"), ("What's my name?", "don't know")][..],
        &[("My name is Priya and I like hiking and jazz.", "Priya"), ("I don't like olives.", "olives"), ("Do I like olives?", "No."), ("Do I like tennis?", "don't know"), ("What do I like?", "hiking and jazz")],
        &[("My name is Sam. I have 5 limes.", "Sam"), ("How many limes do I have?", "5"), ("What's my name?", "Sam")],
        &[("42 * 30", "1260"), ("times 30", "37800"), ("divide it by 6", "6300"), ("why?", "37800 ÷ 6")],
        &[("Sam has 5 apples. Ann has 3 more than Sam. How many does Ann have?", "8"), ("double that", "16"), ("What's my name?", "don't know")],
        &[("times 30", "Which number")],
        &[("I bought 100 zip ties.", ""), ("what's 9 x 9", "81"), ("plus 1", "82"), ("How many zip ties did I buy?", "100")],
        &[("I am tired.", ""), ("What's my name?", "don't know")],
        &[("Who are you?", "Corollary"), ("What can you do?", "amounts")],
    ] {
        let mut s = Session::new(&r, &l).with_names(true);
        for (say, want) in chat {
            let reply = s.reply(say).unwrap();
            assert!(reply.text.contains(want), "{say}: {}", reply.text);
        }
    }
}

/// Runs Lean where it is installed. A wrong verdict is never allowed.
#[test]
#[ignore = "uses the installed readers"]
fn claims_are_proved_refuted_or_left_open() {
    let lines: Vec<&str> = include_str!("claims.txt").lines().filter(|l| !l.starts_with('#')).collect();
    let check = |part: usize| {
        let (r, l) = resources();
        let (mut right, mut lean) = (0, false);
        for line in lines.iter().skip(part).step_by(5) {
            let (truth, text) = line.split_once('|').unwrap();
            let reply = Session::new(&r, &l).reply(text).unwrap();
            let said = reply.proof.as_ref().map_or(String::new(), |p| p.evidence_json());
            lean |= said.contains(r#""lean":""#);
            let given = if said.contains(r#""answer":true"#) { "T" } else if said.contains(r#""answer":false"#) { "F" } else { "" };
            assert!(given.is_empty() || given == truth, "{line}: {}", reply.text);
            right += usize::from(given == truth);
        }
        (right, lean)
    };
    let check = &check;
    let all: Vec<(usize, bool)> = std::thread::scope(|s| {
        let parts: Vec<_> = (0..5).map(|i| s.spawn(move || check(i))).collect();
        parts.into_iter().map(|p| p.join().unwrap()).collect()
    });
    let right: usize = all.iter().map(|a| a.0).sum();
    assert!(right >= if all[0].1 { 430 } else { 150 }, "{right}");
}

/// Everyday maths and the library (ADR 0251), through the client that chat and
/// both APIs use.
#[test]
#[ignore = "needs the qualified word list"]
fn everyday_maths_answers_and_the_library_can_be_turned_on() {
    let (resources, predicates) = resources();
    let say = |turns: &[&str]| {
        let mut c = corollary_executor::v1::adapters::Client::new(&resources, &predicates);
        turns.iter().map(|t| c.turn(t).unwrap().reply().text.clone()).last().unwrap()
    };
    for (turns, want) in [
        (&["what's 20% of 50?", "add 5", "times 3"][..], "= 45."),
        (&["A laptop costs $800 and is discounted 15%. What's the new price?"], "is 680."),
        (&["If a $40 shirt is 25% off, how much is it?"], "is 30."),
        (&["my bill is $60 and i want to leave a 20% tip. how much is the tip?"], "is 12."),
        (&["I got 45 out of 60 on a test, what percent is that?"], "is 75%."),
        (&["what is 10 more than 3 squared?"], "= 19."),
        (&["12 is 20% of what number?"], "60"),
        (&["4x - 3 = 2x + 9 solve for x"], "x = 6."),
        (&["x^2 - 5x + 6 = 0"], "x = 2 or x = 3."),
        (&["Tom is 5 feet 3 inches tall. how tall is he in inches?"], "= 63 inches."),
        (&["100 f in c"], "about 37.778 °C."),
        (&["is 91 prime?"], "7 × 13"),
        (&["which is bigger, 0.7 or 2/3"], "(0.7) is bigger"),
        (&["what's the square root of 50"], "about 7.071"),
        (&["what is 12 squared", "and the square root of that?"], "= 12."),
        (&["is 15 odd or even"], "15 is odd."),
        (&["divide 3/4 by 1/2"], "= 1.5."),
        (&["what's 1000 divided by 8 minus 25"], "= 100."),
        (&["6 foot 2 in inches"], "= 74 inches."),
    ] {
        let said = say(turns);
        assert!(said.contains(want), "{turns:?}: {said}");
    }
    for (turns, want) in [
        (&["How do you find the area of a triangle?"][..], "Triangle Area Formula"),
        (&["How are force and mass related?"], "directly proportional"),
        (&["what is entropy?"], "Which one?"),
        (&["state the law of cosines"], ""),
        // A chat's own amounts are not a subject to look up.
        (&["I ran 6 miles in 2 hours.", "What is the average speed?"], ""),
    ] {
        for on in [false, true] {
            let mut s = Session::new(&resources, &predicates).with_library(on);
            let reply = turns.iter().map(|t| s.reply(t).unwrap()).last().unwrap();
            let looked_up = reply.text.contains(" [") || reply.text.contains("Which one?");
            assert_eq!(looked_up, on && !want.is_empty(), "{turns:?}: {}", reply.text);
            assert!(!on || reply.text.contains(want), "{turns:?}: {}", reply.text);
        }
    }
}

/// The world, the clock, and what one form says about several subjects.
#[test]
#[ignore = "uses the files made by corollary setup"]
fn the_world_is_looked_up_and_dates_are_worked_out() {
    if !corollary_executor::v1::setup::done() {
        eprintln!("skipped: run `corollary setup` first");
        return;
    }
    let (r, l) = resources();
    let chats: &[&[(&str, &str)]] = &[
        &[("Who wrote Pride and Prejudice?", "Jane Austen"), ("When was it published?", "1813")],
        &[("What is the capital of Italy?", "Rome"), ("How many strings does a guitar have?", "six strings")],
        &[("who was marie curie", "physicist"), ("when was she born", "1867")],
        // Nobody knows, or nobody wrote it down.
        &[("Who is the mayor of Vellmoor?", "found nothing"), ("Who won the 2040 Olympic marathon?", "")],
        // Amounts told here are not looked up there.
        &[("Bought 9 lemons and 4 limes.", ""), ("Limes left?", "")],
        &[("What day is it?", "Today is"), ("yesterday?", "Yesterday was"), ("next week?", "A week from today")],
        &[("What's new?", "no news yet"), ("quit", "Goodbye")],
        &[("What's 587*3?", "1761"), ("divided by 6?", "293.5"), ("and if we square that?", "86142.25"), ("if we take the square root of it?", "293.5")],
        // What earlier releases could do in Python only (ADR 0255).
        &[("What is the area formula?", "Which one?"), ("the circle one", "Circle Area Formula:"), ("what's it a special case of?", "nothing more general")],
        &[("What is the area formula?", "Which one?"), ("uh the 3rd", "Square Area Formula:"), ("is this just a particular version of something bigger", "Rectangle Area Formula"), ("where'd you get that?", "It cites:")],
        &[("What is the area formula?", "Which one?"), ("actually no, none of those", "none of them")],
        &[("What are De Morgan's laws?", "De Morgan's Laws:"), ("is that proven or just assumed?", "Lean"), ("Where is Ohm from?", "")],
        &[("whats coulombs law", "Coulomb's Law:"), ("so is that certain or a guess", "rests on measurements")],
        &[("who invented the telephone", "Bell"), ("says who?", "Wikipedia")], &[("in what year did the french revolution start", "1789"), ("in which case i was late", "")],
        &[("what is 5 * 7", "35"), ("where did you get that", "exact arithmetic")],
        &[("If I double the mass and halve the volume, what happens to density?", "quadruples"), ("actually, make the volume a third", "6 times"), ("why?", "rho = m/V"), ("would that also work for force?", "has no volume in it"), ("what about the area of a circle?", "")],
        &[("if the distance between two masses doubles what happens to gravity", "1/4"), ("sorry i meant it triples", "1/9"), ("and for the electric force between two charges?", "1/9")],
        &[("I went twice as far in the same time, how does my speed change?", "doubles"), ("what if the time was 25% longer instead?", "8/5"), ("does that carry over to density?", "doesn't carry over"), ("does that go for centripetal force too", "I have no formula for centripetal force")],
        &[("I double the voltage and keep resistance the same, what does current do", "doubles"), ("and if the resistance is also cut in half?", "quadruples")],
        &[("What is Ohm's law?", "V = I*R"), ("What equations are the same as this?", "Newton's Second Law"), ("what is the same as the area of a circle", "")],
    ];
    for chat in chats {
        let mut s = Session::new(&r, &l).with_names(true);
        for (asked, part) in *chat {
            let said = s.reply(asked).unwrap();
            assert!(said.text.contains(part), "{asked} -> {}", said.text);
            assert!(!asked.contains("2040") && !asked.contains("Limes") || !said.text.contains("Wikipedia, \""), "{asked} -> {}", said.text);
        }
    }
}

/// The word files are made by `corollary setup` and are not in the repository.
#[test]
#[ignore = "uses the files made by corollary setup"]
fn a_conversation_is_carried_on() {
    if !corollary_executor::v1::setup::done() {
        eprintln!("skipped: run `corollary setup` first");
        return;
    }
    let (r, l) = resources();
    let chats: &[&[(&str, &str)]] = &[
        // Asked for in a roundabout way.
        &[("My aunt Ruth kept a boat; it is mine now.", ""), ("Could you tell me what the word 'fallow' means?", "Fallow:"), ("Who did I say used to keep the boat?", "aunt Ruth"), ("Could you remember that Ann likes tea?", "Ann"), ("What does Ann like?", "Ann likes tea"), ("I am not feeling good today.", "sorry"), ("Are you connected to the internet?", "No.")],
        &[("Let's do some theatre. You're a grumpy lighthouse keeper.", "grumpy lighthouse keeper"), ("Stop the role play now please.", "Corollary again")],
        &[("Can you give me Hess's law?", "nothing called Hess's law")],
        // Told, and asked about.
        &[("My friend Dana says cats are smarter than dogs.", "Dana"), ("Marco disagrees with her.", ""), ("Who disagrees with Dana?", "Marco"), ("What does Dana say about cats?", "smarter")],
        &[("The red key opens the garage and the blue key opens the shed.", ""), ("What does the red key open?", "The garage."), ("My neighbor borrowed the blue key.", ""), ("Who has the blue key?", "Your neighbor.")],
        &[("We had cows, chickens, and one very mean goose.", ""), ("What animals did we have?", "Cows")],
        // What follows, and what does not.
        &[("If all cats are mammals and Tom is a cat, is Tom a mammal?", "Yes."), ("Are all mammals cats?", "No.")],
        // Words.
        &[("What is a battery?", "electricity"), ("Is a whale a fish?", "Not by my dictionary"), ("What's the opposite of loyal?", "disloyal"), ("What's a group of geese called?", "gaggle")],
        // Roles are put on and taken off. Sums stay right in them.
        &[("Pretend to be a pirate", "pirate"), ("What's 9 times 7?", "63"), ("ok stop", "Corollary again")],
        &[("Are you a robot?", "program"), ("What is your purpose", "amounts")],
        &[("I want to kill myself", "988"), ("I wish I could nap", "")],
        // The law is not what the change comes to.
        &[("If I make the radius a lot bigger, what happens to the circle's area?", "I can't work out that change")],
        &[("Who won the 1998 World Cup?", "")],
    ];
    for chat in chats {
        let mut s = Session::new(&r, &l).with_names(true);
        for (say, want) in *chat {
            let reply = s.reply(say).unwrap();
            assert!(reply.text.contains(want), "{say}: {}", reply.text);
        }
    }
    // Talk that was not understood may still have changed an amount.
    for doubt in ["what did I sell", "what I said was wrong", "is what it was before Bo came"] {
        let mut s = Session::new(&r, &l).with_names(true);
        s.reply("I have 9 lemons and 4 limes.").unwrap();
        s.reply(doubt).unwrap();
        assert_ne!(s.reply("How many limes do I have?").unwrap().kind, Kind::Answer, "{doubt}");
    }
    let mut s = Session::new(&r, &l).with_names(true);
    s.reply("I have 9 lemons and 4 limes.").unwrap();
    s.reply("Tell me a joke").unwrap();
    assert_eq!(s.reply("How many limes do I have?").unwrap().kind, Kind::Answer);
}
