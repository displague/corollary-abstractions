//! One bounded, user-text-only conversation. Reports are observations,
//! never authority to change external facts. All numbers are conditional.
pub use crate::arguments::{Estimate, ObjectArc, Quantity, Unbound};
pub use crate::attribution::Claim;
use crate::attribution::{self, Choice, Grounder};
pub use crate::competing::Competing;
pub use crate::distributed::{
    Antecedent, Attachment as EventAttachment, Contents, CountPair, CountedArguments, Distribution,
    GroupAction, GroupMember, GroupQuery, HeadCheck, HeadProposal, LocalClaims, Location,
    ObjectChoice, Observations, ObservedCount, PartialPlan, Question, RoleRecheck, Site,
};
pub use crate::joint::{Attachment, Policy};
pub use crate::predicates::{PairCheck, Predicates, Witness};
pub use crate::counting::Counting;
pub use crate::stories::Story;
pub use crate::rates::Rates;
pub use crate::skills::Proposal;
use crate::skills::{Heard, Skills};
use crate::talk::{self, Around, Talk};
use crate::standalone::asks_why;
use crate::tally::aside;
pub use crate::scaling::Scaling;
pub use crate::singular::Singular;
pub use crate::standalone::Standalone;
pub use crate::tally::Tally;
pub use crate::terms::{Application, Nominal, Terms, Witnesses};
use crate::{
    grammar::{Upos, fingerprint},
    language::{Resources, Transcript},
    relation_inputs::{self as input, Filter, Gap, Scene, Span, tokenize},
    v1::lessons::{Answer, Prepared, after_review},
};
use std::collections::BTreeSet;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    Answer,
    Clarify,
    Observe,
    Defer,
    Reset,
}

impl Kind {
    pub fn name(self) -> &'static str {
        match self {
            Self::Answer => "answer",
            Self::Clarify => "clarify",
            Self::Defer => "defer",
            Self::Observe => "observe",
            Self::Reset => "reset",
        }
    }
}

/// A repeated unit is supporting evidence only if its attachment to the
/// requested operation can be reconstructed. No alternative ownership
/// assignment is inferred. Record lexical evidence separately from roles.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct InputReference {
    pub case: Span,
    pub possessive: Span,
    pub unit: Span,
    pub lines: [usize; 2],
}

impl InputReference {
    fn ground(
        scene: &Scene,
        operation: Span,
        history: &Transcript<'_>,
        resources: &Resources,
    ) -> Option<Self> {
        let same = |t: &&input::Token| t.span.turn == operation.turn;
        let tail = history
            .tokens()
            .iter()
            .filter(same)
            .filter(|t| t.span.start >= operation.end)
            .collect::<Vec<_>>();
        let &[case, possessive, unit] = tail.as_slice() else {
            return None;
        };
        if unit.key != history.at(scene.unit)?.key
            || !crate::predicates::predominant(resources, case, &[Upos::Adp])
            || !crate::predicates::predominant(resources, possessive, &[Upos::Pron, Upos::Det])
        {
            return None;
        }
        // The named participant in this clause must be the only possible
        // source for the full-amount reading. Keep the original subject
        // when replaying an elliptical change of owner.
        let mut subjects = scene
            .owners
            .left
            .iter()
            .filter_map(|&s| history.at(s))
            .flat_map(|name| history.occurrences(&name.key))
            .filter(same);
        let subject = subjects.next()?;
        if subjects.next().is_some()
            || subject.span.end > operation.start
            || history
                .tokens()
                .iter()
                .filter(same)
                .any(|t| t.span.start >= subject.span.end && t.span.end <= operation.start)
        {
            return None;
        }
        Some(Self {
            case: case.span,
            possessive: possessive.span,
            unit: unit.span,
            lines: resources.nominal_evidence(case, possessive)?,
        })
    }
}

/// Each address refers to the original user stream, excluding assistant replies.
#[derive(Clone, PartialEq, Eq)]
pub struct Reading {
    pub scene: Scene,
    pub answer: Answer,
    pub plans: usize,
    pub requests: usize,
    pub exclusions: usize,
    pub predicates: Vec<Witness>,
    pub input_reference: Option<InputReference>,
    pub attachment: Option<Attachment>,
    /// The original paired frame supplies the measurement vocabulary.
    /// A later claim only replaces the requested person's binding.
    pub claim: Option<Claim>,
    choice: Option<Choice>,
}

// Preserve the historical pending-dispute checksum when the new
// optional evidence is absent. The checksum is never a decision input.
impl std::fmt::Debug for Reading {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let mut r = f.debug_struct("Reading");
        r.field("scene", &self.scene)
            .field("answer", &self.answer)
            .field("plans", &self.plans)
            .field("requests", &self.requests)
            .field("exclusions", &self.exclusions)
            .field("predicates", &self.predicates)
            .field("input_reference", &self.input_reference);
        if let Some(a) = &self.attachment {
            r.field("attachment", a);
        }
        r.field("claim", &self.claim)
            .field("choice", &self.choice)
            .finish()
    }
}

impl Reading {
    fn report(&self) -> usize {
        self.scene.owners.left[0].turn
    }
    fn selected(&self) -> &crate::lesson_reasoning::Assignment {
        &self.answer.both[self.answer.who]
    }

