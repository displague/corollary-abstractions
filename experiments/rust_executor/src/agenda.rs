//! Order hypotheses for a conflict, never evidence for settling one.
use crate::{
    relation_inputs::tokenize,
    reports::{Evidence, Frontier, Lot, Order, Outcome, Report, Scope},
    source_scope::{Features, Linear, Reader},
};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Reading {
    First,
    Second,
    Both,
}

impl Reading {
    pub fn live(self) -> [bool; 2] {
        match self {
            Self::First => [true, false],
            Self::Second => [false, true],
            Self::Both => [true, true],
        }
    }
}

pub enum Priority<'a> {
    Fixed,
    Shorter,
    Neural(&'a [Reader; 3]),
    Linear(&'a [Linear; 3]),
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Plan {
    pub reports: [Report; 2],
    pub reading: Reading,
    /// Softmax mean for this reading. No probability is assigned by a heuristic.
    pub score: Option<f64>,
}

/// The addresses preserve order and digits even if an encoder loses them.
/// Coordinates refer to the supplied history, never the order of search.
/// An abstaining encoder leaves all three candidates in unscored fixed order.
pub fn rank(history: &[&str], reports: [Report; 2], priority: Priority<'_>) -> Option<[Plan; 3]> {
    let [left, right] = reports.map(|r| r.source);
    if reports[0].lot == reports[1].lot
        || reports.iter().any(|r| r.lot > 1)
        || (left.turn == right.turn && left.start < right.end && right.start < left.end)
    {
        return None;
    }
    let a = left.text(history)?;
    let b = right.text(history)?;
    if [a, b].iter().any(|s| s.trim().is_empty() || s.len() > 4096) {
        return None;
    }
    let mut order = [Reading::First, Reading::Second, Reading::Both].map(|reading| Plan {
        reports,
        reading,
        score: None,
    });
    let mean = |p: [[f64; 3]; 3]| -> [f64; 3] {
        std::array::from_fn(|i| (p[0][i] + p[1][i] + p[2][i]) / 3.)
    };
    let scores = match priority {
        Priority::Fixed => return Some(order),
        Priority::Shorter => {
            if tokenize(left.turn, a).len() > tokenize(right.turn, b).len() {
                order.swap(0, 1)
            }
            return Some(order);
        }
        learned => {
            let Some(x) = Features::pair(a, b) else {
                return Some(order);
            };
            match learned {
                Priority::Neural(m) => mean(m.each_ref().map(|r| r.scores(&x))),
                Priority::Linear(m) => mean(m.each_ref().map(|r| r.scores(&x))),
                _ => unreachable!(),
            }
        }
    };
    for (p, s) in order.iter_mut().zip(scores) {
        p.score = Some(s)
    }
    order.sort_by(|a, b| b.score.unwrap().total_cmp(&a.score.unwrap()));
    Some(order)
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Status {
    Pending,
    Unknown,
    Refuted,
    Supported,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Probe {
    pub plan: Plan,
    /// Do not re-query an established premise. Both may be outstanding.
    pub missing: [bool; 2],
}
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Attempt {
    pub request: Probe,
    pub returned: [Option<Evidence>; 2],
    pub accepted: [bool; 2],
}

/// A lookup returns candidate citations from a single immutable authority snapshot.
/// Only the caller's independent verifier can establish a premise. A certificate
/// against the proposed reading is useful too. A revision needs a new search.
pub struct Inquiry<'a> {
    history: &'a [&'a str],
    plans: [Plan; 3],
    next: usize,
    offered: Vec<Plan>,
    certificate_checks: usize,
    trace: Vec<Attempt>,
    followups: Vec<(usize, Evidence, bool)>,
    known: [Option<Evidence>; 2],
    frontier: Frontier<'a>,
}
impl<'a> Inquiry<'a> {
    pub fn new(
        history: &'a [&'a str],
        reports: [Report; 2],
        lots: [Lot; 2],
        priority: Priority<'_>,
    ) -> Option<Self> {
        Some(Self {
            history,
            plans: rank(history, reports, priority)?,
            next: 0,
            offered: vec![],
            certificate_checks: 0,
            trace: vec![],
            followups: vec![],
            known: [None; 2],
            frontier: Frontier::new(history, reports, lots, Order::ScopeFirst)?,
        })
    }

    pub fn offered(&self) -> &[Plan] {
        &self.offered
    }
    /// Actual calls to the external trust predicate, at most two per joint lookup.
    pub fn certificate_checks(&self) -> usize {
        self.certificate_checks
    }

    pub fn attempts(&self) -> &[Attempt] {
        &self.trace
    }
    pub fn evidence(&self) -> [Option<Evidence>; 2] {
        self.known
    }
    pub fn plans(&self) -> &[Plan; 3] {
        &self.plans
    }

    pub fn statuses(&self) -> [Status; 3] {
        std::array::from_fn(|i| {
            let expected = self.plans[i].reading.live();
            if self
                .known
                .iter()
                .enumerate()
                .any(|(j, e)| e.is_some_and(|v| (v.scope == Scope::Live) != expected[j]))
            {
                Status::Refuted
            } else if self.known.iter().all(Option::is_some) {
                Status::Supported
            } else if i < self.next {
                Status::Unknown
            } else {
                Status::Pending
            }
        })
    }

    pub fn followups(&self) -> &[(usize, Evidence, bool)] {
        &self.followups
    }

    /// After exhausting the agenda, request a *new* citation for the earliest
    /// unresolved report. No new guesses from the ranker are necessary.
    pub fn reconsider(
        &mut self,
        lookup_limit: usize,
        e: Evidence,
        verify: impl FnOnce(Report, Evidence) -> bool,
    ) -> bool {
        let Some(i) = self.known.iter().position(Option::is_none) else {
            return false;
        };
        if self.next != 3
            || self.trace.len() + self.followups.len() >= lookup_limit
            || self.trace.iter().any(|t| t.returned[i] == Some(e))
            || self.followups.iter().any(|&(j, x, _)| j == i && x == e)
        {
            return false;
        }
        let r = self.plans[0].reports[i];
        let accepted = e.report == r.source
            && e.citation
                .text(self.history)
                .is_some_and(|s| !s.trim().is_empty())
            && {
                self.certificate_checks += 1;
                verify(r, e)
            };
        self.followups.push((i, e, accepted));
        if accepted {
            self.known[i] = Some(e)
        }
        accepted
    }

    /// Cumulative plan and external lookup limits. Each request is one joint
    /// evidence query for at most two independent report certificates. Once
    /// both are known, node_limit separately bounds the underlying frontier
    /// (two inspections plus at most two exact calculations).
    pub fn advance(
        &mut self,
        plan_limit: usize,
        lookup_limit: usize,
        node_limit: usize,
        mut lookup: impl FnMut(Probe) -> [Option<Evidence>; 2],
        mut verify: impl FnMut(Report, Evidence) -> bool,
    ) -> Outcome {
        while self.known.contains(&None) && self.next < 3 {
            if self.statuses()[self.next] == Status::Refuted {
                self.next += 1;
                continue;
            }
            let plan = self.plans[self.next];
            if self.offered.len() == self.trace.len() {
                if self.offered.len() >= plan_limit {
                    return Outcome::Suspended;
                }
                self.offered.push(plan);
            }
            if self.trace.len() >= lookup_limit {
                return Outcome::Suspended;
            }
            self.next += 1;
            let request = Probe {
                plan,
                missing: self.known.map(|e| e.is_none()),
            };
            let returned = lookup(request);
            let accepted = std::array::from_fn(|i| {
                let r = plan.reports[i];
                if request.missing[i]
                    && let Some(e) = returned[i]
                    && !self.trace.iter().any(|t| t.returned[i] == Some(e))
                    && e.report == r.source
                    && e.citation
                        .text(self.history)
                        .is_some_and(|s| !s.trim().is_empty())
                    && {
                        self.certificate_checks += 1;
                        verify(r, e)
                    }
                {
                    self.known[i] = Some(e);
                    true
                } else {
                    false
                }
            });
            self.trace.push(Attempt {
                request,
                returned,
                accepted,
            });
        }
        if let Some(i) = self.known.iter().position(Option::is_none) {
            return Outcome::MissingScope(i);
        }
        let [first, _] = self.plans[0].reports;
        let evidence = self.known;
        let checked = |r: Report| evidence[usize::from(r != first)];
        self.frontier
            .advance(2, node_limit, checked, |r, e| checked(r) == Some(e))
    }

    /// Transfer the actual, resumable reasoning state. Partial lookups stay
    /// in this object until the pair has been independently established.
    pub fn into_frontier(self) -> Result<Frontier<'a>, Self> {
        if self.known.contains(&None) || self.frontier.evidence() != self.known {
            Err(self)
        } else {
            Ok(self.frontier)
        }
    }
}
