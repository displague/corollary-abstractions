use corollary_executor::v1::{
    grammar::{CorpusPin, Upos, fingerprint},
    language::{Resources, Transcript},
    relation_inputs::Span,
};

fn span(turn: usize, start: usize, end: usize) -> Span {
    Span { turn, start, end }
}

fn corpus() -> String {
    (0..8)
        .map(|i| {
            format!(
                "# newdoc id = d{i}\n# sent_id = s{i}\n# text = Each crane may lift crates.\n\
                 1\tEach\teach\tDET\tDT\tPronType=Tot\t2\tdet\t_\t_\n\
                 2\tcrane\tcrane\tNOUN\tNN\tNumber=Sing\t4\tnsubj\t_\t_\n\
                 3\tmay\tmay\tAUX\tMD\tVerbForm=Fin\t4\taux\t_\t_\n\
                 4\tlift\tlift\tVERB\tVB\tVerbForm=Inf\t0\troot\t_\t_\n\
                 5\tcrates\tcrate\tNOUN\tNNS\tNumber=Plur\t4\tobj\t_\tSpaceAfter=No\n\
                 6\t.\t.\tPUNCT\t.\t_\t4\tpunct\t_\t_\n\n"
            )
        })
        .collect()
}

#[test]
fn pinned_resources_expose_usage_and_plural_witnesses() {
    let corpus = corpus();
    let pin = CorpusPin {
        source: "synthetic-usage.conllu",
        bytes: corpus.len(),
        fnv1a64: fingerprint(corpus.as_bytes()),
    };
    let resources = Resources::from_pinned_conllu(pin, &corpus).unwrap();
    let provenance = resources.provenance();
    assert_eq!(provenance.source, pin.source);
    assert_eq!(provenance.bytes, pin.bytes);
    assert_eq!(provenance.fnv1a64, pin.fnv1a64);
    assert_eq!(provenance.sentences, 8);
    assert_eq!(provenance.token_rows, 48);

    let tampered = corpus.replacen("crane", "truck", 1);
    assert_eq!(tampered.len(), pin.bytes);
    assert!(Resources::from_pinned_conllu(pin, &tampered).is_err());
    assert!(
        Resources::from_pinned_conllu(
            CorpusPin {
                bytes: pin.bytes + 1,
                ..pin
            },
            &corpus
        )
        .is_err()
    );

    let history = Transcript::new(&["EACH MAY crates Zorble"]);
    let source_line = |line: usize| corpus.lines().nth(line - 1).unwrap();
    let fields = |line| source_line(line).split('\t').collect::<Vec<_>>();
    let each = resources.usage(&history.tokens()[0]);
    let evidence = each.tags.unwrap();
    assert_eq!(evidence.occurrences(), 8);
    assert_eq!(evidence.sentences(), 8);
    let det = evidence.tags()[&Upos::Det];
    assert_eq!(det.occurrences, 8);
    assert_eq!(each.singular_line, Some(det.first_line));
    assert_eq!(
        &fields(det.first_line)[1..5],
        &["Each", "each", "DET", "DT"]
    );
    assert_eq!(fields(det.first_line)[5], "PronType=Tot");
    assert_eq!(fields(det.first_line)[6], "2");
    assert_eq!(fields(det.first_line + 1)[5], "Number=Sing");
    assert!(each.caution_line.is_none());

    let may = resources.usage(&history.tokens()[1]);
    let aux = may.tags.unwrap().tags()[&Upos::Aux];
    assert_eq!(may.caution_line, Some(aux.first_line));
    assert_eq!(&fields(aux.first_line)[1..5], &["may", "may", "AUX", "MD"]);
    assert!(may.singular_line.is_none());

    let crates = &history.tokens()[2];
    let lookup = resources.units(crates, &["crate", "truck"]);
    let proposal = &lookup.proposals[lookup.selected.unwrap()];
    assert_eq!(proposal.lemma, "crate");
    assert_eq!(lookup.proposals.len(), 1);
    assert_eq!(proposal.exact.len(), 8);
    assert_eq!(lookup.attested_plural_lemmas["crate"], proposal.exact);
    for witness in &proposal.exact {
        assert_eq!(&fields(witness.line)[1..4], &["crates", "crate", "NOUN"]);
        assert_eq!(fields(witness.line)[5], "Number=Plur");
        assert!(source_line(witness.document_line).starts_with("# newdoc id = "));
        assert!(source_line(witness.sentence).starts_with("# sent_id = "));
    }
    let missing_candidate = resources.units(crates, &["truck"]);
    assert!(missing_candidate.proposals.is_empty());
    assert!(missing_candidate.selected.is_none());
    assert_eq!(
        missing_candidate.attested_plural_lemmas,
        lookup.attested_plural_lemmas
    );

    let unseen = &history.tokens()[3];
    let usage = resources.usage(unseen);
    assert!(usage.tags.is_none());
    assert!(usage.caution_line.is_none());
    assert!(usage.singular_line.is_none());
    assert!(history.at(unseen.span).is_some());
    let lookup = resources.units(unseen, &["crate"]);
    assert!(lookup.proposals.is_empty());
    assert!(lookup.attested_plural_lemmas.is_empty());
    assert!(lookup.selected.is_none());
}

