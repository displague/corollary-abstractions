//! A reported count can support a later question without a rate.
//! Preserve the event, its source and the complete restriction on the place.
use super::*;
use crate::adjudication::{self, Binding, Branch, Hypothesis, Revision, Specialist};
use crate::terms::Witnesses;
mod actions;
pub use actions::{Action, Member};
mod groups;
mod local;
pub use local::Local;
mod learned;
pub use groups::GroupQuery;
mod paired;
mod references;
mod revisit;
pub use learned::Link;
pub use paired::Pair;
pub use revisit::Recheck;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct ObservedCount {
    pub predicate: Span,
    pub actor: Option<Span>,
    pub placement: Option<Witness>,
    pub amount: Span,
    pub value: u64,
    pub unit: Span,
    pub place: Span,
    pub restriction: Option<Span>,
    pub inherited: Option<Span>,
    pub grammar: Vec<(Span, usize)>,
    pub noun: Witnesses,
}

#[derive(Clone, Default, PartialEq, Eq)]
pub struct Observations {
    pub group_query: Option<GroupQuery>,
    pub links: Vec<Link>,
    pub pairs: Vec<Pair>,
    pub counts: Vec<ObservedCount>,
    pub requested: Option<Span>,
    pub selector: Option<Span>,
    pub surviving: Vec<usize>,
    pub excluded: Vec<usize>,
    pub checked: usize,
    pub revisions: usize,
    pub selected: Option<usize>,
    pub sum: Option<(Span, u64)>,
    /// Explicit local preference between two otherwise indistinguishable reports.
    pub preference: Option<(Span, usize, usize)>,
}

// Keep the published replay checksum when there are no learned edges.
impl std::fmt::Debug for Observations {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let mut view = f.debug_struct("Observations");
        if let Some(q) = &self.group_query {
            view.field("group_query", q);
        }
        view.field("counts", &self.counts);
        view.field("requested", &self.requested);
        view.field("selector", &self.selector);
        view.field("surviving", &self.surviving);
        view.field("excluded", &self.excluded);
        view.field("checked", &self.checked);
        view.field("revisions", &self.revisions);
        view.field("selected", &self.selected);
        view.field("sum", &self.sum);
        view.field("preference", &self.preference);
        if !self.links.is_empty() {
            view.field("links", &self.links);
        }
        if !self.pairs.is_empty() {
            view.field("pairs", &self.pairs);
        }
        view.finish()
    }
}

fn span(ts: &[Token]) -> Option<Span> {
    Some(Span {
        end: ts.last()?.span.end,
        ..ts.first()?.span
    })
}
type Proof = Vec<(Span, usize)>;

impl ObservedCount {
    fn full(&self) -> Span {
        Span {
            end: self.restriction.unwrap_or(self.place).end,
            ..self.place
        }
    }
}

