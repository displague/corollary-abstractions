//! Verify the disputed role without dropping the rest of a coordinated
//! observation. Each independently failed edge is a separate dependency.
use super::*;
use crate::predicates::PairCheck;
use std::cell::RefCell;

pub(super) struct Edge<'a> {
    pub number: &'a Token,
    pub items: &'a [Token],
    pub source: usize,
}
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Recheck {
    pub requests: Vec<Span>,
    pub checked: usize,
    pub evidence: Proof,
}

#[derive(Clone, Copy)]
enum Missing {
    Cardinal,
    Attribute,
}
struct Dispute<'a> {
    kind: Missing,
    edge: &'a Edge<'a>,
    at: Span,
}

impl Reader<'_> {
    fn seek_role(&self, dispute: &Dispute<'_>) -> Option<Proof> {
        let uses = &self.r.cues.nominal_uses;
        let edge = dispute.edge;
        let at = dispute.at;
        let original = at.text(self.turns)?.to_lowercase();
        let head = edge.items.last()?;
        match dispute.kind {
            Missing::Cardinal => {
                // A dictionary value and a NUM use are independent of
                // whether this particular spelling ever headed a nummod.
                let (n, _) = self.lex.numbers.lookup(&original)?;
                if edge.number.key != n.to_string() || edge.number.span != at {
                    return None;
                }
                Some(vec![
                    (at, *uses.cardinal.get(&original)?),
                    (at, edge.source),
                ])
            }
            Missing::Attribute => {
                let [word, _] = edge.items else { return None };
                if word.span != at
                    || word.key != original
                    || !word.word
                    || self.lex.lexical(&word.key, DISTRIBUTIVE).is_some()
                    || !self.r.units(word, &[]).attested_plural_lemmas.is_empty()
                    || self.r.usage(word).tags?.tags().keys().any(|k| {
                        matches!(
                            k,
                            Upos::Aux
                                | Upos::Adp
                                | Upos::Num
                                | Upos::Det
                                | Upos::Pron
                                | Upos::Part
                                | Upos::Cconj
                                | Upos::Sconj
                        )
                    })
                {
                    return None;
                }
                let [attr, noun] = *uses.attributes.get(&original)?;
                let [num, modifier, target] = uses.counted_attribute?;
                Some(vec![
                    (at, attr),
                    (head.span, noun),
                    (edge.number.span, num),
                    (at, modifier),
                    (head.span, target),
                ])
            }
        }
    }

    pub(super) fn verify_edges(
        &self,
        edges: [Edge<'_>; 2],
    ) -> Option<([(Span, Witnesses); 2], Option<Recheck>)> {
        let mut missing = vec![];
        let mut verified = vec![];
        for edge in &edges {
            let number = edge.number;
            let source = number.span.text(self.turns)?.to_lowercase();
            if self.lex.numbers.lookup(&source).is_some()
                && self
                    .r
                    .cues
                    .arguments
                    .line(&source, Role::Cardinal)
                    .is_none()
            {
                missing.push(Dispute {
                    kind: Missing::Cardinal,
                    edge,
                    at: number.span,
                });
            }
            let mut noun = Witnesses::default();
            let unit = if let Some(s) = self.counted_unit(edge.items, &mut noun) {
                s
            } else {
                let [modifier, head] = edge.items else {
                    return None;
                };
                // Never infer the head from a modifier. Preserve the
                // complete span and independently require a plural noun.
                noun = Witnesses::default();
                terms::nominal(std::slice::from_ref(head), self.r, self.lex, &mut noun)?;
                missing.push(Dispute {
                    kind: Missing::Attribute,
                    edge,
                    at: modifier.span,
                });
                extent(edge.items, self.turns)?
            };
            verified.push((unit, noun));
        }
        let verified = verified.try_into().ok()?;
        if missing.is_empty() {
            return Some((verified, None));
        }
        let bindings = missing
            .iter()
            .map(|d| Binding {
                alternatives: vec![Hypothesis {
                    reader: Specialist::Structure,
                    interpretation: d.at,
                    lineage: 0,
                    citations: vec![(d.edge.number.span, d.edge.source)],
                    confidence: None,
                }],
            })
            .collect::<Vec<_>>();
        let branches = missing
            .iter()
            .enumerate()
            .map(|(i, d)| Branch {
                inputs: vec![(i, d.at)],
            })
            .collect::<Vec<_>>();
        let checked = RefCell::new(vec![None; missing.len()]);
        let review = adjudication::bounded_with_evidence(
            &bindings,
            &branches,
            adjudication::Limits {
                proposals: 4,
                nodes: 8,
                requests: if self.lex.pair_check == PairCheck::NoReview {
                    0
                } else {
                    4
                },
            },
            |b| {
                let (at, token) = b.inputs[0];
                if let Some(proof) = &checked.borrow()[at]
                    && missing[at].at == token
                    && self.seek_role(&missing[at]).as_ref() == Some(proof)
                {
                    Ok(())
                } else {
                    Err(at)
                }
            },
            |at, _| {
                Some(Revision {
                    at,
                    admissible: [missing[at].at].into(),
                    evidence: self.seek_role(&missing[at])?,
                })
            },
            |binding, change| {
                let d = &missing[change.at];
                if binding.alternatives[0].interpretation != d.at
                    || change.admissible != [d.at].into()
                    || !change
                        .evidence
                        .iter()
                        .all(|(s, l)| *l > 0 && s.text(self.turns).is_some())
                    || self.seek_role(d).as_ref() != Some(&change.evidence)
                {
                    return false;
                }
                checked.borrow_mut()[change.at] = Some(change.evidence.clone());
                true
            },
        );
        review.accepted?;
        Some((
            verified,
            Some(Recheck {
                requests: review.revisions.iter().map(|x| missing[x.at].at).collect(),
                checked: review.evaluations,
                evidence: review
                    .revisions
                    .into_iter()
                    .flat_map(|x| x.evidence)
                    .collect(),
            }),
        ))
    }
}
