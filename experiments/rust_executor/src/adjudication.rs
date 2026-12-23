//! Shared, side-effect-free decision stage. A binding is conditional on its sources.
//! Readers may disagree even when all arithmetic is exact.
//! Resolve only after every combination in each declared scope is accounted for.
use std::collections::{BTreeMap, BTreeSet, btree_map::Entry};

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

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct FailedCheck {
    pub branch: usize,
    /// One-based execution counter; cached failures do not create new entries.
    pub evaluation: usize,
    pub binding: usize,
}

#[derive(Clone, Debug)]
pub struct Review<V, A, T> {
    pub accepted: Option<T>,
    pub stop: Stop,
    pub dispute: Option<usize>,
    pub requests: usize,
    pub revisions: Vec<Revision<V, A>>,
    pub evaluations: usize,
    /// Failed executions, including those replayed or excluded by later evidence.
    pub failed_checks: Vec<FailedCheck>,
    /// Branch index and the evidence request which excluded it.
    pub excluded: Vec<(usize, usize)>,
    /// Live branches with no cached evaluation under the current constraints.
    pub pending: Vec<usize>,
    /// Live branches with cached evaluations, including unresolved failures.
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

/// Compare assignments on the same scope, holding every other input fixed.
fn single_change<V: Eq>(left: &[(usize, &V)], right: &[(usize, &V)]) -> Option<usize> {
    if left.len() != right.len() {
        return None;
    }
    let mut changed = None;
    for ((at, value), (other_at, other_value)) in left.iter().zip(right) {
        if at != other_at {
            return None;
        }
        if value != other_value {
            if changed.is_some() {
                return None;
            }
            changed = Some(*at);
        }
    }
    changed
}

fn record_live<V, A, T>(
    review: &mut Review<V, A, T>,
    active: &[usize],
    cache: &BTreeMap<usize, Result<T, usize>>,
) {
    (review.surviving, review.pending) =
        active.iter().copied().partition(|i| cache.contains_key(i));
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
    execute: impl FnMut(&Branch<V>) -> Result<T, usize>,
    seek: impl FnMut(usize, &Binding<V, A>) -> Option<Revision<V, A>>,
) -> Review<V, A, T>
where
    V: Clone + Ord,
    A: Eq,
    T: Eq + Clone,
{
    bounded_with_evidence(bindings, branches, limits, execute, seek, |_, _| true)
}

/// A caller with access to the source can also validate the evidence for a
/// revision before the revision is recorded or any branch is excluded.
/// The generic checks alone cannot establish whether a new address is genuine
/// or whether evidence from another source is relevant to this binding.
pub fn bounded_with_evidence<V, A, T>(
    bindings: &[Binding<V, A>],
    branches: &[Branch<V>],
    limits: Limits,
    mut execute: impl FnMut(&Branch<V>) -> Result<T, usize>,
    mut seek: impl FnMut(usize, &Binding<V, A>) -> Option<Revision<V, A>>,
    mut validate_evidence: impl FnMut(&Binding<V, A>, &Revision<V, A>) -> bool,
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
        failed_checks: vec![],
        excluded: vec![],
        pending: (0..branches.len()).collect(),
        surviving: vec![],
    };
    if bindings
        .iter()
        .try_fold(0usize, |n, b| n.checked_add(b.alternatives.len()))
        .is_none_or(|n| n > limits.proposals)
    {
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
    // Validate the dependency graph before invoking a specialist or calculating.
    let candidates: Vec<BTreeSet<_>> = bindings
        .iter()
        .map(|b| b.alternatives.iter().map(|h| &h.interpretation).collect())
        .collect();
    let mut canonical = Vec::with_capacity(branches.len());
    let mut scopes = BTreeMap::<Vec<usize>, BTreeSet<Vec<&V>>>::new();
    let mut used = BTreeSet::new();
    for branch in branches {
        let mut inputs: Vec<_> = branch.inputs.iter().map(|(at, v)| (*at, v)).collect();
        inputs.sort_by_key(|(at, _)| *at);
        if branch.inputs.is_empty()
            || inputs.windows(2).any(|p| p[0].0 == p[1].0)
            || inputs
                .iter()
                .any(|(at, v)| *at >= candidates.len() || !candidates[*at].contains(v))
        {
            return result;
        }
        let scope: Vec<_> = inputs.iter().map(|(at, _)| *at).collect();
        used.extend(scope.iter().copied());
        scopes
            .entry(scope)
            .or_default()
            .insert(inputs.iter().map(|(_, v)| *v).collect());
        canonical.push(inputs);
    }
    if used.len() != bindings.len() {
        return result;
    }
    // Every scope must represent all combinations of its cited bindings.
    // Diagonals can hide disagreements even if every marginal value appears.
    // Distinct scopes do not require a product of their union.
    for (scope, assignments) in scopes {
        let expected = scope
            .iter()
            .try_fold(1usize, |n, &at| n.checked_mul(candidates[at].len()));
        if expected != Some(assignments.len()) {
            return result;
        }
    }
    let mut active: Vec<_> = (0..branches.len()).collect();
    let mut cache = BTreeMap::new();
    let mut visited = BTreeSet::new();
    let mut checked_missing = BTreeSet::new();
    loop {
        visited.insert((active.clone(), checked_missing.clone()));
        let mut failed = BTreeSet::new();
        let mut answer = None;
        let mut different = false;
        for &i in &active {
            let branch = &branches[i];
            let outcome = match cache.entry(i) {
                Entry::Occupied(entry) => entry.into_mut(),
                Entry::Vacant(entry) => {
                    if result.evaluations >= limits.nodes {
                        record_live(&mut result, &active, &cache);
                        result.stop = Stop::Budget;
                        return result;
                    }
                    result.evaluations += 1;
                    let outcome = execute(branch);
                    if let Err(binding) = outcome {
                        result.failed_checks.push(FailedCheck {
                            branch: i,
                            evaluation: result.evaluations,
                            binding,
                        });
                    }
                    entry.insert(outcome)
                }
            };
            match outcome {
                Ok(value) => match &answer {
                    None => answer = Some(value.clone()),
                    Some(previous) => different |= previous != value,
                },
                Err(at) => {
                    if !branch.inputs.iter().any(|(key, _)| key == at) {
                        record_live(&mut result, &active, &cache);
                        return result;
                    }
                    failed.insert(*at);
                }
            }
        }
        record_live(&mut result, &active, &cache);
        if failed.is_empty() && !different && answer.is_some() {
            result.accepted = answer;
            result.stop = Stop::Equivalent;
            result.dispute = None;
            return result;
        }
        let mut disputed = failed.iter().next().copied();
        for (position, &i) in active.iter().enumerate() {
            for &j in &active[position + 1..] {
                if let Some(at) = single_change(&canonical[i], &canonical[j]) {
                    if cache[&i] != cache[&j] {
                        disputed = Some(disputed.map_or(at, |previous| previous.min(at)));
                    }
                }
            }
        }
        result.dispute = disputed;
        let Some(at) = disputed else {
            // Different scope-level answers cannot be resolved by a binding
            // that has no demonstrated effect. Ask for a scope distinction.
            result.stop = Stop::NoEvidence;
            return result;
        };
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
            || !validate_evidence(&bindings[at], &check)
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
        result.revisions.push(check);
        if !active
            .iter()
            .any(|&i| branches[i].inputs.iter().any(|(n, _)| *n == at))
        {
            record_live(&mut result, &active, &cache);
            return result;
        }
        if visited.contains(&(active.clone(), checked_missing.clone())) {
            record_live(&mut result, &active, &cache);
            result.stop = Stop::Repeated;
            return result;
        }
        // Only branches that consume the revised binding need a new check.
        for &i in &active {
            if branches[i].inputs.iter().any(|(index, _)| *index == at) {
                cache.remove(&i);
            }
        }
        result.dispute = None;
    }
}

#[cfg(test)]
#[path = "adjudication_tests.rs"]
mod tests;