impl Reader<'_> {
    // A place may occur on either side of the clause. A shared
    // head alone does not distinguish two shelves.
    fn site(&self, ts: &[Token], proof: &mut Proof) -> Option<Span> {
        self.site_as(ts, proof, false)
    }
    fn site_as(&self, ts: &[Token], proof: &mut Proof, compound: bool) -> Option<Span> {
        let [case, det, description @ ..] = ts else {
            return None;
        };
        let name = extent(description, self.turns)?;
        let noun = description.last()?;
        let lines = self.r.cues.locus(&case.key)?;
        let article = *self.r.cues.definite.get(&det.key)?;
        proof.extend([
            (case.span, lines[0]),
            (case.span, lines[1]),
            (det.span, article),
        ]);
        if let [adj, _] = description {
            if let Some([a, b]) = self.r.cues.adjective(&adj.key) {
                proof.extend([(adj.span, a), (adj.span, b)]);
            } else if compound {
                let uses = &self.r.cues.nominal_uses;
                if let Some(&[a, b]) = uses.compounds.get(&adj.key) {
                    proof.extend([(adj.span, a), (noun.span, b)]);
                } else {
                    // Keep the full address. A noun used as a location
                    // can restrict a place without establishing containment.
                    let line = *uses.location_nouns.get(&adj.key)?;
                    self.lex.noun(&adj.key)?;
                    let [a, b] = uses.compound_location?;
                    proof.extend([(adj.span, line), (adj.span, a), (noun.span, b)]);
                }
            } else {
                return None;
            }
        }
        if let Some(n) = self.r.observed_singular(&noun.key) {
            proof.push((noun.span, n));
        } else {
            self.lex.noun(&noun.key)?;
        }
        Some(Span {
            start: case.span.start,
            ..name
        })
    }

    fn requested_site(&self, words: &[Token]) -> Option<Span> {
        if !continuous(words, self.turns) {
            return None;
        }
        let i = words
            .iter()
            .enumerate()
            .skip(1)
            .find(|(_, w)| self.r.cues.locus(&w.key).is_some())
            .map(|(i, _)| i)
            .unwrap_or(words.len());
        self.site(&words[..i], &mut vec![])?;
        if i < words.len() {
            self.site(&words[i..], &mut vec![])?;
        }
        span(words)
    }

    fn counted_unit(&self, items: &[Token], noun: &mut Witnesses) -> Option<Span> {
        terms::nominal(items, self.r, self.lex, noun).or_else(|| {
            // With no lexical entry retain a local spelling only. Require
            // productive plural evidence. Do not pick a singular lemma.
            // No dictionary sense or relationship to any other spelling.
            let [t] = items else { return None };
            if !t.word
                || t.key.len() > 64
                || self.r.usage(t).tags.is_some()
                || self.lex.lexical(&t.key, DISTRIBUTIVE).is_some()
            {
                return None;
            }
            let prefixes = t.key.char_indices().skip(2).map(|(i, _)| &t.key[..i]);
            for prefix in prefixes {
                let lookup = self.r.units(t, &[prefix]);
                if let Some(i) = lookup.selected {
                    noun.lines.extend(
                        lookup.proposals[i]
                            .independent_examples
                            .iter()
                            .map(|x| x.address.line),
                    );
                }
            }
            if noun.lines.is_empty() {
                return None;
            }
            Some(t.span)
        })
    }

    fn clause_count(
        &self,
        ts: &[Token],
        shared: Option<(&ObservedCount, &Token)>,
    ) -> Option<ObservedCount> {
        let mut digits = ts.iter().enumerate().filter(|(_, t)| t.digit);
        let (at, number) = digits.next()?;
        if digits.next().is_some() {
            return None;
        }
        let value = number.key.parse::<u64>().ok().filter(|n| *n > 0)?;
        let mut grammar = vec![];
        let mut noun = Witnesses::default();
        let cues = &self.r.cues;
        let locations: Vec<_> = ts
            .iter()
            .enumerate()
            .filter_map(|(i, t)| cues.locus(&t.key).map(|_| i))
            .collect();
        let (prefix, items, place, restriction) = match locations.as_slice() {
            [0] if at >= 5 => {
                let split = at - 2;
                (
                    &ts[split..at],
                    &ts[at + 1..],
                    self.site(&ts[..split], &mut grammar)?,
                    None,
                )
            }
            [i] if *i > at => (
                &ts[..at],
                &ts[at + 1..*i],
                self.site(&ts[*i..], &mut grammar)?,
                None,
            ),
            [i, j] if *i > at => (
                &ts[..at],
                &ts[at + 1..*i],
                self.site(&ts[*i..*j], &mut grammar)?,
                Some(self.site(&ts[*j..], &mut grammar)?),
            ),
            _ => return None,
        };
        let all = span(ts)?.text(self.turns)?;
        if !continuous(ts, self.turns)
            && !(place.start < number.span.start
                && all.matches(',').count() == 1
                && (Span {
                    start: place.end,
                    end: prefix.first()?.span.start,
                    ..place
                })
                .text(self.turns)?
                .trim()
                    == ","
                && all
                    .chars()
                    .all(|c| c.is_alphanumeric() || c.is_whitespace() || c == ','))
        {
            return None;
        }
        let (predicate, actor, placement, inherited) = match prefix {
            [] => {
                let (prior, cc) = shared?;
                let [n, c, m] = *cues.shared_counts.get(&cc.key)?;
                grammar.extend([(prior.amount, n), (cc.span, c), (number.span, m)]);
                (
                    prior.predicate,
                    prior.actor,
                    prior.placement.clone(),
                    Some(prior.amount),
                )
            }
            [subject, verb] => {
                let pair = (subject.key.clone(), verb.key.clone());
                if let Some(&[ex, v, n, h]) = cues.counted_subjects.get(&pair) {
                    self.r.present(verb)?;
                    grammar.extend([
                        (subject.span, ex),
                        (verb.span, v),
                        (number.span, n),
                        (items.last()?.span, h),
                    ]);
                    (verb.span, None, None, None)
                } else {
                    let who = self
                        .role(subject, Role::Speaker)
                        .or_else(|| self.role(subject, Role::Group))?;
                    let action = self.lex.sense(verb, &[PLACEMENT])?;
                    let verb_line = cues.arguments.verb(&verb.key, &verb.key, true)?;
                    grammar.extend([(subject.span, who), (verb.span, verb_line)]);
                    (verb.span, Some(subject.span), Some(action), None)
                }
            }
            _ => return None,
        };
        let unit = if items.is_empty() && inherited.is_some() {
            let old = shared?.0;
            noun = old.noun.clone();
            old.unit
        } else {
            self.counted_unit(items, &mut noun)?
        };
        if let Some((old, _)) = shared
            && !same(old.unit, unit, self.turns)
        {
            return None;
        }
        Some(ObservedCount {
            predicate,
            actor,
            placement,
            amount: number.span,
            value,
            unit,
            place,
            restriction,
            inherited,
            grammar,
            noun,
        })
    }

    fn observations(
        &self,
        words: &[Token],
        links: &mut Vec<Link>,
        pairs: &mut Vec<Pair>,
    ) -> Option<Vec<ObservedCount>> {
        let mut counts = vec![];
        let mut start = 0;
        for i in 1..=words.len() {
            let boundary = i == words.len()
                || (Span {
                    start: words[i - 1].span.end,
                    end: words[i].span.start,
                    ..words[i].span
                })
                .text(self.turns)?
                .trim()
                    == ".";
            if !boundary {
                continue;
            }
            let clause = &words[start..i];
            let mut cc = clause.iter().enumerate().filter(|(_, t)| {
                self.r.cues.shared_counts.contains_key(&t.key)
                    || self.r.cues.counted_pair.contains_key(&t.key)
            });
            if let Some((at, join)) = cc.next() {
                if cc.next().is_some() {
                    return None;
                }
                if let Some((both, proof)) = self.paired(clause, at) {
                    counts.extend(both);
                    pairs.push(proof);
                } else {
                    let first = self.read_count(&clause[..at], None, links)?;
                    let second = self.read_count(&clause[at + 1..], Some((&first, join)), links)?;
                    counts.extend([first, second]);
                }
            } else {
                counts.push(self.read_count(clause, None, links)?)
            }
            start = i;
        }
        (!counts.is_empty() && counts.len() <= 4).then_some(counts)
    }
}

