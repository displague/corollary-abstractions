//! Bind a marked distributive to an independently quantified antecedent.
//! The request is another source of evidence, not permission to guess
//! the action, the owner or the scope of a correction.
use crate::{
    arguments::Role,
    grammar::Upos,
    joint::Policy,
    language::Resources,
    predicates::{
        DISTRIBUTIVE, FILLING, PLACEMENT, Predicates, QUANTITY, REGRET, SUBSTITUTE, TOTAL, Witness,
    },
    relation_inputs::{Span, Token, tokenize, unsupported_literal},
    session::{Kind, Reply},
    terms::{self, Application, Nominal, Rate},
};

// A quantity associated with a container need not describe an
// object of the action. Keep that distinction through follow-ups.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Attachment {
    Direct,
    Located(Span),
    Characteristic,
    Confirmed(Span),
    Group(Span),
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Distribution {
    pub attachment: Attachment,
    pub batch_choice: Option<Span>,
    pub actor: Span,
    pub predicate: Witness,
    pub groups: (Span, u64, Span),
    pub group: Nominal,
    pub items: Nominal,
    pub per_group: u64,
    pub requested: Option<Span>,
    pub question_action: Option<Witness>,
    pub scores: Option<[i16; 3]>,
    pub grammar: Vec<(Span, usize)>,
    pub senses: Vec<(Span, &'static str)>,
    pub numbers: Vec<(Span, u64, u32)>,
    pub replacement: Option<(Span, Span, Witness)>,
    pub application: Option<Application>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Head {
    Structural,
    Joint,
    #[cfg(test)]
    Repeat,
    #[cfg(test)]
    Seed(usize),
}

struct Reader<'a> {
    head: Head,
    turns: &'a [&'a str],
    r: &'a Resources,
    lex: &'a Predicates,
}

fn same(a: Span, b: Span, turns: &[&str]) -> bool {
    a.text(turns)
        .zip(b.text(turns))
        .is_some_and(|(x, y)| x.to_lowercase() == y.to_lowercase())
}

