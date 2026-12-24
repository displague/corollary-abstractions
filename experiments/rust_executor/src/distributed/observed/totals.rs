//! Add reported counts only when nothing in the reports allows two of
//! them to be the same group. The reply still states that premise.
use super::*;

pub(in crate::distributed) struct Cue {
    pub span: Span,
    pub words: usize,
    pub evidence: Proof,
}

impl Reader<'_> {
    /// An adverb with the dictionary sense of a complete count, or a
    /// word for the full quantity in a case phrase that the treebank
    /// attaches to a cardinal.
    pub(in crate::distributed) fn total_cue(&self, tail: &[Token]) -> Option<Cue> {
        let last = tail.last()?;
        if self.lex.lexical(&last.key, TOTAL).is_some() {
            return Some(Cue {
                span: last.span,
                words: 1,
                evidence: vec![],
            });
        }
        let [.., case, word] = tail else { return None };
        self.lex
            .lexical(&word.key, crate::predicates::WHOLE_AMOUNT)?;
        let pair = (case.key.clone(), word.key.clone());
        let &[a, b] = self.r.cues.nominal_uses.total_case.get(&pair)?;
        Some(Cue {
            span: span(&[case.clone(), word.clone()])?,
            words: 2,
            evidence: vec![(case.span, a), (word.span, b)],
        })
    }
}

/// Can both phrases name one place? "The shelf" may be "the top shelf".
/// The case marker is ignored, since "on" and "in" can share a referent.
fn may_coincide(a: Span, b: Span, turns: &[&str]) -> Option<bool> {
    let words = |s: Span| -> Option<Vec<String>> {
        Some(
            s.text(turns)?
                .to_lowercase()
                .split_whitespace()
                .skip(2)
                .map(str::to_owned)
                .collect(),
        )
    };
    let (a, b) = (words(a)?, words(b)?);
    Some(a.is_empty() || b.is_empty() || a.ends_with(&b) || b.ends_with(&a))
}

impl Observations {
    /// Every report about the item must take part. Leaving one out would
    /// answer a narrower question than the one that was asked.
    pub(super) fn add(
        &mut self,
        mark: Span,
        eligible: Vec<usize>,
        requested: Span,
        turns: &[&str],
    ) -> Option<()> {
        let dropped = self.preference.map(|(_, _, i)| i);
        let mentioned: Vec<_> = (0..self.counts.len())
            .filter(|&i| same(self.counts[i].unit, requested, turns) && Some(i) != dropped)
            .collect();
        let members: Vec<_> = eligible
            .into_iter()
            .filter(|&i| Some(i) != dropped)
            .collect();
        if self.selector.is_some() || members.len() < 2 || members != mentioned {
            return None;
        }
        let first = &self.counts[members[0]];
        let mut value = 0u64;
        for (k, &i) in members.iter().enumerate() {
            let c = &self.counts[i];
            let alike = match (c.actor, first.actor) {
                (None, None) => c.placement.is_none() && first.placement.is_none(),
                (Some(a), Some(b)) => {
                    same(a, b, turns)
                        && c.placement
                            .as_ref()
                            .zip(first.placement.as_ref())
                            .is_some_and(|(x, y)| x.synset == y.synset)
                }
                _ => false,
            };
            // A restriction can nest one reported place inside another.
            // An unconfirmed trailing place leaves a member unlocated.
            if !alike
                || c.restriction.is_some()
                || self.in_container(c) != self.in_container(first)
                || self
                    .pair(c)
                    .is_some_and(|p| p.trailing && p.confirmed.is_none())
            {
                return None;
            }
            for &j in &members[..k] {
                if may_coincide(self.counts[j].place, c.place, turns)? {
                    return None;
                }
            }
            let next = value.checked_add(c.value)?;
            if next.checked_sub(c.value) != Some(value) {
                return None;
            }
            value = next;
        }
        self.sum = Some((mark, value));
        self.selected = None;
        self.excluded.clear();
        self.checked = members.len();
        self.surviving = members;
        self.revisions = 0;
        Some(())
    }

    pub(super) fn sum_reply(&self, value: u64, turns: &[&str]) -> Option<Reply> {
        let members: Vec<_> = self.surviving.iter().map(|&i| &self.counts[i]).collect();
        let list = |items: Vec<String>| {
            let (last, rest) = items.split_last()?;
            Some(format!("{} and {last}", rest.join(", ")))
        };
        let places = members
            .iter()
            .map(|c| {
                let case = if self.in_container(c) { "in " } else { "" };
                Some(format!("{case}{}", c.place.text(turns)?.to_lowercase()))
            })
            .collect::<Option<Vec<_>>>()?;
        let mut used: Vec<_> = members.iter().map(|c| c.amount.turn + 1).collect();
        used.dedup();
        let source = match used.as_slice() {
            [t] => format!("turn {t}"),
            _ => format!(
                "turns {}",
                list(used.iter().map(ToString::to_string).collect())?
            ),
        };
        Some(Reply::new(
            Kind::Answer,
            format!(
                "If the groups {} are separate, that comes to {value} {}. I used {source} and added {}.",
                list(places)?,
                members.first()?.unit.text(turns)?,
                list(members.iter().map(|c| c.value.to_string()).collect())?,
            ),
        ))
    }

    /// A question changes nothing it asks about. Drop the failed read and
    /// keep the reports. An embedded clause may describe a change.
    pub(super) fn after_failed_question(
        mut self,
        words: &[Token],
        plan: &PartialPlan,
        reader: &Reader<'_>,
    ) -> Option<Self> {
        let end = words.len() - reader.total_cue(words).map_or(0, |c| c.words);
        if !groups::read_only(&words[..end], plan, reader) {
            return None;
        }
        self.links
            .retain(|l| l.proposals.accepted.is_some_and(|p| p.number.is_some()));
        Some(Self {
            counts: self.counts,
            pairs: self.pairs,
            links: self.links,
            preference: self.preference,
            ..Self::default()
        })
    }
}
