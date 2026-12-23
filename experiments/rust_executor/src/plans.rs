//! Score a prepared list of candidate readings with one joint reader.
//! Expect absolute logit error below 1e-4 against float32 PyTorch. The
//! caller supplies the candidates and owns any tie handling or execution.

use crate::portion::{ENCODER_WEIGHTS, H, MAX_ROWS, encode};
use crate::quantity::Cursor;

const WIDTH: usize = 64;
const EMBED: usize = 16;
const FEATURES: usize = 8;
const LIMIT: usize = 68;
const OPS: usize = 7;
const JOINED: usize = 4 * H;
const FIXED: usize = ENCODER_WEIGHTS + (JOINED + 1) * H + (H + 1) * OPS;

/// IDs form a nonempty prefix. Features are in [0, 1]. Each candidate is
/// [operation (0..=6), left, right, divisor]. Addresses are one-based token
/// positions or zero for the null state. Zero-fill all unused rows.
#[repr(C)]
pub struct PlanInput {
    pub ids: [u32; WIDTH],
    pub features: [[f32; FEATURES]; WIDTH],
    pub count: u32,
    pub plans: [[u32; 4]; LIMIT],
}

#[repr(C)]
pub struct PlanScores {
    pub status: i32,
    pub logits: [f32; LIMIT],
}

const INVALID: PlanScores = PlanScores {
    status: 1,
    logits: [0.; LIMIT],
};

// Accumulate in the original input order while updating all outputs in parallel.
fn accumulate(out: &mut [f32; H], state: &[f32; H], weights: &[[f32; H]; H]) {
    for (&value, row) in state.iter().zip(weights) {
        for (sum, weight) in out.iter_mut().zip(row) {
            *sum += value * weight;
        }
    }
}

fn forward(weights: &[f32], x: &PlanInput) -> Option<PlanScores> {
    let (embedding, parameters) = weights.split_at(weights.len() - FIXED);
    let words = embedding.as_chunks::<EMBED>().0;
    let n = x.ids.iter().position(|&id| id == 0).unwrap_or(WIDTH);
    let count = x.count as usize;
    if n == 0
        || x.ids[n..].iter().any(|&id| id != 0)
        || x.features[..n]
            .iter()
            .flatten()
            .any(|v| !(0.0..=1.0).contains(v))
        || x.features[n..].iter().flatten().any(|&v| v != 0.)
        || !(1..=LIMIT).contains(&count)
        || x.plans[..count]
            .iter()
            .any(|p| p[0] as usize >= OPS || p[1..].iter().any(|&i| i as usize > n))
        || x.plans[count..].iter().any(|&p| p != [0; 4])
        || words[0] != [0.; EMBED]
        || !weights.iter().fold(true, |valid, v| valid & v.is_finite())
    {
        return None;
    }

    let mut tokens = [[0.; EMBED + FEATURES]; WIDTH];
    for (i, token) in tokens[..n].iter_mut().enumerate() {
        token[..EMBED].copy_from_slice(words.get(x.ids[i] as usize)?);
        token[EMBED..].copy_from_slice(&x.features[i]);
    }
    let mut w = Cursor(parameters);
    let hidden = encode::<WIDTH>(&mut w, &tokens[..n])?;
    let mut pool = [0_f32; H];
    for state in &hidden[..n] {
        for (v, &h) in pool.iter_mut().zip(state) {
            *v = v.max(h);
        }
    }

    // Transpose the projection once per call. Each candidate starts with the
    // same pooled contribution and null addresses contribute nothing.
    let projection = w.matrix::<JOINED, H>()?;
    let (bias, rest) = w.0.split_first_chunk::<H>()?;
    w.0 = rest;
    let readout = w.layer::<H, OPS>()?;
    let packed: [[f32; H]; JOINED] =
        std::array::from_fn(|i| std::array::from_fn(|j| projection[j][i]));
    let blocks = packed.as_chunks::<H>().0;
    let mut base = [0.; H];
    accumulate(&mut base, &pool, &blocks[0]);
    let mut logits = [0.; LIMIT];
    for (plan, logit) in x.plans[..count].iter().zip(&mut logits) {
        let mut z = base;
        for (matrix, &pos) in blocks[1..].iter().zip(&plan[1..]) {
            if pos != 0 {
                accumulate(&mut z, &hidden[pos as usize - 1], matrix);
            }
        }
        for (v, b) in z.iter_mut().zip(bias) {
            *v += b;
            if !v.is_finite() {
                return None;
            }
            *v = v.max(0.);
        }
        let scores = readout.run(&z);
        if !scores.iter().all(|v| v.is_finite()) {
            return None;
        }
        *logit = scores[plan[0] as usize];
    }
    w.0.is_empty().then_some(PlanScores { status: 0, logits })
}

