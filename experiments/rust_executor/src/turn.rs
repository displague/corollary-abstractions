//! Three unpadded observation_fit.Reader forwards, before softmax or voting.

use crate::quantity::Cursor;

#[path = "binding.rs"]
mod binding;

const WIDTH: usize = 96;
const ROWS: usize = 4096 + 2;
const H: usize = 32;
const BODY: usize = (5 * (18 + H) + 2) * H + (2 * H + 1) * H + (H + 1) * 8;

/// The convolutions use [channel][tap][output] packing to advance a full
/// output vector per scalar input. Both linear layers retain Torch order.
#[repr(C)]
pub struct Weights {
    rows: u32,
    embedding: [[f32; 12]; ROWS],
    body: [f32; BODY],
}

#[repr(C)]
pub struct Input {
    length: u32,
    ids: [u16; WIDTH],
    flags: [[f32; 6]; WIDTH],
}

#[repr(C)]
pub struct Scores {
    status: i32,
    length: u32,
    logits: [[f32; 8]; 3],
}

fn convolve<const C: usize>(
    cursor: &mut Cursor<'_>,
    input: &[[f32; C]],
) -> Option<[[f32; H]; WIDTH]> {
    let mut out = [[0.; H]; WIDTH];
    refresh(cursor, input, &mut out, u128::MAX)?;
    Some(out)
}

/// Recompute complete windows at the indicated output positions. The
/// accumulator order remains identical for isolated and batched inference.
fn refresh<const C: usize>(
    cursor: &mut Cursor<'_>,
    input: &[[f32; C]],
    out: &mut [[f32; H]; WIDTH],
    dirty: u128,
) -> Option<()> {
    let kernel = cursor.matrix::<{ 5 * H }, C>()?;
    let (bias, rest) = cursor.0.split_first_chunk::<H>()?;
    cursor.0 = rest;
    for (i, dst) in out[..input.len()].iter_mut().enumerate() {
        if dirty & (1 << i) == 0 {
            continue;
        }
        let mut sum = [0.; H];
        for (c, channel) in kernel.iter().enumerate() {
            for (k, tap) in channel.as_chunks::<H>().0.iter().enumerate() {
                if let Some(row) = input.get((i + k).wrapping_sub(2)) {
                    let x = row[c];
                    for (v, &w) in sum.iter_mut().zip(tap) {
                        *v += x * w;
                    }
                }
            }
        }
        for ((v, s), &b) in dst.iter_mut().zip(sum).zip(bias) {
            *v = (s + b).max(0.);
        }
    }
    Some(())
}

fn forward(w: &Weights, x: &Input) -> Option<[f32; 8]> {
    let n = x.length as usize;
    let mut rows = [[0.; 18]; WIDTH];
    if !w.body.iter().all(|v| v.abs() <= 64.) {
        return None;
    }
    for (i, row) in rows[..n].iter_mut().enumerate() {
        let word = &w.embedding[x.ids[i] as usize];
        // Only referenced IDs participate. Outside the turn the value is
        // zero, even when embedding[0] or the first layer bias is nonzero.
        if !word.iter().all(|v| v.abs() <= 64.) {
            return None;
        }
        row[..12].copy_from_slice(word);
        row[12..].copy_from_slice(&x.flags[i]);
    }
    let mut cursor = Cursor(&w.body);
    let local = convolve(&mut cursor, &rows[..n])?;
    let context = convolve(&mut cursor, &local[..n])?;
    readout(cursor, &context[..n], &x.flags)
}

fn readout(mut cursor: Cursor<'_>, context: &[[f32; H]], flags: &[[f32; 6]]) -> Option<[f32; 8]> {
    let mut pooled = [0f32; 2 * H];
    for (row, flags) in context.iter().zip(flags) {
        let start = (flags[2] as usize) * H;
        for (v, &value) in pooled[start..].iter_mut().zip(row) {
            *v = v.max(value);
        }
    }
    let hidden = cursor
        .layer::<{ 2 * H }, H>()?
        .run(&pooled)
        .map(|v| v.max(0.));
    let result = cursor.layer::<H, 8>()?.run(&hidden);
    cursor.0.is_empty().then_some(result)
}