    fn check(
        scene: &Scene,
        text: &[&str],
        history: &Transcript<'_>,
        lexicon: &Predicates,
        resources: &Resources,
        claims: Option<&[Claim; 2]>,
    ) -> Option<Self> {
        let prepared = Prepared::new(scene, text)?;
        let review = crate::lesson_reasoning::answer_using(
            scene,
            text,
            prepared.proposals(),
            prepared.proposals().links.len(),
            &|s| history.quantity(s),
        );
        if after_review(None, &review).is_some() || !review.pending.is_empty() {
            return None;
        }
        let (mut predicates, attachment) =
            lexicon.inspect(history, resources, scene, review.accepted.as_ref()?)?;
        let operation = predicates.last()?.span;
        let input_reference = InputReference::ground(scene, operation, history, resources);
        // A new object or condition cannot vanish simply because the
        // earlier plan can be executed. Only a single adverb or unfilled
        // preposition may follow without a supported nominal attachment.
        let attached = claims.and_then(|cs| {
            Grounder {
                resources,
                lex: lexicon,
            }
            .attachment(history, operation, cs)
        });
        if let Some(w) = attached {
            if scene.target.turn == operation.turn
                && history.at(scene.target)?.key != history.at(claims?[0].owner)?.key
            {
                return None;
            }
            predicates.push(w);
        } else if input_reference.is_none() && attachment.is_none() {
            let mut rest = history
                .tokens()
                .iter()
                .filter(|t| t.span.turn == operation.turn && t.span.start >= operation.end);
            if let Some(token) = rest.next() {
                if rest.next().is_some()
                    || !crate::predicates::predominant(resources, token, &[Upos::Adp, Upos::Adv])
                {
                    return None;
                }
            }
        }
        for t in history
            .tokens()
            .iter()
            .filter(|t| t.span.turn == operation.turn && t.span.end <= operation.start)
        {
            let usage = resources.usage(t);
            if usage.caution_line.is_some()
                && !usage
                    .tags
                    .is_some_and(|x| x.tags().contains_key(&Upos::Aux))
            {
                return None;
            }
        }
        Some(Self {
            scene: scene.clone(),
            predicates,
            input_reference,
            attachment,
            claim: None,
            choice: None,
            answer: review.accepted?,
            plans: prepared.proposals().plans.len(),
            requests: review.requests,
            exclusions: review.excluded.len(),
        })
    }
    fn sources(&self) -> Vec<Span> {
        let s = &self.scene;
        let mut spans = vec![
            s.target,
            s.answer_unit,
            s.unit,
            s.divisor,
            s.output,
            s.source,
        ];
        if let Some(ref a) = self.attachment {
            if a.subject != s.target {
                spans.push(a.subject);
            }
            spans.push(a.input);
            // An amendment can identify a holding by its common head
            // alone, without repeating an owner or either modifier.
            if let Some((heads, _)) = a.nominal {
                spans.extend(heads);
            }
        }
        if let Some(reference) = self.input_reference {
            spans.push(reference.unit);
        }
        if let Some(c) = &self.claim {
            spans.extend([c.speaker_relation.span, c.custody.span]);
            spans.extend(c.head);
            spans.extend(c.speaker);
            if let Some((subject, prior, _, _)) = &c.prior {
                spans.extend([*subject, prior.case, prior.possessive, prior.unit]);
            }
            spans.extend(c.nominal.iter().map(|x| x.0));
            spans.extend(c.grammar.iter().map(|x| x.0));
            spans.extend(self.scene.owners.left);
            spans.extend(self.scene.owners.right);
        }
        for a in &self.answer.both {
            spans.extend([a.person, a.reference, a.mark, a.amount, a.measured_unit]);
            if let Some((alias, mark)) = a.lesson {
                spans.extend([alias, mark]);
            }
        }
        spans
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Reply {
    pub kind: Kind,
    pub text: String,
    pub readings: Vec<Reading>,
    pub state: u64,
    pub selected_by: Option<Span>,
    pub temporary: bool,
    pub cue_line: Option<usize>,
    /// Original spelling span, positive integer and OEWN satellite adjective.
    pub numerals: Vec<(Span, u64, u32)>,
    pub terms: Option<Terms>,
    pub distribution: Option<Singular>,
    pub placement: Option<Distribution>,
    /// Anchored alternatives only. No write authority.
    pub partial: Option<PartialPlan>,
    pub observations: Option<Observations>,
    pub tally: Option<crate::tally::Tally>,
    pub batches: Option<Box<[Distribution; 2]>>,
    pub competing_reports: Option<Competing>,
    pub estimate: Option<Estimate>,
    pub unbound: Option<Unbound>,
    pub expression: Option<Standalone>,
    pub scaling: Option<Scaling>,
    pub rates: Option<Rates>,
    pub counting: Option<Counting>,
    pub story: Option<Story>,
    /// The messages used, and those left out because they were not read.
    pub earlier: Option<(Vec<usize>, Vec<usize>)>,
    /// About the person or Corollary. It touches no report.
    pub personal: bool,
    /// A claim that was checked.
    pub proof: Option<crate::proofs::Proof>,
    /// How the last result was carried on.
    pub carried: Option<String>,
}

impl Reply {
    pub(crate) fn new(kind: Kind, text: impl Into<String>) -> Self {
        Self {
            kind,
            text: text.into(),
            readings: Vec::new(),
            state: 0,
            selected_by: None,
            temporary: false,
            cue_line: None,
            numerals: vec![],
            terms: None,
            distribution: None,
            placement: None,
            partial: None,
            observations: None,
            tally: None,
            batches: None,
            competing_reports: None,
            estimate: None,
            unbound: None,
            expression: None,
            scaling: None,
            rates: None,
            counting: None,
            story: None,
            earlier: None,
            personal: false,
            proof: None,
            carried: None,
        }
    }
    pub(crate) fn defer() -> Self {
        Self::new(
            Kind::Defer,
            "I couldn't establish a supported reading from this conversation.",
        )
    }

    /// Text consists of fixed rendering and source alphanumerics. Escape all
    /// string values at the boundary, even for a caller-modified public Reply.
    pub fn json(&self) -> String {
        format!(
            r#"{{"kind":"{}","text":{},"evidence":{}}}"#,
            self.kind.name(),
            self.quoted_text(),
            self.evidence_json()
        )
    }

    pub(crate) fn reasoning_json(&self) -> String {
        format!(
            r#"{{"kind":"{}","evidence":{}}}"#,
            self.kind.name(),
            self.evidence_json()
        )
    }

    pub(crate) fn quoted_text(&self) -> String {
        let s = &self.text;
        let mut out = String::from("\"");
        for c in s.chars() {
            match c {
                '"' | '\\' => {
                    out.push('\\');
                    out.push(c);
                }
                '\u{00}'..='\u{1f}' => out.push_str(&format!("\\u{:04x}", c as u32)),
                _ => out.push(c),
            }
        }
        out.push('"');
        out
    }

    fn evidence_json(&self) -> String {
        fn span(s: Span) -> String {
            format!("[{},{},{}]", s.turn, s.start, s.end)
        }
        let numerals = if self.numerals.is_empty() {
            String::new()
        } else {
            let members = self
                .numerals
                .iter()
                .map(|&(s, n, id)| format!(r#"[{},{n},"{id:08}-s"]"#, span(s)))
                .collect::<Vec<_>>()
                .join(",");
            format!(r#","numerals":[{members}]"#)
        };
        let mut branches = Vec::new();
        for r in &self.readings {
            let citations = r
                .sources()
                .into_iter()
                .map(span)
                .collect::<Vec<_>>()
                .join(",");
            let witnesses = r
                .predicates
                .iter()
                .map(|p| {
                    format!(
                        r#"[{},"{:08}-v",{}]"#,
                        span(p.span),
                        p.synset,
                        p.parent
                            .map_or("null".into(), |id| format!(r#""{id:08}-v""#))
                    )
                })
                .collect::<Vec<_>>()
                .join(",");
            let reference = r.input_reference.map_or_else(String::new, |x| format!(
                r#","input_reference":{{"case":{},"possessive":{},"unit":{},"ewt_lines":[{},{}]}}"#,
                span(x.case), span(x.possessive), span(x.unit), x.lines[0], x.lines[1]
            ));
            let joint = r.attachment.as_ref().map_or_else(String::new,|a|{
                let grammar=a.grammar.iter().map(|&(s,n)|format!("[{},{n}]",span(s))).collect::<Vec<_>>().join(",");
                let senses=a.lexical.iter().map(|&(s,k)|format!(r#"[{},"{k}"]"#,span(s))).collect::<Vec<_>>().join(",");
                let scores=a.scores.map_or_else(||"null".into(),|v|format!("{v:?}"));
                let nominal=a.nominal.map_or_else(||"null".into(),|(uses,id)|format!(r#"[[{}],"{id:08}-n"]"#,uses.map(span).join(",")));
                format!(r#","attachment":{{"requested":{},"input":{},"subject":{},"operation":{},"grammar":[{}],"lexical":[{}],"head_scores":{},"nominal":{}}}"#,
                    span(a.requested),span(a.input),span(a.subject),span(a.operation.span),grammar,senses,scores,nominal)
            });
            let claim = if let Some(c) = &r.claim {
                let mut noun = c.nominal.clone();
                let mut grammar = c.grammar.clone();
                if let Some((_, prior, _, _)) = &c.prior {
                    grammar.extend([
                        (prior.case, prior.lines[0]),
                        (prior.possessive, prior.lines[1]),
                    ]);
                }
                let mut checked = vec![];
                if let Some(choice) = &r.choice {
                    noun.extend_from_slice(&choice.nominal);
                    grammar.extend_from_slice(&choice.grammar);
                    checked.extend(
                        choice
                            .witnesses
                            .iter()
                            .map(|w| format!(r#"[{},"{:08}-v"]"#, span(w.span), w.synset)),
                    );
                }
                let senses = noun
                    .iter()
                    .map(|(s, code)| format!(r#"[{},"{}"]"#, span(*s), code))
                    .collect::<Vec<_>>()
                    .join(",");
                let lines = grammar
                    .iter()
                    .map(|(s, n)| format!("[{},{}]", span(*s), n))
                    .collect::<Vec<_>>()
                    .join(",");
                format!(
                    concat!(
                        r#","claim":{{"source":{}{},"owner":{},"object":{},"value":{},"#,
                        r#""lexical":[{}],"grammar":[{}],"endorsement":[{}]}}"#
                    ),
                    span(c.speaker_relation.span),
                    c.speaker
                        .map_or_else(String::new, |s| format!(r#","speaker":{}"#, span(s))),
                    span(c.owner),
                    span(c.object),
                    r.selected().value,
                    senses,
                    lines,
                    checked.join(",")
                )
            } else {
                String::new()
            };
            branches.push(format!(
                r#"{{"report":{},"who":{},"plans":{},"requests":{},"excluded":{},"spans":[{}],"oewn":[{}]{}{}{}}}"#,
                r.report(),
                r.answer.who,
                r.plans,
                r.requests,
                r.exclusions,
                citations,witnesses,reference,claim,joint
            ));
        }
        format!(
            concat!(
                r#"{{"engine":"rust/session/1","#,
                r#""conditional":{},"state":"{:016x}","writes":0,"temporary":{},"cue_line":{},"#,
                r#""selected_by":{},"readings":[{}]{}}}"#
            ),
            self.kind == Kind::Answer,
            self.state,
            self.temporary,
            self.cue_line.map_or("null".into(), |i| i.to_string()),
            self.selected_by.map_or("null".into(), span),
            branches.join(","),
            numerals
                + &self
                    .expression
                    .as_ref()
                    .map_or_else(String::new, |x| format!(
                        r#","expression":{}"#,
                        x.evidence_json()
                    ))
                + &self.scaling.as_ref().map_or_else(String::new, |x| format!(
                    r#","scaling":{}"#,
                    x.evidence_json()
                ))
                + &self.rates.as_ref().map_or_else(String::new, |x| format!(
                    r#","rates":{}"#,
                    x.evidence_json()
                ))
                + &self.counting.as_ref().map_or_else(String::new, |x| format!(
                    r#","counting":{}"#,
                    x.evidence_json()
                ))
                + &self.story.as_ref().map_or_else(String::new, |x| format!(
                    r#","story":{}"#,
                    x.evidence_json()
                ))
                + &self.earlier.as_ref().map_or_else(String::new, |(used, unread)| format!(
                    r#","earlier":{{"used":{used:?},"unread":{unread:?}}}"#
                ))
                + &self.proof.as_ref().map_or_else(String::new, |x| format!(r#","proof":{}"#, x.evidence_json()))
                + if self.personal { r#","personal":true"# } else { "" }
                + &self.carried.as_ref().map_or_else(String::new, |x| format!(
                    r#","carried":{}"#,
                    Reply::new(Kind::Answer, x.clone()).quoted_text()
                ))
                + &self
                    .observations
                    .as_ref()
                    .map_or_else(String::new, |o| o.json(span))
                + &self
                    .tally
                    .as_ref()
                    .map_or_else(String::new, |t| t.json(span))
                + &self
                    .partial
                    .as_ref()
                    .map_or_else(String::new, |p| p.json(span))
                + &self
                    .placement
                    .as_ref()
                    .map_or_else(String::new, |d| format!(r#","placement":{}"#, d.json(span)))
                + &self.batches.as_ref().map_or_else(String::new, |b| format!(
                    r#","batches":[{},{}]"#,
                    b[0].json(span),
                    b[1].json(span)
                ))
                + &self
                    .unbound
                    .as_ref()
                    .map_or_else(String::new, |s| s.json(span))
                + &self
                    .estimate
                    .as_ref()
                    .map_or_else(String::new, |s| s.json(span))
                + &self
                    .terms
                    .as_ref()
                    .map_or_else(String::new, |t| t.json(span))
                + &self
                    .distribution
                    .as_ref()
                    .map_or_else(String::new, |s| s.json(span))
                + &self
                    .competing_reports
                    .as_ref()
                    .map_or_else(String::new, |s| s.json(span))
        )
    }
}

enum Offer {
    Explicit(Terms),
    Singular(Singular),
}
impl Offer {
    fn anchors(&self) -> [Span; 2] {
        match self {
            Self::Explicit(t) => [t.input.amount, t.output.amount],
            Self::Singular(t) => [t.subject.amount, t.output.amount],
        }
    }
    fn units(&self) -> Option<[Span; 2]> {
        match self {
            Self::Explicit(t) => t.units,
            Self::Singular(t) => Some(t.units),
        }
    }
    fn attach(&self, reply: &mut Reply) {
        match self {
            Self::Explicit(t) => reply.terms = Some(t.clone()),
            Self::Singular(t) => reply.distribution = Some(t.clone()),
        }
    }
}
#[derive(Debug, Clone)]
struct Dispute {
    question: usize,
    readings: Vec<Reading>,
}

#[derive(Debug, Clone, Copy)]
struct Selection {
    offered: [usize; 2],
    keep: usize,
    citation: Span,
}

// Tokenization strips scope delimiters. Until nested speech can be
// attributed, do not project mentions across a possible quotation.
fn shorten(text: &str) -> String {
    let text = text.trim();
    if text.chars().count() <= 90 {
        return text.to_owned();
    }
    text.chars().take(87).collect::<String>().trim_end().to_owned() + "..."
}

fn quoted(raw: &str) -> bool {
    raw.contains([
        '"', '\'', '“', '”', '‘', '’', '«', '»', '„', '‹', '›', '「', '」', '『', '』', '＂', '＇',
        '`',
    ])
}

/// What one chat may hold.
pub const MAX_TURNS: usize = 400;
/// What one message may hold.
pub const MAX_CHARS: usize = 2000;

/// State is entirely reconstructed from original user turns. A selection only
/// constrains the reports it actually distinguished. No owner ledger is written.
pub struct Session<'a> {
    resources: &'a Resources,
    lexicon: &'a Predicates,
    turns: Vec<String>,
    reports: Vec<usize>,
    scenario: Option<(usize, usize)>,
    pending: Option<Dispute>,
    choice_paused: bool,
    waiting: Option<Offer>,
    events: crate::distributed::Events,
    observations: Option<Observations>,
    context: crate::arguments::Context,
    selections: Vec<Selection>,
    choices: Vec<Choice>,
    attachments: Vec<(Scene, InputReference)>,
    focus: Option<(Scene, Option<Span>)>,
    skills: Skills,
    letters: crate::letters::Letters,
    /// What the last reply took from the library.
    shelf: crate::shelf::Shelf,
    compare: bool,
    /// Names, tastes and small talk (ADRs 0250 and 0251).
    names: bool,
    /// What a formula or law says (ADRs 0251 and 0252).
    library: bool,
    /// Talk about anything else, and what was told (ADR 0252).
    talk: Talk,
    /// What came of each message.
    came: Vec<Came>,
    /// This session only looks at some of another one's messages.
    again: bool,
}

#[derive(Clone, Debug)]
struct Came {
    carried: bool,
    kind: Kind,
    /// The amounts a trained reader or a rate used for its answer.
    uses: Vec<String>,
    /// A calculation, a formula, or a question answered from the reports. It
    /// changes nothing that was reported.
    harmless: bool,
    /// Plain talk. It is no report, and it has no part in one.
    talk: bool,
}

impl<'a> Session<'a> {
    /// Answer from the library, whatever `COROLLARY_LIBRARY` says.
    pub fn with_library(self, library: bool) -> Self {
        Self { library, ..self }
    }

    /// Remember names and tastes, whatever `COROLLARY_NAMES` says.
    #[must_use]
    pub fn with_names(self, names: bool) -> Self {
        Self { names, ..self }
    }

    pub fn new(resources: &'a Resources, lexicon: &'a Predicates) -> Self {
        Self {
            resources,
            lexicon,
            turns: Vec::new(),
            reports: Vec::new(),
            scenario: None,
            pending: None,
            choice_paused: false,
            waiting: None,
            events: Default::default(),
            observations: None,
            context: Default::default(),
            selections: Vec::new(),
            choices: Vec::new(),
            attachments: Vec::new(),
            focus: None,
            skills: Default::default(),
            letters: Default::default(),
            shelf: Default::default(),
            compare: false,
            library: std::env::var("COROLLARY_LIBRARY").map_or(true, |x| x != "off"),
            talk: Talk::default(),
            names: std::env::var("COROLLARY_NAMES").map_or(true, |x| x != "off"),
            came: Vec::new(),
            again: false,
        }
    }

    /// Also ask the skills that would not be needed, so that `proposals` shows
    /// where they agree. Replies stay the same.
    pub fn comparing(self) -> Self {
        Self { compare: true, ..self }
    }

    /// What each skill offered for the last message.
    pub fn proposals(&self) -> &[Proposal] {
        &self.skills.heard
    }
    pub fn history(&self) -> &[String] {
        &self.turns
    }

    pub fn reply(&mut self, raw: &str) -> Result<Reply, &'static str> {
        // "If I have that many tomatoes" means the last result.
        let counted = self.skills.carry.last().filter(|_| self.names).and_then(|n| talk::that_many(raw, n));
        let raw = counted.as_deref().unwrap_or(raw);
        let tidied = (self.names && !self.again && (1..=MAX_CHARS).contains(&raw.chars().count())).then(|| talk::tidy(raw)).flatten();
        let raw = tidied.as_deref().unwrap_or(raw);
        let left = (self.names && !self.again).then(|| self.talk.left(raw)).flatten();
        let raw = left.as_deref().unwrap_or(raw);
        let raw = talk::addressed(raw, self.talk.role()).filter(|_| self.names && !self.again).unwrap_or(raw);
        let raw = talk::opened(raw).filter(|_| self.names && !self.again).unwrap_or(raw);
        let reply = self.read(raw)?;
        if reply.kind == Kind::Reset {
            return Ok(reply);
        }
        let reply = if reply.kind == Kind::Defer { self.looked_up(raw).or_else(|| self.without_unread(raw)).unwrap_or(reply) } else { reply };
        self.skills.carry.said(raw, &reply, reply.personal);
        let (mut reply, mut kind) = (reply.clone(), reply.kind);
        if let Some(half) = self.skills.personal.half() {
            if kind == Kind::Defer {
                // The part that was not read may still matter to a report.
                let text = format!("{half} I couldn't read the rest of that.");
                reply = Reply { state: reply.state, ..Reply::new(Kind::Observe, text) };
            } else if kind == Kind::Observe {
                reply.text = format!("{} {half}", reply.text);
            }
        }
        if reply.kind != kind {
            kind = Kind::Defer;
        }
        let mut apart = false;
        if self.names && !self.again {
            (reply, apart) = self.talked(raw, reply, kind);
        }
        self.shelf.said(&reply);
        let uses = [reply.story.as_ref().map(Story::uses), reply.rates.as_ref().map(Rates::uses)];
        self.came.push(Came {
            kind,
            carried: reply.carried.is_some(),
            talk: apart,
            uses: uses.into_iter().flatten().flatten().collect(),
            harmless: reply.expression.is_some()
                || reply.scaling.is_some()
                || reply.personal
                || reply.proof.is_some()
                || reply.carried.is_some()
                || reply.earlier.is_some()
                || reply.kind == Kind::Answer && (reply.tally.is_some() || reply.counting.is_some()),
        });
        Ok(reply)
    }

    /// Talk, where nothing else had an answer. It says whether the message can
    /// have changed any report.
    fn talked(&mut self, raw: &str, mut reply: Reply, kind: Kind) -> (Reply, bool) {
        let open = self.pending.is_none() && self.waiting.is_none();
        let noted = reply.kind == Kind::Observe;
        let mut apart = false;
        if !reply.personal && (reply.tally.is_some() || reply.counting.is_some() || reply.observations.is_some())
            && let Some(text) = self.talk.recalls(raw)
        {
            reply = Reply { kind: Kind::Observe, text, ..reply };
        }
        // "I'm Jess, I teach": the rest is kept here.
        const REST: &str = " I couldn't read the rest of that.";
        if let Some(first) = reply.text.strip_suffix(REST).map(str::to_owned) && self.talk.keeps(raw) {
            reply.text = if raw.contains(|c: char| c.is_ascii_digit()) { reply.text } else { first };
        }
        if reply.personal && noted {
            self.talk.keeps(raw);
        }
        if reply.personal {
            let around = Around { name: self.skills.personal.called(), likes: self.skills.personal.liked(), turns: &self.turns, noted, library: self.library };
            if let Some(text) = self.talk.instead(raw, &reply.text, &around) {
                reply.text = text;
            }
        }
        if (reply.kind == Kind::Defer || noted && kind != Kind::Defer && !reply.personal && talk::vague(&reply.text) && !talk::counts(raw) && self.skills.personal.half().is_none()) && (open || !noted) {
            let around = Around {
                name: self.skills.personal.called(),
                likes: self.skills.personal.liked(),
                turns: &self.turns,
                noted,
                library: self.library,
            };
            if let Some(said) = self.talk.hear(raw, &around) {
                apart = said.clear && !said.told && !talk::counts(raw);
                // Amounts belong to the readers that can count. Words about
                // them are no reading of them.
                let counts = talk::counts(raw) && !said.letters;
                let kind = match (said.lost || counts, said.source) {
                    (true, _) => reply.kind,
                    (_, true) => Kind::Answer,
                    _ => Kind::Observe,
                };
                if !(said.lost && noted) {
                    reply = Reply { kind, text: said.text, ..reply };
                }
            }
        } else if let Some(why) = self.talk.because().filter(|_| asks_why(&raw.trim().trim_end_matches(['?', '.', '!']).to_lowercase())) {
            reply.text = why.to_owned();
        }
        if reply.kind != Kind::Defer && !apart {
            self.talk.said(&reply.text);
        }
        let mut state = String::new();
        self.talk.state(&mut state);
        if !state.is_empty() {
            reply.state = fingerprint(format!("{}{state}", reply.state).as_bytes());
        }
        reply.text = self.talk.dress(&reply.text);
        (reply, apart)
    }

    /// A subject the library holds.
    fn looked_up(&self, raw: &str) -> Option<Reply> {
        if !self.library {
            return None;
        }
        let before = &self.turns[..self.turns.len().saturating_sub(1)];
        let amounts = before.iter().any(|t| t.chars().any(|c| c.is_ascii_digit()));
        let (sure, text) = crate::library::hear(raw, amounts)?;
        Some(Reply { carried: Some(text.clone()), ..Reply::new(if sure { Kind::Answer } else { Kind::Clarify }, text) })
    }

    /// Nothing answers this. Ask again without the messages that were not read
    /// as reports, and say which those are: they may have changed the answer
    /// (ADR 0247).
    fn without_unread(&self, raw: &str) -> Option<Reply> {
        // "What's 9 x 9?" reached the reader of reports first: leave it out too.
        self.without(raw, false).or_else(|| self.came.iter().any(|c| c.carried).then(|| self.without(raw, true))?)
    }

    fn without(&self, raw: &str, carried: bool) -> Option<Reply> {
        if self.again || self.came.is_empty() || self.lexicon.policy != Policy::Joint || !aside::asks(raw) {
            return None;
        }
        let (r, lex) = (self.resources, self.lexicon);
        let keep: Vec<bool> = self
            .came
            .iter()
            .zip(&self.turns)
            // A calculation stays, too: it ends an "if" and an open choice.
            .map(|(c, t)| {
                !(carried && c.carried) && (c.kind == Kind::Observe || c.harmless) || c.kind != Kind::Answer && aside::share(raw, t, r, lex)
            })
            .collect();
        let first = keep.iter().position(|&k| k)?;
        let kept: Vec<&str> = self.turns.iter().zip(&keep).filter(|(_, k)| **k).map(|(t, _)| t.as_str()).collect();
        let left: Vec<usize> = (first..keep.len()).filter(|&i| !keep[i]).collect();
        if left.is_empty() {
            return None;
        }
        let mut other = Self { again: true, names: self.names, library: self.library, ..Self::new(r, lex) };
        for t in &kept {
            other.reply(t).ok()?;
        }
        let found = other.reply(raw).ok().filter(|x| {
            x.kind == Kind::Answer && !x.temporary && x.selected_by.is_none()
        })?;
        let used: Vec<usize> = (0..keep.len()).filter(|&i| keep[i]).collect();
        // It counted only the messages it was given.
        let mut text = found.text;
        for (at, &turn) in used.iter().enumerate().rev() {
            text = text.replace(&format!("\" in turn {}.", at + 1), &format!("\" in turn {}.", turn + 1));
        }
        let unread: Vec<usize> = left
            .into_iter()
            .filter(|&i| {
                let c = &self.came[i];
                !c.carried && !c.talk && !(c.kind == Kind::Answer && aside::apart(&self.turns[i], &c.uses, &kept, r, lex))
            })
            .collect();
        let quoted: Vec<_> = unread.iter().rev().take(2).rev().map(|&i| format!("\"{}\"", shorten(&self.turns[i]))).collect();
        let mut reply = if unread.is_empty() {
            Reply::new(Kind::Answer, text)
        } else {
            let these = if quoted.len() == 1 { "this changes" } else { "these change" };
            Reply::new(Kind::Clarify, format!("{text} I couldn't tell whether {these} that: {}", quoted.join(" and ")))
        };
        reply.earlier = Some((used, unread));
        reply.state = fingerprint(format!("{:?}{:?}", self.turns, reply.earlier).as_bytes());
        Some(reply)
    }

    fn read(&mut self, raw: &str) -> Result<Reply, &'static str> {
        if raw.trim().is_empty() || raw.chars().count() > MAX_CHARS || raw.chars().any(char::is_control) {
            return Err("Please send one short message at a time.");
        }
        // Same reset commands as the historical ordinary session.
        let command = raw
            .trim()
            .trim_matches([' ', '.', '?', '!'])
            .to_lowercase()
            .split_whitespace()
            .collect::<Vec<_>>()
            .join(" ");
        if matches!(
            command.as_str(),
            "reset" | "clear" | "start over" | "forget everything"
        ) {
            *self = Self { compare: self.compare, names: self.names, library: self.library, ..Self::new(self.resources, self.lexicon) };
            return Ok(Reply::new(
                Kind::Reset,
                "I've cleared this chat, including your details and our examples.",
            ));
        }
        if self.turns.len() >= MAX_TURNS {
            return Err("This chat is as long as I can follow. Start a new one, or type reset.");
        }
        let turn = self.turns.len();
        let put = self.letters.hear(raw);
        let raw = if let crate::letters::Put::Message(t) = &put { t.as_str() } else { raw };
        self.turns.push(raw.to_owned());
        self.skills.heard.clear();
        if let crate::letters::Put::Said(text) = put {
            self.interrupt_for_calculation();
            return Ok(self.finish(Reply { personal: true, ..Reply::new(Kind::Answer, text) }));
        }
        let turns = self.turns.iter().map(String::as_str).collect::<Vec<_>>();
        let heard = Heard {
            turn,
            raw,
            command: &command,
            turns: &turns,
            resources: self.resources,
            lexicon: self.lexicon,
            all: self.compare,
        };
        // "The circle one", "has that been proved?" and "where did you get that?"
        if self.library && let Some(text) = self.shelf.hear(raw, self.talk.because()) {
            return Ok(self.finish(Reply { carried: Some(text.clone()), ..Reply::new(Kind::Answer, text) }));
        }
        // "Is 15 odd or even?" asks which. As a claim it is always true.
        if crate::maths::which(raw) && let Some(a) = crate::maths::hear(raw, None, self.lexicon) {
            self.skills.carry.set(a.value, &a.text);
            self.skills.after(&heard, Reply::defer(), false);
            self.interrupt_for_calculation();
            // "x is 5" and "plus 1" come after a result, not after a count. The
            // readers of lists have to hear that, too.
            self.observations = None;
            return Ok(self.finish(Reply { carried: Some(a.text.clone()), ..Reply::new(Kind::Answer, a.text) }));
        }
        // An explicit calculation is self-contained, and a hypothetical change
        // to a formula says nothing about the reports. Do not submit either to
        // the language readers as a new claim or an answer to a dispute.
        if let Some(reply) = self.skills.alone(&heard) {
            self.interrupt_for_calculation();
            return Ok(self.finish(reply));
        }
        if self.names && let Some((kind, text)) = self.skills.personal.hear(&heard) {
            self.interrupt_for_calculation();
            return Ok(self.finish(Reply { personal: true, ..Reply::new(kind, text) }));
        }
        if asks_why(&command) && let Some(steps) = self.skills.carry.why() {
            let (text, carried) = (steps.to_owned(), Some(steps.to_owned()));
            return Ok(self.finish(Reply { carried, ..Reply::new(Kind::Answer, text) }));
        }
        if let Some(a) = crate::maths::hear(raw, self.skills.carry.last(), self.lexicon) {
            self.skills.carry.set(a.value, &a.text);
            self.skills.after(&heard, Reply::defer(), false);
            self.interrupt_for_calculation();
            // "x is 5" and "plus 1" come after a result, not after a count. The
            // readers of lists have to hear that, too.
            self.observations = None;
            return Ok(self.finish(Reply { carried: Some(a.text.clone()), ..Reply::new(Kind::Answer, a.text) }));
        }
        if let Some(reply) = self.skills.resume(&heard) {
            return Ok(self.finish(reply));
        }
        let prior = self.focus.take();
        let mut reply = self.process(turn, raw);
        if reply.kind == Kind::Defer && raw.trim_end().ends_with('?') {
            if let Some((scene, selection)) = prior {
                if let Some(short) = self.follow_up(turn, scene, selection) {
                    reply = short
                }
            }
        }
        if reply.kind == Kind::Defer
            && let Some(reports) =
                Competing::propose(&tokenize(turn, raw), self.resources, self.lexicon)
        {
            reply = if reports.alternatives().is_empty() || !reports.rates() {
                Reply::new(
                    Kind::Observe,
                    "I'll treat those as separate reports. I can't combine their amounts safely.",
                )
            } else {
                Reply::new(
                    Kind::Clarify,
                    "Those reports may give different amounts. Please restate the complete rate you want me to use.",
                )
            };
            reply.competing_reports = Some(reports);
        }
        // Keeping a raw report is compatible with binding its arguments.
        // A generic acknowledgement must not erase a supported event or
        // interrupt a choice. Protect qualified and hypothetical reports.
        let retained = reply.kind == Kind::Observe
            && self.reports.last() == Some(&turn)
            && reply.cue_line.is_none();
        if (reply.kind == Kind::Defer || retained)
            && self.pending.is_none()
            && self.waiting.is_none()
            && self.scenario.is_none()
            && let Some(result) = self.events.step(
                &self.turns.iter().map(String::as_str).collect::<Vec<_>>(),
                self.resources,
                self.lexicon,
                2,
            )
        {
            reply = result;
        } else {
            self.events.interrupt();
        }
        // A direct count needs no rate. Suspend its use across an
        // unverified intervening change. Raw turns remain available.
        let counts = self.observations.take();
        if (reply.kind == Kind::Defer
            || (retained && reply.placement.is_none() && reply.kind == Kind::Observe))
            && self.pending.is_none()
            && self.waiting.is_none()
            && self.scenario.is_none()
            && (counts.is_some() || raw.chars().any(char::is_alphabetic))
            && let Some(result) = Observations::step(
                counts,
                &self.turns.iter().map(String::as_str).collect::<Vec<_>>(),
                self.resources,
                self.lexicon,
            )
        {
            self.observations = result.observations.clone();
            reply = result;
        }
        let turns = self.turns.iter().map(String::as_str).collect::<Vec<_>>();
        let heard = Heard {
            turn,
            raw,
            command: &command,
            turns: &turns,
            resources: self.resources,
            lexicon: self.lexicon,
            all: self.compare,
        };
        let free = self.pending.is_none() && self.waiting.is_none() && self.scenario.is_none();
        reply = self.skills.after(&heard, reply, free);
        if free
            && (reply.kind == Kind::Defer || reply.kind == Kind::Observe && self.skills.carry.meant(raw))
            && let Some((kind, text)) = self.skills.carry.hear(raw, self.lexicon)
        {
            reply = Reply { carried: Some(text.clone()), ..Reply::new(kind, text) };
            return Ok(self.finish(reply));
        }
        if reply.kind == Kind::Defer
            && let Some(fragment) =
                Unbound::propose(&tokenize(turn, raw), raw, self.resources, self.lexicon)
        {
            reply = Reply::new(
                Kind::Observe,
                "Those quantities may refer to different units. I'll leave them separate.",
            );
            reply.unbound = Some(fragment);
        }
        if reply.kind == Kind::Defer && crate::proofs::wants_proof(raw) {
            reply = Reply { personal: true, ..Reply::new(Kind::Clarify, crate::proofs::UNREAD) };
        }
        if reply.kind == Kind::Answer && !reply.temporary && !reply.readings.is_empty() {
            let r = &reply.readings[0];
            if let Some(reference) = r.input_reference {
                if r.scene.target.turn == turn
                    && reference.possessive.turn == turn
                    && r.claim.is_none()
                {
                    self.attachments.push((r.scene.clone(), reference));
                }
            }
            self.focus = Some((reply.readings[0].scene.clone(), reply.selected_by));
        }
        // Keep unresolved quantity and location evidence inspectable even
        // when the event could not be executed. No change to session state.
        if (reply.kind == Kind::Defer
            || reply.competing_reports.is_some()
            || reply.unbound.is_some())
            && reply.partial.is_none()
            && let Some(plan) = PartialPlan::at(turn, raw, self.resources, self.lexicon)
            && ((!plan.locations.is_empty()
                && (!plan.amounts.is_empty() || !plan.questions.is_empty()))
                || !plan.anchors.is_empty())
        {
            reply.partial = Some(plan);
        }
        Ok(self.finish(reply))
    }

    fn interrupt_for_calculation(&mut self) {
        // End one-turn scope and suspend abbreviated choices while keeping
        // checked relations, reported counts and unresolved source evidence.
        self.scenario = None;
        self.choice_paused = self.pending.is_some();
        self.events.interrupt();
        self.context.interrupt_calculation();
        match &self.waiting {
            Some(Offer::Explicit(rate)) if rate.application.is_some() => {}
            Some(Offer::Singular(rate)) if rate.application.is_some() => {}
            _ => self.waiting = None,
        }
        if let Some(counts) = &mut self.observations {
            *counts = Observations {
                links: std::mem::take(&mut counts.links)
                    .into_iter()
                    .filter(|l| l.proposals.accepted.is_some_and(|p| p.number.is_some()))
                    .collect(),
                counts: std::mem::take(&mut counts.counts),
                pairs: std::mem::take(&mut counts.pairs),
                preference: counts.preference,
                ..Observations::default()
            };
        }
    }

    fn finish(&self, mut reply: Reply) -> Reply {
        // Observable replay checksum only, never used to choose or accept a plan.
        let mut state = format!(
            "{:?}{:?}{:?}{:?}{:?}{:?}",
            self.turns, self.reports, self.scenario, self.pending, self.selections, self.focus
        );
        if self.choice_paused {
            state.push_str("choice paused");
        }
        if let Some(offer) = &self.waiting {
            state.push_str(&match offer {
                Offer::Explicit(t) => format!("{t:?}"),
                Offer::Singular(t) => format!("{t:?}"),
            });
        }
        self.skills.state(&mut state);
        self.shelf.state(&mut state);
        self.context.fingerprint(&mut state);
        self.events.fingerprint(&mut state);
        if let Some(counts) = &self.observations {
            state.push_str(&format!("{counts:?}"));
        }
        if let Some(tally) = &reply.tally {
            state.push_str(&format!("{tally:?}"));
        }
        if !self.choices.is_empty() {
            state.push_str(&format!("{:?}", self.choices))
        }
        if let Some(reading) = reply.readings.first() {
            let s = &reading.scene;
            let raw = self.turns.iter().map(String::as_str).collect::<Vec<_>>();
            for at in [s.divisor, s.output, s.amounts.right[0], s.amounts.right[1]] {
                if let Some((n, id)) = at.text(&raw).and_then(|w| self.lexicon.numbers.lookup(w)) {
                    reply.numerals.push((at, n, id));
                }
            }
        }
        reply.state = fingerprint(state.as_bytes());
        reply
    }

    fn process(&mut self, turn: usize, raw: &str) -> Reply {
        let tokens = self.lexicon.numbers.tokens(turn, raw);
        let question = raw.trim_end().ends_with('?');
        let mut previous = self.waiting.take();
        if self.scenario.is_none()
            && self.pending.is_none()
            && previous.is_none()
            && let Some(answer) = self.context.step(
                &self.turns.iter().map(String::as_str).collect::<Vec<_>>(),
                self.resources,
                self.lexicon,
                self.lexicon.policy != Policy::Structural,
                2,
            )
        {
            return answer;
        }
        if let Some(terms) = &mut previous {
            let turns = self.turns.iter().map(String::as_str).collect::<Vec<_>>();
            let answer = match terms {
                Offer::Explicit(t) => t.apply(&turns, self.lexicon, 2),
                Offer::Singular(t) => t.apply(&turns, self.resources, self.lexicon, 2),
            };
            if let Some(answer) = answer {
                let mut reply = Reply::new(Kind::Answer, answer);
                terms.attach(&mut reply);
                self.waiting = previous;
                return reply;
            }
            if Terms::quantity(&tokens, raw, self.resources, self.lexicon) {
                if matches!(terms,Offer::Singular(s) if s.request.is_none()&&s.application.is_none())
                {
                    self.waiting = previous;
                    return Reply::defer();
                }
                let source = terms.units().unwrap()[0].text(&turns).unwrap();
                let mut reply = Reply::new(
                    Kind::Clarify,
                    format!(
                        "I can't apply that amount exactly. What amount in {source} should I use?"
                    ),
                );
                match terms {
                    Offer::Explicit(t) => t.application = None,
                    Offer::Singular(t) => {
                        t.application = None;
                        t.plural_lines.clear();
                        t.follow = None;
                    }
                }
                terms.attach(&mut reply);
                self.waiting = previous;
                return reply;
            }
        }
        if let Some(dispute) = self.pending.take() {
            let paused = std::mem::take(&mut self.choice_paused);
            let scoped = dispute.readings[0].claim.is_some();
            let one_word = tokens.len() == 1 && tokens[0].word;
            if !question && ((paused && one_word) || ((scoped || tokens.len() == 1) && quoted(raw)))
            {
                self.pending = Some(dispute.clone());
                return self.ask(dispute.readings);
            }
            if scoped && !question {
                let text = self.turns.iter().map(String::as_str).collect::<Vec<_>>();
                let ground = Grounder {
                    resources: self.resources,
                    lex: self.lexicon,
                };
                if let Some(choice) = ground.select(
                    &tokens,
                    &dispute.readings,
                    &text,
                    turn == dispute.question + 1,
                ) {
                    let intended = dispute
                        .readings
                        .iter()
                        .find(|r| r.selected().reference == choice.keep);
                    self.choices.push(choice.clone());
                    let revised = self.decide(dispute.question, None);
                    if revised.kind == Kind::Answer
                        && revised.selected_by == Some(choice.citation)
                        && revised.readings.first().is_some_and(|r| {
                            Some(&r.answer) == intended.map(|x| &x.answer)
                                && r.claim.as_ref() == intended.and_then(|x| x.claim.as_ref())
                        })
                    {
                        if tokens.len() == 1 {
                            return revised;
                        }
                        let mut noted = Reply::new(
                            Kind::Observe,
                            "I'll use that report for this person's calculation.",
                        );
                        noted.selected_by = Some(choice.citation);
                        noted.readings = revised.readings;
                        return noted;
                    }
                    self.choices.pop();
                    self.pending = Some(dispute.clone());
                    return self.ask(dispute.readings);
                }
                if tokens.len() == 1 {
                    self.pending = Some(dispute.clone());
                    return self.ask(dispute.readings);
                }
            }
            if !question && one_word {
                let text = self.turns.iter().map(String::as_str).collect::<Vec<_>>();
                let offered = [dispute.readings[0].report(), dispute.readings[1].report()];
                let matches = dispute
                    .readings
                    .iter()
                    .filter(|r| {
                        r.selected()
                            .reference
                            .text(&text)
                            .is_some_and(|s| s.to_lowercase() == tokens[0].key)
                    })
                    .collect::<Vec<_>>();
                if matches.len() == 1 {
                    let choice = Selection {
                        offered,
                        keep: matches[0].report(),
                        citation: tokens[0].span,
                    };
                    self.selections.push(choice);
                    let revised = self.decide(dispute.question, None);
                    if revised.kind == Kind::Answer && revised.readings.first() == Some(matches[0])
                    {
                        return revised;
                    }
                    self.selections.pop();
                }
                self.pending = Some(dispute.clone());
                return self.ask(dispute.readings);
            }
            // Preserve an unrelated interruption of a pending dispute.
            let turns = self.turns.iter().map(String::as_str).collect::<Vec<_>>();
            let related = tokens.iter().any(|t| self.lexicon.possible_revision(t))
                || dispute
                    .readings
                    .iter()
                    .flat_map(Reading::sources)
                    .filter_map(|s| s.text(&turns))
                    .any(|raw| tokens.iter().any(|t| t.key == raw.to_lowercase()));
            if !related {
                self.pending = Some(dispute);
                self.choice_paused = paused;
                return Reply::defer();
            }
        }
        if question {
            let temporary = self.scenario.take();
            let reply = self.decide(turn, temporary);
            if reply.kind == Kind::Defer
                && temporary.is_none()
                && previous.is_none()
                && self.reports.is_empty()
                && let Some(proposal) =
                    Singular::requested(&tokens, raw, self.resources, self.lexicon)
            {
                let unit = proposal.units[0]
                    .text(&self.turns.iter().map(String::as_str).collect::<Vec<_>>())
                    .unwrap();
                let mut ask = Reply::new(
                    Kind::Clarify,
                    format!(
                        "How many do you have? Please include the unit so I can match it to “{unit}”."
                    ),
                );
                ask.distribution = Some(proposal.clone());
                self.waiting = Some(Offer::Singular(proposal));
                return ask;
            }
            if reply.kind == Kind::Defer
                && temporary.is_none()
                && let Some(terms) = Terms::propose(&tokens, raw, self.resources, self.lexicon)
            {
                // A question about an offer cannot authorize using the
                // offer. In particular, do not send it on as two factors.
                let mut unresolved = Reply::new(
                    Kind::Clarify,
                    "I can't verify that rate from the question. What terms should I use?",
                );
                unresolved.terms = Some(terms);
                return unresolved;
            }
            return reply;
        }

        let cue = tokens.iter().find_map(|t| {
            let usage = self.resources.usage(t);
            usage.caution_line.map(|line| {
                (
                    line,
                    usage
                        .tags
                        .is_some_and(|w| w.tags().contains_key(&Upos::Sconj)),
                )
            })
        });
        let paired = self
            .lexicon
            .starts_calculation(&tokens, raw, self.resources)
            && !input::unsupported_literal(raw);
        let context = self.reports.iter().any(|&i| {
            self.lexicon.starts_calculation(
                &self.lexicon.numbers.tokens(i, &self.turns[i]),
                &self.turns[i],
                self.resources,
            )
        });
        // Preserve an independently supported rate interpretation
        // before the legacy prompt can assume the amounts are factors.
        if !paired
            && !context
            && self.scenario.is_none()
            && let Some(mut terms) = Terms::propose(&tokens, raw, self.resources, self.lexicon)
                .map(Offer::Explicit)
                .or_else(|| {
                    Singular::propose(&tokens, raw, self.resources, self.lexicon)
                        .map(Offer::Singular)
                })
        {
            let text = if let Some(prior) = previous
                && !matches!((&prior,&terms),(Offer::Singular(a),Offer::Singular(b))
                if {let turns=self.turns.iter().map(String::as_str).collect::<Vec<_>>();
                    a.units[0].text(&turns).unwrap().to_lowercase()!=b.units[0].text(&turns).unwrap().to_lowercase()
                })
                && !self.turns[prior.anchors()[0].turn]
                    .trim()
                    .eq_ignore_ascii_case(raw.trim())
            {
                match &mut terms {
                    Offer::Explicit(t) => t.competing = Some(prior.anchors()),
                    Offer::Singular(t) => t.competing = Some(prior.anchors()),
                }
                "I can't choose between those rates. Please repeat just the rate you intend."
            } else if terms.units().is_some() {
                "What amount should I apply that rate to? Include the full unit."
            } else {
                "Those figures may describe a rate. Can you give me just the two amounts and their units as a rate?"
            };
            // A single-quantity observation alone does not ask for
            // arithmetic. Preserve its proposal without preempting
            // unrelated skills. A real request or dispute takes priority.
            let mut reply = if matches!(&terms,Offer::Singular(s) if s.competing.is_none()) {
                Reply::defer()
            } else {
                Reply::new(Kind::Clarify, text)
            };
            terms.attach(&mut reply);
            if terms.units().is_some()
                && match &terms {
                    Offer::Explicit(t) => t.competing.is_none(),
                    Offer::Singular(t) => t.competing.is_none(),
                }
            {
                self.waiting = Some(terms);
            }
            return reply;
        }
        let overlaps = self.reports.iter().any(|&i| {
            tokenize(i, &self.turns[i])
                .iter()
                .filter(|t| t.word)
                .any(|t| tokens.iter().any(|w| w.key == t.key))
        });
        let in_scope = paired
            || context
                && (overlaps
                    || tokens.iter().any(|t| self.lexicon.possible_revision(t))
                    || tokens.iter().filter(|t| t.titlecase).count() >= 2);
        if let Some((line, conditional)) = cue {
            if !in_scope {
                return Reply::defer();
            }
            // A subordinate clause *within* an attributed report is
            // insufficient to scope the whole observation as hypothetical.
            // Keep unresolved evidence in the history instead of losing
            // it when the first question is answered or clarified.
            let reported = tokens
                .iter()
                .take_while(|t| self.resources.usage(t).caution_line.is_none())
                .any(|t| self.lexicon.speech(t).is_some());
            let mut reply = if conditional && !reported {
                self.scenario = Some((turn, line));
                Reply::new(
                    Kind::Observe,
                    "I'll consider that possibility for the next question only.",
                )
            } else {
                // Never silently fall back to an earlier contradictory reading.
                self.reports.push(turn);
                Reply::new(
                    Kind::Observe,
                    "I'll keep that qualification with the report.",
                )
            };
            reply.cue_line = Some(line);
            return reply;
        }
        self.reports.push(turn);
        if in_scope {
            Reply::new(
                Kind::Observe,
                "I'll treat that as a premise for this calculation.",
            )
        } else {
            Reply::defer()
        }
    }

    fn ask(&self, readings: Vec<Reading>) -> Reply {
        let text = self.turns.iter().map(String::as_str).collect::<Vec<_>>();
        let first = readings[0].selected();
        let mut reply = Reply::new(
            Kind::Clarify,
            format!(
                "I have two assignments for {}. Which should I use, {} or {}?",
                first.person.text(&text).unwrap(),
                first.reference.text(&text).unwrap(),
                readings[1].selected().reference.text(&text).unwrap()
            ),
        );
        let reporter = |r: &Reading| r.claim.as_ref()?.speaker?.text(&text);
        if let (Some(left), Some(right)) = (reporter(&readings[0]), reporter(&readings[1])) {
            reply.text = format!(
                "{} says {} has {}. {} says {} has {}. Whose account should I use?",
                left,
                first.person.text(&text).unwrap(),
                first.reference.text(&text).unwrap(),
                right,
                first.person.text(&text).unwrap(),
                readings[1].selected().reference.text(&text).unwrap()
            );
        }
        reply.readings = readings;
        reply
    }

    // Prior input attachments are observations on explicitly named,
    // checked questions. Never transfer them through elliptical prompts.
    fn claims(&self, history: &Transcript<'_>, question: usize) -> Option<[Claim; 2]> {
        let ground = Grounder {
            resources: self.resources,
            lex: self.lexicon,
        };
        let mut claims = ground.proposals(history, question, &self.reports)?;
        let raw = self.turns.iter().map(String::as_str).collect::<Vec<_>>();
        let key = |s: Span| s.text(&raw).map(|x| x.to_lowercase());
        for c in &mut claims {
            let mut prior = self
                .attachments
                .iter()
                .filter(|(s, _)| s.target.turn < c.owner.turn && key(s.target) == key(c.owner));
            if let Some((s, r)) = prior.next_back() {
                let class = self.resources.agreement(&key(r.possessive)?);
                let ambiguous = self.attachments.iter().any(|(other, ref_)| {
                    other.target.turn < c.owner.turn
                        && (key(other.target) == key(c.owner))
                            != (key(ref_.possessive).and_then(|p| self.resources.agreement(&p))
                                == class)
                });
                c.prior = Some((
                    s.target,
                    *r,
                    key(r.case)?,
                    if ambiguous { None } else { class },
                ));
            }
        }
        Some(claims)
    }

    fn decide(&mut self, question: usize, temporary: Option<(usize, usize)>) -> Reply {
        let mut turns = vec![""; question + 1];
        for &i in &self.reports {
            if i < question {
                turns[i] = &self.turns[i];
            }
        }
        if let Some((i, _)) = temporary {
            turns[i] = &self.turns[i];
        }
        turns[question] = &self.turns[question];
        if input::unsupported_literal(turns[question])
            || turns[question].chars().any(char::is_numeric)
            || self
                .lexicon
                .numbers
                .mentions_number(&tokenize(question, turns[question]))
        {
            return Reply::defer();
        }
        let history = Transcript::using(&turns, |i, t| self.lexicon.numbers.tokens(i, t));
        if history.tokens().len() > 192 || turns.iter().any(|s| tokenize(0, s).len() > 40) {
            return Reply::defer();
        }
        let claims = self.claims(&history, question);
        if claims
            .iter()
            .flatten()
            .any(|claim| quoted(turns[claim.speaker_relation.span.turn]))
        {
            return Reply::new(
                Kind::Clarify,
                "I can't separate the quoted accounts. Please start over with the two reports in your own words.",
            );
        }
        let attributed = |i| {
            claims
                .as_ref()
                .is_some_and(|cs| cs.iter().any(|c| c.owner.turn == i))
        };
        // Extract the earlier complete frame separately. Every held-out
        // claim must subsequently join it or the entire reply is withheld.
        let mut frame = turns.clone();
        for (i, raw) in frame.iter_mut().enumerate() {
            if attributed(i) {
                *raw = ""
            }
        }
        let mut proposals = Vec::new();
        let extract = |source: &[&str], options: &mut Vec<Scene>| {
            input::filtered_using(
                source,
                Filter {
                    ignore: &|_| false,
                    owner_ok: &|_, _| true,
                    targeted: false,
                },
                options,
                |i, t| self.lexicon.numbers.tokens(i, t),
            )
        };
        let main = extract(&frame, &mut proposals);
        if proposals.is_empty() {
            if let Err(Gap::Missing(s)) = main {
                if let Some(word) = s.text(&turns) {
                    return Reply::new(Kind::Clarify, format!("What does “{word}” mean here?"));
                }
            }
            return Reply::defer();
        }
        // Re-evaluate each supported report independently, keeping the original
        // source coordinates even when material is withheld for this branch.
        let reports = proposals
            .iter()
            .map(|s| s.owners.left[0].turn)
            .collect::<BTreeSet<_>>();
        if reports.len() > 4 {
            return Reply::defer();
        }
        let mut readings = Vec::new();
        let mut selected_by = None;
        for &report in &reports {
            let mut branch = frame.clone();
            for &other in &reports {
                if other != report {
                    branch[other] = "";
                }
            }
            let Ok(candidate) = extract(&branch, &mut Vec::new()) else {
                return Reply::defer();
            };
            let scene = &candidate;
            if scene.owners.left[0].turn != report || !proposals.contains(scene) {
                return Reply::defer();
            }
            let Some(reading) = Reading::check(
                scene,
                &branch,
                &history,
                self.lexicon,
                self.resources,
                claims.as_ref(),
            ) else {
                return Reply::defer();
            };
            // A grammatical caution on a premise may signal negation or
            // modality. It cannot by itself create an affirmative assignment.
            let cited = reading
                .sources()
                .into_iter()
                .map(|s| s.turn)
                .collect::<BTreeSet<_>>();
            // Incomplete amendments can defeat an otherwise complete
            // proposal. Do not silently reuse the old source.
            let anchors = reading
                .sources()
                .iter()
                .filter_map(|&s| history.at(s))
                .chain(
                    claims
                        .iter()
                        .flatten()
                        .filter_map(|c| history.at(c.speaker?)),
                )
                .filter(|t| t.word)
                .map(|t| &t.key)
                .collect::<BTreeSet<_>>();
            if history.tokens().iter().any(|t| {
                if self.lexicon.revokes(t) {
                    return true;
                }
                if t.span.turn == question {
                    anchors.contains(&t.key)
                        && t.span != scene.target
                        && t.span != scene.answer_unit
                        && !reading.input_reference.is_some_and(|x| x.unit == t.span)
                        && !reading
                            .attachment
                            .as_ref()
                            .is_some_and(|a| a.input == t.span)
                } else {
                    !cited.contains(&t.span.turn)
                        && !reports.contains(&t.span.turn)
                        && !attributed(t.span.turn)
                        && (anchors.contains(&t.key) || self.lexicon.possible_revision(t))
                }
            }) {
                return Reply::new(
                    Kind::Clarify,
                    "I see another reference that could change the calculation. Which assignments and quantities should I use?",
                );
            }
            for token in history
                .tokens()
                .iter()
                .filter(|t| t.span.turn != question && cited.contains(&t.span.turn))
            {
                if let Some(line) = self.resources.usage(token).caution_line {
                    if temporary != Some((token.span.turn, line)) {
                        return Reply::defer();
                    }
                }
            }
            readings.push(reading);
        }
        if readings.is_empty() {
            return Reply::defer();
        }
        if readings.len() > 1 && !readings.iter().all(|r| compatible(&readings[0], r, &turns)) {
            return Reply::defer();
        }
        if let Some((report, _)) = temporary {
            readings.retain(|r| r.report() == report);
        } else {
            for choice in &self.selections {
                if choice
                    .offered
                    .iter()
                    .all(|&i| readings.iter().any(|r| r.report() == i))
                {
                    readings.retain(|r| {
                        !choice.offered.contains(&r.report()) || r.report() == choice.keep
                    });
                    selected_by = Some(choice.citation);
                }
            }
        }
        if let Some(claims) = claims {
            if reports.len() != 1
                || readings.len() != 1
                || temporary.is_some()
                || selected_by.is_some()
            {
                return Reply::defer();
            }
            let Some(alternatives) =
                attribution::alternatives(readings.pop().unwrap(), claims, &history)
            else {
                return Reply::defer();
            };
            readings = alternatives;
            selected_by = self.constrain(&mut readings);
        }
        if readings.len() == 2 {
            if same_reference(&readings[0], &readings[1], &turns) {
                readings.truncate(1);
            } else {
                self.pending = Some(Dispute {
                    question,
                    readings: readings.clone(),
                });
                return self.ask(readings);
            }
        }
        if readings.len() != 1 {
            return Reply::defer();
        }
        self.render(&turns, readings, selected_by, temporary)
    }

    fn constrain(&self, readings: &mut Vec<Reading>) -> Option<Span> {
        let [a, b] = readings.as_slice() else {
            return None;
        };
        let offered = [a.claim.as_ref()?.object, b.claim.as_ref()?.object];
        let choice = self
            .choices
            .iter()
            .find(|c| c.offered == offered && offered.contains(&c.keep))?;
        readings.retain(|r| r.selected().reference == choice.keep);
        let r = readings.first_mut()?;
        r.choice = Some(choice.clone());
        Some(choice.citation)
    }

    // Rebind only a single explicitly named owner. The omitted unit and
    // operation keep their old addresses. Never synthesize a new question.
    fn follow_up(&self, at: usize, mut scene: Scene, selection: Option<Span>) -> Option<Reply> {
        let turns = self.turns.iter().map(String::as_str).collect::<Vec<_>>();
        let names = scene
            .owners
            .left
            .map(|s| s.text(&turns).unwrap().to_lowercase());
        let tokens = tokenize(at, turns[at]);
        if tokens.len() > 5 || self.lexicon.numbers.mentions_number(&tokens) {
            return None;
        }
        // For an explicit repeated input, only coordinated or bare
        // substitution preserves its full-amount interpretation.
        let coordinated = tokens.len() <= 2
            && tokens.iter().enumerate().all(|(i, t)| {
                if i + 1 == tokens.len() {
                    names.contains(&t.key)
                } else {
                    self.resources.coordinated(t)
                }
            })
            && turns[at]
                .trim_end()
                .strip_suffix('?')?
                .chars()
                .all(|c| c.is_alphanumeric() || c.is_whitespace());
        let mut new_target = None;
        for t in tokens {
            if names.contains(&t.key) {
                if new_target.replace(t.span).is_some() {
                    return None;
                }
            } else {
                if !crate::predicates::predominant(
                    self.resources,
                    &t,
                    &[Upos::Cconj, Upos::Adp, Upos::Pron, Upos::Det, Upos::Adv],
                ) {
                    return None;
                }
            }
        }
        if new_target?.text(&turns)?.to_lowercase() == scene.target.text(&turns)?.to_lowercase() {
            return None;
        }
        scene.target = new_target?;
        let history = Transcript::using(&turns, |i, t| self.lexicon.numbers.tokens(i, t));
        let claims = self.claims(&history, at);
        let reading = Reading::check(
            &scene,
            &turns,
            &history,
            self.lexicon,
            self.resources,
            claims.as_ref(),
        )?;
        if reading.attachment.is_some() && !coordinated {
            return None;
        }
        if let Some(cs) = claims {
            let mut readings = attribution::alternatives(reading, cs, &history)?;
            let selected_by = self.constrain(&mut readings);
            if readings.len() != 1 {
                return None;
            }
            return Some(self.render(&turns, readings, selected_by, None));
        }
        Some(self.render(&turns, vec![reading], selection, None))
    }

    fn render(
        &self,
        turns: &[&str],
        readings: Vec<Reading>,
        selected_by: Option<Span>,
        temporary: Option<(usize, usize)>,
    ) -> Reply {
        let r = &readings[0];
        let a = r.selected();
        let word = |s: Span| s.text(turns).unwrap();
        let number = |s: Span| {
            self.lexicon
                .numbers
                .lookup(word(s))
                .map_or_else(|| word(s).to_owned(), |(n, _)| n.to_string())
        };
        let head = r
            .attachment
            .as_ref()
            .and_then(|e| e.nominal)
            .map(|(uses, _)| word(uses[0]));
        let object = head.map_or_else(
            || word(a.reference).to_owned(),
            |noun| format!("the {} {noun}", word(a.reference)),
        );
        let explanation = format!(
            "If {} has {} ({} {}), then {} × {} ÷ {} gives {} {}. I used turns {}.",
            word(a.person),
            object,
            word(a.amount),
            word(a.measured_unit),
            number(a.amount),
            number(r.scene.output),
            number(r.scene.divisor),
            a.value,
            word(r.scene.source),
            r.sources()
                .iter()
                .map(|s| s.turn + 1)
                .chain(selected_by.map(|s| s.turn + 1))
                .collect::<BTreeSet<_>>()
                .iter()
                .map(usize::to_string)
                .collect::<Vec<_>>()
                .join(", ")
        );
        let mut reply = Reply::new(Kind::Answer, explanation);
        if r.attachment.is_some() {
            reply
                .text
                .push_str(" That's for the full amount at the stated rate.");
        } else if r.input_reference.is_some() {
            reply.text.push_str(&format!(
                " I assumed {} uses all {} {}.",
                word(a.person),
                word(a.amount),
                word(a.measured_unit)
            ));
        }
        reply.readings = readings;
        reply.selected_by = selected_by;
        reply.temporary = temporary.is_some();
        reply.cue_line = temporary.map(|(_, line)| line);
        reply
    }
}

fn same_reference(a: &Reading, b: &Reading, text: &[&str]) -> bool {
    let name = |r: &Reading| r.selected().reference.text(text).unwrap().to_lowercase();
    name(a) == name(b)
}

fn compatible(a: &Reading, b: &Reading, text: &[&str]) -> bool {
    let identities = |r: &Reading| {
        r.answer
            .both
            .iter()
            .map(|p| p.person.text(text).unwrap().to_lowercase())
            .collect::<BTreeSet<_>>()
    };
    let labels = |r: &Reading| {
        r.answer
            .both
            .iter()
            .map(|p| p.reference.text(text).unwrap().to_lowercase())
            .collect::<BTreeSet<_>>()
    };
    a.scene.divisor == b.scene.divisor
        && a.scene.output == b.scene.output
        && a.scene.amounts == b.scene.amounts
        && a.scene.lesson == b.scene.lesson
        && identities(a) == identities(b)
        && labels(a) == labels(b)
}
