//! Exhaustive typed control. Scope evidence is supplied, not inferred from English.
use Scope::*;
use corollary_executor::v1::{relation_inputs::Span, reports::*};

const H: [&str; 4] = ["Lot A", "Lot B", "Desk", "Store"];
fn span(turn: usize) -> Span {
    Span {
        turn,
        start: 0,
        end: H[turn].chars().count(),
    }
}
fn problem(a: usize, b: usize, equal: bool) -> ([Report; 2], [Lot; 2]) {
    let reports = [
        Report {
            source: span(2),
            lot: a,
        },
        Report {
            source: span(3),
            lot: b,
        },
    ];
    // Equal answers come from different origins, amounts and ratios.
    let lots = [
        Lot {
            source: span(0),
            amount: 6,
            output: 2,
            divisor: 1,
        },
        Lot {
            source: span(1),
            amount: if equal { 4 } else { 7 },
            output: 3,
            divisor: 1,
        },
    ];
    (reports, lots)
}
fn answer(lot: usize, equal: bool) -> Outcome {
    let v = [12, if equal { 12 } else { 21 }];
    Outcome::Answer {
        lots: [lot, 1 - lot],
        values: [v[lot], v[1 - lot]],
    }
}

#[test]
fn two_orders_cover_every_scope_pair_and_both_directions() {
    let options = [
        None,
        Some(Live),
        Some(Hypothetical),
        Some(Withdrawn),
        Some(Superseded),
        Some(Rejected),
    ];
    let mut categories = [0; 4];
    let mut calculations = [0; 2];
    let mut hits = [0; 2];
    let mut questions = 0;
    let mut finished_by_two = [0; 2];
    for equal in [false, true] {
        for (a, b) in [(0, 0), (0, 1), (1, 0), (1, 1)] {
            let (reports, lots) = problem(a, b, equal);
            for left in options {
                for right in options {
                    let (category, expected) = match (left, right) {
                        (None, _) => (0, Outcome::MissingScope(0)),
                        (_, None) => (0, Outcome::MissingScope(1)),
                        (Some(Live), Some(Live)) if a != b => (1, Outcome::Clarify(reports)),
                        (Some(Live), _) => (2, answer(a, equal)),
                        (_, Some(Live)) => (2, answer(b, equal)),
                        _ => (3, Outcome::NoLiveReport),
                    };
                    categories[category] += 1;
                    questions += usize::from(a != b);
                    hits[0] += usize::from(answer(a, equal) == expected);
                    hits[1] += usize::from(answer(b, equal) == expected);
                    for (index, order) in [Order::Source, Order::ScopeFirst].into_iter().enumerate()
                    {
                        let mut job = Frontier::new(&H, reports, lots, order).unwrap();
                        let seek = |r: Report| {
                            [left, right][r.source.turn - 2].map(|scope| Evidence {
                                report: r.source,
                                citation: r.source,
                                scope,
                            })
                        };
                        let verify = |r: Report, e: Evidence| Some(e) == seek(r);
                        assert_eq!(job.advance(1, 1, seek, verify), Outcome::Suspended);
                        let partial = job.advance(2, 2, seek, verify);
                        if partial != Outcome::Suspended {
                            assert_eq!(partial, expected);
                            finished_by_two[index] += 1;
                        }
                        assert_eq!(job.advance(2, 4, seek, verify), expected);
                        let mut direct = Frontier::new(&H, reports, lots, order).unwrap();
                        assert_eq!(direct.advance(2, 4, seek, verify), expected);
                        assert_eq!(direct.trace(), job.trace());
                        calculations[index] += job
                            .trace()
                            .iter()
                            .filter(|n| matches!(n, Task::Calculate(_)))
                            .count();
                        assert_eq!(job.advance(2, 4, |_| panic!(), |_, _| panic!()), expected);
                    }
                }
            }
        }
    }
    assert_eq!(categories, [88, 4, 68, 128]);
    assert_eq!(hits, [52, 52]);
    assert_eq!(questions, 144);
    assert_eq!(calculations, [160, 136]);
    assert_eq!(finished_by_two, [208, 220]);
}

