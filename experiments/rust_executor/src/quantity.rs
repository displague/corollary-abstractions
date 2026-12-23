//! CPU inference for the three mixed quantity-identity readers, seeds 11, 23, 47.
//! Predict a median below 8 ms per ensemble for one prepared turn, with absolute
//! logit differences under 1e-4 versus single-example PyTorch on synthetic turns.
//! No tokenizer, vote selection, linker or arithmetic runs in this module.

const WIDTH: usize = 128;
const SLOTS: usize = 10;
const VOCAB: usize = 2329;
const MODEL: usize = 47_913;
const H: usize = 24;
const GATES: usize = 3 * H;
const MASKED: f32 = -1e4;

/// Each row concatenates contiguous f32 tensors in Reader.parameters() order.
#[repr(C)]
pub struct QuantityWeights {
    pub voters: [[f32; MODEL]; 3],
}

/// One shared quantity_reader.features result. IDs and prior mask are u32.
#[repr(C)]
pub struct QuantityInputs {
    pub ids: [u32; WIDTH],
    pub extra: [[f32; 5]; WIDTH],
    pub pos: [i32; SLOTS],
    pub new: [[f32; 7]; SLOTS],
    pub old: [[f32; 7]; SLOTS],
    pub prior_mask: [u32; SLOTS],
    pub summary: [f32; 8],
}

/// Per reader, action(3), factor(10), divisor(11), target(10), slot(10), value(10).
#[repr(C)]
pub struct QuantityScores {
    pub status: i32,
    pub scores: [[f32; 54]; 3],
}

impl QuantityInputs {
    fn valid(&self) -> bool {
        let words = self.ids.iter().position(|&id| id == 0).unwrap_or(WIDTH);
        let mut positions = self.ids.iter().enumerate().filter(|&(_, &id)| id == 2);
        self.ids.iter().all(|&id| (id as usize) < VOCAB)
            && self.ids[words..].iter().all(|&id| id == 0)
            && self.pos[0] >= 0
            && self
                .pos
                .iter()
                .all(|&p| p == positions.next().map_or(-1, |(i, _)| i as i32))
            && positions.next().is_none()
            && self.prior_mask.iter().all(|&bit| bit <= 1)
            && self
                .extra
                .iter()
                .flatten()
                .chain(self.new.iter().flatten())
                .chain(self.old.iter().flatten())
                .chain(&self.summary)
                .all(|x| (0.0..=1.0).contains(x))
    }
}

// Borrow views of PyTorch's row-major tensors. Never copy the embedding table.
pub(crate) struct Cursor<'a>(pub(crate) &'a [f32]);

impl<'a> Cursor<'a> {
    fn vector<const N: usize>(&mut self) -> Option<&'a [f32; N]> {
        let (v, rest) = self.0.split_first_chunk()?;
        self.0 = rest;
        Some(v)
    }

    pub(crate) fn matrix<const I: usize, const O: usize>(&mut self) -> Option<&'a [[f32; I]; O]> {
        let (w, rest) = self.0.split_at_checked(I * O)?;
        self.0 = rest;
        w.as_chunks::<I>().0.first_chunk()
    }

    pub(crate) fn layer<const I: usize, const O: usize>(&mut self) -> Option<Linear<'a, I, O>> {
        Some(Linear {
            weight: self.matrix()?,
            bias: self.vector()?,
        })
    }
}

pub(crate) struct Linear<'a, const I: usize, const O: usize> {
    weight: &'a [[f32; I]; O],
    bias: &'a [f32; O],
}

impl<const I: usize, const O: usize> Linear<'_, I, O> {
    pub(crate) fn run(&self, x: &[f32; I]) -> [f32; O] {
        std::array::from_fn(|j| {
            let dot = x
                .iter()
                .zip(&self.weight[j])
                .map(|(a, b)| a * b)
                .sum::<f32>();
            dot + self.bias[j]
        })
    }
}

fn relu(x: f32) -> f32 {
    x.max(0.)
}

fn sigmoid(x: f32) -> f32 {
    1. / (1. + (-x).exp())
}

