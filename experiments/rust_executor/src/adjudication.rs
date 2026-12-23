//! Shared, side-effect-free decision stage. A binding is conditional on its sources.
//! Readers may disagree even when all arithmetic is exact.
use std::collections::{BTreeMap, BTreeSet};

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub enum Specialist {
    Learned,
    Structure,
    Retrieval,
    Analogy,
    Mathematics,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Hypothesis<V, A> {
    pub interpretation: V,
    pub reader: Specialist,
    /// Correlated readings share a family. Do not count their votes independently.
    pub lineage: u32,
    pub citations: Vec<A>,
    /// Reader-supplied score in basis points. None means uncalibrated.
    pub confidence: Option<u16>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Binding<V, A> {
    pub alternatives: Vec<Hypothesis<V, A>>,
}

impl<V: Ord, A> Binding<V, A> {
    /// Preserve dissent. A score is neither a proof nor authority to eliminate a reading.
    pub fn support(&self) -> BTreeMap<&V, BTreeSet<u32>> {
        let mut groups = BTreeMap::new();
        for h in &self.alternatives {
            groups
                .entry(&h.interpretation)
                .or_insert_with(BTreeSet::new)
                .insert(h.lineage);
        }
        groups
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Stop {
    Equivalent,
    NoEvidence,
    Repeated,
    Budget,
    Invalid,
}

/// A constraint must cite evidence and target exactly one disputed binding.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Revision<V, A> {
    pub at: usize,
    pub admissible: BTreeSet<V>,
    pub evidence: Vec<A>,
}

#[derive(Clone, Debug)]
pub struct Review<V, A, T> {
    pub accepted: Option<T>,
    pub stop: Stop,
    pub dispute: Option<usize>,
    pub requests: usize,
    pub revisions: Vec<Revision<V, A>>,
    pub evaluations: usize,
    /// Branch index and the check which excluded it. Other branches remain live.
    pub excluded: Vec<(usize, usize)>,
    pub pending: Vec<usize>,
    pub surviving: Vec<usize>,
}

#[derive(Clone, Copy, Debug)]
pub struct Limits {
    pub proposals: usize,
    pub nodes: usize,
    pub requests: usize,
}

/// Compiled branches carry indexes into the original immutable proposal pool.
/// Equal answers must include all distinctions the caller intends to protect.
/// A failed branch cannot be dropped merely because another branch computes.
#[derive(Clone, Debug)]
pub struct Branch<V> {
    pub inputs: Vec<(usize, V)>,
}

pub fn decide<V, A, T>(
    bindings: &[Binding<V, A>],
    branches: &[Branch<V>],
    budget: usize,
    execute: impl FnMut(&Branch<V>) -> Result<T, usize>,
    seek: impl FnMut(usize, &Binding<V, A>) -> Option<Revision<V, A>>,
) -> Review<V, A, T>
where
    V: Clone + Ord,
    A: Eq,
    T: Eq + Clone,
{
    bounded(
        bindings,
        branches,
        Limits {
            proposals: 64,
            nodes: 256,
            requests: budget,
        },
        execute,
        seek,
    )
}

pub fn bounded<V, A, T>(
    bindings: &[Binding<V, A>],
    branches: &[Branch<V>],
    limits: Limits,
    mut execute: impl FnMut(&Branch<V>) -> Result<T, usize>,
    mut seek: impl FnMut(usize, &Binding<V, A>) -> Option<Revision<V, A>>,
) -> Review<V, A, T>
where
    V: Clone + Ord,
    A: Eq,
    T: Eq + Clone,
{
    let mut result = Review {
        accepted: None,
        stop: Stop::Invalid,
        dispute: None,
        requests: 0,
        revisions: Vec::new(),
        evaluations: 0,
        excluded: vec![],
        pending: (0..branches.len()).collect(),
        surviving: vec![],
    };
    if bindings.iter().map(|b| b.alternatives.len()).sum::<usize>() > limits.proposals {
        result.stop = Stop::Budget;
        return result;
    }
    if branches.is_empty()
        || bindings.is_empty()
        || bindings.iter().any(|b| {
            b.alternatives.is_empty()
                || b.alternatives
                    .iter()
                    .any(|h| h.citations.is_empty() || h.confidence.is_some_and(|c| c > 10_000))
        })
    {
        return result;
    }
    let mut active: Vec<_> = (0..branches.len()).collect();
    // Validate the dependency graph before invoking a specialist or calculating.
    for branch in branches {
        let mut seen = BTreeSet::new();
        if branch.inputs.is_empty()
            || branch.inputs.iter().any(|(at, v)| {
                !seen.insert(*at)
                    || *at >= bindings.len()
                    || !bindings[*at]
                        .alternatives
                        .iter()
                        .any(|p| p.interpretation == *v)
            })
        {
            return result;
        }
    }
    // An unconsulted specialist must not silently disappear at compilation.
    for (at, binding) in bindings.iter().enumerate() {
        if binding.alternatives.iter().any(|h| {
            !branches.iter().any(|b| {
                b.inputs
                    .iter()
                    .any(|(index, v)| *index == at && *v == h.interpretation)
            })
        }) {
            return result;
        }
    }
    let mut cache = BTreeMap::new();
    let mut visited = BTreeSet::new();
    let mut checked_missing = BTreeSet::new();
    loop {
        if !visited.insert((active.clone(), checked_missing.clone())) {
            result.stop = Stop::Repeated;
            return result;
        }
        let mut failed = BTreeSet::new();
        let mut values = BTreeMap::<usize, BTreeSet<&V>>::new();
        let mut answer = None;
        let mut different = false;
        result.pending.clear();
        result.surviving.clear();
        for (position, &i) in active.iter().enumerate() {
            if !cache.contains_key(&i) && result.evaluations == limits.nodes {
                result.stop = Stop::Budget;
                result.pending.extend_from_slice(&active[position..]);
                return result;
            }
            result.surviving.push(i);
            let branch = &branches[i];
            for (at, v) in &branch.inputs {
                values.entry(*at).or_default().insert(v);
            }
            match cache.entry(i).or_insert_with(|| {
                result.evaluations += 1;
                execute(branch)
            }) {
                Ok(value) => match &answer {
                    None => answer = Some(value.clone()),
                    Some(previous) => different |= previous != value,
                },
                Err(at) => {
                    if !branch.inputs.iter().any(|(key, _)| key == at) {
                        return result;
                    }
                    failed.insert(*at);
                }
            }
        }
        if failed.is_empty() && !different && answer.is_some() {
            result.accepted = answer;
            result.stop = Stop::Equivalent;
            result.dispute = None;
            return result;
        }
        let disputed = values
            .into_iter()
            .filter(|(_, candidates)| candidates.len() > 1)
            .map(|(at, _)| at)
            .chain(failed.iter().copied())
            .min();
        result.dispute = disputed;
        let Some(at) = disputed else { return result };
        if result.requests == limits.requests {
            result.stop = Stop::Budget;
            return result;
        }
        result.requests += 1;
        let Some(check) = seek(at, &bindings[at]) else {
            result.stop = Stop::NoEvidence;
            return result;
        };
        if check.at != at
            || check.evidence.is_empty()
            || check.admissible.iter().any(|v| {
                !bindings[at]
                    .alternatives
                    .iter()
                    .any(|h| h.interpretation == *v)
            })
        {
            return result;
        }
        if failed.contains(&at) {
            // A new premise may repair a singleton without narrowing the pool.
            checked_missing.insert(at);
        }
        active.retain(|&i| {
            let retain = branches[i]
                .inputs
                .iter()
                .all(|(index, v)| *index != at || check.admissible.contains(v));
            if !retain {
                result.excluded.push((i, result.requests));
            }
            retain
        });
        result.surviving.clone_from(&active);
        result.revisions.push(check);
        if !active
            .iter()
            .any(|&i| branches[i].inputs.iter().any(|(n, _)| *n == at))
        {
            return result;
        }
        // Only branches that consume the revised binding need a new check.
        for &i in &active {
            if branches[i].inputs.iter().any(|(index, _)| *index == at) {
                cache.remove(&i);
            }
        }
    }
}

#[cfg(test)]
#[path = "adjudication_tests.rs"]
mod tests;