impl Reader<'_> {
    fn role(&self, t: &Token, role: Role) -> Option<usize> {
        self.r.cues.arguments.line(&t.key, role)
    }

    fn actor(
        &self,
        words: &[Token],
        previous: Option<Span>,
        proof: &mut Vec<(Span, usize)>,
    ) -> Option<Span> {
        let (t, line, referent) = match words {
            [t] => {
                let line = self
                    .role(t, Role::Speaker)
                    .or_else(|| self.role(t, Role::Group));
                if let Some(n) = line {
                    (t, n, false)
                } else {
                    (t, self.role(t, Role::Referent)?, true)
                }
            }
            [det, t] => {
                proof.push((det.span, *self.r.cues.definite.get(&det.key)?));
                (t, self.r.observed_singular(&t.key)?, false)
            }
            _ => return None,
        };
        proof.push((t.span, line));
        if referent {
            let actor = previous?;
            self.r
                .observed_singular(&actor.text(self.turns)?.to_lowercase())?;
            Some(actor)
        } else {
            previous
                .is_none_or(|a| same(a, t.span, self.turns))
                .then_some(t.span)
        }
    }

    // Consume the complement of the question head. Both auxiliary
    // attachment and actor agreement are required for an action question.
    fn question(&self, q: &[Token], d: &mut Distribution) -> Option<()> {
        let [degree, modifier, head, rest @ ..] = q else {
            return None;
        };
        let cues = &self.r.cues;
        d.grammar
            .push((degree.span, *cues.degrees.get(&degree.key)?));
        d.grammar
            .push((modifier.span, *cues.question_modifiers.get(&modifier.key)?));
        d.senses
            .push((modifier.span, self.lex.lexical(&modifier.key, QUANTITY)?));
        if !same(d.items.first, head.span, self.turns) {
            return None;
        }
        d.requested = Some(head.span);
        if self.head != Head::Structural {
            let keys = q.iter().map(|t| t.key.as_str()).collect::<Vec<_>>();
            d.scores = Some(cues.reader.scores(&keys, 2));
        }
        let mut nominal = Default::default();
        if terms::nominal(&q[2..3], self.r, self.lex, &mut nominal).is_none() {
            let scores = d.scores?;
            if !match self.head {
                Head::Structural => false,
                Head::Joint => scores.iter().filter(|&&v| v > 0).count() >= 2,
                #[cfg(test)]
                Head::Repeat => true,
                #[cfg(test)]
                Head::Seed(i) => scores[i] > 0,
            } {
                return None;
            }
        }
        d.items.support = nominal;
        let mut tail = rest;
        if let Some((word, before)) = rest.split_last()
            && let Some(id) = self.lex.lexical(&word.key, TOTAL)
        {
            tail = before;
            d.senses.push((word.span, id));
        }
        match tail {
            [] => {}
            [cop, pron] => {
                d.grammar.push((cop.span, self.role(cop, Role::Copula)?));
                d.grammar
                    .push((pron.span, self.role(pron, Role::Demonstrative)?));
            }
            [aux, subject @ .., verb] => {
                let (line, past) = self
                    .role(aux, Role::PastAux)
                    .map(|n| (n, true))
                    .or_else(|| self.role(aux, Role::PresentAux).map(|n| (n, false)))?;
                d.grammar.push((aux.span, line));
                let inflected = d.predicate.span.text(self.turns)?.to_lowercase();
                d.grammar.push((
                    d.predicate.span,
                    self.r.cues.arguments.verb(&inflected, &verb.key, past)?,
                ));
                self.actor(subject, Some(d.actor), &mut d.grammar)?;
                let action = self.lex.sense(verb, &[FILLING, PLACEMENT])?;
                if action.synset != d.predicate.synset {
                    return None;
                }
                d.question_action = Some(action);
            }
            _ => return None,
        }
        Some(())
    }

    fn propose(&self, words: &[Token], old: Option<Distribution>) -> Option<Distribution> {
        let mut proof = vec![];
        let mut senses = vec![];
        let mut body = words;
        let mut change = None;
        // Discourse markers can surround an event. A bare interjection
        // is not a replacement. Consume its address without a vote.
        if let Some((w, after)) = body.split_first()
            && let Some(id) = self.lex.lexical(&w.key, REGRET)
        {
            self.r.usage(w).tags?.tags().get(&Upos::Intj)?;
            senses.push((w.span, id));
            body = after;
        }
        for front in [true, false] {
            let t = if front { body.first()? } else { body.last()? };
            if let Some(code) = self.lex.lexical(&t.key, SUBSTITUTE) {
                if change.is_some() {
                    return None;
                }
                change = Some(t.span);
                senses.push((t.span, code));
                body = if front {
                    &body[1..]
                } else {
                    &body[..body.len() - 1]
                };
            }
        }
        let first = body.iter().position(|t| t.digit)?;
        let predicate_at = first.checked_sub(1)?;
        let action = self.lex.sense(&body[predicate_at], &[FILLING, PLACEMENT])?;
        let base = old.as_ref();
        if base.is_some() != change.is_some()
            || base.is_some_and(|d| {
                d.predicate.synset != action.synset
                    || !same(d.predicate.span, action.span, self.turns)
            })
        {
            return None;
        }
        let actor = self.actor(&body[..predicate_at], base.map(|d| d.actor), &mut proof)?;
        let raw = self.turns[action.span.turn];
        let mut markers = body.iter().enumerate().filter_map(|(i, w)| {
            let code = if i + 1 == body.len() {
                self.lex.lexical(&w.key, crate::predicates::INDIVIDUAL)?
            } else {
                self.lex.lexical(&w.key, DISTRIBUTIVE)?
            };
            Some((i, code))
        });
        let (m, code) = markers.next()?;
        if markers.next().is_some() {
            return None;
        }
        senses.push((body[m].span, code));
        let take = |i: usize| -> Option<Nominal> {
            let mut group = Nominal::new(body, i, raw, self.r)?;
            let token = body.get(i + 1)?;
            if terms::nominal(
                std::slice::from_ref(token),
                self.r,
                self.lex,
                &mut group.support,
            )
            .is_none()
            {
                // The set already has an independent distributive marker.
                // Test each dictionary proposal against the full plural
                // contract on its own. Never override an attested conflict.
                if !self.r.units(token, &[]).attested_plural_lemmas.is_empty()
                    || token.key.len() > 96
                {
                    return None;
                }
                let mut valid = token.key.char_indices().skip(2).filter_map(|(end, _)| {
                    let key = &token.key[..end];
                    let id = self.lex.noun(key)?;
                    let lookup = self.r.units(token, &[key]);
                    let i = lookup.selected?;
                    Some((id, lookup.proposals[i].independent_examples.clone()))
                });
                let (id, addresses) = valid.next()?;
                if valid.next().is_some() {
                    return None;
                }
                group.support.head = Some(id);
                group
                    .support
                    .lines
                    .extend(addresses.iter().map(|x| x.address.line));
            }
            Some(group)
        };
        // A count can be the marked set itself (partitive), the
        // antecedent of a distributive adverb or the plural antecedent
        // of a marked noun. Check the case edges independently and
        // preserve the original mention in each orientation.
        let mut attachment = Attachment::Direct;
        let mut set = None;
        let mut output = None;
        let mut marked = None;
        let mut cursor = first;
        while cursor < body.len() {
            let word = &body[cursor];
            if word.digit {
                let unit = body.get(cursor + 1)?;
                if !unit.word {
                    return None;
                }
                if cursor == first {
                    output = Some(cursor);
                } else if set.is_none() {
                    if let Some(line) = self.r.cues.characteristic(&body[cursor - 1].key) {
                        // Only filling events can take their contents here.
                        if !FILLING.contains(&action.synset) || cursor != first + 3 {
                            return None;
                        }
                        proof.push((body[cursor - 1].span, line));
                        attachment = Attachment::Characteristic;
                        set = output.replace(cursor);
                    } else {
                        return None;
                    }
                } else {
                    return None;
                }
                cursor += 2;
            } else if cursor == m && cursor + 1 == body.len() && set.is_some() {
                marked = Some(take(set?)?);
                cursor += 1;
            } else if cursor + 1 == m {
                proof.push((word.span, self.r.cues.location(&word.key)?));
                proof.push((body[m].span, *self.r.cues.universal.get(&body[m].key)?));
                let anchor = body.get(m + 1)?;
                if let Some(line) = self.r.cues.partitive(&anchor.key) {
                    if set.is_some() || base.is_some() {
                        return None;
                    }
                    proof.push((anchor.span, line));
                    let mut i = m + 2;
                    if let Some(n) = self.r.cues.definite.get(&body.get(i)?.key) {
                        proof.push((body[i].span, *n));
                        i += 1;
                    }
                    if !body.get(i)?.digit {
                        return None;
                    }
                    set = Some(i);
                    marked = Some(take(i)?);
                    cursor = i + 2;
                } else {
                    let mut noun = Nominal::new(body, m, raw, self.r)?;
                    let input;
                    let candidate = if let Some(i) = set {
                        attachment = Attachment::Located(word.span);
                        &body[i + 1]
                    } else {
                        let old = base?;
                        input = tokenize(old.groups.2.turn, self.turns[old.groups.2.turn]);
                        input.iter().find(|t| t.span == old.groups.2)?
                    };
                    let lookup = self.r.units(candidate, &[&anchor.key]);
                    let source = &lookup.proposals[lookup.selected?];
                    noun.support.lines.extend(
                        source
                            .exact
                            .iter()
                            .take(2)
                            .map(|x| x.line)
                            .chain(source.independent_examples.iter().map(|x| x.address.line)),
                    );
                    noun.support.head = self.lex.noun(&anchor.key);
                    marked = Some(noun);
                    cursor = m + 2;
                }
            } else if self.r.cues.characteristic(&word.key).is_some()
                && body.get(cursor + 1)?.digit
                && cursor == first + 2
            {
                cursor += 1;
            } else {
                return None;
            }
        }
        let group = marked?;
        let out = output?;
        let groups = match (set, base) {
            (Some(i), None) => (body[i].span, body[i].key.parse().ok()?, body[i + 1].span),
            (None, Some(prior)) => prior.groups,
            _ => return None,
        };
        if groups.1 == 0 {
            return None;
        }
        let items = Nominal::new(body, out, raw, self.r)?;
        let unit = &body[out + 1];
        if same(unit.span, group.first, self.turns)
            || same(unit.span, groups.2, self.turns)
            || self.r.usage(unit).caution_line.is_some()
            || self
                .r
                .usage(unit)
                .tags
                .is_some_and(|e| e.tags().keys().all(|t| t.closed_class()))
        {
            return None;
        }
        let per_group = body[out].key.parse().ok()?;
        if per_group == 0 {
            return None;
        }
        let mut d = if let Some(mut prior) = old {
            if !same(prior.items.first, unit.span, self.turns) {
                return None;
            }
            prior.replacement = Some((change?, prior.items.amount, prior.predicate));
            prior.attachment = attachment;
            prior.group = group;
            prior.predicate = action;
            prior.per_group = per_group;
            prior.items = items;
            prior
        } else {
            Distribution {
                attachment,
                batch_choice: None,
                actor,
                predicate: action,
                groups,
                group,
                items,
                per_group,
                requested: None,
                question_action: None,
                scores: None,
                grammar: vec![],
                senses: vec![],
                numbers: vec![],
                replacement: None,
                application: None,
            }
        };
        d.grammar.extend(proof);
        d.senses.extend(senses);
        Some(d)
    }
}

