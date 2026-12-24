//! A question can project a category, one restricted group, or a
//! union. A missing overlap or location is not a change to the report.
use super::*;
use crate::{
    cardinality::{self, Union},
    predicates::PairCheck,
};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct GroupQuery {
    pub question: Span,
    pub heads: [Span; 2],
    pub restrictions: [Span; 2],
    pub filter: Option<Span>,
    /// A partitive can refer to a previous subset instead of the whole class.
    pub competing_subset: Option<Span>,
    pub site: Option<Span>,
    pub short_site: Option<Span>,
    pub suspended: bool,
    pub bounds: Union,
    pub overlap: Option<(Span, u64)>,
    pub grammar: Proof,
}

fn parts(c: &Member, turns: &[&str]) -> Option<(Span, Span)> {
    // Only reconstruct the internal addresses of an already checked
    // two-word unit. Never invent an attribute for a bare group.
    let tokens = tokenize(c.unit.turn, turns[c.unit.turn]);
    let mut words = tokens
        .iter()
        .filter(|t| t.span.start >= c.unit.start && t.span.end <= c.unit.end);
    let a = words.next()?;
    let b = words.next()?;
    (words.next().is_none() && a.span.start == c.unit.start && b.span.end == c.unit.end)
        .then_some((a.span, b.span))
}

impl GroupQuery {
    fn new(o: &Observations, words: &[Token], r: &Reader<'_>) -> Option<Self> {
        let [a, b] = o.members()?;
        let [pair] = o.pairs.as_slice() else {
            return None;
        };
        if pair.amounts != [a.amount, b.amount] {
            return None;
        }
        let (x, h) = parts(&a, r.turns)?;
        let (y, k) = parts(&b, r.turns)?;
        if !same(h, k, r.turns) || same(x, y, r.turns) {
            return None;
        }
        Some(Self {
            question: span(words)?,
            heads: [h, k],
            restrictions: [x, y],
            filter: None,
            competing_subset: None,
            short_site: None,
            suspended: false,
            site: None,
            overlap: None,
            grammar: vec![],
            bounds: cardinality::bounds(a.value, b.value)?,
        })
    }

    pub(super) fn json(&self, s: fn(Span) -> String) -> String {
        let opt = |a: Option<Span>| a.map_or("null".to_owned(), s);
        let lines = self
            .grammar
            .iter()
            .map(|(at, line)| format!("[{},{line}]", s(*at)))
            .collect::<Vec<_>>()
            .join(",");
        let both = self
            .overlap
            .map_or("null".into(), |(at, n)| format!("[{},{n}]", s(at)));
        format!(
            r#","projection":{{"question":{},"heads":[{},{}],"restrictions":[{},{}],"filter":{},"competing_subset":{},"site":{},"short_site":{},"suspended":{},"union_bounds":[{},{}],"overlap":{both},"grammar":[{lines}]}}"#,
            s(self.question),
            s(self.heads[0]),
            s(self.heads[1]),
            s(self.restrictions[0]),
            s(self.restrictions[1]),
            opt(self.filter),
            opt(self.competing_subset),
            opt(self.site),
            opt(self.short_site),
            self.suspended,
            self.bounds.lower,
            self.bounds.upper
        )
    }

