//! Several alternative token encodings on a single pair of turns.
use super::{Cursor, H, ROWS, WIDTH, Weights, readout, refresh};

const LIMIT: usize = 45;

#[repr(C)]
pub struct Batch {
    count: u32,
    length: u32,
    ids: [[u16; WIDTH]; LIMIT],
    flags: [[f32; 6]; WIDTH],
}

#[repr(C)]
#[derive(Default, Clone, Copy)]
pub struct ResultRow {
    length: u32,
    logits: [[f32; 8]; 3],
}

fn affected(bits: u128) -> u128 {
    bits | bits << 1 | bits >> 1 | bits << 2 | bits >> 2
}

fn infer(weights: &[Weights; 3], x: &Batch) -> Option<[ResultRow; LIMIT]> {
    let n = x.length as usize;
    let count = x.count as usize;
    let rows = weights[0].rows as usize;
    if !(1..=LIMIT).contains(&count)
        || !(1..=WIDTH).contains(&n)
        || !(2..=ROWS).contains(&rows)
        || weights.iter().any(|w| w.rows as usize != rows)
        || x.flags[..n].iter().flatten().any(|&b| b != 0. && b != 1.)
        || x.flags[n..].iter().flatten().any(|&b| b != 0.)
        || x.ids[count..].iter().flatten().any(|&id| id != 0)
        || x.ids[..count].iter().any(|ids| {
            ids[..n].iter().any(|&id| id == 0 || id as usize >= rows)
                || ids[n..].iter().any(|&id| id != 0)
        })
    {
        return None;
    }
    let mut scores = [ResultRow::default(); LIMIT];
    for (voter, w) in weights.iter().enumerate() {
        if !w.body.iter().all(|v| v.abs() <= 64.) {
            return None;
        }
        let mut tokens = [[0.; 18]; WIDTH];
        let mut local = [[0.; H]; WIDTH];
        let mut context = [[0.; H]; WIDTH];
        // Start with no tokens. Every ID is nonzero, so the first proposal
        // initializes every input position and both convolution buffers.
        let mut previous = &[0u16; WIDTH];
        for (ids, score) in x.ids[..count].iter().zip(&mut scores) {
            let mut changed = 0u128;
            for i in 0..n {
                if ids[i] != previous[i] {
                    let word = &w.embedding[ids[i] as usize];
                    if !word.iter().all(|v| v.abs() <= 64.) {
                        return None;
                    }
                    tokens[i][..12].copy_from_slice(word);
                    tokens[i][12..].copy_from_slice(&x.flags[i]);
                    changed |= 1 << i;
                }
            }
            let mut cursor = Cursor(&w.body);
            let dirty = affected(changed);
            refresh(&mut cursor, &tokens[..n], &mut local, dirty)?;
            refresh(&mut cursor, &local[..n], &mut context, affected(dirty))?;
            score.logits[voter] = readout(cursor, &context[..n], &x.flags)?;
            score.length = x.length;
            previous = ids;
        }
    }
    Some(scores)
}

/// The two inputs must be aligned, complete, immutable buffers and the output
/// must be exclusively writable for the duration of the call. Nonzero status
/// invalidates the entire output. No state is shared across calls.
// SAFETY: Unique versioned symbol with fixed C-layout buffers.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_binding_v1(
    weights: Option<&[Weights; 3]>,
    input: Option<&Batch>,
    output: Option<&mut [ResultRow; LIMIT]>,
) -> i32 {
    let Some(out) = output else { return 1 };
    if let Some(result) = weights.zip(input).and_then(|(w, x)| infer(w, x)) {
        *out = result;
        return 0;
    }
    out.fill(ResultRow::default());
    1
}

#[cfg(test)]
mod tests {
    use super::{corollary_binding_v1 as run, *};
    use crate::turn::{BODY, Input, infer as single};

    fn setup() -> (Vec<Weights>, Batch) {
        let models = (0..3)
            .map(|i| {
                let mut w = Weights {
                    rows: 4,
                    embedding: [[0.; 12]; ROWS],
                    body: [0.; BODY],
                };
                w.embedding[2][0] = 2.;
                w.embedding[3][0] = 3.;
                // Two extreme taps carry a change through four tokens.
                let tap = [0, 2, 4][i] * H;
                w.body[tap] = 1.;
                w.body[(5 * 18 + 1) * H + tap] = 1.;
                w.body[(5 * (18 + H) + 2) * H] = 1.;
                w.body[(5 * (18 + H) + 2 + 2 * H + 1) * H] = 1.;
                w
            })
            .collect();
        let x = Batch {
            count: LIMIT as u32,
            length: WIDTH as u32,
            ids: [[1; WIDTH]; LIMIT],
            flags: [[0.; 6]; WIDTH],
        };
        (models, x)
    }

    #[test]
    fn changes_at_both_edges_and_above_bit_63_match_full_inference() {
        let (models, mut x) = setup();
        let w = models.first_chunk().unwrap();
        for (j, ids) in x.ids.iter_mut().enumerate() {
            if j % 5 != 0 {
                ids[[0, 4, 63, 64, 91, 95][j % 6]] = 2 + j as u16 % 2;
            }
        }
        let result = infer(w, &x).unwrap();
        let mut seen = [false; 3];
        for (ids, got) in x.ids.iter().zip(result) {
            let input = Input {
                length: x.length,
                ids: *ids,
                flags: x.flags,
            };
            assert_eq!(got.logits, single(w, &input).unwrap().logits);
            for (row, s) in got.logits.iter().zip(&mut seen) {
                *s |= row[0] > 0.;
            }
        }
        assert_eq!(seen, [true; 3]);
    }

    #[test]
    fn malformed_batch_rejected_before_exposing_any_scores() {
        let (mut models, mut x) = setup();
        let w = models.first_chunk_mut().unwrap();
        let mut out = [ResultRow::default(); LIMIT];
        assert_ne!(run(None, Some(&x), Some(&mut out)), 0);
        assert_ne!(run(Some(w), None, Some(&mut out)), 0);
        assert_ne!(run(Some(w), Some(&x), None), 0);
        for bad in [0, 1, 46, u32::MAX] {
            x.count = bad; // Even count 1 is invalid with dirty tail rows.
            assert!(infer(w, &x).is_none());
        }
        x.count = LIMIT as u32;
        x.length = 95;
        assert!(infer(w, &x).is_none());
        x.length = WIDTH as u32;
        x.flags[0][2] = f32::NAN;
        assert!(infer(w, &x).is_none());
        x.flags[0][2] = 1.;
        for bad in [0, 4, u16::MAX] {
            x.ids[44][95] = bad;
            assert!(infer(w, &x).is_none());
        }
        x.ids[44][95] = 3;
        assert_eq!(run(Some(w), Some(&x), Some(&mut out)), 0);
        w[2].embedding[3][0] = f32::INFINITY;
        assert_ne!(run(Some(w), Some(&x), Some(&mut out)), 0);
        assert!(out.iter().all(|r| r.length == 0));
    }
}
