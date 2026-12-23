//! Source-addressed event arguments. Grammatical evidence comes only
//! from the external training split.
use std::collections::BTreeMap;
#[derive(Default)]
pub(crate) struct Usage(BTreeMap<String, BTreeMap<Role, usize>>);
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum Role {
    Cardinal,
    Speaker,
    Listener,
    Referent,
    PossessiveFirst,
    PossessiveSecond,
    Progressive,
    Passive,
    Modal,
    PassiveVerb,
    Infinitive,
    Present,
}

impl Usage {
    pub(crate) fn observe(&mut self, f: &[&str], line: usize) {
        let has = |feat: &str| f[5].split('|').any(|x| x == feat);
        if has("Typo=Yes") || has("Polarity=Neg") {
            return;
        }
        let mut add = |role| {
            self.0
                .entry(f[1].to_lowercase())
                .or_default()
                .entry(role)
                .or_insert(line);
        };
        match (f[3], f[7]) {
            ("NUM", "nummod") if has("NumType=Card") => add(Role::Cardinal),
            ("PRON", "nsubj") if has("Case=Nom") => {
                if has("Person=1") && has("Number=Sing") {
                    add(Role::Speaker);
                }
                if has("Person=2") {
                    add(Role::Listener);
                }
                if has("Person=3") && has("Number=Sing") && has("Gender=Neut") {
                    add(Role::Referent);
                }
            }
            ("PRON", "nmod:poss") if has("Poss=Yes") => {
                if has("Person=1") && has("Number=Sing") {
                    add(Role::PossessiveFirst);
                }
                if has("Person=2") {
                    add(Role::PossessiveSecond);
                }
            }
            ("AUX", "aux")
                if f[2] == "be" && has("Tense=Pres") && has("Person=1") && has("Number=Sing") =>
            {
                add(Role::Progressive)
            }
            ("AUX", "aux:pass") if f[2] == "be" && has("VerbForm=Inf") => add(Role::Passive),
            ("AUX", "aux") if f[4] == "MD" && f[2] == "will" => add(Role::Modal),
            ("VERB", _) if has("Voice=Pass") && has("VerbForm=Part") => add(Role::PassiveVerb),
            ("VERB", _) if has("VerbForm=Inf") => add(Role::Infinitive),
            ("VERB", _) if has("Tense=Pres") && has("VerbForm=Fin") && !has("Person=3") => {
                add(Role::Present)
            }
            _ => {}
        }
    }
    fn line(&self, word: &str, role: Role) -> Option<usize> {
        self.0.get(word)?.get(&role).copied()
    }
}

use crate::{
    adjudication::{self, Binding, Branch, Hypothesis, Revision, Specialist},
    language::Resources,
    predicates::{ACTIVITY, ASSUME, DESIRE, DISTRIBUTIVE, Predicates, QUANTITY, Witness},
    relation_inputs::{Span, Token, tokenize, unsupported_literal},
    terms::{self, Rate, Terms, Witnesses},
};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ObjectArc {
    pub predicate: Witness,
    pub object: Span,
    pub logits: Option<[i16; 3]>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Quantity {
    pub subject: Span,
    pub amount: Span,
    pub value: u64,
    pub unit: Span,
    pub arc: ObjectArc,
    pub lines: Vec<usize>,
    pub assumption: Option<Witness>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Estimate {
    pub batch: Quantity,
    pub portion: Option<Quantity>,
    pub requirements: Terms,
    pub alternatives: Vec<ObjectArc>,
    pub requested: Option<Span>,
    pub selected: Option<Span>,
    pub evidence: Vec<(Span, usize)>,
    pub cardinals: Vec<(Span, u64, u32)>,
    pub request_verb: Option<Witness>,
    pub revisions: usize,
}

struct Clause<'a> {
    words: Vec<Token>,
    turns: &'a [&'a str],
    r: &'a Resources,
    lex: &'a Predicates,
    evidence: Vec<(Span, usize)>,
    cardinals: Vec<(Span, u64, u32)>,
    neural: bool,
}