/// Weight count is in f32 elements. The embedding has 2..=8192 rows including
/// padding (0) and unknown (1). Pack convolutions in [input, tap, output]
/// order, dense weights in [output, input] order, each followed by its bias.
/// Status 0 returns 1..=68 logits in candidate order with a zero suffix.
/// Status 1 invalidates the entire result.
///
/// # Safety
/// A non-null input must be an aligned, initialized PlanInput. For accepted
/// counts, aligned non-null weights must address weight_count initialized
/// elements. Keep both buffers readable and immutable throughout the call.
// SAFETY: This crate owns the versioned symbol. No input borrow escapes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn corollary_plans_v1(
    weights: *const f32,
    weight_count: usize,
    input: Option<&PlanInput>,
) -> PlanScores {
    let Some(x) = input else { return INVALID };
    if !(FIXED + 2 * EMBED..=FIXED + MAX_ROWS * EMBED).contains(&weight_count)
        || !(weight_count - FIXED).is_multiple_of(EMBED)
        || weights.is_null()
        || !weights.is_aligned()
    {
        return INVALID;
    }
    // SAFETY: The count is bounded below isize::MAX bytes, and the caller
    // guarantees readable, immutable storage for this aligned array.
    let weights = unsafe { std::slice::from_raw_parts(weights, weight_count) };
    forward(weights, x).unwrap_or(INVALID)
}

#[cfg(test)]
mod tests {
    use super::*;

    const LOCAL: usize = 3 * EMBED;
    const NEAR: usize = LOCAL + (24 * 5 + 1) * H;
    const FAR: usize = NEAR + (H * 5 + 1) * H;
    const PROJECT: usize = FAR + (H * 5 + 1) * H;
    const READOUT: usize = PROJECT + (JOINED + 1) * H;
    const COUNT: usize = READOUT + (H + 1) * OPS;

    fn input() -> PlanInput {
        let mut x = PlanInput {
            ids: [0; WIDTH],
            features: [[0.; FEATURES]; WIDTH],
            count: 1,
            plans: [[0; 4]; LIMIT],
        };
        x.ids[0] = 1;
        x
    }

    fn score(w: &[f32], x: &PlanInput) -> PlanScores {
        // SAFETY: Both immutable buffers live through the entire call.
        unsafe { corollary_plans_v1(w.as_ptr(), w.len(), Some(x)) }
    }

    fn reject(w: &[f32], x: &PlanInput) {
        let out = score(w, x);
        assert_eq!(out.status, 1);
        assert_eq!(out.logits, [0.; LIMIT]);
    }

    #[test]
    fn pool_and_three_distinct_one_based_addresses_with_nulls_and_relu() {
        let mut x = input();
        x.ids[..3].copy_from_slice(&[2, 1, 1]);
        x.features[1][7] = 0.5;
        x.features[2][7] = 1.;
        x.count = 4;
        x.plans[..4].copy_from_slice(&[[0, 0, 0, 0], [0, 1, 2, 3], [6, 3, 0, 1], [6, 0, 0, 0]]);
        let mut w = vec![0.; COUNT];
        // Embedding and final feature give [3, 2, 4] on channel 12.
        // The far residual adds the value two positions back, giving [3, 2, 7].
        w[2 * EMBED + 7] = 3.;
        w[LOCAL + (7 * 5 + 2) * H + 12] = 1.;
        w[LOCAL + (23 * 5 + 2) * H + 12] = 4.;
        w[FAR + (12 * 5 + 1) * H + 12] = 1.;
        // Unit 8 = ReLU(2 * pool + left + 10 * right + 100 * divisor - 16).
        for (slot, weight) in [2., 1., 10., 100.].into_iter().enumerate() {
            w[PROJECT + 8 * JOINED + slot * H + 12] = weight;
        }
        w[READOUT - H + 8] = -16.;
        w[READOUT + 8] = 1.;
        w[READOUT + 6 * H + 8] = 2.;
        w[COUNT - OPS] = 5.;
        w[COUNT - 1] = -7.;
        let out = score(&w, &x);
        assert_eq!(out.status, 0);
        let mut expected = [0.; LIMIT];
        expected[..4].copy_from_slice(&[5., 726., 603., -7.]);
        assert_eq!(out.logits, expected);
    }

