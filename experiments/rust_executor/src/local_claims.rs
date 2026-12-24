//! Decide which of two source-addressed reports can satisfy a query. The
//! caller checks the event cores and supplies only proved site attachments.
use crate::adjudication::{
    Binding, Branch, Hypothesis, Limits, Revision, Specialist, bounded_with_evidence,
};
use crate::relation_inputs::Span;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Claim {
    pub amount: Span,
    pub item: Span,
    pub action: Span,
    pub actor: Span,
    pub property: Span,
    pub site: Option<Span>,
}

impl Claim {
    fn sources(self) -> impl Iterator<Item = Span> {
        [
            self.amount,
            self.item,
            self.action,
            self.actor,
            self.property,
        ]
        .into_iter()
        .chain(self.site)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Evidence {
    pub claims: [Claim; 2],
    pub sites: [Option<Span>; 2],
    pub validated: [bool; 2],
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Query {
    pub property: Option<Span>,
    pub site: Option<Span>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Decision {
    pub selected: Option<usize>,
    pub surviving: Vec<usize>,
    pub excluded: Vec<usize>,
    pub checked: usize,
    pub revisions: usize,
    /// Members with a missing premise that still matters to the decision.
    pub unresolved: Vec<usize>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Membership {
    Supported,
    Unknown,
    Refuted { requested: Span, reported: Span },
}

fn normalized(span: Span, turns: &[&str]) -> Option<String> {
    let text = span
        .text(turns)?
        .split_whitespace()
        .collect::<Vec<_>>()
        .join(" ");
    (!text.is_empty()).then(|| text.to_lowercase())
}

fn membership(e: &Evidence, i: usize, q: Query, turns: &[&str]) -> Membership {
    if !e.validated[i] {
        return Membership::Unknown;
    }
    let c = e.claims[i];
    let mut status = Membership::Supported;
    for (requested, reported) in [(q.property, Some(c.property)), (q.site, c.site)] {
        let Some(requested) = requested else { continue };
        let Some(reported) = reported else {
            status = Membership::Unknown;
            continue;
        };
        let a = normalized(requested, turns);
        let b = normalized(reported, turns);
        if a != b && Some(requested) == q.site {
            // Different case markers on the same address, or a dropped
            // qualifier, do not establish that the sites are separate.
            let left = a
                .as_deref()
                .unwrap_or_default()
                .split_whitespace()
                .collect::<Vec<_>>();
            let right = b
                .as_deref()
                .unwrap_or_default()
                .split_whitespace()
                .collect::<Vec<_>>();
            if left.last() == right.last()
                && (left.len() != right.len() || left.first() != right.first())
            {
                status = Membership::Unknown;
                continue;
            }
        }
        if a != b {
            return Membership::Refuted {
                requested,
                reported,
            };
        }
    }
    status
}

pub fn decide(e: &Evidence, q: Query, turns: &[&str], whole_frame: bool) -> Option<Decision> {
    for span in e
        .claims
        .iter()
        .flat_map(|c| c.sources())
        .chain(e.sites.into_iter().flatten())
        .chain(q.property)
        .chain(q.site)
    {
        normalized(span, turns)?;
    }
    let indices = [0usize, 1];
    let memberships = indices.map(|i| membership(e, i, q, turns));
    let missing_frame: Vec<_> = indices
        .into_iter()
        .filter(|&i| whole_frame && e.sites[i].is_some() && e.claims[i].site.is_none())
        .collect();
    let binding = Binding {
        alternatives: indices
            .into_iter()
            .map(|i| Hypothesis {
                interpretation: i,
                reader: Specialist::Structure,
                lineage: 0,
                citations: e.claims[i].sources().collect(),
                confidence: None,
            })
            .collect(),
    };
    let branches = indices.map(|i| Branch {
        inputs: vec![(0, i)],
    });
    let mut sought = false;
    let review = bounded_with_evidence(
        &[binding],
        &branches,
        Limits {
            proposals: 2,
            nodes: 4,
            requests: 2,
        },
        |branch| {
            let i = branch.inputs[0].1;
            if memberships[i] == Membership::Supported && missing_frame.is_empty() {
                Ok(i)
            } else {
                Err(0)
            }
        },
        |at, _| {
            if sought {
                return None;
            }
            sought = true;
            let mut revision = Revision {
                at,
                admissible: Default::default(),
                evidence: vec![],
            };
            for i in indices {
                if let Membership::Refuted {
                    requested,
                    reported,
                } = memberships[i]
                {
                    revision.evidence.extend([requested, reported]);
                } else {
                    revision.admissible.insert(i);
                }
            }
            (!revision.evidence.is_empty()).then_some(revision)
        },
        |binding, revision| {
            binding.alternatives.iter().all(|h| {
                let i = h.interpretation;
                match membership(e, i, q, turns) {
                    Membership::Refuted {
                        requested,
                        reported,
                    } => {
                        !revision.admissible.contains(&i)
                            && h.citations.contains(&reported)
                            && revision.evidence.contains(&requested)
                            && revision.evidence.contains(&reported)
                    }
                    _ => revision.admissible.contains(&i),
                }
            })
        },
    );
    let unresolved = indices
        .into_iter()
        .filter(|i| {
            missing_frame.contains(i)
                || (review.surviving.contains(i) && memberships[*i] == Membership::Unknown)
        })
        .collect();
    Some(Decision {
        selected: review.accepted,
        surviving: review.surviving,
        excluded: review.excluded.into_iter().map(|(i, _)| i).collect(),
        checked: review.evaluations,
        revisions: review.revisions.len(),
        unresolved,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    const TURNS: [&str; 3] = [
        "Ada put 7 red cups at North Hall",
        "Bea put 7 tan cups at South Hall",
        "RED at north hall",
    ];
    const fn s(turn: usize, start: usize, end: usize) -> Span {
        Span { turn, start, end }
    }
    const PROPERTY: Query = Query {
        property: Some(s(2, 0, 3)),
        site: None,
    };
    const BOTH: Query = Query {
        property: PROPERTY.property,
        site: Some(s(2, 4, 17)),
    };

    fn frame() -> Evidence {
        let claims = [0, 1].map(|i| Claim {
            actor: s(i, 0, 3),
            action: s(i, 4, 7),
            amount: s(i, 8, 9),
            property: s(i, 10, 13),
            item: s(i, 14, 18),
            site: Some(s(i, 19, 32)),
        });
        Evidence {
            claims,
            sites: claims.map(|c| c.site),
            validated: [true; 2],
        }
    }

    #[test]
    fn changing_the_cited_property_moves_the_selected_source() {
        let e = frame();
        let initial = decide(&e, PROPERTY, &TURNS, false).unwrap();
        assert_eq!(initial.selected, Some(0));
        assert_eq!(initial.surviving, [0]);
        assert_eq!(initial.excluded, [1]);
        assert_eq!((initial.checked, initial.revisions), (3, 1));
        let mut turns = TURNS;
        turns[0] = "Ada put 7 tan cups at North Hall";
        turns[1] = "Bea put 7 red cups at South Hall";
        assert_eq!(
            decide(&e, PROPERTY, &turns, false).unwrap().selected,
            Some(1)
        );
        turns[0] = "Ada put 7 red cups at South Hall";
        turns[1] = "Bea put 7 tan cups at North Hall";
        assert_eq!(decide(&e, PROPERTY, &turns, false).unwrap(), initial);
    }

    #[test]
    fn shared_value_does_not_merge_referents_and_a_site_clarifies() {
        let mut turns = TURNS;
        turns[1] = "Bea put 7 red cups at South Hall";
        let e = frame();
        let d = decide(&e, PROPERTY, &turns, false).unwrap();
        assert_eq!(d.selected, None);
        assert_eq!(d.surviving, [0, 1]);
        assert!(d.excluded.is_empty() && d.unresolved.is_empty());
        assert_eq!(decide(&e, BOTH, &turns, false).unwrap().selected, Some(0));
    }

    #[test]
    fn a_missing_attachment_blocks_only_its_dependants() {
        let mut e = frame();
        e.claims[1].site = None;
        let site = Query {
            property: None,
            ..BOTH
        };
        let ambiguous = decide(&e, site, &TURNS, false).unwrap();
        assert_eq!(ambiguous.selected, None);
        assert_eq!(ambiguous.surviving, [0, 1]);
        assert_eq!(ambiguous.unresolved, [1]);
        let proved = decide(&e, BOTH, &TURNS, false).unwrap();
        assert_eq!(proved.selected, Some(0));
        assert!(proved.unresolved.is_empty());
        let whole = decide(&e, PROPERTY, &TURNS, true).unwrap();
        assert_eq!(whole.selected, None);
        assert_eq!(whole.unresolved, [1]);
    }

    #[test]
    fn an_unchecked_core_cannot_support_or_exclude_a_member() {
        let mut e = frame();
        for i in [0, 1] {
            e.validated = [true; 2];
            e.validated[i] = false;
            let d = decide(&e, PROPERTY, &TURNS, false).unwrap();
            assert_eq!(d.selected, None);
            assert_eq!(d.unresolved, [i]);
            assert!(d.surviving.contains(&i));
        }
    }

    #[test]
    fn no_match_gives_no_quantity_and_malformed_citations_fail_closed() {
        let mut e = frame();
        let mut turns = TURNS;
        turns[2] = "TAN at north hall";
        let d = decide(&e, BOTH, &turns, false).unwrap();
        assert_eq!(d.selected, None);
        assert!(d.surviving.is_empty());
        assert_eq!(d.excluded, [0, 1]);
        e.claims[1].actor = s(1, 33, 44);
        assert_eq!(decide(&e, BOTH, &turns, false), None);
    }
}