// Pack each GRU matrix once per direction to vectorize across the gates.
fn pack<const I: usize, const G: usize>(w: &[[f32; I]; G]) -> [[f32; G]; I] {
    std::array::from_fn(|i| std::array::from_fn(|o| w[o][i]))
}

fn project<const I: usize, const G: usize>(
    w: &[[f32; G]; I],
    x: &[f32; I],
    bias: &[f32; G],
) -> [f32; G] {
    let mut out = [0.; G];
    for (&a, row) in x.iter().zip(w) {
        for (v, b) in out.iter_mut().zip(row) {
            *v += a * b;
        }
    }
    for (v, b) in out.iter_mut().zip(bias) {
        *v += b;
    }
    out
}

// Both quantity and owner choice use 24 hidden units per direction.
pub(crate) fn direction<const I: usize, const T: usize>(
    weights: &mut Cursor<'_>,
    inputs: &[[f32; I]; T],
    hidden: &mut [[f32; 48]; T],
    reverse: bool,
) -> Option<()> {
    gru_direction::<H, GATES, 48, I, T>(weights, inputs, hidden, reverse)
}

// Only choice discards the entire padded suffix of the forward states.
pub(crate) fn forward_prefix<const I: usize, const T: usize>(
    weights: &mut Cursor<'_>,
    inputs: &[[f32; I]; T],
    hidden: &mut [[f32; 48]; T],
    active: usize,
) -> Option<()> {
    gru_steps::<H, GATES, 48, I, T>(weights, inputs, hidden, false, active, [0.; H])
}

// Choice has already evaluated the reverse suffix. Resume at active - 1.
pub(crate) fn resume_reverse<const I: usize, const T: usize>(
    weights: &mut Cursor<'_>,
    inputs: &[[f32; I]; T],
    hidden: &mut [[f32; 48]; T],
    active: usize,
    state: [f32; H],
) -> Option<()> {
    gru_steps::<H, GATES, 48, I, T>(weights, inputs, hidden, true, active, state)
}

// N hidden units, three projected gates, two concatenated directions.
pub(crate) fn gru_direction<
    const N: usize,
    const G: usize,
    const D: usize,
    const I: usize,
    const T: usize,
>(
    weights: &mut Cursor<'_>,
    inputs: &[[f32; I]; T],
    hidden: &mut [[f32; D]; T],
    reverse: bool,
) -> Option<()> {
    gru_steps::<N, G, D, I, T>(weights, inputs, hidden, reverse, T, [0.; N])
}

fn gru_steps<const N: usize, const G: usize, const D: usize, const I: usize, const T: usize>(
    weights: &mut Cursor<'_>,
    inputs: &[[f32; I]; T],
    hidden: &mut [[f32; D]; T],
    reverse: bool,
    steps: usize,
    mut state: [f32; N],
) -> Option<()> {
    const { assert!(G == 3 * N && D == 2 * N) };
    if steps > T {
        return None;
    }
    let wi = pack(weights.matrix::<I, G>()?);
    let wh = pack(weights.matrix::<N, G>()?);
    let bi = weights.vector()?;
    let bh = weights.vector()?;
    let offset = if reverse { N } else { 0 };
    // For reverse runs the initial state already accounts for steps..T.
    for t in 0..steps {
        let p = if reverse { steps - 1 - t } else { t };
        let x = project(&wi, &inputs[p], bi);
        let h = project(&wh, &state, bh);
        for i in 0..N {
            let reset = sigmoid(x[i] + h[i]);
            let update = sigmoid(x[N + i] + h[N + i]);
            // PyTorch applies reset after the hidden projection, including its bias.
            let candidate = (x[2 * N + i] + reset * h[2 * N + i]).tanh();
            state[i] = (state[i] - candidate) * update + candidate;
        }
        hidden[p][offset..offset + N].copy_from_slice(&state);
    }
    Some(())
}

