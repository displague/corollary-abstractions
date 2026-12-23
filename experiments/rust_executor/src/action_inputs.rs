//! Conditional owner proposals from a ranked quantity graph and repeated
//! identifiers. The external grammar supports a possible reading only.
use crate::{
    Span, Token,
    attachment_worker::{Head, Join, Pool},
    conversion::{Quantity, Ratio, UnitId, UnitRef},
    grammar::{Grammar, Upos},
    mixed_inputs::{Knowledge, Link, Reading},
    relation_inputs::tokenize,
};

pub struct Candidate {
    pub reading: Reading<Option<Ratio>>,
    pub predicates: Vec<(Span, Span, usize)>,
}

#[derive(Default)]
pub struct Alternatives {
    pub frames: Vec<Candidate>,
    pub cautions: Vec<(Span, usize)>,
    pub gap: Option<&'static str>,
}

fn ranked(pool: &Pool) -> Option<&Join> {
    let score = |j: &Join| {
        pool.heads[j.rate].score + pool.heads[j.source].score + pool.heads[j.direct].score
    };
    let best = pool.joins.iter().map(score).reduce(f64::max)?;
    let mut matches = pool
        .joins
        .iter()
        .filter(|j| (best - score(j)).abs() <= 1e-7);
    let first = matches.next()?;
    matches.next().is_none().then_some(first)
}

pub fn amount(head: &Head, id: u32, turns: &[&str]) -> Option<Quantity> {
    let amount = head.number.text(turns)?.parse().ok()?;
    (amount > 0).then_some(Quantity {
        amount,
        amount_evidence: head.number,
        unit: UnitRef {
            id: UnitId(id),
            evidence: head.word,
        },
    })
}

/// With individual messages, both mentions in each proposed pair must be
/// on that message and have the same orientation as the other pair.
pub fn local(link: &Link) -> Option<usize> {
    if link.left[0].turn == link.left[1].turn {
        return link.preferred();
    }
    [0, 1].into_iter().find(|&b| {
        let [(a, x), (c, y)] = [0, 1].map(|i| (link.left[i], link.right[i ^ b]));
        a.turn == x.turn
            && c.turn == y.turn
            && ((a.end <= x.start && c.end <= y.start) || (x.end <= a.start && y.end <= c.start))
    })
}

pub(crate) fn predicates(
    link: &Link,
    rows: &[Vec<Token>],
    g: &Grammar,
) -> Vec<(Span, Span, usize)> {
    let Some(b) = local(link) else { return vec![] };
    let [left, right] = [0, 1].map(|i| {
        let (a, z) = (link.left[i], link.right[i ^ b]);
        let (first, last) = (a.min(z), a.max(z));
        rows[a.turn]
            .iter()
            .filter(move |t| t.word && t.span.start >= first.end && t.span.end <= last.start)
            .collect::<Vec<_>>()
    });
    let mut result = vec![];
    for a in left {
        let Some(tags) = g.evidence(&a.key).map(|w| w.tags()) else {
            continue;
        };
        let Some(entry) = tags.get(&Upos::Verb).or_else(|| tags.get(&Upos::Aux)) else {
            continue;
        };
        for b in right.iter().filter(|b| b.key == a.key) {
            result.push((a.span, b.span, entry.first_line))
        }
    }
    result
}

pub fn identifiers(
    rows: &[Vec<Token>],
    amounts: &[Quantity; 2],
    grammar: &Grammar,
) -> [Vec<[Span; 2]>; 2] {
    let turns = amounts.map(|m| m.amount_evidence.turn);
    [0, 1].map(|i| {
        let row = &rows[turns[i]];
        let mut result = vec![];
        for t in row.iter().filter(|t| {
            t.word
                && t.span != amounts[i].unit.evidence
                && !grammar.reference_distractor(&t.key)
                && row.iter().filter(|u| u.key == t.key).count() == 1
                && !rows[turns[1 - i]].iter().any(|u| u.key == t.key)
        }) {
            for other in rows.iter().filter(|r| !r.iter().any(|t| t.digit)) {
                for u in other.iter().filter(|u| u.key == t.key) {
                    result.push([t.span, u.span]);
                }
            }
        }
        result
    })
}