    fn values(&self, o: &Observations) -> Option<u64> {
        let [a, b] = o.members()?;
        let (_, n) = self.overlap?;
        let v = cardinality::with_overlap(a.value, b.value, n)?;
        (self.bounds.lower <= v && v <= self.bounds.upper).then_some(v)
    }
    pub(super) fn reply(&self, o: &Observations, turns: &[&str]) -> Option<Reply> {
        let [a, b] = o.members()?;
        if self.suspended {
            return Some(Reply::new(
                Kind::Defer,
                "I couldn't verify that question from the reported groups.",
            ));
        }
        let first = a.unit.text(turns)?;
        let second = b.unit.text(turns)?;
        if self.competing_subset.is_some() {
            return Some(Reply::new(
                Kind::Clarify,
                format!(
                    "Do you mean the previous group alone or all the {}?",
                    self.heads[0].text(turns)?
                ),
            ));
        }
        if let Some(local) = o.pairs.first()?.local.as_ref()
            && (self.filter.is_some() || self.site.is_some())
        {
            if let Some(i) = o.selected {
                let m = local.members[i];
                let unit = m.unit.text(turns)?;
                let where_ = self
                    .site
                    .and_then(|s| s.text(turns))
                    .map_or(String::new(), |s| format!(" {s}"));
                return Some(Reply::new(
                    Kind::Answer,
                    format!(
                        "For the action you reported, that's {} {unit}{where_}. I used turn {}.",
                        m.value,
                        m.amount.turn + 1
                    ),
                ));
            }
            if let Some(site) = self.site
                && self.filter.is_none()
                && !local.unresolved.is_empty()
                && local
                    .evidence
                    .sites
                    .iter()
                    .flatten()
                    .any(|&s| same(site, s, turns))
            {
                return Some(Reply::new(
                    Kind::Clarify,
                    format!(
                        "I can't verify a count for that location. Which reported group should I count, the {first} or the {second}?"
                    ),
                ));
            }
            return Some(Reply::new(
                Kind::Defer,
                "I couldn't verify that description against this event.",
            ));
        }
        if self.filter.is_some() && o.selected.is_none() {
            return Some(Reply::new(
                Kind::Defer,
                "I have no supported count for that description.",
            ));
        }
        if self.site.is_some() && o.disputed().is_some() {
            return Some(Reply::new(
                Kind::Clarify,
                format!(
                    "Where are the {first}? I can only place the {second} {} from that report.",
                    o.counts.get(1)?.place.text(turns)?
                ),
            ));
        }
        let scope = match self.short_site {
            Some(at) => format!("If you mean the report about “{}”, ", at.text(turns)?),
            None => String::new(),
        };
        let mut sources = vec![a.amount.turn + 1];
        if let Some(s) = o.pairs.first()?.confirmed
            && o.selected != Some(1)
        {
            sources.push(s.turn + 1)
        }
        if let Some((s, _)) = self.overlap {
            sources.push(s.turn + 1)
        }
        let cite = match sources.as_slice() {
            [n] => format!("turn {n}"),
            [n, m] => format!("turns {n} and {m}"),
            [n, m, k] => format!("turns {n}, {m} and {k}"),
            _ => return None,
        };
        if self.filter.is_some() {
            let c = [a, b][o.selected?];
            let unit = c.unit.text(turns)?;
            return Some(Reply::new(
                Kind::Answer,
                format!(
                    "{}that's {} {unit}. I used {cite}.",
                    if scope.is_empty() {
                        "Using the groups you described, "
                    } else {
                        &scope
                    },
                    c.value
                ),
            ));
        }
        let head = self.heads[0].text(turns)?;
        if let Some((_, n)) = self.overlap {
            let total = self.values(o)?;
            return Some(Reply::new(
                Kind::Answer,
                format!(
                    "{}that's {total} {head}. I used {cite}. I added {} and {} and subtracted {n} counted twice.",
                    if scope.is_empty() {
                        "Across those two groups, "
                    } else {
                        &scope
                    },
                    a.value,
                    b.value
                ),
            ));
        }
        Some(Reply::new(
            Kind::Clarify,
            format!(
                "{}how many of the {first} are also among the {second}? If the groups are separate, you can say zero.",
                if scope.is_empty() {
                    "For those groups, "
                } else {
                    &scope
                }
            ),
        ))
    }
}

impl Observations {
    pub(super) fn ask(
        &mut self,
        words: &[Token],
        plan: &mut PartialPlan,
        reader: &Reader<'_>,
    ) -> Option<()> {
        if reader.lex.pair_check == PairCheck::ExactUnit
            || self.pairs.len() != 1
            || self.members().is_none()
        {
            return self.request(words, plan, reader);
        }
        // Keep the exact control transactional. An unsuccessful read must
        // not install a partially selected referent in the next attempt.
        let mut attempt = self.clone();
        attempt.group_query = None;
        let mut direct = plan.clone();
        if self.counts.len() == 2 && attempt.request(words, &mut direct, reader).is_some() {
            *self = attempt;
            *plan = direct;
            return Some(());
        }
        let mut q = GroupQuery::new(self, words, reader)?;
        if q.parse(words, plan, self, reader).is_none()
            || (q.site.is_some() && self.pairs.first()?.second_only)
        {
            // Only a grammatical, single read can suspend. A second
            // sentence, an asserted change, modal or new value cannot.
            if !read_only(words, plan, reader) {
                return None;
            }
            q.suspended = true;
            q.site = None;
            q.short_site = None;
        }
        if q.filter.is_none() && !q.suspended && q.competing_subset.is_none() {
            q.overlap = self.pairs.first()?.intersection
        }
        self.project(q, reader)
    }