fn extent(words: &[Token]) -> Option<Span> {
    Some(Span {
        end: words.last()?.span.end,
        ..words.first()?.span
    })
}

fn same(a: Span, b: Span, turns: &[&str]) -> bool {
    let Some((x, y)) = a.text(turns).zip(b.text(turns)) else {
        return false;
    };
    x.split_whitespace()
        .map(str::to_lowercase)
        .eq(y.split_whitespace().map(str::to_lowercase))
}

impl<'a> Clause<'a> {
    fn read(
        mut words: Vec<Token>,
        turns: &'a [&'a str],
        r: &'a Resources,
        lex: &'a Predicates,
        neural: bool,
    ) -> Option<Self> {
        if words.is_empty() || words.len() > 48 {
            return None;
        }
        let mut cardinals = vec![];
        let mut evidence = vec![];
        for t in &mut words {
            if !t.word && !t.digit {
                return None;
            }
            let Some((n, code)) = lex
                .numbers
                .lookup(&t.key)
                .or_else(|| lex.numbers.alias(&t.key))
            else {
                continue;
            };
            if let Some(line) = r.cues.arguments.line(&t.key, Role::Cardinal) {
                evidence.push((t.span, line));
                cardinals.push((t.span, n, code));
                t.digit = true;
                t.word = false;
                t.key = n.to_string();
            }
        }
        Some(Self {
            words,
            turns,
            r,
            lex,
            evidence,
            cardinals,
            neural,
        })
    }
    fn credit(&self, t: &Token, role: Role) -> Option<usize> {
        self.r.cues.arguments.line(&t.key, role)
    }
    fn arc(&self, predicate: Witness, object: Span) -> Option<ObjectArc> {
        let verb = self
            .words
            .iter()
            .position(|t| t.span.start == predicate.span.start)?;
        let head = self.words.iter().position(|t| t.span.end == object.end)?;
        let keys = self
            .words
            .iter()
            .map(|t| t.span.text(self.turns).unwrap().to_lowercase())
            .collect::<Vec<_>>();
        let logits = self.neural.then(|| {
            self.r.cues.arcs.scores(
                &keys.iter().map(String::as_str).collect::<Vec<_>>(),
                verb,
                head,
            )
        });
        Some(ObjectArc {
            predicate,
            object,
            logits,
        })
    }
    fn quantity(&self, assumed: bool) -> Option<Quantity> {
        if self
            .words
            .iter()
            .any(|t| self.r.usage(t).caution_line.is_some())
        {
            return None;
        }
        let n = self.words.iter().position(|t| t.digit)?;
        let (left, nominal) = self.words.split_at(n);
        let (amount, unit) = nominal.split_first()?;
        let mut support = Witnesses::default();
        let unit = terms::nominal(unit, self.r, self.lex, &mut support)?;
        let value = amount.key.parse::<u64>().ok().filter(|v| *v > 0)?;
        let (verb, subjects) = left.split_last()?;
        let (subject, lines, assumption, predicate) = if assumed {
            let [scope, subject] = subjects else {
                return None;
            };
            let modal = self.lex.sense(scope, &[ASSUME])?;
            let lines = vec![
                self.credit(scope, Role::Infinitive)?,
                self.credit(subject, Role::Listener)?,
                self.credit(verb, Role::Present)?,
            ];
            (
                subject,
                lines,
                Some(modal),
                self.lex.sense(verb, &[DESIRE])?,
            )
        } else {
            let (subject, aux) = subjects.split_first()?;
            let mut lines = vec![self.credit(subject, Role::Speaker)?];
            // A progressive can be new to the training vocabulary. Require
            // both a licensed auxiliary and an inflected OEWN activity.
            match aux {
                [] => lines.push(self.credit(verb, Role::Present)?),
                [a] if verb.key.ends_with("ing") => {
                    let prefix = Span {
                        start: subject.span.end,
                        ..a.span
                    }
                    .text(self.turns)?
                    .trim_start()
                    .replace('’', "'")
                    .to_lowercase();
                    lines.push(self.r.cues.arguments.line(&prefix, Role::Progressive)?);
                }
                _ => return None,
            }
            (subject, lines, None, self.lex.sense(verb, &[ACTIVITY])?)
        };
        let mut lines = lines;
        lines.extend(support.lines);
        Some(Quantity {
            subject: subject.span,
            amount: amount.span,
            value,
            unit,
            arc: self.arc(predicate, unit)?,
            lines,
            assumption,
        })
    }
    fn requirements(&self) -> Option<(Terms, Vec<ObjectArc>, Vec<(Span, usize)>)> {
        let at = self.words.iter().position(|w| w.digit)?;
        let (subject, predicate) = self.words[..at].split_first()?;
        let witness = self.lex.requirement(predicate)?;
        let subject_line = if let Some(line) = self.credit(subject, Role::Referent) {
            self.r.cues.singular_verbs.get(&predicate.first()?.key)?;
            line
        } else {
            self.credit(predicate.first()?, Role::Present)?;
            self.credit(subject, Role::Speaker)?
        };
        let tail = &self.words[at..];
        let text = extent(tail)?.text(self.turns)?;
        let terms = Terms::in_clause(tail, self.turns[subject.span.turn], text, self.r, self.lex)?;
        let [source, output] = terms.units?;

        let arcs = [source, output]
            .into_iter()
            .map(|s| self.arc(witness, s))
            .collect::<Option<Vec<_>>>()?;
        Some((terms, arcs, vec![(subject.span, subject_line)]))
    }
}

