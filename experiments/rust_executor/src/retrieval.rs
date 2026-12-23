//! Exact nearest-string retrieval within an ordered source pool.

/// Return the first source index at minimum Levenshtein distance from the query.
///
/// Insertion, deletion and substitution each cost one Unicode scalar value.
/// An empty pool has no nearest source.
pub fn nearest(query: &str, pool: &[&str]) -> Option<(usize, usize)> {
    let query_chars: Vec<char> = query.chars().collect();
    let mut source_chars = Vec::new();
    let mut best: Option<(usize, usize)> = None;

    for (index, source) in pool.iter().enumerate() {
        if query == *source {
            return Some((index, 0));
        }

        source_chars.clear();
        source_chars.extend(source.chars());

        // Later ties cannot beat the first source. Only search for improvements.
        let limit = match best {
            Some((_, distance)) => distance - 1,
            None => query_chars.len().max(source_chars.len()),
        };
        if let Some(distance) = bounded_distance(&query_chars, &source_chars, limit) {
            best = Some((index, distance));
        }
    }

    best
}

/// Return the exact distance if it is at most limit; otherwise return None.
fn bounded_distance(left: &[char], right: &[char], limit: usize) -> Option<usize> {
    if left.len().abs_diff(right.len()) > limit {
        return None;
    }

    // Equal edges can be removed without changing the edit distance.
    let prefix = left.iter().zip(right).take_while(|(a, b)| a == b).count();
    let left = &left[prefix..];
    let right = &right[prefix..];
    let suffix = left
        .iter()
        .rev()
        .zip(right.iter().rev())
        .take_while(|(a, b)| a == b)
        .count();
    let left = &left[..left.len() - suffix];
    let right = &right[..right.len() - suffix];

    let (rows, columns) = if left.len() >= right.len() {
        (left, right)
    } else {
        (right, left)
    };
    if columns.is_empty() {
        return Some(rows.len());
    }

    // A path with cost <= limit never strays beyond this diagonal band.
    let limit = limit.min(rows.len());
    let outside = limit + 1;
    let width = columns.len();
    let mut previous = vec![outside; width + 1];
    let mut current = vec![outside; width + 1];
    for (j, cell) in previous.iter_mut().take(limit + 1).enumerate() {
        *cell = j;
    }

    for (row_index, row_char) in rows.iter().enumerate() {
        let i = row_index + 1;
        let start = i.saturating_sub(limit).max(1);
        let end = width.min(i.saturating_add(limit));
        current[start - 1] = if start == 1 && i <= limit { i } else { outside };
        if end < width {
            current[end + 1] = outside;
        }

        let mut row_min = current[start - 1];
        for j in start..=end {
            let insertion = current[j - 1] + 1;
            let deletion = previous[j] + 1;
            let substitution = previous[j - 1] + usize::from(*row_char != columns[j - 1]);
            current[j] = insertion.min(deletion).min(substitution).min(outside);
            row_min = row_min.min(current[j]);
        }
        if row_min > limit {
            return None;
        }
        std::mem::swap(&mut previous, &mut current);
    }

    (previous[width] <= limit).then_some(previous[width])
}

#[cfg(test)]
mod tests {
    use super::*;

    // Independent, full-matrix Levenshtein reference without trimming or pruning.
    fn reference_distance(left: &str, right: &str) -> usize {
        let left: Vec<char> = left.chars().collect();
        let right: Vec<char> = right.chars().collect();
        let mut matrix = vec![vec![0; right.len() + 1]; left.len() + 1];
        for (i, row) in matrix.iter_mut().enumerate() {
            row[0] = i;
        }
        for (j, cell) in matrix[0].iter_mut().enumerate() {
            *cell = j;
        }
        for (i, a) in left.iter().enumerate() {
            for (j, b) in right.iter().enumerate() {
                matrix[i + 1][j + 1] = if a == b {
                    matrix[i][j]
                } else {
                    1 + matrix[i][j].min(matrix[i][j + 1]).min(matrix[i + 1][j])
                };
            }
        }
        matrix[left.len()][right.len()]
    }