    // Naming a group after a clarification chooses its reported
    // count. It never confirms the site's disputed attachment.
    pub(super) fn choose_report(&mut self, words: &[Token], r: &Reader<'_>) -> Option<Span> {
        let prior = self.group_query.as_ref()?;
        let loc = self.pairs.first()?.local.as_ref()?;
        let site = prior.site?;
        if prior.suspended
            || prior.filter.is_some()
            || self.selected.is_some()
            || loc.unresolved.is_empty()
            || !loc
                .evidence
                .sites
                .iter()
                .flatten()
                .any(|&s| same(site, s, r.turns))
            || !terms::plain(r.turns.last()?)
            || !continuous(words, r.turns)
        {
            return None;
        }
        let mut q = GroupQuery::new(self, words, r)?;
        let [prop, noun] = words else { return None };
        if !same(noun.span, q.heads[0], r.turns)
            || !q.restrictions.iter().any(|&s| same(s, prop.span, r.turns))
        {
            return None;
        }
        q.filter = Some(prop.span);
        self.project(q, r)?;
        Some(prop.span)
    }

    /// A fragment replaces the previously queried argument. A place
    /// cannot silently carry forward a property and vice versa.
    pub(super) fn fragment(&mut self, words: &[Token], r: &Reader<'_>) -> Option<Span> {
        self.pairs.first()?.local.as_ref()?;
        if !continuous(words, r.turns) {
            return None;
        }
        let previous = self.group_query.as_ref()?;
        let mut q = GroupQuery::new(self, words, r)?;
        let cues = &r.r.cues;
        let uses = &cues.nominal_uses;
        let mut tail = words;
        if let [cc, rest @ ..] = tail
            && let Some(&[_, _, at, _, _]) = cues.counted_pair.get(&cc.key)
        {
            q.grammar.push((cc.span, at));
            tail = rest;
        }
        if let Some(site) = r.case_phrase(tail, &mut q.grammar) {
            previous.site?;
            q.site = Some(site);
        } else {
            previous.filter?;
            if let [wh, prep, rest @ ..] = tail
                && let Some(&[a, b, c]) =
                    uses.nominal_topic.get(&(wh.key.clone(), prep.key.clone()))
            {
                q.grammar
                    .extend([(wh.span, a), (prep.span, b), (rest.last()?.span, c)]);
                tail = rest;
            }
            if let [det, rest @ ..] = tail
                && let Some(&line) = cues.definite.get(&det.key)
            {
                q.grammar.push((det.span, line));
                tail = rest;
            }
            let [property, noun] = tail else { return None };
            if !q
                .restrictions
                .iter()
                .any(|&s| same(s, property.span, r.turns))
            {
                return None;
            }
            if !same(noun.span, q.heads[0], r.turns) {
                q.grammar.push((noun.span, *uses.stand_in.get(&noun.key)?));
            }
            q.filter = Some(property.span);
        }
        let at = q.filter.or(q.site)?;
        self.project(q, r)?;
        Some(at)
    }

