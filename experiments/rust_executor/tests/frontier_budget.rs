use corollary_executor::v1::relation_inputs::Span;
use corollary_executor::v1::reports::{
    Evidence, Frontier, Lot, Order, Outcome, Report, Scope, Task,
};

const HISTORY: [&str; 7] = [
    "First report",
    "Second report",
    "First lot",
    "Second lot",
    "First scope witness",
    "Second scope witness",
    "   ",
];

fn span(turn: usize) -> Span {
    Span {
        turn,
        start: 0,
        end: HISTORY[turn].chars().count(),
    }
}

fn inputs() -> ([Report; 2], [Lot; 2]) {
    (
        [
            Report {
                source: span(0),
                lot: 0,
            },
            Report {
                source: span(1),
                lot: 1,
            },
        ],
        [
            Lot {
                source: span(2),
                amount: 6,
                output: 4,
                divisor: 3,
            },
            Lot {
                source: span(3),
                amount: 9,
                output: 5,
                divisor: 3,
            },
        ],
    )
}

fn witness(report: Report, scope: Scope) -> Evidence {
    Evidence {
        report: report.source,
        citation: span(4 + report.source.turn),
        scope,
    }
}

#[test]
fn proposal_limit_preserves_the_unvisited_alternative() {
    let (reports, lots) = inputs();
    for order in [Order::ScopeFirst, Order::Source] {
        let mut frontier = Frontier::new(&HISTORY, reports, lots, order).unwrap();
        let mut visited = Vec::new();
        let mut verified = Vec::new();
        let mut advance = |frontier: &mut Frontier<'_>, proposals, nodes| {
            frontier.advance(
                proposals,
                nodes,
                |report| {
                    visited.push(report);
                    Some(witness(report, Scope::Live))
                },
                |report, _| {
                    verified.push(report);
                    true
                },
            )
        };
        assert_eq!(advance(&mut frontier, 0, 100), Outcome::Suspended);
        assert_eq!(frontier.offered(), &[]);
        assert_eq!(frontier.trace(), &[]);
        assert_eq!(advance(&mut frontier, 1, 100), Outcome::Suspended);
        assert_eq!(frontier.offered(), &reports[..1]);
        assert_eq!(
            frontier.evidence(),
            [Some(witness(reports[0], Scope::Live)), None]
        );
        let trace = frontier.trace().to_vec();
        assert_eq!(advance(&mut frontier, 1, 100), Outcome::Suspended);
        assert_eq!(frontier.trace(), trace.as_slice());

        assert_eq!(advance(&mut frontier, 2, 100), Outcome::Clarify(reports));
        assert_eq!(frontier.offered(), &reports);
        assert_eq!(visited, reports);
        assert_eq!(verified, reports);
        assert_eq!(
            frontier.evidence(),
            reports.map(|report| Some(witness(report, Scope::Live)))
        );
    }
}

#[test]
fn cumulative_node_limits_resume_without_rechecking_and_match_one_pass() {
    let (reports, lots) = inputs();
    for order in [Order::ScopeFirst, Order::Source] {
        let scopes = [Scope::Live, Scope::Superseded];
        let mut frontier = Frontier::new(&HISTORY, reports, lots, order).unwrap();
        let mut visited = Vec::new();
        let mut verified = Vec::new();
        let mut advance = |frontier: &mut Frontier<'_>, nodes| {
            frontier.advance(
                2,
                nodes,
                |report| {
                    visited.push(report);
                    Some(witness(report, scopes[report.source.turn]))
                },
                |report, _| {
                    verified.push(report);
                    true
                },
            )
        };
        assert_eq!(advance(&mut frontier, 0), Outcome::Suspended);
        assert_eq!(frontier.trace(), &[]);
        for node_limit in 1..=3 {
            assert_eq!(advance(&mut frontier, node_limit), Outcome::Suspended);
            assert_eq!(frontier.trace().len(), node_limit);
            assert_eq!(frontier.trace()[0], Task::Inspect(0));
            let saved = frontier.trace().to_vec();
            assert_eq!(advance(&mut frontier, node_limit), Outcome::Suspended);
            assert_eq!(frontier.trace(), saved.as_slice());
        }
        let expected = Outcome::Answer {
            lots: [0, 1],
            values: [8, 15],
        };
        assert_eq!(advance(&mut frontier, 4), expected);
        assert_eq!(advance(&mut frontier, 100), expected);
        assert_eq!(visited, reports);
        assert_eq!(verified, reports);
        assert_eq!(frontier.trace().len(), 4);

        let mut one_pass = Frontier::new(&HISTORY, reports, lots, order).unwrap();
        assert_eq!(
            one_pass.advance(
                2,
                100,
                |report| Some(witness(report, scopes[report.source.turn])),
                |_, _| true,
            ),
            expected
        );
        assert_eq!(frontier.trace(), one_pass.trace());
        assert_eq!(frontier.offered(), one_pass.offered());
        assert_eq!(frontier.evidence(), one_pass.evidence());
    }
}