/// Local dialogue scope. A missing interpretation cannot choose a new
/// report. Retain the older source but inhibit use after an interruption.
#[derive(Default, Debug)]
pub(crate) struct Events {
    current: Option<Distribution>,
    paused: bool,
    alternative: Option<Distribution>,
}

impl Events {
    pub(crate) fn fingerprint(&self, state: &mut String) {
        if self.current.is_some() {
            state.push_str(&format!("{self:?}"))
        }
    }

    pub(crate) fn interrupt(&mut self) {
        self.paused = self.current.is_some();
    }

    pub(crate) fn step(
        &mut self,
        turns: &[&str],
        r: &Resources,
        lex: &Predicates,
        budget: usize,
    ) -> Option<Reply> {
        let turn = turns.len().checked_sub(1)?;
        let raw = turns[turn];
        let active = !self.paused;
        self.interrupt();
        if let Some(other) = &self.alternative {
            if !active || !terms::plain(raw) || unsupported_literal(raw) {
                return None;
            }
            let words = tokenize(turn, raw);
            // Naming an object common to both readings cannot select
            // a batch. Nor does it justify discarding those readings.
            if let [t] = words.as_slice()
                && let Some(current) = &self.current
                && (same(t.span, current.items.first, turns)
                    || same(t.span, current.groups.2, turns))
            {
                return self.ask_batch(current.clone(), other.clone(), turns);
            }
            let [n, unit] = words.as_slice() else {
                return None;
            };
            let count = n.key.parse::<u64>().ok()?;
            let mut matching = [self.current.as_ref()?, other]
                .into_iter()
                .filter(|p| p.groups.1 == count && same(unit.span, p.groups.2, turns));
            let mut selected = matching.next()?.clone();
            if matching.next().is_some() {
                return None;
            }
            drop(matching);
            selected.batch_choice = Some(n.span);
            let mut answer = selected.answer(turns, budget)?;
            answer.selected_by = Some(n.span);
            answer.placement = Some(selected.clone());
            self.current = Some(selected);
            self.alternative = None;
            self.paused = false;
            return Some(answer);
        }
        if active
            && let Some(proposal) = self.current.as_ref().filter(|d| d.needs_object())
            && terms::plain(raw)
            && !unsupported_literal(raw)
            && let [choice] = tokenize(turn, raw).as_slice()
        {
            let choice = choice.span;
            let group = same(choice, proposal.groups.2, turns);
            if group || same(choice, proposal.items.first, turns) {
                let mut selected = proposal.clone();
                selected.attachment = if group {
                    Attachment::Group(choice)
                } else {
                    Attachment::Confirmed(choice)
                };
                let mut reply = selected.answer(turns, budget)?;
                reply.selected_by = Some(choice);
                self.current = Some(selected.clone());
                self.paused = false;
                reply.placement = Some(selected);
                return Some(reply);
            }
        }
        let head = match lex.policy {
            Policy::Joint => Head::Joint,
            Policy::Structural => Head::Structural,
            _ => return None,
        };
        if active
            && let Some(reply) =
                Distribution::read(turns, self.current.clone(), r, lex, budget, head)
        {
            self.current = reply.placement.clone();
            self.paused = false;
            return Some(reply);
        }
        let mut prior = self.current.clone()?;
        let mut second = Distribution::read(turns, None, r, lex, budget, head)?.placement?;
        // After interruption only a complete restatement can reopen
        // an unresolved object choice. Carry no old binding into it.
        if (!active && prior.needs_object() && second.needs_object())
            || (matches!(prior.attachment, Attachment::Group(_))
                && !same(prior.items.first, second.items.first, turns)
                && !same(prior.groups.2, second.groups.2, turns))
        {
            let mut reply = second.answer(turns, budget)?;
            self.current = Some(second.clone());
            self.paused = false;
            reply.placement = Some(second);
            return Some(reply);
        }
        if prior.groups.1 == second.groups.1
            || !same(prior.actor, second.actor, turns)
            || !same(prior.groups.2, second.groups.2, turns)
            || !same(prior.items.first, second.items.first, turns)
            || !same(prior.predicate.span, second.predicate.span, turns)
        {
            return None;
        }
        let query = second.requested?;
        let tokens = tokenize(turn, raw);
        let start = tokens
            .iter()
            .position(|t| t.span == query)?
            .checked_sub(2)?;
        prior.question_action = None;
        Reader {
            r,
            lex,
            turns,
            head,
        }
        .question(&tokens[start..], &mut prior)?;
        prior.answer(turns, budget)?;
        // The conditional answers may agree but their next revisions need
        // not. Do not promote either before asking which source applies.
        prior.application = None;
        second.application = None;
        self.ask_batch(prior, second, turns)
    }

