//! A frozen sentence reader and a guarded vote over three such readers.
//! Python retains tokenization and interpretation of the selected roles.

use crate::quantity::{Cursor, direction, forward_prefix, resume_reverse};
use std::cell::RefCell;
use std::collections::VecDeque;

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

fn embed(w: &mut Cursor<'_>, input: &Input) -> Option<[[f32; 18]; WIDTH]> {
    let words = w.matrix::<16, VOCAB>()?;
    let mut data = [[0.; 18]; WIDTH];
    for (i, row) in data.iter_mut().enumerate() {
        row[..16].copy_from_slice(&words[input.ids[i] as usize]);
        row[16..].copy_from_slice(&input.flags[i].map(f32::from));
    }
    Some(data)
}

// Two three-reader panels can alternate without eviction. Store only the
// constant padding row, the reverse GRU parameters and states on padding.
// At most 30 * 24 state values and 18 + 3168 key words per entry, all owned.
const FITS: usize = 6;
const REVERSE_PARAMS: usize = 72 * (18 + 24 + 2);

struct Padding {
    row: [u32; 18],
    params: Box<[u32]>,
    states: Vec<[f32; 24]>,
}

thread_local! {
    static PADDING: RefCell<VecDeque<Padding>> = RefCell::new(VecDeque::with_capacity(FITS));
}

fn padding_for<'a>(
    entries: &'a mut VecDeque<Padding>,
    row: [u32; 18],
    params: &[f32; REVERSE_PARAMS],
) -> Option<&'a mut Padding> {
    // Compare exact bits even if a caller reuses a mutable weights buffer.
    let matches = |entry: &Padding| {
        entry.row == row
            && entry
                .params
                .iter()
                .zip(params)
                .all(|(&a, b)| a == b.to_bits())
    };
    if let Some(index) = entries.iter().position(matches) {
        return entries.get_mut(index);
    }
    if entries.len() == FITS {
        entries.pop_front();
    }
    entries.push_back(Padding {
        row,
        params: params.iter().map(|x| x.to_bits()).collect(),
        states: Vec::with_capacity(WIDTH - 2),
    });
    entries.back_mut()
}

fn backward(
    w: &mut Cursor<'_>,
    data: &[[f32; 18]; WIDTH],
    hidden: &mut [[f32; 48]; WIDTH],
    n: usize,
) -> Option<()> {
    if n == WIDTH {
        return direction(w, data, hidden, true);
    }
    // Input::active guarantees every row from n onwards is the same.
    let row = data[n].map(f32::to_bits);
    let params = w.0.first_chunk::<REVERSE_PARAMS>()?;
    PADDING
        .try_with(|cache| {
            let Ok(mut entries) = cache.try_borrow_mut() else {
                return direction(w, data, hidden, true);
            };
            let entry = padding_for(&mut entries, row, params)?;
            if let Some(&state) = entry.states.get(WIDTH - n - 1) {
                return resume_reverse(w, data, hidden, n, state);
            }
            // A new fit or a longer suffix pays for one ordinary full pass.
            // State k-1 has seen exactly k padding steps, never an active token.
            direction(w, data, hidden, true)?;
            entry.states.clear();
            for h in hidden[n..].iter().rev() {
                entry.states.push(*h.last_chunk()?);
            }
            Some(())
        })
        .unwrap_or_else(|_| direction(w, data, hidden, true))
}

fn forward(weights: &[f32; MODEL], input: &Input) -> Option<Scores> {
    let n = input.active()?;
    if !weights.iter().all(|v| v.abs() <= 64.) {
        return None;
    }
    let mut w = Cursor(weights);
    let data = embed(&mut w, input)?;
    let mut hidden = [[0.; 48]; WIDTH];
    // Only the backward states at active positions depend on later padding.
    forward_prefix(&mut w, &data, &mut hidden, n)?;
    backward(&mut w, &data, &mut hidden, n)?;
    readout(w, &hidden, n)
}