    fn project(&mut self, query: GroupQuery, reader: &Reader<'_>) -> Option<()> {
        let turns = reader.turns;
        let members = self.members()?;
        if let Some(local) = self.pairs.first_mut()?.local.as_mut()
            && !query.suspended
            && query.competing_subset.is_none()
            && (query.filter.is_some() || query.site.is_some())
        {
            let review = local.decide(&query, reader)?;
            self.selected = review.selected;
            self.surviving = review.surviving;
            self.excluded = review.excluded;
            self.checked = review.checked;
            self.revisions = review.revisions;
            self.requested = Some(query.question);
            self.selector = query.site;
            self.sum = None;
            self.group_query = Some(query);
            return Some(());
        }
        let supported = |i: usize| {
            query
                .filter
                .is_none_or(|s| same(s, query.restrictions[i], turns))
        };
        let bindings = [Binding {
            alternatives: (0..2)
                .map(|i| Hypothesis {
                    reader: Specialist::Structure,
                    interpretation: i,
                    lineage: 0,
                    citations: vec![query.heads[i], query.restrictions[i], members[i].amount],
                    confidence: None,
                })
                .collect(),
        }];
        let branches = [0, 1].map(|i| Branch {
            inputs: vec![(0, i)],
        });
        let review = adjudication::bounded_with_evidence(
            &bindings,
            &branches,
            adjudication::Limits {
                proposals: 2,
                nodes: 4,
                requests: 1,
            },
            |b| {
                let i = b.inputs[0].1;
                supported(i).then_some(i).ok_or(0)
            },
            |at, _| {
                Some(Revision {
                    at,
                    admissible: (0..2).filter(|&i| supported(i)).collect(),
                    evidence: vec![query.filter?, query.heads[0], query.heads[1]],
                })
            },
            |_, change| {
                change.evidence.iter().all(|s| s.text(turns).is_some())
                    && (0..2).all(|i| change.admissible.contains(&i) == supported(i))
            },
        );
        if query.suspended
            || query.competing_subset.is_some()
            || (query.filter.is_some() && !(0..2).any(supported))
        {
            // A missing subset or unresolved pronoun is a suspended read.
            // Retain source observations. Do not let a later numeral
            // settle an unrelated question.
            self.requested = Some(query.question);
            self.selector = None;
            self.selected = None;
            self.excluded.clear();
            self.surviving.clear();
            self.checked = review.evaluations;
            self.revisions = review.revisions.len();
            self.group_query = Some(query);
            return Some(());
        }
        if !review.pending.is_empty()
            || review.surviving.is_empty()
            || review.surviving.iter().any(|&i| !supported(i))
            || (query.filter.is_some() && review.accepted.is_none())
        {
            return None;
        }
        self.selected = review.accepted;
        self.surviving = review.surviving;
        self.excluded = review.excluded.iter().map(|&(i, _)| i).collect();
        self.revisions = review.revisions.len();
        self.checked = review.evaluations;
        self.requested = Some(query.question);
        self.selector = query.site;
        self.sum = None;
        self.group_query = Some(query);
        Some(())
    }

    pub(super) fn awaiting_overlap(&self) -> bool {
        self.group_query.as_ref().is_some_and(|q| {
            !q.suspended
                && q.competing_subset.is_none()
                && q.filter.is_none()
                && q.overlap.is_none()
        }) && !(self.selector.is_some() && self.pairs.first().is_some_and(|p| p.local.is_some()))
            && (self.selector.is_none() || self.disputed().is_none())
    }

    pub(super) fn intersection(&self, n: &Token, reader: &Reader<'_>) -> Option<Reply> {
        let turns = reader.turns;
        let mut next = self.clone();
        let mut numerals = vec![];
        let value = if n.digit {
            n.key.parse().ok()?
        } else {
            let (v, id) = reader.lex.numbers.intersection(&n.key)?;
            let line = *reader.r.cues.nominal_uses.cardinal.get(&n.key)?;
            next.group_query.as_mut()?.grammar.push((n.span, line));
            numerals.push((n.span, v, id));
            v
        };
        next.group_query.as_mut()?.overlap = Some((n.span, value));
        if next.group_query.as_ref()?.values(&next).is_none() {
            let mut retry = self.reply(turns)?;
            retry.text = format!("The overlap can't exceed either group. {}", retry.text);
            return Some(retry);
        }
        next.pairs.first_mut()?.intersection = Some((n.span, value));
        next.checked += 1;
        let mut reply = next.reply(turns)?;
        reply.selected_by = Some(n.span);
        reply.numerals = numerals;
        Some(reply)
    }

    pub(super) fn resolve_group_site(
        &mut self,
        words: &[Token],
        reader: &Reader<'_>,
    ) -> Option<Span> {
        let q = self.group_query.as_ref()?;
        if q.filter.is_some() || q.site.is_none() || !terms::plain(reader.turns.last()?) {
            return None;
        }
        let (site, shared) = self.resolve_site(words, reader)?;
        self.selected = None;
        if shared {
            self.selector = Some(site);
            self.surviving = vec![0, 1];
        } else {
            self.group_query = None;
        }
        Some(site)
    }
}