    fn ask_batch(
        &mut self,
        prior: Distribution,
        second: Distribution,
        turns: &[&str],
    ) -> Option<Reply> {
        let label = prior.groups.2.text(turns)?;
        let mut reply = Reply::new(
            Kind::Clarify,
            format!(
                "Which batch do you mean, {} {label} or {} {label}?",
                prior.groups.1, second.groups.1
            ),
        );
        reply.batches = Some(Box::new([prior.clone(), second.clone()]));
        self.current = Some(prior);
        self.alternative = Some(second);
        self.paused = false;
        Some(reply)
    }
}

impl Distribution {
    fn needs_object(&self) -> bool {
        self.question_action.is_some() && self.attachment == Attachment::Characteristic
    }

    fn answer(&mut self, turns: &[&str], budget: usize) -> Option<Reply> {
        let (amount, qty, unit) = self.groups;
        if self.question_action.is_some()
            && let Attachment::Group(choice) = self.attachment
        {
            self.application = None;
            let mut reply = Reply::new(
                Kind::Observe,
                format!(
                    "You identified the {}. I can't tell how many {} were involved in the action.",
                    unit.text(turns)?,
                    self.items.first.text(turns)?
                ),
            );
            reply.selected_by = Some(choice);
            return Some(reply);
        }
        if self.needs_object() {
            self.application = None;
            return Some(Reply::new(
                Kind::Clarify,
                format!(
                    "When you say “{}”, do you mean the {} or the {}?",
                    self.predicate.span.text(turns)?,
                    unit.text(turns)?,
                    self.items.first.text(turns)?
                ),
            ));
        }
        let rate = Rate {
            units: [self.group.first, self.items.first],
            mentions: [&self.group, &self.items],
            factors: [qty, self.per_group, 1],
            boundary: self.group.amount,
        };
        let requested = self.requested?;
        let answer = rate.check(
            budget,
            amount,
            unit,
            |s| s == self.group.first,
            |s| same(s, requested, turns),
        )?;
        let text = if let Attachment::Located(location) = self.attachment
            && self.question_action.is_some()
        {
            format!(
                "If the {} {} {} each {} were the contents, that's {} {} across {} {}.",
                self.per_group,
                self.items.first.text(turns)?,
                location.text(turns)?,
                self.group.first.text(turns)?,
                answer.value,
                self.items.first.text(turns)?,
                qty,
                unit.text(turns)?
            )
        } else {
            format!(
                "That comes to {} {}. I used {} {} with {} each.",
                answer.value,
                self.items.first.text(turns)?,
                qty,
                unit.text(turns)?,
                self.per_group
            )
        };
        self.application = Some(answer);
        Some(Reply::new(Kind::Answer, text))
    }
    fn read(
        turns: &[&str],
        old: Option<Self>,
        r: &Resources,
        lex: &Predicates,
        budget: usize,
        head: Head,
    ) -> Option<Reply> {
        let turn = turns.len().checked_sub(1)?;
        let raw = turns[turn].trim_end();
        let stem = raw.strip_suffix('?').unwrap_or(raw);
        if unsupported_literal(raw)
            || !stem
                .chars()
                .all(|c| c.is_alphanumeric() || c.is_whitespace() || matches!(c, '.' | ',' | ':'))
        {
            return None;
        }
        let mut words = tokenize(turn, stem);
        if words.len() > 48 || words.is_empty() {
            return None;
        }
        let reader = Reader {
            turns,
            r,
            lex,
            head,
        };
        let mut numbers = vec![];
        let mut proof = vec![];
        for t in &mut words {
            if !t.digit && !t.word || r.negative(t).is_some() {
                return None;
            }
            if let Some((value, code)) = lex.numbers.lookup(&t.key) {
                proof.push((t.span, reader.role(t, Role::Cardinal)?));
                numbers.push((t.span, value, code));
                t.key = value.to_string();
                t.digit = true;
                t.word = false;
            }
        }
        // Locate the question with independent EWT edges, before any
        // punctuation split. Require a unique candidate and full coverage.
        let mut queries = words.windows(2).enumerate().filter(|(_, w)| {
            r.cues.degrees.contains_key(&w[0].key)
                && r.cues.question_modifiers.contains_key(&w[1].key)
        });
        let at = queries.next().map_or(words.len(), |(i, _)| i);
        if queries.next().is_some() {
            return None;
        }
        let (facts, request) = words.split_at(at);
        let mut d = if facts.is_empty() {
            old?
        } else {
            reader.propose(facts, old)?
        };
        d.grammar.extend(proof);
        d.numbers.extend(numbers);
        d.requested = None;
        d.question_action = None;
        d.application = None;
        d.scores = None;
        let mut reply = if request.is_empty() {
            if raw.ends_with('?') {
                return None;
            }
            Reply::new(
                Kind::Observe,
                "I'll keep that distribution for your next question.",
            )
        } else {
            reader.question(request, &mut d)?;
            d.answer(turns, budget)?
        };
        reply.placement = Some(d);
        Some(reply)
    }

