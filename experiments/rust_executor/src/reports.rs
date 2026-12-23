//! Discriminate between two source reports without changing session facts.
//! All semantic premises are supplied. A scope check is a separate operation
//! from evaluating a conditional amount.
use crate::{conditional, relation_inputs::Span};

/// Persons and lots have stable positions, fixed by the same problem.
/// Each report gives the lot for person zero. The other receives the other lot.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Report {
    pub source: Span,
    pub lot: usize,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Lot {
    pub source: Span,
    pub amount: u64,
    pub output: u64,
    pub divisor: u64,
}
impl Lot {
    fn calculate(self) -> Option<u64> {
        let value = conditional::exact(self.amount, self.output, self.divisor)?;
        conditional::verifies(self.amount, self.output, self.divisor, value).then_some(value)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Scope {
    Live,
    Hypothetical,
    Withdrawn,
    Superseded,
    Rejected,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Evidence {
    pub report: Span,
    pub citation: Span,
    pub scope: Scope,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Order {
    Source,
    ScopeFirst,
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Task {
    Inspect(usize),
    Calculate(usize),
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Outcome {
    Suspended,
    MissingScope(usize),
    NoLiveReport,
    Clarify([Report; 2]),
    MissingAmount(usize),
    /// Both owner-to-lot mappings and both conditional answers, in owner order.
    Answer {
        lots: [usize; 2],
        values: [u64; 2],
    },
}

/// A bounded in-memory search tied to the original history. Independent caps
/// are cumulative, so resuming with the same limits does no additional work.
/// Private fields keep assessments and cached amounts aligned with their sources.
pub struct Frontier<'a> {
    history: &'a [&'a str],
    reports: [Report; 2],
    lots: [Lot; 2],
    offered: usize,
    checked: [bool; 2],
    evidence: [Option<Evidence>; 2],
    amounts: [Option<Option<u64>>; 2],
    order: Order,
    trace: Vec<Task>,
    attempts: Vec<(usize, Option<Evidence>)>,
    resolution: Option<(Evidence, &'a str)>,
}
fn good(history: &[&str], at: Span) -> bool {
    at.text(history).is_some_and(|s| !s.trim().is_empty())
}
fn disjoint(a: Span, b: Span) -> bool {
    a.turn != b.turn || a.end <= b.start || b.end <= a.start
}

impl<'a> Frontier<'a> {
    pub fn new(
        history: &'a [&'a str],
        reports: [Report; 2],
        lots: [Lot; 2],
        order: Order,
    ) -> Option<Self> {
        let [a, b] = reports;
        if !disjoint(a.source, b.source)
            || !disjoint(lots[0].source, lots[1].source)
            || reports
                .iter()
                .any(|r| r.lot > 1 || !good(history, r.source))
            || lots.iter().any(|m| !good(history, m.source))
        {
            return None;
        }
        Some(Self {
            history,
            reports,
            lots,
            offered: 0,
            checked: [false; 2],
            evidence: [None; 2],
            amounts: [None; 2],
            order,
            trace: Vec::new(),
            attempts: Vec::new(),
            resolution: None,
        })
    }

    pub fn trace(&self) -> &[Task] {
        &self.trace
    }
    pub fn offered(&self) -> &[Report] {
        &self.reports[..self.offered]
    }
    pub fn evidence(&self) -> [Option<Evidence>; 2] {
        self.evidence
    }
    pub fn resolution(&self) -> Option<Evidence> {
        self.resolution.map(|(e, _)| e)
    }
    pub fn attempts(&self) -> &[(usize, Option<Evidence>)] {
        &self.attempts
    }
    /// Resolve only against the immutable source history, including after
    /// clarification. A refused future citation cannot acquire a referent.
    pub fn source(&self, s: Span) -> Option<&'a str> {
        s.text(self.history)
    }
    /// Only an accepted reply becomes evidence. The caller owns rejected
    /// transport inputs and must apply its own request limit.
    pub fn resolution_source(&self) -> Option<&'a str> {
        let (e, reply) = self.resolution?;
        Span {
            turn: 0,
            ..e.citation
        }
        .text(&[reply])
    }

    /// Explicit new evidence for the earliest unresolved scope in the
    /// original history. Each distinct attempt costs one more node, even
    /// when the verifier rejects it. Already accepted checks stay cached.
    pub fn reconsider(
        &mut self,
        nodes: usize,
        e: Evidence,
        verify: impl FnOnce(Report, Evidence) -> bool,
    ) -> bool {
        let Outcome::MissingScope(i) = self.decision() else {
            return false;
        };
        if self.trace.len() >= nodes || self.attempts.contains(&(i, Some(e))) {
            return false;
        }
        self.trace.push(Task::Inspect(i));
        self.attempts.push((i, Some(e)));
        let r = self.reports[i];
        if e.report != r.source || !good(self.history, e.citation) || !verify(r, e) {
            return false;
        }
        self.evidence[i] = Some(e);
        true
    }

    fn live(&self, i: usize) -> bool {
        self.evidence[i].is_some_and(|e| e.scope == Scope::Live)
            && self
                .resolution()
                .is_none_or(|e| e.report != self.reports[i].source)
    }

    /// Neither a missing check nor a suspended sibling permits selection.
    fn decision(&self) -> Outcome {
        if self.offered < 2 || self.checked.contains(&false) {
            return Outcome::Suspended;
        }
        if let Some(i) = self.evidence.iter().position(Option::is_none) {
            return Outcome::MissingScope(i);
        }
        let lot = match (self.live(0), self.live(1)) {
            (false, false) => return Outcome::NoLiveReport,
            (true, true) if self.reports[0].lot != self.reports[1].lot => {
                return Outcome::Clarify(self.reports);
            }
            (true, _) => self.reports[0].lot,
            (_, true) => self.reports[1].lot,
        };
        let mut values = [0; 2];
        for i in 0..2 {
            match self.amounts[i] {
                Some(Some(n)) => values[i] = n,
                Some(None) => return Outcome::MissingAmount(i),
                None => return Outcome::Suspended,
            }
        }
        Outcome::Answer {
            lots: [lot, 1 - lot],
            values: [values[lot], values[1 - lot]],
        }
    }

    fn next(&self) -> Option<Task> {
        let pending = self.checked.iter().position(|&seen| !seen);
        let need = self.amounts.iter().position(Option::is_none);
        if self.order == Order::Source
            && self.checked[0]
            && self.live(0)
            && pending == Some(1)
            && let Some(i) = need
        {
            return Some(Task::Calculate(i));
        }
        if let Some(i) = pending {
            return Some(Task::Inspect(i));
        }
        if self.decision() == Outcome::Suspended {
            need.map(Task::Calculate)
        } else {
            None
        }
    }

    /// Evidence is untrusted until the caller verifies the specific claim.
    /// An absent or refused witness is unknown, never an exclusion.
    pub fn advance(
        &mut self,
        proposals: usize,
        nodes: usize,
        mut seek: impl FnMut(Report) -> Option<Evidence>,
        mut verify: impl FnMut(Report, Evidence) -> bool,
    ) -> Outcome {
        while self.trace.len() < nodes {
            let Some(task) = self.next() else { break };
            match task {
                Task::Inspect(i) => {
                    if i >= proposals {
                        break;
                    }
                    self.offered = self.offered.max(i + 1);
                    let r = self.reports[i];
                    let attempt = seek(r);
                    self.attempts.push((i, attempt));
                    self.evidence[i] = attempt.filter(|&e| {
                        e.report == r.source && good(self.history, e.citation) && verify(r, e)
                    });
                    self.checked[i] = true;
                }
                Task::Calculate(i) => self.amounts[i] = Some(self.lots[i].calculate()),
            }
            self.trace.push(task);
        }
        self.decision()
    }

    /// A new reply explicitly withdraws one live report. Verify it against
    /// the requested distinction. Keep the original evidence for both reports.
    /// The reply is one new message and cannot cite the old question as itself.
    pub fn clarify(
        &mut self,
        reply: &'a str,
        withdrawal: Evidence,
        verify: impl FnOnce(&str, [Report; 2], Evidence) -> bool,
    ) -> bool {
        if !matches!(self.decision(), Outcome::Clarify(_))
            || withdrawal.scope != Scope::Withdrawn
            || !self.reports.iter().any(|r| r.source == withdrawal.report)
            || withdrawal.citation.turn != self.history.len()
            || !good(
                &[reply],
                Span {
                    turn: 0,
                    ..withdrawal.citation
                },
            )
            || !verify(reply, self.reports, withdrawal)
        {
            return false;
        }
        self.resolution = Some((withdrawal, reply));
        true
    }

    /// Reuse the choice of report in a *counterfactual* calculation. This
    /// operation neither edits history nor claims a replacement fact. It
    /// preserves the identity of the cited lot and the original conversion.
    pub fn what_if(&self, source: Span, amount: u64) -> Option<Outcome> {
        let Outcome::Answer { lots, mut values } = self.decision() else {
            return None;
        };
        let changed = self.lots.iter().position(|m| m.source == source)?;
        let who = lots.iter().position(|&i| i == changed)?;
        let updated = Lot {
            amount,
            ..self.lots[changed]
        };
        values[who] = updated.calculate()?;
        Some(Outcome::Answer { lots, values })
    }
}
