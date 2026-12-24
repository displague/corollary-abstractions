//! A short answer may supply the missing site or replace the questioned
//! noun. Never use a number as a choice of object or infer a transfer.
use super::*;

impl Observations {
    pub(super) fn disputed(&self) -> Option<(&ObservedCount, &ObservedCount)> {
        let pending = self
            .group_query
            .as_ref()
            .filter(|q| q.filter.is_none() && q.site.is_some());
        let c = self
            .counts
            .get(self.selected.or_else(|| pending.map(|_| 0))?)?;
        let p = self.pair(c)?;
        if !p.trailing || p.confirmed.is_some() || p.amounts[0] != c.amount {
            return None;
        }
        Some((c, self.counts.iter().find(|x| x.amount == p.amounts[1])?))
    }

    pub(super) fn resolve_site(
        &mut self,
        words: &[Token],
        reader: &Reader<'_>,
    ) -> Option<(Span, bool)> {
        let (c, other) = self.disputed()?;
        if self.selector.is_none() || !continuous(words, reader.turns) {
            return None;
        }
        let mut proof = vec![];
        let supplied = reader.site_as(words, &mut proof, true)?;
        let shared = same(supplied, c.place, reader.turns);
        let place = c.place;
        let readings = [true, false];
        let alternatives = readings.map(|shared| Hypothesis {
            reader: Specialist::Structure,
            interpretation: shared,
            lineage: 0,
            citations: vec![c.unit, other.unit, place],
            confidence: None,
        });
        let review = adjudication::bounded_with_evidence(
            &[Binding {
                alternatives: alternatives.into(),
            }],
            &readings.map(|v| Branch {
                inputs: vec![(0, v)],
            }),
            adjudication::Limits {
                proposals: 2,
                nodes: 3,
                requests: 1,
            },
            |b| Ok(b.inputs[0].1),
            |at, _| {
                Some(Revision {
                    at,
                    admissible: [shared].into(),
                    evidence: vec![c.unit, place, supplied],
                })
            },
            |_, change| {
                change.evidence == [c.unit, place, supplied]
                    && change.admissible == [shared].into()
                    && supplied.turn > place.turn
                    && same(place, supplied, reader.turns) == shared
            },
        );
        if review.accepted != Some(shared)
            || review.surviving != [usize::from(!shared)]
            || review.excluded != [(usize::from(shared), 1)]
        {
            return None;
        }
        let left = c.amount;
        let pair = self.pairs.iter_mut().find(|p| p.amounts[0] == left)?;
        pair.confirmed = Some(supplied);
        pair.second_only = !shared;
        let first = self.counts.iter_mut().find(|c| c.amount == left)?;
        first.grammar.extend(proof);
        if !shared {
            // A user can locate the first group separately. Never
            // derive a zero or a count at the old site from that reply.
            first.place = supplied;
            self.selected = None;
            self.requested = None;
            self.selector = None;
            self.surviving.clear();
            self.excluded.clear();
        }
        self.checked += review.evaluations;
        self.revisions += review.revisions.len();
        Some((supplied, shared))
    }

    /// A nominal question without a repeated verb needs a previous
    /// answered selection within the same assertion. The asserted noun
    /// must match in full. No nearest-noun or same-head substitution.
    pub(super) fn follow_unit(&mut self, words: &[Token], reader: &Reader<'_>) -> Option<Span> {
        let last = self.selected?;
        if self.pairs.len() != 1
            || self.counts.len() != 2
            || (self.selector.is_some() && self.disputed().is_some())
            || !reader.turns.last()?.trim_end().ends_with('?')
            || !continuous(words, reader.turns)
        {
            return None;
        }
        let mut tail = words;
        if let [cc, rest @ ..] = tail
            && reader.r.cues.counted_pair.contains_key(&cc.key)
        {
            tail = rest
        }
        if let [det, rest @ ..] = tail
            && reader.r.cues.definite.contains_key(&det.key)
        {
            tail = rest
        }
        let unit = extent(tail, reader.turns)?;
        if !same(
            self.counts[last].place,
            self.counts[1 - last].place,
            reader.turns,
        ) {
            return None;
        }
        self.requested = Some(unit);
        // Only inherit a site if its scope is settled.
        self.selector = (!self.pairs[0].trailing || self.pairs[0].confirmed.is_some())
            .then_some(self.counts[last].place);
        self.select(&[0, 1], reader)?;
        self.selected?;
        Some(unit)
    }
}