// Segment only complete clauses. Retain every address in the original
// turn. Only an attested contraction can contain an apostrophe.
fn clauses<'a>(
    turns: &'a [&'a str],
    turn: usize,
    r: &'a Resources,
    lex: &'a Predicates,
    neural: bool,
) -> Option<Vec<Clause<'a>>> {
    let raw = turns[turn].trim_end();
    let text = raw
        .strip_suffix('?')
        .or_else(|| raw.strip_suffix('.'))
        .unwrap_or(raw);
    if unsupported_literal(text) || text.contains(['?', '!']) {
        return None;
    }
    let mut result = vec![];
    let mut at = 0;
    for part in text.split('.') {
        if part.trim().is_empty()
            || result.len() >= 3
            || !part
                .chars()
                .all(|c| c.is_alphanumeric() || c.is_whitespace() || matches!(c, '\'' | '’'))
        {
            return None;
        }
        let mut words = tokenize(turn, part);
        for i in 0..words.len() {
            let start = if i == 0 { 0 } else { words[i - 1].span.end };
            let gap = part
                .chars()
                .skip(start)
                .take(words[i].span.start - start)
                .collect::<String>();
            if !gap.trim().is_empty()
                && (i != 1
                    || !matches!(gap.as_str(), "'" | "’")
                    || r.cues
                        .arguments
                        .line(&format!("'{}", words[i].key), Role::Progressive)
                        .is_none())
            {
                return None;
            }
        }
        if words.last()?.span.end != part.trim_end().chars().count() {
            return None;
        }
        for t in &mut words {
            t.span.start += at;
            t.span.end += at;
        }
        result.push(Clause::read(words, turns, r, lex, neural)?);
        at += part.chars().count() + 1;
    }
    Some(result)
}

impl Estimate {
    fn open(batch: &Clause<'_>, rate: &Clause<'_>) -> Option<Self> {
        let mut cardinals = batch.cardinals.clone();
        let mut initial = batch.evidence.clone();
        let batch = batch.quantity(false)?;
        let (requirements, alternatives, mut evidence) = rate.requirements()?;
        if !same(batch.unit, requirements.units?[0], rate.turns) {
            return None;
        }
        evidence.extend_from_slice(&rate.evidence);
        cardinals.extend_from_slice(&rate.cardinals);
        evidence.append(&mut initial);
        Some(Self {
            batch,
            portion: None,
            requirements,
            alternatives,
            requested: None,
            selected: None,
            evidence,
            cardinals,
            request_verb: None,
            revisions: 0,
        })
    }