impl Observations {
    // The question addresses the action only when both its subject
    // and its verb link back to the event. A copula makes no such claim.
    fn request(&mut self, q: &[Token], plan: &mut PartialPlan, reader: &Reader<'_>) -> Option<()> {
        let [question] = plan.questions.as_slice() else {
            return None;
        };
        let at = q.iter().position(|t| t.span == question.degree)?;
        if at > 1 || (at == 1 && !reader.r.cues.shared_counts.contains_key(&q[0].key)) {
            return None;
        }
        let q = &q[at..];
        reader.lex.lexical(&q.get(1)?.key, QUANTITY)?;
        let mut tail = q.get(2..)?;
        let cues = &reader.r.cues;
        let turns = reader.turns;
        let unit = self.counts.first()?.unit;
        let common = self.counts.iter().all(|c| same(c.unit, unit, turns));
        let first = tail.first()?;
        self.requested = if reader.role(first, Role::CopularPlural).is_some()
            || reader.role(first, Role::PastAux).is_some()
        {
            common.then_some(unit)
        } else {
            let mut options = self
                .counts
                .iter()
                .filter_map(|c| question.resolve(q, c.unit, turns, 1));
            let (name, end, _, check) = options.next()?;
            if options.any(|(n, _, _, _)| n != name) {
                return None;
            }
            plan.review = Some(check);
            tail = q.get(end..)?;
            Some(name)
        };
        if self.requested.is_none() {
            return self.clarify_unit(tail, reader);
        }
        let requested = self.requested?;
        self.links
            .retain(|l| l.proposals.accepted.is_some_and(|p| p.number.is_some()));
        let selector = reader.read_selector(q, requested, tail);
        self.sum = None;
        let total = tail
            .last()
            .filter(|t| reader.lex.lexical(&t.key, TOTAL).is_some())
            .map(|t| t.span);
        if total.is_some() {
            tail = &tail[..tail.len() - 1];
        }
        let at = tail
            .iter()
            .position(|t| cues.locus(&t.key).is_some())
            .unwrap_or(tail.len());
        let (verb, location) = tail.split_at(at);
        self.selector = if location.is_empty() {
            None
        } else {
            Some(self.query_place(location, reader)?)
        };
        let action = match verb {
            [] if tail.is_empty()
                && total.is_none()
                && self.pairs.len() == 1
                && self.counts.len() == 2
                && reader.turns.last()?.trim_end().ends_with('?') =>
            {
                None
            }
            [cop] if reader.role(cop, Role::CopularPlural).is_some() => None,
            [cop, ex]
                if cues
                    .counted_subjects
                    .contains_key(&(ex.key.clone(), cop.key.clone())) =>
            {
                None
            }
            [aux, reference, predicate]
                if location.is_empty() && reader.role(reference, Role::Referent).is_some() =>
            {
                // A singular neuter subject can refer to the sole
                // verified container. Both counted objects are plural.
                let [p] = self.pairs.as_slice() else {
                    return None;
                };
                let [first, second] = self.counts.as_slice() else {
                    return None;
                };
                if first.place != second.place {
                    return None;
                }
                let relation = reader
                    .lex
                    .sense(predicate, &[crate::predicates::CONTENTS])?;
                if p.contents?.synset != relation.synset {
                    return None;
                }
                plan.antecedent = Some(Antecedent {
                    mention: reference.span,
                    subject: first.place,
                    relation,
                    evidence: [
                        reader.role(aux, Role::PresentAux)?,
                        reader.role(reference, Role::Referent)?,
                        reader.role(predicate, Role::Infinitive)?,
                    ],
                });
                self.selector = Some(first.place);
                None
            }
            [aux, actor, predicate] if reader.role(aux, Role::PastAux).is_some() => {
                reader.actor(std::slice::from_ref(actor), None, &mut vec![])?;
                Some((actor, predicate, reader.lex.sense(predicate, &[PLACEMENT])?))
            }
            _ => {
                let (name, link) = selector?;
                self.selector = Some(name);
                self.links.push(link);
                None
            }
        };
        let mut eligible = vec![];
        for (i, c) in self.counts.iter().enumerate() {
            if !same(c.unit, requested, turns) {
                continue;
            }
            if let Some((actor, predicate, w)) = &action {
                let source = c.predicate.text(turns)?.to_lowercase();
                if !c.actor.is_some_and(|a| same(a, actor.span, turns))
                    || c.placement.as_ref().is_none_or(|x| w.synset != x.synset)
                    || cues.arguments.verb(&source, &predicate.key, true).is_none()
                {
                    continue;
                }
            }
            eligible.push(i)
        }
        if let Some(mark) = total {
            // Addition is conditional on disjoint occurrences. Require
            // a common assertion with additive coordination. A repeated
            // report, two turns or two labels alone cannot establish it.
            let [a, b] = &self.counts[..] else {
                return None;
            };
            if self.selector.is_some()
                || eligible.len() != 2
                || b.inherited != Some(a.amount)
                || same(a.place, b.place, turns)
                || a.restriction.is_some()
                || b.restriction.is_some()
                || a.place
                    .text(turns)?
                    .split_whitespace()
                    .skip(1)
                    .map(str::to_lowercase)
                    .eq(b
                        .place
                        .text(turns)?
                        .split_whitespace()
                        .skip(1)
                        .map(str::to_lowercase))
            {
                return None;
            }
            let value = a.value.checked_add(b.value)?;
            if value.checked_sub(a.value) != Some(b.value) {
                return None;
            }
            self.sum = Some((mark, value));
            self.selected = None;
            self.excluded.clear();
            self.surviving = eligible;
            self.revisions = 0;
            self.checked = 2;
            return Some(());
        }
        if let Some((_, keep, discard)) = self.preference
            && eligible.contains(&keep)
            && eligible.contains(&discard)
        {
            eligible.retain(|&i| i != discard);
        }
        self.select(&eligible, reader)
    }

