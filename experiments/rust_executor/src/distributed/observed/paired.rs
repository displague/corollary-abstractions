//! Two independently quantified nominals. Coordination can share a
//! predicate. It cannot authorize a sum, movement or omitted restriction.
use super::revisit::Edge;
use super::*;
use crate::grounding::Grounding;
use crate::predicates::{CONTENTS, PairCheck};

#[derive(Clone, PartialEq, Eq)]
pub struct Pair {
    pub amounts: [Span; 2],
    pub join: Span,
    pub event: Option<Action>,
    pub local: Option<Local>,
    pub contents: Option<Witness>,
    pub container_path: Vec<u32>,
    pub modifier: Option<u32>,
    pub proposals: Vec<(Span, Grounding)>,
    pub recheck: Option<Recheck>,
    /// Both attachment readings remain live for a final location
    /// unless the user separately locates the first counted group.
    pub trailing: bool,
    pub confirmed: Option<Span>,
    pub second_only: bool,
    pub intersection: Option<(Span, u64)>,
}

// Preserve historical state fingerprints when no new evidence was used.
impl std::fmt::Debug for Pair {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        let mut view = f.debug_struct("Pair");
        view.field("amounts", &self.amounts)
            .field("join", &self.join)
            .field("contents", &self.contents)
            .field("container_path", &self.container_path)
            .field("modifier", &self.modifier)
            .field("proposals", &self.proposals);
        if self.local.is_some() {
            view.field("local", &self.local);
        }
        if self.event.is_some() {
            view.field("event", &self.event);
        }
        if self.recheck.is_some() {
            view.field("recheck", &self.recheck);
        }
        if self.intersection.is_some() {
            view.field("intersection", &self.intersection);
        }
        if self.trailing {
            view.field("trailing", &self.trailing)
                .field("confirmed", &self.confirmed)
                .field("second_only", &self.second_only);
        }
        view.finish()
    }
}

impl Pair {
    pub(super) fn new(amounts: [Span; 2], join: Span) -> Self {
        Self {
            amounts,
            join,
            event: None,
            local: None,
            contents: None,
            container_path: vec![],
            modifier: None,
            proposals: vec![],
            recheck: None,
            trailing: false,
            confirmed: None,
            second_only: false,
            intersection: None,
        }
    }
    pub(super) fn json(&self, s: fn(Span) -> String) -> String {
        let sense = self.contents.map_or("null".into(), |w| {
            format!(r#"[{},"{:08}-v"]"#, s(w.span), w.synset)
        });
        let modifier = self
            .modifier
            .map_or("null".into(), |n| format!(r#""{n:08}-n""#));
        let anchors = Grounding::claims(&self.proposals, s);
        let mut extra = self.event.as_ref().map_or_else(String::new, |a| a.json(s));
        if let Some(ref l) = self.local {
            extra.push_str(&l.json(s));
        }
        if let Some(r) = &self.recheck {
            let requests = r
                .requests
                .iter()
                .copied()
                .map(s)
                .collect::<Vec<_>>()
                .join(",");
            let lines = r
                .evidence
                .iter()
                .map(|&(at, line)| format!("[{},{line}]", s(at)))
                .collect::<Vec<_>>()
                .join(",");
            extra.push_str(&format!(
                r#","recheck":{{"requests":[{requests}],"checked":{},"evidence":[{lines}]}}"#,
                r.checked
            ));
        }
        if let Some((source, value)) = self.intersection {
            extra.push_str(&format!(r#","intersection":[{},{value}]"#, s(source)));
        }
        if self.trailing {
            let live = if self.second_only {
                r#""second""#
            } else if self.confirmed.is_some() {
                r#""both""#
            } else {
                r#""both","second""#
            };
            extra.push_str(&format!(
                r#","site_scopes":[{live}],"confirmed_by":{}"#,
                self.confirmed.map_or("null".into(), s)
            ));
        }
        format!(
            r#"{{"amounts":[{},{}],"join":{},"contents":{sense},"container_path":{:?},"modifier":{modifier},"anchors":[{anchors}]{extra}}}"#,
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
                        && self.matches_site(c, place, reader)
                        && self.in_container(c) != same(place, c.place, reader.turns)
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
        if numbers.next().is_some() || right != at + 1 || left >= at {
            return None;
        }
        let mut pair = Pair::new([n.span, m.span], join.span);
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
        let mut fronted = None;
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
            let site = self.site_as(&ts[v + 1..], &mut grammar, true)?;
            (verb, site, extent(ts.get(v + 3..)?, self.turns)?, v)
        } else if let [prefix @ .., ex, verb] = &ts[..left]
            && let Some(&[e, v, _, _]) = self
                .r
                .cues
                .counted_subjects
                .get(&(ex.key.clone(), verb.key.clone()))
        {
            grammar.extend([
                (ex.span, e),
                (verb.span, v),
                (verb.span, self.r.present(verb)?),
            ]);
            let (location, end) = if prefix.is_empty() {
                // A final site can attach to the existential predicate
                // or just the nearest nominal. Keep both interpretations.
                let end = ts
                    .iter()
                    .enumerate()
                    .skip(right + 1)
                    .find(|(_, w)| self.r.cues.locus(&w.key).is_some())?
                    .0;
                pair.trailing = true;
                (&ts[end..], end)
            } else {
                let [p, s, v, x, y] = self.r.cues.nominal_uses.fronted?;
                fronted = Some(prefix.len());
                grammar.extend([
                    (prefix.last()?.span, p),
                    (ex.span, s),
                    (verb.span, v),
                    (ts[at - 1].span, x),
                    (ts.last()?.span, y),
                ]);
                (prefix, ts.len())
            };
            let place = self.site_as(location, &mut grammar, true)?;
            (verb, place, extent(location.get(2..)?, self.turns)?, end)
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
        if !continuous(ts, self.turns) {
            let split = fronted?;
            let gap = Span {
                start: ts[split - 1].span.end,
                end: ts[split].span.start,
                ..ts[split].span
            };
            if !continuous(&ts[..split], self.turns)
                || !continuous(&ts[split..], self.turns)
                || gap.text(self.turns)?.trim() != ","
            {
                return None;
            }
        }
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
        let ([one, two], recheck) = self.verify_edges([
            Edge {
                number: n,
                items: first,
                source: a,
            },
            Edge {
                number: m,
                items: second,
                source: b,
            },
        ])?;
        pair.recheck = recheck;
        let read = |number: &Token, (unit, noun): (Span, Witnesses)| {
            let value = number.key.parse::<u64>().ok().filter(|&v| v > 0)?;
            if self.head == Head::Joint && self.lex.pair_check != PairCheck::Advisory {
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
        let counts = [read(n, one)?, read(m, two)?];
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
