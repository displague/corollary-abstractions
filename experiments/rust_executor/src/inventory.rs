//! One inventory_reader.Reader forward pass and an optional guarded panel.

pub mod inquiry;
pub mod panel;

use crate::quantity::Cursor;

const WIDTH: usize = 96;
const EMBEDDING: usize = 12;
const HIDDEN: usize = 24;
const ROWS: usize = 512 + 3;
const BODY: usize = (5 * (EMBEDDING + 2 * HIDDEN) + 3) * HIDDEN + (2 + 4) * (HIDDEN + 1);

/// Pack convolutions as [input][kernel][output] then bias. Leave the
/// final gate and per-token tag layers in Torch parameter order.
#[repr(C)]
pub struct Weights {
    rows: u32,
    embedding: [[f32; EMBEDDING]; ROWS],
    body: [f32; BODY],
}

#[repr(C)]
pub struct Input {
    ids: [u16; WIDTH],
}

#[repr(C)]
pub struct Scores {
    status: i32,
    good: [f32; 2],
    tags: [[f32; 4]; WIDTH],
}

type Hidden = [[f32; HIDDEN]; WIDTH];

fn convolve<const C: usize>(
    weights: &mut Cursor<'_>,
    input: &[[f32; C]; WIDTH],
    n: usize,
    dilation: usize,
    residual: Option<&Hidden>,
) -> Option<Hidden> {
    let kernel = weights.matrix::<{ 5 * HIDDEN }, C>()?;
    let bias = weights.0.first_chunk::<HIDDEN>()?;
    weights.0 = &weights.0[HIDDEN..];
    let mut output = [[0.; HIDDEN]; WIDTH];
    // Mask after each ReLU. The first layer can still see the embedding
    // of ID zero within the 96 slots. Outside the tensor Conv1d sees zero.
    for (i, row) in output[..n].iter_mut().enumerate() {
        for (channel, taps) in kernel.iter().enumerate() {
            for (k, tap) in taps.as_chunks::<HIDDEN>().0.iter().enumerate() {
                let pos = (i + k * dilation).wrapping_sub(2 * dilation);
                if let Some(values) = input.get(pos) {
                    let x = values[channel];
                    for (v, &w) in row.iter_mut().zip(tap) {
                        *v += x * w;
                    }
                }
            }
        }
        for (j, v) in row.iter_mut().enumerate() {
            *v += bias[j];
            if let Some(skip) = residual {
                *v += skip[i][j];
            }
            *v = v.max(0.);
        }
    }
    Some(output)
}

fn heads(
    w: &Weights,
    x: &Input,
    logits: Option<&mut [[f32; 4]; WIDTH]>,
) -> Option<([f32; 2], usize)> {
    let body = if logits.is_some() {
        &w.body[..]
    } else {
        &w.body[..BODY - 4 * (HIDDEN + 1)]
    };
    let rows = w.rows as usize;
    let n = x.ids.iter().position(|&i| i == 0).unwrap_or(WIDTH);
    if !(3..=ROWS).contains(&rows)
        || n == 0
        || x.ids[..n].iter().any(|&i| i as usize >= rows)
        || x.ids[n..].iter().any(|&i| i != 0)
        || !w.embedding[..rows]
            .iter()
            .flatten()
            .chain(body)
            .all(|v| v.abs() <= 64.)
        || w.embedding[rows..].iter().flatten().any(|&v| v != 0.)
    {
        return None;
    }
    let words = x.ids.map(|id| w.embedding[id as usize]);
    let mut cursor = Cursor(body);
    let mut h = convolve(&mut cursor, &words, n, 1, None)?;
    for d in [1, 2] {
        h = convolve(&mut cursor, &h, n, d, Some(&h))?;
    }
    let good = cursor.layer::<HIDDEN, 2>()?;
    let mut pooled = [0f32; HIDDEN];
    for row in &h[..n] {
        for (v, &x) in pooled.iter_mut().zip(row) {
            *v = v.max(x);
        }
    }
    if let Some(out) = logits {
        let tags = cursor.layer::<HIDDEN, 4>()?;
        // All inactive rows are zero and receive the tag bias.
        out[n..].fill(tags.run(&[0.; HIDDEN]));
        for (dst, row) in out[..n].iter_mut().zip(&h) {
            *dst = tags.run(row);
        }
    }
    cursor.0.is_empty().then(|| (good.run(&pooled), n))
}

