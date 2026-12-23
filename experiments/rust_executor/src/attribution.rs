//! Parallel attributed facts are indexed by their source occurrence. A
//! projection may replace one role, never the rest of a paired assignment.
use crate::{
    conditional,
    grammar::Upos,
    language::{Resources, Transcript},
    predicates::{ACCOUNT, ACCURACY, CONTAINER, CONTRAST, Predicates, Witness, predominant},
    relation_inputs::{Span, Token},
    session::Reading,
};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Claim {
    pub speaker: Option<Span>,
    pub speaker_relation: Witness,
    pub owner: Span,
    pub custody: Witness,
    pub object: Span,
    pub head: Option<Span>,
    pub(crate) prior: Option<(
        Span,
        crate::session::InputReference,
        String,
        Option<&'static str>,
    )>,
    pub evidence: Vec<Witness>,
    // Only the pinned sense index may originate identifiers rendered in JSON.
    pub(crate) nominal: Vec<(Span, &'static str)>,
    pub grammar: Vec<(Span, usize)>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub(crate) struct Choice {
    pub offered: [Span; 2],
    pub keep: Span,
    pub citation: Span,
    pub witnesses: Vec<Witness>,
    pub nominal: Vec<(Span, &'static str)>,
    pub grammar: Vec<(Span, usize)>,
}

pub(crate) struct Grounder<'a> {
    pub resources: &'a Resources,
    pub lex: &'a Predicates,
}

impl Grounder<'_> {
    fn account(&self, t: &Token) -> Option<&'static str> {
        self.lex.lexical(&t.key, ACCOUNT).or_else(|| {
            let usage = self.resources.units(t, &[]);
            let mut keys = usage.attested_plural_lemmas.keys();
            let word = keys.next()?;
            if keys.next().is_some() {
                return None;
            }
            self.lex.lexical(word, ACCOUNT)
        })
    }

    fn positive(&self, ts: &[&Token]) -> bool {
        ts.iter().all(|t| {
            t.word
                && self.resources.usage(t).caution_line.is_none()
                && !self.lex.possible_revision(t)
        })
    }

    // Address each reporting predicate and the argument it introduces.
    // A shared antecedent is eligible only with an explicit contested
    // possession. Otherwise each source must name its own subject.
    fn extract(&self, ts: &[&Token]) -> Option<Vec<Claim>> {
        if !self.positive(ts) {
            return None;
        }
        let mut indices = Vec::new();
        let mut nouns = Vec::new();
        let mut framing = Vec::new();
        for (i, t) in ts.iter().enumerate() {
            if let Some(code) = self.account(t) {
                nouns.push((t.span, code));
            } else if let Some(w) = self.lex.speech(t) {
                indices.push((i, w));
            }
        }
        let &(first, _) = indices.first()?;
        if indices.len() > 2 || first == 0 {
            return None;
        }
        let mut shared = None;
        let mut prefix_end = 0;
        let mut lines = vec![];
        for (i, t) in ts[..first].iter().enumerate() {
            if let Some(code) = self.lex.lexical(&t.key, CONTAINER) {
                let person = *ts.get(i + 1)?;
                let verb = *ts.get(i + 2)?;
                if i + 2 >= first || !person.titlecase || shared.is_some() {
                    return None;
                }
                let has = self.lex.possession(verb)?;
                lines.push((verb.span, self.resources.present(verb)?));
                shared = Some((t.span, person.span, has));
                nouns.push((t.span, code));
                prefix_end = i + 3;
                break;
            } else if let Some(w) = self.lex.dispute(t) {
                framing.push(w);
            } else if let Some(code) = self.lex.lexical(&t.key, CONTRAST) {
                nouns.push((t.span, code));
            } else if !nouns.iter().any(|x| x.0 == t.span)
                && !predominant(
                    self.resources,
                    t,
                    &[Upos::Adp, Upos::Adv, Upos::Sconj, Upos::Det, Upos::Cconj],
                )
            {
                return None;
            }
        }
        if shared.is_some() && (framing.len() != 1 || indices.len() != 2) {
            return None;
        }
        let mut result = vec![];
        for (i, speaker_relation) in indices {
            // Each clause needs its own source introducer. Multiple
            // predicates on one coordinated object are insufficient.
            let intro = ts.get(prefix_end..i)?;
            let mut source = false;
            for t in intro {
                if self.account(t).is_some()
                    || self.lex.lexical(&t.key, CONTRAST).is_some()
                    || self.resources.article(t)
                {
                    source = true;
                } else if self.resources.connector(t).is_none() {
                    return None;
                }
            }
            if !source {
                return None;
            }
            let subject = *ts.get(i + 1)?;
            let verb = *ts.get(i + 2)?;
            let mut evidence = framing.clone();
            let mut grammar = lines.clone();
            grammar.push((verb.span, self.resources.present(verb)?));
            let (head, owner, custody) = if let Some((head, person, has)) = shared {
                if self.resources.agreement(&subject.key)? != "Gender=Neut" {
                    return None;
                }
                grammar.push((subject.span, self.resources.subject(subject)?));
                evidence.push(self.lex.copula(verb)?);
                (Some(head), person, has)
            } else {
                if !subject.titlecase {
                    return None;
                }
                (None, subject.span, self.lex.possession(verb)?)
            };
            let mut at = i + 3;
            if self.resources.article(ts.get(at)?) {
                at += 1
            }
            let object = ts.get(at)?.span;
            prefix_end = at + 1;
            result.push(Claim {
                speaker: None,
                speaker_relation,
                owner,
                custody,
                head,
                prior: None,
                object,
                evidence,
                nominal: nouns.clone(),
                grammar,
            });
        }
        (prefix_end == ts.len()).then_some(result)
    }

    // A second grammatical analysis of the same report relation. Source,
    // subject and object are distinct roles. A speaker only identifies
    // an alternative, and does not establish credibility or ownership.
    fn named(&self, ts: &[&Token], h: &Transcript<'_>) -> Option<Vec<Claim>> {
        let mut result = Vec::new();
        let mut at = 0;
        let boundary = |left: &Token, right: &Token| {
            h.text(Span {
                turn: left.span.turn,
                start: left.span.end,
                end: right.span.start,
            })
        };
        while at < ts.len() && result.len() < 2 {
            let mut grammar = vec![];
            if at != 0 {
                let t = *ts.get(at)?;
                if let Some(line) = self.resources.connector(t) {
                    if self.resources.usage(t).caution_line.is_some()
                        && !boundary(ts[at - 1], t)?.contains(',')
                    {
                        return None;
                    }
                    grammar.push((t.span, line));
                    at += 1;
                } else if !boundary(ts[at - 1], t)?.contains(['.', ';']) {
                    return None;
                }
            }
            let speaker = *ts.get(at)?;
            let voice = *ts.get(at + 1)?;
            if !speaker.titlecase
                || predominant(
                    self.resources,
                    speaker,
                    &[Upos::Pron, Upos::Det, Upos::Cconj, Upos::Sconj],
                )
                || self.resources.article(speaker)
                || self.lex.lexical(&speaker.key, CONTRAST).is_some()
            {
                return None;
            }
            let speech = self.lex.speech(voice)?;
            grammar.push((voice.span, self.resources.present(voice)?));
            at += 2;
            let marker = *ts.get(at)?;
            if let Some(line) = self.resources.complement(marker) {
                grammar.push((marker.span, line));
                at += 1;
            }
            let person = *ts.get(at)?;
            let verb = *ts.get(at + 1)?;
            if !person.titlecase || person.key == speaker.key {
                return None;
            }
            let custody = self.lex.possession(verb)?;
            grammar.push((verb.span, self.resources.present(verb)?));
            at += 2;
            if self.resources.article(ts.get(at)?) {
                at += 1
            }
            let object = *ts.get(at)?;
            if !self.positive(&[speaker, voice, person, verb, object]) {
                return None;
            }
            if boundary(voice, person)?.contains(['.', ';', '?'])
                || boundary(speaker, voice)?.contains(['.', ';', '?'])
                || boundary(person, object)?.contains(['.', ';', '?'])
            {
                return None;
            }
            result.push(Claim {
                speaker: Some(speaker.span),
                speaker_relation: speech,
                owner: person.span,
                custody,
                object: object.span,
                head: None,
                prior: None,
                evidence: vec![],
                nominal: vec![],
                grammar,
            });
            at += 1;
        }
        if at != ts.len() {
            if result.len() != 2 || !boundary(ts[at - 1], ts[at])?.contains('.') {
                return None;
            }
            // Retain an explicit lack of verification as a qualifier.
            // Negation on a reported possession never reaches this path.
            let rest = &ts[at..];
            let mut predicate = None;
            let mut actor = None;
            let mut negative = None;
            let mut account = None;
            let mut indefinite = None;
            let mut lines = vec![];
            let mut auxiliary = None;
            for &t in rest {
                if !t.word {
                    return None;
                }
                let line = if let Some(w) = self.lex.verification(t) {
                    if predicate.replace(w).is_some() {
                        return None;
                    }
                    continue;
                } else if let Some(code) = self.account(t) {
                    if account.replace((t.span, code)).is_some() {
                        return None;
                    }
                    continue;
                } else if let Some(line) = self.resources.first_subject(t) {
                    if actor.replace(t.span).is_some() {
                        return None;
                    }
                    line
                } else if let Some(line) = self.resources.negative(t) {
                    if negative.replace(t.span).is_some() {
                        return None;
                    }
                    line
                } else if let Some(line) = self.resources.indefinite(t) {
                    if indefinite.replace(t.span).is_some() {
                        return None;
                    }
                    line
                } else if self
                    .resources
                    .usage(t)
                    .tags
                    .is_some_and(|x| x.tags().contains_key(&Upos::Aux))
                    && self.resources.usage(t).caution_line.is_none()
                {
                    if auxiliary.replace(t.span).is_some() {
                        return None;
                    }
                    self.resources.present(t)?
                } else {
                    return None;
                };
                lines.push((t.span, line));
            }
            if auxiliary.is_some_and(|a| {
                actor.is_none_or(|s| a.start <= s.end)
                    || predicate.is_none_or(|w| a.end >= w.span.start)
            }) {
                return None;
            }
            let scope = [actor?, negative?, predicate?.span, indefinite?, account?.0];
            if !scope.windows(2).all(|p| {
                p[0].end <= p[1].start
                    && !h
                        .text(Span {
                            start: p[0].end,
                            end: p[1].start,
                            ..p[0]
                        })
                        .is_none_or(|s| s.contains(['.', ';', '?']))
            }) {
                return None;
            }
            for claim in &mut result {
                claim.evidence.push(predicate?);
                claim.grammar.extend_from_slice(&lines);
                claim.nominal.push(account?);
            }
        }
        Some(result)
    }

    pub fn proposals(
        &self,
        h: &Transcript<'_>,
        question: usize,
        observed: &[usize],
    ) -> Option<[Claim; 2]> {
        let mut reports = vec![];
        for &i in observed.iter().filter(|&&i| i < question) {
            let ts = h
                .tokens()
                .iter()
                .filter(|t| t.span.turn == i)
                .collect::<Vec<_>>();
            if ts.iter().any(|t| self.lex.speech(t).is_some()) {
                if let Some(mut claims) = self.named(&ts, h).or_else(|| self.extract(&ts)) {
                    reports.append(&mut claims)
                }
            }
        }
        reports.try_into().ok()
    }

    // A repeated head must denote the object of the earlier possession,
    // with a reporting relation, rather than any noun after an operation.
    pub fn attachment(&self, h: &Transcript<'_>, op: Span, claims: &[Claim; 2]) -> Option<Witness> {
        let tail = h
            .tokens()
            .iter()
            .filter(|t| t.span.turn == op.turn && t.span.start >= op.end)
            .collect::<Vec<_>>();
        let &[case, det, relation, head] = tail.as_slice() else {
            return None;
        };
        if !self.resources.article(det)
            || claims[0].prior.as_ref()?.2 != case.key
            || claims.iter().any(|c| {
                c.head
                    .and_then(|s| h.at(s))
                    .is_none_or(|t| t.key != head.key)
            })
        {
            return None;
        }
        self.lex.speech(relation)
    }

    /// A bare answer to the offered choice, an explicit present ownership
    /// or an affirmative evaluation of an attributed proposition. Unaccounted
    /// modifiers, names, tense, polarity and additional objects block reuse.
    pub fn select(
        &self,
        ts: &[Token],
        readings: &[Reading],
        turns: &[&str],
        adjacent: bool,
    ) -> Option<Choice> {
        if !self.positive(&ts.iter().collect::<Vec<_>>()) {
            return None;
        }
        let a = readings.first()?.claim.as_ref()?;
        let b = readings.get(1)?.claim.as_ref()?;
        let matches = |s: Span, t: &Token| s.text(turns).is_some_and(|w| w.to_lowercase() == t.key);
        let mut labels = ts.iter().enumerate().filter(|(_, t)| {
            [a, b]
                .iter()
                .any(|c| matches(c.object, t) || c.speaker.is_some_and(|s| matches(s, t)))
        });
        let (i, label) = labels.next()?;
        if labels.next().is_some() {
            return None;
        }
        let source_choice = |c: &Claim| c.speaker.is_some_and(|s| matches(s, label));
        let keep = if matches(a.object, label) || source_choice(a) {
            a.object
        } else {
            b.object
        };
        let mut c = Choice {
            offered: [a.object, b.object],
            keep,
            citation: label.span,
            witnesses: vec![],
            nominal: vec![],
            grammar: vec![],
        };
        if ts.len() == 1 {
            return Some(c);
        }
        // A name can itself be evaluated for accuracy. It cannot
        // occupy the object position of another ownership assertion.
        if (source_choice(a) || source_choice(b)) && i != 0 {
            return None;
        }
        let mut before = &ts[..i];
        let after = &ts[i + 1..];
        let det = |t: &Token| self.resources.article(t);
        if before.last().is_some_and(det) {
            before = &before[..before.len() - 1]
        }
        if !after.is_empty() {
            let cop = after.first()?;
            c.witnesses.push(self.lex.copula(cop)?);
            c.grammar.push((cop.span, self.resources.present(cop)?));
            let mut properties = after[1..].iter().filter(|t| !det(t));
            let quality = properties.next()?;
            c.nominal
                .push((quality.span, self.lex.lexical(&quality.key, ACCURACY)?));
            if let Some(pro) = properties.next() {
                c.nominal
                    .push((pro.span, self.lex.lexical(&pro.key, &["02193977-s"])?));
            }
            if properties.next().is_some() {
                return None;
            }
        }
        if !before.is_empty() {
            let [intro @ .., subject, verb] = before else {
                return None;
            };
            c.witnesses.push(self.lex.possession(verb)?);
            c.grammar.push((verb.span, self.resources.present(verb)?));
            if !matches(a.owner, subject) {
                let class = a.prior.as_ref()?.3?;
                if !adjacent
                    || class == "Gender=Neut"
                    || self.resources.agreement(&subject.key)? != class
                {
                    return None;
                }
                c.grammar
                    .push((subject.span, self.resources.subject(subject)?));
            }
            if !intro.is_empty() {
                if after.is_empty() {
                    return None;
                }
                let [lead @ .., noun, voice] = intro else {
                    return None;
                };
                c.nominal.push((noun.span, self.account(noun)?));
                c.witnesses.push(self.lex.speech(voice)?);
                let mut lead = lead;
                if lead.last().is_some_and(det) {
                    lead = &lead[..lead.len() - 1]
                }
                if !lead.is_empty() {
                    let [subject, first, last] = lead else {
                        return None;
                    };
                    c.grammar
                        .push((subject.span, self.resources.subject(subject)?));
                    if self.resources.agreement(&subject.key)? != "Gender=Neut" {
                        return None;
                    }
                    c.witnesses.push(self.lex.evidential(first, last)?);
                }
            } else if !after.is_empty() {
                return None;
            }
        } else if !adjacent {
            return None;
        }
        Some(c)
    }
}

