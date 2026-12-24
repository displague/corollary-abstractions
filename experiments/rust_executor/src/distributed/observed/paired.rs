//! Two independently quantified nominals. Coordination can share a
//! predicate. It cannot authorize a sum, movement or omitted restriction.
use super::*;
use crate::grounding::Grounding;
use crate::predicates::CONTENTS;

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Pair {
    pub amounts: [Span; 2],
    pub join: Span,
    pub contents: Option<Witness>,
    pub container_path: Vec<u32>,
    pub modifier: Option<u32>,
    pub proposals: Vec<(Span, Grounding)>,
}

impl Pair {
    pub(super) fn json(&self, s: fn(Span) -> String) -> String {
        let sense = self.contents.map_or("null".into(), |w| {
            format!(r#"[{},"{:08}-v"]"#, s(w.span), w.synset)
        });
        let modifier = self
            .modifier
            .map_or("null".into(), |n| format!(r#""{n:08}-n""#));
        let anchors = Grounding::claims(&self.proposals, s);
        format!(
            r#"{{"amounts":[{},{}],"join":{},"contents":{sense},"container_path":{:?},"modifier":{modifier},"anchors":[{anchors}]}}"#,
            s(self.amounts[0]),
            s(self.amounts[1]),
            s(self.join),
            self.container_path
        )
    }
}

impl Observations {
    pub(super) fn query_place(&self, ws: &[Token], reader: &Reader<'_>) -> Option<Span> {
        reader.requested_site(ws).or_else(|| {
            // An exact mention can reuse the original compound proof.
            let place = span(ws)?;
            if !continuous(ws, reader.turns) {
                return None;
            }
            self.counts
                .iter()
                .any(|c| {
                    self.pair(c).is_some()
                        && self.in_container(c)
                        && self.matches_site(c, place, reader)
                        && !same(place, c.place, reader.turns)
                })
                .then_some(place)
        })
    }
    pub(super) fn pair(&self, c: &ObservedCount) -> Option<&Pair> {
        self.pairs.iter().find(|p| p.amounts.contains(&c.amount))
    }
    pub(super) fn in_container(&self, c: &ObservedCount) -> bool {
        self.link(c).is_some_and(|l| l.contents.is_some())
            || self.pair(c).is_some_and(|p| p.contents.is_some())
    }

    // Clarification must have two live referents at this site. Choosing
    // the unit leaves the other original report available on later turns.
    pub(super) fn unit_choice(&self) -> bool {
        self.requested.is_none()
            && self.surviving.len() == 2
            && self.pairs.len() == 1
            && self.counts.len() == 2
    }
    pub(super) fn clarify_unit(&mut self, tail: &[Token], reader: &Reader<'_>) -> Option<()> {
        let [a, b] = self.counts.as_slice() else {
            return None;
        };
        if self.pairs.len() != 1 || !same(a.place, b.place, reader.turns) {
            return None;
        }
        let [verb, rest @ ..] = tail else { return None };
        reader.role(verb, Role::CopularPlural)?;
        let rest = match rest {
            [ex, loc @ ..]
                if reader
                    .r
                    .cues
                    .counted_subjects
                    .contains_key(&(ex.key.clone(), verb.key.clone())) =>
            {
                loc
            }
            _ => rest,
        };
        self.selector = Some(self.query_place(rest, reader)?);
        self.sum = None;
        self.select(&[0, 1], reader)?;
        self.unit_choice().then_some(())
    }
}

impl Reader<'_> {
    pub(super) fn paired(&self, ts: &[Token], at: usize) -> Option<([ObservedCount; 2], Pair)> {
        let join = &ts[at];
        let [a, h, c, b, k] = *self.r.cues.counted_pair.get(&join.key)?;
        let mut numbers = ts.iter().enumerate().filter(|(_, w)| w.digit);
        let (left, n) = numbers.next()?;
        let (right, m) = numbers.next()?;
        if numbers.next().is_some() || right != at + 1 || left >= at || !continuous(ts, self.turns)
        {
            return None;
        }
        let mut pair = Pair {
            amounts: [n.span, m.span],
            join: join.span,
            contents: None,
            container_path: vec![],
            modifier: None,
            proposals: vec![],
        };
        if self.head == Head::Joint {
            let segment = span(ts)?;
            let raw = tokenize(segment.turn, self.turns[segment.turn])
                .into_iter()
                .filter(|t| segment.start <= t.span.start && t.span.end <= segment.end)
                .collect::<Vec<_>>();
            if !raw.iter().map(|t| t.span).eq(ts.iter().map(|t| t.span)) {
                return None;
            }
            pair.proposals = Grounding::arguments(&raw, self.r, self.lex);
        }

        let mut grammar = vec![];
        let (verb, site, name, end) = if left == 0 {
            // The plural copula follows BOTH subjects. A trailing
            // preposition on the second object alone would not suffice.
            let mut verbs =
                ts.iter().enumerate().skip(right + 1).filter_map(|(i, t)| {
                    self.role(t, Role::CopularPlural).map(|line| (i, t, line))
                });
            let (v, verb, line) = verbs.next()?;
            if verbs.next().is_some() {
                return None;
            }
            grammar.extend([(verb.span, line), (verb.span, self.r.present(verb)?)]);
            let site = self.site(&ts[v + 1..], &mut grammar)?;
            (verb, site, extent(ts.get(v + 3..)?, self.turns)?, v)
        } else {
            // The site is the definite subject of a witnessed contents
            // relation. Do not propagate a site from one conjunct.
            let [det, description @ .., verb] = &ts[..left] else {
                return None;
            };
            let name = extent(description, self.turns)?;
            grammar.extend([
                (det.span, *self.r.cues.definite.get(&det.key)?),
                (verb.span, *self.r.cues.singular_verbs.get(&verb.key)?),
            ]);
            pair.contents = Some(self.lex.sense(verb, &[CONTENTS])?);
            pair.container_path = self.lex.roles.container(&description.last()?.key)?;
            pair.modifier = self.description(description, &mut grammar)?;
            (verb, span(&ts[..left - 1])?, name, ts.len())
        };
        let first = &ts[left + 1..at];
        let second = &ts[right + 1..end];
        let x = first.last()?;
        let y = second.last()?;
        // Do not collapse an unqualified category and its subset.
        if x.key == y.key && (first.len() == 1 || second.len() == 1) {
            return None;
        }
        grammar.extend([
            (n.span, a),
            (x.span, h),
            (join.span, c),
            (m.span, b),
            (y.span, k),
        ]);
        let read = |number: &Token, items: &[Token]| {
            let mut noun = Witnesses::default();
            let unit = self.counted_unit(items, &mut noun)?;
            let value = number.key.parse::<u64>().ok().filter(|&v| v > 0)?;
            if self.head == Head::Joint {
                let (_, g) = pair
                    .proposals
                    .iter()
                    .find(|(anchor, _)| *anchor == number.span)?;
                if !g.supports(number.span, unit)
                    || g.accepted.is_some_and(|p| {
                        p.item != Some(unit)
                            || p.number != Some(number.span)
                            || p.predicate != Some(verb.span)
                            || p.site != Some(name)
                    })
                {
                    return None;
                }
            }
            Some(ObservedCount {
                predicate: verb.span,
                actor: None,
                placement: None,
                amount: number.span,
                value,
                unit,
                place: site,
                restriction: None,
                inherited: None,
                grammar: grammar.clone(),
                noun,
            })
        };
        let counts = [read(n, first)?, read(m, second)?];
        if same(counts[0].unit, counts[1].unit, self.turns) {
            return None;
        }
        Some((counts, pair))
    }

    // A lexical modifier can be a noun. Preserve its spelling as part
    // of the address, never equate it with an unqualified site.
    pub(super) fn description(
        &self,
        description: &[Token],
        proof: &mut Proof,
    ) -> Option<Option<u32>> {
        if let [adj, _] = description {
            if let Some(lines) = self.r.cues.adjective(&adj.key) {
                proof.extend(lines.map(|l| (adj.span, l)));
            } else if let Some(tags) = self.r.usage(adj).tags.map(|t| t.tags())
                && tags.len() == 1
                && let Some(proper) = tags.get(&Upos::Propn)
            {
                // A name is an opaque local identifier. No substitution,
                // material type or ownership follows from a proper tag.
                proof.push((adj.span, proper.first_line));
            } else {
                let mut evidence = Witnesses::default();
                terms::modifier_supported(description, self.r, self.lex, &mut evidence)?;
                proof.extend(evidence.lines.into_iter().map(|l| (adj.span, l)));
                return Some(evidence.modifier);
            }
        }
        Some(None)
    }
}
