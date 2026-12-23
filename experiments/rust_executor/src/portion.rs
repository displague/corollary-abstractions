//! Score one prepared utterance with a portion or people reader. Return logits only.
//! Expect absolute errors below 1e-4 on all six original checkpoints and
//! a median below 100 µs for a release call on 16 tokens with packed weights.
//! Predict that the people reader preserves the masked role bias, scores the
//! extra classes, and rejects portion weights even with a larger vocabulary.

use crate::quantity::Cursor;

const WIDTH: usize = 40;
const EMBED: usize = 24;
pub(crate) const H: usize = 40;
const TAPS: usize = 5;
pub(crate) const MAX_ROWS: usize = 8192;
pub(crate) const ENCODER_WEIGHTS: usize = ((EMBED + 2 * H) * TAPS + 3) * H;

type Map<const W: usize> = [[f32; H]; W];

#[repr(C)]
pub struct ReaderScores<const ACTIONS: usize, const LINKS: usize> {
    pub status: i32,
    pub action: [f32; ACTIONS],
    pub roles: [[f32; LINKS]; WIDTH],
}

pub type PortionScores = ReaderScores<7, 4>;
pub type PeopleScores = ReaderScores<11, 8>;

impl<const ACTIONS: usize, const LINKS: usize> ReaderScores<ACTIONS, LINKS> {
    const FIXED: usize = ENCODER_WEIGHTS + (ACTIONS + LINKS) * (H + 1);
    const INVALID: Self = Self {
        status: 1,
        action: [0.; ACTIONS],
        roles: [[0.; LINKS]; WIDTH],
    };
}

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

// Portion, people and plan readers share the 24-channel input and residual stack.
pub(crate) fn encode<const W: usize>(w: &mut Cursor<'_>, input: &[[f32; EMBED]]) -> Option<Map<W>> {
    let n = input.len();
    let local = convolve::<EMBED, 1, W>(w, input, None)?;
    let near = convolve::<H, 1, W>(w, &local[..n], Some(&local))?;
    convolve::<H, 2, W>(w, &near[..n], Some(&near))
}

fn forward<const ACTIONS: usize, const LINKS: usize>(
    weights: &[f32],
    ids: &[u32; WIDTH],
) -> Option<ReaderScores<ACTIONS, LINKS>> {
    let (embedding, parameters) =
        weights.split_at(weights.len() - ReaderScores::<ACTIONS, LINKS>::FIXED);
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
    .then_some(ReaderScores {
        status: 0,
        action,
        roles,
    })
}

/// # Safety
/// For accepted counts, each non-null aligned pointer must refer to a complete
/// initialized array of the stated length, immutable for the entire call.
unsafe fn evaluate<const ACTIONS: usize, const LINKS: usize>(
    weights: *const f32,
    weight_count: usize,
    ids: *const u32,
    id_count: usize,
) -> ReaderScores<ACTIONS, LINKS> {
    let fixed = ReaderScores::<ACTIONS, LINKS>::FIXED;
    if !(fixed + 2 * EMBED..=fixed + MAX_ROWS * EMBED).contains(&weight_count)
        || !(weight_count - fixed).is_multiple_of(EMBED)
        || id_count != WIDTH
        || weights.is_null()
        || !weights.is_aligned()
        || ids.is_null()
        || !ids.is_aligned()
    {
        return ReaderScores::INVALID;
    }
    // SAFETY: Validated lengths are bounded well below isize::MAX bytes.
    // The caller guarantees the aligned arrays remain readable and unchanged.
    let weights = unsafe { std::slice::from_raw_parts(weights, weight_count) };
    let ids = unsafe { &*ids.cast::<[u32; WIDTH]>() };
    forward(weights, ids).unwrap_or(ReaderScores::INVALID)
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
    // SAFETY: The caller guarantees evaluate's buffer contract.
    unsafe { evaluate(weights, weight_count, ids, id_count) }
}

/// Same packing, ID and status contract as [corollary_portion_v1], with
/// 11 actions and 8 roles per token. Supply 21,699 + 24 × rows f32 weights.
///
/// # Safety
/// For accepted counts, each non-null aligned pointer must refer to a complete
/// initialized array of the stated length, immutable for the entire call.
// SAFETY: The crate owns this versioned symbol. No input borrow escapes.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn corollary_people_v1(
    weights: *const f32,
    weight_count: usize,
    ids: *const u32,
    id_count: usize,
) -> PeopleScores {
    // SAFETY: The caller guarantees evaluate's buffer contract.
    unsafe { evaluate(weights, weight_count, ids, id_count) }
}

