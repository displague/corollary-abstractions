//! One bounded, user-text-only conversation. Reports are observations,
//! never authority to change external facts. All numbers are conditional.
pub use crate::predicates::{Predicates, Witness};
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

/// Each address refers to the original user stream, excluding assistant replies.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Reading {
    pub scene: Scene,
    pub answer: Answer,
    pub plans: usize,
    pub requests: usize,
    pub exclusions: usize,
    pub predicates: Vec<Witness>,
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
    ) -> Option<Self> {
        let prepared = Prepared::new(scene, text)?;
        let review = prepared.answer(prepared.proposals().links.len());
        if after_review(None, &review).is_some() || !review.pending.is_empty() {
            return None;
        }
        Some(Self {
            scene: scene.clone(),
            predicates: lexicon.inspect(history, resources, scene, review.accepted.as_ref()?)?,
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
}

impl Reply {
    fn new(kind: Kind, text: impl Into<String>) -> Self {
        Self {
            kind,
            text: text.into(),
            readings: Vec::new(),
            state: 0,
            selected_by: None,
            temporary: false,
            cue_line: None,
        }
    }
    fn defer() -> Self {
        Self::new(
            Kind::Defer,
            "I couldn't establish a supported reading from this conversation.",
        )
    }

    /// Text consists of fixed rendering and source alphanumerics. Escape all
    /// string values at the boundary, even for a caller-modified public Reply.
    pub fn json(&self) -> String {
        fn quote(s: &str) -> String {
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
        fn span(s: Span) -> String {
            format!("[{},{},{}]", s.turn, s.start, s.end)
        }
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
            branches.push(format!(
                r#"{{"report":{},"who":{},"plans":{},"requests":{},"excluded":{},"spans":[{}],"oewn":[{}]}}"#,
                r.report(),
                r.answer.who,
                r.plans,
                r.requests,
                r.exclusions,
                citations,witnesses
            ));
        }
        format!(
            concat!(
                r#"{{"kind":"{}","text":{},"evidence":{{"engine":"rust/session/1","#,
                r#""conditional":{},"state":"{:016x}","writes":0,"temporary":{},"cue_line":{},"#,
                r#""selected_by":{},"readings":[{}]}}}}"#
            ),
            format!("{:?}", self.kind).to_lowercase(),
            quote(&self.text),
            self.kind == Kind::Answer,
            self.state,
            self.temporary,
            self.cue_line.map_or("null".into(), |i| i.to_string()),
            self.selected_by.map_or("null".into(), span),
            branches.join(",")
        )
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

/// State is entirely reconstructed from original user turns. A selection only
/// constrains the reports it actually distinguished. No owner ledger is written.
pub struct Session<'a> {
    resources: &'a Resources,
    lexicon: &'a Predicates,
    turns: Vec<String>,
    reports: Vec<usize>,
    scenario: Option<(usize, usize)>,
    pending: Option<Dispute>,
    selections: Vec<Selection>,
    focus: Option<(Scene, Option<Span>)>,
}

impl<'a> Session<'a> {
    pub fn new(resources: &'a Resources, lexicon: &'a Predicates) -> Self {
        Self {
            resources,
            lexicon,
            turns: Vec::new(),
            reports: Vec::new(),
            scenario: None,
            pending: None,
            selections: Vec::new(),
            focus: None,
        }
    }
    pub fn history(&self) -> &[String] {
        &self.turns
    }

    pub fn reply(&mut self, raw: &str) -> Result<Reply, &'static str> {
        if raw.trim().is_empty() || raw.chars().count() > 600 || raw.chars().any(char::is_control) {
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
            *self = Self::new(self.resources, self.lexicon);
            return Ok(Reply::new(
                Kind::Reset,
                "I've cleared this chat, including your details and our examples.",
            ));
        }
        if self.turns.len() >= 12 {
            return Err("The conversation limit is 12 turns. Use reset to start again.");
        }
        let turn = self.turns.len();
        self.turns.push(raw.to_owned());
        let prior = self.focus.take();
        let mut reply = self.process(turn, raw);
        if reply.kind == Kind::Defer && raw.trim_end().ends_with('?') {
            if let Some((scene, selection)) = prior {
                if let Some(short) = self.follow_up(turn, scene, selection) {
                    reply = short
                }
            }
        }
        if reply.kind == Kind::Answer && !reply.temporary {
            self.focus = Some((reply.readings[0].scene.clone(), reply.selected_by));
        }
        // Observable replay checksum only, never used to choose or accept a plan.
        let state = format!(
            "{:?}{:?}{:?}{:?}{:?}{:?}",
            self.turns, self.reports, self.scenario, self.pending, self.selections, self.focus
        );
        reply.state = fingerprint(state.as_bytes());
        Ok(reply)
    }

    fn process(&mut self, turn: usize, raw: &str) -> Reply {
        let tokens = tokenize(turn, raw);
        let question = raw.trim_end().ends_with('?');
        if let Some(dispute) = self.pending.take() {
            if !question && tokens.len() == 1 && tokens[0].word {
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
                return Reply::defer();
            }
        }
        if question {
            let temporary = self.scenario.take();
            return self.decide(turn, temporary);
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
        let paired = self.lexicon.starts_calculation(&tokens, self.resources)
            && !input::unsupported_literal(raw);
        let context = self.reports.iter().any(|&i| {
            self.lexicon
                .starts_calculation(&tokenize(i, &self.turns[i]), self.resources)
        });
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
            let mut reply = if conditional {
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
        reply.readings = readings;
        reply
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
        {
            return Reply::defer();
        }
        let history = Transcript::new(&turns);
        if history.tokens().len() > 192 || turns.iter().any(|s| tokenize(0, s).len() > 40) {
            return Reply::defer();
        }
        let mut proposals = Vec::new();
        let main = input::filtered(
            &turns,
            Filter {
                ignore: &|_| false,
                owner_ok: &|_, _| true,
                targeted: false,
            },
            &mut proposals,
        );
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
            let mut branch = turns.clone();
            for &other in &reports {
                if other != report {
                    branch[other] = "";
                }
            }
            let Ok(prepared) = Prepared::parse(&branch) else {
                return Reply::defer();
            };
            let scene = prepared.scene();
            if scene.owners.left[0].turn != report || !proposals.contains(scene) {
                return Reply::defer();
            }
            let Some(reading) =
                Reading::check(scene, &branch, &history, self.lexicon, self.resources)
            else {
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
                } else {
                    !cited.contains(&t.span.turn)
                        && !reports.contains(&t.span.turn)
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
        Self::render(&turns, readings, selected_by, temporary)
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
        if tokens.len() > 5 {
            return None;
        }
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
        let reading = Reading::check(
            &scene,
            &turns,
            &Transcript::new(&turns),
            self.lexicon,
            self.resources,
        )?;
        Some(Self::render(&turns, vec![reading], selection, None))
    }

    fn render(
        turns: &[&str],
        readings: Vec<Reading>,
        selected_by: Option<Span>,
        temporary: Option<(usize, usize)>,
    ) -> Reply {
        let r = &readings[0];
        let a = r.selected();
        let word = |s: Span| s.text(turns).unwrap();
        let explanation = format!(
            "If {} has {} ({} {}), then {} × {} ÷ {} gives {} {}. I used turns {}.",
            word(a.person),
            word(a.reference),
            word(a.amount),
            word(a.measured_unit),
            word(a.amount),
            word(r.scene.output),
            word(r.scene.divisor),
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