    fn select(&mut self, eligible: &[usize], reader: &Reader<'_>) -> Option<()> {
        let turns = reader.turns;
        let mut alternatives = vec![];
        let mut branches = vec![];
        for &id in eligible {
            let c = self.counts.get(id)?;
            alternatives.push(Hypothesis {
                reader: if self.link(c).is_some()
                    || self.pair(c).is_some_and(|p| !p.proposals.is_empty())
                {
                    Specialist::Learned
                } else {
                    Specialist::Structure
                },
                interpretation: id,
                lineage: 0,
                citations: vec![c.amount, c.unit, c.place],
                confidence: None,
            });
            branches.push(Branch {
                inputs: vec![(0, id)],
            });
        }
        let supports = |i: usize| {
            self.requested
                .is_none_or(|s| same(self.counts[i].unit, s, turns))
                && self
                    .selector
                    .is_none_or(|s| self.matches_site(&self.counts[i], s, reader))
        };
        let review = adjudication::bounded_with_evidence(
            &[Binding { alternatives }],
            &branches,
            adjudication::Limits {
                proposals: 4,
                nodes: 8,
                requests: 1,
            },
            |b| {
                let i = b.inputs[0].1;
                // Preserve all source identities in the trace. An
                // identical restatement of an existential does not
                // require choosing a source to answer a count question.
                let c = &self.counts[i];
                let equivalent = eligible
                    .iter()
                    .copied()
                    .find(|&j| {
                        let d = &self.counts[j];
                        c.actor.is_none()
                            && d.actor.is_none()
                            && c.value == d.value
                            && same(c.full(), d.full(), turns)
                            && same(c.unit, d.unit, turns)
                    })
                    .unwrap_or(i);
                supports(i).then_some(equivalent).ok_or(0)
            },
            |at, _| {
                Some(Revision {
                    at,
                    admissible: eligible.iter().copied().filter(|&i| supports(i)).collect(),
                    evidence: vec![
                        self.requested?,
                        self.selector
                            .or_else(|| self.pairs.first().map(|p| p.join))?,
                    ],
                })
            },
            |_, change| {
                change.evidence.iter().all(|s| s.text(turns).is_some())
                    && eligible
                        .iter()
                        .all(|&i| change.admissible.contains(&i) == supports(i))
            },
        );
        let surviving: Vec<_> = review.surviving.iter().map(|&i| eligible[i]).collect();
        if !review.pending.is_empty()
            || surviving.is_empty()
            || surviving.iter().any(|&i| !supports(i))
        {
            return None;
        }
        self.surviving = surviving;
        self.excluded = review.excluded.iter().map(|&(i, _)| eligible[i]).collect();
        self.checked = review.evaluations;
        self.revisions = review.revisions.len();
        self.selected = review.accepted;
        Some(())
    }