/// Join only after the measurement and the initial frame pass the full
/// independent review. Source order is not a vote. Recheck the exact
/// operation and its inverse for the changed dependency.
pub(crate) fn alternatives(
    base: Reading,
    claims: [Claim; 2],
    h: &Transcript<'_>,
) -> Option<Vec<Reading>> {
    let key = |s: Span| h.at(s).map(|t| &t.key);
    let owner = key(claims[0].owner)?;
    if owner != key(claims[1].owner)?
        || key(claims[0].object)? == key(claims[1].object)?
        || claims
            .iter()
            .any(|c| c.owner.turn <= base.scene.owners.left[0].turn)
    {
        return None;
    }
    let who = base
        .answer
        .both
        .iter()
        .position(|a| key(a.person) == Some(owner))?;
    match (claims[0].speaker, claims[1].speaker) {
        (Some(a), Some(b)) => {
            if key(a)? == key(b)?
                || [a, b].iter().any(|&s| {
                    base.answer.both.iter().any(|p| {
                        [p.person, p.reference]
                            .iter()
                            .any(|&other| key(s) == key(other))
                    })
                })
            {
                return None;
            }
        }
        (None, None) => {}
        _ => return None,
    }
    let mut result = vec![];
    for claim in claims {
        let matched = base
            .answer
            .both
            .iter()
            .position(|a| key(a.reference) == key(claim.object))?;
        let mut a = base.answer.both[matched].clone();
        a.person = claim.owner;
        a.reference = claim.object;
        let num = |s| h.text(s)?.parse::<u64>().ok();
        let n = num(a.amount)?;
        let output = num(base.scene.output)?;
        let divisor = num(base.scene.divisor)?;
        if conditional::exact(n, output, divisor) != Some(a.value)
            || !conditional::verifies(n, output, divisor, a.value)
            || conditional::exact(a.value, divisor, output) != Some(n)
        {
            return None;
        }
        // Even if both owners now cite the same measure, its source is
        // unchanged. Do not make up a complementary swap for the other.
        if who != base.answer.who {
            continue;
        }
        let mut r = base.clone();
        r.answer.both[who] = a;
        r.predicates.extend([claim.speaker_relation, claim.custody]);
        r.predicates.extend_from_slice(&claim.evidence);
        r.claim = Some(claim);
        result.push(r);
    }
    if who != base.answer.who {
        result.push(base)
    }
    Some(result)
}