fn forward(parameters: &[f32; MODEL], data: &QuantityInputs) -> Option<[f32; 54]> {
    let mut w = Cursor(parameters);
    let embedding = w.matrix::<16, VOCAB>()?;
    let mut inputs = [[0.; 21]; WIDTH];
    for (i, row) in inputs.iter_mut().enumerate() {
        row[..16].copy_from_slice(&embedding[data.ids[i] as usize]);
        row[16..].copy_from_slice(&data.extra[i]);
    }
    let mut hidden = [[0.; 48]; WIDTH];
    direction(&mut w, &inputs, &mut hidden, false)?;
    direction(&mut w, &inputs, &mut hidden, true)?;
    let mut pooled = [MASKED; 56];
    for (row, &id) in hidden.iter().zip(&data.ids) {
        if id != 0 {
            for (p, &x) in pooled.iter_mut().zip(row) {
                *p = p.max(x);
            }
        }
    }
    pooled[48..].copy_from_slice(&data.summary);
    let action = w.layer::<56, 32>()?.run(&pooled).map(relu);
    let action = w.layer::<32, 4>()?.run(&action);
    let factor = w.layer::<48, 1>()?;
    let denominator = w.layer::<48, 1>()?;
    let target = w.layer::<48, 1>()?;
    let value0 = w.layer::<55, 24>()?;
    let value2 = w.layer::<24, 1>()?;
    let slot0 = w.layer::<15, 24>()?;
    let slot2 = w.layer::<24, 1>()?;
    let mut scores = [MASKED; 54];
    scores[..3].copy_from_slice(&action[..3]);
    scores[13] = action[3];
    for i in 0..SLOTS {
        if data.pos[i] >= 0 {
            let h = &hidden[data.pos[i] as usize];
            scores[3 + i] = factor.run(h)[0];
            scores[14 + i] = denominator.run(h)[0];
            scores[24 + i] = target.run(h)[0];
            let mut value = [0.; 55];
            value[..48].copy_from_slice(h);
            value[48..].copy_from_slice(&data.new[i]);
            scores[44 + i] = value2.run(&value0.run(&value).map(relu))[0];
        }
        if data.prior_mask[i] != 0 {
            let mut slot = [0.; 15];
            slot[..7].copy_from_slice(&data.old[i]);
            slot[7..].copy_from_slice(&data.summary);
            scores[34 + i] = slot2.run(&slot0.run(&slot).map(relu))[0];
        }
    }
    (w.0.is_empty() && scores.iter().all(|x| x.is_finite())).then_some(scores)
}

