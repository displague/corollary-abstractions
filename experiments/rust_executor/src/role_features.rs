//! Linked role features. Zero means a quantity, other labels give the
//! first occurrence (one-based) of the same word, even outside the vocabulary.
const WIDTH: usize = 128;
const SLOTS: usize = 10;

#[repr(C)]
pub struct Features {
    status: i32,
    length: u32,
    rows: [[f32; 12]; WIDTH],
    edges: [[f32; WIDTH]; SLOTS],
}

/// Non-null input must point to a complete immutable 128-byte buffer for the
/// call. Neither literal values nor model indices cross this boundary.
// SAFETY: Unique symbol and C-layout return value. No caller pointers retained.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_role_features_v1(
    labels: Option<&[u8; WIDTH]>,
    length: u32,
    start: u32,
) -> Features {
    let mut out = Features {
        status: 1,
        length,
        rows: [[0.; 12]; WIDTH],
        edges: [[0.; WIDTH]; SLOTS],
    };
    let (n, start) = (length as usize, start as usize);
    let Some(labels) = labels else { return out };
    if start >= n || n > WIDTH || labels[n..].iter().any(|&v| v != 0) {
        return out;
    }
    let labels = &labels[..n];
    let mut last = [0; WIDTH + 1];
    let mut positions = [0; SLOTS];
    let mut count = 0;
    for (i, &label) in labels.iter().enumerate() {
        if label == 0 {
            if count == SLOTS {
                return out;
            }
            positions[count] = i;
            count += 1;
        } else {
            let first = label as usize - 1;
            if first > i || labels[first] != label {
                return out;
            }
            last[label as usize] = i;
        }
    }
    if count < 2 {
        return out;
    }

    let mut mentioned = None;
    for (j, &label) in labels.iter().enumerate() {
        let query = j >= start;
        let id = label as usize;
        let shared = id != 0 && id <= start && last[id] >= start;
        let repeated = id != 0 && last[id] >= id;
        let bit = |b: bool| u8::from(b) as f32;
        out.rows[j] = [
            (j as f64 / n as f64) as f32,
            (n - j) as f32 / WIDTH as f32,
            bit(query),
            bit(id == 0),
            bit(shared),
            bit(repeated),
            bit(j == start),
            bit(j + 1 == n),
            (j.saturating_sub(start) as f64 / (n - start) as f64) as f32,
            bit(shared && query && mentioned.is_none()),
            0.,
            bit(id == 0 && !query),
        ];
        if shared && query {
            mentioned = Some(j);
        }
        if !repeated || (shared && !query) {
            continue;
        }

        // Prefer occurrences before the question when a spelling crosses
        // the boundary. Otherwise use all other occurrences of this word.
        let mut nearest = [WIDTH; SLOTS];
        let mut others = 0;
        for (i, &word) in labels.iter().enumerate() {
            if word == label && i != j && (!shared || i < start) {
                others += 1;
                for (d, &p) in nearest.iter_mut().zip(&positions[..count]) {
                    *d = (*d).min(p.abs_diff(i));
                }
            }
        }
        let weights = nearest.map(|d| {
            if d <= 8 {
                (-0.65 * (d as f64 - 1.)).exp()
            } else {
                0.
            }
        });
        let total: f64 = weights.iter().sum();
        if total > 0. {
            for (row, w) in out.edges.iter_mut().zip(weights) {
                row[j] = (w / total / others as f64) as f32;
            }
        }
    }
    if let Some(j) = mentioned {
        out.rows[j][10] = 1.;
    }
    out.status = 0;
    out
}

#[cfg(test)]
mod tests {
    use super::{corollary_role_features_v1 as run, *};

    #[test]
    fn rejects_invalid_addresses_lengths_counts_and_padding() {
        assert_eq!(size_of::<Features>(), 11272);
        assert_ne!(run(None, 2, 0).status, 0);
        let mut x = [0; WIDTH];
        for (n, start) in [(0, 0), (1, 0), (2, 2), (11, 0), (129, 0)] {
            assert_ne!(run(Some(&x), n, start).status, 0);
        }
        for label in [1, 2, 4, 255] {
            x[2] = label;
            assert_ne!(run(Some(&x), 3, 0).status, 0);
        }
        x[2] = 3;
        assert_ne!(run(Some(&x), 2, 0).status, 0);
        assert_eq!(run(Some(&x), 3, 0).status, 0);
    }

    #[test]
    fn crossing_word_links_only_from_request_back_to_source() {
        let mut x = [0; WIDTH];
        x[..6].copy_from_slice(&[0, 2, 0, 4, 2, 2]);
        let result = run(Some(&x), 6, 4);
        assert_eq!(result.status, 0);
        assert_eq!(result.rows[4][9], 1.);
        assert_eq!(result.rows[5][10], 1.);
        assert_eq!(result.edges[0][..6], [0., 0., 0., 0., 0.5, 0.5]);
        assert_eq!(result.edges[1], result.edges[0]);
    }
}