fn readout(mut w: Cursor<'_>, hidden: &[[f32; 48]; WIDTH], n: usize) -> Option<Scores> {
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

const SPLIT: u8 = u8::MAX;

#[repr(C)]
pub struct Votes {
    status: i32,
    choices: [u8; 5],
}

// Predict agreement with the frozen Python panel on all three seeds, with
// fallback on invalid input or any close decision, even in the minority.
fn winner(scores: impl Iterator<Item = f32>) -> Option<u8> {
    let (mut first, mut second) = (f32::NEG_INFINITY, f32::NEG_INFINITY);
    let mut best = None;
    for (i, value) in scores.enumerate() {
        if !value.is_finite() || value.abs() > 64. * 97. {
            return None;
        }
        if value > first {
            second = first;
            first = value;
            best = Some(i as u8);
        } else if value > second {
            second = value;
        }
    }
    // native._close widens both float32 scores before subtracting.
    if !second.is_finite() || f64::from(first) - f64::from(second) <= 2. * 1e-4 {
        return None;
    }
    best
}

impl Scores {
    fn decisions(&self, n: usize) -> Option<[u8; 5]> {
        if self.status != 0 || self.pointers[n..].iter().any(|&row| row != [MASK; 4]) {
            return None;
        }
        let mut choices = [winner(self.intents.into_iter())?; 5];
        for (role, choice) in choices[1..].iter_mut().enumerate() {
            *choice = winner(self.pointers[..n].iter().map(|row| row[role]))?;
        }
        Some(choices)
    }
}

fn majority(a: [u8; 5], b: [u8; 5], c: [u8; 5]) -> [u8; 5] {
    std::array::from_fn(|i| {
        if a[i] == b[i] || a[i] == c[i] {
            a[i]
        } else if b[i] == c[i] {
            b[i]
        } else {
            SPLIT
        }
    })
}

fn panel(weights: &[[f32; MODEL]; 3], input: &Input) -> Option<[u8; 5]> {
    let n = input.active()?;
    let read = |w| forward(w, input)?.decisions(n);
    let [a, b, c] = weights;
    Some(majority(read(a)?, read(b)?, read(c)?))
}

/// Return the intent and four token indices. A split vote is 255, distinct
/// from position zero (absent role). Retry the whole panel on nonzero status.
/// Non-null buffers must be complete, aligned and immutable for this call.
// SAFETY: This crate owns the versioned symbol. No borrowed data escapes.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_choice_vote_v1(
    weights: Option<&[[f32; MODEL]; 3]>,
    input: Option<&Input>,
) -> Votes {
    match weights.zip(input).and_then(|(w, x)| panel(w, x)) {
        Some(choices) => Votes { status: 0, choices },
        None => Votes {
            status: 1,
            choices: [SPLIT; 5],
        },
    }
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

    fn dense() -> [f32; MODEL] {
        // Dense weights include a nonzero padding embedding and recurrent biases.
        std::array::from_fn(|i| ((i * 73 + i / 17) % 251) as f32 / 512. - 0.24)
    }

    fn check_full(weights: &[f32; MODEL], input: &Input) {
        let n = input.active().unwrap();
        let mut w = Cursor(weights);
        let data = embed(&mut w, input).unwrap();
        let mut hidden = [[0.; 48]; WIDTH];
        for reverse in [false, true] {
            direction(&mut w, &data, &mut hidden, reverse).unwrap();
        }
        let full = readout(w, &hidden, n).unwrap();
        let actual = corollary_choice_v1(Some(weights), Some(input));
        assert_eq!(actual.status, full.status);
        assert_ne!(full.pointers[0], full.pointers[n - 1]);
        assert_eq!(
            actual.intents.map(f32::to_bits),
            full.intents.map(f32::to_bits)
        );
        for (a, b) in actual.pointers.iter().zip(full.pointers) {
            assert_eq!(a.map(f32::to_bits), b.map(f32::to_bits));
        }
    }

    #[test]
    fn cold_extended_and_warm_states_preserve_every_raw_score() {
        PADDING.with_borrow_mut(VecDeque::clear);
        let weights = dense();
        for n in (2..=WIDTH).rev().chain(2..=WIDTH) {
            let mut input = sentence();
            for i in 1..n {
                input.ids[i] = (4 + (i * 29) % (VOCAB - 4)) as u8;
                input.flags[i] = [(i % 2) as u8, (i % 3 == 0) as u8];
            }
            check_full(&weights, &input);
            input.ids[1] = 1;
            check_full(&weights, &input);
        }
        // A hit really skips the padding, leaving its output slots untouched.
        let mut w = Cursor(&weights);
        let data = embed(&mut w, &sentence()).unwrap();
        let mut hidden = [[MASK; 48]; WIDTH];
        forward_prefix(&mut w, &data, &mut hidden, 2).unwrap();
        backward(&mut w, &data, &mut hidden, 2).unwrap();
        assert_ne!(hidden[1][24], MASK);
        assert_eq!(hidden[2..], [[MASK; 48]; WIDTH - 2]);
    }

    #[test]
    fn a_busy_cache_falls_back_to_the_full_pass() {
        PADDING.with_borrow_mut(VecDeque::clear);
        PADDING.with_borrow(|entries| {
            check_full(&dense(), &sentence());
            assert!(entries.is_empty());
        });
    }

    #[test]
    fn alternating_fits_reuse_only_their_own_states_and_evict_the_oldest() {
        PADDING.with_borrow_mut(VecDeque::clear);
        let mut weights = dense();
        let last = 16 * VOCAB + 2 * REVERSE_PARAMS - 1;
        for i in (0..FITS).chain(0..=FITS) {
            weights[last] = i as f32;
            check_full(&weights, &sentence());
        }
        PADDING.with_borrow(|entries| {
            assert_eq!(entries.len(), FITS);
            for (i, entry) in entries.iter().enumerate() {
                assert_eq!(entry.params[REVERSE_PARAMS - 1], ((i + 1) as f32).to_bits());
                assert_eq!(entry.states.len(), WIDTH - 2);
            }
        });
    }

    #[test]
    fn in_place_changes_invalidate_states_and_hits_still_validate() {
        PADDING.with_borrow_mut(VecDeque::clear);
        let mut weights = dense();
        let mut input = sentence();
        input.ids[2..WIDTH - 2].fill(4);
        let reverse = 16 * VOCAB + REVERSE_PARAMS;
        // The embedding, both matrices and both biases independently affect the key.
        check_full(&weights, &input);
        for index in [
            0,
            reverse,
            reverse + 72 * 18,
            reverse + 72 * 42,
            reverse + REVERSE_PARAMS - 1,
        ] {
            weights[index] += 0.75;
            check_full(&weights, &input);
        }
        PADDING.with_borrow(|entries| assert_eq!(entries.len(), FITS));
        weights[reverse] = 0.;
        check_full(&weights, &input);
        weights[reverse] = -0.;
        check_full(&weights, &input);
        PADDING.with_borrow(|entries| assert_eq!(entries[FITS - 1].params[0], (-0_f32).to_bits()));
        check_full(&weights, &input);
        input.flags[WIDTH - 1][1] = 1;
        assert!(forward(&weights, &input).is_none());
        input.flags[WIDTH - 1][1] = 0;
        for bad in [65., f32::INFINITY, f32::NAN] {
            weights[MODEL - 1] = bad;
            assert!(forward(&weights, &input).is_none());
        }
    }

    #[test]
    fn guards_scores_and_splits_each_decision_independently() {
        assert_eq!(
            majority([0, 0, 1, 2, 0], [0, 1, 2, 3, 1], [1, 1, 1, 4, 2]),
            [0, 1, 1, SPLIT, SPLIT]
        );
        let mut scores = Scores {
            status: 0,
            intents: [0., 0., 0., 0., 1.],
            pointers: [[MASK; 4]; WIDTH],
        };
        scores.pointers[0] = [0., 1., 2., 3.];
        scores.pointers[1] = [3., 2., 1., 0.];
        assert_eq!(scores.decisions(2), Some([4, 1, 1, 0, 0]));
        scores.pointers[WIDTH - 1][0] = 0.;
        assert_eq!(scores.decisions(2), None);
        scores.pointers[WIDTH - 1][0] = MASK;
        for bad in [0., 2e-4, -6209., 6209., f32::INFINITY, f32::NAN] {
            scores.intents[4] = bad;
            assert_eq!(scores.decisions(2), None);
            scores.intents[4] = 1.;
            scores.pointers[1][0] = bad;
            assert_eq!(scores.decisions(2), None);
            scores.pointers[1][0] = 3.;
        }
        scores.intents[4] = 2e-4_f32.next_up();
        assert!(scores.decisions(2).is_some());
    }

    #[test]
    fn vote_layout_and_whole_panel_fallback() {
        assert_eq!(size_of::<Votes>(), 12);
        assert_eq!(std::mem::offset_of!(Votes, choices), 4);
        let x = sentence();
        let mut models = [[0.; MODEL]; 3];
        let gru = 72 * (18 + 24 + 2);
        let intent = 16 * VOCAB + 2 * gru;
        let pointer = intent + 5 * 97;
        for (i, w) in models.iter_mut().enumerate() {
            // The forward hidden state increases between positions 0 and 1.
            w[intent - gru - 24] = 2.;
            w[pointer - 5 + i] = 1.;
            for role in 0..4 {
                w[pointer + role * 48] = if role % 2 == 0 { 1. } else { -1. };
            }
        }
        let result = corollary_choice_vote_v1(Some(&models), Some(&x));
        assert_eq!(result.status, 0);
        assert_eq!(result.choices, [SPLIT, 1, 0, 1, 0]);
        assert_ne!(corollary_choice_vote_v1(None, Some(&x)).status, 0);
        assert_ne!(corollary_choice_vote_v1(Some(&models), None).status, 0);
        let mut bad = sentence();
        bad.ids[3] = 1;
        assert_ne!(
            corollary_choice_vote_v1(Some(&models), Some(&bad)).status,
            0
        );
        // Two safe majorities must not hide one unsafe third reader.
        models[1] = models[0];
        for value in [0., 1e-4, f32::NAN, f32::INFINITY, 65.] {
            models[2][pointer + 3 * 48] = value;
            let rejected = corollary_choice_vote_v1(Some(&models), Some(&x));
            assert_ne!(rejected.status, 0);
            assert_eq!(rejected.choices, [SPLIT; 5]);
        }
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