fn forward(w: &Weights, x: &Input) -> Option<Scores> {
    let mut tags = [[0.; 4]; WIDTH];
    let (good, _) = heads(w, x, Some(&mut tags))?;
    Some(Scores {
        status: 0,
        good,
        tags,
    })
}

/// Non-null arguments must be complete, aligned, immutable C-layout buffers
/// for this call. On nonzero status discard all scores and retry in Torch.
// SAFETY: Unique versioned symbol. No caller buffers are retained.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_inventory_v1(
    weights: Option<&Weights>,
    input: Option<&Input>,
) -> Scores {
    weights
        .zip(input)
        .and_then(|(w, x)| forward(w, x))
        .unwrap_or(Scores {
            status: 1,
            good: [0.; 2],
            tags: [[0.; 4]; WIDTH],
        })
}

#[cfg(test)]
mod tests {
    use super::{corollary_inventory_v1 as run, *};

    fn empty() -> Weights {
        Weights {
            rows: 3,
            embedding: [[0.; EMBEDDING]; ROWS],
            body: [0.; BODY],
        }
    }

    #[test]
    fn rejects_bad_padding_ids_rows_and_weights() {
        let mut w = empty();
        let mut x = Input { ids: [1; WIDTH] };
        assert_ne!(run(None, Some(&x)).status, 0);
        assert_ne!(run(Some(&w), None).status, 0);
        for first in [0, 3, u16::MAX] {
            x.ids[0] = first;
            assert_ne!(run(Some(&w), Some(&x)).status, 0);
        }
        x.ids.fill(0);
        assert_ne!(run(Some(&w), Some(&x)).status, 0);
        x.ids[0] = 2;
        for rows in [0, 2, ROWS as u32 + 1, u32::MAX] {
            w.rows = rows;
            assert_ne!(run(Some(&w), Some(&x)).status, 0);
        }
        w.rows = 3;
        w.embedding[3][0] = 1.;
        assert_ne!(run(Some(&w), Some(&x)).status, 0);
        w.embedding[3][0] = 0.;
        for bad in [f32::INFINITY, f32::NAN, -65.] {
            w.body[BODY - 1] = bad;
            assert_ne!(run(Some(&w), Some(&x)).status, 0);
            w.body[BODY - 1] = 0.;
            w.embedding[0][0] = bad;
            assert_ne!(run(Some(&w), Some(&x)).status, 0);
        }
    }

    #[test]
    fn distinguishes_masked_padding_from_tensor_boundary() {
        let mut w = empty();
        w.rows = ROWS as u32;
        w.embedding[0][0] = 3.;
        w.embedding[ROWS - 1][0] = 2.;
        // Channel zero reads its right neighbour. The second residual
        // reaches two positions to the left. The first block is identity.
        w.body[3 * HIDDEN] = 1.;
        w.body[(5 * (EMBEDDING + HIDDEN) + 2) * HIDDEN + HIDDEN] = 1.;
        w.body[BODY - 6 * (HIDDEN + 1)] = 1.;
        w.body[BODY - 4 * (HIDDEN + 1)] = 2.;
        w.body[BODY - 4] = -1.;
        let mut x = Input { ids: [0; WIDTH] };
        x.ids[..4].fill((ROWS - 1) as u16);
        let scores = run(Some(&w), Some(&x));
        assert_eq!(scores.status, 0);
        assert_eq!(scores.good, [5., 0.]);
        assert_eq!(
            &scores.tags[..5]
                .iter()
                .map(|row| row[0])
                .collect::<Vec<_>>(),
            &[3., 3., 7., 9., -1.]
        );
        x.ids.fill((ROWS - 1) as u16);
        let full = run(Some(&w), Some(&x));
        assert_eq!(full.status, 0);
        assert_eq!(full.good, [4., 0.]);
        assert_eq!(full.tags[WIDTH - 1][0], 3.);
    }
}
