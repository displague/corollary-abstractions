//! Independent argument evidence for an asserted event. A noun count
//! does not imply present custody. A conflicting spatial link must be
//! rechecked only if the requested answer actually depends on it.
use super::*;
use crate::{
    grounding::Grounding,
    local_claims::{self, Claim, Evidence, Query},
    predicates::PairCheck,
};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Local {
    pub evidence: Evidence,
    pub members: [Member; 2],
    pub verb: String,
    pub senses: Vec<u32>,
    pub noun_forms: Vec<u32>,
    pub grammar: Proof,
    pub disputed: [bool; 2],
    pub unresolved: Vec<usize>,
    pub role_checks: Vec<Span>,
}

impl Reader<'_> {
    // A location is a separate slot of a local claim. Do not infer
    // membership of one group from the case phrase of the other.
    pub(super) fn case_phrase(&self, ts: &[Token], proof: &mut Proof) -> Option<Span> {
        // An unexpanded local name can identify an event qualifier.
        // It supplies no geographical identity outside this report.
        if let [prep, name] = ts
            && name.word
            && name.span.text(self.turns)?.chars().next()?.is_uppercase()
        {
            let [a, b] = *self.r.cues.nominal_uses.named_case.get(&prep.key)?;
            proof.extend([(prep.span, a), (name.span, b)]);
            return span(ts);
        }
        if let Some(place) = self.site_as(ts, proof, true) {
            return Some(place);
        }
        let [prep, det, desc @ ..] = ts else {
            return None;
        };
        let [a, b] = self.r.cues.goal(&prep.key)?;
        let article = *self.r.cues.definite.get(&det.key)?;
        extent(desc, self.turns)?;
        let noun = desc.last()?;
        if self.r.observed_singular(&noun.key).is_none() {
            self.lex.noun(&noun.key)?;
        }
        if let [adj, _] = desc {
            let [x, y] = self.r.cues.adjective(&adj.key)?;
            proof.extend([(adj.span, x), (adj.span, y)]);
        }
        proof.extend([(prep.span, a), (prep.span, b), (det.span, article)]);
        span(ts)
    }

    pub(super) fn local_pair(&self, ts: &[Token]) -> Option<Pair> {
        if matches!(
            self.lex.pair_check,
            PairCheck::BeforeClaims | PairCheck::ExactUnit
        ) || !continuous(ts, self.turns)
        {
            return None;
        }
        let [actor, verb, body @ ..] = ts else {
            return None;
        };
        let who = self
            .role(actor, Role::Speaker)
            .or_else(|| self.role(actor, Role::Group))?;
        let (root, senses, past) = self.lex.forms.past(verb, self.r)?;
        let cues = &self.r.cues;
        let [s, v, o] = cues.nominal_uses.subject_object?;
        let mut proof = vec![(actor.span, who), (actor.span, s), (verb.span, v)];
        proof.extend(past.into_iter().map(|l| (verb.span, l)));
        let at = body
            .iter()
            .position(|t| cues.counted_pair.contains_key(&t.key))?;
        let (left, rest) = body.split_at(at);
        let [join, right @ ..] = rest else {
            return None;
        };
        let [n, h, c, m, k] = *cues.counted_pair.get(&join.key)?;
        proof.push((join.span, c));
        let mut sites = [None; 2];
        let mut members = vec![];
        let mut forms = vec![];
        let mut props = vec![];
        let mut heads = vec![];
        for (i, (tokens, num, head)) in [(left, n, h), (right, m, k)].into_iter().enumerate() {
            let [quantity, modifier, noun, place @ ..] = tokens else {
                return None;
            };
            if !quantity.digit || !modifier.word || !noun.word {
                return None;
            }
            if !place.is_empty() {
                sites[i] = Some(self.case_phrase(place, &mut proof)?);
            }
            let items = &tokens[1..3];
            let mut evidence = Witnesses::default();
            if terms::nominal(items, self.r, self.lex, &mut evidence).is_none() {
                // OEWN noun forms keep their full set of senses. This
                // authorizes the spelling in a counted nominal only.
                forms = self.lex.forms.noun_forms(&noun.key)?;
                terms::modifier_supported(items, self.r, self.lex, &mut evidence)?;
            }
            if self.lex.lexical(&modifier.key, DISTRIBUTIVE).is_some() {
                return None;
            }
            proof.extend(evidence.lines.into_iter().map(|l| (noun.span, l)));
            proof.extend([(quantity.span, num), (noun.span, head), (noun.span, o)]);
            let value = quantity.key.parse::<u64>().ok().filter(|v| *v > 0)?;
            members.push(Member {
                amount: quantity.span,
                value,
                unit: extent(items, self.turns)?,
            });
            props.push(modifier.span);
            heads.push(noun.span);
        }
        let members: [Member; 2] = members.try_into().ok()?;
        if !same(heads[0], heads[1], self.turns) || same(props[0], props[1], self.turns) {
            return None;
        }
        let mut pair = Pair::new(members.map(|m| m.amount), join.span);
        let mut disputed = [false; 2];
        if self.head == Head::Joint {
            let raw = tokenize(actor.span.turn, self.turns[actor.span.turn]);
            if !raw.iter().map(|t| t.span).eq(ts.iter().map(|t| t.span)) {
                return None;
            }
            pair.proposals = Grounding::arguments(&raw, self.r, self.lex);
            for (i, m) in members.iter().enumerate() {
                let proposal = pair
                    .proposals
                    .iter()
                    .find(|(at, _)| *at == m.amount)
                    .map(|(_, g)| g);
                if self.lex.pair_check != PairCheck::Advisory
                    && !proposal.is_some_and(|g| g.supports(m.amount, m.unit))
                {
                    return None;
                }
                if let Some(place) = sites[i] {
                    disputed[i] = !proposal.and_then(|g| g.accepted).is_some_and(|p| {
                        p.number == Some(m.amount)
                            && p.item == Some(m.unit)
                            && p.predicate == Some(verb.span)
                            && p.site
                                .is_some_and(|s| s.start >= place.start && s.end == place.end)
                    });
                }
            }
        }
        // A lone trailing phrase has competing scopes. In either
        // policy, do not decide its scope by proximity alone.
        if sites[0].is_none() && sites[1].is_some() {
            disputed[1] = true;
        }
        let claims = [0, 1].map(|i| Claim {
            amount: members[i].amount,
            item: members[i].unit,
            action: verb.span,
            actor: actor.span,
            property: props[i],
            site: sites[i].filter(|_| !disputed[i]),
        });
        pair.local = Some(Local {
            evidence: Evidence {
                claims,
                sites,
                validated: [true; 2],
            },
            members,
            verb: root,
            senses,
            noun_forms: forms,
            grammar: proof,
            disputed,
            unresolved: vec![],
            role_checks: vec![],
        });
        Some(pair)
    }
}