#[test]
fn transcript_preserves_literals_and_local_spelling_addresses() {
    let turns = ["Éloise: 007, crates.", "éLOISE lifts 007."];
    let history = Transcript::new(&turns);
    let name = span(0, 0, 6);
    let repeated = span(1, 0, 6);
    let first_number = span(0, 8, 11);
    let second_number = span(1, 13, 16);
    assert_eq!(history.text(name), Some("Éloise"));
    assert_eq!(history.text(repeated), Some("éLOISE"));
    assert_eq!(history.text(span(0, 6, 13)), Some(": 007, "));
    assert_eq!(history.text(first_number), Some("007"));
    assert_eq!(history.text(second_number), Some("007"));
    assert!(history.at(first_number).unwrap().digit);
    assert_eq!(history.at(first_number).unwrap().key, "007");
    assert!(history.at(span(0, 0, 5)).is_none());
    assert!(history.at(span(0, 6, 13)).is_none());
    assert!(history.spelling_id(span(0, 0, 5)).is_none());
    assert!(history.text(span(0, 0, 21)).is_none());
    assert!(history.text(span(2, 0, 1)).is_none());

    assert_ne!(name, repeated);
    assert_eq!(history.spelling_id(name), Some(name));
    assert_eq!(history.spelling_id(repeated), Some(name));
    assert_eq!(history.spelling_id(second_number), Some(first_number));
    assert_eq!(
        history
            .occurrences("ÉLOISE")
            .map(|t| t.span)
            .collect::<Vec<_>>(),
        [name, repeated]
    );
    assert!(history.occurrences("7").next().is_none());

    let appended = [turns[0], turns[1], "Eloise 007; Éloise."];
    let later = Transcript::new(&appended);
    for original in history.tokens() {
        let current = later.at(original.span).unwrap();
        assert_eq!(current.key, original.key);
        assert_eq!(later.text(current.span), history.text(original.span));
        assert_eq!(
            later.spelling_id(current.span),
            history.spelling_id(original.span)
        );
    }
    assert_eq!(later.spelling_id(span(2, 0, 6)), Some(span(2, 0, 6)));
    assert_eq!(later.spelling_id(span(2, 7, 10)), Some(first_number));
    assert_eq!(later.spelling_id(span(2, 12, 18)), Some(name));

    let changed_turns = ["Eloise: 007, crates.", turns[1]];
    let changed = Transcript::new(&changed_turns);
    assert_eq!(changed.spelling_id(repeated), Some(repeated));
    assert_eq!(changed.occurrences("éloise").count(), 1);
    assert_eq!(changed.spelling_id(second_number), Some(first_number));

    let reset_turns = [turns[1]];
    let reset = Transcript::new(&reset_turns);
    assert!(reset.at(repeated).is_none());
    assert_eq!(reset.spelling_id(span(0, 0, 6)), Some(span(0, 0, 6)));
    assert_eq!(reset.spelling_id(span(0, 13, 16)), Some(span(0, 13, 16)));
    assert!(reset.occurrences("crates").next().is_none());
}

