//! External client controls for bounded, source-addressed inquiry.
//! Authority comes from the fixture certificates; no text is graded here.
use corollary_executor::v1::{
    agenda::{Inquiry, Priority, Reading, Status, rank},
    relation_inputs::Span,
    reports::{Evidence, Lot, Outcome, Report, Scope, Task},
    source_scope::{Features, Reader, fit},
};

const H: [&str; 8] = [
    "Six boxes at two units per box",
    "Four boxes at three units per box",
    "North report assigns the first lot",
    "South report",
    "North register",
    "South register",
    "Disputed appendix",
    " ",
];

fn span(history: &[&str], turn: usize) -> Span {
    Span {
        turn,
        start: 0,
        end: history[turn].chars().count(),
    }
}

fn problem(history: &[&str]) -> ([Report; 2], [Lot; 2]) {
    (
        std::array::from_fn(|i| Report {
            source: span(history, i + 2),
            lot: i,
        }),
        [
            Lot {
                source: span(history, 0),
                amount: 6,
                output: 2,
                divisor: 1,
            },
            Lot {
                source: span(history, 1),
                amount: 4,
                output: 3,
                divisor: 1,
            },
        ],
    )
}

fn certificates(history: &[&str], scopes: [Scope; 2]) -> [Evidence; 2] {
    std::array::from_fn(|i| Evidence {
        report: span(history, i + 2),
        citation: span(history, i + 4),
        scope: scopes[i],
    })
}

fn answer(owner_zero_lot: usize) -> Outcome {
    Outcome::Answer {
        lots: [owner_zero_lot, 1 - owner_zero_lot],
        values: [12, 12],
    }
}

#[test]
fn equal_caps_suspend_and_resume_without_repeating_work() {
    let (reports, lots) = problem(&H);
    let evidence = certificates(&H, [Scope::Live, Scope::Withdrawn]);
    let verify = |r: Report, e| reports[r.lot] == r && evidence[r.lot] == e;
    for (priority, first) in [
        (Priority::Fixed, Reading::First),
        (Priority::Shorter, Reading::Second),
    ] {
        let mut inquiry = Inquiry::new(&H, reports, lots, priority).unwrap();
        assert_eq!(inquiry.plans()[0].reading, first);
        let missing = |_| panic!("unexpected lookup");
        assert_eq!(
            inquiry.advance(0, 1, 4, missing, verify),
            Outcome::Suspended
        );
        assert!(inquiry.offered().is_empty());
        for _ in 0..2 {
            assert_eq!(
                inquiry.advance(1, 0, 4, missing, verify),
                Outcome::Suspended
            );
            assert_eq!(inquiry.offered().len(), 1);
            assert!(inquiry.attempts().is_empty());
            assert_eq!(inquiry.statuses(), [Status::Pending; 3]);
        }
        assert_eq!(
            inquiry.advance(
                1,
                1,
                1,
                |p| {
                    assert_eq!(p.plan.reading, first);
                    assert_eq!(p.missing, [true, true]);
                    evidence.map(Some)
                },
                verify
            ),
            Outcome::Suspended
        );
        for _ in 0..2 {
            assert_eq!(
                inquiry.advance(1, 1, 1, missing, verify),
                Outcome::Suspended
            );
        }
        assert_eq!(inquiry.attempts().len(), 1);
        assert_eq!(inquiry.certificate_checks(), 2);
        assert_eq!(inquiry.evidence(), evidence.map(Some));
        assert_eq!(inquiry.advance(1, 1, 4, missing, verify), answer(0));
        assert_eq!(inquiry.advance(1, 1, 4, missing, verify), answer(0));
        let frontier = inquiry.into_frontier().ok().unwrap();
        assert_eq!(frontier.evidence(), evidence.map(Some));
        assert_eq!(
            frontier.trace(),
            &[
                Task::Inspect(0),
                Task::Inspect(1),
                Task::Calculate(0),
                Task::Calculate(1)
            ]
        );
    }
}

#[test]
fn skip_refuted_sibling_without_spending_a_plan() {
    let (reports, lots) = problem(&H);
    let evidence = certificates(&H, [Scope::Live, Scope::Live]);
    let mut inquiry = Inquiry::new(&H, reports, lots, Priority::Fixed).unwrap();
    let verify = |r: Report, e| evidence[r.lot] == e;
    assert_eq!(
        inquiry.advance(
            1,
            2,
            4,
            |p| {
                assert_eq!(p.plan.reading, Reading::First);
                [Some(evidence[0]), None]
            },
            verify
        ),
        Outcome::Suspended
    );
    assert_eq!(
        inquiry.statuses(),
        [Status::Unknown, Status::Refuted, Status::Pending]
    );
    assert_eq!(inquiry.offered().len(), 1);
    assert_eq!(
        inquiry.advance(
            2,
            2,
            4,
            |p| {
                assert_eq!(p.plan.reading, Reading::Both);
                assert_eq!(p.missing, [false, true]);
                [None, Some(evidence[1])]
            },
            verify
        ),
        Outcome::Clarify(reports)
    );
    assert_eq!(
        inquiry.statuses(),
        [Status::Refuted, Status::Refuted, Status::Supported]
    );
    assert_eq!(inquiry.offered().len(), 2);
    assert_eq!(inquiry.certificate_checks(), 2);
}

