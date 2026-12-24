//! Project the direct objects of an asserted action, without turning
//! buying, packing or possession into permanent inventory or a place.
use super::revisit::Edge;
use super::*;
use crate::{
    grounding::Grounding,
    predicates::{ACTIVITY, PURCHASE, PairCheck},
};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Member {
    pub amount: Span,
    pub value: u64,
    pub unit: Span,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Action {
    pub subject: Span,
    pub predicate: Witness,
    pub members: [Member; 2],
    pub evidence: Proof,
}

impl Observations {
    pub(super) fn members(&self) -> Option<[Member; 2]> {
        if let [a, b] = self.counts.as_slice() {
            return Some([a, b].map(|c| Member {
                amount: c.amount,
                value: c.value,
                unit: c.unit,
            }));
        }
        let pair = self.pairs.first()?;
        pair.event
            .as_ref()
            .map(|e| e.members)
            .or_else(|| pair.local.as_ref().map(|e| e.members))
    }
}

impl Reader<'_> {
    fn action_sense(&self, verb: &Token) -> Option<Witness> {
        self.lex
            .possession(verb)
            .or_else(|| self.lex.sense(verb, &[PURCHASE, ACTIVITY, FILLING]))
    }

    pub(super) fn object_pair(&self, ts: &[Token]) -> Option<Pair> {
        let [subject, verb, n, left @ ..] = ts else {
            return None;
        };
        // Only unqualified, finite assertions with two quantified noun
        // phrases under one transitive predicate are eligible.
        if !n.digit || !continuous(ts, self.turns) || self.lex.pair_check == PairCheck::ExactUnit {
            return None;
        }
        let who = self
            .role(subject, Role::Speaker)
            .or_else(|| self.role(subject, Role::Group))?;
        let v = self.action_sense(verb)?;
        let uses = &self.r.cues.nominal_uses;
        let source = *uses.active.get(&verb.key)?;
        let at = left
            .iter()
            .position(|t| self.r.cues.counted_pair.contains_key(&t.key))?;
        let (first, rest) = left.split_at(at);
        let [join, m, second @ ..] = rest else {
            return None;
        };
        if first.len() != 2
            || second.len() != 2
            || !m.digit
            || first[1].key != second[1].key
            || first[0].key == second[0].key
        {
            return None;
        }
        let [a, h, c, b, k] = *self.r.cues.counted_pair.get(&join.key)?;
        let mut evidence = vec![
            (subject.span, who),
            (verb.span, source),
            (join.span, c),
            (n.span, a),
            (m.span, b),
            (first[1].span, h),
            (second[1].span, k),
        ];
        let proposals = if self.head == Head::Joint {
            Grounding::arguments(
                &tokenize(subject.span.turn, self.turns[subject.span.turn]),
                self.r,
                self.lex,
            )
        } else {
            vec![]
        };
        let (edges, recheck) = self.verify_edges([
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
        let mut member = |t: &Token, (unit, noun): &(Span, Witnesses)| {
            if self.head == Head::Joint
                && self.lex.pair_check != PairCheck::Advisory
                && !proposals
                    .iter()
                    .any(|(at, g)| *at == t.span && g.supports(*at, *unit))
            {
                return None;
            }
            evidence.extend(noun.lines.iter().map(|&line| (*unit, line)));
            Some(Member {
                amount: t.span,
                unit: *unit,
                value: t.key.parse::<u64>().ok().filter(|&v| v > 0)?,
            })
        };
        let members = [member(n, &edges[0])?, member(m, &edges[1])?];
        let mut pair = Pair::new([n.span, m.span], join.span);
        pair.event = Some(Action {
            subject: subject.span,
            predicate: v,
            members,
            evidence,
        });
        pair.proposals = proposals;
        pair.recheck = recheck;
        Some(pair)
    }
}

impl Action {
    // Bind both the question's speaker and the inflected verb to the
    // report. A synonym or changed tense alone does not identify an event.
    pub(super) fn corresponds(
        &self,
        tail: &[Token],
        r: &Reader<'_>,
        proof: &mut Proof,
    ) -> Option<()> {
        let [aux, actor, root] = tail else {
            return None;
        };
        let past = r.role(aux, Role::PastAux);
        let tense = past.or_else(|| r.role(aux, Role::PresentAux))?;
        if !same(self.subject, actor.span, r.turns)
            || r.action_sense(root)?.synset != self.predicate.synset
        {
            return None;
        }
        let source = self.predicate.span.text(r.turns)?.to_lowercase();
        let relation =
            r.r.cues
                .arguments
                .verb(&source, &root.key, past.is_some())?;
        proof.extend([
            (aux.span, tense),
            (root.span, relation),
            (
                actor.span,
                r.role(actor, Role::Speaker)
                    .or_else(|| r.role(actor, Role::Group))?,
            ),
        ]);
        Some(())
    }

    pub(super) fn json(&self, s: fn(Span) -> String) -> String {
        let evidence = self
            .evidence
            .iter()
            .map(|(a, l)| format!("[{},{l}]", s(*a)))
            .collect::<Vec<_>>()
            .join(",");
        let members = self
            .members
            .map(|m| format!("[{},{},{}]", s(m.amount), m.value, s(m.unit)))
            .join(",");
        format!(
            r#","action":{{"subject":{},"predicate":[{},"{:08}-v"],"members":[{}],"grammar":[{}]}}"#,
            s(self.subject),
            s(self.predicate.span),
            self.predicate.synset,
            members,
            evidence
        )
    }
}