/// Representation-only comparisons. No answer key enters the client.
#[test]
fn opened_contrasts_preserve_order_and_numeric_distinctions() {
    let rows: Vec<_> = include_str!("../../report_priority/input.tsv")
        .lines()
        .collect();
    assert_eq!(rows.len(), 24);
    fn turns(row: &str) -> [&str; 2] {
        let (first, second) = row.split_once('\t').unwrap();
        assert!(!second.contains('\t'));
        [first, second]
    }

    let mut masked_distinctions = 0;
    let mut literal_distinctions = 0;
    for (i, pair) in rows.chunks_exact(2).enumerate() {
        let left_turns = turns(pair[0]);
        let right_turns = turns(pair[1]);
        let left = Transcript::new(&left_turns);
        let right = Transcript::new(&right_turns);
        let bag = |h: &Transcript<'_>| {
            let mut words: Vec<_> = h
                .tokens()
                .iter()
                .filter(|t| t.word)
                .map(|t| (t.span.turn, t.key.clone()))
                .collect();
            words.sort();
            words
        };
        let ordered = |h: &Transcript<'_>, mask: bool| {
            h.tokens()
                .iter()
                .map(|t| {
                    (
                        t.span.turn,
                        if mask && t.digit {
                            String::from("<number>")
                        } else {
                            t.key.clone()
                        },
                    )
                })
                .collect::<Vec<_>>()
        };
        assert_eq!(bag(&left), bag(&right), "pair {}", i + 1);
        let masked_differs = ordered(&left, true) != ordered(&right, true);
        let literal_differs = ordered(&left, false) != ordered(&right, false);
        assert_eq!(masked_differs, i < 6, "pair {}", i + 1);
        assert!(literal_differs, "pair {}", i + 1);
        masked_distinctions += usize::from(masked_differs);
        literal_distinctions += usize::from(literal_differs);
    }
    assert_eq!(masked_distinctions, 6);
    assert_eq!(literal_distinctions, 12);
}

#[test]
fn repinned_sentence_boundaries_keep_head_and_source_aligned() {
    let original = corpus();
    for (sep, line) in [("\r\n\r\n", 4), ("\n\n\n", 4)] {
        let text = if sep.starts_with('\r') {
            original.replace('\n', "\r\n")
        } else {
            original.replace("\n\n", sep)
        };
        let pin = CorpusPin {
            source: "boundary-control",
            bytes: text.len(),
            fnv1a64: fingerprint(text.as_bytes()),
        };
        let resources = Resources::from_pinned_conllu(pin, &text).unwrap();
        let transcript = Transcript::new(&["Each"]);
        assert_eq!(
            resources.usage(&transcript.tokens()[0]).singular_line,
            Some(line),
            "{sep:?}"
        );
    }
}

fn load(text: &str) -> Resources {
    Resources::from_pinned_conllu(
        CorpusPin {
            source: "edge",
            bytes: text.len(),
            fnv1a64: fingerprint(text.as_bytes()),
        },
        text,
    )
    .unwrap()
}

#[test]
fn whitespace_boundaries_do_not_mix_heads() {
    let mut text = corpus().replace("Number=Sing", "Number=Plur");
    text.push_str("# sent_id = last\n1\tEach\teach\tDET\tDT\tPronType=Tot\t2\tdet\t_\t_\n2\tcrane\tcrane\tNOUN\tNN\tNumber=Sing\t0\troot\t_\t_\n\n");
    let h = Transcript::new(&["Each"]);
    for raw in [&text, &text.replace("\n\n", "\n \t \n")] {
        let resources = load(raw);
        assert!(resources.usage(&h.tokens()[0]).singular_line.is_none());
    }
}

#[test]
fn unicode_expansion_does_not_lose_witnesses() {
    let resources = load(&corpus().replace("crates\tcrate", "İtems\tİtem"));
    let h = Transcript::new(&["İtems"]);
    let result = resources.units(&h.tokens()[0], &["İtem"]);
    assert_eq!(result.selected, Some(0));
    assert_eq!(result.proposals[0].exact.len(), 8);
}
