//! Source-addressed event arguments. Grammatical evidence comes only
//! from the external training split.
use std::collections::BTreeMap;
#[derive(Default)]
pub(crate) struct Usage(
    BTreeMap<String, BTreeMap<Role, usize>>,
    // A verb can have several roots. Keep the attested inflections and
    // their first source addresses rather than folding known ambiguity.
    BTreeMap<String, BTreeMap<(String, bool), usize>>,
);
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub(crate) enum Role {
    Cardinal,
    Speaker,
    Group,
    Listener,
    Referent,
    PossessiveFirst,
    PossessiveSecond,
    Progressive,
    Passive,
    Modal,
    PassiveVerb,
    PerfectAux,
    Participle,
    PassivePlural,
    CopularPlural,
    Demonstrative,
    Copula,
    PastAux,
    PresentAux,
    Infinitive,
    InfinitiveMarker,
    Present,
}

impl Usage {
    pub(crate) fn observe(&mut self, f: &[&str], line: usize) {
        let has = |feat: &str| f[5].split('|').any(|x| x == feat);
        if has("Typo=Yes") || has("Polarity=Neg") {
            return;
        }
        if f[3] == "VERB" && matches!(f[4], "VBD" | "VBN" | "VBP" | "VBZ") {
            self.1
                .entry(f[1].to_lowercase())
                .or_default()
                .entry((f[2].to_lowercase(), matches!(f[4], "VBD" | "VBN")))
                .or_insert(line);
        }
        let mut add = |role| {
            self.0
                .entry(f[1].to_lowercase())
                .or_default()
                .entry(role)
                .or_insert(line);
        };
        if f[3] == "AUX" && f[7] == "aux" && f[2] == "do" && has("VerbForm=Fin") {
            if has("Tense=Past") {
                add(Role::PastAux)
            }
            if has("Tense=Pres") {
                add(Role::PresentAux)
            }
        }
        if f[3] == "VERB" && f[4] == "VBN" && has("VerbForm=Part") {
            add(Role::Participle);
        }
        if f[3] == "AUX"
            && f[2] == "be"
            && has("VerbForm=Fin")
            && has("Tense=Past")
            && has("Number=Plur")
            && f[7] == "aux:pass"
        {
            add(Role::PassivePlural);
        }
        if f[3] == "AUX" && has("VerbForm=Fin") && has("Tense=Pres") {
            if f[7] == "aux" && f[2] == "have" && f[4] == "VBP" {
                add(Role::PerfectAux);
            }
            if f[2] == "be" && has("Number=Plur") {
                if f[7] == "aux:pass" {
                    add(Role::PassivePlural);
                }
                if f[7] == "cop" {
                    add(Role::CopularPlural);
                }
            }
        }
        match (f[3], f[7]) {
            ("PART", "mark") if f[4] == "TO" => add(Role::InfinitiveMarker),
            ("NUM", "nummod") if has("NumType=Card") => add(Role::Cardinal),
            ("PRON", "nsubj") if has("PronType=Dem") => add(Role::Demonstrative),
            ("AUX", "cop") if has("VerbForm=Fin") => add(Role::Copula),
            ("PRON", "nsubj") if has("Case=Nom") => {
                if has("Person=1") && has("Number=Sing") {
                    add(Role::Speaker);
                }
                if has("Person=1") && has("Number=Plur") {
                    add(Role::Group);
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
    pub(crate) fn verb(&self, form: &str, root: &str, past: bool) -> Option<usize> {
        self.1.get(form)?.get(&(root.to_owned(), past)).copied()
    }
    pub(crate) fn line(&self, word: &str, role: Role) -> Option<usize> {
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
    pub purpose: Option<Witness>,
    pub modifier: Option<(Span, u32)>,
    pub revisions: usize,
}

/// Keep the activity object separate from a later unit mention,
/// even when they have the same spelling.
#[derive(Clone, Debug)]
struct Activity {
    subject: Span,
    modifier: Option<(Span, u32)>,
    arc: ObjectArc,
    lines: Vec<usize>,
    assumption: Option<Witness>,
}

#[derive(Clone, Debug)]
struct Count {
    amount: Span,
    value: u64,
    unit: Span,
}

impl Activity {
    fn bind(self, count: Count) -> Quantity {
        Quantity {
            subject: self.subject,
            amount: count.amount,
            value: count.value,
            unit: count.unit,
            arc: self.arc,
            lines: self.lines,
            assumption: self.assumption,
        }
    }
}

#[derive(Clone, Debug)]
struct Request {
    requested: Span,
    person: Span,
    portion: bool,
    verb: Witness,
    proof: Vec<(Span, usize)>,
    input: Option<Count>,
    purpose: Option<Witness>,
}

#[derive(Clone, Debug)]
struct Frame {
    activity: Activity,
    requirements: Terms,
    alternatives: Vec<ObjectArc>,
    evidence: Vec<(Span, usize)>,
    cardinals: Vec<(Span, u64, u32)>,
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
    fn count(&self, words: &[Token], expected: Span) -> Option<Count> {
        let (amount, unit) = words.split_first()?;
        let unit = extent(unit)?;
        if !amount.digit
            || !same(unit, expected, self.turns)
            || words.iter().any(|t| self.r.usage(t).caution_line.is_some())
        {
            return None;
        }
        Some(Count {
            amount: amount.span,
            value: amount.key.parse::<u64>().ok().filter(|v| *v > 0)?,
            unit,
        })
    }

    fn activity(&self, assumed: bool, source: Option<Span>) -> Option<(Activity, Option<Count>)> {
        if self
            .words
            .iter()
            .any(|t| self.r.usage(t).caution_line.is_some())
        {
            return None;
        }
        let number = self.words.iter().position(|t| t.digit);
        // Anchor an unquantified object at the repeated denominator.
        // Do not pick a plausible verb while skipping intervening words.
        let offset = match number {
            Some(i) => i,
            None => {
                let width = source?.text(self.turns)?.split_whitespace().count();
                self.words.len().checked_sub(width)?
            }
        };
        let (left, nominal) = self.words.split_at(offset);
        let mut support = Witnesses::default();
        let unit = terms::nominal(
            &nominal[usize::from(number.is_some())..],
            self.r,
            self.lex,
            &mut support,
        )?;
        if source.is_some_and(|s| !same(unit, s, self.turns)) {
            return None;
        }
        let count = if number.is_some() {
            Some(self.count(nominal, unit)?)
        } else {
            None
        };
        // A shortened head is only a proposal here. Require a noun
        // sense for the extra modifier. The question must independently
        // supply both the same predicate and an exact counted head.
        let (left, object, qualifier) = if number.is_none()
            && nominal.len() == 1
            && self.lex.sense(left.last()?, &[ACTIVITY]).is_none()
        {
            let (modifier, before) = left.split_last()?;
            let sense = self.lex.noun(&modifier.key)?;
            if self.r.usage(modifier).tags.is_some_and(|tags| {
                tags.tags().keys().any(|tag| {
                    !matches!(
                        tag,
                        crate::grammar::Upos::Noun
                            | crate::grammar::Upos::Adj
                            | crate::grammar::Upos::Verb
                    )
                })
            }) {
                return None;
            }
            (
                before,
                Span {
                    start: modifier.span.start,
                    ..unit
                },
                Some((modifier.span, sense)),
            )
        } else {
            (left, unit, None)
        };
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
        Some((
            Activity {
                subject: subject.span,
                arc: self.arc(predicate, object)?,
                modifier: qualifier,
                lines,
                assumption,
            },
            count,
        ))
    }
    fn request(&self, terms: &Terms, activity: Witness) -> Option<Request> {
        let q = self;
        let [source, output] = terms.units?;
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
        let width = output.text(q.turns)?.split_whitespace().count();
        let (words, tail) = rest.split_at_checked(width)?;
        let requested = extent(words)?;
        if !same(requested, output, q.turns) {
            return None;
        }
        let mut input = None;
        let mut purpose = None;
        let (voice, complement) = tail.split_at_checked(3)?;
        let [aux, subject, v] = voice else {
            return None;
        };
        let (person, portion) = if let Some(subject_line) = q.credit(subject, Role::Speaker) {
            let auxiliary =
                q.r.cues
                    .first_aux
                    .get(&aux.key)
                    .copied()
                    .or_else(|| q.credit(aux, Role::Modal))?;
            proof.extend([
                (aux.span, auxiliary),
                (subject.span, subject_line),
                (v.span, q.credit(v, Role::Infinitive)?),
            ]);
            // A case relates the amount to the request. An infinitival
            // complement must also identify the original activity.
            if let Some((marker, object)) = complement.split_first() {
                let counted = if let Some(line) = q.r.price(marker) {
                    proof.push((marker.span, line));
                    let (owner, rest) = object.split_first()?;
                    if owner.digit {
                        object
                    } else {
                        proof.push((owner.span, q.credit(owner, Role::PossessiveFirst)?));
                        rest
                    }
                } else {
                    let (event, object) = object.split_first()?;
                    let predicate = q.lex.sense(event, &[ACTIVITY])?;
                    if predicate.synset != activity.synset {
                        return None;
                    }
                    purpose = Some(predicate);
                    proof.extend([
                        (marker.span, q.credit(marker, Role::InfinitiveMarker)?),
                        (event.span, q.credit(event, Role::Infinitive)?),
                    ]);
                    object
                };
                input = Some(q.count(counted, source)?);
            }
            (subject, false)
        } else {
            let (prep, nominal) = complement.split_first()?;
            let (owner, unit) = nominal.split_first()?;
            if !same(extent(unit)?, source, q.turns) {
                return None;
            }
            let (line, portion) = if let Some(l) = q.credit(owner, Role::PossessiveSecond) {
                (l, true)
            } else {
                (q.credit(owner, Role::PossessiveFirst)?, false)
            };
            proof.extend([
                (aux.span, q.credit(aux, Role::Modal)?),
                (subject.span, q.credit(subject, Role::Passive)?),
                (v.span, q.credit(v, Role::PassiveVerb)?),
                (prep.span, q.r.price(prep)?),
                (owner.span, line),
            ]);
            (owner, portion)
        };
        Some(Request {
            requested,
            person: person.span,
            portion,
            verb: q.lex.requirement(std::slice::from_ref(v))?,
            proof,
            input,
            purpose,
        })
    }

    fn requirements(&self) -> Option<(Terms, Vec<ObjectArc>, Vec<(Span, usize)>)> {
        let at = self.words.iter().position(|w| w.digit)?;
        let (subject, predicate) = self.words[..at].split_first()?;
        let witness = self.lex.requirement(predicate).or_else(|| {
            let [v] = predicate else {
                return None;
            };
            self.credit(subject, Role::Speaker)?;
            self.lex.sense(v, &[crate::predicates::EMPLOY])
        })?;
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

impl Frame {
    fn open(batch: &Clause<'_>, rate: &Clause<'_>) -> Option<(Self, Option<Count>)> {
        let (requirements, alternatives, mut evidence) = rate.requirements()?;
        let (activity, count) = batch.activity(false, Some(requirements.units?[0]))?;
        let mut cardinals = batch.cardinals.clone();
        evidence.extend_from_slice(&rate.evidence);
        cardinals.extend_from_slice(&rate.cardinals);
        evidence.extend_from_slice(&batch.evidence);
        Some((
            Self {
                activity,
                requirements,
                alternatives,
                evidence,
                cardinals,
            },
            count,
        ))
    }
    fn bind(self, count: Count) -> Estimate {
        Estimate {
            modifier: self.activity.modifier,
            purpose: None,
            batch: self.activity.bind(count),
            portion: None,
            requirements: self.requirements,
            alternatives: self.alternatives,
            requested: None,
            selected: None,
            evidence: self.evidence,
            cardinals: self.cardinals,
            request_verb: None,
            revisions: 0,
        }
    }
}

impl Estimate {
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

    /// An explicitly requested size may stay in conversational focus.
    /// It never establishes a fact about the size of the whole. A
    /// count on the event itself shares the activity's object span,
    /// even when a question ends the same turn.
    fn requested_only(&self, turns: &[&str]) -> bool {
        self.batch.unit != self.batch.arc.object
            && turns[self.batch.amount.turn].trim_end().ends_with('?')
    }

    fn answer(&mut self, q: Request, turns: &[&str], budget: usize) -> Option<String> {
        let Request {
            requested,
            person,
            portion,
            verb,
            proof,
            input,
            purpose,
        } = q;
        let [source, output] = self.requirements.units?;
        let object = self.resolve(requested, turns, budget)?;
        let override_count = input.filter(|i| i.amount != self.batch.amount);
        let owner = if portion {
            self.portion.as_ref()?
        } else {
            &self.batch
        };
        let selected = override_count.clone().unwrap_or(Count {
            amount: owner.amount,
            value: owner.value,
            unit: owner.unit,
        });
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
        self.selected = Some(person);
        self.request_verb = Some(verb);
        self.purpose = purpose.or(self.purpose);
        self.requested = Some(requested);
        self.evidence.extend(proof);
        let scope = if portion {
            "For my hypothetical portion of"
        } else if override_count.is_some() || self.requested_only(turns) {
            "For the requested quantity of"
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
pub(crate) struct Context {
    estimate: Option<Estimate>,
    pending: Option<(Frame, Option<Request>)>,
}
impl Context {
    pub(crate) fn fingerprint(&self, state: &mut String) {
        if let Some(c) = &self.estimate {
            state.push_str(&format!("{c:?}"));
        }
        if let Some(pending) = &self.pending {
            state.push_str(&format!("{pending:?}"));
        }
    }

    pub(crate) fn interrupt_calculation(&mut self) {
        self.pending = None;
        if let Some(estimate) = &mut self.estimate {
            estimate.portion = None;
        }
    }

    // Only a checked request can turn a newly supplied count into
    // an estimate. With no request the partial plan lives for one
    // adjacent turn. A clarification also retains the disputed target.
    fn complete(
        &mut self,
        mut frame: Frame,
        waiting: Option<Request>,
        question: Option<&Clause<'_>>,
        response: Option<&Clause<'_>>,
        turns: &[&str],
        budget: usize,
    ) -> Option<crate::session::Reply> {
        use crate::session::{Kind, Reply};
        let source = frame.requirements.units?[0];
        let (request, clause) = match (question, response, waiting) {
            (Some(q), None, _) => (
                Some(q.request(&frame.requirements, frame.activity.arc.predicate)?),
                Some(q),
            ),
            (None, Some(r), Some(mut q)) => {
                q.input = Some(r.count(&r.words, source)?);
                (Some(q), Some(r))
            }
            (None, None, None) => (None, None),
            _ => return None,
        };
        // Withhold execution until the claim is grounded. The missing
        // purpose may be supplied on the very next turn.
        if frame.activity.modifier.is_some()
            && request.as_ref().is_some_and(|q| q.purpose.is_none())
        {
            return None;
        }
        if let Some(c) = clause {
            frame.cardinals.extend_from_slice(&c.cardinals);
            frame.evidence.extend_from_slice(&c.evidence);
        }
        let unit = source.text(turns)?;
        if request.as_ref().is_some_and(|q| q.portion) {
            return None;
        }
        if let Some(count) = request.as_ref().and_then(|q| q.input.clone()) {
            let mut context = frame.bind(count);
            context.purpose = request.as_ref()?.purpose;
            let mut result = context.clone();
            let text = result.answer(request?, turns, budget)?;
            let mut reply = Reply::new(Kind::Answer, text);
            reply.temporary = context.requested_only(turns);
            reply.numerals = context.cardinals.clone();
            reply.estimate = Some(result);
            self.estimate = Some(context);
            return Some(reply);
        }
        let mut reply = if request.is_some() {
            Reply::new(
                Kind::Clarify,
                format!("How many {unit} should I use for that calculation?"),
            )
        } else {
            Reply::new(
                Kind::Observe,
                format!("I have a rate for the {unit}. I still need the quantity."),
            )
        };
        reply.terms = Some(frame.requirements.clone());
        reply.numerals = frame.cardinals.clone();
        self.pending = Some((frame, request));
        Some(reply)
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
        let previous = self.estimate.take();
        let pending = self.pending.take();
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
                self.estimate = previous;
            }
            return None;
        };
        let question = if query { Some(parts.pop()?) } else { None };
        if let Some((frame, waiting)) = pending
            && (parts.is_empty()
                || (!query && parts.len() == 1 && waiting.is_some() && parts[0].words[0].digit))
        {
            return self.complete(
                frame,
                waiting,
                question.as_ref(),
                parts.first(),
                turns,
                budget,
            );
        }
        let previous_scope = parts.is_empty();
        let context = if parts.is_empty() {
            previous?
        } else if parts.len() == 1 && previous.is_some() {
            let mut old = previous?;
            let candidate = &parts[0];
            let Some(portion) = candidate
                .activity(true, None)
                .and_then(|(a, n)| Some(a.bind(n?)))
            else {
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
                    self.estimate = Some(old);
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
            if let Some((frame, count)) = Frame::open(first, second) {
                let Some(n) = count else {
                    return self.complete(frame, None, question.as_ref(), None, turns, budget);
                };
                frame.bind(n)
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
            result.cardinals.extend_from_slice(&q.cardinals);
            result.evidence.extend_from_slice(&q.evidence);
            let Some(text) = q
                .request(&result.requirements, result.batch.arc.predicate)
                .and_then(|rq| result.answer(rq, turns, budget))
            else {
                if unrelated_question() {
                    self.estimate = Some(context);
                } else if previous_scope
                    && !q.words.iter().any(|t| {
                        t.digit || lex.possible_revision(t) || lex.sense(t, &[ACTIVITY]).is_some()
                    })
                {
                    let mut remaining = context;
                    remaining.portion = None;
                    self.estimate = Some(remaining);
                }
                return None;
            };
            let mut reply = Reply::new(Kind::Answer, text);
            // Question-specific alternatives, including a smaller
            // amount for the same owner, never replace the whole.
            reply.temporary = result.requested_only(turns)
                || result
                    .requirements
                    .application
                    .as_ref()
                    .is_some_and(|a| a.amount != context.batch.amount);
            reply.estimate = Some(result);
            reply
        } else {
            let text = if let Some(p) = &context.portion {
                format!(
                    "I'll treat {} {} as my hypothetical portion. {} {} {}.",
                    p.value,
                    p.unit.text(turns)?,
                    if context.requested_only(turns) {
                        "The requested quantity was"
                    } else {
                        "The full amount is still"
                    },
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
        reply.numerals = reply.estimate.as_ref()?.cardinals.clone();
        self.estimate = Some(context);
        Some(reply)
    }
}

impl ObjectArc {
    pub(crate) fn json(&self, s: fn(Span) -> String) -> String {
        let witness = |w: Witness| format!(r#"[{},"{:08}-v"]"#, s(w.span), w.synset);
        format!(
            r#"{{"predicate":{},"object":{},"scores_q12":{}}}"#,
            witness(self.predicate),
            s(self.object),
            self.logits
                .map_or_else(|| "null".into(), |x| format!("{x:?}"))
        )
    }
}

impl Estimate {
    pub(crate) fn json(&self, s: fn(Span) -> String) -> String {
        let opt = |v: Option<Span>| v.map(s).unwrap_or_else(|| "null".to_owned());
        let witness = |w: Witness| format!(r#"[{},"{:08}-v"]"#, s(w.span), w.synset);
        let arc = |a: &ObjectArc| a.json(s);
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
            {
                let mut details = self.requirements.json(s);
                if let Some(w) = self.purpose {
                    details.push_str(&format!(r#","purpose":{}"#, witness(w)));
                }
                if let Some((at, sense)) = self.modifier {
                    details.push_str(&format!(r#","modifier":[{},"{sense:08}-n"]"#, s(at)));
                }
                details
            }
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
        let lex = Predicates::load(&root.join("target/release/ordinary-senses-v7.tsv")).unwrap();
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
            let moved = [
                "I am making bags. It requires 3 buttons for every 6 bags. How many buttons do I need for 48 bags?",
            ];
            for budget in [0, 2] {
                let mut c = Context::default();
                let observed = c
                    .step(&moved, &r, &lex, neural, budget)
                    .and_then(|reply| reply.estimate)
                    .and_then(|e| e.requirements.application);
                assert_eq!(observed.map(|a| a.value), (budget == 2).then_some(24));
            }
        }
    }
}
