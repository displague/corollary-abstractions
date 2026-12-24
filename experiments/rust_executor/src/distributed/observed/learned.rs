//! Joint neural proposals checked against every word of the original clause.
use super::*;
use crate::grounding::Grounding;
use crate::predicates::{CONTENTS, INTERIOR};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Link {
    pub proposals: Grounding,
    pub contents: Option<Witness>,
    pub container_path: Vec<u32>,
    pub grammar: Proof,
}

impl Link {
    pub(super) fn json(&self, s: fn(Span) -> String) -> String {
        let list = self
            .proposals
            .tokens
            .iter()
            .copied()
            .map(s)
            .collect::<Vec<_>>()
            .join(",");
        let sense = self.contents.map_or("null".into(), |w| {
            format!(r#"[{},"{:08}-v"]"#, s(w.span), w.synset)
        });
        let grammar = self
            .grammar
            .iter()
            .map(|&(a, n)| format!("[{},{n}]", s(a)))
            .collect::<Vec<_>>()
            .join(",");
        format!(
            r#"{{"tokens":[{list}],"seeds":[17,43,89],"labels":{:?},"contents":{sense},"container_path":{:?},"grammar":[{grammar}]}}"#,
            self.proposals.labels, self.container_path
        )
    }
}

impl Reader<'_> {
    fn joint(&self, words: &[Token], query: bool) -> Option<Grounding> {
        if self.head != Head::Joint {
            return None;
        }
        let segment = span(words)?;
        // Cardinal normalization is for execution. Classify original forms.
        let raw = tokenize(segment.turn, self.turns[segment.turn]);
        let originals = raw
            .into_iter()
            .filter(|t| segment.start <= t.span.start && t.span.end <= segment.end)
            .collect::<Vec<_>>();
        if !originals
            .iter()
            .map(|t| t.span)
            .eq(words.iter().map(|t| t.span))
        {
            return None;
        }
        Grounding::read(&originals, query, self.r, self.lex)
    }

    fn container(&self, words: &[Token], name: Span, link: &mut Link) -> Option<Span> {
        let [det, rest @ ..] = words else { return None };
        if extent(rest, self.turns)? != name {
            return None;
        }
        link.grammar
            .push((det.span, *self.r.cues.definite.get(&det.key)?));
        link.container_path = self.lex.roles.container(&rest.last()?.key)?;
        if let [adj, _] = rest {
            for line in self.r.cues.adjective(&adj.key)? {
                link.grammar.push((adj.span, line));
            }
        }
        span(words)
    }

    fn checked(&self, ts: &[Token], proposal: Grounding) -> Option<(ObservedCount, Link)> {
        let p = proposal.accepted?;
        if !continuous(ts, self.turns) || ts.iter().filter(|t| t.digit).count() != 1 {
            return None;
        }
        let start = ts
            .iter()
            .position(|t| Some(t.span) == p.number && t.digit)?;
        let number = &ts[start];
        let value = number.key.parse::<u64>().ok().filter(|n| *n > 0)?;
        let v = ts.iter().position(|t| Some(t.span) == p.predicate)?;
        let verb = &ts[v];
        let mut link = Link {
            proposals: proposal,
            contents: None,
            container_path: vec![],
            grammar: vec![],
        };
        let mut noun = Witnesses::default();
        let (items, place) = if v < start {
            // Require an independently witnessed container and contents sense.
            if v + 1 != start {
                return None;
            }
            link.grammar
                .push((verb.span, *self.r.cues.singular_verbs.get(&verb.key)?));
            link.contents = Some(self.lex.sense(verb, &[CONTENTS])?);
            (
                &ts[start + 1..],
                self.container(&ts[..v], p.site?, &mut link)?,
            )
        } else {
            // A counted subject plus a copular spatial complement.
            if start != 0 || v <= start + 1 {
                return None;
            }
            link.grammar
                .push((verb.span, self.role(verb, Role::CopularPlural)?));
            link.grammar.push((verb.span, self.r.present(verb)?));
            let location = &ts[v + 1..];
            if extent(location.get(2..)?, self.turns)? != p.site? {
                return None;
            }
            (&ts[start + 1..v], self.site(location, &mut link.grammar)?)
        };
        let unit = self.counted_unit(items, &mut noun)?;
        if unit != p.item? {
            return None;
        }
        Some((
            ObservedCount {
                predicate: verb.span,
                actor: None,
                placement: None,
                amount: number.span,
                value,
                unit,
                place,
                restriction: None,
                inherited: None,
                grammar: vec![],
                noun,
            },
            link,
        ))
    }

