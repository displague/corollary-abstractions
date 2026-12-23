//! Frozen owner stance intent logits. The caller owns decoding and endorsement.
//! Expect errors below 1e-4 versus PyTorch on frozen models, unchanged guarded
//! decisions and no changes to quantity or choice tests. Padding participates
//! in the backward GRU but contributes to neither max nor mean pooling.

use crate::quantity::{Cursor, gru_direction};

const WIDTH: usize = 40;
const VOCAB: usize = 593;
const MODEL: usize = 61_656;
const INTENTS: usize = 19;

#[repr(C)]
pub struct Input {
    ids: [u16; WIDTH],
    // Suffix, capitalization. Padding has neither flag.
    flags: [[u8; 2]; WIDTH],
}

impl Input {
    fn active(&self) -> Option<usize> {
        let n = self.ids.iter().position(|&id| id == 0).unwrap_or(WIDTH);
        if n == 0
            || self.ids[..n].iter().any(|&id| id as usize >= VOCAB)
            || self.ids[n..].iter().any(|&id| id != 0)
            || self.flags[..n].iter().flatten().any(|&x| x > 1)
            || self.flags[n..].iter().any(|&pair| pair != [0; 2])
        {
            return None;
        }
        Some(n)
    }
}

#[repr(C)]
pub struct Scores {
    status: i32,
    intents: [f32; INTENTS],
}

fn forward(weights: &[f32; MODEL], input: &Input) -> Option<Scores> {
    let n = input.active()?;
    if !weights.iter().all(|v| v.abs() <= 64.) {
        return None;
    }
    let mut w = Cursor(weights);
    let words = w.matrix::<32, VOCAB>()?;
    let mut data = [[0.; 34]; WIDTH];
    for (i, row) in data.iter_mut().enumerate() {
        row[..32].copy_from_slice(&words[input.ids[i] as usize]);
        row[32..].copy_from_slice(&input.flags[i].map(f32::from));
    }
    let mut hidden = [[0.; 96]; WIDTH];
    for reverse in [false, true] {
        gru_direction::<48, 144, 96, 34, WIDTH>(&mut w, &data, &mut hidden, reverse)?;
    }
    let mut pooled = [0_f32; 192];
    pooled[..96].fill(-1e4);
    for h in &hidden[..n] {
        for (j, &v) in h.iter().enumerate() {
            pooled[j] = pooled[j].max(v);
            pooled[96 + j] += v;
        }
    }
    for v in &mut pooled[96..] {
        *v /= n as f32;
    }
    let features = w.layer::<192, 64>()?.run(&pooled).map(f32::tanh);
    let intents = w.layer::<64, INTENTS>()?.run(&features);
    // The complete Detailed checkpoint includes a pointer head. Validate its
    // layout and bounds with the rest of the model, without predicting roles.
    w.layer::<96, 48>()?;
    w.layer::<48, 5>()?;
    (w.0.is_empty() && intents.iter().all(|v| v.is_finite()))
        .then_some(Scores { status: 0, intents })
}

/// Non-null arguments must be complete, aligned, immutable C-layout buffers
/// for the duration of the call. Discard results on nonzero status.
// SAFETY: This crate owns the versioned symbol. No borrowed data escapes.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_stance_v1(
    weights: Option<&[f32; MODEL]>,
    input: Option<&Input>,
) -> Scores {
    weights
        .zip(input)
        .and_then(|(w, x)| forward(w, x))
        .unwrap_or(Scores {
            status: 1,
            intents: [0.; INTENTS],
        })
}

#[cfg(test)]
mod tests {
    use super::*;

    const GRU: usize = VOCAB * 32;
    const DIRECTION: usize = 144 * (34 + 48 + 2);
    const INTENT: usize = GRU + 2 * DIRECTION;
    const OUTPUT: usize = INTENT + 64 * 193;
    const POINTER: usize = OUTPUT + INTENTS * 65;

    fn sentence() -> Input {
        let mut x = Input {
            ids: [0; WIDTH],
            flags: [[0; 2]; WIDTH],
        };
        x.ids[0] = 592;
        x
    }

    #[test]
    fn layout_masked_pooling_and_reverse_padding() {
        assert_eq!(size_of::<[f32; MODEL]>(), 246624);
        assert_eq!(size_of::<Input>(), 160);
        assert_eq!(size_of::<Scores>(), 80);
        assert_eq!(POINTER + 48 * 97 + 5 * 49, MODEL);
        let mut w = [0.; MODEL];
        // Both gates equal 1/2. At step t the state is tanh(1) * (1 - 2^-t).
        w[GRU + DIRECTION - 48] = 2.;
        w[INTENT - 48] = 2.;
        for (k, column) in [0, 96, 48, 144].into_iter().enumerate() {
            w[INTENT + k * 192 + column] = 1.;
            w[OUTPUT + k * 64 + k] = 1.;
        }
        w[POINTER - 1] = 7.;
        w[POINTER..].fill(-64.);
        let mut x = sentence();
        x.ids[1] = 1;
        let s = corollary_stance_v1(Some(&w), Some(&x));
        assert_eq!(s.status, 0);
        for (logit, scale) in s.intents.iter().zip([0.75, 0.625, 1., 1.]) {
            assert!((*logit - (1_f32.tanh() * scale).tanh()).abs() < 1e-6);
        }
        assert_eq!(s.intents[4..18], [0.; 14]);
        assert_eq!(s.intents[18], 7.);
        x.ids.fill(592);
        x.flags.fill([1, 1]);
        assert_eq!(corollary_stance_v1(Some(&w), Some(&x)).status, 0);
    }

    #[test]
    fn one_word_keeps_embedding_and_flag_order() {
        let mut w = [0.; MODEL];
        w[592 * 32 + 7] = 0.25;
        let candidate = GRU + 96 * 34;
        w[candidate + 7] = 1.;
        w[candidate + 32] = 0.5;
        w[candidate + 33] = -1.;
        w[INTENT] = 1.;
        w[OUTPUT] = 1.;
        for (flags, value) in [([0, 0], 0.25_f32), ([1, 0], 0.75), ([0, 1], -0.75)] {
            let mut x = sentence();
            x.flags[0] = flags;
            let s = corollary_stance_v1(Some(&w), Some(&x));
            assert_eq!(s.status, 0);
            assert!((s.intents[0] - (value.tanh() * 0.5).tanh()).abs() < 1e-6);
        }
    }

    #[test]
    fn rejects_bad_buffers_ids_flags_and_unused_weights() {
        let mut w = [0.; MODEL];
        let x = sentence();
        assert_eq!(corollary_stance_v1(None, Some(&x)).status, 1);
        assert_eq!(corollary_stance_v1(Some(&w), None).status, 1);
        for (index, id) in [(0, 0), (0, 593), (0, u16::MAX), (2, 1)] {
            let mut bad = sentence();
            bad.ids[index] = id;
            assert_eq!(corollary_stance_v1(Some(&w), Some(&bad)).status, 1);
        }
        for (index, flags) in [(0, [2, 0]), (0, [0, 2]), (1, [1, 0]), (1, [0, 1])] {
            let mut bad = sentence();
            bad.flags[index] = flags;
            assert_eq!(corollary_stance_v1(Some(&w), Some(&bad)).status, 1);
        }
        for index in [0, OUTPUT, POINTER, MODEL - 1] {
            for value in [f32::NAN, f32::INFINITY, -65., 65.] {
                w[index] = value;
                assert_eq!(corollary_stance_v1(Some(&w), Some(&x)).status, 1);
            }
            w[index] = 0.;
        }
    }
}
