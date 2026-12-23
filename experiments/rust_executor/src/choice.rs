//! One frozen owner_choice reader. Only the forward pass crosses the ABI.
//! Python retains tokenization, the decline rules and all interpretation of pointers.

use crate::quantity::{Cursor, direction};

const WIDTH: usize = 32;
const VOCAB: usize = 158;
const MODEL: usize = 9545;
const NULL: u8 = 3;
const MASK: f32 = -1e4;

#[repr(C)]
pub struct Input {
    ids: [u8; WIDTH],
    flags: [[u8; 2]; WIDTH],
}

impl Input {
    fn active(&self) -> Option<usize> {
        let n = self.ids.iter().position(|&id| id == 0).unwrap_or(WIDTH);
        if n < 2 || self.ids[0] != NULL || self.flags[0] != [0; 2] {
            return None;
        }
        for (&id, flags) in self.ids[1..].iter().zip(&self.flags[1..]) {
            if id == NULL
                || id as usize >= VOCAB
                || flags.iter().any(|&x| x > 1)
                || ((id == 0 || id == 2) && *flags != [0; 2])
            {
                return None;
            }
        }
        self.ids[n..].iter().all(|&id| id == 0).then_some(n)
    }
}

#[repr(C)]
pub struct Scores {
    status: i32,
    intents: [f32; 5],
    pointers: [[f32; 4]; WIDTH],
}

fn forward(weights: &[f32; MODEL], input: &Input) -> Option<Scores> {
    let n = input.active()?;
    if !weights.iter().all(|v| v.abs() <= 64.) {
        return None;
    }
    let mut w = Cursor(weights);
    let words = w.matrix::<16, VOCAB>()?;
    let mut data = [[0.; 18]; WIDTH];
    for (i, row) in data.iter_mut().enumerate() {
        row[..16].copy_from_slice(&words[input.ids[i] as usize]);
        row[16..].copy_from_slice(&input.flags[i].map(f32::from));
    }
    let mut hidden = [[0.; 48]; WIDTH];
    direction(&mut w, &data, &mut hidden, false)?;
    direction(&mut w, &data, &mut hidden, true)?;

    let intent = w.layer::<96, 5>()?;
    let pointer = w.layer::<48, 4>()?;
    let mut pointers = [[MASK; 4]; WIDTH];
    let mut pooled = [0.; 96];
    pooled[..48].fill(MASK);
    // Position zero ("role absent") participates in both pools and all four pointers.
    for (i, h) in hidden[..n].iter().enumerate() {
        for (j, &v) in h.iter().enumerate() {
            pooled[j] = pooled[j].max(v);
            pooled[48 + j] += v;
        }
        pointers[i] = pointer.run(h);
    }
    for v in &mut pooled[48..] {
        *v /= n as f32;
    }
    w.0.is_empty().then(|| Scores {
        status: 0,
        intents: intent.run(&pooled),
        pointers,
    })
}

/// Non-null arguments must be complete, aligned, immutable C-layout buffers
/// for the duration of the call. Discard results on nonzero status.
// SAFETY: This crate owns the versioned symbol. No borrowed data escapes.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_choice_v1(
    weights: Option<&[f32; MODEL]>,
    input: Option<&Input>,
) -> Scores {
    weights
        .zip(input)
        .and_then(|(w, x)| forward(w, x))
        .unwrap_or(Scores {
            status: 1,
            intents: [0.; 5],
            pointers: [[MASK; 4]; WIDTH],
        })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sentence() -> Input {
        let mut x = Input {
            ids: [0; WIDTH],
            flags: [[0; 2]; WIDTH],
        };
        x.ids[..2].copy_from_slice(&[NULL, 1]);
        x
    }

    #[test]
    fn layout_pooling_null_and_mask() {
        assert_eq!(size_of::<[f32; MODEL]>(), 38180);
        assert_eq!(size_of::<Input>(), 96);
        assert_eq!(size_of::<Scores>(), 536);
        let mut w = [0.; MODEL];
        let gru = 72 * (18 + 24 + 2);
        let intent = 16 * VOCAB + 2 * gru;
        let pointer = intent + 5 * 97;
        // Half-open reset and update gates give h(t) = tanh(1) * (1 - 2^-t).
        w[intent - gru - 24] = 2.;
        w[intent - 24] = 2.;
        w[intent] = 1.;
        w[intent + 96 + 48] = 1.;
        w[intent + 192 + 24] = 1.;
        w[pointer] = 1.;
        w[MODEL - 1] = 7.;
        let mut x = sentence();
        let s = corollary_choice_v1(Some(&w), Some(&x));
        assert_eq!(s.status, 0);
        let candidate = 1_f32.tanh();
        assert!((s.intents[0] - 0.75 * candidate).abs() < 1e-6);
        assert!((s.intents[1] - 0.625 * candidate).abs() < 1e-6);
        assert!((s.intents[2] - candidate).abs() < 1e-6);
        assert!((s.pointers[0][0] - 0.5 * candidate).abs() < 1e-6);
        assert_eq!(s.pointers[1][3], 7.);
        assert_eq!(s.pointers[2..], [[MASK; 4]; WIDTH - 2]);
        x.ids[1..].fill((VOCAB - 1) as u8);
        x.flags[1..].fill([1; 2]);
        let s = corollary_choice_v1(Some(&w), Some(&x));
        assert_eq!(s.status, 0);
        assert_eq!(s.pointers[WIDTH - 1][3], 7.);
    }

    #[test]
    fn rejects_bad_buffers_ids_flags_and_weights() {
        let mut w = [0.; MODEL];
        let mut x = sentence();
        assert_eq!(corollary_choice_v1(None, Some(&x)).status, 1);
        assert_eq!(corollary_choice_v1(Some(&w), None).status, 1);
        for (i, id) in [(0, 1), (1, 0), (1, NULL), (1, VOCAB as u8), (3, 1)] {
            let mut bad = sentence();
            bad.ids[i] = id;
            assert_eq!(corollary_choice_v1(Some(&w), Some(&bad)).status, 1);
        }
        for (i, bit) in [(0, 1), (1, 2), (2, 1)] {
            let mut bad = sentence();
            bad.flags[i][1] = bit;
            assert_eq!(corollary_choice_v1(Some(&w), Some(&bad)).status, 1);
        }
        x.ids[1] = 2;
        x.flags[1][0] = 1;
        assert_eq!(corollary_choice_v1(Some(&w), Some(&x)).status, 1);
        x.flags[1][0] = 0;
        for value in [f32::NAN, f32::INFINITY, f32::MAX] {
            w[0] = value;
            assert_eq!(corollary_choice_v1(Some(&w), Some(&x)).status, 1);
        }
    }
}