    fn reply(&self, turns: &[&str]) -> Option<Reply> {
        let mut reply = if let Some(ref q) = self.group_query {
            q.reply(self, turns)?
        } else if let Some((left, right)) = self.disputed().filter(|_| self.selector.is_some()) {
            Reply::new(
                Kind::Clarify,
                format!(
                    "Where are the {}? I can only place the {} {} from that report.",
                    left.unit.text(turns)?,
                    right.unit.text(turns)?,
                    right.place.text(turns)?
                ),
            )
        } else if let Some((_, value)) = self.sum {
            let [a, b] = &self.counts[..] else {
                return None;
            };
            Reply::new(
                Kind::Answer,
                format!(
                    "If the groups {} and {} are separate, that comes to {} {}. I used turn {} and added {} and {}.",
                    a.place.text(turns)?,
                    b.place.text(turns)?,
                    value,
                    a.unit.text(turns)?,
                    a.amount.turn + 1,
                    a.value,
                    b.value
                ),
            )
        } else if let Some(i) = self.selected {
            let c = &self.counts[i];
            let container = self.in_container(c);
            let condition = if container {
                "If that describes the current contents"
            } else if c.placement.is_some() {
                "If you mean the items placed there in that event"
            } else {
                "From your report"
            };
            let case = if container { "in " } else { "" };
            let location = if self.disputed().is_some() {
                String::new()
            } else {
                format!(" {case}{}", c.full().text(turns)?.to_lowercase())
            };
            let source = match self
                .pair(c)
                .filter(|p| p.amounts[0] == c.amount)
                .and_then(|p| p.confirmed)
            {
                Some(at) => format!("turns {} and {}", c.amount.turn + 1, at.turn + 1),
                None => format!("turn {}", c.amount.turn + 1),
            };
            let text = format!(
                "{condition}, that's {} {}{location}. I used {source}.",
                c.value,
                c.unit.text(turns)?,
            );
            Reply::new(Kind::Answer, text)
        } else if let [a, b] = self.surviving.as_slice() {
            let (a, b) = (&self.counts[*a], &self.counts[*b]);
            let text = if self.unit_choice() {
                format!(
                    "Which would you like me to count, {} or {}?",
                    a.unit.text(turns)?,
                    b.unit.text(turns)?
                )
            } else if same(a.full(), b.full(), turns) {
                format!(
                    "I have two reports for the count {}. Which number should I use, {} or {}?",
                    a.full().text(turns)?,
                    a.value,
                    b.value
                )
            } else {
                format!(
                    "Which count do you mean, {} or {}?",
                    a.full().text(turns)?,
                    b.full().text(turns)?
                )
            };
            Reply::new(Kind::Clarify, text)
        } else if self.requested.is_none()
            && self
                .pairs
                .iter()
                .any(|p| p.trailing && p.confirmed.is_none())
        {
            Reply::new(
                Kind::Observe,
                "I'll keep the counts separate. The location may apply to just the second group.",
            )
        } else if self
            .pairs
            .iter()
            .any(|p| p.event.is_some() || p.local.is_some())
            && self.requested.is_none()
        {
            Reply::new(
                Kind::Observe,
                "I'll keep those two groups with the action you described.",
            )
        } else if self.requested.is_none() {
            Reply::new(
                Kind::Observe,
                "I'll keep the reported counts with their locations.",
            )
        } else {
            return None;
        };
        reply.selected_by = self.preference.map(|p| p.0);
        reply.observations = Some(self.clone());
        Some(reply)
    }

