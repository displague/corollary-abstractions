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
        Predicates::load(&root.join("target/release/ordinary-senses-v3.tsv")).unwrap(),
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
    let lexicon = Predicates::load(&root.join("target/release/ordinary-senses-v3.tsv")).unwrap();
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
        ("Hello.", Prompt::Legacy, "refused"),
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
    for _ in 1..12 {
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