#[test]
fn unsupported_ranked_plans_do_not_select_a_reading() {
    let (reports, lots) = problem(&H);
    let mut inquiry = Inquiry::new(&H, reports, lots, Priority::Fixed).unwrap();
    let verify = |_, _| panic!("no candidate certificate");
    assert_eq!(
        inquiry.advance(2, 2, 4, |_| [None; 2], verify),
        Outcome::Suspended
    );
    assert_eq!(
        inquiry.statuses(),
        [Status::Unknown, Status::Unknown, Status::Pending]
    );
    let inquiry = inquiry.into_frontier().err().unwrap();
    let mut inquiry = inquiry;
    assert_eq!(
        inquiry.advance(3, 3, 4, |_| [None; 2], verify),
        Outcome::MissingScope(0)
    );
    assert_eq!(inquiry.statuses(), [Status::Unknown; 3]);
    assert_eq!(inquiry.certificate_checks(), 0);
    assert!(inquiry.into_frontier().is_err());
}

#[test]
fn followups_revisit_only_the_earliest_missing_certificate() {
    let (reports, lots) = problem(&H);
    let evidence = certificates(&H, [Scope::Live, Scope::Withdrawn]);
    let mut inquiry = Inquiry::new(&H, reports, lots, Priority::Fixed).unwrap();
    let verify = |r: Report, e| evidence[r.lot] == e;
    let wrong = Evidence {
        scope: Scope::Withdrawn,
        ..evidence[0]
    };
    assert!(!inquiry.reconsider(9, evidence[0], |_, _| panic!()));
    assert_eq!(
        inquiry.advance(3, 1, 4, |_| [Some(wrong), Some(evidence[1])], verify),
        Outcome::MissingScope(0)
    );
    assert_eq!(
        inquiry.statuses(),
        [Status::Unknown, Status::Refuted, Status::Refuted]
    );
    assert_eq!(inquiry.attempts()[0].accepted, [false, true]);
    assert_eq!(inquiry.evidence(), [None, Some(evidence[1])]);
    assert!(!inquiry.reconsider(9, wrong, |_, _| panic!()));
    assert!(!inquiry.reconsider(1, evidence[0], |_, _| panic!()));
    let wrong_address = Evidence {
        report: reports[1].source,
        ..evidence[0]
    };
    let empty_citation = Evidence {
        citation: span(&H, 7),
        ..evidence[0]
    };
    let irrelevant = Evidence {
        citation: span(&H, 6),
        ..evidence[0]
    };
    assert!(!inquiry.reconsider(9, wrong_address, |_, _| panic!()));
    assert!(!inquiry.reconsider(9, empty_citation, |_, _| panic!()));
    assert!(!inquiry.reconsider(9, irrelevant, verify));
    assert!(!inquiry.reconsider(9, irrelevant, |_, _| panic!()));
    assert!(!inquiry.reconsider(4, evidence[0], |_, _| panic!()));
    assert!(inquiry.reconsider(5, evidence[0], verify));
    assert_eq!(
        inquiry.followups(),
        &[
            (0, wrong_address, false),
            (0, empty_citation, false),
            (0, irrelevant, false),
            (0, evidence[0], true)
        ]
    );
    assert_eq!(inquiry.certificate_checks(), 4);
    assert_eq!(
        inquiry.advance(3, 5, 4, |_| panic!(), |_, _| panic!()),
        answer(0)
    );
    assert!(!inquiry.reconsider(9, evidence[1], |_, _| panic!()));
}

// Deliberately train on the fixture to construct a strong, possibly wrong
// "both" prior. This is an adversarial control, not a held-out accuracy test.
fn both_readers() -> [Reader; 3] {
    let synthetic = Features::pair(H[2], H[3]).unwrap();
    let data = vec![(synthetic, 2); 32];
    [11, 23, 47].map(|seed| fit(&data, seed, false).unwrap().0)
}

#[test]
fn evidence_beats_high_priority_and_can_exclude_every_plan() {
    let (reports, lots) = problem(&H);
    let readers = both_readers();
    for (scopes, outcome) in [
        ([Scope::Withdrawn, Scope::Live], answer(1)),
        ([Scope::Withdrawn, Scope::Withdrawn], Outcome::NoLiveReport),
    ] {
        let mut inquiry = Inquiry::new(&H, reports, lots, Priority::Neural(&readers)).unwrap();
        let top = inquiry.plans()[0];
        assert_eq!(top.reading, Reading::Both);
        assert!(top.score.unwrap() > 0.9);
        let evidence = certificates(&H, scopes);
        assert_eq!(
            inquiry.advance(
                1,
                1,
                4,
                |p| {
                    assert_eq!(p.plan, top);
                    evidence.map(Some)
                },
                |r, e| evidence[r.lot] == e
            ),
            outcome
        );
        assert_eq!(inquiry.statuses()[0], Status::Refuted);
        assert_eq!(inquiry.certificate_checks(), 2);
        let frontier = inquiry.into_frontier().ok().unwrap();
        if outcome == Outcome::NoLiveReport {
            assert_eq!(frontier.trace(), &[Task::Inspect(0), Task::Inspect(1)]);
            assert!(frontier.what_if(lots[0].source, 7).is_none());
        }
    }
}