    // A neural preference changes execution order only. An amount is
    // never a product just because its noun resembles a direct object.
    fn resolve(&mut self, requested: Span, turns: &[&str], budget: usize) -> Option<Span> {
        let mut links = Binding {
            alternatives: vec![],
        };
        let mut ordered = vec![];
        for a in &self.alternatives {
            let proposal = Hypothesis {
                reader: Specialist::Structure,
                lineage: 0,
                interpretation: a.object,
                citations: vec![a.predicate.span, a.object],
                confidence: None,
            };
            let mut priority = 0;
            if let Some(mut scores) = a.logits {
                scores.sort();
                priority = scores[1];
                if priority > 0 {
                    links.alternatives.push(Hypothesis {
                        reader: Specialist::Learned,
                        lineage: 1,
                        ..proposal.clone()
                    });
                }
            }
            links.alternatives.push(proposal);
            ordered.push((
                std::cmp::Reverse(priority),
                Branch {
                    inputs: vec![(0, a.object)],
                },
            ));
        }
        ordered.sort_by_key(|p| p.0);
        let plans = ordered.into_iter().map(|p| p.1).collect::<Vec<_>>();
        let [input, result] = self.requirements.units?;
        let supported =
            |s| s != input && same(s, requested, turns) && same(input, self.batch.unit, turns);
        let review = adjudication::decide(
            &[links],
            &plans,
            budget,
            |branch| {
                let s = branch.inputs[0].1;
                supported(s).then_some(s).ok_or(0)
            },
            |at, _| {
                supported(result).then(|| Revision {
                    at,
                    admissible: [result].into(),
                    evidence: vec![
                        requested,
                        self.batch.unit,
                        input,
                        self.requirements.determiner,
                    ],
                })
            },
        );
        self.revisions = review.requests;
        review.accepted
    }

    fn request(&mut self, q: &Clause<'_>, budget: usize) -> Option<String> {
        let turns = q.turns;
        let [source, output] = self.requirements.units?;
        let (degree, rest) = q.words.split_first()?;
        let (modifier, rest) = rest.split_first()?;
        q.lex.lexical(&modifier.key, QUANTITY)?;
        let mut proof = vec![
            (degree.span, *q.r.cues.degrees.get(&degree.key)?),
            (
                modifier.span,
                *q.r.cues.question_modifiers.get(&modifier.key)?,
            ),
        ];
        let width = output.text(turns)?.split_whitespace().count();
        let (words, tail) = rest.split_at_checked(width)?;
        let requested = extent(words)?;
        let object = self.resolve(requested, turns, budget)?;
        let (predicate, person, portion) = if let [aux, subject, v] = tail {
            proof.extend([
                (aux.span, *q.r.cues.first_aux.get(&aux.key)?),
                (subject.span, q.credit(subject, Role::Speaker)?),
                (v.span, q.credit(v, Role::Infinitive)?),
            ]);
            (v, subject, false)
        } else {
            // The beneficiary of the requirement is specified by a
            // possessive on the repeated input, not on the result.
            let case = tail.iter().position(|t| q.r.price(t).is_some())?;
            let (voice, reference) = tail.split_at(case);
            let (prep, nominal) = reference.split_first()?;
            let (owner, unit) = nominal.split_first()?;
            if !same(extent(unit)?, source, turns) {
                return None;
            }
            let (line, portion) = if let Some(l) = q.credit(owner, Role::PossessiveSecond) {
                (l, true)
            } else {
                (q.credit(owner, Role::PossessiveFirst)?, false)
            };
            let [modal, aux, v] = voice else {
                return None;
            };
            proof.extend([
                (modal.span, q.credit(modal, Role::Modal)?),
                (aux.span, q.credit(aux, Role::Passive)?),
                (v.span, q.credit(v, Role::PassiveVerb)?),
                (prep.span, q.r.price(prep)?),
                (owner.span, line),
            ]);
            (v, owner, portion)
        };
        let verb = q.lex.requirement(std::slice::from_ref(predicate))?;
        let selected = if portion {
            self.portion.as_ref()?
        } else {
            &self.batch
        };
        let value = |s: Span| {
            s.text(turns)?
                .parse::<u64>()
                .ok()
                .or_else(|| self.cardinals.iter().find(|(a, _, _)| *a == s).map(|p| p.1))
        };
        let (m, n, d) = (
            selected.value,
            value(self.requirements.output.amount)?,
            value(self.requirements.input.amount)?,
        );
        let application = Rate {
            units: [source, output],
            mentions: [&self.requirements.input, &self.requirements.output],
            factors: [m, n, d],
            boundary: self.requirements.case,
        }
        .check(
            budget,
            selected.amount,
            selected.unit,
            |s| same(s, selected.unit, turns),
            |s| s == object,
        )?;
        self.selected = Some(person.span);
        self.request_verb = Some(verb);
        self.requested = Some(requested);
        self.evidence.extend(proof);
        let scope = if portion {
            "For my hypothetical portion of"
        } else {
            "For the full quantity of"
        };
        let text = format!(
            "{scope} {m} {}, I get {} {}. I used {n} {} per {d} {} from turn {}.",
            selected.unit.text(turns)?,
            application.value,
            output.text(turns)?,
            output.text(turns)?,
            source.text(turns)?,
            source.turn + 1
        );
        self.requirements.application = Some(application);
        Some(text)
    }
}

