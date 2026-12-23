//! Adjudicate two-owner rate readings without changing established state.
//! The scene extractor supplies source addresses. Neither specialist knows
//! the expected lesson, identities, quantities or number of answerable rows.
use crate::adjudication::{self, Binding, Branch, Hypothesis, Revision};
use crate::conditional::{self, Decision};
use crate::relation_inputs::{Pair, Scene, Span};
use std::collections::BTreeSet;

type Map = [usize; 2];

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Relation {
    Meaning,
    Measurement,
    Owner,
}

#[derive(Debug)]
pub struct Pool {
    pub links: Vec<(Relation, Pair)>,
    pub readings: Vec<Binding<Map, Span>>,
    pub plans: Vec<Branch<Map>>,
}

fn address(s: Span, turns: &[&str]) -> Option<usize> {
    let line = turns.get(s.turn)?;
    let prefix = line.chars().take(s.start).collect::<String>();
    if s.text(turns)?.is_empty() {
        return None;
    }
    Some(
        prefix
            .split(|c: char| !c.is_alphanumeric())
            .filter(|s| !s.is_empty())
            .count(),
    )
}

fn propose(pair: Pair, turns: &[&str]) -> Option<Binding<Map, Span>> {
    let cited = [pair.left[0], pair.left[1], pair.right[0], pair.right[1]];
    if cited.iter().any(|s| s.turn != cited[0].turn)
        || cited.iter().collect::<BTreeSet<_>>().len() != 4
    {
        return None;
    }
    let indexes: Vec<_> = cited
        .iter()
        .map(|s| address(*s, turns))
        .collect::<Option<_>>()?;
    let dist = |i: usize, j: usize| indexes[i].abs_diff(indexes[j + 2]);
    let mut alternatives = vec![];
    let mut put = |mapping| {
        alternatives.push(Hypothesis {
            interpretation: mapping,
            reader: adjudication::Specialist::Structure,
            lineage: 1,
            citations: cited.to_vec(),
            confidence: None,
        })
    };
    // Parallel order. Independent nearest neighbours. Minimum total distance.
    // All three use the same mentions, so none supplies an independent vote.
    put([0, 1]);
    for a in 0..2 {
        for b in 0..2 {
            if dist(0, a) <= dist(0, 1 - a) && dist(1, b) <= dist(1, 1 - b) {
                put([a, b]);
            }
        }
    }
    let cost = |a| dist(0, a) + dist(1, 1 - a);
    for a in 0..2 {
        if cost(a) <= cost(1 - a) {
            put([a, 1 - a]);
        }
    }
    Some(Binding { alternatives })
}

pub fn prepare(scene: &Scene, turns: &[&str]) -> Option<Pool> {
    let mut links = vec![
        (Relation::Owner, scene.owners),
        (Relation::Measurement, scene.amounts),
    ];
    if let Some(lesson) = scene.lesson {
        links.push((Relation::Meaning, lesson));
    }
    links.sort_by_key(|(_, pair)| pair.left[0].turn);
    let readings: Vec<_> = links
        .iter()
        .map(|(_, p)| propose(*p, turns))
        .collect::<Option<_>>()?;
    let mut plans = vec![Branch { inputs: Vec::new() }];
    for (at, reading) in readings.iter().enumerate() {
        let mut next = vec![];
        for value in reading.support().keys() {
            for plan in &plans {
                let mut branch = plan.clone();
                branch.inputs.push((at, **value));
                next.push(branch);
            }
        }
        plans = next;
    }
    Some(Pool {
        links,
        readings,
        plans,
    })
}

