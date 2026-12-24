//! Shared statement and question proposals. The scores alone cannot
//! authorize a fact. All features come from raw words and pinned resources.
use crate::{
    grammar::Upos,
    language::Resources,
    predicates::{DISTRIBUTIVE, PLACEMENT, Predicates, QUANTITY},
    relation_inputs::{Span, Token, tokenize},
};
const WIDTH: usize = 20;
const INPUTS: usize = 5 * WIDTH + 9;
const HIDDEN: usize = 16;
const CLASSES: usize = 5; // outside, cardinal, item, site, predicate
const BH: usize = HIDDEN * (INPUTS + 1);
const SIZE: usize = BH + CLASSES * (HIDDEN + 1);
const Q: i64 = 4096;
type Weights = [i16; SIZE];
type Features = [i16; INPUTS];
#[cfg(test)]
mod original {
    use super::Weights;
    include!("grounding_weights.rs");
    pub(super) const ORIGINAL: [Weights; 3] = WEIGHTS;
}
#[cfg(test)]
use original::ORIGINAL;
include!("grounding_varied.rs");
include!("anchor_weights.rs");

// Keep the lexical window and replace only the global count/distance
// indicators. The same item can be positive on one pass and outside
// the frame on another. No feature observes the expected item or site.
fn focus(xs: &mut [Features], anchor: usize) {
    for (i, x) in xs.iter_mut().enumerate() {
        let tail = &mut x[5 * WIDTH..];
        for (j, on) in [
            (1, i == anchor),
            (2, i == anchor + 1),
            (4, i == anchor + 2),
            (5, i < anchor),
            (6, i > anchor + 2),
        ] {
            tail[j] = if on { Q as i16 } else { 0 };
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct BindingSpans {
    pub number: Option<Span>,
    pub item: Option<Span>,
    pub site: Option<Span>,
    pub predicate: Option<Span>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Grounding {
    pub tokens: Vec<Span>,
    /// Keep complete readings. Voting on separate endpoints could
    /// produce a combination that no model actually proposed.
    pub labels: [Vec<u8>; 3],
    pub readings: [Option<BindingSpans>; 3],
    pub accepted: Option<BindingSpans>,
}

fn features(ts: &[Token], question: bool, r: &Resources, lex: &Predicates) -> Vec<Features> {
    let on = |b: bool| if b { Q as i16 } else { 0 };
    let mut amounts = vec![];
    let mut descriptors = vec![];
    for (i, t) in ts.iter().enumerate() {
        let mut x = [0; WIDTH];
        let usage = r.usage(t);
        if let Some(tags) = usage.tags {
            for (i, tag) in [
                Upos::Noun,
                Upos::Propn,
                Upos::Verb,
                Upos::Aux,
                Upos::Adp,
                Upos::Adj,
                Upos::Pron,
                Upos::Det,
                Upos::Adv,
                Upos::Num,
            ]
            .into_iter()
            .enumerate()
            {
                if let Some(e) = tags.tags().get(&tag) {
                    x[i] = (e.occurrences * Q as u64 / tags.occurrences().max(1)) as i16;
                }
            }
        }
        let amount = t.digit || lex.numbers.lookup(&t.key).is_some();
        if amount {
            amounts.push(i);
        }
        x[10] = on(amount);
        x[11] = on(r.cues.locus(&t.key).is_some());
        x[12] = on(lex.inventory(t).is_some() || lex.sense(t, &[PLACEMENT]).is_some());
        x[13] = on(lex.copula(t).is_some());
        x[14] = on(r.cues.degrees.contains_key(&t.key) || lex.lexical(&t.key, QUANTITY).is_some());
        x[15] = on(usage.caution_line.is_some()
            || r.negative(t).is_some()
            || lex.lexical(&t.key, DISTRIBUTIVE).is_some());
        x[16] = on(usage.tags.is_none() && t.word);
        x[17] = on(lex.noun(&t.key).is_some() || r.observed_singular(&t.key).is_some());
        x[18] = on(!r.units(t, &[]).attested_plural_lemmas.is_empty());
        x[19] = on(true);
        descriptors.push(x);
    }
    (0..ts.len())
        .map(|i| {
            let mut x = [0; INPUTS];
            for (j, off) in [-2, -1, 0, 1, 2].into_iter().enumerate() {
                if let Some(v) = i.checked_add_signed(off).and_then(|k| descriptors.get(k)) {
                    x[j * WIDTH..(j + 1) * WIDTH].copy_from_slice(v);
                }
            }
            let tail = &mut x[WIDTH * 5..];
            tail[0] = on(question);
            tail[1] = on(amounts.len() == 1);
            tail[2] = on(amounts.len() > 1);
            tail[3] = on(descriptors.iter().any(|d| d[15] > 0));
            if let Some(&at) = amounts.iter().min_by_key(|&&n| n.abs_diff(i)) {
                tail[4] = on(at < i);
                tail[5] = on(at > i);
                tail[6] = on(at.abs_diff(i) > 2);
            }
            tail[7] = on(i == 0);
            tail[8] = on(i + 1 == ts.len());
            x
        })
        .collect()
}

fn classify(x: &Features, w: &Weights) -> u8 {
    let h = std::array::from_fn::<_, HIDDEN, _>(|k| {
        let a = k * (INPUTS + 1);
        (x.iter()
            .zip(&w[a..])
            .map(|(&x, &y)| i64::from(x) * i64::from(y))
            .sum::<i64>()
            / Q
            + i64::from(w[a + INPUTS]))
        .max(0)
    });
    (0..CLASSES)
        .max_by_key(|&k| {
            let a = BH + k * (HIDDEN + 1);
            h.iter()
                .zip(&w[a..])
                .map(|(&x, &y)| x * i64::from(y))
                .sum::<i64>()
                / Q
                + i64::from(w[a + HIDDEN])
        })
        .unwrap() as u8
}

fn decode(ts: &[Token], labels: &[u8], question: bool) -> Option<BindingSpans> {
    let role = |key: u8, max: usize| -> Option<Option<Span>> {
        let Some(i) = labels.iter().position(|&k| k == key) else {
            return Some(None);
        };
        let j = labels.iter().rposition(|&k| k == key)?;
        if j - i >= max || labels[i..=j].iter().any(|&k| k != key) {
            return None;
        }
        Some(Some(Span {
            end: ts[j].span.end,
            ..ts[i].span
        }))
    };
    let frame = BindingSpans {
        number: role(1, 1)?,
        item: role(2, 3)?,
        site: role(3, 3)?,
        predicate: role(4, 1)?,
    };
    (frame.site.is_some()
        && if question {
            frame.number.is_none()
        } else {
            frame.number.is_some() && frame.predicate.is_some() && frame.item.is_some()
        })
    .then_some(frame)
}

impl Grounding {
    pub fn analyze(raw: &str, r: &Resources, lex: &Predicates) -> Option<Self> {
        if raw.chars().count() > 600 || raw.chars().any(char::is_control) {
            return None;
        }
        Self::read(&tokenize(0, raw), raw.trim_end().ends_with('?'), r, lex)
    }
    pub(crate) fn read(
        ts: &[Token],
        question: bool,
        r: &Resources,
        lex: &Predicates,
    ) -> Option<Self> {
        if ts.is_empty() || ts.len() > 48 {
            return None;
        }
        let xs = features(ts, question, r, lex);
        Some(Self::score(ts, &xs, question, &WEIGHTS))
    }

    // Vote on the entire local edge within one seed. A missing site
    // does not erase a noun. Endpoint votes cannot be mixed across fits.
    pub(crate) fn supports(&self, amount: Span, item: Span) -> bool {
        self.labels
            .iter()
            .filter(|labels| {
                let mut nouns = self
                    .tokens
                    .iter()
                    .zip(labels.iter())
                    .filter_map(|(t, &k)| (k == 2).then_some(*t));
                let Some(first) = nouns.next() else {
                    return false;
                };
                let last = nouns.last().unwrap_or(first);
                first.start == item.start
                    && last.end == item.end
                    && self.tokens.iter().zip(labels.iter()).all(|(t, &k)| {
                        (k == 1) == (*t == amount)
                            && (k == 2) == (t.start >= item.start && t.end <= item.end)
                    })
            })
            .count()
            >= 2
    }

    /// How many fits label this word as part of the counted item.
    pub(crate) fn votes(&self, head: Span) -> usize {
        self.labels
            .iter()
            .filter(|labels| {
                self.tokens
                    .iter()
                    .zip(labels.iter())
                    .any(|(t, &k)| *t == head && k == 2)
            })
            .count()
    }

    pub(crate) fn claims(anchors: &[(Span, Self)], s: fn(Span) -> String) -> String {
        anchors
            .iter()
            .map(|(at, g)| {
                let tokens = g
                    .tokens
                    .iter()
                    .copied()
                    .map(s)
                    .collect::<Vec<_>>()
                    .join(",");
                format!(
                    r#"{{"anchor":{},"tokens":[{tokens}],"seeds":[17,43,89],"labels":{:?}}}"#,
                    s(*at),
                    g.labels
                )
            })
            .collect::<Vec<_>>()
            .join(",")
    }

    /// Conditional readings of the raw turn, including unverified and
    /// contradictory hypotheses. No normalization or session mutation.
    pub fn anchored(raw: &str, r: &Resources, lex: &Predicates) -> Vec<(Span, Self)> {
        if raw.chars().count() > 600 || raw.chars().any(char::is_control) {
            return vec![];
        }
        Self::arguments(&tokenize(0, raw), r, lex)
    }

    pub(crate) fn arguments(ts: &[Token], r: &Resources, lex: &Predicates) -> Vec<(Span, Self)> {
        if ts.is_empty() || ts.len() > 48 {
            return vec![];
        }
        let mut xs = features(ts, false, r, lex);
        let positions: Vec<_> = xs
            .iter()
            .enumerate()
            .filter_map(|(i, x)| (x[2 * WIDTH + 10] > 0).then_some(i))
            .collect();
        if positions.len() > 4 {
            return vec![];
        }
        positions
            .into_iter()
            .map(|i| {
                focus(&mut xs, i);
                (ts[i].span, Self::score(ts, &xs, false, &ANCHORED))
            })
            .collect()
    }

    fn score(ts: &[Token], xs: &[Features], question: bool, weights: &[Weights; 3]) -> Self {
        let labels = weights
            .each_ref()
            .map(|w| xs.iter().map(|x| classify(x, w)).collect::<Vec<_>>());
        let readings = labels.each_ref().map(|y| decode(ts, y, question));
        let accepted = readings
            .iter()
            .flatten()
            .find(|&a| readings.iter().flatten().filter(|&b| a == b).count() >= 2)
            .copied();
        Self {
            tokens: ts.iter().map(|t| t.span).collect(),
            labels,
            readings,
            accepted,
        }
    }
}

#[cfg(test)]
#[path = "grounding_fit.rs"]
mod fit;