// Keep a read-only conditional premise across unquantified questions.
// Unresolved amendments, numbers or new statements end its scope.
#[derive(Clone, Debug, Default)]
pub(crate) struct Context(Option<Estimate>);
impl Context {
    pub(crate) fn fingerprint(&self, state: &mut String) {
        if let Some(c) = &self.0 {
            state.push_str(&format!("{c:?}"));
        }
    }
    pub(crate) fn step(
        &mut self,
        turns: &[&str],
        r: &Resources,
        lex: &Predicates,
        neural: bool,
        budget: usize,
    ) -> Option<crate::session::Reply> {
        use crate::session::{Kind, Reply};
        let previous = self.0.take();
        let turn = turns.len().checked_sub(1)?;
        let raw = turns[turn].trim_end();
        let query = raw.ends_with('?');
        // A punctuation gap can defeat segmentation. It cannot by
        // itself revise a quantity. Check the original unprojected
        // turn before keeping an interrupted calculation.
        let unrelated_question = || {
            query
                && !raw.contains(['.', ';', '!', ':'])
                && tokenize(turn, raw).iter().all(|t| {
                    t.word
                        && lex.numbers.lookup(&t.key).is_none()
                        && lex.numbers.alias(&t.key).is_none()
                        && r.negative(t).is_none()
                        && !lex.possible_revision(t)
                        && lex
                            .sense(t, &[DESIRE, ACTIVITY, crate::predicates::REQUIRE])
                            .is_none()
                        && !r.usage(t).tags.is_some_and(|e| {
                            e.tags().contains_key(&crate::grammar::Upos::Sconj)
                                && r.usage(t).caution_line.is_some()
                        })
                })
        };
        let Some(mut parts) = clauses(turns, turn, r, lex, neural) else {
            if previous.is_some() && unrelated_question() {
                self.0 = previous;
            }
            return None;
        };
        let question = if query { Some(parts.pop()?) } else { None };
        let previous_scope = parts.is_empty();
        let context = if parts.is_empty() {
            previous?
        } else if parts.len() == 1 && previous.is_some() {
            let mut old = previous?;
            let candidate = &parts[0];
            let Some(portion) = candidate.quantity(true) else {
                // An elliptical hypothetical without an amount can neither
                // bind a portion nor erase the cited activity.
                if !query
                    && candidate
                        .words
                        .first()
                        .is_some_and(|w| lex.sense(w, &[ASSUME]).is_some())
                    && candidate
                        .words
                        .iter()
                        .all(|t| t.word && r.negative(t).is_none() && !lex.possible_revision(t))
                    && !candidate.words.iter().any(|w| lex.distributes(w).is_some())
                {
                    old.portion = None;
                    self.0 = Some(old);
                }
                return None;
            };
            if !same(old.batch.unit, portion.unit, turns) || portion.value > old.batch.value {
                return None;
            }
            old.portion = Some(portion);
            old.evidence.extend_from_slice(&candidate.evidence);
            old.cardinals.extend_from_slice(&candidate.cardinals);
            old
        } else {
            if parts.len() == 1 && turn > 0 && !turns[turn - 1].trim_end().ends_with('?') {
                let prior = clauses(turns, turn - 1, r, lex, neural)?;
                if prior.len() != 1 {
                    return None;
                }
                parts.insert(0, prior.into_iter().next()?);
            }
            let [first, second] = parts.as_slice() else {
                return None;
            };
            if let Some(c) = Estimate::open(first, second) {
                c
            } else if query
                && first.words.iter().any(|t| t.digit)
                && let Some((terms, _, _)) = second.requirements()
            {
                // The rate is supported, but the first quantity cannot fill
                // its input. Never pass these as independent factors.
                let unit = terms.units?[0].text(turns)?;
                let mut reply = Reply::new(
                    Kind::Clarify,
                    format!(
                        "I can see a rate, but I can't verify its input. How many {unit} should I use?"
                    ),
                );
                reply.terms = Some(terms);
                reply.numerals = second.cardinals.clone();
                return Some(reply);
            } else {
                return None;
            }
        };
        let mut reply = if let Some(q) = question {
            let mut result = context.clone();
            let Some(text) = result.request(&q, budget) else {
                if unrelated_question() {
                    self.0 = Some(context);
                } else if previous_scope
                    && !q.words.iter().any(|t| {
                        t.digit || lex.possible_revision(t) || lex.sense(t, &[ACTIVITY]).is_some()
                    })
                {
                    let mut remaining = context;
                    remaining.portion = None;
                    self.0 = Some(remaining);
                }
                return None;
            };
            let mut reply = Reply::new(Kind::Answer, text);
            reply.temporary = context.portion.as_ref().is_some_and(|p| {
                result
                    .requirements
                    .application
                    .as_ref()
                    .is_some_and(|a| a.amount == p.amount)
            });
            reply.estimate = Some(result);
            reply
        } else {
            let text = if let Some(p) = &context.portion {
                format!(
                    "I'll treat {} {} as my hypothetical portion. The full amount is still {} {}.",
                    p.value,
                    p.unit.text(turns)?,
                    context.batch.value,
                    context.batch.unit.text(turns)?
                )
            } else {
                "I can use that rate to estimate the required quantity.".to_owned()
            };
            let mut reply = Reply::new(Kind::Observe, text);
            reply.temporary = context.portion.is_some();
            reply.estimate = Some(context.clone());
            reply
        };
        reply.numerals = context.cardinals.clone();
        self.0 = Some(context);
        Some(reply)
    }
}