/// Return a constraint only if the source has two disjoint local groups.
/// Crossing a group boundary trades links between the two distinct objects.
/// This is a structural heuristic, never proof of an English reading.
fn inspect(at: usize, binding: &Binding<Map, Span>, pair: Pair) -> Option<Revision<Map, Span>> {
    let mut mentions = [pair.left[0], pair.left[1], pair.right[0], pair.right[1]];
    mentions.sort();
    if mentions.windows(2).any(|p| p[0].end > p[1].start) {
        return None;
    }
    let admissible: BTreeSet<_> = binding
        .support()
        .keys()
        .copied()
        .copied()
        .filter(|m| {
            m[0] != m[1]
                && (0..2)
                    .all(|i| (pair.left[i] <= mentions[1]) == (pair.right[m[i]] <= mentions[1]))
        })
        .collect();
    if admissible.len() != 1 {
        return None;
    }
    Some(Revision {
        at,
        admissible,
        evidence: mentions.to_vec(),
    })
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Assignment {
    pub person: Span,
    pub reference: Span,
    pub lesson: Option<(Span, Span)>,
    pub mark: Span,
    pub amount: Span,
    pub measured_unit: Span,
    pub value: u64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Answer {
    pub who: usize,
    pub both: [Assignment; 2],
}

fn same(turns: &[&str], a: Span, b: Span) -> bool {
    match (a.text(turns), b.text(turns)) {
        (Some(x), Some(y)) => !x.is_empty() && x.to_lowercase() == y.to_lowercase(),
        _ => false,
    }
}

fn find(turns: &[&str], s: Span, options: [Span; 2]) -> Option<usize> {
    match options.map(|x| same(turns, s, x)) {
        [true, false] => Some(0),
        [false, true] => Some(1),
        _ => None,
    }
}

fn evaluate(
    scene: &Scene,
    turns: &[&str],
    links: &[(Relation, Pair)],
    plan: &Branch<Map>,
    quantity: &dyn Fn(Span) -> Option<u64>,
) -> Result<Answer, usize> {
    let mut own = None;
    let mut measure = None;
    let mut taught = None;
    for &(at, map) in &plan.inputs {
        if map[0] == map[1] || map.iter().any(|&i| i >= 2) {
            return Err(at);
        }
        match links[at].0 {
            Relation::Meaning => taught = Some((at, map)),
            Relation::Owner => own = Some((at, map)),
            Relation::Measurement => measure = Some((at, map)),
        }
    }
    let (o, owner) = own.ok_or(0usize)?;
    let (m, measured) = measure.ok_or(0usize)?;
    let who = find(turns, scene.target, scene.owners.left).ok_or(o)?;
    let literal = |span| quantity(span).ok_or(m);
    let divisor = literal(scene.divisor)?;
    let output = literal(scene.output)?;
    if !same(turns, scene.source, scene.answer_unit) {
        return Err(m);
    }
    let assign = |i: usize| -> Result<Assignment, usize> {
        let person = scene.owners.left[i];
        let reference = scene.owners.right[owner[i]];
        let lesson = if let Some(p) = scene.lesson {
            let (l, mapping) = taught.ok_or(o)?;
            let index = find(turns, reference, p.left).ok_or(l)?;
            Some((p.left[index], p.right[mapping[index]]))
        } else {
            None
        };
        let mark = lesson.map_or(reference, |(_, mark)| mark);
        let k = find(turns, mark, scene.amounts.left).ok_or(m)?;
        let amount = scene.amounts.right[measured[k]];
        let measured_unit = scene.measured_units[measured[k]];
        if !same(turns, measured_unit, scene.unit) {
            return Err(m);
        }
        let n = literal(amount)?;
        let value = conditional::exact(n, output, divisor).ok_or(m)?;
        if !conditional::verifies(n, output, divisor, value)
            || conditional::exact(value, divisor, output) != Some(n)
        {
            return Err(m);
        }
        Ok(Assignment {
            person,
            reference,
            lesson,
            mark: scene.amounts.left[k],
            amount,
            measured_unit,
            value,
        })
    };
    let both = [assign(0)?, assign(1)?];
    if both[0].amount == both[1].amount {
        return Err(m);
    }
    Ok(Answer { who, both })
}

pub type Review = adjudication::Review<Map, Span, Answer>;

pub fn answer(scene: &Scene, turns: &[&str], pool: &Pool, budget: usize) -> Review {
    answer_using(scene, turns, pool, budget, &|s| s.text(turns)?.parse().ok())
}

pub(crate) fn answer_using(
    scene: &Scene,
    turns: &[&str],
    pool: &Pool,
    budget: usize,
    quantity: &dyn Fn(Span) -> Option<u64>,
) -> Review {
    adjudication::bounded_with_evidence(
        &pool.readings,
        &pool.plans,
        adjudication::Limits {
            proposals: 64,
            nodes: 256,
            requests: budget,
        },
        |plan| evaluate(scene, turns, &pool.links, plan, quantity),
        |at, b| inspect(at, b, pool.links[at].1),
        |binding, revision| {
            let mut cited = revision.evidence.clone();
            cited.sort();
            cited.len() == 4
                && cited.windows(2).all(|p| p[0] != p[1])
                && cited.iter().all(|s| address(*s, turns).is_some())
                && binding.alternatives.iter().all(|h| {
                    let mut original = h.citations.clone();
                    original.sort();
                    original == cited
                })
        },
    )
}

/// Proposal paths have no authority. Compare an actual conditional answer
/// with a previously established amount at the transition boundary.
pub fn after_review(old: Option<u64>, review: &Review) -> Option<u64> {
    let decision: Decision<Option<u64>, ()> = match &review.accepted {
        Some(a) if a.who < a.both.len() => {
            Decision::ConditionalAnswer(Some(a.both[1 - a.who].value), Some(a.both[a.who].value))
        }
        Some(_) => return old,
        None if review.dispute.is_some() => Decision::Dispute(None, None),
        None => Decision::Clarification(None),
    };
    conditional::next_fact(old, decision, |_, _| false)
}

/// Diagnostic rival. Same extractor, same two-owner and exact checks,
/// simply join each left occurrence with the right one of the same rank.
pub fn ordered(scene: &Scene, turns: &[&str], pool: &Pool) -> Review {
    let bindings: Vec<_> = pool
        .readings
        .iter()
        .map(|b| Binding {
            alternatives: b
                .alternatives
                .iter()
                .filter(|h| h.interpretation == [0, 1])
                .take(1)
                .cloned()
                .collect(),
        })
        .collect();
    let branch = Branch {
        inputs: (0..bindings.len()).map(|at| (at, [0, 1])).collect(),
    };
    adjudication::decide(
        &bindings,
        &[branch],
        0,
        |plan| {
            evaluate(scene, turns, &pool.links, plan, &|s| {
                s.text(turns)?.parse().ok()
            })
        },
        |_, _| None,
    )
}