    pub(crate) fn step(
        previous: Option<Self>,
        turns: &[&str],
        r: &Resources,
        lex: &Predicates,
    ) -> Option<Reply> {
        let turn = turns.len().checked_sub(1)?;
        let raw = turns[turn].trim_end();
        let head = match lex.policy {
            Policy::Structural => Head::Structural,
            Policy::Joint => Head::Joint,
            _ => return None,
        };
        let reader = Reader {
            turns,
            r,
            lex,
            head,
        };
        let mut words = tokenize(turn, raw);
        if let Some(old) = previous.as_ref()
            && old.awaiting_overlap()
            && let [n] = words.as_slice()
            && terms::plain(raw)
            && let Some(result) = old.intersection(n, &reader)
        {
            return Some(result);
        }
        // A single number can answer a pending choice only if it
        // uniquely identifies an offered value at the disputed site.
        if let Some(old) = previous.as_ref().filter(|o| {
            o.group_query.is_none() && o.selected.is_none() && o.sum.is_none() && !o.unit_choice()
        }) && let [i, j] = old.surviving[..]
            && let [t] = words.as_slice()
            && t.digit
            && raw.trim() == t.key
            && same(old.counts[i].full(), old.counts[j].full(), turns)
            && old.counts[i].value != old.counts[j].value
        {
            let mut old = old.clone();
            let value = t.key.parse::<u64>().ok()?;
            let picked = [i, j].into_iter().find(|&k| old.counts[k].value == value)?;
            old.selected = Some(picked);
            old.surviving = vec![picked];
            let other = if i == picked { j } else { i };
            old.excluded.push(other);
            old.preference = Some((t.span, picked, other));
            old.revisions += 1;
            old.checked += 1;
            let mut answer = old.reply(turns)?;
            answer.selected_by = Some(t.span);
            return Some(answer);
        }
        if words.is_empty()
            || words.len() > 48
            || unsupported_literal(raw)
            || !raw
                .strip_suffix('?')
                .unwrap_or(raw)
                .chars()
                .all(|c| c.is_alphanumeric() || c.is_whitespace() || matches!(c, '.' | ','))
        {
            return None;
        }
        if previous.is_none()
            && !(words.get(1).is_some_and(|v| {
                r.cues.nominal_uses.active.contains_key(&v.key) || lex.forms.past(v, r).is_some()
            }) && words
                .iter()
                .any(|w| r.cues.counted_pair.contains_key(&w.key)))
            && !words.iter().any(|t| {
                r.cues.locus(&t.key).is_some()
                    || (r.cues.singular_verbs.contains_key(&t.key)
                        && lex.sense(t, &[crate::predicates::CONTENTS]).is_some())
            })
        {
            return None;
        }
        let mut numerals = vec![];
        let mut disputed = vec![];
        for t in &mut words {
            if !t.digit && !t.word {
                return None;
            }
            if let Some((n, id)) = lex.numbers.lookup(&t.key) {
                if reader.role(t, Role::Cardinal).is_none() {
                    // Project only tentatively. No other interpretation
                    // may consume an unwitnessed numerical modifier.
                    r.cues.nominal_uses.cardinal.get(&t.key)?;
                    disputed.push(t.span);
                }
                numerals.push((t.span, n, id));
                t.digit = true;
                t.word = false;
                t.key = n.to_string();
            }
        }
        let mut plan = PartialPlan::extract(&words, raw, r, head == Head::Joint);
        if !plan.caution.is_empty() {
            return None;
        }
        let mut current = previous.unwrap_or_default();
        let mut unit_selected = None;
        if let Some(chosen) = current.choose_report(&words, &reader) {
            unit_selected = Some(chosen);
        } else if let Some(site) = current.resolve_group_site(&words, &reader) {
            unit_selected = Some(site);
            if current.group_query.is_none() {
                let mut reply = Reply::new(
                    Kind::Observe,
                    "I'll keep the locations separate. That leaves the original question unanswered.",
                );
                reply.selected_by = Some(site);
                reply.observations = Some(current);
                reply.partial = Some(plan);
                return Some(reply);
            }
        } else if words.iter().any(|t| t.digit) {
            let end = match plan.questions.as_slice() {
                [] if !raw.ends_with('?') => words.len(),
                [q] => {
                    let i = words.iter().position(|w| w.span == q.degree)?;
                    let gap = Span {
                        start: words.get(i.checked_sub(1)?)?.span.end,
                        end: q.degree.start,
                        ..q.degree
                    };
                    if gap.text(turns)?.trim() != "." || !continuous(&words[i..], turns) {
                        return None;
                    }
                    i
                }
                _ => return None,
            };
            current
                .links
                .retain(|l| l.proposals.accepted.is_some_and(|p| p.number.is_some()));
            if current
                .pairs
                .iter()
                .any(|p| p.event.is_some() || p.local.is_some())
            {
                return None;
            }
            if current.counts.is_empty()
                && end == words.len()
                && let Some(pair) = reader
                    .object_pair(&words)
                    .or_else(|| reader.local_pair(&words))
            {
                current.pairs.push(pair);
            } else {
                current.counts.extend(reader.observations(
                    &words[..end],
                    &mut current.links,
                    &mut current.pairs,
                )?);
            }
            if disputed.iter().any(|s| {
                !current.pairs.iter().any(|p| {
                    p.amounts.contains(s)
                        && p.recheck.as_ref().is_some_and(|x| x.requests.contains(s))
                })
            }) {
                return None;
            }
            if current.counts.len() > 2
                && current
                    .pairs
                    .iter()
                    .any(|p| p.trailing && p.confirmed.is_none())
            {
                return None;
            }
            if current.counts.len() > 4 {
                return None;
            }
            current = Self {
                counts: current.counts,
                links: current.links,
                pairs: current.pairs,
                ..Default::default()
            };
            if end < words.len() {
                current.ask(&words[end..], &mut plan, &reader)?;
            }
        } else if !plan.questions.is_empty() {
            if !continuous(&words, turns) {
                return None;
            }
            current.ask(&words, &mut plan, &reader)?;
        } else if current.selector.is_some() && current.disputed().is_some() && terms::plain(raw) {
            let (site, shared) = current.resolve_site(&words, &reader)?;
            current.group_query = None;
            unit_selected = Some(site);
            if !shared {
                let mut reply = Reply::new(
                    Kind::Observe,
                    "I'll keep the locations separate. That leaves the original question unanswered.",
                );
                reply.observations = Some(current);
                reply.selected_by = unit_selected;
                reply.partial = Some(plan);
                reply.numerals = numerals;
                return Some(reply);
            }
        } else if current.selector.is_some() && current.disputed().is_some() && raw.ends_with('?') {
            // A questioned location is no confirmation. Keep both readings
            // available to the next turn if this is only a site fragment.
            current.query_place(&words, &reader)?;
        } else if current.selected.is_some() && raw.ends_with('?') {
            if current.pairs.first().is_some_and(|p| p.local.is_some()) {
                unit_selected = Some(current.fragment(&words, &reader)?);
            } else {
                current.group_query = None;
                unit_selected = Some(current.follow_unit(&words, &reader)?);
            }
        } else if current.selected.is_none()
            && current.sum.is_none()
            && current.surviving.len() > 1
            && terms::plain(raw)
        {
            if current.unit_choice() {
                let unit = extent(&words, turns)?;
                current.requested = Some(unit);
                current.select(&current.surviving.clone(), &reader)?;
                current.selected?;
                unit_selected = Some(unit);
            } else {
                current.selector = Some(current.query_place(&words, &reader)?);
                current.select(&current.surviving.clone(), &reader)?;
            }
        } else {
            return None;
        }
        let mut reply = current.reply(turns)?;
        if unit_selected.is_some() {
            reply.selected_by = unit_selected;
        }
        reply.partial = Some(plan);
        reply.numerals = numerals;
        Some(reply)
    }
}