#[test]
fn unencodable_reports_keep_unscored_source_addressed_options() {
    let mut history = H;
    history[2] = "105";
    history[3] = "106";
    let (reports, lots) = problem(&history);
    let readers = both_readers();
    let expected = rank(&history, reports, Priority::Fixed).unwrap();
    let mut inquiry = Inquiry::new(&history, reports, lots, Priority::Neural(&readers)).unwrap();
    assert_eq!(inquiry.plans(), &expected);
    assert!(
        inquiry
            .plans()
            .iter()
            .all(|p| p.score.is_none() && p.reports == reports)
    );
    let evidence = certificates(&history, [Scope::Withdrawn, Scope::Live]);
    assert_eq!(
        inquiry.advance(1, 1, 4, |_| evidence.map(Some), |r, e| evidence[r.lot] == e),
        answer(1)
    );
}

#[test]
fn transferred_state_requires_verified_clarification_even_at_equal_totals() {
    let (reports, lots) = problem(&H);
    let evidence = certificates(&H, [Scope::Live; 2]);
    for keep in 0..2 {
        let mut inquiry = Inquiry::new(&H, reports, lots, Priority::Fixed).unwrap();
        assert_eq!(
            inquiry.advance(1, 1, 1, |_| evidence.map(Some), |r, e| evidence[r.lot] == e),
            Outcome::Suspended
        );
        let mut inquiry = inquiry.into_frontier().err().unwrap();
        assert_eq!(
            inquiry.advance(1, 1, 2, |_| panic!(), |_, _| panic!()),
            Outcome::Clarify(reports)
        );
        let mut frontier = inquiry.into_frontier().ok().unwrap();
        assert_eq!(frontier.evidence(), evidence.map(Some));
        assert!(frontier.what_if(lots[0].source, 7).is_none());
        let drop = reports[1 - keep];
        let reply = if keep == 0 {
            "Withdraw South report"
        } else {
            "Withdraw North report"
        };
        let withdrawal = Evidence {
            report: drop.source,
            citation: Span {
                turn: H.len(),
                start: 0,
                end: reply.chars().count(),
            },
            scope: Scope::Withdrawn,
        };
        let verify = |text: &str, pair: [Report; 2], cited: Evidence| {
            text == reply && pair == reports && cited == withdrawal
        };
        assert!(!frontier.clarify("No change to records.", withdrawal, verify));
        assert!(!frontier.clarify(
            reply,
            Evidence {
                report: reports[keep].source,
                ..withdrawal
            },
            verify
        ));
        assert!(!frontier.clarify(
            reply,
            Evidence {
                citation: span(&H, 4),
                ..withdrawal
            },
            |_, _, _| panic!()
        ));
        assert_eq!(frontier.resolution(), None);
        assert_eq!(
            frontier.advance(2, 4, |_| panic!(), |_, _| panic!()),
            Outcome::Clarify(reports)
        );
        assert!(frontier.clarify(reply, withdrawal, verify));
        assert_eq!(frontier.resolution(), Some(withdrawal));
        assert_eq!(frontier.evidence(), evidence.map(Some));
        assert_eq!(
            frontier.advance(2, 4, |_| panic!(), |_, _| panic!()),
            answer(keep)
        );
        let changed = if keep == 0 { [14, 12] } else { [12, 14] };
        assert_eq!(
            frontier.what_if(lots[0].source, 7),
            Some(Outcome::Answer {
                lots: [keep, 1 - keep],
                values: changed,
            })
        );
        assert!(frontier.what_if(drop.source, 9).is_none());
        assert_eq!(
            frontier.advance(2, 4, |_| panic!(), |_, _| panic!()),
            answer(keep)
        );
    }
}

#[test]
fn a_second_proposer_does_not_make_a_rejected_certificate_fresh() {
    let (reports, lots) = problem(&H);
    let e = certificates(&H, [Scope::Rejected, Scope::Withdrawn]);
    let mut q = Inquiry::new(&H, reports, lots, Priority::Fixed).unwrap();
    assert_eq!(
        q.advance(3, 3, 4, |_| [Some(e[0]), None], |_, _| false),
        Outcome::MissingScope(0)
    );
    assert_eq!(q.attempts().len(), 3);
    assert_eq!(q.certificate_checks(), 1);
    assert!(!q.reconsider(4, e[0], |_, _| panic!()));
    assert!(q.reconsider(
        4,
        Evidence {
            citation: span(&H, 6),
            ..e[0]
        },
        |_, _| true
    ));
    assert!(q.reconsider(5, e[1], |_, _| true));
    assert_eq!(
        q.advance(3, 5, 4, |_| panic!(), |_, _| panic!()),
        Outcome::NoLiveReport
    );
    assert_eq!(q.statuses(), [Status::Refuted; 3]);
}
