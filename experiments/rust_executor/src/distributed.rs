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

mod complement;
mod counted;
pub use complement::{Contents, ObjectChoice};
pub use counted::CountedArguments;

// A quantity associated with a container need not describe an
// object of the action. Keep that distinction through follow-ups.
#[derive(Clone, Debug, PartialEq, Eq)]
pub enum Attachment {
    Direct,
    Located(Span),
    Characteristic,
    PossibleContents(Contents),
    Confirmed(Span),
    Group(Span),
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Distribution {
    pub arguments: Option<CountedArguments>,
    pub attachment: Attachment,
    /// Spatial relation independent of which object the action took.
    pub location: Option<Span>,
    pub batch_choice: Option<Span>,
    /// Absent for an existential count. Never inferred from the question.
    pub actor: Option<Span>,
    pub units: [Span; 2],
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
    a.text(turns).zip(b.text(turns)).is_some_and(|(x, y)| {
        x.split_whitespace()
            .map(str::to_lowercase)
            .eq(y.split_whitespace().map(str::to_lowercase))
    })
}

fn extent(tokens: &[Token], turns: &[&str]) -> Option<Span> {
    if !(1..=2).contains(&tokens.len()) || tokens.iter().any(|t| !t.word) {
        return None;
    }
    let span = Span {
        end: tokens.last()?.span.end,
        ..tokens.first()?.span
    };
    let words = span.text(turns)?;
    (words
        .chars()
        .all(|c| c.is_alphabetic() || c.is_whitespace())
        && words.split_whitespace().count() == tokens.len())
    .then_some(span)
}

// A bare category and a qualified subset do not give independent
// scopes for a later question about the category as a whole.
fn overlaps(a: &Distribution, b: &Distribution, turns: &[&str]) -> bool {
    let head = |d: &Distribution| {
        d.units[1]
            .text(turns)?
            .split_whitespace()
            .last()
            .map(str::to_lowercase)
    };
    (a.units[1] == a.items.first) != (b.units[1] == b.items.first) && head(a) == head(b)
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
        let [degree, modifier, ..] = q else {
            return None;
        };
        let cues = &self.r.cues;
        d.grammar
            .push((degree.span, *cues.degrees.get(&degree.key)?));
        d.grammar
            .push((modifier.span, *cues.question_modifiers.get(&modifier.key)?));
        d.senses
            .push((modifier.span, self.lex.lexical(&modifier.key, QUANTITY)?));
        let width = if d.units[1] == d.items.first { 1 } else { 2 };
        let words = q.get(2..2 + width)?;
        let requested = extent(words, self.turns)?;
        if !same(d.units[1], requested, self.turns) {
            return None;
        }
        d.requested = Some(requested);
        if self.head != Head::Structural {
            let keys = q.iter().map(|t| t.key.as_str()).collect::<Vec<_>>();
            d.scores = Some(cues.reader.scores(&keys, 1 + width));
        }
        let mut nominal = Default::default();
        if terms::nominal(words, self.r, self.lex, &mut nominal).is_none() {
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
            terms::modifier_supported(words, self.r, self.lex, &mut nominal)?;
        }
        d.items.support = nominal;
        let rest = &q[2 + width..];
        let mut tail = rest;
        if let Some((word, before)) = rest.split_last()
            && let Some(id) = self.lex.lexical(&word.key, TOTAL)
        {
            tail = before;
            d.senses.push((word.span, id));
        }
        match tail {
            [] => {}
            [cop, ex]
                if cues
                    .counted_subjects
                    .contains_key(&(ex.key.clone(), cop.key.clone())) =>
            {
                let [a, b, _, _] = cues.counted_subjects[&(ex.key.clone(), cop.key.clone())];
                if d.arguments.is_some() {
                    d.grammar.push((cop.span, self.r.present(cop)?));
                } else if d.actor.is_none() && !same(d.predicate.span, cop.span, self.turns) {
                    return None;
                }
                d.grammar.extend([(ex.span, a), (cop.span, b)]);
            }
            [cop, pron] => {
                d.grammar.push((cop.span, self.role(cop, Role::Copula)?));
                d.grammar
                    .push((pron.span, self.role(pron, Role::Demonstrative)?));
            }
            [aux, subject @ .., verb] if d.arguments.is_some() => {
                let subject = match subject {
                    [det, rest @ ..] if cues.definite.contains_key(&det.key) => {
                        d.grammar.push((det.span, cues.definite[&det.key]));
                        rest
                    }
                    _ => subject,
                };
                let groups = extent(subject, self.turns)?;
                if !same(groups, d.groups.2, self.turns) {
                    return None;
                }
                let form = d.predicate.span.text(self.turns)?.to_lowercase();
                let line = cues.arguments.verb(&form, &verb.key, false).or_else(|| {
                    if form != verb.key {
                        return None;
                    }
                    Some(cues.frames.transitive(&form, false)?[3])
                })?;
                let action = self.lex.inventory(verb)?;
                if action.synset != d.predicate.synset {
                    return None;
                }
                d.grammar.extend([
                    (aux.span, self.role(aux, Role::PresentAux)?),
                    (verb.span, line),
                ]);
                d.question_action = Some(action);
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
                self.actor(subject, Some(d.actor?), &mut d.grammar)?;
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

    // End is the first token governed by another constituent. The
    // optional edge score is evidence about an internal attachment.
    fn nominal(&self, body: &[Token], at: usize, end: usize, raw: &str) -> Option<(Nominal, Span)> {
        let words = body.get(at + 1..end)?;
        if !(1..=2).contains(&words.len())
            || words
                .iter()
                .any(|t| !t.word || self.r.usage(t).caution_line.is_some())
        {
            return None;
        }
        let mut n = Nominal::new(body, at, raw, self.r)?;
        let unit = if words.len() == 2 {
            terms::modifier_supported(words, self.r, self.lex, &mut n.support)?;
            n.pair?
        } else {
            n.first
        };
        Some((n, unit))
    }

    fn plural(&self, body: &[Token], at: usize, end: usize, group: &mut Nominal) -> Option<()> {
        let words = body.get(at + 1..end)?;
        let token = words.last()?;
        let mut support = Default::default();
        if terms::nominal(words, self.r, self.lex, &mut support).is_some() {
            group.support = support;
            return Some(());
        }
        // The independent distributive narrows this to a count.
        // Reject conflicts instead of choosing among plural roots.
        if !self.r.units(token, &[]).attested_plural_lemmas.is_empty() || token.key.len() > 96 {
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
        if let Some(mut d) = self.inventory(body, change, old.as_ref()) {
            d.senses.extend(senses);
            return Some(d);
        }
        if old.as_ref().is_some_and(|d| d.arguments.is_some()) {
            return None;
        }
        // Identify the two count phrases by their case edges before
        // attributing a predicate or selecting an actor. The short and
        // extended readings remain proposals until Rate::check.
        let mut counts = body
            .iter()
            .enumerate()
            .filter_map(|(i, t)| t.digit.then_some(i));
        let first = counts.next()?;
        let second = counts.next();
        if counts.next().is_some()
            || second.is_none() != old.is_some()
            || old.is_some() != change.is_some()
        {
            return None;
        }
        let raw = self.turns[body[first].span.turn];
        let mut markers = body.iter().enumerate().filter_map(|(i, w)| {
            let class = if i + 1 == body.len() {
                crate::predicates::INDIVIDUAL
            } else {
                DISTRIBUTIVE
            };
            Some((i, self.lex.lexical(&w.key, class)?))
        });
        let (m, code) = markers.next()?;
        if markers.next().is_some() || m <= first {
            return None;
        }
        senses.push((body[m].span, code));
        let mut attachment = Attachment::Direct;
        // A partitive contains its own number. In the other order
        // the first count is the set and the second its contents.
        let partitive = second.is_some_and(|i| m < i);
        let (set, out, item_end) = match second {
            Some(i) if partitive => (Some(i), first, m - 1),
            Some(i) => {
                let connector = &body[i - 1];
                proof.push((connector.span, self.r.cues.characteristic(&connector.key)?));
                attachment = Attachment::Characteristic;
                (Some(first), i, if m + 1 == body.len() { m } else { m - 1 })
            }
            None => (None, first, m - 1),
        };
        let (items, item_span) = self.nominal(body, out, item_end, raw)?;
        let item_head = &body[item_end - 1];
        if self
            .r
            .usage(item_head)
            .tags
            .is_some_and(|e| e.tags().keys().all(|t| t.closed_class()))
        {
            return None;
        }
        let (groups, source) = if let Some(i) = set {
            let end = if partitive {
                body.len()
            } else {
                out.checked_sub(1)?
            };
            let (nominal, span) = self.nominal(body, i, end, raw)?;
            (
                (body[i].span, body[i].key.parse().ok()?, span),
                Some((nominal, end)),
            )
        } else {
            (old.as_ref()?.groups, None)
        };
        if groups.1 == 0 {
            return None;
        }
        let mut relation = None;
        let (group, group_span) = if m + 1 == body.len() {
            let (mut noun, end) = source?;
            self.plural(body, first, end, &mut noun)?;
            (noun, groups.2)
        } else {
            let location = &body[m - 1];
            relation = Some(location.span);
            proof.extend(
                self.r
                    .cues
                    .location(&location.key)?
                    .map(|line| (location.span, line)),
            );
            proof.push((body[m].span, *self.r.cues.universal.get(&body[m].key)?));
            if partitive {
                let anchor = body.get(m + 1)?;
                proof.push((anchor.span, self.r.cues.partitive(&anchor.key)?));
                let mut i = m + 2;
                if let Some(&line) = self.r.cues.definite.get(&body.get(i)?.key) {
                    proof.push((body[i].span, line));
                    i += 1;
                }
                if Some(i) != set {
                    return None;
                }
                let (mut noun, end) = source?;
                self.plural(body, i, end, &mut noun)?;
                (noun, groups.2)
            } else {
                if set.is_some() {
                    attachment = Attachment::Located(location.span);
                }
                let (mut noun, span) = self.nominal(body, m, body.len(), raw)?;
                // Match head inflection separately from modifier identity.
                let previous = tokenize(groups.2.turn, self.turns[groups.2.turn]);
                let plural = previous.iter().find(|t| t.span.end == groups.2.end)?;
                let head = body.last()?;
                let before = |s: Span| -> Option<Vec<String>> {
                    let mut words = s
                        .text(self.turns)?
                        .split_whitespace()
                        .map(str::to_lowercase)
                        .collect::<Vec<_>>();
                    words.pop()?;
                    Some(words)
                };
                if before(groups.2)? != before(span)? {
                    return None;
                }
                let lookup = self.r.units(plural, &[&head.key]);
                let witness = &lookup.proposals[lookup.selected?];
                noun.support.lines.extend(
                    witness
                        .exact
                        .iter()
                        .take(2)
                        .map(|x| x.line)
                        .chain(witness.independent_examples.iter().map(|x| x.address.line)),
                );
                noun.support.head = self.lex.noun(&head.key);
                (noun, span)
            }
        };
        if same(item_span, group_span, self.turns)
            || same(item_span, groups.2, self.turns)
            || groups
                .2
                .text(self.turns)?
                .split_whitespace()
                .last()?
                .to_lowercase()
                == item_head.key
        {
            return None;
        }
        let per_group = body[out].key.parse().ok()?;
        if per_group == 0 {
            return None;
        }
        let predicate_at = first.checked_sub(1)?;
        let verb = &body[predicate_at];
        let (actor, action) = if let [ex, v] = &body[..first]
            && let Some(&[expl, finite, num, subj]) = self
                .r
                .cues
                .counted_subjects
                .get(&(ex.key.clone(), v.key.clone()))
        {
            if attachment != Attachment::Direct {
                return None;
            }
            proof.extend([
                (ex.span, expl),
                (v.span, finite),
                (items.amount, num),
                (item_span, subj),
            ]);
            (None, self.lex.copula(v)?)
        } else {
            let action = self.lex.sense(verb, &[FILLING, PLACEMENT])?;
            if attachment != Attachment::Direct && !FILLING.contains(&action.synset) {
                return None;
            }
            let actor = self.actor(
                &body[..predicate_at],
                old.as_ref().and_then(|d| d.actor),
                &mut proof,
            )?;
            (Some(actor), action)
        };
        let mut d = if let Some(mut prior) = old {
            if prior.actor.is_some() != actor.is_some()
                || prior.predicate.synset != action.synset
                || !same(prior.predicate.span, action.span, self.turns)
                || !same(prior.units[1], item_span, self.turns)
            {
                return None;
            }
            prior.replacement = Some((change?, prior.items.amount, prior.predicate));
            // An explicit correction can supply a new direct object and
            // location. Only the number of groups is borrowed.
            prior.location = relation;
            prior.attachment = attachment;
            prior.group = group;
            prior.predicate = action;
            prior.per_group = per_group;
            prior.items = items;
            prior.units = [group_span, item_span];
            prior
        } else {
            Distribution {
                arguments: None,
                attachment,
                location: relation,
                batch_choice: None,
                units: [group_span, item_span],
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
        if d.attachment == Attachment::Characteristic
            && let Some(evidence) = self.compatible_contents(body, &d, out)
        {
            d.attachment = Attachment::PossibleContents(evidence);
        }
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
    others: Vec<Distribution>,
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
        if !active {
            self.others.clear();
        }
        self.interrupt();
        let head = match lex.policy {
            Policy::Joint => Head::Joint,
            Policy::Structural => Head::Structural,
            _ => return None,
        };
        if let Some(other) = &self.alternative {
            if !active {
                // A bare reply cannot reopen a suspended dispute. An
                // independent full statement can start a different topic.
                let fresh = Distribution::read(turns, None, r, lex, budget, head)?;
                let subject = fresh.placement.as_ref()?;
                if same(subject.units[1], other.units[1], turns) || overlaps(subject, other, turns)
                {
                    return None;
                }
                self.current = fresh.placement.clone();
                self.alternative = None;
                self.paused = false;
                return Some(fresh);
            }
            if !terms::plain(raw) || unsupported_literal(raw) {
                return None;
            }
            let words = tokenize(turn, raw);
            // Naming an object common to both readings cannot select
            // a batch. Nor does it justify discarding those readings.
            if let Some(t) = extent(&words, turns)
                && let Some(current) = &self.current
                && (same(t, current.units[1], turns) || same(t, current.groups.2, turns))
            {
                return self.ask_batch(current.clone(), other.clone(), turns);
            }
            let [n, units @ ..] = words.as_slice() else {
                return None;
            };
            let unit = extent(units, turns)?;
            let mut numeral = None;
            let count = if n.digit {
                n.key.parse::<u64>().ok()?
            } else {
                let (value, code) = lex.numbers.lookup(&n.key)?;
                let line = r.cues.arguments.line(&n.key, Role::Cardinal)?;
                numeral = Some((value, code, line));
                value
            };
            let by_rate = self.current.as_ref()?.groups.1 == other.groups.1;
            let mut matching = [self.current.as_ref()?, other].into_iter().filter(|p| {
                if by_rate {
                    p.per_group == count && same(unit, p.units[1], turns)
                } else {
                    p.groups.1 == count && same(unit, p.groups.2, turns)
                }
            });
            let Some(mut selected) = matching.next().cloned() else {
                drop(matching);
                // A number with the right dimension but neither value
                // leaves both readings live. It doesn't create a third fact.
                let label = if by_rate {
                    other.units[1]
                } else {
                    other.groups.2
                };
                // A shared group count cannot separate different rates.
                let common =
                    by_rate && count == other.groups.1 && same(unit, other.groups.2, turns);
                if common || (count > 0 && same(unit, label, turns)) {
                    return self.ask_batch(self.current.clone()?, other.clone(), turns);
                }
                return None;
            };
            if matching.next().is_some() {
                return None;
            }
            drop(matching);
            if let Some((value, code, line)) = numeral {
                selected.grammar.push((n.span, line));
                selected.numbers.push((n.span, value, code));
            }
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
            && let Some(proposal) = self
                .current
                .as_ref()
                .filter(|d| d.needs_object() || (d.application.is_some() && d.offers_choice()))
            && terms::plain(raw)
            && !unsupported_literal(raw)
            && let Some(choice) = extent(&tokenize(turn, raw), turns)
        {
            let group = same(choice, proposal.groups.2, turns);
            if group || same(choice, proposal.units[1], turns) {
                let mut selected = proposal.clone();
                if let Attachment::PossibleContents(ref mut support) = selected.attachment {
                    support.selection = Some(if group {
                        ObjectChoice::Container(choice)
                    } else {
                        ObjectChoice::Item(choice)
                    });
                } else {
                    selected.attachment = if group {
                        Attachment::Group(choice)
                    } else {
                        Attachment::Confirmed(choice)
                    };
                }
                let mut reply = selected.answer(turns, budget)?;
                reply.selected_by = Some(choice);
                self.current = Some(selected.clone());
                self.paused = false;
                reply.placement = Some(selected);
                return Some(reply);
            }
        }
        // Resolve follow-ups only against an active source. Different
        // complete item names discriminate without picking the last turn.
        if active {
            let matches = |old: &Distribution| {
                Distribution::read(turns, Some(old.clone()), r, lex, budget, head)
            };
            if let Some(reply) = self.current.as_ref().and_then(matches) {
                self.current = reply.placement.clone();
                self.paused = false;
                return Some(reply);
            }
            let mut matching = self
                .others
                .iter()
                .enumerate()
                .filter_map(|(i, old)| Some((i, matches(old)?)));
            if let Some((i, reply)) = matching.next() {
                if matching.next().is_some() {
                    return None;
                }
                drop(matching);
                self.others[i] = self.current.replace(reply.placement.clone()?)?;
                self.paused = false;
                return Some(reply);
            }
        }
        let mut fresh = Distribution::read(turns, None, r, lex, budget, head)?;
        let mut second = fresh.placement.take()?;
        let same_item = |d: &Distribution| same(d.units[1], second.units[1], turns);
        let Some(mut prior) = self.current.clone() else {
            self.current = Some(second.clone());
            self.paused = false;
            fresh.placement = Some(second);
            return Some(fresh);
        };
        if overlaps(&prior, &second, turns)
            || self.others.iter().any(|d| overlaps(d, &second, turns))
        {
            return None;
        }
        let mut previous = None;
        if !same_item(&prior) {
            if let Some(i) = self.others.iter().position(same_item) {
                previous = Some(i);
                prior = self.others[i].clone();
            } else {
                // Once an unparsed turn could have changed any archived
                // premise, don't let a fresh subject revive those premises.
                if active {
                    self.others.push(prior);
                } else {
                    self.others.clear();
                }
                self.current = Some(second.clone());
                self.paused = false;
                fresh.placement = Some(second);
                return Some(fresh);
            }
        }
        if !prior.same_scope(&second, turns) {
            return None;
        }
        if prior.groups.1 == second.groups.1 && prior.per_group == second.per_group {
            // A repeated premise cannot overwrite an earlier choice
            // of the object, even when the two totals coincide.
            let compatible = match (&prior.attachment, &second.attachment) {
                (Attachment::Located(a), Attachment::Located(b)) => same(*a, *b, turns),
                (Attachment::PossibleContents(a), Attachment::PossibleContents(b)) => {
                    a.selection.is_none() && b.selection.is_none() && same(a.case, b.case, turns)
                }
                (a, b) => a == b,
            };
            if !compatible {
                return None;
            }
            if !active {
                self.others.clear();
            } else if let Some(i) = previous {
                self.others[i] = self.current.clone()?;
            }
            self.current = Some(second.clone());
            self.paused = false;
            fresh.placement = Some(second);
            return Some(fresh);
        }
        let query = second.requested?;
        let tokens = tokenize(turn, raw);
        let start = tokens
            .iter()
            .position(|t| t.span.start == query.start)?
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
        if let Some(i) = previous {
            self.others[i] = self.current.clone()?;
        }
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
            if prior.groups.1 == second.groups.1 {
                let unit = prior.units[1].text(turns)?;
                format!(
                    "Which count per group should I use, {} {unit} or {} {unit}?",
                    prior.per_group, second.per_group
                )
            } else {
                format!(
                    "Which batch do you mean, {} {label} or {} {label}?",
                    prior.groups.1, second.groups.1
                )
            },
        );
        reply.batches = Some(Box::new([prior.clone(), second.clone()]));
        self.current = Some(prior);
        self.alternative = Some(second);
        self.paused = false;
        Some(reply)
    }
}

impl Distribution {
    /// Analyze a single independent message with the session's readers.
    /// Applications are conditional. For history and competing reports
    /// use Session::reply. No facts or state are supplied or committed.
    pub fn from_turn(raw: &str, resources: &Resources, predicates: &Predicates) -> Option<Self> {
        if raw.chars().count() > 600 || raw.chars().any(char::is_control) {
            return None;
        }
        let head = match predicates.policy {
            Policy::Joint => Head::Joint,
            Policy::Structural => Head::Structural,
            _ => return None,
        };
        Self::read(&[raw], None, resources, predicates, 2, head)?.placement
    }

    fn same_scope(&self, other: &Self, turns: &[&str]) -> bool {
        let compatible = |a, b| match (a, b) {
            (None, None) => true,
            (Some(x), Some(y)) => same(x, y, turns),
            _ => false,
        };
        // Counts on a bag and in a bag can coexist. Neither
        // reading covers the other or an unqualified total.
        let host = |d: &Self| {
            d.arguments
                .as_ref()
                .map(|a| a.adjunct_host == Some(a.subject))
        };
        host(self) == host(other)
            && compatible(self.actor, other.actor)
            && compatible(self.location, other.location)
            && same(self.groups.2, other.groups.2, turns)
            && same(self.predicate.span, other.predicate.span, turns)
    }
    fn provisional(&self) -> bool {
        matches!(&self.attachment,Attachment::PossibleContents(c) if c.selection.is_none())
    }

    // A bare noun can answer an explicit invitation on the last
    // active action turn only. A plain count issues no such offer.
    fn offers_choice(&self) -> bool {
        self.question_action.is_some() && self.provisional()
    }

    fn needs_object(&self) -> bool {
        self.question_action.is_some() && self.attachment == Attachment::Characteristic
    }

    fn answer(&mut self, turns: &[&str], budget: usize) -> Option<Reply> {
        let (amount, qty, unit) = self.groups;
        let container = match &self.attachment {
            Attachment::Group(at) => Some(*at),
            Attachment::PossibleContents(Contents {
                selection: Some(ObjectChoice::Container(at)),
                ..
            }) => Some(*at),
            _ => None,
        };
        if self.question_action.is_some()
            && let Some(choice) = container
        {
            self.application = None;
            let mut reply = Reply::new(
                Kind::Observe,
                format!(
                    "You identified the {}. I can't tell how many {} were involved in the action.",
                    unit.text(turns)?,
                    self.units[1].text(turns)?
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
                    self.units[1].text(turns)?
                ),
            ));
        }
        let rate = Rate {
            units: self.units,
            mentions: [&self.group, &self.items],
            factors: [qty, self.per_group, 1],
            boundary: self.group.amount,
        };
        let requested = self.requested?;
        if let Some(links) = self.arguments.as_mut() {
            links.requests = links.verify(turns, self.items.amount, requested, budget.min(1))?;
        }
        let answer = rate.check(
            budget,
            amount,
            unit,
            |s| s == self.units[0],
            |s| same(s, requested, turns),
        )?;
        let text = if self.arguments.is_some() {
            format!(
                "If those are actual counts and nothing is counted twice, that comes to {} {}. I used {} per group across {} {}.",
                answer.value,
                self.units[1].text(turns)?,
                self.per_group,
                qty,
                unit.text(turns)?
            )
        } else if self.provisional() {
            let offer = if self.offers_choice() {
                format!(
                    " To confirm what “{}” refers to, reply “{}” or “{}”.",
                    self.predicate.span.text(turns)?,
                    unit.text(turns)?,
                    self.units[1].text(turns)?
                )
            } else {
                String::new()
            };
            format!(
                "If the {} were the contents, that comes to {} {}. I used {} per group across {} {}.{offer}",
                self.units[1].text(turns)?,
                answer.value,
                self.units[1].text(turns)?,
                self.per_group,
                qty,
                unit.text(turns)?
            )
        } else if let Attachment::Located(location) = self.attachment
            && self.question_action.is_some()
        {
            format!(
                "If the {} {} {} each {} were the contents, that's {} {} across {} {}.",
                self.per_group,
                self.units[1].text(turns)?,
                location.text(turns)?,
                self.units[0].text(turns)?,
                answer.value,
                self.units[1].text(turns)?,
                qty,
                unit.text(turns)?
            )
        } else {
            format!(
                "That comes to {} {}. I used {} {} with {} each.",
                answer.value,
                self.units[1].text(turns)?,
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
            Attachment::PossibleContents(ref evidence) => evidence.json(s),
            Attachment::Characteristic => r#"{"role":"characteristic"}"#.to_owned(),
            Attachment::Located(at) => format!(r#"{{"role":"located","by":{}}}"#, s(at)),
            Attachment::Group(at) => format!(r#"{{"role":"group","by":{}}}"#, s(at)),
            Attachment::Confirmed(at) => format!(r#"{{"role":"confirmed","by":{}}}"#, s(at)),
        };
        let verb = |w: Witness| format!(r#"[{},"{:08}-v"]"#, s(w.span), w.synset);
        format!(
            concat!(
                r#"{{"actor":{},"units":[{},{}],"predicate":{},"action":{},"groups":[{},{},{}],"group":{},"items":{},"per_group":{},"#,
                r#""requested":{},"question_action":{},"scores":{},"grammar":[{}],"lexical":[{}],"numbers":[{}],"#,
                r#""attachment":{},"location":{},"batch_choice":{},"replacement":{},"application":{}{}}}"#
            ),
            self.actor.map_or("null".into(), s),
            s(self.units[0]),
            s(self.units[1]),
            verb(self.predicate),
            self.actor.map_or("null".into(), |_| verb(self.predicate)),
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
            self.location.map_or("null".into(), s),
            self.batch_choice.map_or("null".into(), s),
            self.replacement
                .map_or("null".into(), |(cue, amount, action)| format!(
                    "[{},{},{}]",
                    s(cue),
                    s(amount),
                    verb(action)
                )),
            terms::application_json(&self.application, s),
            self.arguments
                .as_ref()
                .map_or_else(String::new, |a| a.json(s))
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
        let lex = Predicates::load(&root.join("target/release/ordinary-senses-v7.tsv")).unwrap();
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

#[cfg(test)]
mod nominal_controls {
    use super::*;
    use crate::session::Session;

    // Conditional diagnostic. Hold the delivered question, prior
    // selection and both support checks fixed. Could one proposal per
    // mention have preserved the very same two source spans?
    fn picks(n: &Nominal) -> [Span; 7] {
        let first = n.first;
        let Some(pair) = n.pair else {
            return [first; 7];
        };
        let [base, x, y, z] = n.edge.unwrap_or_default();
        let choose = |v| if v >= 5000 { pair } else { first };
        [
            first,
            pair,
            choose(base),
            choose(x),
            choose(y),
            choose(z),
            if [x, y, z].iter().filter(|&&v| v >= 5000).count() >= 2 {
                pair
            } else {
                first
            },
        ]
    }

    #[test]
    #[ignore = "requires pinned EWT and ordinary OEWN data"]
    fn preserve_both_sources() {
        use std::{fs, path::Path};
        let root = Path::new(env!("CARGO_MANIFEST_DIR"));
        let pin = crate::grammar::EWT_TRAIN_PIN;
        let data = fs::read_to_string(root.join("../..").join(pin.source)).unwrap();
        let r = Resources::from_pinned_conllu(pin, &data).unwrap();
        let p = Predicates::load(&root.join("target/release/ordinary-senses-v7.tsv")).unwrap();
        let file = std::env::var_os("COROLLARY_NOMINAL_PROBE");
        let raw = file
            .as_ref()
            .map(|path| fs::read_to_string(path).unwrap())
            .unwrap_or_else(|| {
                "I placed 7 enamel badges in each of 12 lunch bags. How many enamel badges?".into()
            });
        let mut session = Session::new(&r, &p);
        let mut turns = vec![];
        let mut counts = [0usize; 10];
        let mut n = 0;
        for (i, line) in raw.lines().enumerate() {
            if line.is_empty() {
                turns.clear();
                session = Session::new(&r, &p);
                continue;
            }
            turns.push(line);
            let reply = session.reply(line).unwrap();
            if reply.kind != Kind::Answer {
                continue;
            }
            let Some(mut d) = reply.placement else {
                continue;
            };
            n += 1;
            let mut accepted = [false; 10];
            let a = picks(&d.group);
            let b = picks(&d.items);
            for j in 0..7 {
                accepted[j] = [a[j], b[j]] == d.units;
            }
            let original = d.application.take().unwrap();
            for budget in 0..=2 {
                let mut proposed = d.clone();
                accepted[7 + budget] = proposed.answer(&turns, budget).is_some()
                    && proposed
                        .application
                        .as_ref()
                        .is_some_and(|a| a.value == original.value);
                proposed = d.clone();
                proposed.group.edge = None;
                proposed.items.edge = None;
                let without = proposed.answer(&turns, budget).is_some()
                    && proposed
                        .application
                        .as_ref()
                        .is_some_and(|a| a.value == original.value);
                assert_eq!(accepted[7 + budget], without);
            }
            assert!(accepted[9]);
            for (count, hit) in counts.iter_mut().zip(accepted) {
                *count += usize::from(hit);
            }
            println!("unit-row {i} {:?}", accepted.map(u8::from));
        }
        println!("unit-summary {n} {counts:?}");
        if file.is_none() {
            assert_eq!(counts, [0, 1, 0, 0, 0, 0, 0, 0, 0, 1]);
        }
    }
}