impl Local {
    pub(super) fn action<'t>(
        &self,
        tail: &'t [Token],
        reader: &Reader<'_>,
        proof: &mut Proof,
    ) -> Option<(&'t [Token], bool)> {
        let [aux, actor, verb, rest @ ..] = tail else {
            return None;
        };
        let line = reader.role(aux, Role::PastAux)?;
        let matches =
            same(actor.span, self.evidence.claims[0].actor, reader.turns) && verb.key == self.verb;
        if !matches && (!actor.word || !verb.word) {
            return None;
        }
        proof.push((aux.span, line));
        Some((rest, matches))
    }

    pub(super) fn decide(
        &mut self,
        query: &GroupQuery,
        reader: &Reader<'_>,
    ) -> Option<local_claims::Decision> {
        let q = Query {
            property: query.filter,
            site: query.site,
        };
        let whole = reader.lex.pair_check == PairCheck::WholeFrame;
        let decide = |e| local_claims::decide(e, q, reader.turns, whole);
        let mut decision = decide(&self.evidence)?;
        // Only revisit a disputed site when a site was requested, or
        // when running the matched whole-frame control. Independent
        // evidence must bind TWO parallel case phrases, not one trailer.
        if !decision.unresolved.is_empty()
            && (q.site.is_some() || whole)
            && reader.lex.pair_check != PairCheck::NoReview
            && let [Some(a), Some(b)] = self.evidence.sites
            && !same(a, b, reader.turns)
        {
            let mut revised = self.evidence;
            let mut checks = vec![];
            for (i, site) in [a, b].into_iter().enumerate() {
                let member = self.members[i];
                let source = reader.turns.get(site.turn)?;
                let words = tokenize(site.turn, source);
                let case = words.iter().position(|t| t.span.start == site.start)?;
                let end = words.iter().position(|t| t.span.end == site.end)?;
                if words.get(case.checked_sub(1)?)?.span.end != member.unit.end
                    || site.turn != member.unit.turn
                    || reader.case_phrase(words.get(case..=end)?, &mut vec![])? != site
                {
                    return None;
                }
                if revised.claims[i].site.is_none() {
                    revised.claims[i].site = Some(site);
                    checks.push(site);
                }
            }
            let mut next = decide(&revised)?;
            next.checked += decision.checked;
            next.revisions += decision.revisions + checks.len();
            self.role_checks.extend(checks);
            self.evidence = revised;
            decision = next;
        }
        self.unresolved = decision.unresolved.clone();
        Some(decision)
    }

    pub(super) fn json(&self, s: fn(Span) -> String) -> String {
        let opt = |p: Option<Span>| p.map_or("null".to_owned(), s);
        let rows=self.evidence.claims.iter().enumerate().map(|(i,c)|format!(
            r#"{{"actor":{},"action":{},"amount":{},"value":{},"item":{},"property":{},"reported_site":{},"checked_site":{},"disputed":{}}}"#,
            s(c.actor),s(c.action),s(c.amount),self.members[i].value,s(c.item),s(c.property),opt(self.evidence.sites[i]),opt(c.site),self.disputed[i]
        )).collect::<Vec<_>>().join(",");
        let checks = self
            .role_checks
            .iter()
            .copied()
            .map(s)
            .collect::<Vec<_>>()
            .join(",");
        let lines = self
            .grammar
            .iter()
            .map(|(at, l)| format!("[{},{l}]", s(*at)))
            .collect::<Vec<_>>()
            .join(",");
        format!(
            r#","local_claims":{{"claims":[{rows}],"verb_senses":{:?},"noun_forms":{:?},"grammar":[{lines}],"site_rechecks":[{checks}],"unresolved":{:?}}}"#,
            self.senses, self.noun_forms, self.unresolved
        )
    }
}
