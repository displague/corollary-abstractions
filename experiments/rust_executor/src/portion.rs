//! One portion_fit.Reader on a prepared utterance. Return logits only.
//! Expect absolute errors below 1e-4 on all six original checkpoints and
//! a median below 100 µs for a release call on 16 tokens with packed weights.

use crate::quantity::Cursor;

const WIDTH: usize = 40;
const EMBED: usize = 24;
pub(crate) const H: usize = 40;
const TAPS: usize = 5;
const ACTIONS: usize = 7;
const LINKS: usize = 4;
pub(crate) const MAX_ROWS: usize = 8192;
pub(crate) const ENCODER_WEIGHTS: usize = ((EMBED + 2 * H) * TAPS + 3) * H;
const FIXED: usize = ENCODER_WEIGHTS + (ACTIONS + LINKS) * (H + 1);

type Map<const W: usize> = [[f32; H]; W];

#[repr(C)]
pub struct PortionScores {
    pub status: i32,
    pub action: [f32; ACTIONS],
    pub roles: [[f32; LINKS]; WIDTH],
}

const INVALID: PortionScores = PortionScores {
    status: 1,
    action: [0.; ACTIONS],
    roles: [[0.; LINKS]; WIDTH],
};

// Each kernel row updates all output channels in parallel, while each
// channel still sums in input/tap order. Never propagate a padded bias.
fn convolve<const I: usize, const D: usize, const W: usize>(
    w: &mut Cursor<'_>,
    input: &[[f32; I]],
    residual: Option<&Map<W>>,
) -> Option<Map<W>> {
    let (weights, rest) = w.0.split_at_checked(I * TAPS * H)?;
    let (bias, rest) = rest.split_first_chunk::<H>()?;
    w.0 = rest;
    let channels = weights.as_chunks::<H>().0.as_chunks::<TAPS>().0;
    let mut result = [[0.; H]; W];
    for (t, row) in result.get_mut(..input.len())?.iter_mut().enumerate() {
        let window: [_; TAPS] = std::array::from_fn(|tap| {
            input
                .get((t + tap * D).wrapping_sub(2 * D))
                .unwrap_or(&[0.; I])
        });
        let mut sum = [0.; H];
        for (i, channel) in channels.iter().enumerate() {
            for (x, kernel) in window.iter().zip(channel) {
                for (s, k) in sum.iter_mut().zip(kernel) {
                    *s += x[i] * k;
                }
            }
        }
        for j in 0..H {
            let v = sum[j] + bias[j] + residual.map_or(0., |r| r[t][j]);
            if !v.is_finite() {
                return None;
            }
            row[j] = v.max(0.);
        }
    }
    Some(result)
}

// Both readers use the same 24-channel input and masked residual stack.
pub(crate) fn encode<const W: usize>(w: &mut Cursor<'_>, input: &[[f32; EMBED]]) -> Option<Map<W>> {
    let n = input.len();
    let local = convolve::<EMBED, 1, W>(w, input, None)?;
    let near = convolve::<H, 1, W>(w, &local[..n], Some(&local))?;
    convolve::<H, 2, W>(w, &near[..n], Some(&near))
}

fn forward(weights: &[f32], ids: &[u32; WIDTH]) -> Option<PortionScores> {
    let (embedding, parameters) = weights.split_at(weights.len() - FIXED);
    let words = embedding.as_chunks::<EMBED>().0;
    let n = ids.iter().position(|&id| id == 0).unwrap_or(WIDTH);
    if n == 0 || ids[n..].iter().any(|&id| id != 0) || words[0] != [0.; EMBED] {
        return None;
    }
    let mut input = [[0.; EMBED]; WIDTH];
    for (x, &id) in input.iter_mut().zip(&ids[..n]) {
        *x = *words.get(id as usize)?;
    }
    // Use a bitwise reduction so the finite check can vectorize, even on
    // embedding rows that this utterance does not use.
    if !weights.iter().fold(true, |valid, x| valid & x.is_finite()) {
        return None;
    }
    let mut w = Cursor(parameters);
    let far = encode::<WIDTH>(&mut w, &input[..n])?;
    let action_head = w.layer::<H, ACTIONS>()?;
    let link_head = w.layer::<H, LINKS>()?;
    // Masked positions have zero hidden states but retain the role bias.
    let mut roles = [link_head.run(&[0.; H]); WIDTH];
    let mut pooled = [0_f32; H];
    for (row, scores) in far[..n].iter().zip(&mut roles) {
        *scores = link_head.run(row);
        for (p, &value) in pooled.iter_mut().zip(row) {
            *p = p.max(value);
        }
    }
    let action = action_head.run(&pooled);
    (w.0.is_empty()
        && action
            .iter()
            .chain(roles.iter().flatten())
            .all(|v| v.is_finite()))
    .then_some(PortionScores {
        status: 0,
        action,
        roles,
    })
}

/// Counts are elements. Weights follow Reader.parameters() order, except
/// Conv1d weights are packed as [input channel, tap, output channel].
/// The embedding has 2..=8192 rows including padding (0) and unknown (1).
/// Supply 40 IDs with a nonempty prefix and zero suffix. Discard nonzero status.
///
/// # Safety
/// For accepted counts, each non-null aligned pointer must refer to a complete
/// initialized array of the stated length, immutable for the entire call.
// SAFETY: The crate owns this versioned symbol. No input borrow escapes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn corollary_portion_v1(
    weights: *const f32,
    weight_count: usize,
    ids: *const u32,
    id_count: usize,
) -> PortionScores {
    if !(FIXED + 2 * EMBED..=FIXED + MAX_ROWS * EMBED).contains(&weight_count)
        || !(weight_count - FIXED).is_multiple_of(EMBED)
        || id_count != WIDTH
        || weights.is_null()
        || !weights.is_aligned()
        || ids.is_null()
        || !ids.is_aligned()
    {
        return INVALID;
    }
    // SAFETY: Validated lengths are bounded well below isize::MAX bytes.
    // The caller guarantees the aligned arrays remain readable and unchanged.
    let weights = unsafe { std::slice::from_raw_parts(weights, weight_count) };
    let ids = unsafe { &*ids.cast::<[u32; WIDTH]>() };
    forward(weights, ids).unwrap_or(INVALID)
}

