#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Union {
    pub lower: u64,
    pub upper: u64,
}

/// Returns the attainable extrema when the sets may overlap by any amount.
/// Returns `None` if the upper bound cannot be represented.
pub fn bounds(left: u64, right: u64) -> Option<Union> {
    Some(Union {
        lower: left.max(right),
        upper: left.checked_add(right)?,
    })
}

/// Computes the union size given the intersection size, checking both
/// set differences against the candidate union before returning it.
pub fn with_overlap(left: u64, right: u64, both: u64) -> Option<u64> {
    let left_only = left.checked_sub(both)?;
    let right_only = right.checked_sub(both)?;
    let candidate = left.checked_add(right_only)?;

    if candidate.checked_sub(left) == Some(right_only)
        && candidate.checked_sub(right) == Some(left_only)
    {
        Some(candidate)
    } else {
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::BTreeSet;

    #[test]
    fn agrees_with_enumerated_finite_sets() {
        const MAX_SIZE: usize = 4;
        // A universe of twice the maximum input size admits every intersection.
        let sets: Vec<BTreeSet<usize>> = (0..(1 << (2 * MAX_SIZE)))
            .map(|mask| {
                (0..(2 * MAX_SIZE))
                    .filter(|&index| mask & (1 << index) != 0)
                    .collect()
            })
            .filter(|set: &BTreeSet<_>| set.len() <= MAX_SIZE)
            .collect();

        let mut observed = [[[None; MAX_SIZE + 1]; MAX_SIZE + 1]; MAX_SIZE + 1];
        for left in &sets {
            for right in &sets {
                let both = left.intersection(right).count();
                let union = left.union(right).count() as u64;
                let entry = &mut observed[left.len()][right.len()][both];
                if let Some(previous) = entry.replace(union) {
                    assert_eq!(previous, union);
                }
            }
        }

        for (left, right_sizes) in observed.iter().enumerate() {
            for (right, overlaps) in right_sizes.iter().enumerate() {
                for (both, &expected) in overlaps.iter().enumerate() {
                    assert_eq!(
                        with_overlap(left as u64, right as u64, both as u64),
                        expected,
                        "left={left}, right={right}, both={both}",
                    );
                }
                let attainable = overlaps.iter().copied().flatten();
                assert_eq!(
                    bounds(left as u64, right as u64),
                    Some(Union {
                        lower: attainable.clone().min().unwrap(),
                        upper: attainable.max().unwrap(),
                    }),
                    "left={left}, right={right}",
                );
            }
        }
    }

    #[test]
    fn rejects_invalid_overlap_and_unrepresentable_answers() {
        let max = u64::MAX;
        assert_eq!(bounds(max, 1), None);
        assert_eq!(
            bounds(max, 0),
            Some(Union {
                lower: max,
                upper: max
            })
        );
        assert_eq!(with_overlap(max, 1, 0), None);
        assert_eq!(with_overlap(max, 1, 1), Some(max));
        assert_eq!(with_overlap(1, max, 1), Some(max));
        assert_eq!(with_overlap(max, max, max), Some(max));
        assert_eq!(with_overlap(max, max, max - 1), None);
        assert_eq!(with_overlap(max, 0, 1), None);
        assert_eq!(with_overlap(0, max, 1), None);
    }
}