#[test]
fn refused_missing_and_misaddressed_witnesses_are_unknown() {
    let (reports, lots) = inputs();
    let accepted = witness(reports[1], Scope::Rejected);
    let excluded = witness(reports[0], Scope::Withdrawn);
    for (candidate, authority_refuses, verify_first) in [
        (None, false, false),
        (Some(excluded), true, true),
        (
            Some(Evidence {
                report: reports[1].source,
                ..excluded
            }),
            false,
            false,
        ),
        (
            Some(Evidence {
                citation: span(6),
                ..excluded
            }),
            false,
            false,
        ),
        (
            Some(Evidence {
                citation: Span {
                    turn: HISTORY.len(),
                    start: 0,
                    end: 1,
                },
                ..excluded
            }),
            false,
            false,
        ),
    ] {
        let mut frontier = Frontier::new(&HISTORY, reports, lots, Order::ScopeFirst).unwrap();
        let mut verified = Vec::new();
        let outcome = frontier.advance(
            2,
            4,
            |report| {
                if report == reports[0] {
                    candidate
                } else {
                    Some(accepted)
                }
            },
            |report, _| {
                verified.push(report);
                !(report == reports[0] && authority_refuses)
            },
        );
        assert_eq!(outcome, Outcome::MissingScope(0));
        assert_eq!(frontier.evidence(), [None, Some(accepted)]);
        assert_eq!(frontier.trace(), &[Task::Inspect(0), Task::Inspect(1)]);
        let expected = if verify_first {
            reports.as_slice()
        } else {
            &reports[1..]
        };
        assert_eq!(verified.as_slice(), expected);
    }

    let mut frontier = Frontier::new(&HISTORY, reports, lots, Order::ScopeFirst).unwrap();
    assert_eq!(
        frontier.advance(
            2,
            4,
            |report| Some(if report == reports[0] {
                excluded
            } else {
                accepted
            }),
            |_, _| true,
        ),
        Outcome::NoLiveReport
    );
    assert_eq!(frontier.evidence(), [Some(excluded), Some(accepted)]);
    assert_eq!(frontier.trace(), &[Task::Inspect(0), Task::Inspect(1)]);
}

#[test]
fn a_failed_exact_quotient_cannot_turn_a_live_report_into_an_exclusion() {
    let (reports, original) = inputs();
    for lot in [
        Lot {
            amount: 7,
            ..original[0]
        },
        Lot {
            amount: u64::MAX,
            output: 2,
            divisor: 1,
            ..original[0]
        },
    ] {
        let lots = [lot, original[1]];
        let mut frontier = Frontier::new(&HISTORY, reports, lots, Order::ScopeFirst).unwrap();
        let checked = [
            Some(witness(reports[0], Scope::Superseded)),
            Some(witness(reports[1], Scope::Live)),
        ];
        assert_eq!(
            frontier.advance(2, 2, |report| checked[report.source.turn], |_, _| true,),
            Outcome::Suspended
        );
        assert_eq!(frontier.evidence(), checked);
        assert_eq!(
            frontier.advance(
                2,
                3,
                |_| panic!("already sought"),
                |_, _| panic!("already verified")
            ),
            Outcome::MissingAmount(0)
        );
        assert_eq!(
            frontier.advance(
                2,
                100,
                |_| panic!("already sought"),
                |_, _| panic!("already verified")
            ),
            Outcome::MissingAmount(0)
        );
        assert_eq!(frontier.evidence(), checked);
        assert_eq!(
            frontier.trace(),
            &[Task::Inspect(0), Task::Inspect(1), Task::Calculate(0)]
        );
    }
}
