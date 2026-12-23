//! Match spellings across an observation and a query, without transitive closure.
//! Python assigns collision-free labels within a call. Each row contains one
//! spelling, its three regular variants and up to three zero-padded EWT lemmas.
const WIDTH: usize = 96;
type Word = [u16; 7];

#[repr(C)]
pub struct Links {
    status: i32,
    length: u32,
    flags: [u8; WIDTH],
}

fn matches(a: &Word, b: &Word) -> bool {
    a[..4].contains(&b[0])
        || b[1..4].contains(&a[0])
        || (a[4] != 0 && b[4] != 0 && a[4..].iter().any(|&x| x != 0 && b[4..].contains(&x)))
}

/// A non-null argument must reference the full immutable, aligned input for
/// the call. The result is returned by value. No addresses are retained.
// SAFETY: Unique symbol, fixed-width input and C-layout result.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_observation_links_v1(
    rows: Option<&[Word; WIDTH]>,
    length: u32,
    split: u32,
) -> Links {
    let mut out = Links {
        status: 1,
        length,
        flags: [0; WIDTH],
    };
    let Some(rows) = rows else { return out };
    let (n, split) = (length as usize, split as usize);
    if split == 0
        || split >= n
        || n > WIDTH
        || rows[n..].iter().any(|row| *row != [0; 7])
        || rows[..n]
            .iter()
            .any(|row| row[..4].contains(&0) || row[4..].windows(2).any(|w| w[0] == 0 && w[1] != 0))
    {
        return out;
    }
    for (i, a) in rows[..split].iter().enumerate() {
        for (j, b) in rows[split..n].iter().enumerate() {
            if matches(a, b) {
                out.flags[i] = 1;
                out.flags[split + j] = 1;
            }
        }
    }
    out.status = 0;
    out
}

#[cfg(test)]
mod tests {
    use super::{corollary_observation_links_v1 as run, *};

    #[test]
    fn rejected_inputs() {
        assert_eq!(size_of::<Links>(), 104);
        assert_ne!(run(None, 2, 1).status, 0);
        let mut rows = [[0; 7]; WIDTH];
        rows[..2].fill([1, 2, 3, 4, 0, 0, 0]);
        for (n, split) in [(0, 0), (2, 0), (2, 2), (2, 3), (97, 1), (3, 1)] {
            assert_ne!(run(Some(&rows), n, split).status, 0);
        }
        rows[WIDTH - 1][3] = 1;
        assert_ne!(run(Some(&rows), 2, 1).status, 0);
        rows[WIDTH - 1][3] = 0;
        rows[0][5] = 5;
        assert_ne!(run(Some(&rows), 2, 1).status, 0);
    }

    #[test]
    fn direct_links_only_in_both_directions() {
        let mut rows = [[0; 7]; WIDTH];
        rows[..4].copy_from_slice(&[
            [1, 2, 3, 4, 0, 0, 0],
            [5, 6, 7, 8, 9, 10, 11],
            [12, 13, 14, 15, 0, 0, 0],
            [20, 21, 22, 23, 0, 0, 0],
        ]);
        rows[4..8].copy_from_slice(&[
            [2, 24, 25, 26, 0, 0, 0],
            [27, 28, 29, 30, 31, 11, 0],
            [32, 33, 34, 12, 0, 0, 0],
            [35, 21, 22, 23, 0, 0, 0],
        ]);
        let out = run(Some(&rows), 8, 4);
        assert_eq!(out.status, 0);
        assert_eq!(&out.flags[..8], &[1, 1, 1, 0, 1, 1, 1, 0]);
        assert_eq!(out.flags[8..], [0; WIDTH - 8]);
        rows.fill([1, 2, 3, 4, 0, 0, 0]);
        assert_eq!(run(Some(&rows), WIDTH as u32, 1).flags, [1; WIDTH]);
    }
}