/// Non-null inputs must refer to complete, aligned, immutable C-layout buffers
/// for the duration of this call. Status 0 means success. Discard other results.
// SAFETY: This crate owns the versioned symbol. No borrowed data escapes.
#[unsafe(no_mangle)]
pub extern "C" fn corollary_quantity_v1(
    weights: Option<&QuantityWeights>,
    inputs: Option<&QuantityInputs>,
) -> QuantityScores {
    let invalid = QuantityScores {
        status: 1,
        scores: [[0.; 54]; 3],
    };
    let (Some(weights), Some(inputs)) = (weights, inputs) else {
        return invalid;
    };
    if !inputs.valid() || !weights.voters.iter().flatten().all(|x| x.is_finite()) {
        return invalid;
    }
    let mut scores = [[0.; 54]; 3];
    for (out, voter) in scores.iter_mut().zip(&weights.voters) {
        let Some(logits) = forward(voter, inputs) else {
            return invalid;
        };
        *out = logits;
    }
    QuantityScores { status: 0, scores }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn turn() -> QuantityInputs {
        let mut input = QuantityInputs {
            ids: [0; WIDTH],
            extra: [[0.; 5]; WIDTH],
            pos: [-1; SLOTS],
            new: [[0.; 7]; SLOTS],
            old: [[0.; 7]; SLOTS],
            prior_mask: [0; SLOTS],
            summary: [0.; 8],
        };
        input.ids[0] = 2;
        input.pos[0] = 0;
        input
    }

    // Distinct head biases detect swapped ranges and incorrect mask ownership.
    static BIASES: QuantityWeights = {
        let mut weights = QuantityWeights {
            voters: [[0.; MODEL]; 3],
        };
        let action = VOCAB * 16 + 2 * GATES * (21 + H + 2) + 32 * (56 + 1) + 4 * 32;
        let factor = action + 4 + 48;
        let denominator = factor + 49;
        let target = denominator + 49;
        let value = target + 1 + 24 * (55 + 1) + 24;
        let slot = value + 1 + 24 * (15 + 1) + 24;
        assert!(slot + 1 == MODEL);
        weights.voters[0][action] = 1.;
        weights.voters[0][action + 3] = 2.;
        weights.voters[0][factor] = 3.;
        weights.voters[0][denominator] = 4.;
        weights.voters[0][target] = 5.;
        weights.voters[0][value] = 6.;
        weights.voters[0][slot] = 7.;
        weights.voters[1][action] = 8.;
        weights
    };

    #[test]
    fn layouts_heads_and_masks() {
        assert_eq!(size_of::<QuantityWeights>(), 574956);
        assert_eq!(size_of::<QuantityInputs>(), 3744);
        assert_eq!(size_of::<QuantityScores>(), 652);
        let mut input = turn();
        input.prior_mask[..2].fill(1);
        let result = corollary_quantity_v1(Some(&BIASES), Some(&input));
        assert_eq!(result.status, 0);
        let mut expected = [MASKED; 54];
        expected[..4].copy_from_slice(&[1., 0., 0., 3.]);
        expected[13] = 2.;
        expected[14] = 4.;
        expected[24] = 5.;
        expected[34..36].fill(7.);
        expected[44] = 6.;
        assert_eq!(result.scores[0], expected);
        assert_eq!(result.scores[1][0], 8.);
        assert_eq!(result.scores[2][0], 0.);
    }

    #[test]
    fn forward_prefix_leaves_the_suffix_and_reverse_half_untouched() {
        let mut params = [0.; GATES * (18 + H + 2)];
        params[params.len() - H] = 2.;
        let inputs = [[0.; 18]; 32];
        let mut hidden = [[MASKED; 48]; 32];
        let mut cursor = Cursor(&params);
        forward_prefix(&mut cursor, &inputs, &mut hidden, 7).unwrap();
        assert!(cursor.0.is_empty());
        for row in &hidden[..7] {
            assert!(row[0] > 0.);
            assert_eq!(row[H..], [MASKED; H]);
        }
        assert_eq!(hidden[7..], [[MASKED; 48]; 25]);
    }

    #[test]
    fn reverse_sees_padding_and_reset_scales_the_hidden_bias() {
        let mut params = [0.; GATES * (21 + H + 2)];
        params[params.len() - H] = 2.;
        let inputs = [[0.; 21]; WIDTH];
        let mut h = [[0.; 48]; WIDTH];
        for reverse in [false, true] {
            direction(&mut Cursor(&params), &inputs, &mut h, reverse).unwrap();
        }
        // Both gates equal 1/2. The state closes half the gap to tanh(1) each step.
        let candidate = 1_f32.tanh();
        for (t, frac) in [(0, 0.5), (1, 0.75), (WIDTH - 1, 1.)] {
            assert!((h[t][0] - candidate * frac).abs() < 1e-6);
            assert!((h[WIDTH - 1 - t][H] - candidate * frac).abs() < 1e-6);
        }
    }

    #[test]
    fn rejects_bad_ids_positions_masks_or_nonfinite_data() {
        let reject = |input: &QuantityInputs| {
            assert_eq!(corollary_quantity_v1(Some(&BIASES), Some(input)).status, 1);
        };
        assert_eq!(corollary_quantity_v1(None, Some(&turn())).status, 1);
        assert_eq!(corollary_quantity_v1(Some(&BIASES), None).status, 1);
        let mut bad = turn();
        bad.ids[1] = VOCAB as u32;
        reject(&bad);
        let mut bad = turn();
        bad.pos[1] = WIDTH as i32;
        reject(&bad);
        let mut bad = turn();
        bad.prior_mask[0] = 2;
        reject(&bad);
        let mut bad = turn();
        bad.extra[0][0] = f32::NAN;
        reject(&bad);
        static NONFINITE: QuantityWeights = {
            let mut bad = QuantityWeights {
                voters: [[0.; MODEL]; 3],
            };
            bad.voters[2][MODEL - 1] = f32::INFINITY;
            bad
        };
        assert_eq!(
            corollary_quantity_v1(Some(&NONFINITE), Some(&turn())).status,
            1
        );
    }
}