#[cfg(test)]
mod tests {
    use super::*;

    const ACTIONS: usize = 7;
    const LINKS: usize = 4;
    const FIXED: usize = PortionScores::FIXED;
    const INVALID: PortionScores = PortionScores::INVALID;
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

    fn people(w: &[f32], ids: &[u32]) -> PeopleScores {
        // SAFETY: Both immutable slices live through the entire call.
        unsafe { corollary_people_v1(w.as_ptr(), w.len(), ids.as_ptr(), ids.len()) }
    }

    #[test]
    fn versioned_layouts_reject_each_others_weights() {
        assert_eq!(size_of::<PortionScores>(), 672);
        assert_eq!(size_of::<PeopleScores>(), 1328);
        assert_eq!(PortionScores::FIXED, 21_371);
        assert_eq!(PeopleScores::FIXED, 21_699);
        // Both lengths are in range for either reader. Only the row stride
        // disambiguates them when the vocabulary size is unknown.
        let ids = [1; WIDTH];
        let old = vec![0.; 21_371 + 32 * EMBED];
        let new = vec![0.; 21_699 + 32 * EMBED];
        assert_eq!(score(&old, &ids).status, 0);
        assert_eq!(people(&new, &ids).status, 0);
        assert_eq!(people(&old, &ids).status, 1);
        assert_eq!(score(&new, &ids).status, 1);
    }

    #[test]
    fn people_last_action_and_last_role_preserve_masked_bias() {
        const ROLES: usize = ACTION + 11 * (H + 1);
        let mut w = vec![0.; PeopleScores::FIXED + LOCAL];
        let mut ids = [0; WIDTH];
        ids[..2].copy_from_slice(&[2, 1]);
        w[2 * EMBED] = 3.;
        w[EMBED] = 1.;
        w[LOCAL + 2 * H] = 2.; // center tap, residuals carry [6, 2]
        w[ACTION + 10 * H] = 3.;
        w[ROLES - 1] = 5.;
        w[ROLES + 7 * H] = -2.;
        w[ROLES + 8 * H + 7] = 1.;
        let out = people(&w, &ids);
        assert_eq!(out.status, 0);
        let mut action = [0.; 11];
        action[10] = 23.;
        assert_eq!(out.action, action);
        let mut roles = [[0.; 8]; WIDTH];
        for row in &mut roles {
            row[7] = 1.;
        }
        roles[0][7] = -11.;
        roles[1][7] = -3.;
        assert_eq!(out.roles, roles);

        // A nonfinite score in either extra class invalidates the entire call.
        for index in [ACTION + 10 * H, ROLES + 7 * H] {
            let original = w[index];
            w[index] = f32::MAX;
            let out = people(&w, &ids);
            assert_eq!(out.status, 1);
            assert_eq!(out.action, [0.; 11]);
            assert_eq!(out.roles, [[0.; 8]; WIDTH]);
            w[index] = original;
        }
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
        check_buffers(corollary_portion_v1);
        check_buffers(corollary_people_v1);
    }

    fn check_buffers<const A: usize, const L: usize>(
        call: unsafe extern "C" fn(*const f32, usize, *const u32, usize) -> ReaderScores<A, L>,
    ) {
        use std::ptr::null;

        let fixed = ReaderScores::<A, L>::FIXED;
        let count = fixed + 3 * EMBED;
        let w = vec![0.; fixed + (MAX_ROWS + 1) * EMBED];
        let ids = [1; WIDTH + 1];
        let (p, q) = (w.as_ptr(), ids.as_ptr());
        // SAFETY: Live buffers cover all accepted counts. Null and unaligned
        // pointers are explicitly rejected before any read.
        unsafe {
            for n in [0, fixed + EMBED, count - 1, count + 1, w.len(), usize::MAX] {
                assert_eq!(call(p, n, q, WIDTH).status, 1);
            }
            for n in [0, WIDTH - 1, WIDTH + 1, usize::MAX] {
                assert_eq!(call(p, count, q, n).status, 1);
            }
            assert_eq!(call(null(), count, q, WIDTH).status, 1);
            assert_eq!(call(p, count, null(), WIDTH).status, 1);
            assert_eq!(call(p.byte_add(1), count, q, WIDTH).status, 1);
            assert_eq!(call(p, count, q.byte_add(1), WIDTH).status, 1);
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