    pub(super) fn read_count(
        &self,
        ts: &[Token],
        shared: Option<(&ObservedCount, &Token)>,
        links: &mut Vec<Link>,
    ) -> Option<ObservedCount> {
        let learned = self
            .joint(ts, false)
            .and_then(|proposal| self.checked(ts, proposal));
        // A subject-as-container predicate cannot be inherited as a
        // placement predicate on an elliptical second conjunct.
        let inherit = shared.filter(|(c, _)| {
            !links.iter().any(|l| {
                l.contents.is_some()
                    && l.proposals
                        .accepted
                        .is_some_and(|p| p.number == Some(c.amount))
            })
        });
        let structural = self.clause_count(ts, inherit);
        match (structural, learned) {
            (Some(a), Some((b, _)))
                if (a.amount, a.unit, a.place, a.predicate)
                    != (b.amount, b.unit, b.place, b.predicate) =>
            {
                None
            }
            (Some(a), _) => Some(a),
            (None, Some((b, link))) => {
                links.push(link);
                Some(b)
            }
            _ => None,
        }
    }

    pub(super) fn read_selector(
        &self,
        q: &[Token],
        requested: Span,
        tail: &[Token],
    ) -> Option<(Span, Link)> {
        let proposals = self.joint(q, true)?;
        let p = proposals.accepted?;
        if p.item != Some(requested) {
            return None;
        }
        let mut link = Link {
            proposals,
            contents: None,
            container_path: vec![],
            grammar: vec![],
        };
        let place = if p.predicate.is_none() {
            if extent(tail.get(2..)?, self.turns)? != p.site? {
                return None;
            }
            self.site(tail, &mut link.grammar)?
        } else {
            let [aux, subject @ .., verb] = tail else {
                return None;
            };
            if Some(verb.span) != p.predicate {
                return None;
            }
            link.grammar
                .push((aux.span, self.role(aux, Role::PresentAux)?));
            link.grammar
                .push((verb.span, self.role(verb, Role::Infinitive)?));
            link.contents = Some(self.lex.sense(verb, &[CONTENTS])?);
            self.container(subject, p.site?, &mut link)?
        };
        Some((place, link))
    }
}

impl Observations {
    pub(super) fn link(&self, c: &ObservedCount) -> Option<&Link> {
        self.links.iter().find(|l| {
            l.proposals
                .accepted
                .is_some_and(|p| p.number == Some(c.amount))
        })
    }

    // A container subject can agree with an explicit interior only.
    // Do not equate placement on, under or near a crate with its contents.
    pub(super) fn matches_site(&self, c: &ObservedCount, s: Span, reader: &Reader<'_>) -> bool {
        let turns = reader.turns;
        if same(s, c.place, turns) || same(s, c.full(), turns) {
            return true;
        }
        if c.restriction.is_some() || reader.head != Head::Joint {
            return false;
        }
        let interior = |at: Span, name: Span| -> Option<bool> {
            let raw = at.text(turns)?;
            let mut words = raw.split_whitespace();
            let case = words.next()?.to_lowercase();
            reader.r.cues.locus(&case)?;
            reader.lex.lexical(&case, INTERIOR)?;
            Some(
                words
                    .map(str::to_lowercase)
                    .eq(name.text(turns)?.split_whitespace().map(str::to_lowercase)),
            )
        };
        if self.link(c).is_some_and(|l| l.contents.is_some()) {
            interior(s, c.place) == Some(true)
        } else if self.links.iter().any(|l| {
            l.contents.is_some()
                && l.proposals
                    .accepted
                    .is_some_and(|p| p.number.is_none() && p.site.is_some_and(|a| a.turn == s.turn))
        }) {
            c.placement.is_none() && interior(c.place, s) == Some(true)
        } else {
            false
        }
    }
}