impl GroupQuery {
    fn parse(
        &mut self,
        words: &[Token],
        plan: &mut PartialPlan,
        o: &Observations,
        r: &Reader<'_>,
    ) -> Option<()> {
        let [question] = plan.questions.as_slice() else {
            return None;
        };
        let cues = &r.r.cues;
        let uses = &cues.nominal_uses;
        let t = r.turns;
        if !continuous(words, t) || !t.last()?.trim_end().ends_with('?') {
            return None;
        }
        let mut clause = words;
        if let [cc, rest @ ..] = clause
            && let Some(&[_, _, line, _, _]) = cues.counted_pair.get(&cc.key)
        {
            self.grammar.push((cc.span, line));
            clause = rest;
        }
        let [degree, quantity, tail @ ..] = clause else {
            return None;
        };
        let mut tail = tail;
        if degree.span != question.degree || r.lex.lexical(&quantity.key, QUANTITY).is_none() {
            return None;
        }
        self.grammar.extend([
            (degree.span, *cues.degrees.get(&degree.key)?),
            (quantity.span, *cues.question_modifiers.get(&quantity.key)?),
        ]);
        let head = self.heads[0];
        let members = o.members()?;
        let action = o.pairs.first()?.event.as_ref();
        let mut explicit = false;
        if let [case, rest @ ..] = tail
            && let Some(line) = cues.partitive(&case.key)
        {
            self.grammar.push((case.span, line));
            let [ref_word, rest @ ..] = rest else {
                return None;
            };
            if let Some(&line) = uses
                .third_plural
                .get(&ref_word.key)
                .or_else(|| uses.demonstratives.get(&ref_word.key))
            {
                self.grammar.push((ref_word.span, line));
                if !rest.first().is_some_and(|w| same(w.span, head, t)) {
                    explicit = true;
                    self.competing_subset = o
                        .selected
                        .map(|i| members[i].unit)
                        .or_else(|| o.group_query.as_ref().and_then(|q| q.competing_subset));
                }
            } else {
                self.grammar
                    .push((ref_word.span, *cues.definite.get(&ref_word.key)?));
                if !same(rest.first()?.span, head, t) {
                    return None;
                }
            }
            tail = rest;
        }
        if let [restriction, item, rest @ ..] = tail
            && same(item.span, head, t)
            && self
                .restrictions
                .iter()
                .any(|&x| same(x, restriction.span, t))
        {
            self.filter = Some(restriction.span);
            explicit = true;
            tail = rest;
        } else if let [item, rest @ ..] = tail
            && same(item.span, head, t)
        {
            // Consult the same query-head reader for an overt class.
            if item.span == clause.get(2)?.span {
                let (_, _, _, proof) = question.resolve(clause, head, t, 1)?;
                plan.review = Some(proof);
            }
            explicit = true;
            tail = rest;
        } else if let [restriction, pro, rest @ ..] = tail
            && let Some(&line) = uses.stand_in.get(&pro.key)
        {
            self.filter = Some(restriction.span);
            self.grammar.push((pro.span, line));
            tail = rest;
        }
        if let Some(cue) = r.total_cue(tail) {
            self.grammar.extend(cue.evidence);
            tail = &tail[..tail.len() - cue.words];
        }
        if let Some(local) = o.pairs.first()?.local.as_ref() {
            if tail
                .first()
                .is_some_and(|t| r.role(t, Role::PastAux).is_some())
            {
                let (rest, matched) = local.action(tail, r, &mut self.grammar)?;
                self.suspended = !matched;
                tail = rest;
                if !tail.is_empty() {
                    self.site = Some(r.case_phrase(tail, &mut self.grammar)?);
                }
                return Some(());
            }
            // Property projection over the original groups is possible.
            // A present existential, including an overt place, instead
            // requires independent evidence of present inventory.
            if !tail.is_empty() {
                if let [copula, rest @ ..] = tail
                    && let Some(line) = r.role(copula, Role::CopularPlural)
                {
                    let rest = match rest {
                        [ex, place @ ..]
                            if cues
                                .counted_subjects
                                .contains_key(&(ex.key.clone(), copula.key.clone())) =>
                        {
                            place
                        }
                        _ => rest,
                    };
                    if r.case_phrase(rest, &mut vec![]).is_some() {
                        self.grammar.push((copula.span, line));
                        self.suspended = true;
                        return Some(());
                    }
                }
                let [copula, property] = tail else {
                    return None;
                };
                let line = r.role(copula, Role::CopularPlural)?;
                if self.filter.is_some()
                    || !self.restrictions.iter().any(|&s| same(s, property.span, t))
                {
                    return None;
                }
                self.grammar.push((copula.span, line));
                self.filter = Some(property.span);
            }
            self.filter?;
            return Some(());
        }
        if let Some(event) = action
            && explicit
            && !tail.is_empty()
            && r.role(&tail[0], Role::CopularPlural).is_none()
        {
            event.corresponds(tail, r, &mut self.grammar)?;
            tail = &[];
        }
        if let [verb, rest @ ..] = tail {
            self.grammar
                .push((verb.span, r.role(verb, Role::CopularPlural)?));
            tail = rest;
            if let [ex, rest @ ..] = tail
                && let Some(lines) = cues
                    .counted_subjects
                    .get(&(ex.key.clone(), verb.key.clone()))
            {
                self.grammar.push((ex.span, lines[0]));
                tail = rest;
            }
            if let [word] = tail
                && self.filter.is_none()
            {
                self.filter = Some(word.span);
                tail = &[];
            }
        }
        if !explicit && self.filter.is_none() {
            return None;
        }
        if !tail.is_empty() {
            let [prep, det, description @ ..] = tail else {
                return None;
            };
            let location = o.counts.first()?.place;
            let address = tokenize(location.turn, t[location.turn]);
            let mut cited = address
                .iter()
                .filter(|w| w.span.start >= location.start && w.span.end <= location.end);
            if o.in_container(&o.counts[0]) {
                r.lex.lexical(&prep.key, crate::predicates::INTERIOR)?;
            } else if !same(prep.span, cited.next()?.span, t) {
                return None;
            }
            cited.next()?;
            let name = cited.collect::<Vec<_>>();
            let mut description = description;
            if let [rest @ .., case, whole] = description
                && !rest.is_empty()
                && cues.locus(&case.key).is_some()
                && cues.universal.contains_key(&whole.key)
            {
                // A universal under a case marker may widen the query.
                // Retain the site as disputed, never infer a quantity from it.
                description = rest;
            }
            let [x, y] = cues.locus(&prep.key)?;
            self.grammar.extend([
                (prep.span, x),
                (prep.span, y),
                (
                    det.span,
                    *cues
                        .definite
                        .get(&det.key)
                        .or_else(|| uses.demonstratives.get(&det.key))?,
                ),
            ]);
            if description.is_empty()
                || name.is_empty()
                || !(description.len() == name.len() || description.len() == 1)
                || !description
                    .iter()
                    .rev()
                    .zip(name.iter().rev())
                    .all(|(x, y)| same(x.span, y.span, t))
            {
                return None;
            }
            if description.len() != name.len() {
                self.short_site = Some(location);
            }
            self.site = Some(Span {
                end: description.last()?.span.end,
                ..prep.span
            });
        } else if !explicit
            && o.pairs.first()?.local.is_none()
            && let Some(prev) = &o.group_query
        {
            self.site = prev.site;
            self.short_site = prev.short_site;
        }
        Some(())
    }
}