    #[test]
    fn full_width_all_operations_and_vocab_bounds() {
        for rows in [2, 197, MAX_ROWS] {
            let mut w = vec![0.; FIXED + rows * EMBED];
            let mut x = input();
            x.ids.fill((rows - 1) as u32);
            x.count = LIMIT as u32;
            for (i, p) in x.plans.iter_mut().enumerate() {
                let op = i % OPS;
                *p = [op as u32, 1, 64, 64];
                let end = w.len() - OPS;
                w[end + op] = op as f32 + 1.;
            }
            let out = score(&w, &x);
            assert_eq!(out.status, 0);
            assert_eq!(out.logits, std::array::from_fn(|i| (1 + i % OPS) as f32));
            x.ids[WIDTH - 1] = rows as u32;
            reject(&w, &x);
        }
    }

    #[test]
    fn invalid_ids_features_candidates_and_padding() {
        let w = vec![0.; COUNT];
        let mut x = input();
        x.ids[0] = 0;
        reject(&w, &x);
        x.ids[2] = 1;
        x.ids[0] = 1;
        reject(&w, &x);
        x.ids[2] = 0;
        for v in [-0.1, 1.1, f32::INFINITY, f32::NAN] {
            x.features[0][0] = v;
            reject(&w, &x);
        }
        x.features[0][0] = 1.;
        x.features[1][0] = 0.5;
        reject(&w, &x);
        x.features[1][0] = 0.;
        for count in [0, 69, u32::MAX] {
            x.count = count;
            reject(&w, &x);
        }
        x.count = 1;
        x.plans[1] = [1, 0, 0, 0];
        reject(&w, &x);
        x.count = 2;
        for bad in [
            [7, 0, 0, 0],
            [0, 2, 0, 0],
            [0, 0, 2, 0],
            [0, 0, 0, u32::MAX],
        ] {
            x.plans[1] = bad;
            reject(&w, &x);
        }
        x.plans[1] = [0, 1, 1, 1];
        assert_eq!(score(&w, &x).status, 0);
    }

    #[test]
    fn c_layout_and_invalid_buffers() {
        use super::corollary_plans_v1 as call;
        assert_eq!(size_of::<PlanInput>(), 3396);
        assert_eq!(size_of::<PlanScores>(), 276);
        let x = input();
        let w = vec![0.; FIXED + (MAX_ROWS + 1) * EMBED];
        for n in [0, FIXED + EMBED, COUNT - 1, COUNT + 1, w.len()] {
            reject(&w[..n], &x);
        }
        let p = w.as_ptr();
        // SAFETY: Null, unaligned and oversized buffers are explicitly rejected.
        unsafe {
            assert_eq!(call(p, COUNT, None).status, 1);
            assert_eq!(call(std::ptr::null(), COUNT, Some(&x)).status, 1);
            assert_eq!(call(p.byte_add(1), COUNT, Some(&x)).status, 1);
            assert_eq!(call(p, usize::MAX, Some(&x)).status, 1);
        }
    }

    #[test]
    fn bad_embedding_unused_nonfinite_weights_and_overflow() {
        let mut x = input();
        let mut w = vec![0.; COUNT];
        for (i, value) in [(0, 1.), (2 * EMBED, f32::NAN), (COUNT - 1, f32::INFINITY)] {
            w[i] = value;
            reject(&w, &x);
            w[i] = 0.;
        }
        x.count = 2;
        x.plans[1] = [1, 1, 0, 0];
        w[COUNT - OPS] = 3.; // An invalid second plan must discard the first score.
        w[EMBED] = 2.;
        w[LOCAL + 2 * H] = -f32::MAX;
        reject(&w, &x);
        w[LOCAL + 2 * H] = 1.;
        w[PROJECT + H] = -f32::MAX; // Before ReLU.
        reject(&w, &x);
        w[PROJECT + H] = 1.;
        w[READOUT + H] = f32::MAX;
        reject(&w, &x);
    }
}