    pub(crate) fn json(&self, s: fn(Span) -> String) -> String {
        let grammar = self
            .grammar
            .iter()
            .map(|&(p, n)| format!("[{},{n}]", s(p)))
            .collect::<Vec<_>>()
            .join(",");
        let lexical = self
            .senses
            .iter()
            .map(|&(p, n)| format!(r#"[{},"{n}"]"#, s(p)))
            .collect::<Vec<_>>()
            .join(",");
        let numbers = self
            .numbers
            .iter()
            .map(|&(p, n, id)| format!(r#"[{},{n},"{id:08}-s"]"#, s(p)))
            .collect::<Vec<_>>()
            .join(",");
        let attachment = match self.attachment {
            Attachment::Direct => r#"{"role":"direct"}"#.to_owned(),
            Attachment::Characteristic => r#"{"role":"characteristic"}"#.to_owned(),
            Attachment::Located(at) => format!(r#"{{"role":"located","by":{}}}"#, s(at)),
            Attachment::Group(at) => format!(r#"{{"role":"group","by":{}}}"#, s(at)),
            Attachment::Confirmed(at) => format!(r#"{{"role":"confirmed","by":{}}}"#, s(at)),
        };
        let verb = |w: Witness| format!(r#"[{},"{:08}-v"]"#, s(w.span), w.synset);
        format!(
            concat!(
                r#"{{"actor":{},"action":{},"groups":[{},{},{}],"group":{},"items":{},"per_group":{},"#,
                r#""requested":{},"question_action":{},"scores":{},"grammar":[{}],"lexical":[{}],"numbers":[{}],"#,
                r#""attachment":{},"batch_choice":{},"replacement":{},"application":{}}}"#
            ),
            s(self.actor),
            verb(self.predicate),
            s(self.groups.0),
            self.groups.1,
            s(self.groups.2),
            terms::nominal_json(&self.group, s),
            terms::nominal_json(&self.items, s),
            self.per_group,
            self.requested.map_or("null".into(), s),
            self.question_action.map_or("null".into(), verb),
            self.scores.map_or("null".into(), |v| format!("{v:?}")),
            grammar,
            lexical,
            numbers,
            attachment,
            self.batch_choice.map_or("null".into(), s),
            self.replacement
                .map_or("null".into(), |(cue, amount, action)| format!(
                    "[{},{},{}]",
                    s(cue),
                    s(amount),
                    verb(action)
                )),
            terms::application_json(&self.application, s)
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    #[ignore = "requires pinned EWT and OEWN"]
    fn compare_frozen_heads() {
        use std::{fs, path::Path};
        let root = Path::new(env!("CARGO_MANIFEST_DIR"));
        let pin = crate::grammar::EWT_TRAIN_PIN;
        let data = fs::read_to_string(root.join("../..").join(pin.source)).unwrap();
        let r = Resources::from_pinned_conllu(pin, &data).unwrap();
        let lex = Predicates::load(&root.join("target/release/ordinary-senses-v5.tsv")).unwrap();
        // One raw message per line, blank line between histories.
        let sample = "I packed 9 trays with 6 glippets on each tray. How many glippets did I pack?\nI packed 7 glippets on each tray instead. How many glippets?";
        let eval = |raw: &str, head, budget| {
            let mut turns = Vec::new();
            let mut prev = None;
            let mut answers = vec![];
            for text in raw.lines() {
                if text.is_empty() {
                    turns.clear();
                    prev = None;
                    continue;
                }
                turns.push(text);
                prev = Distribution::read(&turns, prev, &r, &lex, budget, head)
                    .and_then(|x| x.placement);
                answers.push(
                    prev.as_ref()
                        .and_then(|d| d.application.as_ref().map(|a| a.value))
                        .unwrap_or(0),
                );
            }
            answers
        };
        assert_eq!(eval(sample, Head::Joint, 2), [54, 63]);
        assert_eq!(eval(sample, Head::Joint, 0), [0, 0]);
        assert_eq!(eval(sample, Head::Structural, 2), [0, 0]);
        assert_eq!(eval(sample, Head::Repeat, 2), [54, 63]);
        if let Some(path) = std::env::var_os("COROLLARY_DISTRIBUTION_PROBE") {
            let raw = fs::read_to_string(path).unwrap();
            for head in [
                Head::Structural,
                Head::Repeat,
                Head::Seed(0),
                Head::Seed(1),
                Head::Seed(2),
                Head::Joint,
            ] {
                for b in [0, 2] {
                    println!("probe {head:?} {b} {:?}", eval(&raw, head, b));
                }
            }
        }
    }
}