#[cfg(test)]
mod tests {
    use super::*;

    const LOCAL: usize = 3 * EMBED;
    const NEAR: usize = LOCAL + (EMBED * TAPS + 1) * H;
    const FAR: usize = NEAR + (H * TAPS + 1) * H;
    const ACTION: usize = FAR + (H * TAPS + 1) * H;
    const ROLE: usize = ACTION + (H + 1) * ACTIONS;
    const COUNT: usize = ROLE + (H + 1) * LINKS;

    fn score(w: &[f32], ids: &[u32]) -> PortionScores {
        // SAFETY: Both immutable slices live through the entire call.
        unsafe { corollary_portion_v1(w.as_ptr(), w.len(), ids.as_ptr(), ids.len()) }
    }

    #[test]
    fn asymmetric_taps_residuals_pooling_and_masked_bias() {
        let mut w = vec![0.; COUNT];
        let mut ids = [0; WIDTH];
        ids[..5].copy_from_slice(&[2, 1, 1, 1, 1]);
        w[2 * EMBED + 7] = 3.;
        // One hidden channel. Local reads t-1: [1, 7, 1, 1, 1].
        w[LOCAL + (7 * TAPS + 1) * H + 12] = 2.;
        w[NEAR - H + 12] = 1.;
        // Near reads t+1: [17, 11, 5, 5, 3].
        w[NEAR + (12 * TAPS + 3) * H + 12] = 2.;
        w[FAR - H + 12] = 2.;
        // Far reads t-4 and t+2: [16, 10, 2, 0, 31].
        w[FAR + 12 * TAPS * H + 12] = 2.;
        w[FAR + (12 * TAPS + 3) * H + 12] = 1.;
        w[ACTION - H + 12] = -6.;
        w[ACTION + 6 * H + 12] = 3.;
        w[ROLE - 1] = 9.;
        w[ROLE + 2 * H + 12] = 2.;
        w[COUNT - LINKS + 2] = -3.;
        let out = score(&w, &ids);
        assert_eq!(out.status, 0);
        assert_eq!(out.action, [0., 0., 0., 0., 0., 0., 102.]);
        let mut expected = [[0., 0., -3., 0.]; WIDTH];
        for (row, value) in expected.iter_mut().zip([29., 17., 1., -3., 59.]) {
            row[2] = value;
        }
        assert_eq!(out.roles, expected);
    }

    #[test]
    fn valid_id_bounds_and_contiguous_prefix_required() {
        for rows in [2, 178, MAX_ROWS] {
            let w = vec![0.; FIXED + rows * EMBED];
            let mut ids = [0; WIDTH];
            assert_eq!(score(&w, &ids).status, 1);
            ids[0] = rows as u32 - 1;
            assert_eq!(score(&w, &ids).status, 0);
            ids[WIDTH - 1] = 1;
            assert_eq!(score(&w, &ids).status, 1);
            ids.fill(1);
            assert_eq!(score(&w, &ids).status, 0);
            ids[WIDTH - 1] = rows as u32;
            assert_eq!(score(&w, &ids).status, 1);
        }
    }

    #[test]
    fn reject_invalid_buffers_before_reading() {
        use super::corollary_portion_v1 as call;
        use std::ptr::null;

        let w = vec![0.; FIXED + (MAX_ROWS + 1) * EMBED];
        let ids = [1; WIDTH + 1];
        for n in [0, FIXED + EMBED, COUNT - 1, COUNT + 1, w.len()] {
            assert_eq!(score(&w[..n], &ids[..WIDTH]).status, 1);
        }
        for n in [0, WIDTH - 1, WIDTH + 1] {
            assert_eq!(score(&w[..COUNT], &ids[..n]).status, 1);
        }
        let (p, q) = (w.as_ptr(), ids.as_ptr());
        // SAFETY: Null and unaligned pointers are explicitly rejected.
        unsafe {
            assert_eq!(call(null(), COUNT, q, WIDTH).status, 1);
            assert_eq!(call(p, COUNT, null(), WIDTH).status, 1);
            assert_eq!(call(p.byte_add(1), COUNT, q, WIDTH).status, 1);
            assert_eq!(call(p, COUNT, q.byte_add(1), WIDTH).status, 1);
        }
    }

    #[test]
    fn reject_changed_padding_nonfinite_weights_and_overflow() {
        let mut w = vec![0.; COUNT];
        let ids = [1; WIDTH];
        for (index, value) in [(0, 1.), (2 * EMBED, f32::NAN), (COUNT - 1, f32::INFINITY)] {
            w[index] = value;
            assert_eq!(score(&w, &ids).status, 1);
            w[index] = 0.;
        }
        // Reject even negative overflow that ReLU could otherwise hide.
        w[EMBED] = 2.;
        w[LOCAL + 2 * H] = -f32::MAX;
        assert_eq!(score(&w, &ids).status, 1);
        w[LOCAL + 2 * H] = 1.;
        for head in [ACTION, ROLE] {
            w[head] = f32::MAX;
            let out = score(&w, &ids);
            assert_eq!(out.status, 1);
            assert_eq!(out.action, INVALID.action);
            assert_eq!(out.roles, INVALID.roles);
            w[head] = 0.;
        }
    }
}