impl Observations {
    pub(crate) fn json(&self, s: fn(Span) -> String) -> String {
        let opt = |a: Option<Span>| a.map_or("null".to_owned(), s);
        let records=self.counts.iter().map(|c|{
            let lines=c.grammar.iter().map(|(a,l)|format!("[{},{l}]",s(*a))).collect::<Vec<_>>().join(",");
            let sense=c.placement.as_ref().map_or_else(||"null".into(),|w|w.synset.to_string());
            format!(r#"{{"predicate":{},"actor":{},"sense":{sense},"amount":{},"value":{},"unit":{},"place":{},"restriction":{},"inherited":{},"grammar":[{lines}],"noun_lines":{:?}}}"#,
                s(c.predicate),opt(c.actor),s(c.amount),c.value,s(c.unit),s(c.place),opt(c.restriction),opt(c.inherited),c.noun.lines)
        }).collect::<Vec<_>>().join(",");
        let pairs = if self.pairs.is_empty() {
            String::new()
        } else {
            format!(
                r#","pairs":[{}]"#,
                self.pairs
                    .iter()
                    .map(|p| p.json(s))
                    .collect::<Vec<_>>()
                    .join(",")
            )
        };
        let links = if self.links.is_empty() {
            String::new()
        } else {
            format!(
                r#","bindings":[{}]"#,
                self.links
                    .iter()
                    .map(|l| l.json(s))
                    .collect::<Vec<_>>()
                    .join(",")
            )
        };
        format!(
            r#","observations":{{"counts":[{records}]{links}{pairs}{},"requested":{},"selector":{},"surviving":{:?},"excluded":{:?},"checked":{},"revisions":{},"preference":{},"sum":{},"selected":{}}}"#,
            self.group_query
                .as_ref()
                .map_or_else(String::new, |q| q.json(s)),
            opt(self.requested),
            opt(self.selector),
            self.surviving,
            self.excluded,
            self.checked,
            self.revisions,
            self.preference.map_or_else(
                || "null".to_owned(),
                |(t, i, j)| format!("[{},{i},{j}]", s(t))
            ),
            self.sum
                .map_or_else(|| "null".to_owned(), |(t, v)| format!("[{},{v}]", s(t))),
            self.selected
                .map_or_else(|| "null".to_owned(), |n| n.to_string())
        )
    }
}