fn infer(weights: &[Weights; 3], input: &Input) -> Option<Scores> {
    let rows = weights[0].rows as usize;
    let n = input.length as usize;
    if !(2..=ROWS).contains(&rows)
        || weights.iter().any(|w| w.rows as usize != rows)
        || !(1..=WIDTH).contains(&n)
        || input.ids[..n]
            .iter()
            .any(|&id| id == 0 || id as usize >= rows)
        || input.flags[..n]
            .iter()
            .flatten()
            .any(|&bit| bit != 0. && bit != 1.)
        || input.ids[n..].iter().any(|&id| id != 0)
        || input.flags[n..].iter().flatten().any(|&bit| bit != 0.)
    {
        return None;
    }
    let mut logits = [[0.; 8]; 3];
    for (dst, w) in logits.iter_mut().zip(weights) {
        *dst = forward(w, input)?;
    }
    Some(Scores {
        status: 0,
        length: input.length,
        logits,
    })
}

/// Non-null pointers must refer to complete aligned immutable C-layout
/// buffers for this call. On nonzero status discard all three rows.
// SAFETY: Unique versioned exported name. All borrowed data stays local.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_turn_v1(
    weights: Option<&[Weights; 3]>,
    input: Option<&Input>,
) -> Scores {
    weights
        .zip(input)
        .and_then(|(w, x)| infer(w, x))
        .unwrap_or(Scores {
            status: 1,
            length: 0,
            logits: [[0.; 8]; 3],
        })
}

#[cfg(test)]
mod tests {
    use super::{corollary_turn_v1 as run, *};

    fn blank() -> (Vec<Weights>, Input) {
        // A full set of embedding tables can exhaust a test thread's stack.
        let models = (0..3)
            .map(|_| Weights {
                rows: 3,
                embedding: [[0.; 12]; ROWS],
                body: [0.; BODY],
            })
            .collect();
        let mut x = Input {
            length: 2,
            ids: [0; WIDTH],
            flags: [[0.; 6]; WIDTH],
        };
        x.ids[..2].copy_from_slice(&[2, 1]);
        x.flags[1][2] = 1.;
        (models, x)
    }

    #[test]
    fn rejects_invalid_input_and_discards_partial_scores() {
        let (mut models, mut x) = blank();
        let w: &mut [Weights; 3] = models.first_chunk_mut().unwrap();
        assert_ne!(run(None, Some(&x)).status, 0);
        assert_ne!(run(Some(w), None).status, 0);
        for n in [0, 97, u32::MAX] {
            x.length = n;
            assert_ne!(run(Some(w), Some(&x)).status, 0);
        }
        x.length = 2;
        for id in [0, 3, u16::MAX] {
            x.ids[0] = id;
            assert_ne!(run(Some(w), Some(&x)).status, 0);
        }
        x.ids[0] = 2;
        x.ids[2] = 1;
        assert_ne!(run(Some(w), Some(&x)).status, 0);
        x.ids[2] = 0;
        for bit in [0.5, -1., 2., f32::NAN] {
            x.flags[1][2] = bit;
            assert_ne!(run(Some(w), Some(&x)).status, 0);
        }
        x.flags[1][2] = 1.;
        w[0].body[BODY - 1] = 3.;
        for rows in [0, 2, 4, u32::MAX] {
            w[2].rows = rows;
            assert_ne!(run(Some(w), Some(&x)).status, 0);
        }
        w[2].rows = 3;
        for bad in [65., f32::INFINITY, f32::NAN] {
            w[2].embedding[1][0] = bad;
            assert_ne!(run(Some(w), Some(&x)).status, 0);
            w[2].embedding[1][0] = 0.;
            w[2].body[BODY - 1] = bad;
            let result = run(Some(w), Some(&x));
            assert_ne!(result.status, 0);
            assert_eq!(result.logits, [[0.; 8]; 3]);
            w[2].body[BODY - 1] = 0.;
        }
        assert_eq!(run(Some(w), Some(&x)).status, 0);
    }

    #[test]
    fn zero_outside_the_turn_and_separate_pooling() {
        let (mut models, mut x) = blank();
        let w: &mut [Weights; 3] = models.first_chunk_mut().unwrap();
        for (i, model) in w.iter_mut().enumerate() {
            model.embedding[0][0] = 9.;
            model.embedding[1][0] = 3.;
            model.body[3 * H] = 1.; // first hidden reads its right neighbour
            model.body[(5 * 18 + 1 + 2) * H] = 1.; // preserve the hidden channel
            let head = (5 * (18 + H) + 2) * H;
            model.body[head] = 1.;
            model.body[head + H] = 2.;
            model.body[head + (2 * H + 1) * H + (i + 2) * H] = 1.;
        }
        for expected in [3., 6.] {
            let result = run(Some(w), Some(&x));
            assert_eq!(result.status, 0);
            for (i, row) in result.logits.iter().enumerate() {
                assert_eq!(row[i + 2], expected);
            }
            x.flags[0][2] = 1.;
        }
    }
}