/// Limit both the search work and the output size. Truncation invalidates
/// the entire decision, including any promising partial candidates.
fn propose(
    turns: &[&str],
    k: &Knowledge,
    pool: &Pool,
    alt: &mut Alternatives,
    route: Option<&crate::routes::Graph>,
) -> Result<(), &'static str> {
    if pool.incomplete {
        return Err("limit");
    }
    let rows: Vec<_> = turns
        .iter()
        .enumerate()
        .map(|(i, s)| tokenize(i, s))
        .collect();
    let (question, context) = rows.split_last().ok_or("amounts")?;
    alt.cautions = context
        .iter()
        .flatten()
        .filter_map(|t| Some((t.span, k.cues.caution(&t.key)?)))
        .collect();
    if question.iter().any(|t| t.digit) || context.iter().flatten().filter(|t| t.digit).count() != 3
    {
        return Err("amounts");
    }
    let (requested, mut amounts, rate, det, witnesses) = if let Some(g) = route {
        if g.incomplete {
            return Err("limit");
        }
        let r = &g.paths[g.selected.ok_or("rate")?];
        (
            r.requested,
            r.amounts,
            r.rate,
            r.singular_line,
            r.witnesses.clone(),
        )
    } else {
        let j = ranked(pool).ok_or("rate")?;
        let right = amount(&pool.heads[j.rate], 1, turns).ok_or("amounts")?;
        let amounts = [
            amount(&pool.heads[j.source], 0, turns).ok_or("amounts")?,
            amount(&pool.heads[j.direct], 1, turns).ok_or("amounts")?,
        ];
        let (rate, line) = unit_rate(context, k, j.base, right);
        (j.requested, amounts, Some(rate), line, j.witnesses.clone())
    };
    amounts.sort_by_key(|m| m.amount_evidence);
    let [first, second] = identifiers(context, &amounts, &k.grammar);
    if first.len() * second.len() > 256 {
        return Err("limit");
    }
    let mut remaining = 4096usize;
    for [mark0, x] in first {
        for &[mark1, y] in &second {
            let is_mark = |t: &Token| {
                [x, y]
                    .iter()
                    .any(|s| s.text(turns).unwrap().to_lowercase() == t.key)
            };
            let mentions = |turn: usize| {
                context[turn]
                    .iter()
                    .filter(|u| u.titlecase && !is_mark(u))
                    .collect::<Vec<_>>()
            };
            let people = if x.turn == y.turn {
                let names = mentions(x.turn);
                names
                    .iter()
                    .enumerate()
                    .flat_map(|(i, a)| names[i + 1..].iter().map(move |b| (*a, *b)))
                    .collect::<Vec<_>>()
            } else {
                let (i, l) = (x.turn.min(y.turn), x.turn.max(y.turn));
                let prev = mentions(i);
                let next = mentions(l);
                prev.into_iter()
                    .flat_map(|a| next.iter().map(move |b| (a, *b)))
                    .collect()
            };
            for (a, b) in people {
                remaining = remaining.checked_sub(1).ok_or("limit")?;
                if a.key == b.key {
                    continue;
                }
                for target in question
                    .iter()
                    .filter(|t| t.titlecase && (t.key == a.key || t.key == b.key))
                {
                    let who = usize::from(target.key == b.key);
                    if k.grammar.owner_distractor(&[a, b][1 - who].key) {
                        continue;
                    }
                    if alt.frames.len() >= 32 {
                        return Err("limit");
                    }
                    let owners = [a.span, b.span];
                    let link = Link {
                        left: owners,
                        right: [x, y],
                    };
                    let predicates = predicates(&link, context, &k.grammar);
                    let reading = Reading {
                        target: target.span,
                        who,
                        owners,
                        amounts,
                        rate,
                        output: UnitRef {
                            id: UnitId(1),
                            evidence: requested,
                        },
                        singular_line: det,
                        morphology: witnesses.clone(),
                        marks: Some([mark0, mark1]),
                        links: vec![link],
                        shared: vec![],
                        blocked: None,
                    };
                    alt.frames.push(Candidate {
                        reading,
                        predicates,
                    });
                }
            }
        }
    }
    if alt.frames.is_empty() {
        Err("links")
    } else {
        Ok(())
    }
}

// This singleton is an explicit premise even if there is no determiner.
pub fn unit_rate(
    context: &[Vec<Token>],
    k: &Knowledge,
    base: Span,
    right: Quantity,
) -> (Ratio, usize) {
    let det = context[base.turn]
        .windows(2)
        .find(|p| p[1].span == base)
        .and_then(|p| k.cues.singular(&p[0].key).map(|line| (p[0].span, line)));
    let left = Quantity {
        amount: 1,
        amount_evidence: det.map_or(base, |d| d.0),
        unit: UnitRef {
            id: UnitId(0),
            evidence: base,
        },
    };
    (Ratio { left, right }, det.map_or(0, |d| d.1))
}
pub fn gather(
    turns: &[&str],
    k: &Knowledge,
    pool: &Pool,
    route: Option<&crate::routes::Graph>,
) -> Alternatives {
    let mut result = Alternatives::default();
    result.gap = propose(turns, k, pool, &mut result, route).err();
    result
}
