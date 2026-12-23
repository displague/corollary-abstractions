//! Joint question and rate evidence over source addresses. Unit
//! identity is a constraint on the proposal, never supervision for
//! the learned head scores. No transaction or possession is recorded.
use crate::{
    language::{Resources, Transcript},
    predicates::{BARTER, EQUIVALENT, POWER, PURCHASE, Predicates, QUANTITY, VALUE, Witness},
    relation_inputs::{Scene, Span, Token},
};

/// Fixed component ablations for offline replay through the library.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Policy {
    Before,
    RateOnly,
    RequestOnly,
    Structural,
    Joint,
}
impl Policy {
    pub(crate) fn rates(self) -> bool {
        matches!(self, Self::Joint | Self::Structural | Self::RateOnly)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Link {
    Prior,
    Power,
    Exchange(Span, usize),
    Valuation(Span, usize),
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) struct Relation {
    pub verb: Witness,
    link: Link,
}
impl Relation {
    pub fn ordinary(verb: Witness) -> Self {
        Self {
            verb,
            link: Link::Prior,
        }
    }
    pub fn extended(self) -> bool {
        self.link != Link::Prior
    }
    pub fn extra(self) -> Option<Span> {
        match self.link {
            Link::Exchange(s, _) | Link::Valuation(s, _) => Some(s),
            _ => None,
        }
    }
    pub fn extend(between: &[Token], lex: &Predicates, r: &Resources) -> Option<Self> {
        let (verb, link) = match between {
            [v, adj] if lex.lexical(&adj.key, VALUE).is_some() => (
                lex.copula(v)?,
                Link::Valuation(adj.span, *r.cues.copulas.get(&v.key)?),
            ),
            [v, case] => (
                lex.sense(v, &[BARTER])?,
                Link::Exchange(case.span, r.price(case)?),
            ),
            _ => return None,
        };
        Some(Self { verb, link })
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Attachment {
    pub input: Span,
    pub requested: Span,
    pub subject: Span,
    pub operation: Witness,
    pub rate: Witness,
    /// Four witnessed nominal uses and one possible noun sense.
    pub nominal: Option<([Span; 4], u32)>,
    pub grammar: Vec<(Span, usize)>,
    pub lexical: Vec<(Span, &'static str)>,
    /// Scores for the requested and repeated unit respectively.
    pub scores: Option<[[i16; 3]; 2]>,
}

impl Attachment {
    /// Consume both premise clauses exactly. The inter-clause gap
    /// is checked by the caller. Do not erase a trailing alternative.
    pub(crate) fn covers(
        &self,
        h: &Transcript<'_>,
        r: &Resources,
        a: &crate::lesson_reasoning::Assignment,
        owner: Witness,
        quantity: Witness,
        s: &Scene,
    ) -> bool {
        let owned = |t: &Token| {
            self.nominal
                .is_some_and(|(heads, _)| heads.contains(&t.span))
        };
        for (at, roles, article, verb, left) in [
            (
                a.person.turn,
                [a.person, a.reference],
                a.reference,
                owner.span,
                s.owners.left[0] == a.person,
            ),
            (
                a.amount.turn,
                [a.mark, a.measured_unit],
                a.mark,
                quantity.span,
                s.amounts.left[0] == a.mark,
            ),
        ] {
            let words = h
                .tokens()
                .iter()
                .filter(|t| t.span.turn == at)
                .collect::<Vec<_>>();
            let Some(first) = words.iter().position(|t| t.span == roles[0]) else {
                return false;
            };
            let Some(last) = words.iter().position(|t| t.span == roles[1]) else {
                return false;
            };
            if first >= last || !(roles[0].end <= verb.start && verb.end <= roles[1].start) {
                return false;
            }
            for (j, t) in words.iter().enumerate() {
                if (left && j > last) || (!left && j < first) {
                    continue;
                }
                if roles.contains(&t.span)
                    || t.span == a.amount
                    || t.span == verb
                    || owned(t)
                    || r.article(t) && words.get(j + 1).is_some_and(|next| next.span == article)
                {
                    continue;
                }
                return false;
            }
        }
        true
    }
    pub(crate) fn propose(
        h: &Transcript<'_>,
        r: &Resources,
        lex: &Predicates,
        s: &Scene,
        rate: Relation,
    ) -> Option<Self> {
        if matches!(lex.policy, Policy::Before | Policy::RateOnly) {
            return None;
        }
        // A sum and an agent can be subjects of different senses of
        // the same verb. Keep the earlier sense as an independent path.
        let rate = if rate.link == Link::Prior
            && lex.policy.rates()
            && let Some(verb) = lex.sense(h.at(rate.verb.span)?, &[POWER])
        {
            Relation {
                verb,
                link: Link::Power,
            }
        } else {
            rate
        };
        let turn = s.answer_unit.turn;
        let all = h.tokens();
        let q = &all[all.partition_point(|t| t.span.turn < turn)
            ..all.partition_point(|t| t.span.turn <= turn)];
        let unique = |at| {
            let key = &h.at(at)?.key;
            let mut positions = q.iter().enumerate().filter(|(_, x)| x.key == *key);
            let i = positions.next()?.0;
            positions.next().is_none().then_some(i)
        };
        let input = unique(s.unit)?;
        let requested = unique(s.source)?;
        // A shortened follow-up changes the target. Keep the subject of
        // the original, complete question as the grammatical witness.
        let mut people = s.owners.left.iter().filter_map(|&p| unique(p));
        let who = people.next()?;
        if people.next().is_some()
            || (s.target.turn == turn && q[who].span != s.target)
            || q[requested].span != s.answer_unit
            || input == who
            || requested == who
        {
            return None;
        }
        let scores = if lex.policy == Policy::Structural {
            None
        } else {
            let keys = q.iter().map(|t| t.key.as_str()).collect::<Vec<_>>();
            let votes = [requested, input].map(|i| r.cues.reader.scores(&keys, i));
            // Three correlated fits are one proposal. A competing head
            // or a non-positive output is grounds to withhold.
            if !(0..3).all(|i| votes[0][i] > 0 && votes[1][i] <= 0) {
                return None;
            }
            Some(votes)
        };

        // Attach an interrogative degree modifier to a quantified noun.
        // A nominal agreement or a network score alone cannot certify it.
        let modifier = q.get(requested.checked_sub(1)?)?;
        let degree = q.get(requested.checked_sub(2)?)?;
        let mut grammar = vec![
            (degree.span, r.cues.reader.cue(&degree.key)?),
            (degree.span, *r.cues.degrees.get(&degree.key)?),
            (
                modifier.span,
                *r.cues.question_modifiers.get(&modifier.key)?,
            ),
        ];
        let mut lexical = vec![(modifier.span, lex.lexical(&modifier.key, QUANTITY)?)];
        let owner = &q[who];
        let unit = &q[input];
        let before = |i: usize| q.get(i.checked_sub(1)?);
        let marker = before(input)?;
        let suffix = Span {
            start: owner.span.end,
            ..marker.span
        };
        let clitic = h.text(suffix).map(|t| t.to_lowercase().replace('’', "'"));
        let genitive = clitic
            .as_ref()
            .and_then(|k| r.cues.genitives.get(k))
            .filter(|_| input == who + 2 && suffix.start < marker.span.start);
        let mut consumed = vec![
            degree.span,
            modifier.span,
            s.answer_unit,
            owner.span,
            unit.span,
            marker.span,
        ];
        let operation = if let Some(&line) = genitive {
            grammar.push((suffix, line));
            let verb = before(who)?;
            consumed.push(verb.span);
            match rate.link {
                Link::Valuation(adj, witness) => {
                    let complement = q.get(input + 1)?;
                    consumed.push(complement.span);
                    for at in [adj, complement.span] {
                        lexical.push((at, lex.lexical(&h.at(at)?.key, VALUE)?));
                    }
                    grammar.push((rate.verb.span, witness));
                    grammar.push((verb.span, *r.cues.copulas.get(&verb.key)?));
                    lex.copula(verb)?
                }
                Link::Prior
                    if EQUIVALENT.contains(&rate.verb.synset) && lex.copula(verb).is_none() =>
                {
                    lex.sense(verb, &[EQUIVALENT])?
                }
                _ => return None,
            }
        } else {
            let case = before(input.checked_sub(1)?)?;
            let verb = q.get(who + 1)?;
            let aux = before(who)?;
            if verb.span.end > case.span.start {
                return None;
            }
            consumed.extend([case.span, verb.span, aux.span]);

            grammar.push((marker.span, *r.cues.definite.get(&marker.key)?));
            grammar.push((aux.span, *r.cues.capacity.get(&aux.key)?));
            match rate.link {
                Link::Exchange(at, line) => grammar.push((at, line)),
                Link::Power => (),
                _ => return None,
            }
            // Acquisition, receipt or purchase, not e.g. an assertion
            // of entitlement or an instruction to dispose of goods.
            let acquire = lex.sense(verb, &[&[2215637, 2214901], PURCHASE])?;
            if acquire.parent.is_some() || lex.possession(verb).is_some() {
                return None;
            }
            let marker = if PURCHASE.contains(&acquire.synset) {
                r.cues.instrument(&case.key).or_else(|| r.price(case))?
            } else {
                r.price(case)?
            };
            grammar.push((case.span, marker));
            acquire
        };
        // Every word has one use. Do not throw away adverse punctuation
        // when projecting the clitic. Require a preposed unknown and an
        // unbroken assertion of the rate.
        consumed.sort_unstable();
        if degree.span != q.first()?.span || !consumed.into_iter().eq(q.iter().map(|t| t.span)) {
            return None;
        }
        let raw = h.raw(turn)?.trim_end().strip_suffix('?')?;
        if raw.chars().enumerate().any(|(i, c)| {
            !c.is_alphanumeric()
                && !c.is_whitespace()
                && !(genitive.is_some() && i == suffix.start && matches!(c, '\'' | '’'))
        }) {
            return None;
        }
        let premise = h.raw(s.unit.turn)?.trim_end().trim_end_matches('.');
        if premise.chars().enumerate().any(|(i, c)| {
            !c.is_alphanumeric()
                && !c.is_whitespace()
                && !(c == '-'
                    && [s.divisor, s.output]
                        .iter()
                        .any(|a| a.start < i && i < a.end))
        }) {
            return None;
        }
        Some(Self {
            input: unit.span,
            requested: s.answer_unit,
            subject: owner.span,
            operation,
            rate: rate.verb,
            nominal: None,
            grammar,
            lexical,
            scores,
        })
    }
}