#[test]
fn two_live_readings_then_only_the_intended_one_even_at_equal_totals() {
    for equal in [false, true] {
        for a in [0, 1] {
            let (reports, lots) = problem(a, 1 - a, equal);
            for keep in [0, 1] {
                for order in [Order::Source, Order::ScopeFirst] {
                    let mut job = Frontier::new(&H, reports, lots, order).unwrap();
                    let seek = |r: Report| {
                        Some(Evidence {
                            report: r.source,
                            citation: r.source,
                            scope: Scope::Live,
                        })
                    };
                    assert_eq!(
                        job.advance(2, 4, seek, |_, _| true),
                        Outcome::Clarify(reports)
                    );
                    assert_eq!(job.evidence(), reports.map(seek));
                    assert!(job.what_if(span(0), 10).is_none());
                    let drop = reports[1 - keep].source;
                    let reply = H[drop.turn];
                    let evidence = Evidence {
                        report: drop,
                        citation: Span {
                            turn: H.len(),
                            start: 0,
                            end: reply.chars().count(),
                        },
                        scope: Scope::Withdrawn,
                    };
                    assert!(!job.clarify(reply, evidence, |_, _, _| false));
                    for wrong in [
                        Evidence {
                            report: span(0),
                            ..evidence
                        },
                        Evidence {
                            citation: span(0),
                            ..evidence
                        },
                        Evidence {
                            scope: Scope::Live,
                            ..evidence
                        },
                    ] {
                        assert!(!job.clarify(reply, wrong, |_, _, _| true));
                    }
                    assert_eq!(job.resolution(), None);
                    assert!(job.clarify(reply, evidence, |s, _, e| e.report.text(&H) == Some(s)));
                    assert!(!job.clarify(reply, evidence, |_, _, _| true));
                    assert_eq!(job.resolution(), Some(evidence));
                    assert_eq!(job.source(evidence.citation), None);
                    assert_eq!(job.resolution_source(), Some(reply));
                    assert_eq!(job.evidence(), reports.map(seek));
                    let lot = reports[keep].lot;
                    let expected = answer(lot, equal);
                    let resume =
                        |j: &mut Frontier<'_>| j.advance(2, 4, |_| panic!(), |_, _| panic!());
                    assert_eq!(resume(&mut job), expected);
                    let Outcome::Answer { values: old, .. } = expected else {
                        unreachable!()
                    };
                    for (i, m) in lots.iter().enumerate() {
                        assert_eq!(job.what_if(m.source, m.amount), Some(expected));
                        let Some(Outcome::Answer {
                            lots: owners,
                            values,
                        }) = job.what_if(m.source, m.amount + 1)
                        else {
                            panic!()
                        };
                        let affected = usize::from(i != lot);
                        assert_eq!(owners, [lot, 1 - lot]);
                        assert_eq!(values[affected], old[affected] + m.output);
                        assert_eq!(values[1 - affected], old[1 - affected]);
                        assert_eq!(resume(&mut job), expected);
                    }
                    assert!(job.what_if(drop, 9).is_none());
                }
            }
        }
    }
}

#[test]
fn retry_only_the_disputed_report_and_retain_rejected_citation() {
    let (reports, lots) = problem(0, 1, false);
    let mut job = Frontier::new(&H, reports, lots, Order::ScopeFirst).unwrap();
    let candidate = |i: usize| Evidence {
        report: reports[i].source,
        citation: span(2 + i),
        scope: Live,
    };
    let bad = candidate(1);
    let good = Evidence {
        scope: Hypothetical,
        ..bad
    };
    assert_eq!(
        job.advance(
            2,
            2,
            |r| Some(candidate(r.source.turn - 2)),
            |_, e| e != bad
        ),
        Outcome::MissingScope(1)
    );
    assert_eq!(job.attempts()[1], (1, Some(bad)));
    assert!(!job.reconsider(3, bad, |_, _| panic!()));
    assert!(!job.reconsider(2, good, |_, _| panic!()));
    assert!(job.reconsider(3, good, |r, e| r == reports[1] && e == good));
    assert_eq!(
        job.trace(),
        &[Task::Inspect(0), Task::Inspect(1), Task::Inspect(1)]
    );
    assert_eq!(job.evidence(), [Some(candidate(0)), Some(good)]);
    assert_eq!(
        job.advance(2, 5, |_| panic!(), |_, _| panic!()),
        answer(0, false)
    );
    assert!(!job.reconsider(6, bad, |_, _| panic!()));
}