    fn reference_nearest(query: &str, pool: &[&str]) -> Option<(usize, usize)> {
        pool.iter()
            .enumerate()
            .map(|(index, source)| (index, reference_distance(query, source)))
            .min_by_key(|&(index, distance)| (distance, index))
    }

    fn short_strings(max_length: usize) -> Vec<String> {
        let mut words = vec![String::new()];
        let mut level = words.clone();
        for _ in 0..max_length {
            level = level
                .iter()
                .flat_map(|word| {
                    ['a', 'b', '🦀'].map(|symbol| {
                        let mut next = word.clone();
                        next.push(symbol);
                        next
                    })
                })
                .collect();
            words.extend(level.iter().cloned());
        }
        words
    }

    #[test]
    fn scalar_edits_and_empty_strings() {
        assert_eq!(nearest("", &[]), None);
        assert_eq!(nearest("", &["🦀é"]), Some((0, 2)));
        assert_eq!(nearest("∫🦀", &[""]), Some((0, 2)));
        assert_eq!(nearest("", &["β", "", ""]), Some((1, 0)));
        assert_eq!(nearest("é", &["e\u{301}"]), Some((0, 2)));
        assert_eq!(nearest("🦀", &["🐙"]), Some((0, 1)));
        assert_eq!(nearest("数学", &["代数学"]), Some((0, 1)));
    }

    #[test]
    fn first_ties_duplicates_and_context_changes() {
        // A lexical tie rule would choose "b" from this pool.
        assert_eq!(nearest("a", &["c", "b", "c"]), Some((0, 1)));
        assert_eq!(nearest("a", &["b", "a", "a"]), Some((1, 0)));
        assert_eq!(nearest("a", &["zz", "b", "c"]), Some((1, 1)));
        assert_eq!(nearest("a", &["zz", "c", "b"]), Some((1, 1)));
        assert_eq!(nearest("a", &["zz"]), Some((0, 2)));
        assert_eq!(nearest("c", &["zz", "c", "b"]), Some((1, 0)));
        assert_eq!(nearest("a", &[]), None);
    }

    #[test]
    fn exhaustive_short_ordered_pools() {
        let words = short_strings(2);
        for query in &words {
            assert_eq!(nearest(query, &[]), reference_nearest(query, &[]));
            for a in &words {
                let pool = [a.as_str()];
                assert_eq!(nearest(query, &pool), reference_nearest(query, &pool));
                for b in &words {
                    let pool = [a.as_str(), b.as_str()];
                    assert_eq!(nearest(query, &pool), reference_nearest(query, &pool));
                    for c in &words {
                        let pool = [a.as_str(), b.as_str(), c.as_str()];
                        assert_eq!(nearest(query, &pool), reference_nearest(query, &pool));
                    }
                }
            }
        }
    }

    #[test]
    fn bounded_search_matches_reference() {
        let words = short_strings(3);
        for left in &words {
            for right in &words {
                let distance = reference_distance(left, right);
                let left: Vec<char> = left.chars().collect();
                let right: Vec<char> = right.chars().collect();
                for limit in 0..=4 {
                    assert_eq!(
                        bounded_distance(&left, &right, limit),
                        (distance <= limit).then_some(distance)
                    );
                }
            }
        }
    }

    #[test]
    fn band_edges_and_long_shared_context() {
        for (left, right) in [
            ("kitten", "sitting"),
            ("0123456789", "3456789abc"),
            ("start🦀middle終", "startmiddle終"),
            ("prefixXYZsuffix", "prefix1234suffix"),
            ("abc", "ababc"),
            ("a", "abba"),
        ] {
            let distance = reference_distance(left, right);
            let left: Vec<char> = left.chars().collect();
            let right: Vec<char> = right.chars().collect();
            for limit in 0..=left.len().max(right.len()) {
                assert_eq!(
                    bounded_distance(&left, &right, limit),
                    (distance <= limit).then_some(distance)
                );
            }
        }
    }
}