pub(super) fn read_only(words: &[Token], plan: &PartialPlan, r: &Reader<'_>) -> bool {
    let [q] = plan.questions.as_slice() else {
        return false;
    };
    if !r.turns.last().is_some_and(|s| s.trim_end().ends_with('?'))
        || !continuous(words, r.turns)
        || !plan.caution.is_empty()
        || words.iter().any(|w| w.digit)
    {
        return false;
    }
    let mut tail = words;
    if let [cc, rest @ ..] = tail
        && r.r.cues.counted_pair.contains_key(&cc.key)
    {
        tail = rest
    }
    let [degree, modifier, rest @ ..] = tail else {
        return false;
    };
    if degree.span != q.degree || r.lex.lexical(&modifier.key, QUANTITY).is_none() {
        return false;
    }
    // A failed action comparison can still be a grammatical question.
    // A declarative clause or an event embedded after it is not.
    if let [items @ .., aux, subject, root] = rest
        && items.len() <= 2
        && (r.role(aux, Role::PastAux).is_some() || r.role(aux, Role::PresentAux).is_some())
        && (r.role(subject, Role::Speaker).is_some() || r.role(subject, Role::Group).is_some())
        && r.role(root, Role::Infinitive).is_some()
    {
        return true;
    }
    let clause = |w: &Token| {
        r.r.usage(w).tags.is_some_and(|row| {
            row.tags()
                .keys()
                .any(|tag| matches!(tag, Upos::Verb | Upos::Aux | Upos::Sconj | Upos::Cconj))
        })
    };
    // A trailing phrase cannot hide a second event. Accept only a
    // question about the speaker's own action.
    if let Some(at) = rest
        .iter()
        .take(3)
        .position(|w| r.role(w, Role::PastAux).is_some())
        && let [_, subject, root, after @ ..] = &rest[at..]
        && (r.role(subject, Role::Speaker).is_some() || r.role(subject, Role::Group).is_some())
        && r.role(root, Role::Infinitive).is_some()
        && !after.iter().any(clause)
    {
        return true;
    }
    let mut verbs = 0;
    for w in rest {
        if r.role(w, Role::CopularPlural).is_some() {
            verbs += 1;
            continue;
        }
        if clause(w) {
            return false;
        }
    }
    verbs == 1
}