impl Estimate {
    pub(crate) fn json(&self, s: fn(Span) -> String) -> String {
        let opt = |v: Option<Span>| v.map(s).unwrap_or_else(|| "null".to_owned());
        let witness = |w: Witness| format!(r#"[{},"{:08}-v"]"#, s(w.span), w.synset);
        let arc = |a: &ObjectArc| {
            format!(
                r#"{{"predicate":{},"object":{},"scores_q12":{}}}"#,
                witness(a.predicate),
                s(a.object),
                a.logits.map_or_else(|| "null".into(), |x| format!("{x:?}"))
            )
        };
        let amount = |a: &Quantity| {
            format!(
                r#"{{"subject":{},"amount":{},"value":{},"unit":{},"arc":{},"lines":{:?},"assumption":{}}}"#,
                s(a.subject),
                s(a.amount),
                a.value,
                s(a.unit),
                arc(&a.arc),
                a.lines,
                a.assumption.map_or_else(|| "null".into(), witness)
            )
        };
        let objects = self
            .alternatives
            .iter()
            .map(arc)
            .collect::<Vec<_>>()
            .join(",");
        let evidence = self
            .evidence
            .iter()
            .map(|(span, n)| format!("[{},{n}]", s(*span)))
            .collect::<Vec<_>>()
            .join(",");
        format!(
            r#","estimate":{{"batch":{},"portion":{},"objects":[{}],"revisions":{},"requested":{},"owner":{},"request_verb":{},"ewt":[{}]{}}}"#,
            amount(&self.batch),
            self.portion.as_ref().map_or_else(|| "null".into(), amount),
            objects,
            self.revisions,
            opt(self.requested),
            opt(self.selected),
            self.request_verb.map_or_else(|| "null".into(), witness),
            evidence,
            self.requirements.json(s)
        )
    }
}

/// A distributed count is a competing reading of two amounts, even
/// when the shared noun is implicit. A possible reading can block a
/// product without licensing a denominator or a new session fact.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Unbound {
    pub amounts: [Span; 2],
    pub units: [Span; 2],
    pub anchor: Span,
    pub sense: &'static str,
    pub line: usize,
}
impl Unbound {
    pub(crate) fn propose(
        ts: &[Token],
        raw: &str,
        r: &Resources,
        lex: &Predicates,
    ) -> Option<Self> {
        if raw.trim_end().ends_with('?') || unsupported_literal(raw) {
            return None;
        }
        let mut numbers = ts.iter().enumerate().filter(|(_, w)| w.digit);
        let (i, left) = numbers.next()?;
        let (j, right) = numbers.next()?;
        if numbers.next().is_some() || j <= i + 2 {
            return None;
        }
        let at = (i + 2..j).find(|&k| r.cues.universal.contains_key(&ts[k].key))?;
        let marker = &ts[at];
        let sense = lex.lexical(&marker.key, DISTRIBUTIVE)?;
        let line = r.cues.universal[&marker.key];
        let unit = |words: &[Token]| terms::nominal(words, r, lex, &mut Witnesses::default());
        let units = [unit(&ts[i + 1..at])?, unit(&ts[j + 1..])?];
        Some(Self {
            amounts: [left.span, right.span],
            units,
            anchor: marker.span,
            sense,
            line,
        })
    }
    pub(crate) fn json(&self, s: fn(Span) -> String) -> String {
        format!(
            r#","unbound":{{"amounts":[{},{}],"units":[{},{}],"anchor":{},"sense":"{}","ewt_line":{}}}"#,
            s(self.amounts[0]),
            s(self.amounts[1]),
            s(self.units[0]),
            s(self.units[1]),
            s(self.anchor),
            self.sense,
            self.line
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[ignore = "pinned EWT and installed ordinary dictionary"]
    fn the_same_object_alternatives_require_review_even_if_the_score_prefers_one() {
        let root = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
        let pin = crate::grammar::EWT_TRAIN_PIN;
        let data = std::fs::read_to_string(root.join("../..").join(pin.source)).unwrap();
        let r = Resources::from_pinned_conllu(pin, &data).unwrap();
        let lex = Predicates::load(&root.join("target/release/ordinary-senses-v4.tsv")).unwrap();
        let turns = [
            "I am making 48 bags. It requires 3 buttons for every 6 bags. How many buttons do I need?",
        ];
        for neural in [false, true] {
            let mut c = Context::default();
            assert!(c.step(&turns, &r, &lex, neural, 0).is_none());
            let mut c = Context::default();
            let result = c.step(&turns, &r, &lex, neural, 2).unwrap();
            let e = result.estimate.unwrap();
            assert_eq!(e.alternatives.len(), 2);
            assert_eq!(e.revisions, 1);
            assert_eq!(e.requirements.application.unwrap().value, 24);
        }
    }
}
